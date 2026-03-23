# Quick Start

## Typical Workflow

1. Validate the environment.
2. Choose receptor and ligand input modes.
3. Define the docking box automatically or manually.
4. Run docking.
5. Review the top pose and render the figure.
6. Refine the final figure manually in `PyMOL` if needed.

## Step 1: Validate the environment

```bash
python scripts/check_env.py
```

## Step 2: Run the end-to-end pipeline

### Example A: RCSB PDB ID plus PubChem ligand name

```bash
python scripts/docking_pipeline.py --project-dir C:\work\p53_top1 --protein-pdb-id 3Q01 --ligand-name quercetin --reference-ligand-resn NUT --vina "C:\path\to\vina.exe"
```

### Example B: Local protein plus ligand SMILES

```bash
python scripts/docking_pipeline.py --project-dir C:\work\custom_job --protein-file C:\data\protein.pdb --ligand-smiles "COc1cc(cc(c1O)O)C2CC(=O)c3ccccc3O2" --center 10.5 24.0 -3.1 --size 24 24 24 --vina "C:\path\to\vina.exe"
```

### Example C: Local protein plus local ligand file

```bash
python scripts/docking_pipeline.py --project-dir C:\work\local_job --protein-file C:\data\protein.pdb --ligand-file C:\data\ligand.sdf --center 8.0 12.0 4.0 --size 22 22 22 --vina "C:\path\to\vina.exe"
```

If you omit `--job-name`, the workflow name is derived from the ligand name, `CID`, local ligand filename, or `ligand_from_smiles`.

## Step 3: Render only

If docking is already complete and you only want the figure:

```bash
python scripts/render_reference_style.py --protein C:\data\protein_clean.pdb --ligand C:\data\top1_pose.pdbqt --output-dir C:\data\rendered --name top1_pose
```

## Box Definition Strategy

The pipeline chooses the docking box in this order:

1. Manual `--center` and `--size`
2. `--reference-ligand-file`
3. co-crystal ligand from `--reference-ligand-resn`
4. the largest non-solvent `HETATM` group in the receptor structure

If the automatic pocket is wrong, switch to an explicit box.

## Final Figure Refinement

The renderer is designed for fast draft output. For final submission-quality figure polishing:

1. open the generated `render.pml`
2. or run `open_in_pymol.bat`
3. adjust the camera angle, labels, and pocket zoom
4. export the final panel again from `PyMOL`

## Core Outputs

- `protein_clean.pdb`
- `receptor.pdbqt`
- `ligand.pdbqt`
- `docked_poses.pdbqt`
- `top1_pose.pdbqt`
- `vina.log`
- `docking_box.json`
- `*_composite.tif`
