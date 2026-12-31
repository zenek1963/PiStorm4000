#!/usr/bin/env python3
"""Exercise production Emu68 transport C against the two RTL tops via GPIO."""
import argparse
import hashlib
import json
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_board_model(mapping, path):
    lines = [
        'module p4000_v149_netlist_board_model(inout wire [31:0] DA,',
        'output wire [31:0] KEL_A,inout wire [31:0] KEL_D,',
        'input wire ADDR_LE,addr_enable,data_enable);',
        'reg [31:0] latched;',
        'always @(DA or ADDR_LE) if(ADDR_LE) begin',
    ]
    for row in mapping['rows']:
        if row['logical_bus'] == 'A':
            lines.append('latched[{logical_bit}]<=DA[{legacy_da_bit}];'.format(**row))
    lines += ['end', "assign #2 KEL_A=addr_enable ? latched : 32'bz;"]
    for row in mapping['rows']:
        if row['logical_bus'] == 'D':
            lines.append('tranif1 d{logical_bit}(DA[{legacy_da_bit}],KEL_D[{logical_bit}],data_enable);'.format(**row))
    path.write_text('\n'.join(lines + ['endmodule', '']))


def check_header(netlist, manifest_file):
    # Raspberry Pi 40-pin header, physical pin indexed by native BCM GPIO.
    # https://www.raspberrypi.com/documentation/computers/raspberry-pi.html
    header = [27,28,3,5,7,29,31,26,24,21,19,23,32,33,8,10,36,11,12,35,38,40,15,16,18,22,37,13]
    nets = {n.get('name'):{(p.get('ref'),int(p.get('pin'))) for p in n.findall('node')}
            for n in ET.parse(netlist).findall('./nets/net')}
    rows = {r['port']:r for r in json.loads(manifest_file.read_text())['rows'] if r['ref']=='U1'}
    ports = {4:'PI_RESET_SENSE_N',5:'PI_RESET_REQUEST',6:'PI_RD',7:'PI_WR'}
    ports.update({i:f'PI_IPL_N[{i}]' for i in range(3)})
    ports.update({8+i:f'PI_D[{i}]' for i in range(16)})
    ports.update({24+i:f'PI_A[{i}]' for i in range(3)})
    for bcm,port in ports.items():
        row = rows[port]
        net = f'P32SRC_GPIO{bcm}'
        assert row['net']==net and {('JGPIO',header[bcm]),('U1',int(row['pin']))}<=nets[net], port
    return len(ports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('design', 'runtime', 'netlist', 'output'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--expect-v202-negative',action='store_true',
                        help='Run the V202 master as a negative control; require missing BERR detail')
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    design = args.design.resolve()
    runtime = args.runtime.resolve() / 'bin'
    netlist = args.netlist.resolve()
    host = design / 'host'
    project = design / 'rtl/board_v198'
    efinity = project / 'p4000_v198.xml'
    ise = project / 'p4000_v198_cpld.prj'
    rtl = [(project / x.attrib['name']).resolve() for x in ET.parse(efinity).findall('.//{*}design_file')]
    rtl += [(project / shlex.split(line)[2]).resolve() for line in ise.read_text().splitlines()]
    driver = [host / name for name in ('p4000_gpio_backend.c','p4000_gpio_reset.c','p4000_transport.c','p4000_emu_boundary.c')]
    derive = design/'tests/fpga_da_adapter/derive_mapping.py'
    host_entry = host/'integration/p4000_upstream_protocol.c'
    pin_manifest = design/'evidence/v198/firmware/PIN_MANIFEST.json'
    checked_pins = check_header(netlist,pin_manifest)
    production_image = design/'production/SD_BOOT_REVIEW/Emu68.img'
    build_dir = host/'integration/experimental_build'
    elf_map = build_dir/'Emu68.map'
    build_manifest = build_dir/'BUILD_MANIFEST.json'
    receipt = json.loads(build_manifest.read_text())
    assert receipt['result']=='COMPILE_LINK_PASS'
    for name, metadata in receipt['artifacts'].items():
        assert digest(build_dir/name)==metadata['sha256'] and (build_dir/name).stat().st_size==metadata['bytes'], name
    assert digest(production_image)==receipt['artifacts']['Emu68.img']['sha256']
    for unit in [*driver,*[f.with_suffix('.h') for f in driver],host_entry]:
        assert digest(unit)==receipt['overlay_inputs'][unit.relative_to(design).as_posix()], unit
    if args.expect_v202_negative:
        assert digest(production_image)=='69f12ae5edfbfa785274df5111ec833b20295d77d0347b855895eb868d8de0c0'
    else:
        assert any(tag in production_image.read_bytes() for tag in (b'V203 ENGINEERING HOLD', b'V205 ENGINEERING HOLD'))

    for f in driver:
        assert f.name+'.obj' in elf_map.read_text(), f
    inputs = [*driver,*[f.with_suffix('.h') for f in driver],host_entry,elf_map,production_image,derive,efinity,ise,pin_manifest,build_manifest,*rtl]
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)
        subprocess.run([sys.executable,derive,netlist,dest/'map.json'],check=True,stdout=subprocess.DEVNULL)
        board_model = dest/'netlist_board_model.sv'
        build_board_model(json.loads((dest/'map.json').read_text()),board_model)
        subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=undefined',
                        '-I',host,here/'host.c',*driver,'-o',dest/'host'],check=True)
        subprocess.run([runtime/'iverilog','-g2012','-s','tb_gpio_kel','-o',dest/'sim',
                        *rtl,here/'tb_gpio_kel.sv',board_model],check=True)
        injection_cases = None
        if not args.expect_v202_negative:
            subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fsanitize=undefined',
                            '-I',host,'-I',design/'tests/bus_contract',here/'test_fast_fault.c',
                            host/'p4000_transport.c','-o',dest/'fast'],check=True)
            injection_cases = int(subprocess.check_output([dest/'fast'],text=True))
            assert injection_cases==54
        with subprocess.Popen([runtime/'vvp','-i',dest/'sim'],stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE) as fpga:
            try:
                native = subprocess.run([dest/'host',str(int(args.expect_v202_negative))],stdin=fpga.stdout,stdout=fpga.stdin,
                                        stderr=subprocess.PIPE,text=True,timeout=160)
                fpga.stdin.close()
                if native.returncode:
                    print(native.stderr, file=sys.stderr)
                    print(fpga.stdout.read(2048).decode(),file=sys.stderr)
                    raise RuntimeError('Native host exit code '+str(native.returncode))
                if fpga.wait(timeout=10):
                    raise RuntimeError('RTL failed: '+fpga.stderr.read().decode())
            finally:
                if fpga.poll() is None: fpga.kill()
        result = {'pass':True,'expected_V202_negative_control':args.expect_v202_negative,
                  'JGPIO_to_U1_checked_pins':checked_pins,'register_injection_cases':injection_cases,
                  'tests':json.loads(native.stderr),
                  'scope':'Compiled host boundary/transport/GPIO C with a simulated local BCM peripheral and FPGA+CPLD RTL. Synthetic ROM/RAM/DSACK/BERR target, released reset, stable clocks, commissioning strap enabled. No full-system, vendor fit, or PCB timing claim.',
                  'netlist_sha256':digest(netlist),'input_sha256':{p.relative_to(design).as_posix():digest(p) for p in inputs},
                  'test_sha256':{p.name:digest(p) for p in (here/'host.c',here/'tb_gpio_kel.sv',here/'run.py',here/'test_fast_fault.c')}}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result['tests']))


if __name__ == '__main__':
    main()
