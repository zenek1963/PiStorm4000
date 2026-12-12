#!/usr/bin/env python3
"""Validate intended board top assignments against native PCB + Efinix pin table.
Re-run export_board_pins.py first after every PCB ECO. No CAD writes.
"""
import pathlib,json,csv,hashlib,re
ROOT=pathlib.Path(__file__).resolve().parents[3]
OUT=ROOT/'evidence/v198/firmware'; RTL=ROOT/'rtl/board_v198'
b=json.loads((OUT/'board_pins.json').read_text());facts=json.loads((OUT/'vendor_docs/t8q144_pin_facts.json').read_text());v=facts['rows']
rows=[]
def add(ref,port,pin,direction,expected,in_pin='',out_pin='',oe_pin=''):
 pin=str(pin);actual=b['components'][ref]['pins'][pin]
 assert actual==expected,(ref,pin,actual,expected)
 r=dict(ref=ref,port=port,pin=pin,direction=direction,net=actual,in_pin=in_pin,out_pin=out_pin,oe_pin=oe_pin)
 if ref=='U1':
  assert v[pin]['resource'].startswith(('GPIO','GPIOL','GPIOR')),v[pin]
  r.update(v[pin]);r['io_standard']='3.3_V_LVTTL_/_LVCMOS'
 rows.append(r)
def f(port,pin,direction,net,inp='',out='',oe=''):
 add('U1',port,pin,direction,net,inp or (port if direction=='input' else ''),out or (port if direction=='output' else ''),oe)
gpio=[16,17,76,77,75,14,144,3,19,20,29,18,15,10,78,79,11,74,80,7,8,6,30,32,31,28,4,33]
for i in range(3):f('PI_A[%d]'%i,gpio[24+i],'input','P32SRC_GPIO%d'%(24+i))
for i in range(16):f('PI_D[%d]'%i,gpio[8+i],'inout','P32SRC_GPIO%d'%(8+i),'PI_D_IN[%d]'%i,'PI_D_OUT[%d]'%i,'PI_D_OE[%d]'%i)
for port,g,d in [('PI_RD',6,'input'),('PI_WR',7,'input'),('PI_RESET_REQUEST',5,'input'),('PI_RESET_SENSE_N',4,'output')]:f(port,gpio[g],d,'P32SRC_GPIO%d'%g)
f('PI_CONFIG_DONE',gpio[27],'output','P32SRC_GPIO27')
for i in range(3):f('PI_IPL_N[%d]'%i,gpio[i],'output','P32SRC_GPIO%d'%i)
da=[69,70,53,54,55,56,68,67,59,58,48,47,38,39,72,71,66,65,81,82,41,40,42,43,84,83,61,60,86,87,45,46]
for i,p in enumerate(da):f('DA[%d]'%i,p,'inout','P32SRC_DA%d'%i,'DA_IN[%d]'%i,'DA_OUT[%d]'%i,'DA_OE[%d]'%i)
for port,pin,net in [('ADDR_LE',89,'P32SRC_ADDR_LE'),('ADDR_REQUEST_N',90,'P32SRC_ADDR_OE'),('DATA_REQUEST_N',92,'P32SRC_HIZ_DATA'),('CTRL_REQUEST_N',93,'P32SRC_HIZ_CTRL'),('QUIESCENT_ACK',136,'P4_QUIESCENT_ACK'),('FPGA_READY',138,'P4_FPGA_READY'),('RESET_REQUEST',109,'P4_RESET_REQUEST')]:f(port,pin,'output',net)
for channel,(port,pin,net) in enumerate([('MC_RMC_N_OUT',140,'P4_RMC_N_3V3'),('MC_CIOUT_N_OUT',141,'P4_CIOUT_N_3V3'),('MC_AS_N_OUT',99,'P32SRC_AS'),('MC_DS_N_OUT',98,'P32SRC_DS'),('MC_RW_OUT',97,'P32SRC_RW'),('MC_SIZE_OUT[0]',100,'P32SRC_SIZ0'),('MC_SIZE_OUT[1]',101,'P32SRC_SIZ1'),('MC_FC_OUT[0]',113,'P32SRC_FC0'),('MC_FC_OUT[1]',114,'P32SRC_FC1'),('MC_FC_OUT[2]',115,'P32SRC_FC2')]):
 f(port,pin,'output',net,oe='CTRL_PAD_OE[%d]'%channel)
for port,pin,net in [('BUS_CIIN_N',142,'P4_CIIN_N_3V3'),('BUS_DSACK_N[0]',103,'P32SRC_DSACK0'),('BUS_DSACK_N[1]',105,'P32SRC_DSACK1'),('BUS_STERM_N',110,'P4_STERM_3V3'),('BUS_BERR_N',102,'P32SRC_BERR'),('BUS_HALT_N',131,'P32SRC_HLT'),('BUS_AVEC_N',123,'P32SRC_AVEC'),('BUS_CPURST_N',119,'P32SRC_RST'),('BUS_RESET_SENSE_N',111,'P4_RESET_SENSE_3V3'),('BUS_IPL_N[0]',118,'P32SRC_IPL0'),('BUS_IPL_N[1]',117,'P32SRC_IPL1'),('BUS_IPL_N[2]',116,'P32SRC_IPL2'),('FPGA_POWER_GOOD',139,'P4_FPGA_POWER_GOOD'),('HOLD_REQ',135,'P4_HOLD_REQ'),('NEW_CYCLE_PERMIT',137,'P4_NEW_CYCLE_PERMIT')]:f(port,pin,'input',net)
f('cpu_clk_ref',124,'pll_input','P32SRC_CPU_CLK')
cpld={'kel_br_n':(6,'P32SRC_BR'),'kel_bgack_n':(7,'P32SRC_BGACK'),'kel_sterm_n':(11,'P4_STERM_3V3'),'kel_dsack1_n':(12,'P32SRC_DSACK1'),'kel_dsack0_n':(16,'P32SRC_DSACK0'),'kel_cpurst_n':(18,'P32SRC_RST'),'fpga_hold_req':(19,'P4_HOLD_RAW'),'fpga_new_cycle_permit':(20,'P4_PERMIT_RAW'),'cpu_clk_3v3':(22,'P32SRC_CPU_CLK'),'fpga_quiescent_async':(24,'P4_QUIESCENT_ACK'),'fpga_ready_async':(25,'P4_FPGA_READY'),'fpga_addr_request_n':(28,'P32SRC_ADDR_OE'),'fpga_data_request_n':(29,'P32SRC_HIZ_DATA'),'fpga_ctrl_request_n':(30,'P32SRC_HIZ_CTRL'),'bg_assert':(32,'P4_BG_ASSERT'),'addr_bank_enable':(33,'P4_ADDR_ENABLE'),'data_bank_enable':(34,'P4_DATA_ENABLE'),'ctrl_bank_enable':(35,'P4_CTRL_ENABLE'),'fault':(36,'P4_CPLD_FAULT'),'commissioning_arm':(39,'P4_COMMISSION_ARM'),'kel_as_n':(40,'P4_AS_SENSE_3V3'),'kel_ds_n':(41,'P4_DS_SENSE_3V3'),'interface_enable':(42,'P4_IFACE_ENABLE'),'hw_power_good':(99,'P4_HW_POWER_GOOD')}
cpld_source=(RTL/'p4000_v198_cpld_top.v').read_text();dirs=dict((n,d) for d,n in re.findall(r'(input|output) wire (\w+)',cpld_source))
assert set(dirs)==set(cpld)
for p,(pin,net) in cpld.items():add('U20',p,pin,dirs[p],net)
assert len(set((r['ref'],r['pin']) for r in rows))==len(rows)
# Confirm every top bit resolves either to one GPIO field or a real PLL pin.
syn=json.loads((OUT/'p4000_v198_fpga_top_generic.json').read_text())['modules']['p4000_v198_fpga_top']['ports']
expected=set()
for name,p in syn.items():
 if name in ['clk100','cpu25','pll_locked','pll_reset_n']:continue
 expected.update([name] if len(p['bits'])==1 else [name+'[%d]'%i for i in range(len(p['bits']))])
actual=set(x for r in rows if r['ref']=='U1' for x in [r['in_pin'],r['out_pin'],r['oe_pin']] if x)
assert expected==actual,{'missing':sorted(expected-actual),'extra':sorted(actual-expected)}
used={r['pin'] for r in rows if r['ref']=='U1'}
unused=[dict(pin=p,net=n,**v[p]) for p,n in b['components']['U1']['pins'].items() if p not in used and p in v and v[p]['resource'].startswith('GPIO')]
manifest={'pcb':b['pcb'],'pcb_sha256':b['sha256'],'fpga_part':'T8Q144C4','cpld_part':'XC95144XL-10TQG100C','pin_table_sha256':facts['source_sha256'],'mapped_pads':len(rows),'rows':rows,'unused_fpga_gpio_input_only':unused,'configuration_pins':{'CDONE':34,'CRESET_N':35,'JTAG_TCK':26,'JTAG_TDI':27,'JTAG_TDO':24,'JTAG_TMS':25},'pll':{'resource':'PLL_TR0','reference_pin':124,'reference_resource':'GPIOR_76_PLLIN0','external_reference':'EXT_CLK0','reference_mhz':25,'feedback':'LOCAL','feedback_clock':'CLK0','M':1,'N':1,'O':2,'CLKOUT0_DIV':16,'CLKOUT0_PHASE':0,'CLKOUT0_PIN':'cpu25','CLKOUT1_DIV':4,'CLKOUT1_PHASE':90,'CLKOUT1_PIN':'clk100','vco_mhz':800,'postdivider_mhz':400,'locked_pin':'pll_locked','reset_pin':'pll_reset_n'},'status':'PIN_NET_CHECK_PASS_VENDOR_PLACEMENT_UNRUN','limitations':['FPGA pin capability checked against official Efinix T8 pin table; vendor resource assignment not run.','CPLD assignments agree native PCB and inherited UCF; ISE pin fitter not run.','25 MHz reference and 100 MHz +90 degree output are target contract, not measured phase closure.','Unused GPIO must remain input/high impedance; no automatic spare pin placement.']}
(OUT/'PIN_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
with (OUT/'PIN_MANIFEST.csv').open('w',newline='') as h:
 cols=['ref','port','pin','direction','net','in_pin','out_pin','oe_pin','bank','resource','configuration_function','clock_region','io_standard'];o=csv.DictWriter(h,cols);o.writeheader();o.writerows(rows)
ucf=['# V198 XC95144XL-10TQ100: exact PCB pin constraints. ISE fit not run.']
for r in rows:
 if r['ref']=='U20':ucf.append('NET "%s" LOC = "P%s";'%(r['port'],r['pin']))
ucf+=['NET "cpu_clk_3v3" TNM_NET = "cpu_clk";','TIMESPEC "TS_cpu_clk" = PERIOD "cpu_clk" 40 ns HIGH 50%;','# External I/O min/max timing must be closed with board delays and actual bus timing.','# No blanket TIG on CDC paths; inspect first-stage recovery/removal and synchronization.']
(RTL/'p4000_v198_cpld.ucf').write_text('\n'.join(ucf)+'\n')
print(json.dumps({'mapped_pads':len(rows),'fpga_pads':len(used),'cpld_pads':len(cpld),'unmapped_top_bits':0,'result':'PASS'}))
