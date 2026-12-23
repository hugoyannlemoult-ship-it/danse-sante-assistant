"""Calcule la vraie physique de l'eau : python physique.py dossier

Deux scènes de particules, avec gravité, incompressibilité (méthode « position based fluids ») et tension de surface :
- impact : la goutte frappe la flaque, une couronne se lève, perle et retombe ;
- jets : deux jets partent des mains du danseur, puis se rassemblent pour dessiner le logo.
Écrit dossier/eau/{impact,jets,logo}-NNNN.npz : la surface de l'eau (sommets, triangles) et les gouttes isolées, image par image.
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit, prange
from PIL import Image
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes

ICI = Path(__file__).resolve().parent
IPS, IMPACT, LANCER = 24, 6.6, 21.08  # comme dans film.py
D = 0.0115  # écart entre deux particules, en mètres
H = 2.1 * D
DT, G = 0.0025, 9.81
RALENTI = {"impact": 0.27, "jets": 0.50}  # secondes de physique par seconde de film
MAINS = (11, 19)
LOGO_Z, LOGO_LARGEUR = 3.18, 0.98  # où se forme le logo, en mètres
RASSEMBLE = 1.40  # quand l'eau des jets commence à se rassembler, en secondes de film après le lancer


def ss(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def points_du_logo(pas=9):
    """Le dessin du logo en points : x, y (de -0,5 à 0,5) et encre (0 bleu, 1 rouge)."""
    im = np.asarray(Image.open(ICI.parents[1] / "marque/logo.png").convert("RGB"), float)
    h, l = im.shape[:2]
    sortie = []
    for j in range(pas // 2, h, pas):
        for i in range(pas // 2 + (j // pas % 2) * pas // 2, l, pas):
            c = im[j, i]
            if c.min() < 140:
                sortie.append((i / l - 0.5, (h / 2 - j) / l, float(c[0] > c[2])))
    return np.array(sortie)


LOGO_POINTS = points_du_logo()


@njit(cache=True)
def ranger(p, bas, dims):
    """Range les particules par case de côté H."""
    n = len(p)
    c = np.empty(n, np.int64)
    debut = np.zeros(dims[0] * dims[1] * dims[2] + 1, np.int32)
    for i in range(n):
        x = [min(max(int((p[i, k] - bas[k]) / H), 1), dims[k] - 2) for k in range(3)]
        c[i] = (x[0] * dims[1] + x[1]) * dims[2] + x[2]
        debut[c[i] + 1] += 1
    for k in range(len(debut) - 1):
        debut[k + 1] += debut[k]
    place, ordre = debut[:-1].copy(), np.empty(n, np.int64)
    for i in range(n):
        ordre[place[c[i]]] = i
        place[c[i]] += 1
    return ordre, debut


@njit(cache=True, parallel=True)
def voisins(p, debut, bas, dims, maxi):
    n = len(p)
    nb, v = np.zeros(n, np.int32), np.empty((n, maxi), np.int32)
    for i in prange(n):
        x = [min(max(int((p[i, k] - bas[k]) / H), 1), dims[k] - 2) for k in range(3)]
        m = 0
        for a in range(x[0] - 1, x[0] + 2):
            for b in range(x[1] - 1, x[1] + 2):
                s = (a * dims[1] + b) * dims[2] + x[2]
                for j in range(debut[s - 1], debut[s + 2]):
                    if j != i and m < maxi and (p[i, 0] - p[j, 0]) ** 2 + (p[i, 1] - p[j, 1]) ** 2 + (p[i, 2] - p[j, 2]) ** 2 < H * H:
                        v[i, m] = j
                        m += 1
        nb[i] = m
    return nb, v


@njit(cache=True, parallel=True)
def incompressible(p, nb, v, rho0, tours, fond):
    """Repousse les particules trop serrées, jusqu'à retrouver la densité de l'eau."""
    n = len(p)
    lam, dp = np.empty(n), np.empty((n, 3))
    W, S = 315 / (64 * math.pi * H**9), 45 / (math.pi * H**6)
    for _ in range(tours):
        for i in prange(n):
            rho, gx, gy, gz, somme = W * H**6, 0.0, 0.0, 0.0, 0.0
            for q in range(nb[i]):
                j = v[i, q]
                x, y, z = p[i, 0] - p[j, 0], p[i, 1] - p[j, 1], p[i, 2] - p[j, 2]
                r = math.sqrt(x * x + y * y + z * z) + 1e-9
                if r < H:
                    rho += W * (H * H - r * r) ** 3
                    g = -S * (H - r) ** 2 / r / rho0
                    gx += g * x
                    gy += g * y
                    gz += g * z
                    somme += (g * r) ** 2
            c = max(rho / rho0 - 1, 0.0)
            lam[i] = -c / (somme + gx * gx + gy * gy + gz * gz + 40.0)
        for i in prange(n):
            dx, dy, dz = 0.0, 0.0, 0.0
            for q in range(nb[i]):
                j = v[i, q]
                x, y, z = p[i, 0] - p[j, 0], p[i, 1] - p[j, 1], p[i, 2] - p[j, 2]
                r = math.sqrt(x * x + y * y + z * z) + 1e-9
                if r < H:
                    g = -(lam[i] + lam[j]) * S * (H - r) ** 2 / r / rho0
                    dx += g * x
                    dy += g * y
                    dz += g * z
            dp[i, 0], dp[i, 1], dp[i, 2] = dx, dy, dz
        for i in prange(n):
            for k in range(3):
                p[i, k] += min(max(dp[i, k], -0.2 * H), 0.2 * H)
            p[i, 2] = max(p[i, 2], fond)


@njit(cache=True, parallel=True)
def cohesion(p, u, nb, v, tension, visco):
    """Tension de surface (les filets se resserrent en perles) et légère viscosité."""
    n = len(p)
    w = np.empty((n, 3))
    for i in prange(n):
        ax, ay, az, vx, vy, vz, s = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1e-9
        for q in range(nb[i]):
            j = v[i, q]
            x, y, z = p[j, 0] - p[i, 0], p[j, 1] - p[i, 1], p[j, 2] - p[i, 2]
            r = math.sqrt(x * x + y * y + z * z) + 1e-9
            if r >= H:
                continue
            a = r / H
            f = tension * (a - 0.45) * (1 - a) / r * 4 if a > 0.45 else 0.0
            ax += f * x
            ay += f * y
            az += f * z
            k = (1 - a) ** 2
            s += k
            vx += k * (u[j, 0] - u[i, 0])
            vy += k * (u[j, 1] - u[i, 1])
            vz += k * (u[j, 2] - u[i, 2])
        w[i, 0] = u[i, 0] + ax * DT + visco * vx / s
        w[i, 1] = u[i, 1] + ay * DT + visco * vy / s
        w[i, 2] = u[i, 2] + az * DT + visco * vz / s
    return w


@njit(cache=True)
def champ(p, r, bas, dims, pas, portee):
    """Distance à la surface de l'eau (Zhu et Bridson) sur une grille."""
    w, m = np.zeros(dims, np.float32), np.zeros((*dims, 4), np.float32)
    k = int(portee / pas) + 1
    for i in range(len(p)):
        c = [int((p[i, a] - bas[a]) / pas) for a in range(3)]
        for x in range(max(c[0] - k, 0), min(c[0] + k + 2, dims[0])):
            for y in range(max(c[1] - k, 0), min(c[1] + k + 2, dims[1])):
                for z in range(max(c[2] - k, 0), min(c[2] + k + 2, dims[2])):
                    a, b, d = bas[0] + x * pas - p[i, 0], bas[1] + y * pas - p[i, 1], bas[2] + z * pas - p[i, 2]
                    q = 1 - (a * a + b * b + d * d) / (portee * portee)
                    if q > 0:
                        q = q * q * q
                        w[x, y, z] += q
                        m[x, y, z, 0] += q * a
                        m[x, y, z, 1] += q * b
                        m[x, y, z, 2] += q * d
                        m[x, y, z, 3] += q * r[i]
    s = np.full(dims, np.float32(portee * 0.6), np.float32)
    for x in range(dims[0]):
        for y in range(dims[1]):
            for z in range(dims[2]):
                q = w[x, y, z]
                if q > 1e-5:
                    s[x, y, z] = min(math.sqrt(m[x, y, z, 0] ** 2 + m[x, y, z, 1] ** 2 + m[x, y, z, 2] ** 2) / q - m[x, y, z, 3] / q, portee * 0.6)
    return s


def surface(p, nb, pas=0.0075):
    """Triangles de la surface, et gouttes isolées (position, rayon)."""
    seul = nb < 7
    q = p[~seul]
    if len(q) < 50:
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32), seul
    bas = q.min(0) - 0.05
    dims = tuple(int(x) for x in np.ceil((q.max(0) + 0.05 - bas) / pas).astype(int) + 1)
    s = gaussian_filter(champ(q, np.full(len(q), 0.0100), bas, dims, pas, 2.6 * D), 1.25)
    v, f, _, _ = marching_cubes(s, 0.0)
    return (v * pas + bas).astype(np.float32), f[:, ::-1].astype(np.int32), seul


def cubes(rayon):
    g = np.arange(-rayon, rayon, D)
    return np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3)


class Bassin:
    def __init__(self):
        self.p, self.u, self.id = np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0, np.int64)
        self.suivant = 0
        g = np.arange(-3, 4) * D
        r2 = (np.stack(np.meshgrid(g, g, g), -1) ** 2).sum(-1)
        self.rho0 = (315 / (64 * math.pi * H**9) * np.maximum(H * H - r2, 0) ** 3).sum()

    def verser(self, p, u):
        self.p, self.u = np.concatenate([self.p, p]), np.concatenate([self.u, u])
        self.id = np.concatenate([self.id, np.arange(self.suivant, self.suivant + len(p))])
        self.suivant += len(p)

    def garder(self, g):
        self.p, self.u, self.id = self.p[g], self.u[g], self.id[g]

    def voisinage(self, p):
        bas = p.min(0) - 2 * H
        dims = np.ceil((p.max(0) - bas) / H).astype(np.int64) + 3
        o, debut = ranger(p, bas, dims)
        return o, bas, dims, debut

    def avancer(self, fond, tension=55.0, visco=0.012, bord=None):
        self.u[:, 2] -= G * DT
        q = self.p + self.u * DT
        q[:, 2] = np.maximum(q[:, 2], fond)
        o, bas, dims, debut = self.voisinage(q)
        q, self.p, self.u, self.id = q[o], self.p[o], self.u[o], self.id[o]
        self.nb, v = voisins(q, debut, bas, dims, 64)
        incompressible(q, self.nb, v, self.rho0, 4, fond)
        if bord:  # la paroi du bassin, sous le niveau du sol
            r = np.hypot(q[:, 0], q[:, 1])
            k = (r > bord) & (q[:, 2] < 0)
            q[k, :2] *= (bord / r[k])[:, None]
        self.u = np.clip((q - self.p) / DT, -9, 9)
        self.p = q
        self.u = cohesion(self.p, self.u, self.nb, v, tension, visco)


def filmer(nom, b, dossier, images, pas_de_plus):
    """Avance la physique et enregistre une surface par image de film."""
    fait, t0 = 0, time.time()
    for i in range(images):
        while fait * DT < i / IPS * RALENTI[nom]:
            pas_de_plus(fait * DT)
            fait += 1
        if not len(b.p):
            continue
        if nom == "impact":
            vu = b.p[:, 2] > -0.03
        else:
            vu = np.ones(len(b.p), bool)
        v, f, seul = surface(b.p[vu], b.nb[vu] if hasattr(b, "nb") else np.full(vu.sum(), 30))
        g = b.p[vu][seul]
        extra = dict(p=b.p.astype(np.float32), id=b.id) if nom == "jets" else {}
        np.savez(dossier / f"{nom}-{i:04d}.npz", v=v, f=f, g=g.astype(np.float32), gid=b.id[vu][seul], gu=b.u[vu][seul].astype(np.float32), **extra)
        print(f"{nom} {i} : {len(b.p)} particules, {len(f)} triangles, {time.time() - t0:.0f} s", flush=True)


def impact(dossier, images=92):
    fond, r = -0.055, np.random.default_rng(1)
    b = Bassin()
    g = np.arange(-1.15, 1.15, D)
    x, y, z = np.meshgrid(g, g, np.arange(fond, -0.004, D), indexing="ij")
    p = np.stack([x, y, z], -1).reshape(-1, 3)
    b.verser(p[np.hypot(p[:, 0], p[:, 1]) < 1.13], np.zeros(((np.hypot(p[:, 0], p[:, 1]) < 1.13).sum(), 3)))
    p = cubes(0.4)
    p = p[(p[:, 0] / 0.205) ** 2 + (p[:, 1] / 0.205) ** 2 + (p[:, 2] / 0.27) ** 2 < 1] + [0, 0, 0.275]
    b.verser(p + r.normal(0, 0.0008, p.shape), np.tile([0.0, 0, -6.4], (len(p), 1)) + r.normal(0, 0.12, p.shape))

    def pas(_):
        b.avancer(fond, bord=1.14)
    filmer("impact", b, dossier, images, pas)


def jets(dossier, corps, images=82):
    infos = json.loads((corps / "corps.json").read_text())
    os_ = np.memmap(corps / "images.bin", np.int32, "r").reshape(infos["images"], -1, 3)[:, infos["sommets"]:]
    r, b, filets = np.random.default_rng(5), Bassin(), 15
    ph, reste = r.uniform(0, 6.28, (5, 2, filets)), np.zeros((2, filets))
    g = np.arange(-3, 3.1) * D
    disque = np.array([(x, y, 0) for x in g for y in g if math.hypot(x, y) < 0.0170])
    tourne = np.column_stack([-disque[:, 1], disque[:, 0], disque[:, 2]])

    def pas(s):
        # Les mains lancent une gerbe : un filet au centre, quatorze autour qui s'écartent en tournant ; l'élan de chacun varie, l'eau s'étire et perle.
        if s < 0.60:
            k = min(int((LANCER + s / RALENTI["jets"] - infos["debut"]) * IPS), infos["images"] - 1)
            for m, j in enumerate(MAINS):
                p0 = os_[k, j] / 1e4
                c = 1 if p0[0] > 0 else -1
                for n in range(filets):
                    a = n * math.tau / (filets - 1) + 5 * s * c
                    ecart = 0 if n == filets - 1 else 1
                    if ecart and math.sin(19 * s + ph[4, m, n]) < -0.35:
                        continue  # ce filet s'interrompt un instant
                    v = (6.4 if not ecart else 5.6 + 0.8 * math.sin(ph[0, m, n])) - 1.5 * s + 0.40 * math.sin(27 * s + ph[1, m, n])
                    o = ecart * (0.055 + 0.085 * (n % 2) + 0.050 * math.sin(11 * s + ph[2, m, n]))
                    d = np.array([c * 0.03 + 0.04 * math.sin(12 * s + m) + o * math.cos(a), 0.04 * math.sin(14 * s + 2 * m) + o * math.sin(a), 1.0])
                    d *= v / np.linalg.norm(d)
                    reste[m, n] += v * DT
                    while reste[m, n] >= D:
                        reste[m, n] -= D
                        q = disque + p0 + [c * 0.15 + (0.036 + 0.032 * (n % 2)) * ecart * math.cos(a), (0.036 + 0.032 * (n % 2)) * ecart * math.sin(a), 0.085] + d * reste[m, n] / v
                        b.verser(q + r.normal(0, 0.0006, q.shape), d + disque * 4 + tourne * 5 + r.normal(0, 0.03, q.shape))
        if len(b.p):
            b.avancer(-1.0, tension=30.0, visco=0.006)
            garde = b.p[:, 2] > -0.02
            if not garde.all():
                b.garder(garde)
                b.nb = b.nb[garde]
    filmer("jets", b, dossier, images, pas)


def rassembler(dossier):
    """L'eau lancée ralentit en haut de sa course, tourne, et vient dessiner le logo."""
    logo = points_du_logo()
    fichiers = sorted(dossier.glob("jets-*.npz"))
    k0 = round(RASSEMBLE * IPS)
    d = np.load(fichiers[k0])
    ids, p = d["id"], d["p"]
    haut = p[:, 2] > 1.75
    ids, p = ids[haut], p[haut]
    # Les gouttes voisines partent ensemble et arrivent côte à côte : l'eau reste un ruban.
    j = np.empty(len(ids), int)
    tri = np.lexsort((logo[:, 1], np.round(logo[:, 0] * 12)))
    j[np.lexsort((p[:, 2], np.round(p[:, 0] * 6)))] = tri[np.arange(len(ids)) * len(logo) // len(ids)]
    but = np.stack([logo[j, 0] * LOGO_LARGEUR, 0 * j, LOGO_Z + logo[j, 1] * LOGO_LARGEUR], 1)
    depart = 0.45 * ss((np.hypot(p[:, 0], p[:, 2] - LOGO_Z) - 0.1) / 1.3)
    premier = np.zeros(len(ids), bool)
    premier[np.unique(j, return_index=True)[1]] = True
    rang = np.full(max(ids.max(), max(np.load(f)["id"].max() for f in fichiers[k0:])) + 1, -1)
    rang[ids] = np.arange(len(ids))
    dernier = p.copy()
    for i in range(k0, len(fichiers)):
        d = dict(np.load(fichiers[i]))
        k = rang[d["id"]]
        dernier[k[k >= 0]] = d["p"][k >= 0]
        u = np.clip((i / IPS - RASSEMBLE - depart) / 1.4, 0, 1)
        u = (u**3 * (u * (6 * u - 15) + 10))[:, None]
        tour, q = 2.4 * u[:, 0], dernier - [0, 0, LOGO_Z]
        q = np.stack([q[:, 0] * np.cos(tour) - q[:, 2] * np.sin(tour), q[:, 1], q[:, 0] * np.sin(tour) + q[:, 2] * np.cos(tour)], 1) + [0, 0, LOGO_Z]
        q = q * (1 - u) + but * u
        pris = u[:, 0] > 0.93  # arrivée : l'eau prend la couleur de l'encre
        libre = np.concatenate([d["p"][k < 0], q[~pris]])
        nb = np.zeros(len(libre), np.int32)
        if len(libre) > 50:
            b = Bassin()
            o, bas, dims, debut = b.voisinage(libre)
            nb[o] = voisins(libre[o], debut, bas, dims, 64)[0]
            v, f, seul = surface(libre, nb)
        else:
            v, f, seul = np.zeros((0, 3)), np.zeros((0, 3), int), np.ones(len(libre), bool)
        gid = np.concatenate([d["id"][k < 0], ids[~pris]])
        np.savez(fichiers[i].with_name(fichiers[i].name.replace("jets", "logo")), v=v, f=f, g=libre[seul], gid=gid[seul], gu=np.zeros((seul.sum(), 3)),
                 logo=q[pris & premier], encre=logo[j[pris & premier], 2].astype(int), taille=np.full((pris & premier).sum(), 0.0072))
        print(f"logo {i} : {len(f)} triangles, {pris.sum()} gouttes arrivées", flush=True)


if __name__ == "__main__":
    base = Path(sys.argv[1])
    (base / "eau").mkdir(parents=True, exist_ok=True)
    if len(sys.argv) < 3 or sys.argv[2] == "impact":
        impact(base / "eau")
    if len(sys.argv) < 3 or sys.argv[2] == "jets":
        jets(base / "eau", base / "corps")
        rassembler(base / "eau")
