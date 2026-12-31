import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from chemistry import molecule_from_smiles
from main import Workstation
from viewer3d import generate_conformer


class WorkstationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = Workstation()

    def tearDown(self):
        self.window.close()

    def test_empty_input(self):
        self.window.name.setText(" ")
        self.window.start_analysis()
        self.assertIsNone(self.window.worker)
        self.assertIn("Enter a compound", self.window.status.text())

    def test_result_and_reset(self):
        model = generate_conformer(molecule_from_smiles("CCO"))
        self.window.show_result((702, "CCO", {"Molecular formula": "C2H6O"}, model))
        self.assertEqual(len(self.window.viewer.atoms), 9)
        self.window.viewer.zoom = 2
        self.window.reset.click()
        self.assertEqual(self.window.viewer.zoom, 1)
        self.assertIn("Estimated", self.window.status.text())

    def test_error_preserves_previous_view(self):
        self.window.show_error("No matching compound found.")
        self.assertIn("No matching compound", self.window.status.text())


if __name__ == "__main__":
    unittest.main()
