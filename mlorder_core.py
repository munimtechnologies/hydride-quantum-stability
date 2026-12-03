# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Munim, Inc. (MV2). Made with AI agents working in MV2's name.
"""mlorder_core 0.1.0 -- standard-library part of control C3 / question Z1 (AMENDMENT-HPIMD-0.6).

Holds the five Mg-Ir-H reference structures exactly as printed in the supplement of Dolui et
al., PRL 132, 166001 (2024), arXiv 2310.07562v2, Section XI (AIRSS .res format, PBEsol), the
frozen DFT reference numbers built from their enthalpies, cell geometry helpers and the frozen
grading rules. No numpy, so the tests run anywhere.
"""
import math

VERSION = "0.1.0"

# .res blocks copied from arXiv 2310.07562v2 (Section XI). Fields after the name in TITL:
# pressure (GPa), volume (A^3), enthalpy (eV), ..., number of atoms.
RES = {
    "Mg2IrH6-Fm-3m": """
TITL MgIrH-1-Mg2IrH6-Fm-3m 0.084500000000 71.835913608101 -15487.932800000000 0.00 0.00 9 (Fm-3m) n - 1
CELL 1.54180 4.66608 4.66608 4.66608 60.00000 60.00000 60.00000
LATT -1
SFAC H Mg Ir
H 1 0.2398024272600 0.2398024272600 0.7601975727400 1.0
H 1 0.2398024272600 0.7601975727400 0.7601975727400 1.0
H 1 0.7601975727400 0.2398024272600 0.7601975727400 1.0
H 1 0.7601975727400 0.7601975727400 0.2398024272600 1.0
H 1 0.7601975727400 0.2398024272600 0.2398024272600 1.0
H 1 0.2398024272600 0.7601975727400 0.2398024272600 1.0
Mg 2 0.7500000000000 0.7500000000000 0.7500000000000 1.0
Mg 2 0.2500000000000 0.2500000000000 0.2500000000000 1.0
Ir 3 0.5000000000000 0.5000000000000 0.5000000000000 1.0
END
""",
    "Mg2IrH6-Amm2": """
TITL MgIrH-2-Mg2IrH6-Amm2 0.007200000000 144.379851302026 -30976.059300000001 0.00 0.00 18 (Amm2) n - 1
CELL 1.54180 6.56232 4.69156 4.69156 88.32611 90.00000 90.00000
LATT -1
SFAC H Mg Ir
H 1 0.5000000000000 0.7560855173187 0.2485385147120 1.0
H 1 0.7597352680519 0.4997875636871 0.4997875636871 1.0
H 1 0.5000000000000 0.2408220253033 0.2408220253033 1.0
H 1 0.5000000000000 0.2485385147120 0.7560855173187 1.0
H 1 0.7464616102291 0.0036899515095 0.0036899515095 1.0
H 1 0.0000000000000 0.2554796300315 0.2554796300315 1.0
H 1 0.0000000000000 0.2647507829720 0.7376982665770 1.0
H 1 0.2535383897709 0.0036899515095 0.0036899515095 1.0
H 1 0.0000000000000 0.7473689432757 0.7473689432757 1.0
H 1 0.0000000000000 0.7376982665770 0.2647507829720 1.0
H 1 0.2402647319481 0.4997875636871 0.4997875636871 1.0
H 1 0.0000000000000 0.5068998641674 0.5068998641674 1.0
Mg 2 0.7429833434990 0.9881309589843 0.5050406993662 1.0
Mg 2 0.7429833434990 0.5050406993662 0.9881309589843 1.0
Mg 2 0.2570166565010 0.5050406993662 0.9881309589843 1.0
Mg 2 0.2570166565010 0.9881309589843 0.5050406993662 1.0
Ir 3 0.5000000000000 0.4891841959690 0.4891841959690 1.0
Ir 3 0.0000000000000 0.0021392434802 0.0021392434802 1.0
END
""",
    "Mg2IrH5-Cc": """
TITL MgIrH-2-Mg2IrH5-Cmcm -0.076100000000 143.333691455769 -30945.621200000001 0.00 0.00 16 (Cc) n - 1
CELL 1.54180 4.74533 4.74533 6.38388 90.00666 90.00666 94.37834
LATT -1
SFAC H Mg Ir
H 1 0.2468522548024 0.2464521516470 0.7325950185302 1.0
H 1 0.2464521516470 0.2468522548024 0.2325950185302 1.0
H 1 0.4913546118048 0.9897566895505 0.9729166541177 1.0
H 1 0.9897566895505 0.4913546118048 0.4729166541177 1.0
H 1 0.4929055126189 0.9915437222381 0.4927685234535 1.0
H 1 0.9915437222381 0.4929055126189 0.9927685234535 1.0
H 1 0.2374952057684 0.7588304057632 0.7320830804846 1.0
H 1 0.7588304057632 0.2374952057684 0.2320830804846 1.0
H 1 0.7339803669797 0.2347279796414 0.7336850529610 1.0
H 1 0.2347279796414 0.7339803669797 0.2336850529610 1.0
Mg 2 0.9780943536533 0.9780914936485 0.4829233849779 1.0
Mg 2 0.9780914936485 0.9780943536533 0.9829233849779 1.0
Mg 2 0.5060649297031 0.5059498875726 0.9830398256762 1.0
Mg 2 0.5059498875726 0.5060649297031 0.4830398256762 1.0
Ir 3 0.4824950418691 0.0007279927391 0.2328381597988 1.0
Ir 3 0.0007279927391 0.4824950418691 0.7328381597988 1.0
END
""",
    "Mg2IrH7-R-3m": """
TITL MgIrH-1-Mg2IrH7-R-3m 0.025500000000 100.588817128868 -15504.146900000000 0.00 0.00 10 (R-3m) n - 1
CELL 1.54180 6.14379 6.14379 6.14379 43.72909 43.72909 43.72909
LATT -1
SFAC H Mg Ir
H 1 0.1026868854988 0.1026868854988 0.6090901528379 1.0
H 1 0.5000000000000 0.5000000000000 0.5000000000000 1.0
H 1 0.8973131145012 0.8973131145012 0.3909098471621 1.0
H 1 0.1026868854988 0.6090901528379 0.1026868854988 1.0
H 1 0.8973131145012 0.3909098471621 0.8973131145012 1.0
H 1 0.6090901528379 0.1026868854988 0.1026868854988 1.0
H 1 0.3909098471621 0.8973131145012 0.8973131145012 1.0
Mg 2 0.3923887698750 0.3923887698750 0.3923887698750 1.0
Mg 2 0.6076112301250 0.6076112301250 0.6076112301250 1.0
Ir 3 -0.0000000000000 -0.0000000000000 0.0000000000000 1.0
END
""",
    "Mg2IrH7-Fm-3m": """
TITL MgIrH-1-Mg2IrH7-Fm-3m 0.022400000000 72.344217934844 -15503.340800000000 0.00 0.00 10 (Fm-3m) n - 1
CELL 1.54180 4.67706 4.67706 4.67706 60.00000 60.00000 60.00000
LATT -1
SFAC H Mg Ir
H 1 0.2409774004889 0.7590225995111 0.2409774004889 1.0
H 1 0.2409774004889 0.2409774004889 0.7590225995111 1.0
H 1 0.7590225995111 0.2409774004889 0.2409774004889 1.0
H 1 0.7590225995111 0.2409774004889 0.7590225995111 1.0
H 1 0.7590225995111 0.7590225995111 0.2409774004889 1.0
H 1 0.2409774004889 0.7590225995111 0.7590225995111 1.0
H 1 0.0000000000000 0.0000000000000 0.0000000000000 1.0
Mg 2 0.2500000000000 0.2500000000000 0.2500000000000 1.0
Mg 2 0.7500000000000 0.7500000000000 0.7500000000000 1.0
Ir 3 0.5000000000000 0.5000000000000 0.5000000000000 1.0
END
""",
}

ORDER = ("Mg2IrH6-Fm-3m", "Mg2IrH6-Amm2", "Mg2IrH5-Cc", "Mg2IrH7-R-3m", "Mg2IrH7-Fm-3m")
NEEDED = ("Mg2IrH6-Fm-3m", "Mg2IrH6-Amm2", "Mg2IrH5-Cc", "Mg2IrH7-R-3m")
ZPE_SET = ("Mg2IrH6-Fm-3m", "Mg2IrH5-Cc", "Mg2IrH7-R-3m")
ATOMS_PER_FU_H6 = 9

# Frozen thresholds (AMENDMENT-HPIMD-0.6 sections 3 and 4).
SIGN_MARGIN_MEV = 1.0
ZPE_MAX_IMAG = 3
ZPE_IMAG_CM = 50.0
IR_H_CUT = 1.95


def parse_res(text):
    """Return a dict with name, pressure_gpa, volume, enthalpy_ev, natoms, cellpar, atoms."""
    title, cellpar, atoms = None, None, []
    for line in text.strip().splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "TITL":
            title = parts
        elif parts[0] == "CELL":
            cellpar = [float(x) for x in parts[2:8]]
        elif parts[0] in ("LATT", "SFAC", "END"):
            continue
        else:
            atoms.append((parts[0], float(parts[2]), float(parts[3]), float(parts[4])))
    if title is None or cellpar is None:
        raise ValueError("not a .res block")
    return {"name": title[1], "pressure_gpa": float(title[2]), "volume": float(title[3]),
            "enthalpy_ev": float(title[4]), "natoms": int(title[7]), "cellpar": cellpar,
            "atoms": atoms}


def structures():
    return {k: parse_res(RES[k]) for k in ORDER}


def cell_from_par(a, b, c, alpha, beta, gamma):
    """Cell vectors (rows) in the ASE convention: a along x, b in the xy plane."""
    al, be, ga = (math.radians(x) for x in (alpha, beta, gamma))
    va = (a, 0.0, 0.0)
    vb = (b * math.cos(ga), b * math.sin(ga), 0.0)
    cx = c * math.cos(be)
    cy = c * (math.cos(al) - math.cos(be) * math.cos(ga)) / math.sin(ga)
    cz = math.sqrt(max(c * c - cx * cx - cy * cy, 0.0))
    return (va, vb, (cx, cy, cz))


def volume(cell):
    (a1, a2, a3), (b1, b2, b3), (c1, c2, c3) = cell
    return abs(a1 * (b2 * c3 - b3 * c2) - a2 * (b1 * c3 - b3 * c1) + a3 * (b1 * c2 - b2 * c1))


def frac_to_cart(f, cell):
    return tuple(f[0] * cell[0][k] + f[1] * cell[1][k] + f[2] * cell[2][k] for k in range(3))


def composition(s):
    out = {}
    for a in s["atoms"]:
        out[a[0]] = out.get(a[0], 0) + 1
    return out


def n_fu(s):
    """Formula units Mg2IrHx = number of Ir atoms."""
    return composition(s).get("Ir", 0)


def _pairs(s, rng=2):
    """Yield (i, j, distance) over periodic images (|n| <= rng), i < j or image != 0."""
    cell = cell_from_par(*s["cellpar"])
    pos = [frac_to_cart(a[1:], cell) for a in s["atoms"]]
    n = len(pos)
    shifts = []
    for i in range(-rng, rng + 1):
        for j in range(-rng, rng + 1):
            for k in range(-rng, rng + 1):
                shifts.append(frac_to_cart((i, j, k), cell))
    for p in range(n):
        for q in range(n):
            for sh in shifts:
                if p == q and sh == (0.0, 0.0, 0.0):
                    continue
                if p > q:
                    continue
                d = math.sqrt(sum((pos[q][k] + sh[k] - pos[p][k]) ** 2 for k in range(3)))
                yield p, q, d


def min_distance(s):
    return min(d for _, _, d in _pairs(s))


def ir_h_coordination(s, cut=IR_H_CUT):
    """Number of H within cut of each Ir (periodic images included)."""
    sym = [a[0] for a in s["atoms"]]
    counts = {i: 0 for i, x in enumerate(sym) if x == "Ir"}
    for p, q, d in _pairs(s):
        if d > cut:
            continue
        if sym[p] == "Ir" and sym[q] == "H":
            counts[p] += 1
        elif sym[q] == "Ir" and sym[p] == "H":
            counts[q] += 1
    return [counts[i] for i in sorted(counts)]


def per_fu(energies, structs):
    """Energy per formula unit for every structure present in energies (eV per cell)."""
    return {k: energies[k] / n_fu(structs[k]) for k in energies}


def orderings(e_fu):
    """dA, dT (and d7 when available) in meV per atom of Mg2IrH6, from energies per f.u."""
    out = {}
    if "Mg2IrH6-Fm-3m" in e_fu and "Mg2IrH6-Amm2" in e_fu:
        out["dA"] = 1000.0 * (e_fu["Mg2IrH6-Fm-3m"] - e_fu["Mg2IrH6-Amm2"]) / ATOMS_PER_FU_H6
    if all(k in e_fu for k in ("Mg2IrH6-Fm-3m", "Mg2IrH5-Cc", "Mg2IrH7-R-3m")):
        tie = 0.5 * (e_fu["Mg2IrH5-Cc"] + e_fu["Mg2IrH7-R-3m"])
        out["dT"] = 1000.0 * (e_fu["Mg2IrH6-Fm-3m"] - tie) / ATOMS_PER_FU_H6
    if "Mg2IrH7-Fm-3m" in e_fu and "Mg2IrH7-R-3m" in e_fu:
        out["d7"] = 1000.0 * (e_fu["Mg2IrH7-Fm-3m"] - e_fu["Mg2IrH7-R-3m"]) / 10.0
    return out


def dft_reference():
    s = structures()
    return orderings(per_fu({k: s[k]["enthalpy_ev"] for k in ORDER}, s))


def grade_c3(d, converged):
    """FAITHFUL / BLIND / NOT GRADABLE for one potential (section 3 of the amendment)."""
    if not all(converged.get(k, False) for k in NEEDED):
        return "NOT GRADABLE"
    if "dA" not in d or "dT" not in d or any(math.isnan(d[k]) for k in ("dA", "dT")):
        return "NOT GRADABLE"
    if d["dA"] >= SIGN_MARGIN_MEV and d["dT"] >= SIGN_MARGIN_MEV:
        return "FAITHFUL"
    return "BLIND"


def zpe_delta(zpe_fu):
    """dZPE_T in meV per atom of Mg2IrH6 from ZPE per formula unit (eV)."""
    tie = 0.5 * (zpe_fu["Mg2IrH5-Cc"] + zpe_fu["Mg2IrH7-R-3m"])
    return 1000.0 * (zpe_fu["Mg2IrH6-Fm-3m"] - tie) / ATOMS_PER_FU_H6


def grade_z1(zpe_fu, n_imag, dT_dft):
    """NO RESCUE / RESCUE / NOT GRADABLE (section 4). n_imag counts modes beyond 50 cm^-1."""
    if not all(k in zpe_fu for k in ZPE_SET):
        return "NOT GRADABLE", None
    if any(n_imag.get(k, ZPE_MAX_IMAG + 1) > ZPE_MAX_IMAG for k in ZPE_SET):
        return "NOT GRADABLE", zpe_delta(zpe_fu)
    dz = zpe_delta(zpe_fu)
    return ("NO RESCUE" if dT_dft + dz > 0 else "RESCUE"), dz
