import unittest
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import URLError

import pubchempy as pcp

from analysis import AnalysisError, analyze_compound


class AnalysisTests(unittest.TestCase):
    @patch("analysis.pcp.get_compounds")
    def test_blank_name_never_calls_network(self, lookup):
        with self.assertRaisesRegex(AnalysisError, "Enter a compound"):
            analyze_compound("  ")
        lookup.assert_not_called()

    @patch("analysis.pcp.get_compounds", return_value=[])
    def test_no_match(self, lookup):
        with self.assertRaisesRegex(AnalysisError, "No matching"):
            analyze_compound("missing")

    @patch("analysis.pcp.get_compounds", side_effect=URLError("offline"))
    def test_network_failure(self, lookup):
        with self.assertRaisesRegex(AnalysisError, "Check your connection"):
            analyze_compound("ethanol")

    @patch("analysis.pcp.get_compounds", side_effect=TimeoutError())
    def test_timeout(self, lookup):
        with self.assertRaisesRegex(AnalysisError, "timed out"):
            analyze_compound("ethanol")

    @patch("analysis.pcp.get_compounds", return_value=[SimpleNamespace(cid=702, smiles="CCO")])
    def test_success(self, lookup):
        cid, smiles, descriptors, model = analyze_compound(" ethanol ")
        lookup.assert_called_once_with("ethanol", "name")
        self.assertEqual((cid, smiles), (702, "CCO"))
        self.assertEqual(descriptors["Molecular formula"], "C2H6O")
        self.assertTrue(model.GetConformer().Is3D())

    @patch("analysis.pcp.get_compounds", return_value=[SimpleNamespace(cid=0, smiles="")])
    def test_missing_structure(self, lookup):
        with self.assertRaisesRegex(AnalysisError, "molecular analysis"):
            analyze_compound("example")


if __name__ == "__main__":
    unittest.main()
