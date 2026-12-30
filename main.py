"""Native PySide6 chemical analysis workstation. Run with: python main.py"""

import logging
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QLineEdit, QMainWindow,
    QPushButton, QSplitter, QVBoxLayout, QWidget,
)

from analysis import AnalysisError, analyze_compound
from instrument_panel import ComparisonDialog, DescriptorPanel
from qt_viewer import MoleculeViewer

logger = logging.getLogger(__name__)
ICON_PATH = Path(__file__).resolve().parent / "pics" / "batman.ico"


class AnalysisWorker(QThread):
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, name, parent=None):
        super().__init__(parent)
        self.name = name

    def run(self):
        try:
            self.completed.emit(analyze_compound(self.name))
        except AnalysisError as exc:
            self.failed.emit(str(exc))
        except Exception:
            logger.exception("Unexpected compound analysis failure")
            self.failed.emit("An unexpected error occurred. See the terminal log for details.")


class Workstation(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Batman's Chemical Analysis Workstation")
        self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.resize(1100, 720)
        self.worker = None
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        heading = QLabel("CHEMICAL ANALYSIS")
        heading.setObjectName("heading")
        layout.addWidget(heading)
        layout.addWidget(QLabel("PubChem lookup  |  RDKit descriptors  |  3D conformer"))

        search = QHBoxLayout()
        self.name = QLineEdit("glucose")
        self.name.setAccessibleName("Compound name")
        self.name.setPlaceholderText("Compound name")
        self.analyze = QPushButton("Analyze compound")
        self.reset = QPushButton("Reset view")
        self.compare = QPushButton("Compare compounds")
        self.compare.clicked.connect(self.open_comparison)
        self.reset.clicked.connect(lambda: self.viewer.reset_view())
        search.addWidget(self.name, 1)
        search.addWidget(self.analyze)
        search.addWidget(self.compare)
        search.addWidget(self.reset)
        layout.addLayout(search)
        self.analyze.clicked.connect(self.start_analysis)
        self.name.returnPressed.connect(self.start_analysis)

        splitter = QSplitter()
        self.viewer = MoleculeViewer()
        splitter.addWidget(self.viewer)
        self.details = DescriptorPanel()
        splitter.addWidget(self.details)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)
        self.status = QLabel("Ready. Drag to rotate the model; scroll to zoom.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #080d18; color: #e3eaf4; font-size: 14px; }
            QLabel#heading { color: #a3b8de; font-size: 23px; font-weight: bold; }
            QLineEdit { background: #111c30; border: 1px solid #283a57; border-radius: 5px; padding: 9px; }
            QPushButton { background: #24395d; color: #e3eaf4; border-radius: 5px; padding: 10px; font-weight: bold; }
            QPushButton:hover { background: #304b77; }
            QPushButton:disabled { background: #1b2941; color: #aab7cc; }
            QScrollArea#readout { background: #10192b; border: 1px solid #263752; border-radius: 6px; }
            QWidget#readoutRow { background: #10192b; }
            QLabel#panelTitle { color: #e3eaf4; font-size: 16px; font-weight: bold; padding: 5px; }
            QLabel#readoutValue { color: #e3eaf4; font-weight: normal; }
            QTableWidget { background: #10192b; gridline-color: #263752; }
            QHeaderView::section { background: #182640; color: #c0cfee; padding: 6px; }
        """)

    def open_comparison(self):
        dialog = ComparisonDialog(AnalysisWorker, self.name.text().strip(), self)
        dialog.exec()

    def start_analysis(self):
        name = self.name.text().strip()
        if self.worker is not None or not name:
            if not name:
                self.status.setText("Enter a compound name.")
            return
        self.worker = AnalysisWorker(name, self)
        self.worker.completed.connect(self.show_result)
        self.worker.failed.connect(self.show_error)
        self.worker.finished.connect(self.finish_analysis)
        self.analyze.setEnabled(False)
        self.status.setText("Searching PubChem and generating 3D geometry...")
        self.worker.start()

    def show_result(self, result):
        cid, smiles, descriptors, model = result
        self.details.set_result(result)
        self.viewer.set_molecule(model)
        self.status.setText("Estimated 3D conformer. Drag to rotate; scroll to zoom.")

    def show_error(self, message):
        self.status.setText(f"Analysis failed: {message} Previous results, if shown, are unchanged.")

    def finish_analysis(self):
        self.worker.deleteLater()
        self.worker = None
        self.analyze.setEnabled(True)

    def closeEvent(self, event):
        if self.worker is not None and self.worker.isRunning():
            self.status.setText("Please wait for the current analysis to finish before closing.")
            event.ignore()
            return
        event.accept()


def main():
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    window = Workstation()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
