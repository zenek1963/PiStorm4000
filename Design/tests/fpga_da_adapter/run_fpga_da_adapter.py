#!/usr/bin/env python3
"""Run actual integrated simulation and negative timing-contract witness.

Each invocation writes a new run directory; failed attempts remain evidence.
No fitter, vendor timing, production image or physical PCB approval is implied.
"""
from pathlib import Path
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
import argparse,hashlib,json,re,subprocess,sys,shutil
from derive_mapping import derive,derive_power_route

HERE=Path(__file__).resolve().parent
STAGE=HERE.parents[1]
ROOT=STAGE.parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--netlist',type=Path,default=STAGE/'reports/native/NETLIST.xml')
    parser.add_argument('--label',default='V157_integration')
    parser.add_argument('--iverilog',type=Path,default=Path(shutil.which('iverilog') or ROOT/'native_env/bin/iverilog'))
    parser.add_argument('--vvp',type=Path,default=Path(shutil.which('vvp') or ROOT/'native_env/bin/vvp'))
    parser.add_argument('--cc',type=Path,default=Path(shutil.which('cc') or '/usr/bin/cc'))
    parser.add_argument('--power-route',action='store_true',help='Require the actual native R370/R371/U1.139 PG ECO and test the power guard')
    parser.add_argument('--cpu-period-ns',type=int,default=40,help='Ideal normalized CPUCLK period; default40ns models25MHz')
    args=parser.parse_args()
    assert args.cpu_period_ns>=20 and args.cpu_period_ns%2==0,'CPU period must be an even number >=20ns'
    now=datetime.now(timezone.utc)
    out=STAGE/'reports/fpga_da_adapter'/(now.strftime('%Y%m%dT%H%M%S.%fZ')+'_'+args.label)
    out.mkdir(parents=True)
    try:
        mapping=derive(args.netlist.resolve())
        (out/'MAPPING_FROM_NETLIST.json').write_text(json.dumps(mapping,indent=2)+'\n')
        power_route=derive_power_route(args.netlist.resolve()) if args.power_route else None
    except (AssertionError,KeyError,ValueError) as error:
        failure={'status':'FAIL_PREFLIGHT','error':str(error),'measured_utc':datetime.now(timezone.utc).isoformat(),
                 'netlist':str(args.netlist.resolve()),'netlist_sha256':sha(args.netlist),
                 'runner_sha256':sha(Path(__file__)),'mapping_script_sha256':sha(HERE/'derive_mapping.py'),
                 'simulation_started':False}
        (out/'PREFLIGHT_FAILURE.json').write_text(json.dumps(failure,indent=2)+'\n')
        print(json.dumps(failure,indent=2));return 1
    if power_route:(out/'POWER_ROUTE_FROM_NETLIST.json').write_text(json.dumps(power_route,indent=2)+'\n')
    model=['// Generated simulation wiring from actual netlist component paths.',
           '// KEL logical numbering retains the V147 Rev.B evidence interpretation.',
           '`timescale 1ns/1ps','`default_nettype none',
           'module p4000_v149_netlist_board_model(inout wire [31:0] DA, output wire [31:0] KEL_A,',
           '    inout wire [31:0] KEL_D,input wire ADDR_LE,input wire addr_enable,input wire data_enable);',
           'reg [31:0] address_latches;', 'always @(DA or ADDR_LE) if(ADDR_LE) begin']
    for row in mapping['rows']:
        if row['logical_bus']=='A':model.append(f"    address_latches[{row['logical_bit']}] <= DA[{row['legacy_da_bit']}];")
    model+=['end','assign #2 KEL_A = addr_enable ? address_latches : 32\'bz;']
    for row in mapping['rows']:
        if row['logical_bus']=='D':model.append(f"tranif1 channel_D{row['logical_bit']}(DA[{row['legacy_da_bit']}],KEL_D[{row['logical_bit']}],data_enable);")
    model+=['endmodule','`default_nettype wire','']
    modelpath=out/'board_model_from_netlist.sv';modelpath.write_text('\n'.join(model))
    # Check the separately retained DUT permutation against each re-derived
    # channel. Functional tests then exercise forward/inverse mapping via GPIO.
    pad=STAGE/'rtl/fpga_pad_adapter/p4000_v149_da_pad_adapter.v'
    text=pad.read_text()
    checks=[]
    for row in mapping['rows']:
        functions=['address_to_da'] if row['logical_bus']=='A' else ['data_to_da','da_to_data']
        for name in functions:
            bit,da=row['logical_bit'],row['legacy_da_bit']
            lhs,rhs=(bit,da) if name=='da_to_data' else (da,bit)
            okay=bool(re.search(rf'{name}\[{lhs}\]\s*=\s*value\[{rhs}\];',text))
            checks.append({'function':name,'logical_bit':bit,'DA_bit':da,'pass':okay})
    assert len(checks)==96 and all(x['pass'] for x in checks)
    (out/'PERMUTATION_RTL_CHECKS.json').write_text(json.dumps({'status':'PASS','checks':checks},indent=2)+'\n')
    names=['p4000_gpio_register_adapter.v','p4000_protocol32_candidate.v','p4000_frontend_candidate.v',
           'p4000_fpga_quiesce_candidate.v','p4000_arbiter_sop_candidate.v','p4000_cpld_bridge_candidate.v',
           'pad_adapter/p4000_v148_cpld_pad_adapter.v','fpga_pad_adapter/p4000_v149_cycle_engine_candidate.v',
           'fpga_pad_adapter/p4000_v149_da_pad_adapter.v','fpga_pad_adapter/p4000_v149_engine_pad_stack.v',
           'fpga_pad_adapter/p4000_v149_power_guard.v']
    hdl_sources=[STAGE/'rtl'/name for name in names]+[HERE/'tb_v149_fpga_da_adapter.sv',modelpath]
    sources=hdl_sources+[Path(__file__),HERE/'derive_mapping.py',args.netlist.resolve()]
    if args.power_route:sources += [STAGE/'host/p4000_transport.c',STAGE/'host/p4000_transport.h',HERE/'test_host_pg_snapshot.c']
    snapshots=[]
    for source in sources:
        captured=out/'input_sources'/source.relative_to(ROOT)
        captured.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,captured)
        assert sha(source)==sha(captured)
        snapshots.append(captured)
    commands=[]
    def run(label,cmd,cwd):
        before=datetime.now(timezone.utc);p=subprocess.run(list(map(str,cmd)),cwd=cwd,text=True,capture_output=True,timeout=120)
        (out/(label+'.stdout.log')).write_text(p.stdout);(out/(label+'.stderr.log')).write_text(p.stderr)
        commands.append({'label':label,'command':list(map(str,cmd)),'started_utc':before.isoformat(),
                         'returncode':p.returncode,'finished_utc':datetime.now(timezone.utc).isoformat()})
        return p
    exe=out/'fpga_da_adapter.vvp'
    compile_result=run('compile',[args.iverilog.resolve(),'-g2012','-Wall','-s','tb_v149_fpga_da_adapter',
                        '-Ptb_v149_fpga_da_adapter.POWER_ROUTED='+str(int(args.power_route)),
                        '-Ptb_v149_fpga_da_adapter.CPU_HALF_NS='+str(args.cpu_period_ns//2),
                        '-o',exe,*snapshots[:len(hdl_sources)]],out)
    sim=None;negative=None;host=None;host_match=None
    if not compile_result.returncode:
        sim=run('simulate',[args.vvp.resolve(),exe],out)
        if not sim.returncode:
            neg=out/'negative_guard_delay';neg.mkdir()
            negative=run('negative_guard_delay',[args.vvp.resolve(),exe,'+UNSAFE_GUARD_DELAY'],neg)
            if args.power_route:
                captured={p:q for p,q in zip(sources,snapshots)}
                host_source=captured[STAGE/'host/p4000_transport.c']
                host_exe=out/'host_pg_snapshot'
                host_compile=run('host_compile',[args.cc.resolve(),'-std=c11','-O2','-Wall','-Wextra','-Werror',
                    '-I',host_source.parent,host_source,captured[HERE/'test_host_pg_snapshot.c'],'-o',host_exe],out)
                if not host_compile.returncode:
                    host=run('host_snapshot_replay',[host_exe,out/'host_pg_snapshots.csv'],out)
                    host_match=re.search(r'HOST_PG_PASS\|scenarios=(\d+)\|assertions=(\d+)',host.stdout)
    match=re.search(r'FPGA_DA_PASS\|scenarios=(\d+)\|checks=(\d+)\|states=(\w+)',sim.stdout if sim else '')
    negative_detected=bool(negative and negative.returncode and 'release_certificate_before_external_isolation' in negative.stdout)
    finished=datetime.now(timezone.utc)
    host_pass=not args.power_route or bool(host and not host.returncode and host_match)
    report={'status':'PASS' if match and sim and not sim.returncode and negative_detected and host_pass else 'FAIL',
            'measured_utc':finished.isoformat(),'measured_europe_warsaw':finished.astimezone(ZoneInfo('Europe/Warsaw')).isoformat(),
            'scenarios':int(match.group(1)) if match else None,'assertions':int(match.group(2)) if match else None,
            'adapter_states_hex':match.group(3) if match else None,'permutation_checks':len(checks),
            'model_gate_bindings_checked':mapping['model_gate_bindings_checked'],
            'power_route_verified':bool(power_route),'power_route_checks':len(power_route['checks']) if power_route else 0,
            'host_snapshot_replay':{'status':'PASS' if host_pass else 'FAIL','performed':args.power_route,
                'scenarios':int(host_match.group(1)) if host_match else None,
                'assertions':int(host_match.group(2)) if host_match else None,
                'scope':'Current-stage C host transport consuming real stable GPIO register snapshots; not live C/HDL co-simulation or a running Emu68 kernel.'},
            'negative_timing_contract_witness_detected':negative_detected,'netlist_sha256':mapping['netlist_sha256'],
            'sources':[{'path':str(p.relative_to(ROOT)),'snapshot':str(q.relative_to(ROOT)),
                        'sha256':sha(q),'original_unchanged_after_run':sha(p)==sha(q)} for p,q in zip(sources,snapshots)],
            'runner_sha256':sha(Path(__file__)),'mapping_script_sha256':sha(HERE/'derive_mapping.py'),
            'commands':commands,'models':{'fabric_clock_period_ns':10,'cpu_clock_period_ns':args.cpu_period_ns,
            'guard_on_delay_ns':8,'guard_off_delay_ns':8,'negative_guard_off_delay_ns':200,
            'latch_output_delay_ns':2,'connect_guard_fabric_cycles':4,'release_guard_fabric_cycles':4},
            'limitations':['Digital simulation; no measured NMOS, pull-up, FPGA or CPLD delays.',
            'outputs_released is a delayed command certificate; PCB has no /OE readback into FPGA.',
            ('PG source reaches U1.139 through native R370/R371 topology. PG loss resets backend and quarantines host epoch; frontend state retention assumes FPGA logic stays powered. Actual core/IO power loss still requires cold boot and host restart.' if args.power_route else
             'POWER_GOOD has no direct U1 input in the supplied netlist. Test keeps PG independent of FPGA reset: PG interruption can leave a pending cycle, safely isolated until a common reset.'),
            'A longer external release delay deliberately fails the negative test; timing bounds must be qualified before hardware use.',
            'No Efinix PLL/peripheral I/O top, CDC/STA/fit, Xilinx fit, JED or bitstream.',
            'A4000 Rev.B KEL bit table is inherited evidence; actual netlist component paths are re-derived.',
            'This ordinary-cycle suite does not exercise dedicated IACK; see the separate V198 IACK suites. Burst/locked/atomic cycles and retry are not covered by this suite; full Emu68 integration is validated separately.',
            'RMC/CIOUT output policy wires are not routed to KEL by this stack; CIIN is not consumed. This is an existing physical-top gap.',
            'No hardware boot, electrical measurement, CAD DRC/ERC or routing approval is performed by this test.']}
    (out/'FPGA_DA_ADAPTER_RESULTS.json').write_text(json.dumps(report,indent=2)+'\n')
    (STAGE/'reports/fpga_da_adapter/LATEST_RUN.json').write_text(json.dumps({'run':str(out.relative_to(STAGE)),
        'report':str((out/'FPGA_DA_ADAPTER_RESULTS.json').relative_to(STAGE)),'status':report['status']},indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['status','measured_europe_warsaw','scenarios','assertions','permutation_checks','negative_timing_contract_witness_detected']},indent=2))
    print(out)
    if report['status']!='PASS':
        print((sim.stdout if sim else compile_result.stderr)[-4500:]);return 1
    return 0

if __name__=='__main__':sys.exit(main())
