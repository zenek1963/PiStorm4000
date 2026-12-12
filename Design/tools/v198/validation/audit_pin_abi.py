#!/usr/bin/env python3
"""Native PCB vs declared periphery vs elaborated real top ports, plus ABI constants.
Run with KiCad AppRun python3.11. Does not write CAD files.
"""
import argparse,hashlib,json,pathlib,re,sys
import pcbnew
p=argparse.ArgumentParser();p.add_argument('--pcb',type=pathlib.Path,required=True);p.add_argument('--manifest',type=pathlib.Path,required=True);p.add_argument('--fpga-json',type=pathlib.Path,required=True);p.add_argument('--cpld-json',type=pathlib.Path,required=True);p.add_argument('--stage',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads(a.manifest.read_text());b=pcbnew.LoadBoard(str(a.pcb.resolve()));native={(f.GetReference(),p.GetNumber()):p.GetNetname() for f in b.GetFootprints() for p in f.Pads()}
fail=[];rows=m['rows'];seen=set()
for r in rows:
 key=(r['ref'],r['pin'])
 if key in seen:fail.append({'duplicate_pad':key})
 seen.add(key)
 if native.get(key)!=r['net']:fail.append({'pad':key,'pcb_net':native.get(key),'manifest_net':r['net']})
ports={}
for ref,path,top in [('U1',a.fpga_json,'p4000_v198_fpga_top'),('U20',a.cpld_json,'p4000_v198_cpld_top')]:
 ps=json.loads(path.read_text())['modules'][top]['ports'];expected={}
 for name,p in ps.items():
  for i in range(len(p['bits'])):expected[name if len(p['bits'])==1 else '%s[%d]'%(name,i)]=p['direction']
 actual={}
 for r in rows:
  if r['ref']!=ref:continue
  if ref=='U20':actual[r['port']]=r['direction']
  else:
   for key,direction in [('in_pin','input'),('out_pin','output'),('oe_pin','output')]:
    if r[key]:
     if r[key] in actual: fail.append({'duplicate_core_interface_pin':r[key]})
     actual[r[key]]=direction
 if ref=='U1':
  for name in ['clk100','cpu25','pll_locked','pll_reset_n']:expected.pop(name)
 ports[ref]={'expected':expected,'manifest':actual,'exact_match':actual==expected}
 if actual!=expected:fail.append({'port_coverage_or_direction':ref,'expected':expected,'actual':actual})
# Independent architectural BCM contract, checked through actual PCB nets.
for r in rows:
 if r['ref']!='U1':continue
 port=r['port'];g=None
 for name,start in [('PI_A',24),('PI_D',8),('PI_IPL_N',0)]:
  match=re.fullmatch(name+r'\[(\d+)\]',port)
  if match:g=start+int(match[1])
 if port in ['PI_RD','PI_WR','PI_RESET_REQUEST','PI_RESET_SENSE_N']:g={'PI_RD':6,'PI_WR':7,'PI_RESET_REQUEST':5,'PI_RESET_SENSE_N':4}[port]
 if g is not None and r['net']!='P32SRC_GPIO%d'%g:fail.append({'host_gpio_mismatch':r,'expected_bcm':g})
c=a.stage/'host/p4000_transport.h';v=a.stage/'rtl/p4000_protocol32_candidate.v';ct=c.read_text();vt=v.read_text();abi=[]
for cn,vn in [('P4000_ID','ABI_ID'),('P4000_ABI_DRAFT1','ABI_DRAFT'),('P4000_CAPS_DRAFT1','ABI_CAPS'),('P4000_CMD_ARM','CMD_ARM'),('P4000_CMD_DISARM','CMD_DISARM'),('P4000_CMD_ACK_RESULT','CMD_ACK_RESULT')]:
 cm=re.search(r'\b'+cn+r'\s*=\s*(0x[0-9a-fA-F]+|\d+)\b',ct);vm=re.search(r'\b'+vn+r"\s*=\s*16'h([0-9a-fA-F]+)\b",vt)
 cv=int(cm[1],0) if cm else None;vv=int(vm[1],16) if vm else None
 if cn=='P4000_CAPS_DRAFT1':
  # Host base mask remains backward compatible; explicit IACK is a separately
  # probed optional capability. Compare the declared full V198 feature set.
  for name in ['P4000_CAP_IACK','P4000_CAP_TAS','P4000_CAP_PINMAP_V200']:
   ext=re.search(r'\b'+name+r'\s*=\s*1u?\s*<<\s*(\d+)\b',ct)
   cv=cv | (1<<int(ext[1])) if cv is not None and ext else None
  cn='P4000_CAPS_DRAFT1 | P4000_CAP_IACK | P4000_CAP_TAS | P4000_CAP_PINMAP_V200'

 abi.append({'host':cn,'rtl':vn,'host_value':cv,'rtl_value':vv,'equal':cv is not None and cv==vv})
 if cv is None or cv!=vv:fail.append({'ABI_constant':abi[-1]})
# Schematic/PCB net alignment is separately checked by native --schematic-parity.
checks={'all_native_pad_nets_match':not any('pad' in x for x in fail),'no_duplicate_package_pads':len(seen)==len(rows),
 'top_port_coverage_and_direction_match':all(p['exact_match'] for p in ports.values()),'host_bcm_contract_matches':not any('host_gpio_mismatch' in x for x in fail),
 'host_rtl_abi_constants_match':all(x['equal'] for x in abi),'manifest_bound_to_exact_pcb':m['pcb_sha256']==sha(a.pcb)}
result={'schema':'pistorm4000.v198.independent_pin_abi.v1','checks':checks,'all_checks_pass':all(checks.values()),'failures':fail,'mapped_pads':len(rows),'ports':ports,'abi':abi,
 'sha256':{str(p.resolve()):sha(p) for p in [a.pcb,a.manifest,a.fpga_json,a.cpld_json,c,v]},'scope':'Native pad/net and elaborated fabric-port wiring plus numeric draft ABI; excludes physical vendor periphery placement, GPIO timing and PLL phase verification.'}
a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'checks':checks,'mapped_pads':len(rows)}));sys.exit(0 if result['all_checks_pass'] else 1)
