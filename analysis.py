"""Compound lookup and analysis, independent of the Qt interface."""

import socket
from urllib.error import URLError

import pubchempy as pcp

from chemistry import calculate_descriptors, molecule_from_smiles
from viewer3d import generate_conformer


class AnalysisError(Exception):
    """An expected, user-facing analysis failure."""


def analyze_compound(name):
    name = name.strip()
    if not name:
        raise AnalysisError("Enter a compound name.")
    try:
        compounds = pcp.get_compounds(name, "name")
    except pcp.NotFoundError as exc:
        raise AnalysisError("No matching compound found.") from exc
    except (pcp.TimeoutError, TimeoutError, socket.timeout) as exc:
        raise AnalysisError("PubChem timed out. Please try again.") from exc
    except (pcp.PubChemPyError, URLError, OSError) as exc:
        raise AnalysisError("Could not reach PubChem. Check your connection or try again later.") from exc

    if not compounds:
        raise AnalysisError("No matching compound found.")
    compound = compounds[0]
    try:
        mol = molecule_from_smiles(compound.smiles)
        descriptors = calculate_descriptors(mol)
        model = generate_conformer(mol)
    except (ValueError, RuntimeError) as exc:
        raise AnalysisError(f"Could not generate the molecular analysis: {exc}") from exc
    return compound.cid, compound.smiles, descriptors, model
