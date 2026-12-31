Pistorm4000 V198 independent validation
Target: Amiga 4000 Desktop Rev.B, approved A3660 mechanics, KEL and Pi 3A+.

CAD runner (read-only, run only against a stable merged candidate):
python3 tools/v198/validation/run_validation.py \
  --baseline ../V197/KiCad/Pistorm4000_V197_HOLD.kicad_pcb \
  --candidate KiCad/Pistorm4000_V198_HOLD.kicad_pcb \
  --kicad-app ../kicad_runtime/squashfs-root/AppRun \
  --eco PATH_TO_FINAL_EXACT_ECO_JSON \
  --out PATH_TO_NEW_REPORT_DIRECTORY

Optional --baseline-erc accepts an already audited V197 ERC JSON. Otherwise
baseline ERC is freshly executed. No SaveBoard or --save-board is used.
The report hashes all native project/library inputs before and after. A changing
input set fails acceptance. Saved-fill and memory-refilled native DRC both run
with all-track-errors, severity-all, and schematic parity. DRC reports, including
warnings and parity, must be empty. ERC errors/exclusions must be zero; new
warning identities or changed ignored-check lists fail. Exact inherited design
rules/netclasses/severities/custom rules and zero exclusions are required.

The preservation audit requires old footprint identity/position/orientation/
value/library and pad mechanics/layers/nets, exact Edge.Cuts, exact six-layer
stack, and one native connected GND pad group. Prior physically connected pad
groups may not split. Groups are partitioned only by individually authorized destination nets;
renamed SPARE pairs must remain connected. Only explicit header drill changes
may alter drill dimensions; all other mechanics remain exact. Authorized net changes must all
actually occur and must match old and new net names exactly. New footprint
UUIDs must exactly match the final merge receipt. Additions and every old copper
move/removal are logged; copper moves do not by themselves fail preservation.

AUTHORIZED_ECO_TEMPLATE.json contains only the parent-approved three buck feed
net migrations. Verify old net spelling and add the exact merged new-footprint
UUIDs before final use; the template is deliberately not a final manifest.
Do not relax checks merely to turn a report green.

Ground analysis measures actual saved fill, reference-plane island count,
centerline projection and nearest GND-hole distance at reference-changing vias.
It is a geometric screening tool, not SI/PI/impedance or current simulation.

Independent black-box tests of real new top-level RTL:
python3 tools/v198/validation/run_board_reset_acceptance.py \
  --stage . --runtime ../firmware_runtime --target fpga --out OUTPUT_FPGA
python3 tools/v198/validation/run_board_reset_acceptance.py \
  --stage . --runtime ../firmware_runtime --target cpld --out OUTPUT_CPLD

FPGA tests use public GPIO transactions and external pins, not forced internal
state. CPLD test supplies an idle FPGA's legal HOLD/ACK handshake. Clock inputs
are related clocks supplied by the simulator, not a fitted PLL primitive.
The test checks malformed CPU markers while the fabric clock continues; it
makes no claim that an entirely stopped clock can be detected without another
clock source. Input RTL/testbench SHA256s and commands accompany each result.

Existing independent baseline suites remain tests/bus_contract and
 tests/fpga_da_adapter. Run them on a source snapshot because the inherited
runners emit reports under the snapshot root. Re-run their exact RTL/netlist
inputs after all firmware/pin ECO handoffs; old results do not qualify changed
files. Use KiCad 10.0.8, Icarus 11.0 and Yosys 0.23 runtimes recorded in reports.

CAD/RTL simulation acceptance is not vendor placement, fit, STA, bitstream/JED,
physical GPIO timing, boot, or manufacturer production approval. Ordinary FC7
remains rejected; the separate explicit IACK descriptor is covered by the new
IACK suite below. Dedicated byte TAS now has its own engine, physical-bank and host trap evidence.
General CAS/CAS2/MOVES and full interrupt/master-exception handling remain
unsupported; no complete atomic/exception support is inferred.

Independent native pad / actual synthesized top / host ABI audit:
python3 tools/v198/validation/run_pin_abi.py \
  --stage . --runtime ../firmware_runtime \
  --kicad-app ../kicad_runtime/squashfs-root/AppRun \
  --pcb KiCad/Pistorm4000_V198_HOLD.kicad_pcb \
  --manifest evidence/v198/firmware/PIN_MANIFEST.json --out OUTPUT_PIN_ABI
This freshly elaborates both real tops in Yosys, runs proc/opt/check -assert,
then verifies every assigned pad/net directly with KiCad, every top port bit
and direction against periphery manifest, BCM GPIO wiring, and six numeric
host/RTL ABI constants. The manifest must carry the exact inspected PCB hash.
A hash match is necessary even when a physical PCB ECO did not affect GPIO.

Dedicated IACK engine and whole FPGA top acceptance:
python3 tools/v198/validation/run_iack_acceptance.py \
  --stage . --runtime ../firmware_runtime --netlist FINAL_NATIVE_NETLIST.xml \
  --out OUTPUT_IACK
Engine checks all interrupt levels and DSACK8/16/32/STERM/AVEC/BERR, raw vector0,
late BERR, invalid descriptors, reset and competing terminations. Whole-top
checks public GPIO COMMITbit14, CAP0x077F, native-netlist DA/address paths,
completion after pad release, HOLD admission/drain and asynchronous PG loss.
The physical CPLD bank timing is abstracted here; separate arbiter/PG tests
cover it. No vendor PLL/periphery timing or hardware measurement is implied.

Original Emu68 opcode classification against pinned upstream dispatch tables:
python3 tools/v198/validation/check_original_opcode_tags.py \
  --stage . --out OUTPUT_OPCODE_TAGS
The oracle is the actual pinned LINE0/LINE4 instruction-table emitter identity,
not the classifier masks. Reserved/ILLEGAL encodings may be conservatively
rejected; this check does not execute generated ARM machine code.

Build the final exact ECO manifest (native KiCad, no inferred authorization):
AppRun python3.11 tools/v198/validation/build_eco_manifest.py \
  --baseline ../V197/KiCad/Pistorm4000_V197_HOLD.kicad_pcb \
  --candidate KiCad/Pistorm4000_V198_HOLD.kicad_pcb \
  --silk-donor PATH_TO_APPROVED_SILK_DONOR \
  --silk-delta PATH_TO_SILK_FINAL_DELTA.json \
  --pad-net-eco PATH_TO_ATOMIC_PCB_NET_ECO.json \
  --pad-drill-eco PATH_TO_HEADER_DRILL_DELTA.json \
  --stackup-eco PATH_TO_ACTUAL_IMPEDANCE_METADATA_DELTA.json \
  --allow-new-reference U29 --allow-new-reference L1 \
  --allow-new-reference C601 --allow-new-reference C602 \
  [one --allow-new-reference per actual authorized C511..C522] \
  --out FINAL_ECO.json
The input manifests authorize exact old/new values and UUIDs; actual additions
and the complete exact donor silk/Fab geometry are independently compared.
All listed net and drill ECO entries must actually occur. Exact stackup layer
material/dimension/epsilon/loss/sublayer/finish content is compared; only the
explicit dielectric_constraints metadata correction is allowed. New footprint refs
must match the explicit list exactly. The 3 buck pad-net changes are built in;
12 explicit atomic ECO changes and 20 header drills come only from these inputs.

Dedicated TAS engine and integrated real FPGA + CPLD acceptance:
python3 tools/v198/validation/run_tas_acceptance.py \
  --stage . --runtime ../firmware_runtime --netlist FINAL_NATIVE_NETLIST.xml \
  --out OUTPUT_TAS
Checks real KEL RMC through the actual CPLD control-bank enable plus FPGA pad
OE, not merely the internal engine RMC signal. Includes retained address bank,
no relatch in turnaround, byte read/OR80/write lanes, real DMA arbitration,
interbeat HALT, BERR, PG glitches and no repeat side effects. The separate
control_hold-disconnected mutant must fail physical continuity even while
engine-only tests pass. Current expected feature mask is 0x077F (IACK, TAS and mandatory V200 pin-map capability).

Independent production host TAS decoder vs actual pinned emitted ARM words:
python3 tools/v198/validation/run_tas_host_acceptance.py \
  --stage . --out OUTPUT_HOST_TAS
All755160 distinct register allocations are emitted using actual upstream
EMIT_TAS statements and A64.h encoders. Tests JIT/EL1h/syndrome boundaries,
malformed instructions, saved-register preservation and refusal of write faults.

Execute actual production fault/TAS integration function bodies:
python3 tools/v198/validation/run_actual_fault_path.py \
  --stage . --prepared PATH_TO_PREPARED_FULL_EMU68_SOURCE --out OUTPUT_FAULT_PATH
This verifies production context(), fault_enter(), try_tas_fault() and the
actual prepared physical-route gate. Only exact system-register, instruction
fetch, transport and fail-stop boundaries are substituted, recorded in JSON.
It is native integration testing, not privileged AArch64 execution. It checks
one request, no retry/fallback, register update and resume at CMP (+12), proper
EL1h ordinary context, and rejection before I/O for unsuitable fault/route cases.

Current simulation/native results are recorded with exact source hashes.
A later source or PCB change requires rerunning the relevant check; historical
PASS rows are not certification of the final merged revision.

Actual A4000 memory/configuration integration:
python3 tools/v198/validation/run_actual_a4000_profile.py \
  --stage . --prepared PATH_TO_PREPARED_FULL_EMU68_SOURCE --out OUTPUT_PROFILE
Compiles exact prepared mmu.c, RAM wrappers and SYSRead/SYSWrite bodies.
Only explicitly listed hardware boundaries are replaced. Checks every4KiB
page in low4GiB, real JIT alias statements, DT cell sizes, page-pool exhaustion,
actual bundled ROM nibble layout, E8 physical and FF virtual-to-physical chain.
Negative controls --mutant broad_ram and --mutant e8_shadow must fail.

Response collector tests currently include a PROVISIONAL event-latch behavior
suite and a separate tb_sterm_out_of_window.sv counterexample. A PASS in the
provisional suite is NOT final synchronous STERM acceptance. Read
PROFILE_RESPONSE_CHECKPOINT.json and source hashes before interpreting results.

Actual warm reset integration:
python3 tools/v198/validation/run_actual_warm_reset.py \
  --stage . --prepared PATH_TO_PREPARED_FULL_EMU68_SOURCE \
  --mmu-evidence OUTPUT_PROFILE --out OUTPUT_WARM_RESET
The exact reset wrappers and hard JIT flush execute against actual MMU-created
page tables. Tests preserve neighboring/CPU RAM mappings and cached metadata,
reject parent/leaf races before any clear, and verify GPIO/TLBI/JIT ordering.
C and assembly dispatcher hook order is captured directly from prepared source;
this is static control-flow evidence, not AArch64 execution.

Final synchronous collector regression:
python3 tools/v198/validation/run_response_capture_acceptance.py \
  --stage . --runtime ../firmware_runtime --out OUTPUT_RESPONSES
Includes legal DSACK skew, phase-qualified STERM, narrow asynchronous terminal
pulses, epoch isolation, held STERM and HALT during TAS turnaround. Frozen
pre-fix counterexamples are retained. This does not model metastability,
receiver tolerances, PCB delay, PLL jitter, IO setup/hold, MTBF or vendor STA.
