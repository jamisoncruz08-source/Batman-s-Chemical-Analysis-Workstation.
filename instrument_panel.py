"""Instrument-style molecular readout and side-by-side comparison UI."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QGridLayout, QHeaderView, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QScrollArea, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from qt_viewer import MoleculeViewer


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
        self.resize(980, 800)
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
        actions = QHBoxLayout()
        actions.addWidget(self.compare)
        self.reset = QPushButton("Reset both views")
        self.reset.clicked.connect(self.reset_views)
        self.reset.setEnabled(False)
        actions.addWidget(self.reset)
        actions.addStretch()
        actions.addWidget(QLabel("Drag to rotate  |  Scroll to zoom"))
        layout.addLayout(actions)
        splitter = QSplitter(Qt.Orientation.Vertical)
        models = QWidget()
        pair = QHBoxLayout(models)
        pair.setContentsMargins(0, 0, 0, 0)
        self.viewers = [MoleculeViewer(), MoleculeViewer()]
        self.labels = []
        for side, viewer in zip("AB", self.viewers):
            column = QVBoxLayout()
            label = QLabel(f"Compound {side}")
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setObjectName("panelTitle")
            self.labels.append(label)
            column.addWidget(label)
            column.addWidget(viewer, 1)
            pair.addLayout(column, 1)
        splitter.addWidget(models)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Property", "Compound A", "Compound B", "B - A"])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setMinimumHeight(130)
        splitter.addWidget(self.table)
        splitter.setChildrenCollapsible(False)
        splitter.setSizes([350, 300])
        layout.addWidget(splitter, 1)
        self.first.textChanged.connect(lambda: self.invalidate(0))
        self.second.textChanged.connect(lambda: self.invalidate(1))
        self.status = QLabel("Enter two compound names to compare calculated descriptors.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

    def reset_views(self):
        for viewer in self.viewers:
            viewer.reset_view()

    def invalidate(self, index):
        if self.worker is not None or len(self.results) <= index:
            return
        del self.results[index:]
        for i in range(index, 2):
            self.viewers[i].set_molecule(None)
            self.labels[i].setText("Compound " + "AB"[i])
        self.table.setRowCount(0)
        self.table.setHorizontalHeaderLabels(["Property", "Compound A", "Compound B", "B - A"])
        self.reset.setEnabled(bool(self.results))
        self.compare.setText("Compare compounds")
        self.status.setText("Enter both names and compare to update the results.")

    def start_comparison(self):
        if self.worker is not None:
            return
        self.names = [self.first.text().strip(), self.second.text().strip()]
        if not all(self.names):
            self.status.setText("Enter both compound names.")
            return
        if len(self.results) == 2:
            self.invalidate(0)
        self.compare.setEnabled(False)
        self.first.setEnabled(False)
        self.second.setEnabled(False)
        self.run_next()

    def run_next(self):
        name = self.names[len(self.results)]
        self.status.setText(f"Analyzing {name}...")
        self.worker = self.worker_factory(name, self)
        self.lookup_failed = False
        self.worker.completed.connect(self.receive_result)
        self.worker.failed.connect(self.comparison_failed)
        self.worker.finished.connect(self.worker_finished)
        self.worker.start()

    def receive_result(self, result):
        index = len(self.results)
        self.results.append(result)
        self.labels[index].setText(f"{'AB'[index]}  /  {self.names[index]}   |   CID {result[0]}")
        self.viewers[index].set_molecule(result[3])
        self.reset.setEnabled(True)

    def comparison_failed(self, message):
        self.lookup_failed = True
        self.status.setText(f"Compound {'AB'[len(self.results)]} failed: {message}")
        if self.results:
            self.compare.setText("Retry compound B")

    def worker_finished(self):
        self.worker.deleteLater()
        self.worker = None
        if len(self.results) == 1 and not self.lookup_failed:
            self.run_next()
            return
        if len(self.results) == 2:
            self.compare.setText("Compare compounds")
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
