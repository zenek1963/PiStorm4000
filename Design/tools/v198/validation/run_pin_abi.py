#!/usr/bin/env python3
import argparse,hashlib,json,pathlib,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('--stage',type=pathlib.Path,required=True);p.add_argument('--runtime',type=pathlib.Path,required=True);p.add_argument('--kicad-app',type=pathlib.Path,required=True);p.add_argument('--pcb',type=pathlib.Path,required=True);p.add_argument('--manifest',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
s=a.stage.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
sets={'fpga':['rtl/board_v198/p4000_v198_fpga_top.v','rtl/board_v198/p4000_v198_clock_reset.v','rtl/board_v198/p4000_v198_reset_request.v','rtl/p4000_frontend_candidate.v','rtl/p4000_gpio_register_adapter.v','rtl/p4000_protocol32_candidate.v','rtl/p4000_fpga_quiesce_candidate.v','rtl/fpga_pad_adapter/p4000_v149_engine_pad_stack.v','rtl/fpga_pad_adapter/p4000_v149_cycle_engine_candidate.v','rtl/fpga_pad_adapter/p4000_v149_da_pad_adapter.v','rtl/fpga_pad_adapter/p4000_v149_power_guard.v','rtl/board_v198/p4000_v198_response_capture.v'],
'cpld':['rtl/board_v198/p4000_v198_cpld_top.v','rtl/pad_adapter/p4000_v148_cpld_pad_adapter.v','rtl/p4000_cpld_bridge_candidate.v','rtl/p4000_arbiter_sop_candidate.v']}
files={s/f for fs in sets.values() for f in fs}|{a.pcb.resolve(),a.manifest.resolve(),s/'host/p4000_transport.h'}
def hashes():return {str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
before=hashes();commands=[]
for target,fs in sets.items():
 top='p4000_v198_'+target+'_top';script=out/(target+'.ys')
 def q(p):return '"'+str(p).replace('\\','\\\\').replace('"','\\"')+'"'
 script.write_text('read_verilog -sv '+' '.join(q(s/f) for f in fs)+'\nhierarchy -check -top '+top+'\nproc\nopt\ncheck -assert\nwrite_json '+q(out/(target+'.json'))+'\n')
 cmd=[str(a.runtime.resolve()/'bin/yosys'),'-Q','-s',str(script)]
 r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=300);(out/(target+'.log')).write_text(r.stdout);commands.append({'argv':cmd,'returncode':r.returncode})
 if r.returncode:break
if all(c['returncode']==0 for c in commands) and len(commands)==2:
 cmd=[str(a.kicad_app.resolve()),'python3.11',str(pathlib.Path(__file__).resolve().with_name('audit_pin_abi.py')),'--pcb',str(a.pcb.resolve()),'--manifest',str(a.manifest.resolve()),'--fpga-json',str(out/'fpga.json'),'--cpld-json',str(out/'cpld.json'),'--stage',str(s),'--out',str(out/'PIN_ABI.json')]
 r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=300);(out/'audit.log').write_text(r.stdout);commands.append({'argv':cmd,'returncode':r.returncode})
passed=len(commands)==3 and all(c['returncode']==0 for c in commands) and before==hashes()
(out/'RESULT.json').write_text(json.dumps({'pass':passed,'inputs_unchanged':before==hashes(),'input_sha256':before,'commands':commands,'scope':'Fresh generic RTL synthesis and native PCB wiring/ABI audit, not vendor fitting or firmware image approval.'},indent=2)+'\n');print(json.dumps({'pass':passed,'out':str(out)}));sys.exit(0 if passed else 1)
