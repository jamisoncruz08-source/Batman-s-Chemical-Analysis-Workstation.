"""Generate estimated 3D molecular conformers with RDKit."""

from rdkit import Chem
from rdkit.Chem import AllChem


def generate_conformer(mol):
    """Return a hydrogenated copy with an estimated 3D conformer."""
    model = Chem.AddHs(Chem.Mol(mol))
    params = AllChem.ETKDGv3()
    params.randomSeed = 42
    if AllChem.EmbedMolecule(model, params) != 0:
        raise ValueError("RDKit could not generate a 3D conformer for this molecule.")
    if AllChem.MMFFHasAllMoleculeParams(model):
        AllChem.MMFFOptimizeMolecule(model, maxIters=500)
    elif AllChem.UFFHasAllMoleculeParams(model):
        AllChem.UFFOptimizeMolecule(model, maxIters=500)
    return model
