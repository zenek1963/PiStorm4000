#!/usr/bin/env python3
"""Run actual stage C/RTL against the V150 ordinary-cycle FC contract.

Baseline V149 C is frozen solely as a negative control. A passing suite means
source/simulation evidence, never successful Emu68 boot or hardware approval.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', type=Path, default=here.parents[1])
    parser.add_argument('--out', type=Path)
    parser.add_argument('--cc', default='gcc')
    parser.add_argument('--iverilog')
    parser.add_argument('--vvp')
    args = parser.parse_args()
    stage = args.stage.resolve()
    host = stage/'host'
    fixture = here/'fixtures/v149_host'
    frozen_v149={
        'p4000_transport.c':'9275b7137315aeb0eaea74a1b5102fc5eabc0ad4ae3475bb3f82445d51435a4d',
        'p4000_transport.h':'7ee6de10826f2758abd32c14f3a13a540b9fa675a8d84ad34bafdb9ca4b79ef1',
    }
    for name,expected_hash in frozen_v149.items():
        if sha256(fixture/name)!=expected_hash:
            raise RuntimeError(f'Frozen V149 negative-control fixture differs: {name}')
    timestamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = (args.out or stage/'reports/bus_contract'/timestamp).resolve()
    out.mkdir(parents=True, exist_ok=False)
    local_bin = stage.parent/'native_env/bin'
    iverilog = args.iverilog or shutil.which('iverilog') or str(local_bin/'iverilog')
    vvp = args.vvp or shutil.which('vvp') or str(local_bin/'vvp')
    engine = stage/'rtl/fpga_pad_adapter/p4000_v149_cycle_engine_candidate.v'
    pg_test = stage/'tests/fpga_da_adapter/test_host_pg_snapshot.c'
    sources = [host/n for n in ('p4000_transport.c','p4000_transport.h',
                               'p4000_emu_boundary.c','p4000_emu_boundary.h')]
    sources += [p for p in here.rglob('*') if p.is_file()]
    sources += [engine,pg_test]
    before={str(p):sha256(p) for p in sorted(sources)}
    commands=[]
    summary={'qualification':'HOLD','status':'RUNNING','input_sha256':before,
             'commands':commands,'started_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
             'stage':str(stage),
             'scope':'Native production C plus live-stage RTL engine simulation. Register backend is a test double. PG snapshot fixture is historical V149 HDL output, replayed now through current C. No GPIO timing, Emu68 build, fit, STA, hardware boot, JED or bitstream.'}

    def run(label,argv,expected_rc=0,needle=None):
        argv=[str(v) for v in argv]
        started=dt.datetime.now(dt.timezone.utc).isoformat()
        p=subprocess.run(argv,cwd=out,text=True,stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT,timeout=90)
        (out/f'{label}.log').write_text(p.stdout)
        passed=p.returncode==expected_rc and (needle is None or needle in p.stdout)
        commands.append({'label':label,'argv':argv,'cwd':str(out),'started_utc':started,
                         'returncode':p.returncode,'expected_returncode':expected_rc,
                         'expected_text':needle,'passed':passed})
        print(f'{label}: {"PASS" if passed else "FAIL"} (rc={p.returncode})',flush=True)
        if not passed:raise RuntimeError(f'{label}: see {out/f"{label}.log"}')
        return p.stdout

    try:
        run('compiler',[args.cc,'--version'])
        run('compiler_target',[args.cc,'-dumpmachine'])
        cc=[args.cc,'-std=c11','-O2','-Wall','-Wextra','-Wpedantic','-Werror']
        for label,src in (('v149_negative_control',fixture),('current_stage',host)):
            exe=out/label
            run(label+'_compile',cc+['-I',src,src/'p4000_transport.c',
                here/'test_transport_fc_contract.c','-o',exe])
            negative=label=='v149_negative_control'
            run(label+'_execute',[exe],1 if negative else 0,
                'FC_OBSERVATION|fc=7|atomic=0|slot=0|read=0|size=0|result=0|io_delta=20|commit_delta=1|pending=1'
                if negative else 'FC_CONTRACT_PASS|scenarios=4|')
        run('freestanding_compile',cc+['-ffreestanding','-c',host/'p4000_transport.c',
            '-o',out/'p4000_transport.o'])
        run('boundary_compile',cc+['-I',host,host/'p4000_transport.c',
            host/'p4000_emu_boundary.c',here/'test_emu_boundary.c','-o',out/'boundary'])
        run('boundary_execute',[out/'boundary',out/'BOUNDARY_RESULTS.json'],
            needle='PASS boundary scenarios=16')
        run('pg_snapshot_compile',cc+['-I',host,host/'p4000_transport.c',pg_test,
            '-o',out/'pg_snapshot'])
        run('pg_snapshot_execute',[out/'pg_snapshot',here/'fixtures/V149_host_pg_snapshots.csv'],
            needle='HOST_PG_PASS|scenarios=5|')
        run('engine_compile',[iverilog,'-g2012','-Wall','-s','tb_engine_fc_contract',
            '-o',out/'engine.vvp',here/'tb_engine_fc_contract.sv',engine])
        run('engine_execute',[vvp,out/'engine.vvp'],needle='ENGINE_FC_PASS|scenarios=24|')
        summary['status']='PASS'
    except Exception as exc:
        summary['status']='FAIL'
        summary['error']=str(exc)
        raise
    finally:
        after={str(p):sha256(p) for p in sorted(sources)}
        summary['input_hashes_unchanged']=before==after
        if before!=after:summary['status']='FAIL'
        summary['finished_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
        (out/'BUS_CONTRACT_TEST_RESULTS.json').write_text(json.dumps(summary,indent=2)+'\n')
        if summary['status']=='PASS':
            latest=stage/'reports/bus_contract/LATEST_RUN.json'
            latest.parent.mkdir(parents=True,exist_ok=True)
            latest.write_text(json.dumps({'status':'PASS','report':str((out/'BUS_CONTRACT_TEST_RESULTS.json').relative_to(stage)) if out.is_relative_to(stage) else str(out/'BUS_CONTRACT_TEST_RESULTS.json'),
                                         'qualification':'HOLD'},indent=2)+'\n')
    print(f'BUS_CONTRACT_PASS: {out}',flush=True)


if __name__=='__main__':
    main()
