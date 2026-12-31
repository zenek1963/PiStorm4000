"""Screen the clocked FPGA-to-573 interface and synchronous /STERM input using native PCB paths."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from xml.etree import ElementTree


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def bounds(path):
    low, high = path['screen_low_ns'], path['screen_high_ns']
    if not path['connected'] or not (0 < low <= high and math.isfinite(high)):
        raise ValueError('Missing copper delay bounds for ' + str((path['source'], path['receiver'])))
    return low, high


def path_sum(paths, pairs):
    indexed = {(p['source'], p['receiver']): p for p in paths}
    lows, highs = zip(*(bounds(indexed[pair]) for pair in pairs))
    return sum(lows), sum(highs)


def cold_latch(netlist, bom, pinmap):
    nets={n.get('name'):{f"{p.get('ref')}.{p.get('pin')}" for p in n.findall('node')}
          for n in ElementTree.parse(netlist).findall('.//nets/net')}
    latch_refs=('U8','U9','U10','U11')
    full={'P32SRC_ADDR_LE':{'U1.89',*(r+'.11' for r in latch_refs)},
          'P4_ADDR_BANK_OE_N':{'R18.1','Q32.3',*(r+'.1' for r in latch_refs)},
          'P4_ADDR_STACK_0':{'Q31.3','Q32.2'},
          'P4_ADDR_ENABLE':{'U20.33','Q32.1','R332.1'},
          'P4_COMMISSION_ARM':{'U20.39','R337.1','R345.2'},
          'P4_FPGA_READY':{'U20.25','U1.138','R338.1','EXT.4'},
          'P32SRC_GPIO24':{'U1.31','R13.2','JGPIO.18'}}
    for name, expected in full.items():
        if nets[name]!=expected:raise ValueError('Cold-start latch connections changed: '+name)
    shared={'P4_HW_POWER_GOOD':{'Q31.1','U20.99'},
            'P32SRC_GND':{'Q31.2','R13.1','R332.2','R337.2','R338.2'},
            'P32SRC_VCC':{'R18.2','R345.1',*(r+'.20' for r in latch_refs)}}
    for name, expected in shared.items():
        if not expected.issubset(nets[name]):raise ValueError('Missing cold-start bias connection: '+name)
    for ref in ('R13','R18','R332','R337','R338'):
        if bom[ref]['Value']!='1k' or bom[ref]['DNP'].lower()!='false':raise ValueError('Cold-start bias changed: '+ref)
    if (bom['R345']['DNP'].lower()!='true' or pinmap['ADDR_LE']['resource']!='GPIOR_129_CTRL10' or
            pinmap['FPGA_READY']['configuration_function']!='CBSEL1'):
        raise ValueError('Changed commissioning jumper or configuration pin function')
    return dict(LE='U1.89 is a user GPIO; weak pull-up before configuration completes. Four active-high LE inputs, no external pull-down.',
                bank_OE='U8/U9/U10/U11 pin 1. R18 1k to their VCC. Q31-Q32 must both conduct to drive OE low.',
                lower_gate='Q31.1 HW_POWER_GOOD',upper_gate='Q32.1 U20.33 ADDR_ENABLE; R332 1k to GND.',
                commissioning='U20.39, R337 1k to GND, R345 DNP; READY U20.25 / U1.138 CBSEL1, R338 1k to GND.',
                configuration_mode='SPI passive requested via R13 1k to GND on SS_N (U1.31 / JGPIO.18); sampled on CRESET_N release.',
                expected='With nominal rails, inactive enable and an undriven commissioning header, OE high isolates the address outputs even while the latch is transparent.',
                measurement_required='Observe CRESET_N, CDONE, ADDR_LE and the bank OE pins through first power application, configuration, entry to user mode and reconfiguration.',
                measured_on_hardware=False)


def sterm_screen(clock, data, phase):
    # Motorola MC68030EC/D, electrical characteristics, parameters 60/61 at 25 MHz.
    # Independent TI tpd extremes bound clock-vs-STERM even without channel skew data.
    cases = []
    for temperature, low, high in [('-40..85 C', 1.4, 4.1), ('-40..125 C', 1.2, 4.6)]:
        valid_by = -2.0 + data[1] + high - clock[0] - low
        remains_until = 8.0 + data[0] + low - clock[1] - high
        cases.append(dict(U30_temperature=temperature, U30_tpd_min_max_ns=[low, high],
                          latest_data_valid_ns=valid_by, earliest_end_of_data_valid_ns=remains_until,
                          setup_allowance_ns=phase-valid_by, hold_allowance_ns=remains_until-phase))
    return dict(reference='Clock crossing at U1.124. Assume KEL presents MC68030 25 MHz synchronous input times.',
                bus_setup_hold_ns=[2.0, 8.0], clock_copper_low_high_ns=clock,
                sterm_copper_low_high_ns=data, nominal_fabric_sample_ns=phase,
                cases=cases, assumed_U30_load_pF=50, assumed_U30_edge_ns_at_most=2.5,
                remaining=['Motherboard clock and STERM skew at KEL, threshold and SI',
                           'Unequal actual U30 loads and rise/fall times',
                           'U1 pad-to-register delay and register setup/hold, clock insertion and PLL phase error/jitter',
                           'STA for cpu25 phase marker and actual receiving FF enable window'])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--design', type=Path, required=True)
    ap.add_argument('--cam', type=Path, required=True)
    ap.add_argument('--pcb', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args=ap.parse_args()
    evidence=args.design/'evidence/v198/firmware'
    generic=evidence/'p4000_v198_fpga_top_generic.json'
    netlist=read(generic)
    pins=read(evidence/'PIN_MANIFEST.json')
    traces=args.cam/'SIGNAL_PATHS/SOURCE_RECEIVER_PATHS.json'
    paths=read(traces)
    pcb_sha=digest(args.pcb)
    if pcb_sha!=paths['pcb_sha256'] or pcb_sha!=pins['pcb_sha256']:
        raise ValueError('PCB, extracted copper paths and firmware pin manifest must belong to the same board')
    build=read(evidence/'GENERIC_BUILD_RESULT.json')
    adapter='rtl/fpga_pad_adapter/p4000_v149_da_pad_adapter.v'
    if adapter not in build['sources'] or build['tops']['p4000_v198_fpga_top']['generic_proc_opt_check']!='PASS':
        raise ValueError('Missing current FPGA synthesis evidence')
    for source, expected_hash in build['sources'].items():
        if digest(args.design/source)!=expected_hash:
            raise ValueError('Stale synthesis record for '+source)
    bom_path=args.cam/'ASSEMBLY_REVIEW/BOM_PROCUREMENT_FULL.csv'
    cam_index=args.cam/'OUTPUT_SHA256.json'
    verified=read(cam_index)
    if verified['source_pcb_sha256']!=pcb_sha:
        raise ValueError('CAM index is for a different board')
    schem=args.cam/'SIGNAL_PATHS/schematic-netlist.xml'
    for path in (traces, bom_path, schem):
        if verified['files'][path.relative_to(args.cam).as_posix()]!=digest(path):
            raise ValueError('CAM artifact changed after generation: '+path.name)
    with bom_path.open() as f:
        bom={r['Reference']:r for r in csv.DictReader(f)}
    for ref in ('U8','U9','U10','U11','U30'):
        expected='SN74LVC2G34DBVR' if ref=='U30' else 'SN74LVC573APWR'
        if bom[ref]['MPN']!=expected or bom[ref]['DNP'].lower()!='false':
            raise ValueError('Characterized component does not match fitted BOM: '+ref)
    pll=pins['pll']
    period=1000*pll['CLKOUT1_DIV']/pll['postdivider_mhz']
    if pll['CLKOUT1_PIN']!='clk100' or period!=10 or pll['CLKOUT0_PIN']!='cpu25' or pll['reference_mhz']!=25 or pll['CLKOUT1_PHASE']!=90:
        raise ValueError('This timing analysis covers the 25/100 MHz, +90-degree board profile')
    phase=period*pll['CLKOUT1_PHASE']/360
    adapters=[m for n,m in netlist['modules'].items() if n.endswith('\\p4000_v149_da_pad_adapter')]
    if len(adapters)!=1:raise ValueError('Expected one elaborated pad-adapter instance')
    pars={k:int(v,2) for k,v in adapters[0]['parameter_default_values'].items()}
    if pars['ENABLE_ADAPTER']!=1:raise ValueError('Address adapter is disabled')
    setup_launch=(pars['SETUP_TICKS']+pars['LE_HIGH_TICKS'])*period
    high_launch=pars['LE_HIGH_TICKS']*period
    hold_launch=pars['HOLD_TICKS']*period
    pinmap={p['port']:p for p in pins['rows'] if p['ref']=='U1'}
    le={r['receiver'].split('.')[0]:r for r in paths['ADDR_LE_paths']}
    if set(le)!={'U8','U9','U10','U11'}:raise ValueError('Invalid latch bank set')
    channels=[]
    for item in paths['bus_paths']:
        if item['logical_bus']!='A':continue
        bit=item['logical_bit'];da=item['DA_bit'];p=item['fpga_to_channel'];ref=p['receiver'].split('.')[0];l=le[ref]
        if l['receiver']!=ref+'.11' or l['source']!='U1.'+pinmap['ADDR_LE']['pin'] or p['source']!='U1.'+pinmap['DA['+str(da)+']']['pin']:
            raise ValueError('Pad mapping mismatch for address bit '+str(bit))
        dlo,dhi=bounds(p);llo,lhi=bounds(l)
        channels.append(dict(A=bit, DA=da, source=p['source'], receiver=p['receiver'], LE_receiver=l['receiver'],
                            data_copper_ns=[dlo,dhi], LE_copper_ns=[llo,lhi],
                            setup_allowance_ns=setup_launch-2.0-dhi+llo,
                            hold_allowance_ns=hold_launch-1.5-lhi+dlo,
                            LE_width_allowance_ns=high_launch-3.3-lhi+llo))
    if sorted(x['A'] for x in channels)!=list(range(32)) or sorted(x['DA'] for x in channels)!=list(range(32)):
        raise ValueError('Incomplete or duplicate address channel')
    channels.sort(key=lambda x:x['A'])
    worst={k:min(channels,key=lambda x:x[k]) for k in ('setup_allowance_ns','hold_allowance_ns','LE_width_allowance_ns')}
    clock=path_sum(paths['clock_paths'],[('J400.135','U30.1'),('U30.6','U1.124')])
    term=path_sum(paths['STERM_paths'],[('J400.21','U30.3'),('U30.4','U1.110')])
    out=dict(pcb_sha256=pcb_sha, inputs_sha256={p.name:digest(p) for p in [args.design/adapter,generic,traces,schem,bom_path,cam_index,evidence/'PIN_MANIFEST.json',evidence/'GENERIC_BUILD_RESULT.json']},
             launch_interval_ns={'setup_to_close':setup_launch,'hold_after_close':hold_launch,'LE_high':high_launch},
             SN74LVC573APWR_requirements_ns={'setup':2.0,'hold':1.5,'min_LE_high':3.3},
             limits='Screening only. Allowance must cover relative FPGA clock-to-pin delay, OE delay, PVT, clock uncertainty, loading, reflections and modelling error.',
             included_board_model=paths['flight_time_model'], channels=channels, worst=worst,
             STERM=sterm_screen(clock,term,phase), cold_latch_start=cold_latch(schem,bom,pinmap), vendor_fit_STA=False, measured_on_hardware=False,
             sources=['https://www.ti.com/lit/ds/symlink/sn74lvc573a.pdf',
                      'https://www.ti.com/lit/ds/symlink/sn74lvc2g34.pdf',
                      'https://www.nxp.com/docs/en/data-sheet/MC68030EC.pdf',
                      'https://www.nxp.com/docs/en/reference-manual/MC68030UM.pdf',
                      'https://www.efinixinc.com/docs/trion8-ds-v5.2.pdf'])
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps({k:(v['A'],round(v[k],3)) for k,v in worst.items()}))
    print(json.dumps(out['STERM']['cases']))

if __name__=='__main__':
    main()
