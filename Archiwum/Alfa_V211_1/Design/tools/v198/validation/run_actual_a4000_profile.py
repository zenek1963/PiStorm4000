#!/usr/bin/env python3
"""Compile exact prepared A4000 MMU and AutoConfig function bodies on the host.

Only privileged registers/cache maintenance, device-tree storage, allocator and
physical bus boundaries are substituted. Algorithms are copied byte-for-byte.
"""
import argparse,hashlib,json,pathlib,re,subprocess,sys,os
p=argparse.ArgumentParser();p.add_argument('--stage',type=pathlib.Path,required=True);p.add_argument('--prepared',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--mutant',choices=['broad_ram','e8_shadow']);a=p.parse_args()
s=a.stage.resolve();src=a.prepared.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);here=pathlib.Path(__file__).resolve().parent
files=[s/'host/integration/p4000_upstream_protocol.c',s/'host/p4000_a4000_profile.c',s/'host/p4000_a4000_profile.h',src/'src/aarch64/mmu.c',src/'src/aarch64/vectors.c',src/'src/aarch64/start.c',src/'src/raspi/start_rpi64.c',src/'src/raspi/support_rpi.c',src/'include/A64.h',src/'include/boards.h',src/'src/boards/devicetree.h',here/'test_actual_a4000_mmu.c',here/'test_actual_a4000_config.c']
def hashes():return {str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
def extract(text,sig):
 b=text.index(sig);i=text.index('{',b)+1;depth=1
 while depth:
  depth+=(text[i]=='{')-(text[i]=='}');i+=1
 return text[b:i]
before=hashes();seams=[]
protocol=files[0].read_text();wrappers='\n'.join(extract(protocol,sig) for sig in ['void p4000_map_cpu_ram(', 'uint64_t p4000_take_mmu_pool(', 'void p4000_require_cpu_ram('])
if a.mutant=='broad_ram':
 old='mmu_map(plan.guest_base,plan.guest_base,plan.guest_bytes,';assert wrappers.count(old)==1
 wrappers=wrappers.replace(old,'mmu_map(0x01000000,0x01000000,0x1f000000,')
(out/'actual_ram_wrappers.inc').write_text(wrappers+'\n')
mmu=files[3].read_text();(out/'mmu_before_seams.c').write_text(mmu)
mmu=re.sub(r'^#include[^\n]*\n','',mmu,flags=re.M)
old='static const uintptr_t PHYS_VIRT_OFFSET = 0xffffff9000000000;';assert mmu.count(old)==1
mmu=mmu.replace(old,'static const uintptr_t PHYS_VIRT_OFFSET = 0;');seams.append({'boundary':'high kernel alias','original':old,'replacement':'identity host mmap for physical RAM only'})
pat=r'asm volatile\("mrs %0, TTBR([01])_EL1":"=r"\((tbl(?:_kernel)?)\)\);'
mmu,n=re.subn(pat,lambda m:f'{m[2]} = (void *)&mmu_{"user" if m[1]=="0" else "kernel"}_L1;',mmu);assert n==8
seams.append({'boundary':'TTBR reads','occurrences':n,'replacement':'actual mmu_user_L1 / mmu_kernel_L1 tables'})
mmu,n=re.subn(r'asm volatile\(\s*"       dsb.*?"       isb.*?\);','mock_tlb_flush();',mmu,flags=re.S);assert n==2
seams.append({'boundary':'cache/TLB maintenance','occurrences':n,'replacement':'counted no-op'})
(out/'actual_mmu.inc').write_text(mmu)
vec=files[4].read_text();config='static uint16_t config_base;\nstatic bool config_low_seen;\n'+'\n'.join(extract(vec,sig) for sig in ['void p4000_config_reset(', 'int SYSWriteValToAddr(', 'int SYSReadValFromAddr(']);(out/'config_before_seams.inc').write_text(config)
old='asm volatile("mrs %0, TPIDRRO_EL0\\n":"=r"(ctx));';assert config.count(old)==2
config=config.replace(old,'ctx=&mock_m68k;');seams.append({'boundary':'TPIDRRO_EL0','occurrences':2,'replacement':'test guest context'})
if a.mutant=='e8_shadow':
 old='p4000_a4000_virtual_config((uint32_t)far,board[board_idx]->is_z3)';assert config.count(old)==2
 config=config.replace(old,'(p4000_a4000_virtual_config((uint32_t)far,board[board_idx]->is_z3) || ((far&0xffff0000)==0xe80000))')
(out/'actual_config.inc').write_text(config)
(out/'actual_devicetree_rom.h').write_bytes(files[10].read_bytes())
# Compile the actual startup alias expressions; never restate their addresses.
start=files[5].read_text();jit='\n'.join(line.strip() for line in start.splitlines() if line.strip().startswith('mmu_map(kernel_new_loc +'))
assert jit.count('mmu_map(')==2
(out/'actual_jit_maps.inc').write_text(jit+'\n')
results={}
for kind in ['mmu','config']:
 cmd=['gcc','-std=gnu11','-O1','-g','-Wall','-Wextra','-Wno-unused-parameter','-Wno-unused-variable','-Wno-clobbered','-Wno-sign-compare','-fsanitize=address,undefined','-I',str(s/'host'),'-isystem',str(src/'include'),'-I',str(out),str(s/'host/p4000_a4000_profile.c'),str(here/f'test_actual_a4000_{kind}.c'),'-o',str(out/f'test_{kind}')]
 r=subprocess.run(cmd,capture_output=True,text=True,timeout=60);(out/f'{kind}_compile.log').write_text(r.stdout+r.stderr)
 if not r.returncode:
  env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0'
  r=subprocess.run([str(out/f'test_{kind}')],capture_output=True,text=True,env=env,timeout=60);(out/f'{kind}_execute.log').write_text(r.stdout+r.stderr)
 m=re.search(r'ACTUAL_A4000_'+kind.upper()+r'_PASS\|scenarios=(\d+)\|checks=(\d+)',r.stdout)
 results[kind]={'pass':r.returncode==0 and bool(m),'returncode':r.returncode,'scenarios':int(m[1]) if m else None,'checks':int(m[2]) if m else None,'command':cmd}
d={'schema':'p4000.v198.independent_actual_a4000_profile.v1','pass':all(x['pass'] for x in results.values()) and before==hashes(),'negative_control_mutation':a.mutant,'tests':results,'input_sha256':before,'inputs_unchanged':before==hashes(),'hardware_seams':seams,'scope':'Native execution of actual prepared MMU/page allocator and SYSRead/SYSWrite function bodies plus actual production RAM wrappers, profile and startup JIT map statements. Physical hardware, privileged execution, cache behavior and a Kickstart boot are not simulated.'}
(out/'RESULT.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({'pass':d['pass'],'tests':results},indent=2));sys.exit(0 if d['pass'] else 1)
