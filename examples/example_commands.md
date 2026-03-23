# Example Commands

## Check the environment

```bash
python scripts/check_env.py
```

## Dock from PDB ID plus ligand name

```bash
python scripts/docking_pipeline.py --project-dir C:\work\job_3Q01_quercetin --protein-pdb-id 3Q01 --ligand-name quercetin --reference-ligand-resn NUT --vina "C:\path\to\vina.exe"
```

## Dock from local protein plus ligand SMILES

```bash
python scripts/docking_pipeline.py --project-dir C:\work\job_smiles --protein-file C:\data\protein.pdb --ligand-smiles "COc1cc(cc(c1O)O)C2CC(=O)c3ccccc3O2" --center 10.5 24.0 -3.1 --size 24 24 24 --vina "C:\path\to\vina.exe"
```

## Dock from PDB ID plus PubChem CID

```bash
python scripts/docking_pipeline.py --project-dir C:\work\job_cid --protein-pdb-id 3Q01 --ligand-cid 5280343 --reference-ligand-resn NUT --vina "C:\path\to\vina.exe"
```

## Dock from local protein plus local ligand file

```bash
python scripts/docking_pipeline.py --project-dir C:\work\job_local_files --protein-file C:\data\protein.pdb --ligand-file C:\data\ligand.sdf --center 8.0 12.0 4.0 --size 22 22 22 --vina "C:\path\to\vina.exe"
```

## Dock but skip rendering

```bash
python scripts/docking_pipeline.py --project-dir C:\work\job_no_render --protein-pdb-id 3Q01 --ligand-name quercetin --reference-ligand-resn NUT --vina "C:\path\to\vina.exe" --skip-render
```

## Render an existing top pose

```bash
python scripts/render_reference_style.py --protein C:\data\protein_clean.pdb --ligand C:\data\top1_pose.pdbqt --output-dir C:\data\rendered --name top1_pose
```

## Render all poses in a folder

```bash
python scripts/render_reference_style.py --protein C:\data\protein_clean.pdb --ligand-dir C:\data\poses --glob *.pdbqt --output-dir C:\data\rendered_all
```
