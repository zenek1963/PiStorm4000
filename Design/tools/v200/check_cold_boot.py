"""Run the production Pi boot code on a native GPIO/timer model and verify its PCB pinout."""
from pathlib import Path
import argparse, json, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
from hashlib import sha256

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--design',type=Path,required=True);p.add_argument('--netlist',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args(); d=a.design.resolve(); n=a.netlist.resolve()
sys.dont_write_bytecode=True;sys.path.insert(0,str(d/'host/boot_media'))
from cold_bundle import encode,decode,read_implementation
nets={x.get('name'):{(c.get('ref'),c.get('pin')) for c in x.findall('node')} for x in ET.parse(n).findall('.//nets/net')}
facts=json.loads((d/'evidence/v198/firmware/vendor_docs/t8q144_pin_facts.json').read_text())['rows']
vccio_pads = [pin for pin,row in facts.items() if row['resource'].startswith('VCCIO')]
assert len(vccio_pads)==12 and all(('U1',pin) in nets['P32SRC_VCC'] for pin in vccio_pads)
assert facts['143']['resource']=='VCCIO1E' and all(facts[str(pin)]['bank']=='BANK1E' for pin in range(135,139))
links={5:(14,29,None),6:(144,31,None),7:(3,26,None),10:(29,19,'CDI0'),14:(78,8,'CBUS0'),15:(79,10,'CBUS1'),
       17:(74,11,'TEST_N'),18:(80,12,'CBUS2'),22:(30,15,'CCK'),23:(32,16,'CSI'),24:(31,18,'SS_N'),27:(33,13,'CSO')}
for gpio,(u,j,func) in links.items():
    assert {('U1',str(u)),('JGPIO',str(j))}<=nets['P32SRC_GPIO'+str(gpio)]
    if func:assert facts[str(u)]['configuration_function']==func
assert {('D1','1')}<=nets['P32SRC_GPIO6'] and {('D1','2')}<=nets['P32SRC_GPIO7']
assert {('D1','3'),('U1','35'),('C23','1'),('R8','1')}==nets['P32SRC_CRESET']
assert {('R8','2'),('C23','2'),('R13','1'),('R337','2'),('R338','2')}<=nets['P32SRC_GND']
assert {('R13','2')}<=nets['P32SRC_GPIO24']
comp={x.get('ref'):x for x in ET.parse(n).findall('.//components/comp')}
assert any(x.get('name')=='dnp' for x in comp['R345'].findall('property'))
assert comp['D1'].findtext('value')=='BAT54C' and comp['R8'].findtext('value').lower().startswith(('1.5k','1k5','1.50k')) and comp['C23'].findtext('value').startswith('100nF')
# During reset/configuration these pins have a different function from user mode.
assert nets['P4_QUIESCENT_ACK']=={('U1','136'),('U20','24'),('R339','1'),('EXT','3')}
assert nets['P4_NEW_CYCLE_PERMIT']=={('U1','137'),('U24','6'),('R342','1'),('EXT','2')}
assert nets['P4_HOLD_REQ']=={('U1','135'),('U24','3'),('R341','1'),('EXT','1')}
assert nets['P4_FPGA_READY']=={('U1','138'),('U20','25'),('R338','1'),('EXT','4')}
assert all(facts[p]['configuration_function']==fn for p,fn in
           [('135','CDI14'),('136','NSTATUS'),('137','CBSEL0'),('138','CBSEL1')])
assert {('R338','2'),('R339','2'),('R342','2')}<=nets['P32SRC_GND']
rows=json.loads((d/'evidence/v198/firmware/PIN_MANIFEST.json').read_text())['rows']
assert any(r['port']=='PI_CONFIG_DONE' and r['ref']=='U1' and r['pin']=='33' and r['direction']=='output' for r in rows)
integration=(d/'host/integration/p4000_upstream_protocol.c').read_text()
cold=integration.split('void ps_setup_protocol(void)',1)[1].split('void ps_reset_state_machine',1)[0]
assert cold.index('p4000_fpga_configure(')<cold.index('p4000_gpio_init(')<cold.index('p4000_probe_and_arm(')
with tempfile.TemporaryDirectory() as temp:
    tmp=Path(temp);rom=bytearray(262144);rom[0]=0x57;rom[-1]=0x9a
    payload=encode(bytes.fromhex('963d'),rom);(tmp/'input').write_bytes(payload)
    assert decode(payload)==(bytes.fromhex('963d'),rom)
    for bad in (payload[:20],payload[:-1],payload+bytes(1),payload[:-1]+bytes(1)):
        try:decode(bad)
        except ValueError:pass
        else:raise ValueError('Malformed test container accepted')
    try:read_implementation(tmp,d)
    except FileNotFoundError:pass
    else:raise ValueError('Missing vendor run accepted')
    c=d/'tools/v200/test_fpga_boot.c'; driver=d/'host/p4000_fpga_boot.c'
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=undefined',
                    '-I',d/'host',driver,c,'-o',tmp/'check'],check=True)
    log=subprocess.check_output([tmp/'check',tmp/'input'],text=True).strip()
result={'result':log,'netlist_sha256':sha256(n.read_bytes()).hexdigest(),'verified_bcm':links,'all_12_VCCIO_pads':vccio_pads,'U1_135_to_138_bank':'BANK1E, VCCIO1E on U1.143, P32SRC_VCC 3.3 V',
        'fpga_loader_sha256':sha256(driver.read_bytes()).hexdigest(),
        'scenarios':['MSB first + 128 trailing clocks; GPIO reset and mode/pad ownership',
                     'CSO stuck high','CSO never high','timer stopped before POR release','CSO high before data','timer stopped inside data','missing payload',
                     'bad magic, both lengths, both CRCs, both FPGA bytes, first/last ROM byte, truncation, absent data'],
        'scope':'Production C loader on a native BCM GPIO/timer test double; no Efinity bitstream, hardware programming or board boot.'}
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(log)
