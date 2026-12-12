#!/usr/bin/env python3
"""Check actual C classifier against independent pinned upstream opcode tables."""
import argparse,collections,hashlib,json,pathlib,re,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('--stage',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();s=a.stage.resolve();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
files=[s/'host/p4000_emu68_context.h',s/'host/integration/upstream_cf4b8f9/src/M68k_LINE0.c',s/'host/integration/upstream_cf4b8f9/src/M68k_LINE4.c']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();before={str(f):sha(f) for f in files}
# Derive the oracle from upstream instruction dispatch entries, not classifier masks.
def number(v):return int(v,16) if v.startswith('0x') else int(v,8) if v.startswith('0') else int(v)
expected={}
for high,f in [(0,files[1]),(0x4000,files[2])]:
 for line in f.read_text().splitlines():
  m=re.search(r'\[(0x[\da-fA-F]+|\d+)(?:\s*\.\.\.\s*(0x[\da-fA-F]+|\d+))?\]\s*=.*?\.od_Emit(?:Multi)?\s*=\s*(EMIT_\w+)',line)
  if not m:continue
  lo=number(m[1]);hi=number(m[2] or m[1]);emitter=m[3]
  if emitter=='EMIT_ILLEGAL':continue # Illegal encodings cannot authorize physical traffic; conservative atomic classification is safe.
  want=4 if emitter=='EMIT_TAS' else 2 if emitter in ['EMIT_CAS','EMIT_CAS2'] else 3 if emitter=='EMIT_MOVES' else 1
  for op in range(lo,hi+1):expected[high|op]={'kind':want,'upstream_emitter':emitter}
source=o/'classifier_probe.c';exe=o/'classifier_probe'
source.write_text('#include <stdio.h>\n#include "p4000_emu68_context.h"\nint main(void){for(unsigned i=0;i<65536;++i)if(putchar(p4000_classify_m68k((uint16_t)i))==EOF)return 1;return 0;}\n')
cmd=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(s/'host'),str(source),'-o',str(exe)]
r=subprocess.run(cmd,capture_output=True,text=True);(o/'compile.log').write_text(r.stdout+r.stderr)
if r.returncode:sys.exit(r.returncode)
r=subprocess.run([str(exe)],capture_output=True);(o/'classifications.bin').write_bytes(r.stdout)
assert r.returncode==0 and len(r.stdout)==65536
fails=[{'opcode':hex(op),'actual':r.stdout[op],**e} for op,e in expected.items() if r.stdout[op]!=e['kind']]
after={str(f):sha(f) for f in files}
result={'schema':'pistorm4000.v198.original_opcode_tag_check.v1','pass':not fails and before==after,'oracle':'Pinned upstream LINE0/LINE4 actual dispatch table emitter names, independent of classifier bit masks. Original ARM code is not executed here.','opcode_table_cases':len(expected),'expected_kinds':dict(collections.Counter(e['kind'] for e in expected.values())),'failures':fails,'input_sha256':before,'inputs_unchanged':before==after,'compile_argv':cmd}
(o/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ['input_sha256','compile_argv','failures']}));sys.exit(0 if result['pass'] else 1)
