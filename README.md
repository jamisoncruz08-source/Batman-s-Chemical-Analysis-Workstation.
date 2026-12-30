<<<<<<< HEAD
# Chemical Analysis Workstation

A Batman-inspired desktop compound explorer built with PySide6, RDKit, and PubChemPy.

![Chemical Analysis Workstation displaying a locally generated caffeine conformer and its descriptors](docs/images/workstation.png)

The screenshot uses a local caffeine example to demonstrate the interface without a network request.

## Run locally

```powershell
python -m pip install -r requirements.txt
python main.py
```

Enter a compound name and select **Analyze compound**. PubChem lookup requires an internet connection. The first matching compound is displayed; names can refer to more than one structure.

Drag the native 3D viewer to rotate, scroll to zoom, and select **Reset view** to restore the initial orientation. RDKit generates an estimated conformer, not an experimental structure.

The molecular readout groups descriptors into instrument-style rows. Select **Compare compounds** to look up two names and view their descriptors side by side. Numeric differences are calculated as compound B minus compound A; identifiers and formulas are not subtracted.

The workstation calculates molecular weight, formula, estimated LogP, hydrogen-bond counts, topological polar surface area (TPSA), and rotatable bonds using RDKit.

## Project structure

- `main.py`: Qt window, search workflow, and background worker.
- `analysis.py`: PubChem lookup and analysis orchestration with user-facing errors.
- `chemistry.py`: SMILES parsing and descriptor calculations.
- `viewer3d.py`: RDKit conformer generation.
- `qt_viewer.py`: Native interactive molecular canvas.
- `tests/`: Offline unit and Qt workflow tests.

The first matching PubChem record is used. An unsuccessful search leaves previous results visible. Unexpected errors are logged to the terminal.

## Run tests

```powershell
python -m unittest discover -s tests -v
```

Tests use local SMILES and mocked PubChem responses; they do not require internet access. Qt tests use the offscreen platform.

## Refresh the screenshot

```powershell
python tools/capture_screenshot.py
```

This writes `docs/images/workstation.png` using a local example.
=======
# Batman-s-Chemical-Analysis-Workstation.
A Batman-inspired chemical analysis workstation built with Python, PySide6, and RDKit, featuring interactive 3D molecular visualization, PubChem integration, molecular descriptors, and compound comparison.
>>>>>>> origin/main
