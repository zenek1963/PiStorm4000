"""Run the R38 board testbenches against the same source lists used by Efinity and ISE."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

BOARD = Path(__file__).resolve().parents[1] / "R38"
RTL = BOARD / "Design/rtl/board_v198"
TESTS = BOARD / "Design/tools/v198/validation"
SUITES = {
    "tb_board_reset_acceptance": [
        "", "CHECK_PI_CONTROL", "CHECK_BERR_CLOCK", "CHECK_HOLD_STERM", "CHECK_ASYNC_PORT",
        "CHECK_RW_SIZE", "CHECK_FC", "CHECK_IPL", "CHECK_HALT", "CHECK_CACHE", "CHECK_RMC_RESET"
    ],
    "tb_cpld_reset_acceptance": ["", "CHECK_BGACK"],
    "tb_addr_le": ["", "TEST_U8", "TEST_U9", "TEST_U10", "TEST_U11"],
    "tb_gpio15": ["", "FULL_BUS"],
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="write the report to this file after all tests pass")
    args = parser.parse_args()
    project = ET.parse(RTL / "p4000_v198.xml")
    src = [RTL / elem.attrib["name"] for elem in project.findall(".//{*}design_file")]
    cpld = (RTL / "p4000_v198_cpld.prj").read_text().splitlines()
    src.extend(RTL / shlex.split(line)[2] for line in cpld if line.strip())
    pcb = BOARD / "Hardware/Pistorm4000.kicad_pcb"
    report = {"pcb_sha256": hashlib.sha256(pcb.read_bytes()).hexdigest(), "simulations": []}
    with tempfile.TemporaryDirectory() as working:
        binary = Path(working) / "test.vvp"
        for bench, modes in SUITES.items():
            for mode in modes:
                override = ["-P", f"{bench}.{mode}=1"] if mode else []
                subprocess.run(["iverilog", "-g2012", "-s", bench, *override, "-o", binary,
                                *src, TESTS / (bench + ".sv")], check=True)
                output = subprocess.check_output(["vvp", binary], text=True, timeout=60)
                passes = [line for line in output.splitlines() if "PASS" in line]
                if not passes:
                    raise RuntimeError(f"No passing assertion summary from {bench} {mode}: {output}")
                report["simulations"].append({"bench": bench, "mode": mode or "default",
                                              "pass_messages": passes})
                print(bench, mode or "default", passes[-1], flush=True)
        cn651 = Path(working) / "cn651.json"
        subprocess.run([sys.executable, BOARD / "Verification/tools/check_cn651_rtl.py",
                        "--out", cn651], check=True)
        report["cn651"] = json.loads(cn651.read_text())
    if args.out:
        args.out.write_text(json.dumps(report, indent=2) + "\n")

if __name__ == "__main__":
    main()
