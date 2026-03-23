---
name: molecular-docking-skills
description: Reusable molecular docking workflow for fetching receptor and small-molecule structures, preparing receptor PDBQT and ligand PDBQT inputs, running AutoDock Vina, and rendering publication-style PyMOL overview plus pocket figures. Use when the user asks for 分子对接skills, molecular docking, AutoDock Vina workflows, docking from PDB ID or SMILES, ligand or receptor PDBQT preparation, docking-box setup, or manuscript-ready docking figures.
---

# Molecular Docking Skills

## Overview

Use this skill for end-to-end protein-small-molecule docking or for render-only visualization of an existing docking pose. The main path is: fetch or load a receptor, fetch or build a ligand, prepare `receptor.pdbqt` and `ligand.pdbqt`, run `vina`, export the top pose, and render a publication-style overview plus pocket figure.

## Workflow

1. Check the environment first.
   - Run `python scripts/check_env.py`.
   - Expect `obabel`, `pymol`, `vina`, `meeko`, `rdkit`, `requests`, `pymol2`, and `PIL`.
   - If `vina` is not on `PATH`, pass `--vina path/to/vina.exe`.

2. Choose the input mode.
   - Use `scripts/docking_pipeline.py` for end-to-end docking.
   - Use `scripts/render_reference_style.py` when the user already has `protein.pdb` plus a docked ligand pose.

3. Prefer the pipeline script for repeatable work.
   - `scripts/docking_pipeline.py` creates a structured project with `01_inputs`, `02_prepared`, `03_docking`, and `04_visualization`.
   - It fetches structures, sanitizes the receptor, prepares `receptor.pdbqt` and `ligand.pdbqt`, runs Vina, extracts `top1_pose.pdbqt`, and optionally renders the publication-style figure.
   - When `--job-name` is omitted, the pipeline derives a stable name from the ligand name, CID, local ligand filename, or `ligand_from_smiles`.

4. Use co-crystal ligands for the docking box when possible.
   - If the protein PDB contains a bound ligand, pass `--reference-ligand-resn` when you know it.
   - If not specified, the pipeline will try the largest non-solvent `HETATM` group.
   - If the structure is apo or the auto-selected pocket is wrong, provide `--center X Y Z --size X Y Z` manually.

5. Use the rendering script for publication figures.
   - `scripts/render_reference_style.py` takes `protein.pdb` plus one or more ligand pose files and writes:
     - `*_overview.png`
     - `*_pocket.png`
     - `*_composite.png`
     - `*_composite.tif`
     - `render.pml`
     - `open_in_pymol.bat`
   - The style matches the approved reference: lilac protein cartoon, yellow ligand sticks, green key residues, dashed connectors, white background, boxed zoom panel.

6. Expect final label refinement to be the last 5 percent.
   - The automatic render is good enough for most drafts.
   - For final submission figures, use `open_in_pymol.bat` or `render.pml` from the output folder and adjust view angle, residue labels, and dash labels manually.
   - Keep the visual language fixed; only adjust label placement or camera if the user requests matching an existing figure.

## Bundled Resources

- `scripts/check_env.py`
  - Reports whether `obabel`, `pymol`, `vina`, `meeko`, and `rdkit` are available.

- `scripts/docking_pipeline.py`
  - Main entry point for fetch -> prepare -> dock -> render.

- `scripts/render_reference_style.py`
  - Turns `protein.pdb` plus `pose.pdbqt` into the approved composite figure style.

- `assets/pub_style.pml`
  - Shared PyMOL style definitions for the publication-style figure.

- `assets/render_single_docking_template.pml`
  - PyMOL template used to render overview and pocket panels.

## References

- Read `references/workflow.md` for exact command examples, output layout, box selection order, default naming behavior, troubleshooting, and manual PyMOL refinement guidance.
