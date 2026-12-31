from rdkit import Chem
from rdkit.Chem import Draw
import pubchempy as pcp


def get_compound_name():
    return input("What is the current compound you wish to explore?:").strip()


def main():
    compound_name = get_compound_name()

    compounds = pcp.get_compounds(compound_name, "name")

    if not compounds:
        print("No compound found.")
        return

    compound = compounds[0]

    print("CID:", compound.cid)
    print("Molecular formula:", compound.molecular_formula)
    print("Molecular weight:", compound.molecular_weight)
    print("Canonical SMILES:", compound.connectivity_smiles)

    mol = Chem.MolFromSmiles(compound.connectivity_smiles)
    print("RDKit mol:", mol)

    if mol is None:
        print("RDKit could not parse the SMILES.")
        return

    img = Draw.MolToImage(mol, size=(500, 350))
    img.save("Chemical_render.jpeg")
    print("Saved image to Chemical_render.jpeg")
    return


if __name__ == "__main__":
    main()