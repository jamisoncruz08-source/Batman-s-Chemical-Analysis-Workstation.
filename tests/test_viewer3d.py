import unittest

from chemistry import molecule_from_smiles
from viewer3d import generate_conformer


class ViewerTests(unittest.TestCase):
    def test_conformer_does_not_modify_original(self):
        mol = molecule_from_smiles("CCO")
        model = generate_conformer(mol)
        self.assertEqual(mol.GetNumConformers(), 0)
        self.assertTrue(model.GetConformer().Is3D())
        self.assertEqual(model.GetNumAtoms(), 9)


if __name__ == "__main__":
    unittest.main()
