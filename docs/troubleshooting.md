# Troubleshooting

## `Command not found: vina`

Possible fixes:

- pass `--vina "C:\path\to\vina.exe"`
- set the `VINA_EXE` environment variable
- add `vina` to your `PATH`

## `Command not found: obabel` or `pymol`

Possible fixes:

- confirm the tool is installed
- add it to `PATH`
- pass the full executable path when the script supports it

## `mk_prepare_receptor` fails on the receptor

The pipeline already uses a permissive receptor-preparation route, but some structures still need cleanup.

Try:

- removing broken chains or residues upstream
- using a cleaner receptor `PDB`
- manually preparing the receptor once, then reusing the cleaned output

## The automatic pocket is wrong

Use a more explicit box definition:

- `--reference-ligand-resn`
- `--reference-ligand-file`
- `--center X Y Z --size X Y Z`

## PubChem download fails or returns the wrong ligand

Possible fixes:

- switch from `--ligand-name` to `--ligand-cid`
- provide the ligand locally with `--ligand-file`
- provide a known-correct `SMILES` string

## PyMOL opens and closes immediately on Windows

Use one of these instead of double-clicking a `PML` file:

- `open_in_pymol.bat`
- `pymol render.pml` from the job directory

## The figure is close but not publication-ready

That is expected for some cases. The renderer is designed to get you most of the way there quickly.

Typical manual fixes:

- rotate the pocket panel slightly
- adjust residue labels
- hide overlapping labels
- tighten the zoom around key residues
- export a final PNG again from `PyMOL`

## Chinese or complex paths cause problems

Some Windows tools behave better with ASCII-only working directories.

If you hit unexplained path issues:

1. move the docking project to an ASCII path
2. rerun the command
3. keep the original data elsewhere if needed

