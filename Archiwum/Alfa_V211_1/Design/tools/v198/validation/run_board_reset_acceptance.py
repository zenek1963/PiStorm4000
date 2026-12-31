#!/usr/bin/env python3
import argparse,hashlib,json,pathlib,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('--stage',type=pathlib.Path,required=True);p.add_argument('--runtime',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--target',choices=['fpga','cpld'],default='fpga');a=p.parse_args()
stage=a.stage.resolve();runtime=a.runtime.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
rtl=['rtl/board_v198/p4000_v198_fpga_top.v','rtl/board_v198/p4000_v198_clock_reset.v','rtl/board_v198/p4000_v198_reset_request.v',
'rtl/p4000_frontend_candidate.v','rtl/p4000_gpio_register_adapter.v','rtl/p4000_protocol32_candidate.v','rtl/p4000_fpga_quiesce_candidate.v',
'rtl/fpga_pad_adapter/p4000_v149_engine_pad_stack.v','rtl/fpga_pad_adapter/p4000_v149_cycle_engine_candidate.v','rtl/fpga_pad_adapter/p4000_v149_da_pad_adapter.v','rtl/fpga_pad_adapter/p4000_v149_power_guard.v','rtl/board_v198/p4000_v198_response_capture.v']
if a.target=='cpld':rtl=['rtl/board_v198/p4000_v198_cpld_top.v','rtl/pad_adapter/p4000_v148_cpld_pad_adapter.v','rtl/p4000_cpld_bridge_candidate.v','rtl/p4000_arbiter_sop_candidate.v']
top='tb_board_reset_acceptance' if a.target=='fpga' else 'tb_cpld_reset_acceptance'
marker='RESET_ACCEPT_PASS|' if a.target=='fpga' else 'CPLD_RESET_PASS|'
files=[stage/r for r in rtl]+[pathlib.Path(__file__).resolve().with_name(top+'.sv')]
def hashes():return {str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in files}
initial=hashes();commands=[]
for label,cmd in [('compile',[str(runtime/'bin/iverilog'),'-g2012','-Wall','-s',top,'-o',str(out/'test.vvp'),*[str(f) for f in files]]),('simulate',[str(runtime/'bin/vvp'),str(out/'test.vvp')])]:
 r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120);(out/(label+'.log')).write_text(r.stdout);commands.append({'label':label,'argv':cmd,'returncode':r.returncode})
 if r.returncode:break
passed=len(commands)==2 and all(r['returncode']==0 for r in commands) and marker in (out/'simulate.log').read_text() and hashes()==initial
result={'schema':'p4000.v198.blackbox_reset_acceptance.v1','pass':passed,'input_sha256':initial,'inputs_unchanged':hashes()==initial,'commands':commands,'target':a.target,'scope':'Actual new FPGA/CPLD top and inherited real RTL. Related clock inputs / idle FPGA HOLD certificate supplied by simulation. No vendor PLL primitive, fit/STA or hardware test.'}
(out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'pass':passed,'output':str(out)}));sys.exit(0 if passed else 1)
