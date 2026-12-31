"""Native Qt ball-and-stick viewer for an RDKit conformer."""

import math

import numpy as np
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget


COLORS = {1: "#eeeeee", 6: "#687385", 7: "#4169e1", 8: "#e5484d",
          9: "#65bd62", 15: "#f59e42", 16: "#e8c547", 17: "#42ae65"}


class MoleculeViewer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.positions = None
        self.atoms = []
        self.bonds = []
        self.setMinimumSize(320, 280)
        self.setAccessibleName("Batman's Interactive 3D molecular viewer")
        self.reset_view()

    def reset_view(self):
        self.rotation = np.eye(3)
        self.zoom = 1.0
        self.update()

    def set_molecule(self, model):
        if model is None:
            self.positions = None
            self.atoms = []
            self.bonds = []
            self.reset_view()
            return
        positions = model.GetConformer().GetPositions()
        self.positions = positions - positions.mean(axis=0)
        self.atoms = [a.GetAtomicNum() for a in model.GetAtoms()]
        self.bonds = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx()) for b in model.GetBonds()]
        self.reset_view()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.last_pos = event.position()

    def mouseMoveEvent(self, event):
        if not event.buttons() & Qt.MouseButton.LeftButton:
            return
        delta = event.position() - self.last_pos
        self.last_pos = event.position()
        x, y = delta.y() * 0.01, delta.x() * 0.01
        rx = np.array([[1, 0, 0], [0, math.cos(x), -math.sin(x)],
                       [0, math.sin(x), math.cos(x)]])
        ry = np.array([[math.cos(y), 0, math.sin(y)], [0, 1, 0],
                       [-math.sin(y), 0, math.cos(y)]])
        self.rotation = ry @ rx @ self.rotation
        self.update()

    def wheelEvent(self, event):
        self.zoom = max(0.25, min(5.0, self.zoom * 1.15 ** (event.angleDelta().y() / 120)))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#0b1220"))
        if self.positions is None:
            painter.setPen(QColor("#c0c9d5"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Analyze a compound to display its 3D model.")
            return

        points = self.positions @ self.rotation.T
        radius = max(float(np.linalg.norm(self.positions, axis=1).max()), 1.0)
        scale = min(self.width(), self.height()) * 0.36 * self.zoom / radius
        screen = [QPointF(self.width() / 2 + p[0] * scale, self.height() / 2 - p[1] * scale)
                  for p in points]
        # Draw farther objects first so nearer atoms overlap bonds naturally.
        items = [(float(points[i, 2]), "atom", i) for i in range(len(points))]
        items += [(float((points[a, 2] + points[b, 2]) / 2), "bond", (a, b))
                  for a, b in self.bonds]
        for _, kind, index in sorted(items, key=lambda item: item[0]):
            if kind == "bond":
                a, b = index
                painter.setPen(QPen(QColor("#9298a1"), max(2, scale * 0.12), Qt.PenStyle.SolidLine,
                                    Qt.PenCapStyle.RoundCap))
                painter.drawLine(screen[a], screen[b])
            else:
                size = max(3, scale * (0.15 if self.atoms[index] == 1 else 0.24))
                center = screen[index]
                color = QColor(COLORS.get(self.atoms[index], "#b17bc5"))
                gradient = QRadialGradient(center - QPointF(size * 0.3, size * 0.3), size * 1.5)
                gradient.setColorAt(0, color.lighter(170))
                gradient.setColorAt(1, color.darker(145))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(gradient)
                painter.drawEllipse(center, size, size)
