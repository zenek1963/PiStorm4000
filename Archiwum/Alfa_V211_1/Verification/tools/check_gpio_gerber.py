"""Compare attributed top-copper flashes from KiCad with all 40 verified Pi contact positions."""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

gerber, table, output = map(Path, sys.argv[1:])
source = gerber.read_text()
assert '%FSLAX46Y46*%' in source and '%MOMM*%' in source
pattern = re.compile(r'%TO\.P,JGPIO,(\d+)\*%\s+%TO\.N,([^*]+)\*%\s+X(-?\d+)Y(-?\d+)D03\*')
pads = {}
for pin, net, x, y in pattern.findall(source):
    assert int(pin) not in pads
    pads[int(pin)] = (net, int(x), -int(y))
with table.open() as stream:
    expected = {
        int(row['pin_Pi']): (row['expected'], round(float(row['x_mm'])*1e6), round(float(row['SMT_land_y_mm'])*1e6))
        for row in csv.DictReader(stream)
    }
assert set(pads) == set(expected) == set(range(1, 41))
for pin in expected:
    assert pads[pin] == expected[pin], (pin, pads[pin], expected[pin])
result = {'contacts_verified': len(pads), 'net_and_flash_position_match': True,
          'gerber_sha256': hashlib.sha256(gerber.read_bytes()).hexdigest(),
          'mating_table_sha256': hashlib.sha256(table.read_bytes()).hexdigest()}
output.write_text(json.dumps(result, indent=2)+'\n')
print(f"{len(pads)} contacts matched in {gerber.name}")
