#!/usr/bin/env python3
"""Real host Cortex-A source compiled natively, FPGA/CPLD RTL, two physical-bus masters."""
import argparse
import importlib.util
import itertools
import json
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

def physical_paths(netlist):
    xml=ET.parse(netlist)
    nets={(p.get('ref'),p.get('pin')):n.get('name') for n in xml.findall('./nets/net') for p in n.findall('node')}
    def same(*pins):
        names={nets[tuple(p.split('.'))] for p in pins}
        if len(names)!=1: raise ValueError('Disconnected path '+str(pins))
        return names.pop()
    feed=[('R331.1','J400.14')]
    if nets.get(('J400','14'))=='KEL_5V_PIN014':
        series=xml.find('./components/comp[@ref="R375"]')
        assert series is not None and series.findtext('value')=='0R27'
        assert series.findtext('./fields/field[@name="MPN"]')=='ERJ3RQFR27V'
        assert nets[('R375','1')]=='KEL_5V_PIN014' and nets[('R375','2')]=='P32SRC_+5'
        feed=[('R331.1','R375.2'),('R375.1','J400.14')]
    groups={
        'BR connector to U20': [('J400.25','U22.13'),('U22.7','U20.6')],
        'BGACK connector to U20': [('J400.8','U22.15'),('U22.5','U20.7')],
        'input buffers enabled by PG': [('Q30.1','U20.99'),('Q30.2','U22.10','U24.7'),('Q30.3','R329.2','U22.1','U22.19','U23.1','U23.19','U24.1','U24.4'),('R329.1','U22.20','U23.20','U24.14')],
        'BG open-low driver': [('U20.32','Q39.1'),('Q39.3','U24.10','R330.2'),('R330.1','U24.14'),('Q39.2','Q38.3'),('Q38.1','U20.42'),('Q38.2','Q37.3'),('Q37.1','U20.99'),('Q37.2','U24.7','U24.9'),('U24.8','J400.105','R331.2'),*feed],
        'hold': [('U20.19','U24.2'),('U24.3','U1.135')],
        'permit': [('U20.20','U24.5'),('U24.6','U1.137')],
        'quiescence': [('U20.24','U1.136')],
        'FPGA ready': [('U20.25','U1.138')],
        'AS drain monitor': [('U23.13','J400.133'),('U23.7','U20.40')],
        'DS drain monitor': [('U23.15','J400.97'),('U23.5','U20.41')],
        'STERM drain monitor': [('J400.21','U30.3'),('U30.4','U20.11')],
        'DSACK drain monitors': [('U22.2','J400.91'),('U22.18','U20.16'),('U22.4','J400.1'),('U22.16','U20.12')]
    }
    return {path:[{'pads':pins,'net':same(*pins)} for pins in steps] for path,steps in groups.items()}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('design','runtime','netlist','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--smoke',action='store_true');p.add_argument('--mode',type=int,choices=(0,1,2),default=0,help='Smoke case only: late release, CPURST reset or invalid BGACK');p.add_argument('--pcb',type=Path)
    a=p.parse_args();design=a.design.resolve();here=Path(__file__).resolve().parent
    reference=design/'tools/v203/gpio_kel'
    spec=importlib.util.spec_from_file_location('gpio_reference',reference/'run.py');ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
    manifest=design/'evidence/v198/firmware/PIN_MANIFEST.json';pins=ref.check_header(a.netlist,manifest)
    h=ref.digest;bindings=physical_paths(a.netlist); project=design/'rtl/board_v198'
    fpga=project/'p4000_v198.xml';cpld=project/'p4000_v198_cpld.prj';ucf=project/'p4000_v198_cpld.ucf'
    import re
    cpld_ports=dict(re.findall(r'NET "(\w+)" LOC = "P(\d+)";',ucf.read_text()))
    assert all(cpld_ports[n]==str(pin) for n,pin in {'kel_br_n':6,'kel_bgack_n':7,'bg_assert':32,'fpga_hold_req':19,'fpga_new_cycle_permit':20,'fpga_quiescent_async':24,'kel_as_n':40,'kel_ds_n':41,'interface_enable':42}.items())
    native_rows={r['port']:r for r in json.loads(manifest.read_text())['rows'] if r['ref']=='U20'}
    assert all(native_rows[name]['pin']==pin for name,pin in cpld_ports.items())
    rtl=[(project/x.attrib['name']).resolve() for x in ET.parse(fpga).findall('.//{*}design_file')]
    rtl += [(project/shlex.split(s)[2]).resolve() for s in cpld.read_text().splitlines()]
    host=design/'host'
    driver=[host/(n+'.c') for n in ('p4000_gpio_backend','p4000_gpio_reset','p4000_transport','p4000_emu_boundary')]
    build_dir=host/'integration/experimental_build';receipt=build_dir/'BUILD_MANIFEST.json';m=json.loads(receipt.read_text());assert m['result']=='COMPILE_LINK_PASS'
    kernel=design/'production/SD_BOOT_REVIEW/Emu68.img';assert h(kernel)==m['artifacts']['Emu68.img']['sha256']
    for f in driver:assert h(f)==m['overlay_inputs'][f.relative_to(design).as_posix()] and f.name+'.obj' in (build_dir/'Emu68.map').read_text()
    derive=design/'tests/fpga_da_adapter/derive_mapping.py'
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp);board=work/'board.sv';mapping=work/'map.json'
        subprocess.run([sys.executable,derive,a.netlist,mapping],check=True,stdout=subprocess.DEVNULL)
        ref.build_board_model(json.loads(mapping.read_text()),board)
        # Copy the shared reference peer into its normal location relative to the
        # new C harness. This also allows running a candidate from outside Design.
        suite=work/'v204/dma';suite.mkdir(parents=True)
        old=work/'v203/gpio_kel';old.mkdir(parents=True)
        (old/'host.c').write_bytes((reference/'host.c').read_bytes())
        (suite/'dma_host.c').write_bytes((here/'dma_host.c').read_bytes())
        subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=undefined','-I',host,suite/'dma_host.c',*driver,'-o',work/'host'],check=True)
        tool=a.runtime.resolve()/'bin'
        subprocess.run([tool/'iverilog','-g2012','-s','tb_dma','-o',work/'sim',*rtl,here/'tb_dma.sv',board],check=True)
        results=[]
        for phase,reset in ([(1,a.mode)] if a.smoke else itertools.product((1,9,19,29,37),(0,1,2))):
            with subprocess.Popen([tool/'vvp','-i',work/'sim',f'+PHASE={phase}'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as vvp:
                try:
                    c=subprocess.run([work/'host',str(reset)],stdin=vvp.stdout,stdout=vvp.stdin,stderr=subprocess.PIPE,text=True,timeout=70)
                    vvp.stdin.close()
                    if c.returncode: raise RuntimeError(c.stderr+' '+vvp.stdout.read(2048).decode())
                    if vvp.wait(timeout=5):raise RuntimeError(vvp.stderr.read().decode())
                    result=json.loads(c.stderr);result['BR_offset_ns']=phase;results.append(result)
                finally:
                    if vvp.poll() is None:vvp.kill()
    ins=[fpga,cpld,ucf,derive,receipt,manifest,kernel,reference/'run.py',reference/'host.c',*rtl,*driver,*[d.with_suffix('.h') for d in driver]]
    pcb_hash=json.loads(manifest.read_text())['pcb_sha256']
    if a.pcb:assert h(a.pcb)==pcb_hash
    result={'pass':True,'netlist_sha256':h(a.netlist),'pin_manifest_pcb_sha256':pcb_hash,'host_image_sha256':h(kernel),'GPIO_pins_checked':pins,'arbitration_paths':bindings,'runs':results,'inputs_sha256':{f.relative_to(design).as_posix():h(f) for f in ins},'test_sha256':{f.name:h(f) for f in [here/'run.py',here/'tb_dma.sv',here/'dma_host.c']},'scope':'25 MHz ideal KEL clock, stable power, commissioning strap fitted, ideal buffers/switches and external test master, synchronous RAM target. Actual host driver units and RTL top-level projects. No full CPU/OS, Buster/Ramsey, analog pad delay or timing model.'}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(results))

if __name__=='__main__':main()
