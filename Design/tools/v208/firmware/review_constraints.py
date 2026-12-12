"""Inventory actual board I/O and written constraints; never infer vendor STA closure."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, required=True)
    parser.add_argument("--pcb", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    design = args.design.resolve()
    paths = {"pin_manifest": design / "evidence/v198/firmware/PIN_MANIFEST.json",
             "fpga_sdc": design / "rtl/board_v198/p4000_v198_internal.sdc",
             "cpld_ucf": design / "rtl/board_v198/p4000_v198_cpld.ucf",
             "fpga_top": design / "rtl/board_v198/p4000_v198_fpga_top.v",
             "cpld_top": design / "rtl/board_v198/p4000_v198_cpld_top.v"}
    pins = json.loads(paths["pin_manifest"].read_text())
    board_sha = sha256(args.pcb.read_bytes()).hexdigest()
    if pins["pcb_sha256"] != board_sha:
        raise ValueError("Manifest does not belong to this PCB")
    lines = lambda path: [line.strip() for line in path.read_text().splitlines()
                         if line.strip() and not line.lstrip().startswith("#")]
    sdc = lines(paths["fpga_sdc"])
    ucf = lines(paths["cpld_ucf"])
    fpga = [r for r in pins["rows"] if r["ref"] == "U1"]
    cpld = [r for r in pins["rows"] if r["ref"] == "U20"]
    expected_sdc = [
        "create_clock -name cpu25 -period 40.000 -waveform {0.000 20.000} [get_ports {cpu25}]",
        "create_generated_clock -name clk100 -source [get_ports {cpu25}] -edges {1 2 3} -edge_shift {2.500 -12.500 -27.500} [get_ports {clk100}]"]
    if sdc != expected_sdc:
        raise ValueError("SDC changed; re-review coverage rather than recycling the V208 inventory")
    expected_ucf = [(r["port"], str(r["pin"])) for r in cpld]
    actual_ucf = re.findall(r'NET\s+"([^\"]+)"\s+LOC\s*=\s*"P(\d+)";', "\n".join(ucf))
    if sorted(actual_ucf) != sorted(expected_ucf):
        raise ValueError("CPLD UCF pin map changed")
    if 'TIMESPEC "TS_cpu_clk" = PERIOD "cpu_clk" 40 ns HIGH 50%;' not in ucf:
        raise ValueError("CPLD 25 MHz clock contract changed")
    physical = {name: sorted({r[name] for r in fpga if r[name]})
                for name in ("in_pin", "out_pin", "oe_pin")}
    def families(values):
        groups = {}
        for value in values:
            groups.setdefault(value.split("[")[0], []).append(value)
        return {key: {"bit_count": len(bits), "bits": bits} for key, bits in groups.items()}
    constraints = dict(input_delay=0, output_delay=0, load=0, input_transition=0,
                       clock_uncertainty=0, false_path=0, clock_groups=0, multicycle_path=0,
                       max_delay=0, min_delay=0)
    for command in sdc:
        for key in constraints:
            if command.startswith("set_" + key + " "):
                constraints[key] += 1
    result = {
        "source_pcb_sha256": board_sha,
        "source_sha256": {key: sha256(path.read_bytes()).hexdigest() for key, path in paths.items()},
        "fpga": {
            "physical_signal_pads_in_manifest": len(fpga),
            "fabric_pin_bit_counts": {key: len(values) for key, values in physical.items()},
            "fabric_pin_families": {key: families(values) for key, values in physical.items()},
            "pll_fabric_ports": ["cpu25", "clk100", "pll_locked", "pll_reset_n"],
            "written_clock_constraints": {
                "cpu25_period_ns": 40, "cpu25_waveform_ns": [0, 20],
                "clk100_master": "cpu25", "clk100_edges_ns": [2.5, 7.5, 12.5],
                "clk100_period_ns": 10, "nominal_phase_offset_ns": 2.5,
                "clock_domains_declared_asynchronous": False},
            "external_constraint_directive_counts": constraints,
            "explicit_external_IO_timing_complete": False},
        "cpld": {
            "physical_signal_pads_in_manifest": len(cpld),
            "exact_pin_map_matches": True, "clock_pin": "U20.22", "period_ns": 40,
            "nonclock_input_pins": [r["port"] for r in cpld if r["direction"] == "input" and r["port"] != "cpu_clk_3v3"],
            "output_pins": [r["port"] for r in cpld if r["direction"] == "output"],
            "offset_constraints": [line for line in ucf if re.search(r'\bOFFSET\b', line)],
            "TIG_exceptions": [line for line in ucf if re.search(r'\bTIG\b', line)],
            "explicit_external_IO_timing_complete": False},
        "required_review_groups": [
            {"group": "DA / address latch / data turnaround", "scope": "DA_IN, DA_OUT, DA_OE, ADDR_LE and bank requests", "missing": "min/max KEL/CBTD/latch timing, FPGA clock-to-pad and pad-to-register, OE turnaround, real loading and board delay corners"},
            {"group": "68030 bus responses and controls", "scope": "BUS_DSACK_N, BUS_STERM_N, BUS_BERR_N, BUS_HALT_N, BUS_AVEC_N, MC_*", "missing": "actual Rev.B motherboard input/output setup and hold windows; component and copper corners; permitted sampling window"},
            {"group": "Raspberry Pi asynchronous bundled-data interface", "scope": "PI_A, PI_D_*, PI_RD, PI_WR, PI_RESET_REQUEST, PI_IPL_N and reset sense", "missing": "physical minimum/maximum GPIO edge and data/strobe timing, synchronizer placement and recovery/removal; do not invent a periodic Pi clock"},
            {"group": "FPGA/CPLD arbitration", "scope": "HOLD_REQ, NEW_CYCLE_PERMIT, QUIESCENT_ACK, FPGA_READY, bank requests, BG", "missing": "both device clock insertion/delay corners, asynchronous handshake qualification and physical enable/release ordering"},
            {"group": "PLL and asynchronous reset/power-good", "scope": "cpu25/clk100 marker, PLL_LOCKED, CPURST, power-good and commissioning", "missing": "vendor PLL phase/jitter and generated-clock recognition, reset recovery/removal, synchronizer endpoints and combinational release behavior"}],
        "vendor_fit_STA_run": False,
        "actual_unconstrained_vendor_path_count": None,
        "timing_closure_reviewed": False,
        "notes": ["This counts declared interface bits, not post-fit timing paths. Constants and unused inputs may disappear during synthesis.",
                  "ASYNC_REG attributes and passing simulations are not I/O timing constraints.",
                  "No false-path/TIG or asynchronous clock-group exception was added. Related PLL clocks remain related.",
                  "Existing numerical copper/latch/STERM screening is evidence to build a timing budget; it is not complete vendor STA."]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"fpga_physical_pads": len(fpga), "fabric_bits": sum(map(len, physical.values())),
                      "cpld_physical_pads": len(cpld), "external_constraints_complete": False,
                      "vendor_path_count": None}))


if __name__ == "__main__":
    main()
