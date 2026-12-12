#!/usr/bin/env python3
"""Rebuild actual top elaboration, generic netlists and Efinix primitive mapping.
No vendor placement/timing/programming file is fabricated by these checks.
"""
import argparse,pathlib,json,subprocess,shutil,xml.etree.ElementTree as E,re,hashlib,os
P=argparse.ArgumentParser();P.add_argument('--tool-bin',type=pathlib.Path);P.add_argument('--output',type=pathlib.Path);a=P.parse_args()
R=pathlib.Path(__file__).resolve().parents[3];D=R/'rtl/board_v198';O=(a.output or R/'evidence/v198/firmware').resolve();O.mkdir(parents=True,exist_ok=True)
N='{http://www.efinixinc.com/enf_proj}'
f=[(D/x.get('name')).resolve() for x in E.parse(D/'p4000_v198.xml').findall('.//'+N+'design_file')]
c=[(D/x).resolve() for x in re.findall(r'"([^"]+)"',(D/'p4000_v198_cpld.prj').read_text())]
def tool(n):
 p=str((a.tool_bin/n).resolve()) if a.tool_bin else shutil.which(n)
 if not p:raise SystemExit('Required real executable not found: '+n)
 return p
def run(cmd,log):
 p=subprocess.run(cmd,cwd=R,text=True,capture_output=True);(O/log).write_text(p.stdout+p.stderr)
 if p.returncode:raise SystemExit('FAIL: '+str(log)+' (exit '+str(p.returncode)+')')
def read(src):return 'read_verilog -sv '+' '.join('"'+str(x.relative_to(R))+'"' for x in src)+'; '
result={'status':'GENERIC_CHECKS_PASS_NOT_VENDOR_FIT','sources':{},'tops':{}}
for name,src in [('p4000_v198_fpga_top',f),('p4000_v198_cpld_top',c)]:
 run([tool('iverilog'),'-g2012','-Wall','-s',name,'-o',str(O/(name+'.vvp'))]+[str(p) for p in src],name+'_elaborate.log')
 script=read(src)+'hierarchy -check -top '+name+'; proc; opt; check -assert; stat; write_json "'+str((O/(name+'_generic.json')).resolve())+'"\n'
 sp=O/(name+'_generic.ys');sp.write_text(script);run([tool('yosys'),'-s',str(sp.resolve())],name+'_generic.log')
 result['tops'][name]={'elaboration':'PASS','generic_proc_opt_check':'PASS','sources':len(src)}
 for p in src:result['sources'][str(p.relative_to(R))]=hashlib.sha256(p.read_bytes()).hexdigest()
script=read(f)+'synth_efinix -top p4000_v198_fpga_top -json "'+str((O/'p4000_v198_fpga_efx_cells.json').resolve())+'" -edif "'+str((O/'p4000_v198_fpga_efx_cells.edf').resolve())+'"; check -assert\n'
sp=O/'p4000_v198_fpga_efx_cells.ys';sp.write_text(script);run([tool('yosys'),'-s',str(sp.resolve())],sp.stem+'.log')
j=json.loads((O/'p4000_v198_fpga_efx_cells.json').read_text());counts={}
for x in j['modules']['p4000_v198_fpga_top']['cells'].values():counts[x['type']]=counts.get(x['type'],0)+1
result['efinix_primitive_mapping']={'result':'PASS_UNPLACED','cells':counts,'clock_phase_and_pin_implementation_checked':False,'timing_analyzed':False}
result['vendor_results']={'Efinity_fit':'NOT_RUN','Efinity_STA':'NOT_RUN','FPGA_bitstream':'NOT_GENERATED','ISE_fit':'NOT_RUN','ISE_STA':'NOT_RUN','CPLD_JEDEC':'NOT_GENERATED'}
(O/'GENERIC_BUILD_RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['efinix_primitive_mapping']))
