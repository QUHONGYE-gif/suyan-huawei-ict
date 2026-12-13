"""Convert RCSB 1QYS (Top7, Kuhlman et al. Science 2003) into structures/top7.js for the page.

Keeps chain A heavy atoms of standard residues, secondary structure from the
HELIX/SHEET records, and centres coordinates on the CA centroid.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
SOURCE = HERE / "structures" / "1QYS.pdb"
THREE = {"ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C", "GLN": "Q", "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I",
         "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P", "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V"}

residues, order, ss_ranges = {}, [], []
for line in SOURCE.read_text().splitlines():
    record = line[:6].strip()
    if record == "HELIX" and line[19] == "A":
        ss_ranges.append(("H", int(line[21:25]), int(line[33:37])))
    elif record == "SHEET" and line[21] == "A":
        ss_ranges.append(("E", int(line[22:26]), int(line[33:37])))
    elif record == "ATOM" and line[21] == "A" and line[17:20] in THREE and line[16] in " A":
        number = int(line[22:26])
        if number not in residues:
            residues[number] = {"n": THREE[line[17:20]], "atoms": {}}
            order.append(number)
        name = line[12:16].strip()
        element = (line[76:78].strip() or name[0]).upper()
        residues[number]["atoms"][name] = [float(line[30:38]), float(line[38:46]), float(line[46:54]), element]

out = []
for number in order:
    atoms = residues[number]["atoms"]
    if not all(k in atoms for k in ("N", "CA", "C", "O")):
        continue
    ss = "L"
    for kind, first, last in ss_ranges:
        if first <= number <= last:
            ss = kind
    side = [[name] + values for name, values in atoms.items() if name not in ("N", "CA", "C", "O") and values[3] != "H"]
    out.append({"num": number, "n": residues[number]["n"], "ss": ss,
                "N": atoms["N"][:3], "CA": atoms["CA"][:3], "C": atoms["C"][:3], "O": atoms["O"][:3], "side": side})

centre = [sum(r["CA"][k] for r in out) / len(out) for k in range(3)]


def shift(p):
    return [round(p[k] - centre[k], 3) for k in range(3)]


for r in out:
    for key in ("N", "CA", "C", "O"):
        r[key] = shift(r[key])
    r["side"] = [[a[0]] + shift(a[1:4]) + [a[4]] for a in r["side"]]
radius = max(sum(c * c for c in r["CA"]) ** .5 for r in out)
data = {"id": "1QYS", "name": "Top7", "radius": round(radius, 2), "residues": out}
(HERE / "structures" / "top7.js").write_text("window.TOP7 = " + json.dumps(data, separators=(",", ":")) + ";\n")
print(len(out), "residues, radius", round(radius, 1), "ss:", "".join(r["ss"] for r in out))
print("sequence:", "".join(r["n"] for r in out))
