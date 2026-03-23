# Installation

## Recommended Setup

This project works best in a clean Conda environment because `RDKit`, `Open Babel`, and `PyMOL` are usually easier to manage there than through plain `pip`.

## Option A: Use the bundled Conda environment

```bash
conda env create -f environment.yml
conda activate molecular-docking-skills
```

After that, install `AutoDock Vina` if it is not already available on your machine.

## Option B: Manual setup

Install the Python dependencies:

```bash
pip install -r requirements.txt
```

Then install these external tools separately:

- `AutoDock Vina`
- `Open Babel`
- `PyMOL`

## Environment Validation

Run:

```bash
python scripts/check_env.py
```

The script checks:

- `obabel`
- `pymol`
- `vina`
- Python imports for `meeko`, `rdkit`, `requests`, `pymol2`, and `PIL`

## Vina Discovery Rules

The environment checker and pipeline look for Vina in this order:

1. `VINA_EXE` environment variable
2. `vina` on `PATH`
3. common desktop locations discovered by the helper
4. the explicit `--vina` argument

If automatic discovery fails, pass Vina directly:

```bash
python scripts/docking_pipeline.py ... --vina "C:\path\to\vina.exe"
```

## Install as a Codex Skill

If you want to keep the repository as a public GitHub project but install only the skill-critical files into Codex, copy just these paths:

- `SKILL.md`
- `agents/`
- `assets/`
- `references/`
- `scripts/`

Windows PowerShell:

```powershell
$target = Join-Path $env:USERPROFILE ".codex\\skills\\molecular-docking-skills"
New-Item -ItemType Directory -Force -Path $target | Out-Null
Copy-Item -Force .\SKILL.md $target
Copy-Item -Recurse -Force .\agents, .\assets, .\references, .\scripts $target
```

macOS or Linux:

```bash
target="${HOME}/.codex/skills/molecular-docking-skills"
mkdir -p "${target}"
cp SKILL.md "${target}/"
cp -R agents assets references scripts "${target}/"
```

## Windows Notes

- Prefer ASCII paths for output projects when possible.
- If `PyMOL` flashes and closes, start it from a terminal or use the generated `open_in_pymol.bat`.
- If you have multiple Python environments, make sure `python`, `obabel`, `pymol`, and `vina` all resolve to the environment you actually want to use.
