import unittest

from chemistry import calculate_descriptors, molecule_from_smiles


class ChemistryTests(unittest.TestCase):
    def test_ethanol_descriptors(self):
        values = calculate_descriptors(molecule_from_smiles("CCO"))
        self.assertEqual(values["Molecular formula"], "C2H6O")
        self.assertAlmostEqual(values["Molecular weight (g/mol)"], 46.07, places=2)
        self.assertEqual(values["H-bond donors"], 1)
        self.assertEqual(values["H-bond acceptors"], 1)
        self.assertAlmostEqual(values["TPSA (A^2)"], 20.23, places=2)
        self.assertIn("LogP (estimated)", values)
        self.assertIn("Rotatable bonds", values)

    def test_invalid_smiles(self):
        for smiles in ("", "   ", "0"):
            with self.subTest(smiles=smiles):
                with self.assertRaises(ValueError):
                    molecule_from_smiles(smiles)


if __name__ == "__main__":
    unittest.main()
