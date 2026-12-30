"""Shared molecular parsing and descriptor calculations."""

from rdkit import Chem
from rdkit.Chem import Crippen, Descriptors, Lipinski, rdMolDescriptors


def molecule_from_smiles(smiles: str):
    """Parse a SMILES string, rejecting empty or invalid molecules."""
    if not smiles or not smiles.strip():
        raise ValueError("No SMILES string was provided.")
    mol = Chem.MolFromSmiles(smiles)
    if mol is None or mol.GetNumAtoms() == 0:
        raise ValueError("Invalid SMILES string.")
    return mol


def calculate_descriptors(mol) -> dict:
    """Calculate common molecular descriptors from an RDKit molecule."""
    return {
        "Molecular formula": rdMolDescriptors.CalcMolFormula(mol),
        "Molecular weight (g/mol)": Descriptors.MolWt(mol),
        "LogP (estimated)": Crippen.MolLogP(mol),
        "H-bond donors": Lipinski.NumHDonors(mol),
        "H-bond acceptors": Lipinski.NumHAcceptors(mol),
        "TPSA (A^2)": rdMolDescriptors.CalcTPSA(mol),
        "Rotatable bonds": Lipinski.NumRotatableBonds(mol),
    }
