from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import quote

import requests
from rdkit import Chem
from rdkit.Chem import AllChem


SCRIPT_DIR = Path(__file__).resolve().parent
RENDER_SCRIPT = SCRIPT_DIR / "render_reference_style.py"
SOLVENT_HETATM = {
    "HOH",
    "WAT",
    "DOD",
    "PEG",
    "GOL",
    "EDO",
    "DMS",
    "SO4",
    "PO4",
    "ACT",
    "FMT",
    "TRS",
    "MES",
    "CL",
    "NA",
    "K",
    "CA",
    "MG",
    "ZN",
    "MN",
    "CU",
    "FE",
}


@dataclass
class BoxSpec:
    center_x: float
    center_y: float
    center_z: float
    size_x: float
    size_y: float
    size_z: float


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Reusable molecular docking workflow: fetch structures, prepare PDBQT files, run Vina, and render a publication-style figure."
    )
    parser.add_argument("--project-dir", required=True, type=Path, help="Output project directory.")
    parser.add_argument("--job-name", help="Optional output job name. Defaults to ligand identifier.")

    protein_group = parser.add_mutually_exclusive_group(required=True)
    protein_group.add_argument("--protein-file", type=Path, help="Local protein structure in PDB format.")
    protein_group.add_argument("--protein-pdb-id", help="RCSB PDB ID, for example 1TUP.")

    ligand_group = parser.add_mutually_exclusive_group(required=True)
    ligand_group.add_argument("--ligand-file", type=Path, help="Local ligand file: SDF, MOL2, PDB, or PDBQT.")
    ligand_group.add_argument("--ligand-name", help="PubChem compound name to download.")
    ligand_group.add_argument("--ligand-cid", help="PubChem CID to download.")
    ligand_group.add_argument("--ligand-smiles", help="Ligand SMILES string.")

    parser.add_argument("--reference-ligand-file", type=Path, help="Ligand file used to define the docking box.")
    parser.add_argument("--reference-ligand-resn", help="Residue name of a co-crystal ligand in the protein PDB, e.g. NAG.")
    parser.add_argument("--reference-chain", default="", help="Optional chain ID for the co-crystal ligand.")
    parser.add_argument("--reference-resi", help="Optional residue number for the co-crystal ligand.")
    parser.add_argument("--center", nargs=3, type=float, metavar=("X", "Y", "Z"), help="Manual docking box center.")
    parser.add_argument("--size", nargs=3, type=float, metavar=("X", "Y", "Z"), help="Manual docking box size.")
    parser.add_argument("--padding", type=float, default=6.0, help="Padding around the reference ligand in angstrom.")
    parser.add_argument("--min-box-size", type=float, default=18.0, help="Minimum Vina box length in angstrom.")

    parser.add_argument("--vina", help="Path to vina executable. Defaults to PATH, VINA_EXE, or common Desktop locations.")
    parser.add_argument("--obabel", default="obabel", help="Open Babel executable name or path.")
    parser.add_argument("--exhaustiveness", type=int, default=8, help="Vina exhaustiveness.")
    parser.add_argument("--num-modes", type=int, default=9, help="Maximum number of docking poses.")
    parser.add_argument("--cpu", type=int, default=0, help="Vina CPU count. 0 lets Vina decide.")
    parser.add_argument("--skip-render", action="store_true", help="Do not run publication-style rendering.")
    parser.add_argument("--render-name", help="Optional rendering job name.")
    return parser.parse_args()


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True, check=False)
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "Command failed."
        raise RuntimeError(detail)
    return result


def require_file(path: Path, description: str) -> Path:
    resolved = path.expanduser().resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"{description}: {resolved}")
    return resolved


def require_command(command: str) -> str:
    resolved = shutil.which(command)
    if not resolved:
        raise FileNotFoundError(f"Command not found: {command}")
    return resolved


def safe_slug(text: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", text.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("._-")
    return cleaned or "docking-job"


def default_job_name(args: argparse.Namespace) -> str:
    if args.job_name:
        return args.job_name
    if args.ligand_name:
        return args.ligand_name
    if args.ligand_cid:
        return f"cid_{args.ligand_cid}"
    if args.ligand_file:
        return Path(args.ligand_file).stem
    if args.ligand_smiles:
        return "ligand_from_smiles"
    return "ligand"


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def download_binary(url: str, output_path: Path) -> None:
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    output_path.write_bytes(response.content)


def resolve_pubchem_cid(name: str) -> str:
    url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{quote(name)}/cids/TXT"
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    lines = [line.strip() for line in response.text.splitlines() if line.strip()]
    if not lines:
        raise RuntimeError(f"PubChem returned no CID for ligand name: {name}")
    return lines[0]


def fetch_protein(args: argparse.Namespace, output_path: Path) -> dict[str, str]:
    if args.protein_file:
        protein_file = require_file(args.protein_file, "Protein file not found")
        shutil.copy2(protein_file, output_path)
        return {"source": "local-file", "protein_file": str(protein_file)}

    pdb_id = args.protein_pdb_id.upper()
    url = f"https://files.rcsb.org/download/{pdb_id}.pdb"
    download_binary(url, output_path)
    return {"source": "rcsb-pdb", "protein_pdb_id": pdb_id, "protein_url": url}


def write_smiles_to_sdf(smiles: str, output_path: Path, molecule_name: str) -> None:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise RuntimeError("Could not parse ligand SMILES.")
    mol = Chem.AddHs(mol)
    status = AllChem.EmbedMolecule(mol, randomSeed=0xF00D)
    if status != 0:
        raise RuntimeError("RDKit failed to embed a 3D ligand conformer from SMILES.")
    AllChem.UFFOptimizeMolecule(mol)
    mol.SetProp("_Name", molecule_name)
    writer = Chem.SDWriter(str(output_path))
    writer.write(mol)
    writer.close()


def fetch_ligand(args: argparse.Namespace, output_path: Path) -> dict[str, str]:
    if args.ligand_file:
        ligand_file = require_file(args.ligand_file, "Ligand file not found")
        shutil.copy2(ligand_file, output_path.with_suffix(ligand_file.suffix.lower()))
        return {"source": "local-file", "ligand_file": str(ligand_file), "ligand_output": str(output_path.with_suffix(ligand_file.suffix.lower()))}

    if args.ligand_smiles:
        write_smiles_to_sdf(args.ligand_smiles, output_path.with_suffix(".sdf"), molecule_name="ligand_from_smiles")
        return {"source": "smiles", "ligand_smiles": args.ligand_smiles, "ligand_output": str(output_path.with_suffix(".sdf"))}

    cid = args.ligand_cid or resolve_pubchem_cid(args.ligand_name)
    ligand_name = args.ligand_name or cid
    sdf_output = output_path.with_suffix(".sdf")
    primary_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/SDF?record_type=3d"
    fallback_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/SDF?record_type=2d"
    try:
        download_binary(primary_url, sdf_output)
        record_type = "3d"
    except requests.HTTPError:
        download_binary(fallback_url, sdf_output)
        record_type = "2d"
    return {
        "source": "pubchem",
        "ligand_name": ligand_name,
        "ligand_cid": cid,
        "record_type": record_type,
        "ligand_output": str(sdf_output),
    }


def sanitize_receptor_pdb(input_pdb: Path, output_pdb: Path) -> None:
    cleaned_lines: list[str] = []
    in_first_model = True
    saw_model = False
    with input_pdb.open("r", encoding="utf-8", errors="ignore") as handle:
        for line in handle:
            record = line[:6].strip()
            if record == "MODEL":
                saw_model = True
                in_first_model = "1" in line[10:].strip() or line[10:].strip() == ""
                continue
            if saw_model and record == "ENDMDL":
                break
            if saw_model and not in_first_model:
                continue
            if record == "ATOM":
                altloc = line[16]
                if altloc not in (" ", "A"):
                    continue
                normalized = line[:16] + " " + line[17:]
                cleaned_lines.append(normalized.rstrip("\n"))
            elif record == "TER":
                cleaned_lines.append(line.rstrip("\n"))
    cleaned_lines.append("END")
    output_pdb.write_text("\n".join(cleaned_lines) + "\n", encoding="utf-8")


def parse_pdb_coords(lines: Iterable[str]) -> list[tuple[float, float, float]]:
    coords: list[tuple[float, float, float]] = []
    for line in lines:
        try:
            coords.append((float(line[30:38]), float(line[38:46]), float(line[46:54])))
        except ValueError:
            continue
    return coords


def load_coords_from_structure(structure_file: Path, obabel_cmd: str) -> list[tuple[float, float, float]]:
    suffix = structure_file.suffix.lower()
    if suffix in {".pdb", ".pdbqt"}:
        return parse_pdb_coords(structure_file.read_text(encoding="utf-8", errors="ignore").splitlines())

    if suffix == ".sdf":
        supplier = Chem.SDMolSupplier(str(structure_file), removeHs=False)
        mol = supplier[0] if supplier and len(supplier) else None
        if mol is None:
            raise RuntimeError(f"Could not read coordinates from SDF: {structure_file}")
        conf = mol.GetConformer()
        return [
            (conf.GetAtomPosition(i).x, conf.GetAtomPosition(i).y, conf.GetAtomPosition(i).z)
            for i in range(mol.GetNumAtoms())
        ]

    converted = structure_file.with_suffix(".autobox_tmp.pdb")
    run([obabel_cmd, str(structure_file), "-O", str(converted)])
    try:
        return parse_pdb_coords(converted.read_text(encoding="utf-8", errors="ignore").splitlines())
    finally:
        if converted.exists():
            converted.unlink()


def extract_reference_ligand(
    protein_pdb: Path,
    output_pdb: Path,
    reference_resn: str | None,
    reference_chain: str,
    reference_resi: str | None,
) -> dict[str, str | int | float]:
    groups: dict[tuple[str, str, str, str], list[str]] = {}
    with protein_pdb.open("r", encoding="utf-8", errors="ignore") as handle:
        for line in handle:
            if not line.startswith("HETATM"):
                continue
            altloc = line[16]
            if altloc not in (" ", "A"):
                continue
            resn = line[17:20].strip()
            chain = line[21].strip()
            resi = line[22:26].strip()
            icode = line[26].strip()
            if resn in SOLVENT_HETATM:
                continue
            if reference_resn and resn.upper() != reference_resn.upper():
                continue
            if reference_chain and chain != reference_chain:
                continue
            if reference_resi and resi != str(reference_resi):
                continue
            groups.setdefault((chain, resi, icode, resn), []).append(line.rstrip("\n"))

    if not groups:
        selector = reference_resn or "largest non-solvent HETATM group"
        raise RuntimeError(f"Could not determine reference ligand from protein PDB using selector: {selector}")

    selected_key, selected_lines = max(groups.items(), key=lambda item: len(item[1]))
    output_pdb.write_text("\n".join(selected_lines) + "\nEND\n", encoding="utf-8")
    coords = parse_pdb_coords(selected_lines)
    chain, resi, icode, resn = selected_key
    return {
        "reference_chain": chain,
        "reference_resi": resi,
        "reference_icode": icode,
        "reference_resn": resn,
        "reference_atom_count": len(selected_lines),
        "reference_coords": coords,
    }


def compute_box_from_coords(coords: list[tuple[float, float, float]], padding: float, min_box_size: float) -> BoxSpec:
    if not coords:
        raise RuntimeError("No coordinates found for docking box estimation.")
    xs = [xyz[0] for xyz in coords]
    ys = [xyz[1] for xyz in coords]
    zs = [xyz[2] for xyz in coords]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)
    size_x = max((max_x - min_x) + 2 * padding, min_box_size)
    size_y = max((max_y - min_y) + 2 * padding, min_box_size)
    size_z = max((max_z - min_z) + 2 * padding, min_box_size)
    return BoxSpec(
        center_x=(min_x + max_x) / 2,
        center_y=(min_y + max_y) / 2,
        center_z=(min_z + max_z) / 2,
        size_x=size_x,
        size_y=size_y,
        size_z=size_z,
    )


def prepare_ligand_pdbqt(input_file: Path, output_pdbqt: Path) -> None:
    if input_file.suffix.lower() == ".pdbqt":
        extract_first_pose(input_file, output_pdbqt)
        return
    run([sys.executable, "-m", "meeko.cli.mk_prepare_ligand", "-i", str(input_file), "-o", str(output_pdbqt)])


def prepare_receptor_pdbqt(clean_pdb: Path, output_pdbqt: Path) -> None:
    run(
        [
            sys.executable,
            "-m",
            "meeko.cli.mk_prepare_receptor",
            "--read_pdb",
            str(clean_pdb),
            "-p",
            str(output_pdbqt),
            "-a",
            "--default_altloc",
            "A",
        ]
    )


def discover_vina(explicit: str | None) -> str:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    env_vina = os.environ.get("VINA_EXE")
    if env_vina:
        candidates.append(Path(env_vina))
    which_vina = shutil.which("vina")
    if which_vina:
        candidates.append(Path(which_vina))
    desktop = Path.home() / "Desktop"
    candidates.extend(
        [
            desktop / "vina.exe",
            desktop / "Vina" / "vina.exe",
        ]
    )
    if desktop.exists():
        candidates.extend(desktop.rglob("vina.exe"))
    for candidate in candidates:
        if candidate and candidate.is_file():
            return str(candidate.resolve())
    raise FileNotFoundError("Could not find vina executable. Pass --vina or set VINA_EXE.")


def extract_first_pose(input_pdbqt: Path, output_pdbqt: Path) -> None:
    lines = input_pdbqt.read_text(encoding="utf-8", errors="ignore").splitlines()
    model_lines: list[str] = []
    in_first_model = False
    saw_model = False
    for line in lines:
        if line.startswith("MODEL"):
            saw_model = True
            in_first_model = line.split()[-1] == "1"
            continue
        if saw_model and line.startswith("ENDMDL"):
            break
        if saw_model:
            if in_first_model:
                model_lines.append(line)
        else:
            model_lines.append(line)
    output_pdbqt.write_text("\n".join(model_lines).rstrip() + "\n", encoding="utf-8")


def run_vina_docking(
    vina_exe: str,
    receptor_pdbqt: Path,
    ligand_pdbqt: Path,
    box: BoxSpec,
    output_pose: Path,
    output_log: Path,
    args: argparse.Namespace,
) -> None:
    result = run(
        [
            vina_exe,
            "--receptor",
            str(receptor_pdbqt),
            "--ligand",
            str(ligand_pdbqt),
            "--center_x",
            f"{box.center_x:.4f}",
            "--center_y",
            f"{box.center_y:.4f}",
            "--center_z",
            f"{box.center_z:.4f}",
            "--size_x",
            f"{box.size_x:.4f}",
            "--size_y",
            f"{box.size_y:.4f}",
            "--size_z",
            f"{box.size_z:.4f}",
            "--exhaustiveness",
            str(args.exhaustiveness),
            "--num_modes",
            str(args.num_modes),
            "--cpu",
            str(args.cpu),
            "--out",
            str(output_pose),
        ]
    )
    output_log.write_text(result.stdout + ("\n" + result.stderr if result.stderr else ""), encoding="utf-8")


def call_render(
    protein_pdb: Path,
    ligand_pdbqt: Path,
    output_dir: Path,
    render_name: str,
    obabel_cmd: str,
) -> None:
    run(
        [
            sys.executable,
            str(RENDER_SCRIPT),
            "--protein",
            str(protein_pdb),
            "--ligand",
            str(ligand_pdbqt),
            "--output-dir",
            str(output_dir),
            "--name",
            render_name,
            "--obabel",
            obabel_cmd,
        ]
    )


def main() -> int:
    args = parse_args()
    obabel_cmd = require_command(args.obabel)
    project_dir = args.project_dir.expanduser().resolve()
    job_name = safe_slug(default_job_name(args))

    input_dir = project_dir / "01_inputs"
    prepared_dir = project_dir / "02_prepared"
    docking_dir = project_dir / "03_docking"
    render_dir = project_dir / "04_visualization"
    for folder in (input_dir, prepared_dir, docking_dir, render_dir):
        folder.mkdir(parents=True, exist_ok=True)

    protein_raw = input_dir / "protein_raw.pdb"
    protein_meta = fetch_protein(args, protein_raw)

    ligand_stub = input_dir / "ligand_raw"
    ligand_meta = fetch_ligand(args, ligand_stub)
    ligand_raw = Path(ligand_meta["ligand_output"])

    protein_clean = prepared_dir / "protein_clean.pdb"
    sanitize_receptor_pdb(protein_raw, protein_clean)

    if args.center and args.size:
        box = BoxSpec(
            center_x=args.center[0],
            center_y=args.center[1],
            center_z=args.center[2],
            size_x=args.size[0],
            size_y=args.size[1],
            size_z=args.size[2],
        )
        box_source = {"source": "manual", "center": args.center, "size": args.size}
    else:
        if args.reference_ligand_file:
            reference_file = require_file(args.reference_ligand_file, "Reference ligand file not found")
            reference_ligand = prepared_dir / f"reference_ligand{reference_file.suffix.lower()}"
            shutil.copy2(reference_file, reference_ligand)
            if reference_ligand.suffix.lower() != ".pdb":
                converted_ref = prepared_dir / "reference_ligand.pdb"
                run([obabel_cmd, str(reference_ligand), "-O", str(converted_ref)])
                reference_ligand = converted_ref
            coords = parse_pdb_coords(reference_ligand.read_text(encoding="utf-8", errors="ignore").splitlines())
            box = compute_box_from_coords(coords, args.padding, args.min_box_size)
            box_source = {"source": "reference-file", "reference_file": str(reference_ligand)}
        else:
            try:
                reference_ligand = prepared_dir / "reference_ligand.pdb"
                ref_meta = extract_reference_ligand(
                    protein_pdb=protein_raw,
                    output_pdb=reference_ligand,
                    reference_resn=args.reference_ligand_resn,
                    reference_chain=args.reference_chain,
                    reference_resi=args.reference_resi,
                )
                box = compute_box_from_coords(ref_meta["reference_coords"], args.padding, args.min_box_size)
                box_source = {"source": "protein-hetatm", **{k: v for k, v in ref_meta.items() if k != "reference_coords"}}
            except RuntimeError:
                if args.ligand_file:
                    coords = load_coords_from_structure(ligand_raw, obabel_cmd)
                    box = compute_box_from_coords(coords, args.padding, args.min_box_size)
                    box_source = {"source": "ligand-file-fallback", "ligand_file": str(ligand_raw)}
                else:
                    raise

    receptor_pdbqt = prepared_dir / "receptor.pdbqt"
    ligand_pdbqt = prepared_dir / "ligand.pdbqt"
    prepare_receptor_pdbqt(protein_clean, receptor_pdbqt)
    prepare_ligand_pdbqt(ligand_raw, ligand_pdbqt)

    vina_exe = discover_vina(args.vina)
    docked_pose_all = docking_dir / "docked_poses.pdbqt"
    docked_pose_top1 = docking_dir / "top1_pose.pdbqt"
    vina_log = docking_dir / "vina.log"
    run_vina_docking(vina_exe, receptor_pdbqt, ligand_pdbqt, box, docked_pose_all, vina_log, args)
    extract_first_pose(docked_pose_all, docked_pose_top1)

    box_json = docking_dir / "docking_box.json"
    write_json(box_json, {"box": asdict(box), "box_source": box_source})

    render_job_dir = None
    if not args.skip_render:
        render_name = safe_slug(args.render_name or job_name)
        call_render(
            protein_pdb=protein_clean,
            ligand_pdbqt=docked_pose_top1,
            output_dir=render_dir,
            render_name=render_name,
            obabel_cmd=obabel_cmd,
        )
        render_job_dir = render_dir / render_name

    summary = {
        "job_name": job_name,
        "protein": protein_meta,
        "ligand": ligand_meta,
        "paths": {
            "project_dir": str(project_dir),
            "protein_raw": str(protein_raw),
            "protein_clean": str(protein_clean),
            "receptor_pdbqt": str(receptor_pdbqt),
            "ligand_raw": str(ligand_raw),
            "ligand_pdbqt": str(ligand_pdbqt),
            "docked_poses": str(docked_pose_all),
            "top1_pose_pdbqt": str(docked_pose_top1),
            "vina_log": str(vina_log),
            "docking_box_json": str(box_json),
            "render_job_dir": str(render_job_dir) if render_job_dir else "",
        },
        "tools": {
            "vina_exe": vina_exe,
            "obabel": obabel_cmd,
            "python": sys.executable,
        },
    }
    write_json(project_dir / "workflow_summary.json", summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)
