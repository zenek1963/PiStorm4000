#!/usr/bin/env python3
"""Bind digital PLL/STERM testing to the actual manifest, SDC and timing budget.

The source-valid interval remains conditional on an A4000 motherboard guarantee;
passing this regression is not vendor STA, an analog model or hardware release.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


EXPECTED_TEMPERATURES = ("-40..85 C", "-40..125 C")
EXPECTED_LABELS = ("nominal", "old_5ns_mutation")


def validate_corners(contract, phase):
    """Reject incomplete/duplicated coverage before invoking the simulator."""
    import math
    corners = contract["STERM_conditional_budget"].get("cases")
    if (not isinstance(corners, list) or len(corners) != len(EXPECTED_TEMPERATURES)
            or any(not isinstance(corner, dict) for corner in corners)):
        raise ValueError("Exactly two reviewed U30 timing corners are required")
    temperatures = [corner.get("U30_temperature") for corner in corners]
    if sorted(temperatures, key=str) != sorted(EXPECTED_TEMPERATURES):
        raise ValueError("U30 timing corners must contain each reviewed temperature exactly once")
    for corner in corners:
        start = corner.get("latest_data_valid_ns")
        end = corner.get("earliest_end_of_data_valid_ns")
        if (not isinstance(start, (int, float)) or not isinstance(end, (int, float))
                or not math.isfinite(start) or not math.isfinite(end)
                or not (0 < start < phase < end < 5.0)):
            raise ValueError("Each conditional aperture must isolate the old 5 ns test defect")
    return corners


def complete_aperture_coverage(cases):
    expected = {(temperature, label) for temperature in EXPECTED_TEMPERATURES
                for label in EXPECTED_LABELS}
    keys = [(case["temperature"], case["label"]) for case in cases]
    return (len(keys) == len(expected) and set(keys) == expected
            and all(case["pass"] for case in cases)
            and all(case["scenarios"] == 9 and case["checks"] >= 256
                    for case in cases if case["label"] == "nominal"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    design, out, runtime = args.design.resolve(), args.out.resolve(), args.runtime.resolve()
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    manifest_path = design / "evidence/v198/firmware/PIN_MANIFEST.json"
    contract_path = design / "evidence/v208/timing/TIMING_CONTRACT.json"
    sdc_path = design / "rtl/board_v198/p4000_v198_internal.sdc"
    manifest, contract = (json.loads(p.read_text()) for p in (manifest_path, contract_path))
    if manifest["pcb_sha256"] != contract["source_pcb_sha256"]:
        raise ValueError("Conditional envelope and pin manifest belong to different PCBs")
    pll = manifest["pll"]
    required = {"reference_mhz": 25, "CLKOUT0_PHASE": 0, "CLKOUT1_PHASE": 90,
                "CLKOUT0_DIV": 16, "CLKOUT1_DIV": 4,
                "CLKOUT0_PIN": "cpu25", "CLKOUT1_PIN": "clk100"}
    if any(pll.get(key) != value for key, value in required.items()):
        raise ValueError("PLL configuration changed; re-review this clock model")
    period = 1000 / (pll["postdivider_mhz"] / pll["CLKOUT1_DIV"])
    phase = period * pll["CLKOUT1_PHASE"] / 360
    sdc = [line.strip() for line in sdc_path.read_text().splitlines()
           if line.strip() and not line.lstrip().startswith("#")]
    expected_clocks = [
        "create_clock -name cpu25 -period 40.000 -waveform {0.000 20.000} [get_ports {cpu25}]",
        "create_generated_clock -name clk100 -source [get_ports {cpu25}] -edges {1 2 3} -edge_shift {2.500 -12.500 -27.500} [get_ports {clk100}]"]
    if sdc[:2] != expected_clocks or phase != 2.5 or period != 10:
        raise ValueError("SDC and manifest must describe the same tested PLL relationship")
    contract_phase = contract["STERM_conditional_budget"]["nominal_fabric_sample_ns"]
    if contract_phase != phase:
        raise ValueError("Timing envelope uses a different fabric phase")
    corners = validate_corners(contract, phase)
    top_test_paths = [
        "tools/v198/validation/tb_board_reset_acceptance.sv",
        "tools/v198/validation/tb_top_iack_acceptance.sv",
        "tools/v198/validation/tb_top_tas_acceptance.sv",
        "tools/v203/gpio_kel/tb_gpio_kel.sv",
        "tools/v204/dma/tb_dma.sv"]
    clock_model = "initial begin #2.5; forever begin clk100=1; #5; clk100=0; #5; end end"
    for relative in top_test_paths:
        if clock_model not in (design / relative).read_text():
            raise ValueError("Integrated test is not using the reviewed PLL phase: " + relative)
    rtl = [design / "rtl/board_v198/p4000_v198_clock_reset.v",
           design / "rtl/board_v198/p4000_v198_response_capture.v"]
    engine_path = design / "rtl/fpga_pad_adapter/p4000_v149_cycle_engine_candidate.v"
    inputs = [manifest_path, contract_path, sdc_path, *rtl, engine_path,
              here / "tb_pll_response_aperture.sv", here / "tb_late_response_errors.sv",
              Path(__file__).resolve(), *(design / path for path in top_test_paths)]
    hashes = {str(path): digest(path) for path in inputs}
    executable = out / "aperture.vvp"
    compile_command = [str(runtime / "bin/iverilog"), "-g2012", "-Wall", "-s",
                       "tb_pll_response_aperture", "-o", str(executable),
                       *map(str, rtl), str(here / "tb_pll_response_aperture.sv")]
    compiled = subprocess.run(compile_command, capture_output=True, text=True, timeout=60)
    (out / "compile.log").write_text(compiled.stdout + compiled.stderr)
    if compiled.returncode:
        raise SystemExit("Compile failed: " + str(out / "compile.log"))
    cases = []
    for index, corner in enumerate(corners):
        start = corner["latest_data_valid_ns"]
        end = corner["earliest_end_of_data_valid_ns"]
        if not (0 < start < phase < end < 5.0):
            raise ValueError("The conditional aperture no longer isolates the old 5 ns test defect")
        for label, tested_phase, expected_pass in (("nominal", phase, True), ("old_5ns_mutation", 5.0, False)):
            command = [str(runtime / "bin/vvp"), str(executable),
                       f"+FABRIC_PHASE_NS={tested_phase:.6f}",
                       f"+VALID_BEGIN_NS={start:.9f}", f"+VALID_END_NS={end:.9f}"]
            run = subprocess.run(command, capture_output=True, text=True, timeout=60)
            output = run.stdout + run.stderr
            (out / f"corner_{index}_{label}.log").write_text(output)
            match = re.search(r"PLL_APERTURE_PASS\|scenarios=(\d+)\|checks=(\d+)\|marker_edges=(\d+)", output)
            observed_pass = run.returncode == 0 and bool(match)
            rejected_reason = "PLL_APERTURE_FAIL|condition=accepted_valid_conditional_window" in output
            cases.append({"temperature": corner["U30_temperature"], "label": label,
                          "fabric_phase_ns": tested_phase, "valid_window_ns": [start, end],
                          "expected_success": expected_pass, "observed_success": observed_pass,
                          "pass": observed_pass if expected_pass else run.returncode != 0 and rejected_reason,
                          "negative_control_rejected_for_missed_STERM": rejected_reason,
                          "scenarios": int(match[1]) if match else None,
                          "checks": int(match[2]) if match else None,
                          "marker_edges": int(match[3]) if match else None,
                          "returncode": run.returncode, "command": command})
    late_executable = out / "late_response.vvp"
    late_compile = [str(runtime / "bin/iverilog"), "-g2012", "-Wall", "-s",
                    "tb_late_response_errors", "-o", str(late_executable),
                    *map(str, rtl), str(engine_path), str(here / "tb_late_response_errors.sv")]
    built = subprocess.run(late_compile, capture_output=True, text=True, timeout=60)
    (out / "late_response_compile.log").write_text(built.stdout + built.stderr)
    if built.returncode:
        raise SystemExit("Late-error regression did not compile")
    late_command = [str(runtime / "bin/vvp"), str(late_executable)]
    late_run = subprocess.run(late_command, capture_output=True, text=True, timeout=60)
    (out / "late_response_simulate.log").write_text(late_run.stdout + late_run.stderr)
    late_match = re.search(r"LATE_RESPONSE_PASS\|scenarios=(\d+)\|checks=(\d+)", late_run.stdout)
    late = {"pass": (late_run.returncode == 0 and bool(late_match)
                     and int(late_match[1]) == 240 and int(late_match[2]) >= 2520),
            "scenarios": int(late_match[1]) if late_match else None,
            "checks": int(late_match[2]) if late_match else None,
            "compile_command": late_compile, "simulate_command": late_command,
            "sources": [{"url": "https://www.nxp.com/docs/en/data-sheet/MC68030EC.pdf",
                         "section": "#48, 25 MHz: first DSACKx to BERR/HALT asserted <=25 ns; note 2 permits synchronous #47A>=2 ns setup plus #27A>=5 ns late-BERR setup at the following fall"},
                        {"url": "https://www.nxp.com/docs/en/reference-manual/MC68030UM.pdf",
                         "section": "7.5.1 Bus Errors: BERR precedence and the next-falling-edge alternative after STERM"}],
            "scope": "Actual marker, collector and cycle-engine RTL; reads/writes, asynchronous DSACK, synchronous DSACK and STERM; BERR/HALT/retry priorities. Error arrival is bounded by the source protocol model; external delay, analog setup/hold and metastability are not simulated."}
    aperture_coverage_complete = complete_aperture_coverage(cases)
    unchanged = hashes == {str(path): digest(path) for path in inputs}
    result = {"schema": "p4000.v209.pll_response_aperture.v1",
              "pass": aperture_coverage_complete and late["pass"] and unchanged,
              "source_pcb_sha256": manifest["pcb_sha256"], "input_sha256": hashes,
              "inputs_unchanged": unchanged, "compile_command": compile_command,
              "nominal_fabric_phase_ns": phase, "corrected_integrated_testbenches": top_test_paths,
              "aperture_coverage_complete": aperture_coverage_complete,
              "required_aperture_runs": len(EXPECTED_TEMPERATURES) * len(EXPECTED_LABELS),
              "cases": cases, "late_error_response": late, "RTL_changed": False, "PLL_changed": False,
              "vendor_STA_run": False, "motherboard_source_window_verified": False,
              "scope": "Digital clock marker and response collector use actual RTL; conditional valid windows are read from the current PCB/component contract. Tests now exercise the manifest/SDC +2.5 ns phase; the former +5 ns model is a required failing negative control.",
              "limitations": ["The MC68030 2/8 ns receiver requirement is not an independently guaranteed A4000D Rev.B source window.",
                              "No FPGA input routing, register setup/hold, clock insertion, jitter, PVT or metastability is simulated.",
                              "PLL primitive behavior, external timing closure and physical cold boot remain unqualified."]}
    (out / "RESULT.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"pass": result["pass"], "nominal_phase_ns": phase,
                      "late_errors": {key: late[key] for key in ("pass", "scenarios", "checks")},
                      "cases": [{key: case[key] for key in ("temperature", "label", "pass", "scenarios", "checks")}
                                for case in cases]}, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
