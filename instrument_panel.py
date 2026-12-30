"""Instrument-style molecular readout and side-by-side comparison UI."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QScrollArea, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)


def format_value(value):
    return f"{value:.2f}" if isinstance(value, float) else str(value)


class DescriptorPanel(QScrollArea):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("readout")
        self.setWidgetResizable(True)
        self.setMinimumWidth(280)
        self.content = QWidget()
        self.layout = QVBoxLayout(self.content)
        self.layout.setContentsMargins(14, 16, 14, 16)
        self.layout.setSpacing(9)
        self.setWidget(self.content)
        self.set_result(None)

    def set_result(self, result):
        while self.layout.count():
            item = self.layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        title = QLabel("MOLECULAR READOUT")
        title.setObjectName("panelTitle")
        self.layout.addWidget(title)
        if result is None:
            self.layout.addWidget(QLabel("Awaiting compound analysis"))
            self.layout.addStretch()
            return
        cid, smiles, descriptors = result[:3]
        for key, value in {"PubChem CID": cid, **descriptors}.items():
            row = QWidget()
            row.setObjectName("readoutRow")
            line = QHBoxLayout(row)
            line.setContentsMargins(10, 7, 10, 7)
            line.addWidget(QLabel(key), 1)
            label = QLabel(format_value(value))
            label.setObjectName("readoutValue")
            label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            line.addWidget(label)
            self.layout.addWidget(row)
        label = QLabel(f"SMILES\n{smiles}")
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.layout.addWidget(label)
        self.layout.addStretch()


class ComparisonDialog(QDialog):
    def __init__(self, worker_factory, initial_name="", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Compound comparison")
        self.resize(780, 520)
        self.worker_factory = worker_factory
        self.worker = None
        self.results = []
        self.names = []
        layout = QVBoxLayout(self)
        title = QLabel("COMPOUND COMPARISON")
        title.setObjectName("panelTitle")
        layout.addWidget(title)
        inputs = QGridLayout()
        self.first = QLineEdit(initial_name)
        self.second = QLineEdit()
        self.first.setPlaceholderText("First compound")
        self.second.setPlaceholderText("Second compound")
        inputs.addWidget(QLabel("Compound A"), 0, 0)
        inputs.addWidget(QLabel("Compound B"), 0, 1)
        inputs.addWidget(self.first, 1, 0)
        inputs.addWidget(self.second, 1, 1)
        layout.addLayout(inputs)
        self.compare = QPushButton("Compare compounds")
        self.compare.clicked.connect(self.start_comparison)
        layout.addWidget(self.compare)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Property", "Compound A", "Compound B", "B - A"])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)
        self.status = QLabel("Enter two compound names to compare calculated descriptors.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

    def start_comparison(self):
        if self.worker is not None:
            return
        self.names = [self.first.text().strip(), self.second.text().strip()]
        if not all(self.names):
            self.status.setText("Enter both compound names.")
            return
        self.results = []
        self.table.setRowCount(0)
        self.compare.setEnabled(False)
        self.first.setEnabled(False)
        self.second.setEnabled(False)
        self.run_next()

    def run_next(self):
        name = self.names[len(self.results)]
        self.status.setText(f"Analyzing {name}...")
        self.worker = self.worker_factory(name, self)
        self.worker.completed.connect(self.results.append)
        self.worker.failed.connect(self.comparison_failed)
        self.worker.finished.connect(self.worker_finished)
        self.worker.start()

    def comparison_failed(self, message):
        self.status.setText(f"Comparison failed: {message}")
        self.results = []

    def worker_finished(self):
        self.worker.deleteLater()
        self.worker = None
        if len(self.results) == 1:
            self.run_next()
            return
        if len(self.results) == 2:
            self.populate_table()
            self.status.setText("Comparison complete. Numeric differences are B minus A.")
        self.compare.setEnabled(True)
        self.first.setEnabled(True)
        self.second.setEnabled(True)

    def populate_table(self):
        a, b = self.results
        self.table.setHorizontalHeaderLabels(["Property", self.names[0], self.names[1], "B - A"])
        rows = {"PubChem CID": (a[0], b[0])}
        rows.update({key: (value, b[2].get(key)) for key, value in a[2].items()})
        self.table.setRowCount(len(rows))
        for row, (key, (left, right)) in enumerate(rows.items()):
            delta = f"{right - left:+.2f}" if isinstance(left, (int, float)) and isinstance(right, (int, float)) and key != "PubChem CID" else "-"
            for col, value in enumerate((key, format_value(left), format_value(right), delta)):
                self.table.setItem(row, col, QTableWidgetItem(value))
        self.table.resizeColumnsToContents()

    def reject(self):
        if self.worker is not None:
            self.status.setText("Please wait for the current comparison to finish.")
            return
        super().reject()

    def closeEvent(self, event):
        if self.worker is not None:
            event.ignore()
        else:
            super().closeEvent(event)
