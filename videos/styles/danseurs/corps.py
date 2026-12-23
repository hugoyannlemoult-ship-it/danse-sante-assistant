"""Fabrique les corps 3D des danseurs : python corps.py

À relancer seulement pour changer une silhouette : le résultat (corps/*.bin) est dans le dépôt.
Demande : pip install torch anny trimesh. Anny (Naver, licence Apache 2.0) repose sur les corps de
MakeHuman, versés dans le domaine public (CC0).
"""
import json
from pathlib import Path

import numpy as np

SORTIE = Path(__file__).parent / "corps"
# Articulations gardées, avec leur parent, et les os d'Anny que chacune entraîne.
OS = [
    ("bassin", None, ["root", "pelvis"]),
    ("ventre", "bassin", ["spine05", "spine04"]),
    ("buste", "ventre", ["spine03"]),
    ("thorax", "buste", ["spine02", "spine01"]),
    ("cou", "thorax", ["neck01"]),
    ("nuque", "cou", ["neck02", "neck03"]),
    ("tete", "nuque", ["head", "eye.L", "eye.R"]),
    *[(n + c, p if p == "thorax" or p == "bassin" else p + c, [o + "." + c for o in os])
      for c in "LR" for n, p, os in [
        ("clavicule", "thorax", ["clavicle", "shoulder01"]),
        ("bras", "clavicule", ["upperarm01", "upperarm02"]),
        ("avantbras", "bras", ["lowerarm01"]),
        ("poignet", "avantbras", ["lowerarm02"]),
        ("main", "poignet", ["wrist", "finger", "metacarpal"]),
        ("cuisse", "bassin", ["upperleg01", "upperleg02"]),
        ("tibia", "cuisse", ["lowerleg01", "lowerleg02"]),
        ("pied", "tibia", ["foot", "toe"]),
    ]],
]
NOMS = [o[0] for o in OS]
# Des seniors actifs : corpulences et tailles ordinaires, tenue droite.
PERSONNAGES = {
    "claire": dict(gender=0.95, age=0.86, weight=0.42, height=0.40, muscle=0.5, tenue="robe", coiffure="chignon"),
    "marc": dict(gender=0.05, age=0.88, weight=0.52, height=0.44, muscle=0.5, tenue="pantalon", coiffure="court"),
    "odile": dict(gender=0.95, age=0.95, weight=0.60, height=0.32, muscle=0.45, tenue="robe", coiffure="carre"),
    "ines": dict(gender=0.95, age=0.75, weight=0.38, height=0.44, muscle=0.5, tenue="robe", coiffure="long"),
    "nadia": dict(gender=0.95, age=0.80, weight=0.62, height=0.38, muscle=0.5, tenue="robe", coiffure="afro"),
    "mei": dict(gender=0.95, age=0.88, weight=0.36, height=0.32, muscle=0.5, tenue="pantalon", coiffure="chignon"),
    "paul": dict(gender=0.05, age=0.95, weight=0.66, height=0.38, muscle=0.45, tenue="pantalon", coiffure="chapeau"),
}


def lisse(x, a, b):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def gonfler(sommets, a, b, rayon, poids):
    """Écarte les sommets de l'axe a-b jusqu'au rayon voulu : un vêtement flotte, il ne colle pas."""
    axe = b - a
    u = np.clip((sommets - a) @ axe / (axe @ axe), 0, 1)
    d = sommets - (a + u[:, None] * axe)
    r = np.linalg.norm(d, axis=1) + 1e-6
    cible = np.maximum(r + 0.006, rayon(u))
    return sommets + d / r[:, None] * ((cible - r) * poids)[:, None]


def habiller(p, v, w, t):
    """v : sommets (y vers le haut, z vers l'avant) ; w : poids par articulation ; t : articulations."""
    i = NOMS.index
    v = v.copy()
    homme = p["gender"] < 0.5
    bassin, cou = t[i("bassin")], t[i("cou")]
    if p["tenue"] == "pantalon":
        for c in "LR":
            cuisse, genou, cheville = t[i("cuisse" + c)], t[i("tibia" + c)], t[i("pied" + c)]
            bas = np.array([cheville[0], 0.045, cheville[2]])
            m = w[:, i("cuisse" + c)] + w[:, i("tibia" + c)] + w[:, i("pied" + c)]
            # Le pantalon s'arrête au-dessus de la chaussure.
            m = m * lisse(v[:, 1], bas[1] - 0.006, bas[1] + 0.006) * (v[:, 1] < cuisse[1] + 0.02) * (v[:, 2] < cheville[2] + 0.075)
            haut = v[:, 1] > genou[1]
            large = 0.092 if homme else 0.088
            v = gonfler(v, cuisse, genou, lambda u: large - (large - 0.074) * u, m * haut)
            v = gonfler(v, genou, bas, lambda u: 0.074 + 0.006 * u, m * ~haut)
    # Le haut : chemise ou polo ample chez les hommes, plus ajusté chez les femmes.
    tronc = sum(w[:, i(n)] for n in ("bassin", "ventre", "buste", "thorax", "clavicule" + "L", "clavicule" + "R"))
    y = v[:, 1]
    bas_haut = bassin[1] - (0.09 if p["tenue"] == "pantalon" else 0.0)
    m = tronc * lisse(y, bas_haut, bas_haut + 0.03) * (1 - lisse(y, cou[1] - 0.09, cou[1] - 0.02))
    centre = np.array([0, 0, bassin[2]])
    d = v - centre
    angle = np.arctan2(d[:, 2], d[:, 0])
    # Section du vêtement : une ellipse qui tombe de la poitrine sans marquer la taille.
    buste = (y > cou[1] - 0.30) & (y < cou[1] - 0.18) & (tronc > 0.9)
    lx, lz = np.abs(d[buste, 0]).max(), np.abs(d[buste, 2]).max()
    ajuste = 0.97 if homme else 0.80
    r = np.hypot(d[:, 0], d[:, 2]) + 1e-6
    ell = ajuste / np.sqrt((np.cos(angle) / lx) ** 2 + (np.sin(angle) / lz) ** 2)
    cible = np.maximum(r + 0.007, np.where(y < cou[1] - 0.18, ell, 0))
    v[:, [0, 2]] += d[:, [0, 2]] / r[:, None] * ((cible - r) * m)[:, None]
    # Manches : longues et souples, ou courtes.
    for c in "LR":
        ep, co, po = t[i("bras" + c)], t[i("avantbras" + c)], t[i("main" + c)]
        manche = w[:, i("bras" + c)] * 1.0
        v = gonfler(v, ep, co, lambda u: (0.060 if homme else 0.050) - 0.006 * u, manche)
        if p["tenue"] == "pantalon":
            avant = w[:, i("avantbras" + c)] + w[:, i("poignet" + c)]
            v = gonfler(v, co, po, lambda u: 0.052 - 0.012 * u, avant)
        # Mains détendues : doigts rapprochés plutôt qu'écartés.
        mains = w[:, i("main" + c)] > 0.5
        q = v[mains]
        axe = q.mean(0) - po
        axe /= np.linalg.norm(axe)
        d = q - po
        long = d @ axe
        cote = d - long[:, None] * axe
        etale = np.linalg.svd(cote - cote.mean(0), full_matrices=False)[2][0]
        ecart = cote @ etale
        milieu = np.median(ecart[long > 0.08])
        serre = 0.42 * lisse(long, 0.05, 0.15)
        plie = 0.22 * np.maximum(long - 0.09, 0)  # et légèrement repliés
        v[mains] = q - (serre * (ecart - milieu))[:, None] * etale - plie[:, None] * axe
        # Chaussures : semelle plate et volume autour du pied.
        pied = w[:, i("pied" + c)] * (v[:, 1] < t[i("pied" + c)][1] - 0.01)
        n = v - (t[i("pied" + c)] + [0, -0.05, 0.06])
        v += n * (0.10 * pied)[:, None]
    return v


def coiffer(genre, v, w):
    """Volumes de cheveux, en maillages fermés attachés à la tête."""
    import trimesh
    tete = v[w[:, NOMS.index("tete")] > 0.9]
    haut = tete[:, 1].max()
    crane = tete[tete[:, 1] > haut - 0.14]
    c = np.array([0, haut - 0.095, (crane[:, 2].min() + crane[:, 2].max()) / 2 - 0.006])
    lx = np.abs(crane[:, 0]).max()
    lz = (crane[:, 2].max() - crane[:, 2].min()) / 2
    morceaux = []

    def boule(centre, rayons, forme=None):
        s = trimesh.creation.icosphere(subdivisions=3)
        q = np.array(s.vertices)
        if forme is not None:
            q = forme(q)
        morceaux.append((q * rayons + centre, np.array(s.faces)))

    def degage(q):  # laisse le visage libre : la calotte recule devant, sous le front
        q = q.copy()
        devant = lisse(q[:, 2], 0.1, 0.8) * (1 - lisse(q[:, 1], 0.15, 0.65))
        q[:, 2] -= 0.75 * devant
        return q
    court = genre == "court"
    boule(c + [0, 0.006, -0.005], [lx + (0.003 if court else 0.007), 0.100 if court else 0.104, lz + (0.005 if court else 0.009)], degage)
    if genre == "chignon":
        boule(c + [0, 0.075, -lz - 0.012], [0.047, 0.045, 0.045])
    elif genre == "carre":
        boule(c + [0, -0.045, -0.020], [lx + 0.036, 0.135, lz + 0.022], degage)
    elif genre == "long":
        boule(c + [0, -0.10, -0.045], [lx + 0.030, 0.205, lz * 0.78], degage)
    elif genre == "afro":
        boule(c + [0, 0.030, -0.018], [lx + 0.062, 0.148, lz + 0.050], degage)
    elif genre == "chapeau":
        inclinaison = np.array([[1, 0, 0], [0, 1, 0.10], [0, -0.10, 1]]).T
        for r, h, y in [((lx + 0.062, lz + 0.052), 0.010, 0.040), ((lx + 0.016, lz + 0.010), 0.105, 0.090)]:
            s = trimesh.creation.cylinder(radius=1, height=1, sections=40)
            q = np.array(s.vertices)[:, [0, 2, 1]] * [1, 1, -1]
            q = q * [r[0], h, r[1]]
            if h > 0.05:
                q[:, [0, 2]] *= (1 - 0.10 * (q[:, 1:2] > 0))
            morceaux.append((q @ inclinaison + c + [0, y, 0], np.array(s.faces)))
    sommets, faces, n = [], [], 0
    for q, f in morceaux:
        a, b, d = q[f[:, 0]], q[f[:, 1]], q[f[:, 2]]
        if np.einsum("ij,ij->", a, np.cross(b - q.mean(0), d - q.mean(0))) < 0:
            f = f[:, ::-1]
        sommets.append(q)
        faces.append(f + n)
        n += len(q)
    return np.concatenate(sommets), np.concatenate(faces)


def main():
    import anny
    import torch
    modele = anny.Anny(topology="notoes").to(dtype=torch.float32)
    etiquettes = modele.bone_labels

    def articulation(os):
        for j, (_, _, prefixes) in enumerate(OS):
            for p in prefixes:
                base, _, cote = p.partition(".")
                if os == p or (cote and os.startswith(base) and os.endswith("." + cote) and base in ("finger", "metacarpal", "toe")) or (p == "pelvis" and os.startswith("pelvis")):
                    return j
        raise KeyError(os)
    vers = np.array([articulation(o) for o in etiquettes])
    poids, indices = modele.vertex_bone_weights.numpy(), modele.vertex_bone_indices.numpy()
    w = np.zeros((len(poids), len(OS)))
    for k in range(poids.shape[1]):
        np.add.at(w, (np.arange(len(poids)), vers[indices[:, k]]), poids[:, k])
    faces = modele.faces.numpy()
    premier = [next(i for i, o in enumerate(etiquettes) if vers[i] == j) for j in range(len(OS))]
    SORTIE.mkdir(exist_ok=True)
    fiches = {}
    for nom, p in PERSONNAGES.items():
        forme = {k: p.get(k, 0.5) for k in modele.phenotype_labels}
        o = modele(pose_parameters=torch.eye(4)[None, None].repeat(1, modele.bone_count, 1, 1), phenotype_kwargs=forme)
        repere = lambda x: np.stack([x[:, 0], x[:, 2], -x[:, 1]], 1).astype(float)
        v, t = repere(o["vertices"][0].numpy()), repere(o["rest_bone_heads"][0].numpy())[premier]
        sol = v[:, 1].min()
        v[:, 1] -= sol
        t[:, 1] -= sol
        taille = v[:, 1].max()
        v = habiller(p, v, w, t)
        cheveux, fc = coiffer(p["coiffure"], v, w)
        tout = np.concatenate([v, cheveux])
        wt = np.concatenate([w, np.eye(len(OS))[[NOMS.index("tete")] * len(cheveux)]])
        ordre = np.argsort(-wt, 1)[:, :3]
        gardes = np.take_along_axis(wt, ordre, 1)
        gardes = np.round(gardes / gardes.sum(1, keepdims=True) * 255).astype(int)
        gardes[:, 0] += 255 - gardes.sum(1)
        ftout = np.concatenate([faces, fc + len(v)])
        with open(SORTIE / f"{nom}.bin", "wb") as s:
            s.write(np.round(tout * 10000).astype("<i2").tobytes())
            s.write(ftout.astype("<u2").tobytes())
            s.write(ordre.astype("u1").tobytes())
            s.write(gardes.astype("u1").tobytes())
        fiches[nom] = dict(sommets=len(tout), faces=len(ftout), taille=round(float(taille), 3), tenue=p["tenue"], articulations=np.round(t, 4).tolist())
        print(nom, fiches[nom]["taille"], len(tout), len(ftout))
    parents = [NOMS.index(o[1]) if o[1] else -1 for o in OS]
    (SORTIE / "corps.json").write_text(json.dumps(dict(os=NOMS, parents=parents, personnages=fiches), separators=(",", ":")))


if __name__ == "__main__":
    main()
