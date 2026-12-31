#!/usr/bin/env python3
"""Execute exact warm-reset wrappers, real page tables and hard JIT flush."""
import argparse,hashlib,json,pathlib,re,subprocess,sys,os
p=argparse.ArgumentParser();p.add_argument('--stage',type=pathlib.Path,required=True);p.add_argument('--prepared',type=pathlib.Path,required=True);p.add_argument('--mmu-evidence',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();s=a.stage.resolve();src=a.prepared.resolve();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);here=pathlib.Path(__file__).resolve().parent
files=[s/'host/integration/p4000_upstream_protocol.c',s/'host/p4000_mmu_unmap.c',s/'host/p4000_mmu_unmap.h',s/'host/p4000_a4000_profile.c',s/'host/p4000_a4000_profile.h',src/'src/M68k_Translator.c',src/'src/aarch64/start.c',src/'src/ExecutionLoop.c',src/'src/M68k_LINE4.c',here/'test_actual_warm_reset.c',here/'test_actual_a4000_mmu.c',a.mmu_evidence.resolve()/'RESULT.json']
def hashes():return {str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
def extract(t,sig):
 b=t.index(sig);i=t.index('{',b)+1;d=1
 while d:d+=(t[i]=='{')-(t[i]=='}');i+=1
 return t[b:i]
files.insert(-1,src/'src/boards/devicetree.c')
before=hashes();evidence=json.loads(files[-1].read_text());assert evidence['tests']['mmu']['pass']
assert evidence['input_sha256'][str(src/'src/aarch64/mmu.c')]==hashlib.sha256((src/'src/aarch64/mmu.c').read_bytes()).hexdigest()
for name in ['actual_mmu.inc','actual_ram_wrappers.inc','actual_jit_maps.inc']:(o/name).write_bytes((a.mmu_evidence/name).read_bytes())
protocol=files[0].read_text();code='\n'.join(extract(protocol,q) for q in ['static volatile uint64_t *reset_table(', 'static void reset_tlb(', 'void p4000_request_reset(', 'void ps_pulse_reset(', 'void p4000_finish_reset('])
(o/'warm_reset_before_seams.inc').write_text(code)
seams=[('(volatile uint64_t *)(uintptr_t)(P4000_KERNEL_PHYSICAL_ALIAS+physical)','mock_resolve(physical)',1),('__asm__ volatile("dsb ishst; tlbi vmalle1is; dsb ish; isb" ::: "memory");','mock_reset_tlb();',1),('__asm__ volatile("mrs %0,ttbr0_el1":"=r"(root));','root=0x10000000;',1),('__asm__ volatile("dmb sy" ::: "memory");','mock_barrier();',1)]
for old,new,n in seams:
 assert code.count(old)==n,old;code=code.replace(old,new)
(o/'actual_warm_reset.inc').write_text(code)
jit=extract(files[5].read_text(),'void p4000_flush_jit_after_reset(');(o/'jit_flush_before_seams.inc').write_text(jit)
old='__asm__ volatile("msr tpidr_el1,%0"::"r"(UINT64_MAX):"memory");';assert jit.count(old)==1
jit=jit.replace(old,'mock_last_pc=UINT64_MAX;');(o/'actual_jit_flush.inc').write_text(jit)
(o/'actual_fdt_release.inc').write_text(extract((src/'src/boards/devicetree.c').read_text(),'void p4000_release_fdt_after_reset(')+'\n')
# Check exact loop ordering from prepared sources, including restart before the
# cached x12/LastPC dispatch path. This is static control-flow evidence, not ARM execution.
asm=files[6].read_text();b=asm.index('"ExecutionLoop:');e=asm.index('"99:',b);chunk=asm[b:e]
sequence=['p4000_reset_pending','cbz     w10, 98f','bl      M68K_SaveContext','bl      p4000_finish_reset','mrs     x0, TPIDRRO_EL0','bl      M68K_LoadContext','b       1b','"98:','ldr     w10, [x0, #%[intreq]]']
pos=0
for q in sequence:pos=chunk.index(q,pos)+len(q)
c=files[7].read_text();b=c.index('while(1)');e=c.index('LastPC = getLastPC();',b);chunk_c=c[b:e]
assert 'if(p4000_reset_pending)' in chunk_c and 'M68K_SaveContext(ctx);p4000_finish_reset();' in chunk_c and 'M68K_LoadContext(getCTX());continue;' in chunk_c
reset=extract(files[8].read_text(),'\nvoid do_reset()\n{');assert 'p4000_request_reset();' in reset
(o/'DISPATCH_HOOKS.json').write_text(json.dumps({'asm_order':sequence,'asm_excerpt':chunk,'c_excerpt':chunk_c,'do_reset':reset,'note':'Static exact prepared source proof. Native warm reset bodies and JIT flush executed separately; no AArch64 emulator.'},indent=2)+'\n')
cmd=['gcc','-std=gnu11','-O1','-g','-Wall','-Wextra','-Wno-unused-parameter','-Wno-unused-variable','-Wno-clobbered','-Wno-sign-compare','-fsanitize=address,undefined','-I',str(s/'host'),'-isystem',str(src/'include'),'-I',str(o),'-I',str(here),str(files[1]),str(files[3]),str(files[9]),'-o',str(o/'test')]
r=subprocess.run(cmd,capture_output=True,text=True,timeout=60);(o/'compile.log').write_text(r.stdout+r.stderr)
if not r.returncode:
 env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0'
 r=subprocess.run([str(o/'test')],capture_output=True,text=True,env=env,timeout=60);(o/'execute.log').write_text(r.stdout+r.stderr)
m=re.search(r'ACTUAL_WARM_RESET_PASS\|scenarios=(\d+)\|checks=(\d+)',r.stdout)
d={'schema':'p4000.v198.independent_actual_warm_reset.v1','pass':r.returncode==0 and bool(m) and before==hashes(),'scenarios':int(m[1]) if m else None,'checks':int(m[2]) if m else None,'input_sha256':before,'inputs_unchanged':before==hashes(),'hardware_seams':seams,'command':cmd,'scope':'Actual reset wrappers + production page-walk/preflight/commit on actual MMU-created tables + actual hard JIT flush/list operations. GPIO handshake and privileged state are test boundaries; exact dispatch ordering statically checked, not ARM instruction execution.'}
(o/'RESULT.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({k:d[k] for k in ['pass','scenarios','checks']}));sys.exit(not d['pass'])
