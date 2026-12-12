"""One-hot transfer checks for the V211 wiring and the A4000D Rev.B CN651 pinout."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--rtl', type=Path, default=root/'Design/rtl/fpga_pad_adapter/p4000_v149_da_pad_adapter.v')
parser.add_argument('--table', type=Path, default=root/'Verification/KEL/V211_kolejnosc_64_bitow.csv')
parser.add_argument('--iverilog', default='iverilog')
parser.add_argument('--vvp', default='vvp')
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
checks = []
expected_bits = {'A': set(), 'D': set()}
with args.table.open() as stream:
    for row in csv.DictReader(stream):
        bus, digit = row['CN651_A4000D_RevB'].split('_')
        bit = int(digit)
        assert bit not in expected_bits[bus]
        expected_bits[bus].add(bit)
        wire = int(row['fizyczny_bit_DA_FPGA'])
        operations = [('address', 'address_to_da', bit, wire)] if bus == 'A' else [
            ('write', 'data_to_da', bit, wire), ('read', 'da_to_data', wire, bit)]
        for label, fn, src, dest in operations:
            checks.append(f'if (dut.{fn}(32\'h{1 << src:08x}) !== 32\'h{1 << dest:08x}) $display("MISMATCH {label} {bit}");')
assert all(bits == set(range(32)) for bits in expected_bits.values())
testbench = 'module test; p4000_v149_da_pad_adapter dut(); initial begin\n' + '\n'.join(checks) + '\n$finish; end endmodule\n'
with tempfile.TemporaryDirectory() as work:
    src = Path(work)/'cn651.sv'
    exe = Path(work)/'cn651.vvp'
    src.write_text(testbench)
    subprocess.run([args.iverilog, '-g2012', '-s', 'test', '-o', exe, args.rtl, src], check=True)
    output = subprocess.check_output([args.vvp, exe], text=True)
mismatches = [line for line in output.splitlines() if line.startswith('MISMATCH ')]
result = {'tested':len(checks), 'passed':len(checks)-len(mismatches), 'mismatches':mismatches,
          'rtl_sha256':hashlib.sha256(args.rtl.read_bytes()).hexdigest(),
          'table_sha256':hashlib.sha256(args.table.read_bytes()).hexdigest()}
args.out.write_text(json.dumps(result, indent=2)+'\n')
print(f"{result['passed']} of {result['tested']} CN651 checks passed.")
raise SystemExit(int(bool(mismatches)))
