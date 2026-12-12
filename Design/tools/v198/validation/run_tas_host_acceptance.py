#!/usr/bin/env python3
"""Compare the actual TAS trap helper with pinned upstream emitted ARM code."""
import argparse,hashlib,json,os,pathlib,re,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('--stage',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
s=a.stage.resolve();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);here=pathlib.Path(__file__).resolve().parent
files=[s/'host/p4000_tas_trap.c',s/'host/p4000_tas_trap.h',s/'host/p4000_emu68_context.h',s/'host/p4000_transport.h',s/'host/integration/upstream_cf4b8f9/src/M68k_LINE4.c',s/'host/integration/upstream_cf4b8f9/include/A64.h',here/'test_tas_host_acceptance.c']
def hashes():return {str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
before=hashes();source=files[4].read_text();start=source.index('        *ptr++ = ldxrb(dest, tmpresult);');end=source.index('\n\n',start)
emit=source[start:end]
if len(re.findall(r'\*ptr\+\+',emit))!=5:raise SystemExit('Pinned emitter sequence changed; oracle review required')
(o/'upstream_tas_emit.inc').write_text('static void emit(uint32_t words[5],unsigned dest,unsigned tmpresult,unsigned tmpreg,unsigned tmpstate) { uint32_t *ptr=words;\n'+emit+'\n}\n')
cmd=['gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-Wno-parentheses','-fsanitize=address,undefined','-I',str(s/'host'),'-isystem',str(s/'host/integration/upstream_cf4b8f9/include'),'-I',str(o),str(files[0]),str(files[-1]),'-o',str(o/'test')]
r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=60);(o/'compile.log').write_text(r.stdout)
if not r.returncode:
 env=os.environ.copy();env['ASAN_OPTIONS']='detect_leaks=0'
 r=subprocess.run([str(o/'test')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env,timeout=60)
 (o/'execute.log').write_text(r.stdout)
m=re.search(r'TAS_HOST_ACCEPT_PASS\|plans=(\d+)\|checks=(\d+)',r.stdout)
d={'schema':'p4000.v198.independent_tas_host_acceptance.v1','pass':r.returncode==0 and bool(m) and before==hashes(),'input_sha256':before,'inputs_unchanged':before==hashes(),'register_plans':int(m[1]) if m else None,'checks':int(m[2]) if m else None,'command':cmd,'oracle':'Actual pinned upstream five-instruction EMIT_TAS sequence compiled with its A64 instruction encoders, all 31-register permutations, exact JIT/SPSR boundaries, malformed instruction bits, write-fault refusal, returned-byte state preservation. Actual production decoder/completer; no decoder opcode constants copied into test.','limits':'Native C module test; does not execute an ARM exception handler or physical GPIO. ASan/UBSan enabled; leak detection unavailable under container ptrace.'}
(o/'RESULT.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({k:v for k,v in d.items() if k in ['pass','register_plans','checks','inputs_unchanged']}));sys.exit(0 if d['pass'] else 1)
