"""Derive reviewable external timing inequalities from current PCB/component budgets.

The generated contract is intentionally incomplete until real motherboard,
I/O and implemented-device timing are available. No fabricated SDC is emitted.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

CONTRACT_RELATIVE = "evidence/v208/timing/TIMING_CONTRACT.json"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def status(design):
    path = design / CONTRACT_RELATIVE
    if not path.is_file():
        return {"complete": False, "reason": "external timing contract is missing", "path": CONTRACT_RELATIVE}
    data = json.loads(path.read_text())
    manifest = json.loads((design / "evidence/v198/firmware/PIN_MANIFEST.json").read_text())
    if data["source_pcb_sha256"] != manifest["pcb_sha256"]:
        raise ValueError("External timing contract belongs to another PCB")
    for relative, expected in data["design_input_sha256"].items():
        source = (design / relative).resolve()
        source.relative_to(design.resolve())
        if digest(source) != expected:
            raise ValueError("External timing contract is stale for " + relative)
    # This version derives engineering inequalities only. There is no parser
    # of vendor setup/hold/CDC reports and no hardware acceptance input here.
    # Never promote an edited JSON boolean into a validated release decision.
    if data.get("release_timing_complete") is not False:
        raise ValueError("V208 contract cannot certify release timing; vendor evidence validator is required")
    return {"complete": False, "reason": "incomplete external I/O timing and unreviewed vendor STA",
            "path": CONTRACT_RELATIVE, "sha256": digest(path),
            "derived_latch_inequalities": len(data["latch_relative_delay_limits"]) * 3,
            "blocked_groups": [row["group"] for row in data["blocked_groups"]]}


def generate(design, pcb, cam, budget_path, output):
    budget = json.loads(budget_path.read_text())
    board_sha = digest(pcb)
    manifest_path = design / "evidence/v198/firmware/PIN_MANIFEST.json"
    manifest = json.loads(manifest_path.read_text())
    if budget["pcb_sha256"] != board_sha or manifest["pcb_sha256"] != board_sha:
        raise ValueError("PCB, pin manifest and timing budget do not match")
    consumed = [design / "rtl/fpga_pad_adapter/p4000_v149_da_pad_adapter.v",
                design / "evidence/v198/firmware/p4000_v198_fpga_top_generic.json",
                cam / "SIGNAL_PATHS/SOURCE_RECEIVER_PATHS.json",
                cam / "SIGNAL_PATHS/schematic-netlist.xml",
                cam / "ASSEMBLY_REVIEW/BOM_PROCUREMENT_FULL.csv",
                cam / "OUTPUT_SHA256.json", manifest_path,
                design / "evidence/v198/firmware/GENERIC_BUILD_RESULT.json"]
    if {p.name: digest(p) for p in consumed} != budget["inputs_sha256"]:
        raise ValueError("An input consumed by the numerical timing budget changed")
    if budget["SN74LVC573APWR_requirements_ns"] != {"setup": 2.0, "hold": 1.5, "min_LE_high": 3.3}:
        raise ValueError("Re-review latch datasheet requirements")
    if sorted(row["A"] for row in budget["channels"]) != list(range(32)):
        raise ValueError("Incomplete 32-bit address latch budget")
    limits = []
    for row in budget["channels"]:
        values = [row[key] for key in ("setup_allowance_ns", "hold_allowance_ns", "LE_width_allowance_ns")]
        if not all(math.isfinite(value) and value > 0 for value in values):
            raise ValueError("No positive residual latch budget for A" + str(row["A"]))
        limits.append({"address_bit": row["A"], "DA_bit": row["DA"], "data_source": row["source"],
                       "data_sink": row["receiver"], "LE_sink": row["LE_receiver"],
                       "setup_max_relative_delay_plus_uncertainty_ns": values[0],
                       "hold_max_relative_delay_plus_uncertainty_ns": values[1],
                       "pulse_max_relative_delay_plus_uncertainty_ns": values[2],
                       "data_copper_min_max_ns": row["data_copper_ns"],
                       "LE_copper_min_max_ns": row["LE_copper_ns"],
                       "status": "DERIVED_ENGINEERING_LIMIT_NOT_STA_CLOSED"})
    pin_families = {
        key: sorted({row[key] for row in manifest["rows"] if row["ref"] == "U1" and row[key]})
        for key in ("in_pin", "out_pin", "oe_pin")}
    groups = [
        {"group": "FPGA address latch outputs", "already_available": "96 relative delay inequalities for 32 channels, exact native copper bounds, fixed launch intervals and TI latch requirements", "why_no_executable_SDC_yet": "ADDR_LE is a transaction-driven FPGA output, not a free-running external clock. Need vendor launch endpoints and rise/fall clock-to-pad corners, pulse/enable behavior and a reviewed relative timing constraint mapping.", "needed": ["Efinity placed/routed register-to-pad rise/fall min/max and output load models for DA and LE", "PLL/clock relative uncertainty at operating voltage and temperature", "board propagation/threshold bounds from the selected laminate and loading"], "all_missing_bounds_ns": None},
        {"group": "STERM synchronous response", "already_available": "Two conditional U30 temperature corners and native clock-versus-STERM copper bounds", "why_no_executable_SDC_yet": "The 2/8 ns setup/hold window is a MC68030 receiver requirement; it is not an independently established A4000D Rev.B source timing guarantee. Fabric cpu25 is a PLL output rather than the physical U1.124 reference.", "needed": ["Rev.B STERM valid/invalid limits at KEL relative to CPUCLK_EXP and their threshold/edge conditions", "actual U30 loading and transitions", "PLL input-to-fabric phase/insertion limits", "Efinity receiving-register setup/hold and input-route min/max"], "all_missing_bounds_ns": None},
        {"group": "Other 68030 bus inputs/outputs and data turnaround", "already_available": "Physical pin map and PCB paths; simulated protocol state ordering", "why_no_executable_SDC_yet": "Each DSACK/BERR/HALT/AVEC/data and control path needs its own motherboard and CBTD/latch/buffer corner budget. STERM's conditional window cannot be applied to all of them.", "needed": ["bounded Rev.B target response and data valid windows", "fitted CBTD/buffer and OE min/max behavior", "Efinity/CPLD output and input timing corners", "post-route bus drive/release non-overlap checks"], "all_missing_bounds_ns": None},
        {"group": "Raspberry Pi bundled-data asynchronous interface", "already_available": "Transport software and RTL handshake simulations", "why_no_executable_SDC_yet": "Software delays do not bound physical GPIO edge timing, multibit skew, actual input transition/load or synchronizer recovery/removal. No periodic Pi interface clock is defined.", "needed": ["measured/min-max characterized PI_A/PI_D and RD/WR ordering at the FPGA pads", "CDC endpoint and synchronizer placement reports", "reviewed datapath/skew and minimum pulse-width constraints"], "all_missing_bounds_ns": None},
        {"group": "CPLD arbitration, power-good and reset", "already_available": "24 exact CPLD LOC constraints, 40 ns clock and complete pin manifest", "why_no_executable_SDC_yet": "No ISE clock-to-pad, setup/hold or reset recovery/removal result exists; bank release and PG/commissioning paths include asynchronous/combinational behavior.", "needed": ["ISE fitted timing paths and Efinity counterpart paths", "actual clock branch/clock insertion bounds", "asynchronous PG/reset and commissioning pulse/recovery requirements", "minimum enable/disable sequence timing through external gate stacks"], "all_missing_bounds_ns": None}]
    design_inputs = {p.relative_to(design).as_posix(): digest(p) for p in consumed if p.is_relative_to(design)}
    generic_build = json.loads((design / "evidence/v198/firmware/GENERIC_BUILD_RESULT.json").read_text())
    for relative, expected in generic_build["sources"].items():
        if digest(design / relative) != expected:
            raise ValueError("Synthesis inputs changed: " + relative)
        design_inputs[relative] = expected
    for relative in ("rtl/board_v198/p4000_v198_internal.sdc", "rtl/board_v198/p4000_v198_cpld.ucf"):
        design_inputs[relative] = digest(design / relative)
    terms = {"Tvalid_DA_max": "Latest stable address at the FPGA pad after ADDRESS_SETUP launch, including both data/mux and output-enable activation",
             "Tinvalid_DA_min": "Earliest loss of valid address after TURNAROUND launch: minimum of data change, output disable and any other invalidating pad transition",
             "Tco_LE_fall_min": "Earliest closing LE falling transition clock-to-pad",
             "Tco_LE_fall_max": "Latest closing LE falling transition clock-to-pad",
             "Tco_LE_rise_max": "Latest opening LE rising transition clock-to-pad",
             "U_setup/U_hold/U_pulse": "Non-negative residual clock/PVT/threshold/modelling allowances; unknown, not zero"}
    contract = {"schema": "pistorm4000-external-timing-v208", "source_pcb_sha256": board_sha,
                "basis_budget_sha256": digest(budget_path), "design_input_sha256": design_inputs,
                "cam_input_sha256": {p.relative_to(cam).as_posix(): digest(p) for p in consumed if p.is_relative_to(cam)},
                "release_timing_complete": False, "vendor_fit_STA_run": False,
                "implemented_vendor_delay_bounds_present": False, "hardware_timing_measured": False,
                "executable_external_SDC_emitted": False,
                "latch_equations": {
                    "setup": "Tvalid_DA_max - Tco_LE_fall_min + U_setup <= setup_max_relative_delay_plus_uncertainty_ns",
                    "hold": "Tco_LE_fall_max - Tinvalid_DA_min + U_hold <= hold_max_relative_delay_plus_uncertainty_ns",
                    "pulse": "Tco_LE_rise_max - Tco_LE_fall_min + U_pulse <= pulse_max_relative_delay_plus_uncertainty_ns",
                    "terms": terms, "launch_intervals_ns": budget["launch_interval_ns"],
                    "component_requirements_ns": budget["SN74LVC573APWR_requirements_ns"],
                    "unknown_allowances_ns": {"U_setup": None, "U_hold": None, "U_pulse": None}},
                "latch_relative_delay_limits": limits,
                "worst_residual_limits_ns": {key: min(row[key] for row in limits) for key in
                    ("setup_max_relative_delay_plus_uncertainty_ns", "hold_max_relative_delay_plus_uncertainty_ns", "pulse_max_relative_delay_plus_uncertainty_ns")},
                "STERM_conditional_budget": budget["STERM"],
                "declared_FPGA_interface_bits": pin_families,
                "blocked_groups": groups,
                "PLL_datasheet_context": {"published_Q144_period_jitter_max_ns": 0.2,
                    "conditions": "T8 v5.2 Table 63 footnotes 20/21: 3.3 V and room temperature, input jitter 20 ps",
                    "applied_as_unconditional_clock_uncertainty": False,
                    "reason": "Period jitter under these conditions does not by itself bound full-temperature reference-to-capture phase error or actual Rev.B input-clock jitter."},
                "sources": [
                    {"url": "https://www.ti.com/lit/ds/symlink/sn74lvc573a.pdf", "section": "7.7, 3.3 V +/-0.3 V: setup 2 ns, hold 1.5 ns, minimum LE-high 3.3 ns"},
                    {"url": "https://www.ti.com/lit/ds/symlink/sn74lvc2g34.pdf", "section": "6.6 and Figure 2: 3.3 V +/-0.3 V, tpd 1.4..4.1 ns (-40..85 C), 1.2..4.6 ns (-40..125 C), specified loading/edges"},
                    {"url": "https://www.nxp.com/docs/en/data-sheet/MC68030EC.pdf", "section": "Parameters 60/61 at 25 MHz and note 13; receiver setup/hold requirements, not measured motherboard source timing"},
                    {"url": "https://www.efinixinc.com/docs/trion8-ds-v5.2.pdf", "section": "Table 63 and footnotes 20/21; conditional Q144 jitter test specifications"}]}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(contract, indent=2) + "\n")
    return contract


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, required=True)
    parser.add_argument("--pcb", type=Path, required=True)
    parser.add_argument("--cam", type=Path, required=True)
    parser.add_argument("--budget", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    design = args.design.resolve()
    output = args.output or design / CONTRACT_RELATIVE
    data = generate(design, args.pcb.resolve(), args.cam.resolve(), args.budget.resolve(), output)
    print(json.dumps({"source_pcb_sha256": data["source_pcb_sha256"],
                      "derived_latch_inequalities": len(data["latch_relative_delay_limits"]) * 3,
                      "worst_residual_limits_ns": data["worst_residual_limits_ns"],
                      "release_timing_complete": False, "output": str(output)}, indent=2))


if __name__ == "__main__":
    main()
