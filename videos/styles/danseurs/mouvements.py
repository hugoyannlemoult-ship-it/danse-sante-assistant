"""Prépare les mouvements des danseurs : python mouvements.py cmu_2020_dfe3e9e0.h5

À relancer seulement pour ajouter un mouvement : le résultat (mouvements/*.bin) est dans le dépôt.
Demande : pip install h5py mujoco numpy scipy dm_control (sans dépendances), et le fichier
https://storage.googleapis.com/dm_control/cmu_2020_dfe3e9e0.h5 (477 Mo).
Source : captures de vrais danseurs, CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu),
« may be copied, modified, or redistributed without permission ».
"""
import importlib.util
import json
import sys
from pathlib import Path

import h5py
import mujoco
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as R

ICI = Path(__file__).parent
IPS = 1 / 0.03
CMU = {"bassin": "root", "ventre": "lowerback", "buste": "upperback", "thorax": "thorax", "cou": "lowerneck",
       "nuque": "upperneck", "tete": "head"}
for c, m in (("L", "l"), ("R", "r")):
    CMU |= {"clavicule" + c: m + "clavicle", "bras" + c: m + "humerus", "avantbras" + c: m + "radius",
            "poignet" + c: m + "wrist", "main" + c: m + "hand", "cuisse" + c: m + "femur", "tibia" + c: m + "tibia", "pied" + c: m + "foot"}
W = R.from_euler("x", -90, degrees=True)  # la capture a z vers le haut, nos films y


DUREE_FILM = 14.5


def meilleurs_departs(rot, pos, combien=4):
    """Les instants d'où partir pour voir le plus de danse, surtout pendant l'accroche (4,5 s).

    On note l'ampleur des gestes et les bras ouverts, et on écarte les flexions très basses.
    """
    vitesse = 2 * np.arccos(np.clip(np.abs(np.sum(rot[1:] * rot[:-1], 2)), 0, 1)).mean(1) * IPS
    mains = np.linalg.norm(pos[1:, 1:] - pos[1:, :1], axis=2).max(1)
    bas = pos[1:, 0, 1] < np.median(pos[:, 0, 1]) - 0.16
    note = gaussian_filter1d(vitesse / vitesse.mean() + 1.5 * mains / mains.mean() - 6 * bas, 5)
    film, accroche, pas = int(DUREE_FILM * IPS), int(4.5 * IPS), int(0.5 * IPS)
    departs = list(range(0, max(1, len(note) - film + 1), pas))
    # Jamais d'accroupi pendant le film : les robes traverseraient le sol.
    accroupi = pos[1:, 0, 1] < np.median(pos[:, 0, 1]) - 0.25
    departs = [d for d in departs if not accroupi[d:d + film].any()] or departs
    valeur = [note[d:d + film].mean() + note[d:d + accroche].mean() + 0.5 * mains[d] / mains.mean() for d in departs]
    gardes = []
    for k in np.argsort(valeur)[::-1]:
        if all(abs(departs[k] - g) > 1.4 * IPS for g in gardes):
            gardes.append(departs[k])
    return [round(g / IPS, 2) for g in gardes[:combien]]


def preparer(fichier, catalogue, sortie):
    dossier = Path(importlib.util.find_spec("dm_control").submodule_search_locations[0])
    m = mujoco.MjModel.from_xml_path(str(dossier / "locomotion/walkers/assets/humanoid_CMU_V2020.xml"))
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    noms = json.loads((ICI / "corps" / "corps.json").read_text())["os"]
    ids = [m.body(CMU[n]).id for n in noms]
    repos = R.from_quat(np.roll(d.xquat[ids], -1, 1))
    # Dans le fichier, les os des jambes sont rangés un cran plus tôt que dans le squelette.
    rangs = [i - (2 if any(k in n for k in ("cuisse", "tibia", "pied")) else 1) for i, n in zip(ids, noms)]
    sortie.mkdir(exist_ok=True)
    fiches = {}
    with h5py.File(fichier) as f:
        for nom, (clip, a, b) in catalogue.items():
            g = f["CMU_" + clip]["walkers/walker_0"]
            pos = g["body_positions"][:].T.reshape(-1, 31, 3)[a:b, rangs]
            q = np.roll(g["body_quaternions"][:].T.reshape(-1, 31, 4)[a:b, rangs], -1, 2)
            n = len(q)
            rot = np.empty_like(q)
            for j in range(len(ids)):
                rot[:, j] = (W * R.from_quat(q[:, j]) * repos[j].inv()).as_quat()
            for t in range(1, n):  # même signe d'une image à l'autre, pour lisser et interpoler
                rot[t][np.sum(rot[t] * rot[t - 1], 1) < 0] *= -1
            rot = gaussian_filter1d(rot, 1.0, axis=0)
            rot /= np.linalg.norm(rot, axis=2, keepdims=True)
            pos = gaussian_filter1d(W.apply(pos.reshape(-1, 3)).reshape(pos.shape), 1.0, axis=0)
            garde = [noms.index(k) for k in ("bassin", "mainL", "mainR")]
            with open(sortie / f"{nom}.bin", "wb") as s:
                s.write(np.round(rot * 32767).astype("<i2").tobytes())
                s.write(np.round(pos[:, garde] * 8000).astype("<i2").tobytes())
            fiches[nom] = dict(images=n, departs=meilleurs_departs(rot, pos[:, garde]))
    (sortie / "mouvements.json").write_text(json.dumps(dict(ips=IPS, mouvements=fiches), separators=(",", ":")))


if __name__ == "__main__":
    preparer(sys.argv[1], json.loads((ICI / "catalogue.json").read_text()), ICI / "mouvements")
