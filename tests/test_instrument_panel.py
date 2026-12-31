import os
import unittest
from unittest.mock import patch
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest
from PySide6.QtGui import QWheelEvent
from analysis import AnalysisError
from chemistry import molecule_from_smiles
from viewer3d import generate_conformer
from main import AnalysisWorker

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from instrument_panel import ComparisonDialog, DescriptorPanel


class InstrumentPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_readout_accepts_results(self):
        panel = DescriptorPanel()
        panel.set_result((702, "CCO", {"Molecular weight (g/mol)": 46.07}, None))
        self.assertGreater(panel.layout.count(), 3)
        panel.close()

    def test_retry_and_controls(self):
        self.check_retry(False)

    def test_edit_first_after_failure(self):
        self.check_retry(True)

    def check_retry(self, edit_first):
        dialog = ComparisonDialog(AnalysisWorker, "ethanol")
        dialog.second.setText("missing")
        dialog.show()
        self.app.processEvents()
        a = (702, "CCO", {"Weight": 46.07}, generate_conformer(molecule_from_smiles("CCO")))
        b = (887, "CO", {"Weight": 32.04}, generate_conformer(molecule_from_smiles("CO")))

        def submit():
            dialog.compare.click()
            for _ in range(200):
                QTest.qWait(10)
                if dialog.worker is None:
                    return
            self.fail("Comparison did not finish")

        def drag(view):
            QTest.mousePress(view, Qt.MouseButton.LeftButton, pos=QPoint(50, 50))
            QTest.mouseMove(view, QPoint(90, 80))
            QTest.mouseRelease(view, Qt.MouseButton.LeftButton, pos=QPoint(90, 80))

        left, right = dialog.viewers
        responses = [a, AnalysisError("No match")] + ([b, a] if edit_first else [b])
        with patch("main.analyze_compound", side_effect=responses) as lookup:
            submit()
            self.assertEqual(lookup.call_count, 2)
            self.assertEqual(dialog.table.rowCount(), 0)
            self.assertIsNone(right.positions)
            self.assertEqual(len(left.atoms), 9)
            drag(left)
            rotation = left.rotation.copy()
            self.assertFalse((rotation == right.rotation).all())
            left.zoom = 1.4
            if edit_first:
                dialog.first.setText("methanol")
                self.assertIsNone(left.positions)
                dialog.second.setText("ethanol")
            else:
                dialog.second.setText("methanol")
            submit()
            self.assertEqual(lookup.call_count, 4 if edit_first else 3)
            self.assertEqual(dialog.table.item(1, 3).text(), "+14.03" if edit_first else "-14.03")
            if not edit_first:
                self.assertTrue((rotation == left.rotation).all())
                self.assertEqual(left.zoom, 1.4)
                wheel = QWheelEvent(right.rect().center(), right.mapToGlobal(right.rect().center()),
                                    QPoint(), QPoint(0, 120), Qt.MouseButton.NoButton,
                                    Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.ScrollUpdate, False)
                self.app.sendEvent(right, wheel)
                self.assertGreater(right.zoom, 1)
                self.assertEqual(left.zoom, 1.4)
                dialog.reset.click()
                self.assertEqual((left.zoom, right.zoom), (1, 1))
                self.assertTrue((left.rotation == right.rotation).all())
        dialog.close()

    def test_comparison_requires_both_names(self):
        dialog = ComparisonDialog(None, "ethanol")
        dialog.start_comparison()
        self.assertIn("both", dialog.status.text())
        dialog.close()

    def test_comparison_numeric_differences(self):
        dialog = ComparisonDialog(None)
        dialog.names = ["ethanol", "methanol"]
        dialog.results = [(702, "CCO", {"Weight": 46.07}), (887, "CO", {"Weight": 32.04})]
        dialog.populate_table()
        self.assertEqual(dialog.table.item(1, 3).text(), "-14.03")
        self.assertEqual(dialog.table.item(0, 3).text(), "-")
        dialog.close()


if __name__ == "__main__":
    unittest.main()
