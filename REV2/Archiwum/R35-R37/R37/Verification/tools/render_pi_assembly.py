"""Render the production PCB with the Pi assembly placed at HPI1 in a temporary project."""
import shutil
import subprocess
import tempfile
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[2]
HARDWARE = ROOT / "Hardware"
VIEWS = ROOT / "3D"
MODEL = VIEWS / "Pi3Aplus_HPI1_13mm.step"


def main():
    with tempfile.TemporaryDirectory() as work:
        scene = Path(work) / "Hardware"
        shutil.copytree(HARDWARE, scene)
        board_path = scene / "Pistorm4000.kicad_pcb"
        board = pcbnew.LoadBoard(str(board_path))
        anchor = board.FindFootprintByReference("HPI1")
        assert not anchor.IsFlipped() and anchor.GetOrientationDegrees() == 0
        assert anchor.GetPosition() == pcbnew.VECTOR2I(pcbnew.FromMM(122.5), pcbnew.FromMM(9.5))
        assert not list(anchor.Models())
        pi = pcbnew.FP_3DMODEL()
        pi.m_Filename = str(MODEL)
        anchor.Add3DModel(pi)
        assert pcbnew.SaveBoard(str(board_path), board)
        for name, side, rotation, height, zoom in (
            ("gora", "top", "0,0,0", 1350, 1.52),
            ("bok", "front", "4,0,-12", 820, 2.43),
        ):
            target = VIEWS / f"PISTORM4000_R37_Pi3Aplus_{name}.png"
            subprocess.run(["kicad-cli", "pcb", "render", "--width", "2250", "--height",
                            str(height), "--quality", "high", "--side", side,
                            f"--rotate={rotation}", "--zoom", str(zoom),
                            "--light-side", "0.68", "--light-camera", "0.52",
                            "--background", "opaque", "-o", str(target), str(board_path)],
                           check=True)


if __name__ == "__main__":
    main()
