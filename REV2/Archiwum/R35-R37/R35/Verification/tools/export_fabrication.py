"""Export the six-layer prototype and a stencil for the fitted R35 assembly."""
from pathlib import Path
import shutil
import subprocess
import tempfile

import pcbnew as k

root = Path(__file__).resolve().parents[2]
pcb = root / "Hardware/Pistorm4000.kicad_pcb"
destination = root / "Produkcja/Gerber"
destination.mkdir(exist_ok=True, parents=True)
layers = "F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts"

def plot(board, layers, folder):
    subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "--no-protel-ext", "--layers", layers,
                    "--subtract-soldermask", "--precision", "6", "--check-zones",
                    "-o", str(folder), str(board)], check=True)

plot(pcb, layers, destination)
subprocess.run(["kicad-cli", "pcb", "export", "drill", "--format", "excellon",
                "--drill-origin", "absolute", "--excellon-separate-th", "--excellon-units", "mm",
                "--excellon-oval-format", "route", "--generate-report",
                "--report-path", str(root / "Kontrola/Wiercenia_R35.txt"),
                "-o", str(destination), str(pcb)], check=True)

# The bare PCB retains its pads and solder mask. Remove paste for unpopulated
# components only in a temporary board; retain the complete original job file.
with tempfile.TemporaryDirectory() as work:
    stage = Path(work)
    board = k.LoadBoard(str(pcb))
    for footprint in board.GetFootprints():
        if not footprint.GetAttributes() & k.FP_DNP:
            continue
        for pad in footprint.Pads():
            layerset = pad.GetLayerSet()
            for layer in (k.F_Paste, k.B_Paste):
                layerset.RemoveLayer(layer)
            pad.SetLayerSet(layerset)
    temp_board = stage / pcb.name
    k.SaveBoard(str(temp_board), board)
    plot(temp_board, "F.Paste,B.Paste", stage)
    for name in ("F_Paste", "B_Paste"):
        filename = f"{pcb.stem}-{name}.gbr"
        shutil.copyfile(stage / filename, destination / filename)
