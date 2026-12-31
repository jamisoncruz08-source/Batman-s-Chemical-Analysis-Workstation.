import os
import unittest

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
