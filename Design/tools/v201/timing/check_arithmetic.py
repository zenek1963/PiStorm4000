"""Self-check only; synthetic numbers are never hardware or STA evidence."""
from copy import deepcopy
from check_external_evidence import assess
from external_timing import sterm_screen
b={'channels':[{'A':0,'DA':6,'receiver':'U9.2','data_copper_ns':[1.,2.],'LE_copper_ns':[.5,1.5]}],
   'SN74LVC573APWR_requirements_ns':{'setup':2.,'hold':1.5,'min_LE_high':3.3},
   'launch_interval_ns':{'setup_to_close':40.,'hold_after_close':20.,'LE_high':20.}}
c={'minimum_clk100_period_ns':9.,'LE':{'rise_max_ns':4.,'fall_min_ns':1.,'fall_max_ns':3.},
   'lanes':[{'A':0,'DA':6,'receiver':'U9.2','last_data_or_OE_valid_ns':4.,'first_data_or_OE_disturbance_ns':1.,
             'extra_setup_ns':1.,'extra_hold_ns':1.,'extra_LE_width_ns':0.}],
   'STERM':{'KEL_path_latest_valid_at_U1_110_ns':1.,'KEL_path_earliest_invalid_at_U1_110_ns':6.,
            'FPGA_needs_valid_by_ns':2.,'FPGA_needs_valid_through_ns':4.,'extra_setup_ns':0.,'extra_hold_ns':1.}}
r=assess(b,c)
assert r['reported_bounds_met'] and r['STERM_slack_ns']=={'setup_ns':1.,'hold_ns':1.}
row=r['latch_slack_per_bit'][0]
assert row['setup_ns']==28.5 and row['hold_ns']==13. and abs(row['LE_width_ns']-10.7)<1e-9
for key in ['last_data_or_OE_valid_ns','extra_setup_ns','extra_hold_ns','extra_LE_width_ns']:
    q=deepcopy(c);q['lanes'][0][key]=100.
    assert not assess(b,q)['reported_bounds_met']
q=deepcopy(c);q['STERM']['FPGA_needs_valid_by_ns']=.9;assert not assess(b,q)['reported_bounds_met']
q=deepcopy(c);q['STERM']['FPGA_needs_valid_through_ns']=6.1;assert not assess(b,q)['reported_bounds_met']
for key,value in [('extra_setup_ns',-1),('first_data_or_OE_disturbance_ns',float('nan'))]:
    q=deepcopy(c);q['lanes'][0][key]=value
    try:assess(b,q)
    except ValueError:continue
    raise AssertionError('Accepted bad input '+key)
q=deepcopy(c);q['lanes'][0]['DA']=4
try:assess(b,q)
except ValueError:pass
else:raise AssertionError('Accepted swapped bit')
s=sterm_screen((1.1,1.6),(.8,1.3),2.5)['cases'][0]
assert abs(s['latest_data_valid_ns']-.9)<1e-9 and abs(s['earliest_end_of_data_valid_ns']-4.5)<1e-9
print('PASS synthetic nominal, six negative-margin cases, malformed bounds, swapped pin and STERM edge signs')
