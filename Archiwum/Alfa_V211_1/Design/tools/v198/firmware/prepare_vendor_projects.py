#!/usr/bin/env python3
"""Create relocatable source projects, without fabricating vendor build results."""
import pathlib,xml.etree.ElementTree as E,json
R=pathlib.Path(__file__).resolve().parents[3];D=R/'rtl/board_v198';N='http://www.efinixinc.com/enf_proj';E.register_namespace('efx',N)
def el(p,n,**a):return E.SubElement(p,'{'+N+'}'+n,a)
r=E.Element('{'+N+'}project',{'name':'p4000_v198','description':'A4000D Rev.B laboratory integration; external timing/signoff pending'})
d=el(r,'device_info');el(d,'family',name='Trion');el(d,'device',name='T8Q144');el(d,'timing_model',name='C4')
d=el(r,'design_info',def_veri_version='verilog_2k',def_vhdl_version='vhdl_2008');el(d,'top_module',name='p4000_v198_fpga_top')
src=['p4000_v198_fpga_top.v','p4000_v198_clock_reset.v','p4000_v198_reset_request.v','p4000_v198_response_capture.v','../p4000_frontend_candidate.v','../p4000_protocol32_candidate.v','../p4000_gpio_register_adapter.v','../p4000_fpga_quiesce_candidate.v','../fpga_pad_adapter/p4000_v149_power_guard.v','../fpga_pad_adapter/p4000_v149_engine_pad_stack.v','../fpga_pad_adapter/p4000_v149_da_pad_adapter.v','../fpga_pad_adapter/p4000_v149_cycle_engine_candidate.v']
for x in src:
 assert (D/x).exists();el(d,'design_file',name=x,version='default',library='default')
d=el(r,'constraint_info');el(d,'sdc_file',name='p4000_v198_internal.sdc')
el(r,'sim_info');el(r,'misc_info');el(r,'ip_info')
for stage,tool in [('synthesis','efx_map'),('place_and_route','efx_pnr'),('bitstream_generation','efx_pgm')]:
 d=el(r,stage,tool_name=tool)
 if stage=='bitstream_generation':
  for k,v in [('mode','passive'),('width','1'),('generate_bit','on'),('generate_hex','on')]:el(d,'param',name=k,value=v,value_type='e_string' if k in ['mode','width'] else 'e_bool')
E.indent(r);E.ElementTree(r).write(D/'p4000_v198.xml',encoding='utf-8',xml_declaration=True)
csrc=['../p4000_cpld_bridge_candidate.v','../p4000_arbiter_sop_candidate.v','../pad_adapter/p4000_v148_cpld_pad_adapter.v','p4000_v198_cpld_top.v']
(D/'p4000_v198_cpld.prj').write_text(''.join('verilog work "'+x+'"\n' for x in csrc))
(D/'p4000_v198_cpld.xst').write_text('run\n-ifn p4000_v198_cpld.prj\n-ifmt mixed\n-ofn p4000_v198_cpld.ngc\n-ofmt NGC\n-p xc95144xl-10-tq100\n-top p4000_v198_cpld_top\n-opt_mode Speed\n-opt_level 1\n')
(R/'evidence/v198/firmware/PROJECT_PREPARATION.json').write_text(json.dumps({'result':'SOURCE_PROJECTS_PREPARED','efinity_api_executed':False,'vendor_xml_schema_checked':False,'vendor_fit_executed':False,'bitstream_present':False,'jedec_present':False,'note':'Official example XML schema used; vendor tools not installed, no last_run pass attributes copied.'},indent=2)+'\n')
print('Prepared Efinity T8Q144C4 project and ISE XC95144XL-10TQ100 project sources.')
