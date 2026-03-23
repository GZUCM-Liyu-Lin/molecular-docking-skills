# CLI Reference

## `scripts/check_env.py`

Purpose:
Validate the local environment before docking or rendering.

Usage:

```bash
python scripts/check_env.py
```

Checks:

- executables: `obabel`, `pymol`, `vina`
- Python modules: `meeko`, `rdkit`, `requests`, `pymol2`, `PIL`

## `scripts/docking_pipeline.py`

Purpose:
Fetch structures, prepare docking inputs, run AutoDock Vina, and optionally render a publication-style figure.

Usage:

```bash
python scripts/docking_pipeline.py [options]
```

### Required arguments

| Argument | Meaning |
|---|---|
| `--project-dir` | Output project directory |
| `--protein-file` or `--protein-pdb-id` | Receptor source |
| `--ligand-file` or `--ligand-name` or `--ligand-cid` or `--ligand-smiles` | Ligand source |

### Receptor arguments

| Argument | Meaning |
|---|---|
| `--protein-file` | Local protein structure in `PDB` format |
| `--protein-pdb-id` | Remote `RCSB PDB` identifier |

### Ligand arguments

| Argument | Meaning |
|---|---|
| `--ligand-file` | Local ligand file in `SDF`, `MOL2`, `PDB`, or `PDBQT` |
| `--ligand-name` | PubChem compound name |
| `--ligand-cid` | PubChem CID |
| `--ligand-smiles` | Raw ligand `SMILES` string |

### Docking box arguments

| Argument | Meaning |
|---|---|
| `--reference-ligand-file` | External ligand used to define the box |
| `--reference-ligand-resn` | Co-crystal ligand residue name in the receptor PDB |
| `--reference-chain` | Optional chain ID for the reference ligand |
| `--reference-resi` | Optional residue number for the reference ligand |
| `--center X Y Z` | Manual box center |
| `--size X Y Z` | Manual box size |
| `--padding` | Padding around the reference ligand |
| `--min-box-size` | Minimum box dimension |

### Runtime arguments

| Argument | Meaning |
|---|---|
| `--vina` | Path to Vina executable |
| `--obabel` | Open Babel executable name or path |
| `--exhaustiveness` | Vina exhaustiveness |
| `--num-modes` | Maximum number of poses |
| `--cpu` | CPU count for Vina |
| `--job-name` | Override the derived workflow job name |

### Rendering arguments

| Argument | Meaning |
|---|---|
| `--skip-render` | Skip figure generation |
| `--render-name` | Override the render job name |

Default workflow naming:

- `--job-name` if provided
- otherwise ligand name
- otherwise `cid_<CID>`
- otherwise the local ligand filename stem
- otherwise `ligand_from_smiles`

## `scripts/render_reference_style.py`

Purpose:
Convert docking poses into publication-style PyMOL renders.

Usage:

```bash
python scripts/render_reference_style.py [options]
```

### Required arguments

| Argument | Meaning |
|---|---|
| `--protein` | Protein structure in `PDB` format |
| `--ligand` or `--ligand-dir` | Single ligand or a directory of ligands |

### Input and output arguments

| Argument | Meaning |
|---|---|
| `--ligand` | Single ligand file |
| `--ligand-dir` | Directory containing ligand files |
| `--glob` | Glob pattern used with `--ligand-dir` |
| `--output-dir` | Output directory |
| `--name` | Prefix for a single ligand job |

### Rendering control arguments

| Argument | Meaning |
|---|---|
| `--pymol` | PyMOL executable name or path |
| `--obabel` | Open Babel executable name or path |
| `--pocket-cutoff` | Pocket residue cutoff in angstrom |
| `--label-cutoff` | Residue label cutoff in angstrom |
| `--width` | Width of raw PNG renders |
| `--height` | Height of raw PNG renders |
| `--composite-width` | Width of the final composite figure |
| `--composite-height` | Height of the final composite figure |
| `--dry-run` | Write job files without launching PyMOL |
