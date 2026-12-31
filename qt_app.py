"""Desktop chemical analysis workstation. Run with: python qt_app.py"""

import sys
import tempfile
from pathlib import Path

import pubchempy as pcp
from PySide6.QtCore import QThread, QUrl, Signal
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QApplication, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QPushButton, QSplitter, QVBoxLayout, QWidget,
)

from chemistry import calculate_descriptors, molecule_from_smiles
from viewer3d import generate_conformer, molecular_figure


class AnalysisWorker(QThread):
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, name, output_path, parent=None):
        super().__init__(parent)
        self.name = name
        self.output_path = output_path

    def run(self):
        try:
            compounds = pcp.get_compounds(self.name, "name")
            if not compounds:
                raise ValueError("No matching compound found.")
            compound = compounds[0]
            mol = molecule_from_smiles(compound.smiles)
            descriptors = calculate_descriptors(mol)
            figure = molecular_figure(generate_conformer(mol))
            figure.update_layout(height=None, autosize=True, paper_bgcolor="#141c29",
                                 scene_bgcolor="#141c29", font_color="#e3eaf4")
            figure.write_html(str(self.output_path), include_plotlyjs=True,
                              config={"scrollZoom": True, "responsive": True})
            self.completed.emit((compound.cid, compound.smiles, descriptors))
        except (pcp.PubChemPyError, ValueError, OSError, RuntimeError) as exc:
            self.failed.emit(str(exc))


class Workstation(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Batman's Chemical Analysis")
        self.resize(1100, 720)
        self.temp_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.worker = None
        self.sequence = 0

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        heading = QLabel("Batman's CHEMICAL ANALYSIS")
        heading.setObjectName("heading")
        layout.addWidget(heading)
        layout.addWidget(QLabel("PubChem lookup  |  RDKit descriptors  |  3D conformer"))

        search = QHBoxLayout()
        self.name = QLineEdit("glucose")
        self.name.setPlaceholderText("Compound name")
        self.analyze = QPushButton("Analyze compound")
        search.addWidget(self.name, 1)
        search.addWidget(self.analyze)
        layout.addLayout(search)
        self.analyze.clicked.connect(self.start_analysis)
        self.name.returnPressed.connect(self.start_analysis)

        splitter = QSplitter()
        self.viewer = QWebEngineView()
        self.viewer.setHtml("<body style='background:#141c29;color:#e3eaf4;font:16px sans-serif;padding:20px'>Analyze a compound to display its 3D model.</body>")
        splitter.addWidget(self.viewer)
        panel = QWidget()
        self.details = QFormLayout(panel)
        self.details.setContentsMargins(12, 12, 12, 12)
        self.details.addRow(QLabel("Molecular descriptors"))
        splitter.addWidget(panel)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)
        self.status = QLabel("Ready. Drag to rotate the model; scroll to zoom.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #101722; color: #e3eaf4; font-size: 14px; }
            QLabel#heading { color: #64c8dc; font-size: 23px; font-weight: bold; }
            QLineEdit { background: #1b2636; border: 1px solid #405369; border-radius: 5px; padding: 9px; }
            QPushButton { background: #64c8dc; color: #101722; border-radius: 5px; padding: 10px; font-weight: bold; }
            QPushButton:disabled { background: #405369; color: #c0c9d5; }
        """)

    def start_analysis(self):
        name = self.name.text().strip()
        if self.worker is not None or not name:
            if not name:
                self.status.setText("Enter a compound name.")
            return
        self.sequence += 1
        self.output_path = Path(self.temp_dir.name) / f"molecule_{self.sequence}.html"
        self.worker = AnalysisWorker(name, self.output_path, self)
        self.worker.completed.connect(self.show_result)
        self.worker.failed.connect(self.show_error)
        self.worker.finished.connect(self.finish_analysis)
        self.analyze.setEnabled(False)
        self.status.setText("Searching PubChem and generating 3D geometry...")
        self.worker.start()

    def show_result(self, result):
        cid, smiles, descriptors = result
        while self.details.rowCount():
            self.details.removeRow(0)
        self.details.addRow(QLabel("Molecular descriptors"))
        self.details.addRow("PubChem CID", QLabel(str(cid)))
        for key, value in descriptors.items():
            self.details.addRow(key, QLabel(f"{value:.2f}" if isinstance(value, float) else str(value)))
        smiles_label = QLabel(smiles)
        smiles_label.setWordWrap(True)
        smiles_label.setTextInteractionFlags(__import__("PySide6.QtCore", fromlist=["Qt"]).Qt.TextSelectableByMouse)
        self.details.addRow("SMILES", smiles_label)
        self.viewer.load(QUrl.fromLocalFile(str(self.output_path)))
        self.status.setText("Estimated 3D conformer. Drag to rotate; scroll to zoom.")

    def show_error(self, message):
        self.status.setText(f"Analysis failed: {message}")

    def finish_analysis(self):
        self.worker.deleteLater()
        self.worker = None
        self.analyze.setEnabled(True)

    def closeEvent(self, event):
        if self.worker is not None and self.worker.isRunning():
            self.status.setText("Please wait for the current analysis to finish before closing.")
            event.ignore()
            return
        self.viewer.stop()
        self.temp_dir.cleanup()
        event.accept()


def main():
    app = QApplication(sys.argv)
    window = Workstation()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
