"""Generate the offline assembly viewer from KiCad and the reviewed procurement BOM."""
import argparse
import csv
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
ASSEMBLY = ROOT / "Produkcja/Montaz"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("generator", type=Path, help="InteractiveHtmlBom 2.13 generate_interactive_bom.py")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        xml = Path(work) / "assembly.xml"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o",
                        str(xml), str(ROOT / "Hardware/Pistorm4000.kicad_sch")], check=True)
        tree = ET.parse(xml)
        with (ASSEMBLY / "BOM_ALL_R37.csv").open(newline="") as stream:
            catalog = {row["Designator"]: row for row in csv.DictReader(stream)}
        for part in tree.findall("components/comp"):
            row = catalog[part.attrib["ref"]]
            fields = part.find("fields")
            if fields is None:
                fields = ET.SubElement(part, "fields")
            for key in ("MPN", "LCSC Part #"):
                if not row[key]:
                    continue
                field = fields.find(f"field[@name='{key}']")
                if field is None:
                    field = ET.SubElement(fields, "field", name=key)
                field.text = row[key]
        tree.write(xml, encoding="utf-8", xml_declaration=True)
        name = "PISTORM4000_REV2_R37_iBOM"
        subprocess.run([sys.executable, str(args.generator.resolve()), "--no-browser", "--include-nets",
                        "--include-tracks", "--highlight-pin1", "selected", "--blacklist", "HA*,HPI*,R345",
                        "--extra-data-file", str(xml), "--extra-fields", "MPN,LCSC Part #",
                        "--dest-dir", str(ASSEMBLY), "--name-format", name,
                        str(ROOT / "Hardware/Pistorm4000.kicad_pcb")],
                       env={**os.environ, "INTERACTIVE_HTML_BOM_NO_DISPLAY": "1"}, check=True)
    viewer = ASSEMBLY / (name + ".html")
    html = viewer.read_text()
    licence = (ASSEMBLY / "InteractiveHtmlBom-LICENSE.txt").read_text()
    html = html.replace("<head>", "<head>\n<!-- Embedded viewer licence\n" + licence + "\n-->", 1)
    title = html.index('</div>', html.index('<div id="title"')) + len('</div>')
    notice = ('<div style="font-size:11px">RetroZen · R37 · sprzęt do użytku prywatnego '
              'i niekomercyjnego / private, non-commercial hardware use</div>')
    viewer.write_text(html[:title] + notice + html[title:])


if __name__ == "__main__":
    main()
