"""Offline provenance verification for the ISE result selected by the operator."""
import argparse
import json
from pathlib import Path
from build_vendor import ROOT, verify_cpld_result

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('implementation',type=Path,help='A completed cpld-* run directory')
parser.add_argument('pcb',type=Path,help='Exact native PCB intended for programming')
args=parser.parse_args()
print(json.dumps(verify_cpld_result(ROOT, args.implementation.resolve(), args.pcb),indent=2))
