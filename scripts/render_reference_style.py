from __future__ import annotations

import argparse
import csv
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


SCRIPT_DIR = Path(__file__).resolve().parent
ASSET_DIR = SCRIPT_DIR.parent / "assets"
STYLE_FILE = ASSET_DIR / "pub_style.pml"
TEMPLATE_FILE = ASSET_DIR / "render_single_docking_template.pml"
SUPPORTED_LIGAND_EXTS = {".pdbqt", ".mol2", ".pdb", ".sdf"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert docking ligands and render publication-style PyMOL figures."
    )
    parser.add_argument("--protein", required=True, type=Path, help="Protein structure in PDB format.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--ligand", type=Path, help="Single ligand file.")
    group.add_argument("--ligand-dir", type=Path, help="Directory that contains ligand files.")
    parser.add_argument(
        "--glob",
        default="*.pdbqt",
        help="Ligand glob pattern used with --ligand-dir. Default: *.pdbqt",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=SCRIPT_DIR / "renders",
        help="Output directory. Default: scripts/renders",
    )
    parser.add_argument("--name", help="Custom prefix for a single ligand job.")
    parser.add_argument("--pymol", default="pymol", help="PyMOL executable name or path.")
    parser.add_argument("--obabel", default="obabel", help="Open Babel executable name or path.")
    parser.add_argument("--pocket-cutoff", type=float, default=4.0, help="Pocket residue cutoff in angstrom.")
    parser.add_argument("--label-cutoff", type=float, default=4.5, help="Residue label cutoff in angstrom.")
    parser.add_argument("--width", type=int, default=3600, help="PNG width in pixels.")
    parser.add_argument("--height", type=int, default=2600, help="PNG height in pixels.")
    parser.add_argument("--composite-width", type=int, default=5200, help="Composite figure width in pixels.")
    parser.add_argument("--composite-height", type=int, default=2300, help="Composite figure height in pixels.")
    parser.add_argument("--dry-run", action="store_true", help="Write job files without launching PyMOL.")
    return parser.parse_args()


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


def collect_ligands(args: argparse.Namespace) -> list[Path]:
    if args.ligand:
        ligand = require_file(args.ligand, "Ligand file not found")
        if ligand.suffix.lower() not in SUPPORTED_LIGAND_EXTS:
            raise ValueError(f"Unsupported ligand format: {ligand.suffix}")
        return [ligand]

    ligand_dir = args.ligand_dir.expanduser().resolve()
    if not ligand_dir.is_dir():
        raise FileNotFoundError(f"Ligand directory not found: {ligand_dir}")

    ligands = sorted(
        path.resolve()
        for path in ligand_dir.glob(args.glob)
        if path.is_file() and path.suffix.lower() in SUPPORTED_LIGAND_EXTS
    )
    if not ligands:
        raise FileNotFoundError(f"No ligand files matched: {ligand_dir / args.glob}")
    return ligands


def safe_name(path: Path) -> str:
    return "".join(ch if ch.isalnum() or ch in {"-", "_"} else "_" for ch in path.stem).strip("_") or "job"


def ascii_name(text: str) -> str:
    cleaned = "".join(ch if ch.isascii() and (ch.isalnum() or ch in {"-", "_"}) else "_" for ch in text)
    collapsed = "_".join(part for part in cleaned.split("_") if part)
    return collapsed or "job"


def copy_protein(protein_path: Path, job_dir: Path, dest_stem: str = "protein") -> Path:
    protein_copy = job_dir / f"{dest_stem}.pdb"
    shutil.copy2(protein_path, protein_copy)
    return protein_copy


def prepare_ligand(ligand_path: Path, job_dir: Path, obabel_cmd: str, dest_stem: str = "ligand") -> Path:
    suffix = ligand_path.suffix.lower()
    if suffix == ".pdbqt":
        ligand_copy = job_dir / f"{dest_stem}.mol2"
        result = subprocess.run(
            [obabel_cmd, str(ligand_path), "-O", str(ligand_copy)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "Open Babel conversion failed.")
        return ligand_copy

    ligand_copy = job_dir / f"{dest_stem}{suffix}"
    shutil.copy2(ligand_path, ligand_copy)
    return ligand_copy


def to_pymol_path(path: Path) -> str:
    return path.resolve().as_posix()


def render_template(
    protein_ref: str,
    ligand_ref: str,
    overview_ref: str,
    pocket_ref: str,
    pse_ref: str,
    args: argparse.Namespace,
) -> str:
    template = TEMPLATE_FILE.read_text(encoding="utf-8")
    style_block = STYLE_FILE.read_text(encoding="utf-8").strip()
    return (
        template.replace("__STYLE_BLOCK__", style_block)
        .replace("__PROTEIN_PATH__", protein_ref)
        .replace("__LIGAND_PATH__", ligand_ref)
        .replace("__POCKET_CUTOFF__", f"{args.pocket_cutoff:.2f}")
        .replace("__LABEL_CUTOFF__", f"{args.label_cutoff:.2f}")
        .replace("__OVERVIEW_PNG__", overview_ref)
        .replace("__POCKET_PNG__", pocket_ref)
        .replace("__PSE_PATH__", pse_ref)
        .replace("__WIDTH__", str(args.width))
        .replace("__HEIGHT__", str(args.height))
    )


def build_job_pml(
    protein_path: Path,
    ligand_path: Path,
    pml_path: Path,
    pse_path: Path,
    overview_png: Path,
    pocket_png: Path,
    args: argparse.Namespace,
) -> None:
    rendered = render_template(
        protein_ref=to_pymol_path(protein_path),
        ligand_ref=to_pymol_path(ligand_path),
        overview_ref=to_pymol_path(overview_png),
        pocket_ref=to_pymol_path(pocket_png),
        pse_ref=to_pymol_path(pse_path),
        args=args,
    )
    pml_path.write_text(rendered.rstrip() + "\nquit\n", encoding="utf-8")


def build_manual_pml(
    pml_path: Path,
    ligand_alias_name: str,
    args: argparse.Namespace,
) -> None:
    rendered = render_template(
        protein_ref="protein.pdb",
        ligand_ref=ligand_alias_name,
        overview_ref="overview.png",
        pocket_ref="pocket.png",
        pse_ref="session.pse",
        args=args,
    )
    pml_path.write_text(rendered.rstrip() + "\nquit\n", encoding="utf-8")


def write_launcher(launcher_path: Path) -> None:
    launcher_path.write_text("@echo off\ncd /d \"%~dp0\"\npymol render.pml\n", encoding="ascii")


def render_job(pymol_cmd: str, pml_path: Path, required_outputs: list[Path]) -> None:
    result = subprocess.run(
        [pymol_cmd, "-cq", str(pml_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "PyMOL rendering failed."
        raise RuntimeError(detail)
    missing = [str(path) for path in required_outputs if not path.exists()]
    if missing:
        raise RuntimeError("Missing expected render output(s): " + ", ".join(missing))


def copy_stage_outputs(stage_dir: Path, final_dir: Path) -> None:
    final_dir.mkdir(parents=True, exist_ok=True)
    for item in stage_dir.iterdir():
        target = final_dir / item.name
        if item.is_dir():
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)


def trim_white(img: Image.Image, padding: int) -> Image.Image:
    bg = Image.new(img.mode, img.size, (255, 255, 255))
    diff = ImageChops.difference(img, bg)
    bbox = diff.getbbox()
    if not bbox:
        return img.copy()
    left, top, right, bottom = bbox
    left = max(0, left - padding)
    top = max(0, top - padding)
    right = min(img.width, right + padding)
    bottom = min(img.height, bottom + padding)
    return img.crop((left, top, right, bottom))


def fit_within(img: Image.Image, max_width: int, max_height: int) -> Image.Image:
    scale = min(max_width / img.width, max_height / img.height)
    new_size = (max(1, int(img.width * scale)), max(1, int(img.height * scale)))
    return img.resize(new_size, Image.Resampling.LANCZOS)


def ligand_anchor(img: Image.Image) -> tuple[int, int]:
    rgb = img.convert("RGB")
    total_x = 0
    total_y = 0
    count = 0
    for y in range(rgb.height):
        for x in range(rgb.width):
            r, g, b = rgb.getpixel((x, y))
            is_yellow = r > 180 and g > 170 and b < 170
            is_green = g > 135 and r < 190 and b < 190 and (g - r) > 5
            if is_yellow or is_green:
                total_x += x
                total_y += y
                count += 1
    if count == 0:
        return rgb.width // 2, rgb.height // 2
    return total_x // count, total_y // count


def draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    dash: int,
    gap: int,
    width: int,
    fill: tuple[int, int, int],
) -> None:
    x1, y1 = start
    x2, y2 = end
    dx = x2 - x1
    dy = y2 - y1
    distance = (dx * dx + dy * dy) ** 0.5
    if distance == 0:
        return
    step_x = dx / distance
    step_y = dy / distance
    drawn = 0.0
    while drawn < distance:
        seg_start = drawn
        seg_end = min(drawn + dash, distance)
        p1 = (x1 + step_x * seg_start, y1 + step_y * seg_start)
        p2 = (x1 + step_x * seg_end, y1 + step_y * seg_end)
        draw.line((p1[0], p1[1], p2[0], p2[1]), fill=fill, width=width)
        drawn += dash + gap


def compose_reference_figure(
    overview_png: Path,
    pocket_png: Path,
    composite_png: Path,
    composite_tif: Path,
    canvas_width: int,
    canvas_height: int,
) -> None:
    overview = trim_white(Image.open(overview_png).convert("RGB"), padding=140)
    pocket = trim_white(Image.open(pocket_png).convert("RGB"), padding=100)

    overview = fit_within(overview, int(canvas_width * 0.46), int(canvas_height * 0.82))
    pocket = fit_within(pocket, int(canvas_width * 0.41), int(canvas_height * 0.78))

    canvas = Image.new("RGB", (canvas_width, canvas_height), "white")
    draw = ImageDraw.Draw(canvas)

    overview_x = int(canvas_width * 0.05)
    overview_y = (canvas_height - overview.height) // 2
    inset_x = int(canvas_width * 0.57)
    inset_y = (canvas_height - pocket.height) // 2

    canvas.paste(overview, (overview_x, overview_y))
    canvas.paste(pocket, (inset_x, inset_y))

    border_width = max(4, canvas_width // 900)
    draw.rectangle(
        [inset_x, inset_y, inset_x + pocket.width, inset_y + pocket.height],
        outline=(47, 37, 37),
        width=border_width,
    )

    anchor_x, anchor_y = ligand_anchor(overview)
    anchor = (overview_x + anchor_x + 80, overview_y + anchor_y)
    line_color = (166, 160, 154)
    top_target = (inset_x, inset_y + int(pocket.height * 0.03))
    bottom_target = (inset_x, inset_y + int(pocket.height * 0.97))
    draw_dashed_line(draw, (anchor[0] + 10, anchor[1] - 110), top_target, dash=50, gap=26, width=5, fill=line_color)
    draw_dashed_line(draw, (anchor[0] + 10, anchor[1] + 110), bottom_target, dash=50, gap=26, width=5, fill=line_color)

    composite_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(composite_png, dpi=(300, 300))
    canvas.save(composite_tif, dpi=(300, 300), compression="tiff_lzw")


def write_manifest(rows: list[dict[str, str]], output_dir: Path) -> Path:
    manifest_path = output_dir / "render_manifest.csv"
    with manifest_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "job_name",
                "protein_input",
                "ligand_input",
                "job_dir",
                "job_pml",
                "job_pse",
                "overview_png",
                "pocket_png",
                "composite_png",
                "composite_tif",
                "manual_pml",
                "launcher_bat",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    return manifest_path


def main() -> int:
    args = parse_args()
    protein_path = require_file(args.protein, "Protein file not found")
    ligands = collect_ligands(args)
    pymol_cmd = require_command(args.pymol) if not args.dry_run else args.pymol
    obabel_cmd = require_command(args.obabel) if any(ligand.suffix.lower() == ".pdbqt" for ligand in ligands) else args.obabel

    output_dir = args.output_dir.expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_rows: list[dict[str, str]] = []

    with tempfile.TemporaryDirectory(prefix="docking_pubviz_") as temp_root:
        temp_root_path = Path(temp_root)
        for index, ligand_path in enumerate(ligands, start=1):
            if len(ligands) == 1 and args.name:
                job_name = safe_name(Path(args.name))
            elif args.name:
                job_name = f"{safe_name(Path(args.name))}_{index:02d}_{safe_name(ligand_path)}"
            else:
                job_name = safe_name(ligand_path)

            final_job_dir = output_dir / job_name
            stage_job_name = f"{index:02d}_{ascii_name(job_name)}"
            stage_job_dir = temp_root_path / stage_job_name
            stage_job_dir.mkdir(parents=True, exist_ok=True)

            protein_copy = copy_protein(protein_path, stage_job_dir, dest_stem="protein")
            ligand_copy = prepare_ligand(ligand_path, stage_job_dir, obabel_cmd, dest_stem="ligand")
            pml_path = stage_job_dir / f"{stage_job_name}_render.pml"
            pse_path = stage_job_dir / f"{stage_job_name}.pse"
            overview_png = stage_job_dir / f"{stage_job_name}_overview.png"
            pocket_png = stage_job_dir / f"{stage_job_name}_pocket.png"

            build_job_pml(
                protein_path=protein_copy,
                ligand_path=ligand_copy,
                pml_path=pml_path,
                pse_path=pse_path,
                overview_png=overview_png,
                pocket_png=pocket_png,
                args=args,
            )

            if not args.dry_run:
                render_job(pymol_cmd, pml_path, required_outputs=[overview_png, pocket_png])

            final_job_dir.mkdir(parents=True, exist_ok=True)
            copy_stage_outputs(stage_job_dir, final_job_dir)

            final_protein = final_job_dir / protein_path.name
            final_ligand = final_job_dir / (
                f"{job_name}.mol2" if ligand_path.suffix.lower() == ".pdbqt" else f"{job_name}{ligand_path.suffix.lower()}"
            )
            final_pml = final_job_dir / f"{job_name}_render.pml"
            final_pse = final_job_dir / f"{job_name}.pse"
            final_overview = final_job_dir / f"{job_name}_overview.png"
            final_pocket = final_job_dir / f"{job_name}_pocket.png"
            final_composite_png = final_job_dir / f"{job_name}_composite.png"
            final_composite_tif = final_job_dir / f"{job_name}_composite.tif"
            final_alias_protein = final_job_dir / "protein.pdb"
            final_alias_ligand = final_job_dir / ("ligand.mol2" if ligand_path.suffix.lower() == ".pdbqt" else f"ligand{ligand_path.suffix.lower()}")
            final_alias_overview = final_job_dir / "overview.png"
            final_alias_pocket = final_job_dir / "pocket.png"
            final_manual_pml = final_job_dir / "render.pml"
            final_launcher = final_job_dir / "open_in_pymol.bat"

            (final_job_dir / protein_copy.name).replace(final_protein)
            (final_job_dir / ligand_copy.name).replace(final_ligand)
            (final_job_dir / pml_path.name).replace(final_pml)
            if final_pse.exists():
                final_pse.unlink()
            if final_overview.exists():
                final_overview.unlink()
            if final_pocket.exists():
                final_pocket.unlink()
            if final_composite_png.exists():
                final_composite_png.unlink()
            if final_composite_tif.exists():
                final_composite_tif.unlink()
            if (final_job_dir / pse_path.name).exists():
                (final_job_dir / pse_path.name).replace(final_pse)
            (final_job_dir / overview_png.name).replace(final_overview)
            (final_job_dir / pocket_png.name).replace(final_pocket)

            compose_reference_figure(
                overview_png=final_overview,
                pocket_png=final_pocket,
                composite_png=final_composite_png,
                composite_tif=final_composite_tif,
                canvas_width=args.composite_width,
                canvas_height=args.composite_height,
            )
            shutil.copy2(final_protein, final_alias_protein)
            shutil.copy2(final_ligand, final_alias_ligand)
            shutil.copy2(final_overview, final_alias_overview)
            shutil.copy2(final_pocket, final_alias_pocket)
            build_manual_pml(final_manual_pml, final_alias_ligand.name, args)
            write_launcher(final_launcher)

            manifest_rows.append(
                {
                    "job_name": job_name,
                    "protein_input": str(protein_path),
                    "ligand_input": str(ligand_path),
                    "job_dir": str(final_job_dir),
                    "job_pml": str(final_pml),
                    "job_pse": str(final_pse) if final_pse.exists() else "",
                    "overview_png": str(final_overview),
                    "pocket_png": str(final_pocket),
                    "composite_png": str(final_composite_png),
                    "composite_tif": str(final_composite_tif),
                    "manual_pml": str(final_manual_pml),
                    "launcher_bat": str(final_launcher),
                }
            )

    manifest_path = write_manifest(manifest_rows, output_dir)
    print(f"Completed {len(manifest_rows)} job(s).")
    print(f"Manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)
