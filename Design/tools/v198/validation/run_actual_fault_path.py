#!/usr/bin/env python3
"""Execute production fault/TAS function bodies with explicit hardware seams.

This is a native integration test, not execution of AArch64 privileged code.
All substitutions are exact and saved for review, with source hashes.
"""
import argparse,hashlib,json,os,pathlib,re,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('--stage',type=pathlib.Path,required=True);p.add_argument('--prepared',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
s=a.stage.resolve();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);here=pathlib.Path(__file__).resolve().parent
files=[s/'host/integration/p4000_upstream_protocol.c',s/'tools/v198/host/prepare_emu68.py',a.prepared.resolve()/'src/aarch64/vectors.c',s/'host/p4000_tas_trap.c',s/'host/p4000_tas_trap.h',s/'host/p4000_emu68_context.h',s/'host/p4000_emu_boundary.h',s/'host/p4000_transport.h',s/'host/integration/upstream_cf4b8f9/include/A64.h',s/'host/integration/upstream_cf4b8f9/src/M68k_LINE4.c',here/'test_actual_fault_path.c']
def hashes():return {str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
before=hashes()
def extract(text,signature):
 a=text.index(signature);b=text.index('{',a);depth=1;i=b+1
 while depth:
  if text[i]=='{':depth+=1
  elif text[i]=='}':depth-=1
  i+=1
 return text[a:i]
text=files[0].read_text();functions=[extract(text,q) for q in ['static struct p4000_emu_context context(', 'void p4000_fault_enter(', 'int p4000_try_tas_fault(']]
route=extract(files[1].read_text(),'int p4000_tas_physical_address(')
if route!=extract(files[2].read_text(),'int p4000_tas_physical_address('):raise SystemExit('Prepared physical route function differs from actual overlay generator')
code=functions[0]+'\n'+functions[1]+'\n'+route+'\n'+functions[2]+'\n'
(o/'production_functions_before_seams.inc').write_text(code)
seams=[('__asm__ volatile("mrs %0,tpidr_el0":"=r"(sr));','sr=mock_sr;',2),('LE32(((volatile uint32_t *)(uintptr_t)elr)[i])','mock_fetch(i)',1),('__asm__ volatile("msr ELR_EL1,%0"::"r"(next):"memory");','mock_next=next;',1)]
for original,replacement,count in seams:
 if code.count(original)!=count:raise SystemExit('Production hardware seam changed: '+original)
 code=code.replace(original,replacement)
(o/'integration_actual.inc').write_text(code)
t=files[9].read_text();b=t.index('        *ptr++ = ldxrb(dest, tmpresult);');e=t.index('\n\n',b)
(o/'upstream_tas_emit.inc').write_text('static void emit(uint32_t words[5],unsigned dest,unsigned tmpresult,unsigned tmpreg,unsigned tmpstate) { uint32_t *ptr=words;\n'+t[b:e]+'\n}\n')
cmd=['gcc','-std=gnu11','-O1','-g','-Wall','-Wextra','-Werror','-Wno-clobbered','-fsanitize=address,undefined','-I',str(s/'host'),'-isystem',str(s/'host/integration/upstream_cf4b8f9/include'),'-I',str(o),str(files[3]),str(files[-1]),'-o',str(o/'test')]
r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=60);(o/'compile.log').write_text(r.stdout)
if not r.returncode:
 env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0'
 r=subprocess.run([str(o/'test')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env,timeout=60);(o/'execute.log').write_text(r.stdout)
m=re.search(r'ACTUAL_FAULT_PATH_PASS\|scenarios=(\d+)\|checks=(\d+)',r.stdout)
d={'schema':'p4000.v198.independent_actual_fault_path.v1','pass':r.returncode==0 and bool(m) and before==hashes(),'scenarios':int(m[1]) if m else None,'checks':int(m[2]) if m else None,'input_sha256':before,'inputs_unchanged':before==hashes(),'hardware_seams':[{'production':x,'test':y,'occurrences':z} for x,y,z in seams],'prepared_route_function_exact':True,'command':cmd,'scope':'Actual unchanged production context(), fault_enter(), try_tas_fault() and prepared physical route function. Hardware/privileged boundaries are test doubles. Tests one dedicated request, no retry/fallback, exact resume at CMP, saved register preservation, translation syndrome prefetch gate, virtual/shadow exclusion and ordinary EL1h JIT context. Not ARM privileged execution or hardware qualification.'}
(o/'RESULT.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({k:v for k,v in d.items() if k in ['pass','scenarios','checks','inputs_unchanged']}));sys.exit(0 if d['pass'] else 1)
