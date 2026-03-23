# Molecular Docking Workflow

## Scope

This workflow is designed for the common medicinal-chemistry or mechanism-figure path:

1. Get a receptor structure from RCSB PDB or a local `PDB`.
2. Get a ligand structure from PubChem, SMILES, or a local file.
3. Prepare `receptor.pdbqt` and `ligand.pdbqt`.
4. Run AutoDock Vina.
5. Keep `protein_clean.pdb` plus `top1_pose.pdbqt` as the final reusable docking inputs.
6. Render a publication-style `TIFF` composite figure.

## Dependency Expectations

- `obabel`
- `pymol`
- `meeko`
- `rdkit`
- `requests`
- `vina.exe`

Run this first:

```bash
python scripts/check_env.py
```

## End-to-End Examples

### Example 1: PDB ID plus PubChem ligand name

```bash
python scripts/docking_pipeline.py ^
  --project-dir C:\work\p53_top1 ^
  --protein-pdb-id 3Q01 ^
  --ligand-name quercetin ^
  --reference-ligand-resn NUT ^
  --vina "C:\path\to\vina.exe"
```

### Example 2: Local protein PDB plus ligand SMILES

```bash
python scripts/docking_pipeline.py ^
  --project-dir C:\work\custom_job ^
  --protein-file C:\data\protein.pdb ^
  --ligand-smiles "COc1cc(cc(c1O)O)C2CC(=O)c3ccccc3O2" ^
  --center 10.5 24.0 -3.1 ^
  --size 24 24 24 ^
  --vina "C:\path\to\vina.exe"
```

### Example 3: Only render an existing docking pose

```bash
python scripts/render_reference_style.py ^
  --protein C:\data\protein_clean.pdb ^
  --ligand C:\data\top1_pose.pdbqt ^
  --output-dir C:\data\rendered ^
  --name top1_pose
```

## Default Job Naming

If you do not pass `--job-name`, the pipeline derives the workflow name in this order:

1. `--ligand-name`
2. `--ligand-cid` as `cid_<CID>`
3. local ligand filename stem from `--ligand-file`
4. `ligand_from_smiles`

This keeps the output folder and render names predictable without requiring a manual job label every time.

## Output Layout

`scripts/docking_pipeline.py` writes:

```text
project/
├─ 01_inputs/
│  ├─ protein_raw.pdb
│  └─ ligand_raw.*
├─ 02_prepared/
│  ├─ protein_clean.pdb
│  ├─ receptor.pdbqt
│  ├─ ligand.pdbqt
│  └─ reference_ligand.pdb
├─ 03_docking/
│  ├─ docked_poses.pdbqt
│  ├─ top1_pose.pdbqt
│  ├─ vina.log
│  └─ docking_box.json
├─ 04_visualization/
│  └─ job-name/
│     ├─ *_overview.png
│     ├─ *_pocket.png
│     ├─ *_composite.png
│     ├─ *_composite.tif
│     ├─ render.pml
│     ├─ open_in_pymol.bat
│     ├─ protein.pdb
│     └─ ligand.mol2
└─ workflow_summary.json
```

## Receptor Preparation Details

The pipeline sanitizes the receptor PDB before parameterization:

- keep `ATOM` records
- keep the first model only
- keep blank or `A` altloc entries
- remove `HETATM` residues from the receptor model used for docking

The actual Meeko receptor preparation uses:

```bash
python -m meeko.cli.mk_prepare_receptor --read_pdb protein_clean.pdb -p receptor.pdbqt -a --default_altloc A
```

This is deliberate. It handles many real-world PDB files with broken residues or alternate locations better than the strict default.

## Docking Box Strategy

Priority order:

1. Manual `--center` plus `--size`
2. User-supplied `--reference-ligand-file`
3. Co-crystal ligand extracted from the protein PDB via `--reference-ligand-resn`
4. Largest non-solvent `HETATM` group in the protein PDB

The box is computed as:

- center = bounding-box midpoint of the reference ligand
- size = ligand span plus `2 * padding`
- each dimension is clamped to at least `--min-box-size`

## Rendering Notes

The renderer produces a draft figure in the approved style:

- protein: lilac `cartoon`
- ligand: yellow `sticks`
- key residues: green `sticks`
- pocket panel: semi-transparent protein background
- final layout: whole-structure panel + zoomed binding-site panel + dashed connectors

Use the folder-local launcher for manual touch-up:

```bash
open_in_pymol.bat
```

or

```bash
cd /d path\to\job-folder
pymol render.pml
```

## Manual PyMOL Tweaks

Typical last-mile edits:

- rotate the pocket panel:
  - `turn y, -10`
  - `turn x, 5`
- tighten the view:
  - `zoom (key_residues or ligand), 5.0`
- temporarily hide labels:
  - `hide labels, hbonds`
  - `hide labels, label_atoms`
- re-export:
  - `png pocket.png, ray=1`

Keep the color language and overall two-panel layout unchanged unless the user explicitly asks for a new style.

## Troubleshooting

### `mk_prepare_receptor` complains about bad residues or altlocs

The pipeline already uses `-a --default_altloc A`. If the structure is still bad:

- inspect the problematic residues manually
- delete problematic chains or residues upstream
- provide a cleaner receptor PDB

### `vina` is missing

- pass `--vina C:\path\to\vina.exe`
- or set environment variable `VINA_EXE`

### PyMOL flashes and closes on Windows

Do not double-click a Chinese-path `PML` directly from Explorer. Use:

- `open_in_pymol.bat`
- or `cd` into the render folder first, then run `pymol render.pml`

### The automatic pocket is wrong

Use one of:

- `--reference-ligand-resn`
- `--reference-ligand-file`
- `--center` and `--size`
