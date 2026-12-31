"""Prove clock-boundary equivalence, exercise asynchronous reset, and check mapped Efinix Q outputs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--design',type=Path,required=True)
parser.add_argument('--previous-adapter',type=Path,required=True)
parser.add_argument('--mapped',type=Path,required=True)
parser.add_argument('--previous-mapped',type=Path)
parser.add_argument('--runtime',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
args=parser.parse_args()
name='p4000_v149_da_pad_adapter'
adapter=args.design/'rtl/fpga_pad_adapter'/(name+'.v')
tb=Path(__file__).with_name('tb_latch_pads.sv')
tools=args.runtime.resolve()/'bin'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def drivers(path):
    module=json.loads(path.read_text())['modules']['p4000_v198_fpga_top']
    result={}
    for port in ['ADDR_LE','DA_OE']:
        pins=module['ports'][port]['bits']
        sources=[{'output':pin,'cell':c['type'],'driver':n,'parameters':c['parameters']}
                 for n,c in module['cells'].items() for pin,bits in c['connections'].items()
                 if c['port_directions'][pin]=='output' and set(bits)&set(pins)]
        if len(sources)!=1 or len(set(pins))!=1:raise ValueError('Expected a single source for '+port)
        result[port]=sources[0]
    return result
args.out.mkdir(parents=True,exist_ok=True)
mapped=drivers(args.mapped)
for port,source in mapped.items():
    if (source['cell'],source['output'])!=('EFX_FF','Q'):raise ValueError('Unexpected '+port+' driver '+str(source))
with tempfile.TemporaryDirectory() as temp:
    d=Path(temp);(d/'gold.v').write_text(args.previous_adapter.read_text().replace('module '+name+' ','module gold ',1))
    (d/'revised.v').write_text(adapter.read_text())
    script=f"""read_verilog -sv gold.v revised.v
chparam -set ENABLE_ADAPTER 1 gold
chparam -set ENABLE_ADAPTER 1 {name}
rename {name} gate
proc
opt
async2sync
equiv_make gold gate equiv
hierarchy -top equiv
opt_clean
equiv_simple -seq 4
equiv_induct -seq 4
equiv_status -assert
"""
    (d/'equiv.ys').write_text(script)
    eq=subprocess.run([tools/'yosys','-s','equiv.ys'],cwd=d,capture_output=True,text=True,check=True)
    (args.out/'rownowaznosc_Yosys.log').write_text(eq.stdout+eq.stderr)
    summary=re.search(r'Of those cells (\d+) are proven and (\d+) are unproven',eq.stdout)
    if not summary or int(summary[2]) or not int(summary[1]):raise ValueError('Missing formal coverage')
    subprocess.run([tools/'iverilog','-g2012','-s','tb_latch_pads','-o','pads.vvp','gold.v','revised.v',tb.resolve()],cwd=d,check=True)
    sim=subprocess.run([tools/'vvp','pads.vvp'],cwd=d,capture_output=True,text=True,check=True)
    (args.out/'reset_i_przerwanie.log').write_text(sim.stdout+sim.stderr)
result=dict(previous_adapter_sha256=sha(args.previous_adapter),revised_adapter_sha256=sha(adapter),
            mapped_sha256=sha(args.mapped),mapped_outputs=mapped,equiv_proven_points=int(summary[1]),
            equiv_unproven=0, simulator_result=sim.stdout.splitlines()[0],
            assumptions='Logic equivalence at clock boundaries with reset initialization. Async events checked separately. Mapped top is before placement and routing.',
            real_voltage_waveform_or_vendor_STA=False)
if args.previous_mapped:
    result['previous_mapped_outputs']=drivers(args.previous_mapped)
    result['previous_mapped_sha256']=sha(args.previous_mapped)
(args.out/'Rejestry_LE_DA_OE.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
