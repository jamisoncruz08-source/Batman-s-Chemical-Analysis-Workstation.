"""Capture a real Qt window using a local caffeine example, without network access."""

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_FONTDIR", str(Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

from chemistry import calculate_descriptors, molecule_from_smiles
from main import Workstation
from instrument_panel import ComparisonDialog
from viewer3d import generate_conformer


def main():
    app = QApplication([])
    if sys.platform == "win32":
        font_path = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "segoeui.ttf"
        font_id = QFontDatabase.addApplicationFont(str(font_path))
        families = QFontDatabase.applicationFontFamilies(font_id)
        if families:
            app.setFont(QFont(families[0], 10))
    window = Workstation()
    mol = molecule_from_smiles("CN1C(=O)N(C)c2ncn(C)c2C1=O")
    window.name.setText("caffeine (local demo)")
    window.show_result((2519, "CN1C(=O)N(C)c2ncn(C)c2C1=O", calculate_descriptors(mol),
                        generate_conformer(mol)))
    window.show()
    app.processEvents()
    window.viewer.parentWidget().setSizes([760, 320])
    app.processEvents()
    output = Path(__file__).resolve().parents[1] / "docs" / "images" / "workstation.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    if not window.grab().save(str(output)):
        raise OSError(f"Could not save screenshot to {output}")
    dialog = ComparisonDialog(None, "caffeine", window)
    dialog.second.setText("aspirin")
    dialog.names = ["caffeine", "aspirin"]
    for cid, smiles in [(2519, "CN1C(=O)N(C)c2ncn(C)c2C1=O"), (2244, "CC(=O)Oc1ccccc1C(=O)O")]:
        mol = molecule_from_smiles(smiles)
        dialog.receive_result((cid, smiles, calculate_descriptors(mol), generate_conformer(mol)))
    dialog.populate_table()
    dialog.status.setText("Local examples. Numeric differences are B minus A.")
    dialog.show()
    app.processEvents()
    if not dialog.grab().save(str(output.with_name("comparison.png"))):
        raise OSError("Could not save comparison screenshot")
    dialog.close()
    window.close()


if __name__ == "__main__":
    main()
