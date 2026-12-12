"""Offline provenance verification for one Efinity result and the native PCB."""
import argparse
import json
from pathlib import Path
from build_vendor import ROOT, verify_fpga_result

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("implementation", type=Path, help="A completed fpga-* run directory")
parser.add_argument("pcb", type=Path, help="Exact native PCB intended for programming")
args = parser.parse_args()
print(json.dumps(verify_fpga_result(ROOT, args.implementation.resolve(), args.pcb), indent=2))
