"""Sprawdzenie pakietu i osobne uruchomienia instalacji ISE i Efinity."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
DESIGN = ROOT / "Design"
FIRMWARE = DESIGN / "tools/v198/firmware"
PCB = ROOT / "Hardware/Pistorm4000.kicad_pcb"
PCB_SHA256 = "ea0166630f642a3a5a501275ea429be770a179f8455b24ac2e7c6db4eefbce89"
sys.path.insert(0, str(FIRMWARE))
import build_vendor


def check_inputs():
    manifest = DESIGN / "evidence/v198/firmware/PIN_MANIFEST.json"
    native = json.loads((ROOT / "Sprawdzenie/pady_KiCad.json").read_text())
    pins = json.loads(manifest.read_text())
    fpga_pcb, _ = build_vendor.fpga_inputs(DESIGN)
    cpld_pcb, _ = build_vendor.cpld_inputs(DESIGN / "rtl", manifest)
    hashes = (hashlib.sha256(PCB.read_bytes()).hexdigest(), native["sha256"],
              pins["pcb_sha256"], fpga_pcb, cpld_pcb)
    if any(value != PCB_SHA256 for value in hashes):
        raise SystemExit("Błędna wersja PCB lub przypisań pinów.")
    for ref, count in (("U1", 92), ("U20", 24)):
        rows = [row for row in pins["rows"] if row["ref"] == ref]
        if len(set(row["pin"] for row in rows)) != count or len(rows) != count:
            raise SystemExit("Niekompletna lista sygnałów " + ref)
        for row in rows:
            if row["net"] != native["components"][ref]["pins"][row["pin"]]:
                raise SystemExit(f"Niezgodność sieci {ref}.{row['pin']}")
    print("REV.2 R38: PCB i przypisania 92 pinów U1 oraz 24 pinów U20 zgodne.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tryb", choices=["sprawdz", "cpld", "fpga"], default="sprawdz", nargs="?")
    parser.add_argument("--wyniki", type=Path, default=ROOT / "Uruchomienia")
    args = parser.parse_args()
    check_inputs()
    if args.tryb == "sprawdz":
        return
    build_vendor.tool_paths(args.tryb)
    args.wyniki.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix=args.tryb + "-", dir=str(args.wyniki.resolve())))
    print("Katalog tego uruchomienia:", out, flush=True)
    subprocess.run([sys.executable, FIRMWARE / "build_vendor.py", args.tryb, "--output", out], check=True)
    receipts = list(out.glob("*/implementation.json"))
    if len(receipts) != 1:
        raise SystemExit("Brakuje jednoznacznego raportu implementacji.")
    impl = receipts[0].parent
    verify = build_vendor.verify_fpga_result if args.tryb == "fpga" else build_vendor.verify_cpld_result
    info = verify(DESIGN, impl, PCB)
    (out / "sprawdzenie_implementacji.json").write_text(json.dumps(info, indent=2) + "\n")
    print("Plik po implementacji:", info["raw_spi_binary" if args.tryb == "fpga" else "jedec"])
    print("Raport czasowy do przeglądu:", info["review_timing_report"])


if __name__ == "__main__":
    main()
