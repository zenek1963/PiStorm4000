#!/usr/bin/env python3
"""Re-derive DA permutation from KiCad netlist and explicit A4000D Rev.B KEL table.

Pin numbers were compared with CN651 on the A4000 Desktop Rev.B motherboard
and Commodore A4000 Hardware Developer Notes, section 12.9.
Channel pin pairs follow TI SCAS300S / SCDS133A, opened 2026-11-01.
"""
from pathlib import Path
from xml.etree import ElementTree as ET
import hashlib, json, re, argparse

KEL_A = [
    36, 40, 44, 48, 52, 56, 60, 64,
    33, 37, 41, 45, 49, 53, 57, 61,
    65, 69, 73, 77, 81, 85, 89, 93,
    68, 72, 76, 80, 84, 88, 92, 96,
]
KEL_D = [
    172, 176, 180, 184, 188, 192, 196, 200,
    168, 164, 160, 156, 152, 148, 144, 140,
    169, 173, 177, 181, 185, 189, 193, 197,
    165, 161, 157, 153, 149, 145, 141, 137,
]
PAIRS = {a:b for a,b in [(2,3),(4,5),(6,7),(8,9),(10,11),(14,15),(16,17),(18,19),(20,21),(22,23)]}
PAIRS.update({v:k for k,v in list(PAIRS.items())})

def derive_power_route(netlist):
    """Require the actual PG ECO, not a testbench-only ideal connection."""
    root=ET.parse(netlist).getroot()
    nets={n.attrib['name']:set((x.attrib['ref'],int(x.attrib['pin'])) for x in n.findall('node'))
          for n in root.findall('./nets/net')}
    bypad={pad:name for name,pads in nets.items() for pad in pads}
    values={c.attrib['ref']:c.findtext('value') for c in root.findall('./components/comp')}
    checks=[]
    def check(label,condition):
        checks.append({'check':label,'pass':bool(condition)})
        assert condition,label
    def resistor_value(ref):
        return re.split(r'[_\s]+',values.get(ref,''))[0]
    check('U1.139 is P4_FPGA_POWER_GOOD',bypad.get(('U1',139))=='P4_FPGA_POWER_GOOD')
    check('EXT.5 shares input-only PG',bypad.get(('EXT',5))=='P4_FPGA_POWER_GOOD')
    check('R370 is 1k',resistor_value('R370') in ['1k','1k0','1000'])
    check('R371 is 100k',resistor_value('R371') in ['100k','100k0','100000'])
    check('R327 is 4.7k',resistor_value('R327') in ['4.7k','4k7','4700'])
    check('R328 is 100k',resistor_value('R328') in ['100k','100k0','100000'])
    check('R370 joins PG source to FPGA branch',
          set(bypad.get(('R370',i)) for i in [1,2])=={'P4_HW_POWER_GOOD','P4_FPGA_POWER_GOOD'})
    check('R371 pulls FPGA branch to GND',
          set(bypad.get(('R371',i)) for i in [1,2])=={'P4_FPGA_POWER_GOOD',bypad[('U1',1)]})
    check('U1 BANK1E VCCIO pin143 is on the board IO rail',bypad.get(('U1',143))=='P32SRC_VCC')
    check('R327 pulls PG to the same FPGA IO bank rail',
          set(bypad.get(('R327',i)) for i in [1,2])=={'P4_HW_POWER_GOOD',bypad[('U1',143)]})
    pg_resistors={ref for name in ['P4_HW_POWER_GOOD','P4_FPGA_POWER_GOOD']
                  for ref,pin in nets.get(name,set()) if re.fullmatch(r'R\d+',ref)}
    check('PG resistor network has no extra pull-up and R328 returns to local GND',
          pg_resistors=={'R327','R328','R370','R371'} and
          set(bypad.get(('R328',i)) for i in [1,2])=={'P4_HW_POWER_GOOD',bypad[('U1',1)]})
    if values.get('U25') in ['TPS386596L33DGKR_TI','TPS386596L33DGKR']:
        topology='legacy_TPS386596_with_added_FPGA_PG'
        expected_mpn={'U12':'AMS1117-3.3','U13':'AMS1117-1.2','U25':values['U25'],
                      'U26':None,'U27':None,'U28':None}
        source_pins={('U25',6),('U20',99)}
        supervisors={'U25':values['U25']}
    elif values.get('U25')=='TPS3703A7330DSER':
        topology='V149_power_ECO_TPS3703_dual_supervisor'
        expected_mpn={'U12':'TPS7A9101DSKR','U13':'TPS7A9101DSKR','U25':'TPS3703A7330DSER',
                      'U26':'TPS3703A4110DSER','U27':'TPS3703A4330DSER','U28':'SN74LVC1G17DBVR'}
        source_pins={('U25',4),('U27',4),('U20',99)}
        supervisors={ref:values.get(ref) for ref in ['U25','U26','U27']}
        # U25.6 is MR in the revised design, not the former PG output.
        assert bypad.get(('U25',6))!='P4_HW_POWER_GOOD','V149 U25.6 MR must not be mistaken for legacy PG'
    else:
        raise AssertionError('Unknown PG supervisor topology: '+str({ref:values.get(ref) for ref in ['U25','U27']}))
    check('Exact LDO and supervisor MPNs match the recognized topology',
          all(values.get(ref)==mpn for ref,mpn in expected_mpn.items()))
    check('PG source reaches recognized supervisor outputs and CPLD U20.99',
          source_pins <= nets.get('P4_HW_POWER_GOOD',set()))
    return {'status':'PASS_ACTUAL_NETLIST_PG_ROUTE','checks':checks,
            'actual_resistor_values':{ref:values[ref] for ref in ['R327','R328','R370','R371']},
            'source_topology':topology,'supervisors':supervisors,
            'expected_power_MPNs':expected_mpn,'actual_power_MPNs':{ref:values.get(ref) for ref in expected_mpn},
            'PG_output_and_CPLD_pins':sorted([list(x) for x in source_pins]),
            'pin139':{'gpio':'GPIOL_68','bank':'1E','region':'L2','direction':'input_only',
                      'not_a_global_CTRL_pin':True},
            'official_pinout':{'url':'https://www.efinixinc.com/support/docsdl.php?pn=T8-PINOUT&s=ef',
                              'revision':'3.4','sha256':'48f977dd2c34d8735b522cdb38b98d5b2ce9815b9009b1fd41810dfc8a6018e5'},
            'limitations':['Netlist continuity only; RC, thresholds, power sequencing and fitter reset routing remain separate qualifications.',
                           'EXT.5 is no longer a spare; an external driver on EXT.5 is forbidden by this candidate pin contract.']}

def derive(netlist):
    root=ET.parse(netlist).getroot()
    nets={n.attrib['name']:[(x.attrib['ref'],int(x.attrib['pin'])) for x in n.findall('node')]
          for n in root.findall('./nets/net')}
    bypad={pad:name for name,pads in nets.items() for pad in pads}
    values={c.attrib['ref']:c.findtext('value') for c in root.findall('./components/comp')}
    rows=[]
    for bus,kelpins in [('A',KEL_A),('D',KEL_D)]:
        for bit,kelpin in enumerate(kelpins):
            name=bypad['J400',kelpin]
            if bus=='A':
                endpoints=[(ref,pin) for ref,pin in nets[name] if ref in ['U8','U9','U10','U11'] and 12<=pin<=19]
                assert len(endpoints)==1,(bus,bit,endpoints)
                ref,pin=endpoints[0]; assert values[ref]=='SN74LVC573APWR_TI',values[ref]
                inputpin=21-pin
            else:
                endpoints=[(ref,pin) for ref,pin in nets[name] if ref in ['U2','U3','U4','U5'] and pin in PAIRS]
                assert len(endpoints)==1,(bus,bit,endpoints)
                ref,pin=endpoints[0]; assert values[ref]=='SN74CBTD3384CPWR_TI',values[ref]
                inputpin=PAIRS[pin]
            danet=bypad[ref,inputpin]
            m=re.fullmatch(r'P32SRC_DA(\d+)',danet);assert m,(bus,bit,danet)
            da=int(m.group(1))
            fpga=[pin for ref,pin in nets[danet] if ref=='U1'];assert len(fpga)==1
            rows.append({'logical_bus':bus,'logical_bit':bit,'kel_pin':kelpin,
                         'legacy_da_bit':da,'fpga_pad':fpga[0],
                         'channel_ref':ref,'channel_kel_side_pin':pin,'channel_da_side_pin':inputpin})
    for bus in ['A','D']:
        assert sorted(x['legacy_da_bit'] for x in rows if x['logical_bus']==bus)==list(range(32))
    control={('U1',89):'P32SRC_ADDR_LE',('U1',90):'P32SRC_ADDR_OE',
             ('U1',92):'P32SRC_HIZ_DATA',('U1',93):'P32SRC_HIZ_CTRL',
             ('U1',135):'P4_HOLD_REQ',('U1',137):'P4_NEW_CYCLE_PERMIT',
             ('U1',136):'P4_QUIESCENT_ACK',('U1',138):'P4_FPGA_READY'}
    for key,expected in control.items():assert bypad[key]==expected,(key,bypad[key],expected)
    # The generated model shares one LE and one enable per address/data
    # bank. Prove these are actual netlist bindings, not ideal testbench ties.
    gate_bindings=[]
    for ref in ['U8','U9','U10','U11']:
        for pin,expected in [(11,bypad['U1',89]),(1,'P4_ADDR_BANK_OE_N')]:
            assert bypad[ref,pin]==expected,(ref,pin,bypad[ref,pin],expected)
            gate_bindings.append({'ref':ref,'pin':pin,'net':expected,'role':'latch_LE' if pin==11 else 'address_OE_n'})
    used_data_gates=sorted({(row['channel_ref'],1 if min(row['channel_kel_side_pin'],row['channel_da_side_pin'])<=11 else 13)
                           for row in rows if row['logical_bus']=='D'})
    for ref,pin in used_data_gates:
        assert bypad[ref,pin]=='P4_DATA_BANK_OE_N',(ref,pin,bypad[ref,pin])
        gate_bindings.append({'ref':ref,'pin':pin,'net':bypad[ref,pin],'role':'used_data_channel_OE_n'})
    for fpga,cpld in [(90,28),(92,29),(93,30)]:
        assert bypad['U1',fpga]==bypad['U20',cpld],(fpga,cpld)
        gate_bindings.append({'fpga_pad':fpga,'cpld_pad':cpld,'net':bypad['U1',fpga],'role':'request_link'})
    return {'netlist':str(netlist),'netlist_sha256':hashlib.sha256(Path(netlist).read_bytes()).hexdigest(),
            'status':'PASS_NETLIST_PERMUTATION_AND_CONTROL_MAP','rows':rows,
            'bijective_address_bits':32,'bijective_data_bits':32,'control_endpoints_checked':8,
            'model_gate_bindings_checked':len(gate_bindings),'model_gate_bindings':gate_bindings,
            'sources':[
             {'url':'https://www.ti.com/lit/ds/symlink/sn74lvc573a.pdf','revision':'SCAS300S, May 2014','role':'latch pins and transparent LE behavior'},
             {'url':'https://www.ti.com/lit/ds/symlink/sn74cbtd3384c.pdf','revision':'SCDS133A, October 2003','role':'bidirectional switch and paired channel pins'},
             {'url':'https://www.amigawiki.org/dnl/schematics/A4000_Rb.pdf#page=12','role':'CN651 physical A4000D Rev.B slot pad numbers'},
             {'url':'https://amiga.net.au/files/Tech_Amiga/Commodore_A4000-A3000_Hardware_Developer_Notes_v1.11_ocr.pdf','role':'section 12.9, physical local bus connector pinout'}],
            'limitations':['Netlist paths do not prove routed copper or hardware bit levels.',
                           'No vendor peripheral pin assignment or Efinix fit is produced.',
                           'Physical pin numbering was checked against the Rev.B CN651 schematic. Hardware voltage levels and timing require measurements.']}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('netlist',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    data=derive(a.netlist);a.output.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({k:v for k,v in data.items() if k not in ['rows','sources','limitations']},indent=2))
