reinitialize
__STYLE_BLOCK__
load "__PROTEIN_PATH__", receptor
load "__LIGAND_PATH__", ligand
remove solvent
hide everything
set valence, 0
show cartoon, receptor
color protein_lilac, receptor

select pocket, byres (receptor within __POCKET_CUTOFF__ of ligand)
python
from pymol import cmd

ligand_atoms = list(cmd.get_model("ligand and not hydro and elem N+O+S").atom)
receptor_atoms = list(cmd.get_model("pocket and not hydro and elem N+O+S").atom)
cutoff = float("__LABEL_CUTOFF__")
if not ligand_atoms or not receptor_atoms:
    ligand_atoms = list(cmd.get_model("ligand and not hydro").atom)
    receptor_atoms = list(cmd.get_model("pocket and not hydro").atom)
    cutoff = max(cutoff, 4.2)

pairs = []
for latom in ligand_atoms:
    for ratom in receptor_atoms:
        dx = latom.coord[0] - ratom.coord[0]
        dy = latom.coord[1] - ratom.coord[1]
        dz = latom.coord[2] - ratom.coord[2]
        d2 = dx * dx + dy * dy + dz * dz
        if d2 <= cutoff * cutoff:
            pairs.append((d2, latom.index, ratom.index, ratom.chain.strip(), ratom.resi, ratom.resn))

pairs.sort(key=lambda item: item[0])
cmd.delete("hbonds")
picked_residues = []
seen_residues = set()
for d2, ligand_index, receptor_index, chain, resi, resn in pairs:
    residue_key = (chain, resi, resn)
    if residue_key in seen_residues:
        continue
    contact_name = f"hbonds_{len(picked_residues) + 1}"
    cmd.distance(contact_name, f"ligand and index {ligand_index}", f"receptor and index {receptor_index}")
    picked_residues.append(residue_key)
    seen_residues.add(residue_key)
    if len(picked_residues) == 3:
        break

if not picked_residues:
    ligand_model = cmd.get_model("ligand and not hydro")
    receptor_model = cmd.get_model("pocket and not hydro")
    ligand_coords = [atom.coord for atom in ligand_model.atom]
    residue_dist = {}
    for atom in receptor_model.atom:
        min_d2 = min(
            (atom.coord[0] - lig[0]) ** 2 + (atom.coord[1] - lig[1]) ** 2 + (atom.coord[2] - lig[2]) ** 2
            for lig in ligand_coords
        )
        key = (atom.chain.strip(), atom.resi, atom.resn)
        residue_dist[key] = min(residue_dist.get(key, 1e9), min_d2)
    picked_residues = [item[0] for item in sorted(residue_dist.items(), key=lambda item: item[1])[:3]]

ligand_model_all = cmd.get_model("ligand and not hydro")
ligand_center = [
    sum(atom.coord[i] for atom in ligand_model_all.atom) / max(1, len(ligand_model_all.atom))
    for i in range(3)
]
terms = []
label_terms = []
for chain, resi, _ in picked_residues:
    if chain:
        terms.append(f"(chain {chain} and resi {resi})")
        residue_sel = f"receptor and chain {chain} and resi {resi} and not hydro"
    else:
        terms.append(f"(resi {resi})")
        residue_sel = f"receptor and resi {resi} and not hydro"
    residue_atoms = list(cmd.get_model(residue_sel).atom)
    if residue_atoms:
        label_atom = max(
            residue_atoms,
            key=lambda atom: (atom.coord[0] - ligand_center[0]) ** 2
            + (atom.coord[1] - ligand_center[1]) ** 2
            + (atom.coord[2] - ligand_center[2]) ** 2,
        )
        label_terms.append(f"receptor and index {label_atom.index}")
cmd.group("hbonds", "hbonds_*")
cmd.select("key_residues", " or ".join(terms) if terms else "none")
cmd.select("label_atoms", " or ".join(label_terms) if label_terms else "none")
python end

show sticks, pocket
show sticks, ligand
set stick_radius, 0.22, pocket or ligand
color pocket_green, pocket
color ligand_yellow, ligand
set stick_transparency, 0.00, pocket or ligand

color hbond_yellow, hbonds
hide labels, hbonds
set label_size, 18, hbonds
set label_color, black, hbonds

orient receptor
turn y, 28
turn x, -8
turn z, -18
zoom receptor, 2.0
disable hbonds
hide labels, label_atoms
set cartoon_transparency, 0.00, receptor
python
from pymol import cmd
cmd.png(r"""__OVERVIEW_PNG__""", width=__WIDTH__, height=__HEIGHT__, dpi=300, ray=1)
python end

enable hbonds
label label_atoms, "%s-%s" % (resn, resi)
set label_size, 18, label_atoms
set label_color, black, label_atoms
set label_outline_color, white, label_atoms
set cartoon_transparency, 0.70, receptor
hide sticks, pocket
show sticks, key_residues
orient ligand
turn y, -24
turn x, 10
zoom (key_residues or ligand), 5.5
show cartoon, receptor
show sticks, key_residues or ligand
show dashes, hbonds
show labels, hbonds
python
from pymol import cmd
cmd.png(r"""__POCKET_PNG__""", width=__WIDTH__, height=__HEIGHT__, dpi=300, ray=1)
cmd.save(r"""__PSE_PATH__""")
python end
