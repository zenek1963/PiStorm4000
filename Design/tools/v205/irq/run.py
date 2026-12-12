#!/usr/bin/env python3
"""Real IRQ dispatcher and host transport over netlist-derived KEL, with explicit ARM CPU/MMU seams."""
import argparse
import csv
import hashlib
import importlib.util
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

def source_part(s, begin, end):
    assert s.count(begin) == 1 and s.count(end) == 1
    return s[s.index(begin):s.index(end,s.index(begin))]

def dispatch_test_source(src):
    flag=next(l for l in src.splitlines() if l.endswith('bool exception_context;'))
    context=source_part(src,'static struct p4000_emu_context context(', 'int p4000_cache_context_enter')
    fault=source_part(src,'void p4000_fault_enter(', 'void p4000_guest_start(')
    dispatch=source_part(src,'void p4000_dispatch_pending(', 'static struct p4000_emu_context access_context(')
    replacements={
        '__asm__ volatile("mrs %0,tpidr_el0":"=r"(sr));': 'sr=p4000_canonical_sr(state.SR);',
        'struct M68KState *ctx':'struct cpu_state *ctx',
        '*(volatile uint16_t *)(uintptr_t)plan.stack=plan.saved_sr;':'frame_write(plan.stack,2,plan.saved_sr);',
        '*(volatile uint32_t *)(uintptr_t)(plan.stack+2)=plan.saved_pc;':'frame_write(plan.stack+2,4,plan.saved_pc);',
        '*(volatile uint16_t *)(uintptr_t)(plan.stack+6)=plan.format_vector;':'frame_write(plan.stack+6,2,plan.format_vector);',
        '*(volatile uint32_t *)(uintptr_t)plan.vector_address':'vector_read(plan.vector_address)',
    }
    patched='\n'.join([flag,context,fault,dispatch])
    for before,after in replacements.items():
        assert patched.count(before)==1,before
        patched=patched.replace(before,after)
    return patched,replacements

def pin_paths(netlist,manifest):
    xml=ET.parse(netlist);nets={(p.get('ref'),p.get('pin')):n.get('name') for n in xml.findall('./nets/net') for p in n.findall('node')}
    # SN74LVC244A and SN74LVC2G34 input/output pairs are fixed by the fitted packages.
    pads={
        'BUS_IPL_N[0]':('U21.6','U21.14'),'BUS_IPL_N[1]':('U21.8','U21.12'),'BUS_IPL_N[2]':('U21.11','U21.9'),
        'BUS_AVEC_N':('U22.11','U22.9'),'BUS_BERR_N':('U22.8','U22.12'),
        'BUS_DSACK_N[0]':('U22.2','U22.18'),'BUS_DSACK_N[1]':('U22.4','U22.16'),'BUS_STERM_N':('U30.3','U30.4'),
    }
    rows={r['port']:r for r in json.loads(manifest.read_text())['rows'] if r['ref']=='U1'}
    parts={c.get('ref'):c.findtext('value') for c in xml.findall('./components/comp')}
    assert parts['U21']==parts['U22']=='SN74LVC244APW_TI' and parts['U30']=='SN74LVC2G34DBVR'
    expected_connector={'BUS_IPL_N[0]':'120','BUS_IPL_N[1]':'124','BUS_IPL_N[2]':'128',
                        'BUS_AVEC_N':'12','BUS_BERR_N':'29','BUS_DSACK_N[0]':'91',
                        'BUS_DSACK_N[1]':'1','BUS_STERM_N':'21'}
    bound={}
    for name,(source,receiver) in pads.items():
        row=rows[name];source_net=nets[tuple(source.split('.'))]
        kel,=[f'{r}.{p}' for (r,p),n in nets.items() if r=='J400' and n==source_net]
        assert kel=='J400.'+expected_connector[name]
        assert nets['U1',row['pin']]==nets[tuple(receiver.split('.'))]==row['net'],name
        bound[name]={'KEL':kel,'buffer_KEL_pad':source,'buffer_FPGA_pad':receiver,'U1_pad':row['pin'],'source_net':source_net,'FPGA_net':row['net']}
    return bound

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['design','pcb','netlist','runtime','output']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--scenario',type=int,choices=(0,1,2,3),help='Single diagnostic case. The full run is the default.')
    args=p.parse_args();d=args.design.resolve();h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
    suite=Path(__file__).resolve().parent;host=d/'host';src=host/'integration/p4000_upstream_protocol.c'
    ref=d/'tools/v203/gpio_kel';project=d/'rtl/board_v198'
    derive=d/'tests/fpga_da_adapter/derive_mapping.py';manifest=d/'evidence/v198/firmware/PIN_MANIFEST.json'
    ef=project/'p4000_v198.xml';prj=project/'p4000_v198_cpld.prj'
    rtl=[(project/f.get('name')).resolve() for f in ET.parse(ef).findall('.//{*}design_file')]+[(project/shlex.split(l)[2]).resolve() for l in prj.read_text().splitlines()]
    driver=[host/(n+'.c') for n in ['p4000_gpio_backend','p4000_gpio_reset','p4000_transport','p4000_emu_boundary','p4000_irq_frame']]
    bm=host/'integration/experimental_build/BUILD_MANIFEST.json';receipt=json.loads(bm.read_text())
    for f in [src,*driver,*[f.with_suffix('.h') for f in driver]]:assert h(f)==receipt['overlay_inputs'][f.relative_to(d).as_posix()],f
    kernel=d/'production/SD_BOOT_REVIEW/Emu68.img';assert h(kernel)==receipt['artifacts']['Emu68.img']['sha256']
    assert b'V205 ENGINEERING HOLD' in kernel.read_bytes()
    assert h(args.pcb)==json.loads(manifest.read_text())['pcb_sha256']
    spec=importlib.util.spec_from_file_location('gpio_ref',ref/'run.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
    pins=base.check_header(args.netlist,manifest);bound=pin_paths(args.netlist,manifest)
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp);shim=work/'v205/irq';shim.mkdir(parents=True);old=work/'v203/gpio_kel';old.mkdir(parents=True)
        code,seams=dispatch_test_source(src.read_text());(shim/'dispatch.inc').write_text(code)
        shutil.copyfile(suite/'irq_host.c',shim/'irq_host.c');shutil.copyfile(ref/'host.c',old/'host.c')
        subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-fsanitize=undefined','-I',host,shim/'irq_host.c',*driver,'-o',work/'host'],check=True)
        subprocess.run([sys.executable,derive,args.netlist,work/'map.json'],check=True,stdout=subprocess.DEVNULL)
        base.build_board_model(json.loads((work/'map.json').read_text()),work/'board.sv')
        top=(ref/'tb_gpio_kel.sv').read_text().split('// A tiny substitute',1)[0].replace('module tb_gpio_kel;','module tb_irq;')
        (work/'test.sv').write_text(top+(suite/'target.sv').read_text())
        tool=args.runtime.resolve()/'bin';subprocess.run([tool/'iverilog','-g2012','-s','tb_irq','-o',work/'sim',*rtl,work/'test.sv',work/'board.sv'],check=True)
        results=[]
        for number in (range(4) if args.scenario is None else [args.scenario]):
            trace=work/f'cycles-{number}.csv'
            with subprocess.Popen([tool/'vvp','-i',work/'sim',f'+CYCLE_LOG={trace}'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as sim:
                try:
                    cli=subprocess.run([work/'host',str(number)],stdin=sim.stdout,stdout=sim.stdin,stderr=subprocess.PIPE,text=True,timeout=200)
                    sim.stdin.close()
                    if cli.returncode:raise RuntimeError(cli.stderr+' '+sim.stdout.read(2048).decode()+' '+sim.stderr.read(1024).decode())
                    if sim.wait(timeout=8):raise RuntimeError(sim.stderr.read().decode())
                    record=json.loads(cli.stderr)
                    with trace.open() as observations:
                        cycles=list(csv.DictReader(observations))
                    assert sum(c['FC']=='7' for c in cycles)==record['physical_IACKs']
                    assert len(cycles)==sum(record[k] for k in ('physical_IACKs','KEL_stack_writes','KEL_vector_loads','frame_memory_BERR'))
                    record['KEL_cycles_at_target_response']=cycles
                    results.append(record)
                finally:
                    if sim.poll() is None:sim.kill()
    linked=[src,*driver,*[f.with_suffix('.h') for f in driver],*rtl,ef,prj,kernel,bm,manifest,derive,ref/'run.py',ref/'host.c',ref/'tb_gpio_kel.sv']
    out={'pass':True,'pcb_sha256':h(args.pcb),'netlist_sha256':h(args.netlist),'IMG_sha256':h(kernel),'GPIO_checked':pins,
         'KEL_pin_paths':bound,'tests':results,'host_dispatch_seams':seams,
         'inputs_sha256':{f.relative_to(d).as_posix():h(f) for f in linked},'test_sha256':{f.name:h(f) for f in [suite/'irq_host.c',suite/'target.sv',suite/'run.py']},
         'scope':'Native C dispatch and fault routines, local BCM GPIO model and full FPGA/CPLD RTL with ideal 25/100 MHz clocks. Four MMU accesses from guest pointers are explicitly routed through the physical host boundary, system-register/critical-section operations are simulated. KEL response sources and guest stack/VBR target are models. Separate final ELF/IMG inspection checks compiler scheduling across the real volatile guest accesses.'}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps([{k:v for k,v in row.items() if k!='KEL_cycles_at_target_response'} for row in results]))
if __name__=='__main__':main()
