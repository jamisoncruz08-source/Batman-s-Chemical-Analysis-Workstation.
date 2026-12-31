# Project Agent Guide

## Overview

Batman’s Chemical Analysis Workstation is a Python desktop application using PySide6, RDKit, and PubChemPy. It provides compound lookup, molecular descriptors, a native 3D viewer, and compound comparison.

## Project Map

- `main.py`: Application entry point, window, and background analysis worker.
- `analysis.py`: PubChem lookup and analysis orchestration.
- `chemistry.py`: SMILES parsing and descriptor calculations.
- `viewer3d.py`: RDKit conformer generation.
- `qt_viewer.py`: Native interactive molecular rendering.
- `instrument_panel.py`: Descriptor readout and comparison dialog.
- `tests/`: Offline unit and Qt workflow tests.
- `docs/images/`: README screenshots.

## Setup And Checks

```powershell
python -m pip install -r requirements.txt
python main.py
python -m unittest discover -s tests -v
```

Use the project's virtual environment. Tests should mock network requests and use the Qt offscreen platform when needed.

## Working Guidelines

- Keep chemistry logic independent of the GUI.
- Keep network and conformer work off the Qt UI thread.
- Preserve the midnight-blue visual style and existing user customizations.
- Add focused tests for new behavior and failure cases.
- Do not commit `.venv`, caches, or IDE settings.
- Keep README instructions and screenshots current when features change.
- Avoid overwriting unrelated changes or force-pushing Git history.
