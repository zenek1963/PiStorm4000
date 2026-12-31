#!/usr/bin/env python3
"""Read-only, independently rerunnable V198 CAD regression.

No SaveBoard and no --save-board are used. Source hashes are checked afterwards.
A successful CAD result is not SI, vendor-fit, firmware or hardware qualification.
"""
import argparse, collections, hashlib, json, pathlib, subprocess, sys, time

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,obj):path.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
def read(path):return json.loads(path.read_text())
def inputs(pcb):
    # Keep all native project/library sources in the frozen-input certificate.
    ext={'.kicad_pcb','.kicad_sch','.kicad_pro','.kicad_dru','.kicad_mod','.kicad_sym'}
    return {str(p.resolve()):sha(p) for p in pcb.parent.rglob('*') if p.is_file() and (p.suffix in ext or p.name in ('fp-lib-table','sym-lib-table'))}
def settings(pcb):
    p=read(pcb.with_suffix('.kicad_pro'));ds=p['board']['design_settings']
    return {k:ds.get(k) for k in ['rules','rule_severities','drc_exclusions']}|{'net_settings':p.get('net_settings'),'custom_rules':pcb.with_suffix('.kicad_dru').read_text()}
def erc_entries(data):return [v for s in data.get('sheets',[]) for v in s.get('violations',[])]
def warning_id(v):return json.dumps([v['type'],sorted(i.get('uuid','') for i in v.get('items',[]))],sort_keys=True)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--baseline',type=pathlib.Path,required=True)
    ap.add_argument('--candidate',type=pathlib.Path,required=True)
    ap.add_argument('--kicad-app',type=pathlib.Path,required=True)
    ap.add_argument('--out',type=pathlib.Path,required=True)
    ap.add_argument('--eco',type=pathlib.Path)
    ap.add_argument('--baseline-erc',type=pathlib.Path)
    args=ap.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    baseline=args.baseline.resolve();candidate=args.candidate.resolve();app=str(args.kicad_app.resolve());tool=pathlib.Path(__file__).resolve().parent
    initial={'baseline':inputs(baseline),'candidate':inputs(candidate)};write(out/'INPUTS_BEFORE.json',initial)
    commands=[]
    def run(label,argv):
        start=time.monotonic()
        try:
            p=subprocess.run([str(x) for x in argv],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=600)
            text=p.stdout;rc=p.returncode
        except Exception as e:text=repr(e);rc=-1
        (out/(label+'.log')).write_text(text)
        commands.append({'label':label,'argv':[str(x) for x in argv],'returncode':rc,'elapsed_s':round(time.monotonic()-start,3)})
        write(out/'COMMANDS.json',commands)
        return rc
    pres=[app,'python3.11',tool/'audit_preservation.py',baseline,candidate,out/'PRESERVATION.json']
    if args.eco:pres+=['--eco',args.eco.resolve()]
    run('preservation',pres)
    for label,extra in [('DRC_SAVED',[]),('DRC_REFILLED',['--refill-zones'])]:
        run(label,[app,'kicad-cli','pcb','drc','--format','json','--all-track-errors','--schematic-parity','--severity-all',*extra,'-o',out/(label+'.json'),candidate])
    run('ERC',[app,'kicad-cli','sch','erc','--format','json','--severity-all','-o',out/'ERC.json',candidate.with_suffix('.kicad_sch')])
    if args.baseline_erc:baseline_erc=args.baseline_erc.resolve()
    else:
        baseline_erc=out/'BASELINE_ERC.json'
        run('BASELINE_ERC',[app,'kicad-cli','sch','erc','--format','json','--severity-all','-o',baseline_erc,baseline.with_suffix('.kicad_sch')])
    run('ground_export',[app,'python3.11',tool/'export_ground_reference.py',candidate,out/'GROUND_GEOMETRY.json'])
    run('ground_analysis',[sys.executable,tool/'analyze_ground_reference.py',out/'GROUND_GEOMETRY.json',out/'GROUND_REFERENCE.json'])
    final={'baseline':inputs(baseline),'candidate':inputs(candidate)};write(out/'INPUTS_AFTER.json',final)
    before,after=settings(baseline),settings(candidate)
    constraints={'baseline':before,'candidate':after,'equal':before==after,'changed_fields':[k for k in before if before[k]!=after[k]],'zero_drc_exclusions':after['drc_exclusions']==[]}
    write(out/'CONSTRAINTS.json',constraints)
    checks={'commands_succeeded':all(c['returncode']==0 for c in commands),'source_inputs_unchanged':initial==final,
            'design_constraints_exact_baseline':constraints['equal'],'zero_drc_exclusions':constraints['zero_drc_exclusions']}
    notes={'scope':'Native CAD connectivity, DRC/ERC/parity and filled-plane 2D geometry; no SI/PI, vendor-fit/STA, firmware or physical hardware qualification.'}
    for name in ['DRC_SAVED','DRC_REFILLED']:
        if (out/(name+'.json')).exists():
            d=read(out/(name+'.json'));notes[name]={k:len(d.get(k,[])) for k in ['violations','unconnected_items','schematic_parity']}
            checks[name+'_zero']=all(v==0 for v in notes[name].values());checks[name+'_KiCad_10_0_8']=d.get('kicad_version')=='10.0.8'
    if (out/'PRESERVATION.json').exists():
        p=read(out/'PRESERVATION.json');checks.update(p['checks']);notes['copper_delta_counts']={k:len(v) for k,v in p['copper_delta'].items()}
        addedrefs=sorted(p['footprint_delta']['added'])
        notes['added_footprint_uuids']=addedrefs
        # An exact added-reference list is optional until the merge manifest exists;
        # a final acceptance requires it whenever new footprints exist.
        eco=read(args.eco) if args.eco else {}
        expected=eco.get('allowed_added_footprint_uuids',[])
        checks['new_footprints_explicitly_authorized']=sorted(expected)==addedrefs
    if (out/'ERC.json').exists() and baseline_erc.exists():
        e=read(out/'ERC.json');be=read(baseline_erc);vs=erc_entries(e);bvs=erc_entries(be)
        baseline_warnings={warning_id(v) for v in bvs if v['severity']=='warning'}
        candidate_warnings={warning_id(v) for v in vs if v['severity']=='warning'}
        notes['ERC']={'counts':dict(collections.Counter(v['severity'] for v in vs)),
                      'new_warning_ids':sorted(candidate_warnings-baseline_warnings),'resolved_warning_ids':sorted(baseline_warnings-candidate_warnings)}
        checks['ERC_zero_errors_or_exclusions']=all(v['severity']=='warning' for v in vs)
        checks['ERC_no_new_warnings']=candidate_warnings<=baseline_warnings
        checks['ERC_ignored_checks_unchanged']=e.get('ignored_checks',[])==be.get('ignored_checks',[])
        checks['ERC_KiCad_10_0_8']=e.get('kicad_version')=='10.0.8'
    if (out/'GROUND_REFERENCE.json').exists():
        g=read(out/'GROUND_REFERENCE.json');notes['ground']={k:v for k,v in g.items() if k not in ['per_net','uncovered_segments','signal_via_ground_distances']}
        checks['both_ground_planes_present']=set(g['planes'])=={'In1.Cu','In4.Cu'}
        checks['each_ground_plane_single_island']=all(p['copper_islands']==1 for p in g['planes'].values())
        checks['ground_geometry_from_frozen_candidate']=g['source_sha256']==sha(candidate)
    summary={'schema':'pistorm4000.v198.readonly_validation.v1','baseline':str(baseline),'candidate':str(candidate),
             'candidate_sha256':sha(candidate),'checks':checks,'all_checks_pass':all(checks.values()),'details':notes}
    write(out/'SUMMARY.json',summary);print(json.dumps({'all_checks_pass':summary['all_checks_pass'],'checks':checks},indent=2))
    return 0 if summary['all_checks_pass'] else 1
if __name__=='__main__':sys.exit(main())
