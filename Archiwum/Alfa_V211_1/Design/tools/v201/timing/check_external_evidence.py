"""Combine fitted-pad timing and measured/qualified residual bounds with the V201 board screen."""
import argparse
import hashlib
import json
import math
from pathlib import Path

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def value(block, name):
    number=block[name]
    if isinstance(number,bool) or not isinstance(number,(int,float)) or not math.isfinite(number):
        raise ValueError('Missing finite number: '+name)
    return number


def nonnegative(block, name):
    result=value(block, name)
    if result<0: raise ValueError('Negative physical interval: '+name)
    return result


def assess(budget, inputs):
    lanes=inputs['lanes']
    expected=[lane['A'] for lane in budget['channels']]
    if len(lanes)!=len(expected) or sorted(lane['A'] for lane in lanes)!=sorted(expected):
        raise ValueError('Input must contain every address lane once')
    by_bit={r['A']:r for r in lanes}
    period=nonnegative(inputs,'minimum_clk100_period_ns')
    if period==0 or period>10:raise ValueError('Expected the qualified minimum period of the 100 MHz profile')
    le=inputs['LE']
    rise_max=value(le,'rise_max_ns')
    fall_min=value(le,'fall_min_ns')
    fall_max=value(le,'fall_max_ns')
    if fall_max<fall_min:raise ValueError('Inverted LE delay bounds')
    launches=budget['launch_interval_ns']
    minimum_interval={key:v*period/10 for key,v in launches.items()}
    requirements=budget['SN74LVC573APWR_requirements_ns']
    result=[]
    for channel in budget['channels']:
        lane=by_bit[channel['A']]
        if lane['DA']!=channel['DA'] or lane['receiver']!=channel['receiver']:
            raise ValueError('Unexpected DA pin/latch mapping for A'+str(channel['A']))
        dlo,dhi=channel['data_copper_ns'];llo,lhi=channel['LE_copper_ns']
        valid_max=value(lane,'last_data_or_OE_valid_ns')
        change_min=value(lane,'first_data_or_OE_disturbance_ns')
        result.append(dict(A=lane['A'],DA=lane['DA'],receiver=lane['receiver'],
            setup_ns=minimum_interval['setup_to_close']+fall_min+llo-valid_max-dhi-requirements['setup']-nonnegative(lane,'extra_setup_ns'),
            hold_ns=minimum_interval['hold_after_close']+change_min+dlo-fall_max-lhi-requirements['hold']-nonnegative(lane,'extra_hold_ns'),
            LE_width_ns=minimum_interval['LE_high']+fall_min+llo-rise_max-lhi-requirements['min_LE_high']-nonnegative(lane,'extra_LE_width_ns')))
    term=inputs['STERM']
    # These two package-pin requirements include PLL phase, clock insertion and input-route timing;
    # actual KEL arrival bounds include PCB/receiver matching and SI, independently of screen values.
    latest=value(term,'KEL_path_latest_valid_at_U1_110_ns')
    earliest=value(term,'KEL_path_earliest_invalid_at_U1_110_ns')
    need_by=value(term,'FPGA_needs_valid_by_ns')
    through=value(term,'FPGA_needs_valid_through_ns')
    if earliest<latest or through<need_by:
        raise ValueError('Reversed STERM validity interval')
    sterm=dict(setup_ns=need_by-latest-nonnegative(term,'extra_setup_ns'),
               hold_ns=earliest-through-nonnegative(term,'extra_hold_ns'))
    passed=min([row[k] for row in result for k in ('setup_ns','hold_ns','LE_width_ns')]+list(sterm.values()))>=0
    return dict(latch_slack_per_bit=result,STERM_slack_ns=sterm,reported_bounds_met=passed,
                scope='32 latch inputs and synchronous STERM only. Input bounds and their applicability require engineering review.',
                full_card_production_release=False)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('budget',type=Path)
    ap.add_argument('bounds',type=Path)
    ap.add_argument('out',type=Path,nargs='?')
    ap.add_argument('--template',action='store_true',help='Create an unfilled bounds file for these exact PCB paths')
    a=ap.parse_args()
    budget=json.loads(a.budget.read_text())
    if a.template:
        if a.out is not None:ap.error('--template takes budget and bounds only')
        fields=['last_data_or_OE_valid_ns','first_data_or_OE_disturbance_ns','extra_setup_ns','extra_hold_ns','extra_LE_width_ns']
        lanes=[dict(A=c['A'],DA=c['DA'],receiver=c['receiver'],**dict.fromkeys(fields)) for c in budget['channels']]
        template=dict(pcb_sha256=budget['pcb_sha256'],budget_sha256=sha(a.budget),minimum_clk100_period_ns=None,
                      LE=dict.fromkeys(['rise_max_ns','fall_max_ns','fall_min_ns']),lanes=lanes,
                      STERM=dict.fromkeys(['KEL_path_latest_valid_at_U1_110_ns','KEL_path_earliest_invalid_at_U1_110_ns',
                                          'FPGA_needs_valid_by_ns','FPGA_needs_valid_through_ns','extra_setup_ns','extra_hold_ns']),
                      sources={k:{'file':None,'sha256':None} for k in ['vendor_sta','U30_and_board','latch_and_board']})
        with a.bounds.open('x') as output:json.dump(template,output,indent=2);output.write('\n')
        return
    if a.out is None:ap.error('Specify a result file for evidence assessment')
    cand=json.loads(a.bounds.read_text())
    if cand.get('pcb_sha256')!=budget['pcb_sha256'] or cand.get('budget_sha256')!=sha(a.budget):
        raise ValueError('Timing evidence is for a different PCB or budget')
    files=cand['sources']
    if not {'vendor_sta','U30_and_board','latch_and_board'}.issubset(files):
        raise ValueError('Missing vendor STA and board characterization evidence')
    for key,record in files.items():
        p=(a.bounds.parent/record['file']).resolve()
        if not p.is_file() or not p.stat().st_size or sha(p)!=record['sha256']:
            raise ValueError('Missing or changed source for '+key)
    result=assess(budget,cand)
    result.update(pcb_sha256=budget['pcb_sha256'],bounds_sha256=sha(a.bounds),evidence=files)
    a.out.write_text(json.dumps(result,indent=2)+'\n')
    if not result['reported_bounds_met']:raise SystemExit(2)

if __name__=='__main__':
    main()
