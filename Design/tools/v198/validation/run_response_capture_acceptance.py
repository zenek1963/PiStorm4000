#!/usr/bin/env python3
import argparse,hashlib,json,pathlib,re,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('--stage',type=pathlib.Path,required=True);p.add_argument('--runtime',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();s=a.stage.resolve();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);here=pathlib.Path(__file__).resolve().parent
tests=[('raw_skew','tb_dsack_skew_acceptance',[s/'rtl/fpga_pad_adapter/p4000_v149_cycle_engine_candidate.v',here/'tb_dsack_skew_acceptance.sv'],'DSACK_SKEW_'),('capture','tb_response_capture_acceptance',[s/'rtl/board_v198/p4000_v198_response_capture.v',here/'tb_response_capture_acceptance.sv'],'RESPONSE_CAPTURE_'),('sterm_window','tb_sterm_out_of_window',[s/'rtl/board_v198/p4000_v198_response_capture.v',here/'tb_sterm_out_of_window.sv'],'STERM_WINDOW_')]
files=[x for t in tests for x in t[2]]
def hashes():return {str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
before=hashes();results={}
for name,top,rtl,marker in tests:
 cmds=[[str(a.runtime.resolve()/'bin/iverilog'),'-g2012','-Wall','-s',top,'-o',str(o/(name+'.vvp')),*map(str,rtl)],[str(a.runtime.resolve()/'bin/vvp'),str(o/(name+'.vvp'))]]
 for phase,cmd in zip(['compile','simulate'],cmds):
  r=subprocess.run(cmd,capture_output=True,text=True,timeout=60);(o/f'{name}_{phase}.log').write_text(r.stdout+r.stderr)
  if r.returncode:break
 results[name]={'pass':r.returncode==0 and marker+'PASS' in r.stdout,'returncode':r.returncode,'output':r.stdout.strip(),'commands':cmds}
d={'schema':'p4000.v198.independent_response_capture.v1','pass':all(v['pass'] for v in results.values()) and before==hashes(),'tests':results,'input_sha256':before,'inputs_unchanged':before==hashes(),'primary_oracle':'NXP MC68030EC 25MHz #31A DSACK assertion skew7ns; #47A setup2ns; A4000 nonburst return held through AS. Digital simulation has no metastability analog model, vendor async pulse limits, routed timing or MTBF qualification.'}
(o/'RESULT.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps({'pass':d['pass'],'tests':results},indent=2));sys.exit(not d['pass'])
