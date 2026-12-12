# V198 target PLL timing contract. This constrains internal synchronous logic;
# external KEL/CBTD/latch/GPIO timing is NOT yet a closed sign-off budget.
# 25 MHz feedback output CLKOUT0, phase0; 100 MHz CLKOUT1, +90deg.
# Both derive from the same PLL. Do not declare these clocks asynchronous.
create_clock -name cpu25 -period 40.000 -waveform {0.000 20.000} [get_ports {cpu25}]
create_generated_clock -name clk100 -source [get_ports {cpu25}] -edges {1 2 3} -edge_shift {2.500 -12.500 -27.500} [get_ports {clk100}]
# No blanket false-path exceptions, invented I/O delays, or hidden unconstrained
# external paths. Vendor periphery timing/SDF must be checked for this relation.
# Required before image release: fill documented min/max board+component+bus
# budgets and set explicit input/output delays, load/transition and uncertainty.
