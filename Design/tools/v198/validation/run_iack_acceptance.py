#!/usr/bin/env python3
"""Independent engine + whole FPGA top IACK tests with native netlist wiring."""
import argparse,hashlib,importlib.util,json,pathlib,re,subprocess,sys
p=argparse.ArgumentParser();p.add_argument('--stage',type=pathlib.Path,required=True);p.add_argument('--runtime',type=pathlib.Path,required=True);p.add_argument('--netlist',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();s=a.stage.resolve();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);here=pathlib.Path(__file__).resolve().parent
rtl=[s/'rtl'/r for r in ['board_v198/p4000_v198_fpga_top.v','board_v198/p4000_v198_clock_reset.v','board_v198/p4000_v198_reset_request.v','p4000_frontend_candidate.v','p4000_gpio_register_adapter.v','p4000_protocol32_candidate.v','p4000_fpga_quiesce_candidate.v','fpga_pad_adapter/p4000_v149_engine_pad_stack.v','fpga_pad_adapter/p4000_v149_cycle_engine_candidate.v','fpga_pad_adapter/p4000_v149_da_pad_adapter.v','fpga_pad_adapter/p4000_v149_power_guard.v','board_v198/p4000_v198_response_capture.v']]
derive=s/'tests/fpga_da_adapter/derive_mapping.py';spec=importlib.util.spec_from_file_location('native_wiring',derive);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
files=rtl+[derive,a.netlist.resolve(),here/'tb_iack_acceptance.sv',here/'tb_top_iack_acceptance.sv']
def hashes():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
before=hashes();mapping=m.derive(a.netlist.resolve());(o/'MAPPING_FROM_NETLIST.json').write_text(json.dumps(mapping,indent=2)+'\n')
# Independent physical mapping oracle is re-derived from netlist, not DUT muxes.
model=['`timescale 1ns/1ps','module p4000_v149_netlist_board_model(inout wire [31:0] DA,output wire [31:0] KEL_A,inout wire [31:0] KEL_D,input wire ADDR_LE,addr_enable,data_enable);','reg [31:0] latched;','always @(DA or ADDR_LE) if(ADDR_LE) begin']
for r in mapping['rows']:
 if r['logical_bus']=='A':model.append('latched[%d]<=DA[%d];'%(r['logical_bit'],r['legacy_da_bit']))
model+=['end',"assign #2 KEL_A=addr_enable?latched:32'bz;"]
for r in mapping['rows']:
 if r['logical_bus']=='D':model.append('tranif1 d%d(DA[%d],KEL_D[%d],data_enable);'%(r['logical_bit'],r['legacy_da_bit'],r['logical_bit']))
model+=['endmodule'];mod=o/'board_from_netlist.sv';mod.write_text('\n'.join(model)+'\n')
commands=[];results={}
for name,top,sources,marker in [('engine','tb_iack_acceptance',[rtl[8],here/'tb_iack_acceptance.sv'],'IACK_ACCEPT_PASS'),('top','tb_top_iack_acceptance',rtl+[here/'tb_top_iack_acceptance.sv',mod],'TOP_IACK_ACCEPT_PASS')]:
 for phase,cmd in [('compile',[str(a.runtime.resolve()/'bin/iverilog'),'-g2012','-Wall','-s',top,'-o',str(o/(name+'.vvp')),*map(str,sources)]),('simulate',[str(a.runtime.resolve()/'bin/vvp'),str(o/(name+'.vvp'))])]:
  r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120);(o/(name+'_'+phase+'.log')).write_text(r.stdout);commands.append({'name':name,'phase':phase,'argv':cmd,'returncode':r.returncode})
  if r.returncode:break
 match=re.search(marker+r'\|scenarios=(\d+)\|(?:assertions|checks)=(\d+)',r.stdout)
 results[name]={'pass':r.returncode==0 and bool(match),'scenarios':int(match[1]) if match else None,'assertions':int(match[2]) if match else None}
result={'schema':'pistorm4000.v198.independent_iack_acceptance.v1','pass':all(v['pass'] for v in results.values()) and before==hashes(),'results':results,'input_sha256':before,'inputs_unchanged':before==hashes(),'commands':commands,'primary_oracle':'Motorola MC68030UM 7.4.1, Figures7-42..45, https://www.nxp.com/docs/en/reference-manual/MC68030UM-P1.pdf','scope':'Real actual engine and whole FPGA top through GPIO and independently re-derived netlist latch/data paths. CPLD enable timing is abstracted by requested bank connections here; separate CPLD/PG suites cover safety. No vendor physical placement/PLL/STA or hardware qualification.'}
(o/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'pass':result['pass'],'results':results}));sys.exit(0 if result['pass'] else 1)
