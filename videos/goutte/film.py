"""« La goutte » : une goutte tombe sur la ville, un homme d'eau naît de l'éclaboussure, assis, et danse.

Calcule les images dans Blender (Cycles) : python film.py dossier [--images 2,16.5] [--hauteur 1024] [--echantillons 16] [--part 0/2]
Demande Python 3.13, Node 20+ et : pip install bpy numpy. Les images déjà calculées ne sont pas refaites. Ensuite : finition.py.
"""
import argparse
import json
import math
import subprocess
import time
from pathlib import Path

import bpy  # à charger avant bmesh
import bmesh
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from PIL import Image

import lieu

ICI = Path(__file__).resolve().parent
IPS, DUREE = 24, 30
CHUTE, IMPACT, NAISSANCE, LANCER = 4.6, 6.6, 8.2, 21.08
DANSE, TEMPO = 10.74, 0.6897  # la valse : un temps toutes les 0,69 s, trois temps par mesure (comme dans danseur.mjs)
MAINS = (11, 19)
CRANE = slice(12272, 12914)  # les points de la tête où s'accrochent les cheveux ; après eux vient le chapeau de Paul, qu'on ne montre pas
LOGO_Z, LOGO_LARGEUR = 3.18, 0.98  # où se forme le logo, en mètres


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


def ss(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def cles(t, points):
    """Passe en douceur d'une valeur à l'autre : [(instant, valeurs)...], sans à-coup de vitesse (Catmull-Rom)."""
    if t <= points[0][0]:
        return np.array(points[0][1], float)
    if t >= points[-1][0]:
        return np.array(points[-1][1], float)
    i = max(k for k, p in enumerate(points) if p[0] <= t)
    P = [np.array(points[min(max(k, 0), len(points) - 1)][1], float) for k in range(i - 1, i + 3)]
    X = [points[min(max(k, 0), len(points) - 1)][0] for k in range(i - 1, i + 3)]
    d, u = X[2] - X[1], (t - X[1]) / (X[2] - X[1])
    a = (P[2] - P[0]) / (X[2] - X[0]) * d if i > 0 else 0 * P[1]
    b = (P[3] - P[1]) / (X[3] - X[1]) * d if i + 2 < len(points) else 0 * P[1]
    return (2 * u**3 - 3 * u**2 + 1) * P[1] + (u**3 - 2 * u**2 + u) * a + (3 * u**2 - 2 * u**3) * P[2] + (u**3 - u**2) * b


def hauteur_goutte(t):
    """Presque suspendue, puis la chute."""
    if t < CHUTE:
        return 13 - 0.05 * t
    u = (t - CHUTE) / (IMPACT - CHUTE)
    return (13 - 0.05 * CHUTE) * (1 - u**2.6)


def camera(t):
    """Position, point visé, champ vertical (degrés), ouverture."""
    if t < IMPACT:
        z = hauteur_goutte(t)
        c = cles(t, [(0, (0.9, -3.3, 1.15, 0.10, 40)), (CHUTE, (-0.35, -2.75, 0.75, -0.12, 38)), (IMPACT, (0, -2.7, 0.42, 0.10, 36))])
        return (c[0], c[1], z + c[2]), (0, 0, z + c[3]), c[4], 2.8
    a, r, z, vise, champ = cles(t, [(IMPACT, (0, 2.7, 0.42, 0.10, 36)), (NAISSANCE, (-4, 3.3, 0.45, 0.32, 36)), (11.0, (-30, 5.8, 0.75, 1.00, 31)), (15.4, (-26, 5.0, 0.95, 1.12, 32)),
                                    (20.2, (26, 5.7, 0.9, 1.12, 33)), (24.0, (0, 8.4, 1.15, 1.80, 33)), (DUREE, (0, 8.4, 1.15, 1.80, 33))])
    a = math.radians(a)
    return (r * math.sin(a), -r * math.cos(a), z), (0, 0, vise), champ, 1.15


# --- Eau ----------------------------------------------------------------------------------------
def matiere_eau(lisere=0.0, teinte=(0.45, 0.78, 1)):
    """De l'eau ; `lisere` : fine lumière sur les bords, pour que la silhouette se lise toujours."""
    m = bpy.data.materials.new("eau")
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    for k, v in {"Base Color": (0.90, 0.96, 1, 1), "Roughness": 0.0, "IOR": 1.33, "Transmission Weight": 1.0}.items():
        p.inputs[k].default_value = v
    if lisere:
        n = m.node_tree
        f, q, k = n.nodes.new("ShaderNodeLayerWeight"), n.nodes.new("ShaderNodeMath"), n.nodes.new("ShaderNodeMath")
        f.inputs["Blend"].default_value = 0.30
        q.operation, k.operation, q.inputs[1].default_value, k.inputs[1].default_value = "POWER", "MULTIPLY", 3.0, lisere
        n.links.new(f.outputs["Facing"], q.inputs[0])
        n.links.new(q.outputs[0], k.inputs[0])
        n.links.new(k.outputs[0], p.inputs["Emission Strength"])
        p.inputs["Emission Color"].default_value = (*teinte, 1)
        m.cycles.emission_sampling = "NONE"
    return m


def sphere(finesse):
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=finesse, radius=1)
    b.verts.ensure_lookup_table()
    v, f = np.array([x.co for x in b.verts]), np.array([[q.index for q in x.verts] for x in b.faces])
    b.free()
    return v, f


PETITE, FACES = sphere(2)


class Eau:
    """Tout ce qui est refait à chaque image."""

    def __init__(self):
        self.mat, self.vive, self.argent, self.objets = matiere_eau(), matiere_eau(4.5, (0.55, 0.85, 1)), matiere_eau(5, (0.7, 0.9, 1)), []
        self.claire = matiere_eau(0.35)
        self.argent.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.12
        self.eclairee = bpy.data.collections.new("eau éclairée")  # les contre-jours n'éclairent que l'eau, pas le sol

    def vider(self):
        for o in self.objets:
            d = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(d)
        self.objets = []

    def maillage(self, nom, v, f, mat=None, lisse=True):
        me = bpy.data.meshes.new(nom)
        v, f = np.asarray(v, np.float32), np.asarray(f, np.int32)
        k = f.shape[1]
        me.vertices.add(len(v))
        me.vertices.foreach_set("co", v.ravel())
        me.loops.add(f.size)
        me.loops.foreach_set("vertex_index", f.ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set("loop_start", np.arange(len(f), dtype=np.int32) * k)
        me.polygons.foreach_set("use_smooth", np.full(len(f), lisse))
        me.materials.append(mat or self.mat)
        me.update(calc_edges=True)
        o = lieu.poser(nom, me)
        if nom != "flaque":
            self.eclairee.objects.link(o)
        self.objets.append(o)
        return o

    def gouttes(self, p, r, etire=None, mat=None, nom="gouttes"):
        """Une goutte par point ; `etire` : direction et longueur de l'étirement."""
        garde = r > 0.0012
        p, r = np.asarray(p)[garde], np.asarray(r)[garde]
        if not len(p):
            return None
        v = PETITE[None] * r[:, None, None]
        if etire is not None:
            e = np.asarray(etire)[garde]
            n = np.linalg.norm(e, axis=1, keepdims=True) + 1e-9
            d = e / n
            v = v + (v * d[:, None]).sum(2, keepdims=True) * d[:, None] * np.minimum(n, 2.0)[:, None]
        f = (FACES[None] + np.arange(len(p))[:, None, None] * len(PETITE)).reshape(-1, 3)
        return self.maillage(nom, (v + p[:, None]).reshape(-1, 3), f, mat)


def flaque(eau, t, mat):
    """L'eau au sol : des ondes partent de l'impact, puis des pieds du danseur."""
    n = 230
    g = np.linspace(-1, 1, n)
    g = 6.5 * np.sign(g) * np.abs(g) ** 1.7
    x, y = np.meshgrid(g, g)
    r = np.hypot(x, y) + 1e-6
    z = 0.0012 * np.sin(9 * x + 1.3 * t) * np.sin(8 * y - 1.1 * t)
    for debut, force, k in ((IMPACT, 0.030, 17), (NAISSANCE + 0.5, 0.012, 20), (LANCER, 0.014, 15)):
        a = t - debut
        if a > 0:
            front = 0.85 * a
            z += force * np.exp(-0.45 * a) * np.sin(k * (r - front)) * np.exp(-((r - front * 0.75) / (0.25 + 0.42 * a)) ** 2) / (1 + 0.7 * r)
    f = np.arange(n * n).reshape(n, n)
    f = np.stack([f[:-1, :-1], f[:-1, 1:], f[1:, 1:], f[1:, :-1]], -1).reshape(-1, 4)
    eau.maillage("flaque", np.stack([x, y, z + 0.004], -1).reshape(-1, 3), f, mat)


def couronne(eau, t, debut, taille, graine, vie=2.3):
    """La couronne d'éclaboussures, au ralenti : elle s'ouvre, perle, retombe."""
    a = (t - debut) / vie
    if not 0 < a < 1:
        return
    r = np.random.default_rng(graine)
    ph = r.uniform(0, 6.28, 5)
    na, nz = 480, 30
    th = np.arange(na) / na * math.tau
    dent = (0.5 + 0.5 * np.sin(th * 21 + 1.4 * np.sin(th * 3 + ph[0]) + ph[3])) ** 1.6
    R = taille * (0.22 + 0.85 * a**0.55)
    haut = taille * 1.05 * (4 * a * (1 - a)) ** 0.8 * (0.70 + 0.30 * dent * min(1, 3 * a) + 0.10 * np.sin(2 * th + ph[1]) + 0.06 * np.sin(5 * th + ph[2]))
    u = np.linspace(0, 1, nz)
    rayon = R * (1 + (0.12 + 0.35 * a) * u[None] ** 1.8 * (0.8 + 0.35 * dent[:, None])) + 0.004 * np.sin(th * 34)[:, None] * u
    ep = 0.018 * taille * (1 - 0.72 * u) + 0.0015
    z = haut[:, None] * u - 0.01
    P = lambda q: np.stack([q * np.cos(th)[:, None], q * np.sin(th)[:, None], z], -1)
    v = np.concatenate([P(rayon + ep), P(rayon - ep)[:, ::-1]], 1).reshape(-1, 3)
    m = 2 * nz
    i, k = np.meshgrid(np.arange(na), np.arange(m), indexing="ij")
    i2, k2 = (i + 1) % na, (k + 1) % m
    eau.maillage("couronne", v, np.stack([i * m + k, i2 * m + k, i2 * m + k2, i * m + k2], -1).reshape(-1, 4))
    # Une perle au bout de chaque dent, et des gouttes qui s'en détachent.
    pics = [k for k in range(na) if dent[k] >= max(dent[(k + d) % na] for d in range(-7, 8))]
    bout = P(rayon)[pics, -1]
    eau.gouttes(bout, taille * 0.030 * r.uniform(0.8, 1.35, len(pics)))
    n = 420
    b, e0 = r.uniform(0, 6.28, n), r.uniform(0.02, 0.45, n)
    v0 = np.stack([np.cos(b) * r.uniform(0.5, 1.5, n), np.sin(b) * r.uniform(0.5, 1.5, n), r.uniform(1.0, 3.6, n)], 1) * taille
    s = np.maximum(a - e0, 0)[:, None]
    p0 = np.stack([np.cos(b), np.sin(b), 0 * b], 1) * taille * (0.25 + 0.8 * e0[:, None] ** 0.55) + [0, 0, taille * 0.5] * e0[:, None]
    p = p0 + v0 * s + np.array([0, 0, -3.2 * taille]) * s**2
    eau.gouttes(p, np.where((s[:, 0] > 0) & (p[:, 2] > 0), taille * (0.006 + 0.026 * r.random(n) ** 3), 0), v0 * 0.25)


# --- Danseur --------------------------------------------------------------------------------------
class Danseur:
    def __init__(self, dossier, eau):
        if not (dossier / "corps.json").exists():
            subprocess.run(["node", ICI / "danseur.mjs", dossier], check=True)
        self.f, self.eau = json.loads((dossier / "corps.json").read_text()), eau
        self.faces = np.fromfile(dossier / "faces.bin", np.int32).reshape(-1, 3)
        self.n = self.f["sommets"]
        self.repos = np.fromfile(dossier / "repos.bin", np.int32).reshape(-1, 3)[CRANE] / 1e4
        self.faces = self.faces[self.faces.max(1) < CRANE.stop]  # sans le chapeau
        self.brut = np.memmap(dossier / "images.bin", np.int32, "r").reshape(self.f["images"], -1, 3)
        self.os = self.brut[:, self.n:].astype(np.float32) / 1e4
        self.nuages = bpy.data.textures.new("remous", "CLOUDS")
        self.nuages.noise_scale = 0.13

    def rang(self, t):
        return min(max((t - self.f["debut"]) * IPS, 0), self.f["images"] - 1.001)

    def articulation(self, j, t):
        k = self.rang(t)
        i, u = int(k), k % 1
        return self.os[i, j] * (1 - u) + self.os[i + 1, j] * u

    def corps(self, t):
        v = self.brut[round(self.rang(t)), : CRANE.stop].astype(np.float32) / 1e4
        monte = 1.95 * ss((t - NAISSANCE) / 2.3)
        if monte < 1.9:  # l'eau remonte : ce qui n'est pas encore né reste une surface agitée
            niveau = monte - 0.12 + 0.05 * np.sin(9 * v[:, 0] + 5 * t) + 0.04 * np.sin(11 * v[:, 1] - 4 * t)
            trop = np.maximum(v[:, 2] - niveau, 0)
            v[:, 2] -= trop * (1 - 0.06)
            serre = np.exp(-1.2 * trop)[:, None]
            v[:, :2] = v[:, :2] * (0.55 + 0.45 * serre)
        return v

    def tete(self, t):
        """Rotation et déplacement de la tête depuis le repos."""
        a, b = self.repos, self.brut[round(self.rang(t)), CRANE].astype(np.float64) / 1e4
        u, _, v = np.linalg.svd((a - a.mean(0)).T @ (b - b.mean(0)))
        q = v.T @ np.diag([1, 1, np.sign(np.linalg.det(v.T @ u.T))]) @ u.T
        return q, b.mean(0) - q @ a.mean(0)

    def cheveux(self, t):
        """Des mèches d'eau coiffées en arrière, qui suivent la tête avec un peu de retard."""
        pousse = ss((t - NAISSANCE - 1.5) / 1.0)
        if pousse <= 0:
            return
        h, (q, d), (q0, d0) = np.random.default_rng(12), self.tete(t), self.tete(t - 0.12)
        p, r = [], []
        for k in range(120):
            a = h.uniform(-1.25, 1.25)  # de l'oreille gauche à l'oreille droite
            f0 = h.uniform(0.92, 2.5) + 0.25 * a * a  # du front à la nuque
            long, gros, vague, haut = h.uniform(0.85, 1.45), h.uniform(0.0095, 0.0140), h.uniform(0, 6.28), h.uniform(0.7, 1.25)
            front = math.exp(-((f0 - 1.0) / 0.45) ** 2)
            for u in np.linspace(0, 1, 26):
                f = f0 + long * u * pousse
                c = a + 0.10 * math.sin(5 * u + vague) * u
                leve = 1.0 + haut * (0.17 + 0.34 * front) * math.sin(min(1.0, 1.5 * u) * math.pi / 2) + 0.05 * u * math.sin(2.2 * t + vague)
                m = np.array([0, 0.028, 1.655]) + np.array([0.090 * math.sin(c), -0.106 * math.cos(c) * math.cos(f), 0.106 * math.cos(c) * math.sin(f)]) * leve
                p.append((q @ m + d) * (1 - 0.6 * u * u) + (q0 @ m + d0) * 0.6 * u * u)
                r.append(gros * (1 - 0.72 * u**1.6) * (0.4 + 0.6 * pousse))
        o = self.eau.gouttes(np.array(p), np.array(r), mat=self.eau.argent, nom="cheveux")
        x = o.modifiers.new("fusion", "REMESH")
        x.mode, x.voxel_size, x.use_smooth_shade = "VOXEL", 0.0042, True
        x = o.modifiers.new("lisse", "SMOOTH")
        x.factor, x.iterations = 0.5, 5

    def souder(self, o, autre):
        self.eau.objets.remove(autre)
        bpy.ops.object.select_all(action="DESELECT")
        autre.select_set(True)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.join()

    def poser(self, t):
        if t <= NAISSANCE:
            return
        o = self.eau.maillage("corps", self.corps(t), self.faces, self.eau.vive)
        self.cheveux(t)
        # Un pli d'eau entre les cuisses : la silhouette est celle d'un homme habillé, pas d'un corps nu.
        pli = PETITE * (0.17, 0.20, 0.075) + [0, -0.13, min(0.765, 1.95 * ss((t - NAISSANCE) / 2.3) - 0.15)]
        self.souder(o, self.eau.maillage("pli", pli, FACES, self.eau.vive))
        x = o.modifiers.new("fusion", "REMESH")
        x.mode, x.voxel_size, x.use_smooth_shade = "VOXEL", 0.0095, True
        x = o.modifiers.new("lisse", "SMOOTH")
        x.factor, x.iterations = 0.5, 22
        x = o.modifiers.new("remous", "DISPLACE")
        x.texture, x.strength, x.mid_level, x.texture_coords, x.texture_coords_object = self.nuages, 0.010, 0.5, "OBJECT", self.repere
        self.repere.location = (0.05 * math.sin(t), 0.1 * t, 0.12 * t)  # l'énergie monte le long du corps, rien ne coule

    def semis(self, t):
        """Chaque geste lance de l'eau : elle suit l'élan de la main, puis s'élève. Rien ne retombe."""
        h, p, r, e = np.random.default_rng(2), [], [], []
        for a in np.arange(DANSE, DUREE, 1 / 60):
            for j in MAINS:
                bruit, taille, vie = h.normal(0, 1, (2, 3)), h.random(2), h.uniform(0.7, 1.9, 2)
                age = t - a
                if not 0 < age < 1.9:
                    continue
                q, w = self.articulation(j, a), (self.articulation(j, a + 0.04) - self.articulation(j, a - 0.04)) / 0.08
                vif = min(1.0, float(np.linalg.norm(w)) / 1.2)
                lent = (1 - math.exp(-2.2 * age)) / 2.2
                for k in range(2):
                    v = w * 0.45 + bruit[k] * 0.10
                    p.append(q + v * lent + [0, 0, 0.16 * age * age + 0.05 * age] + bruit[k] * 0.014)
                    r.append((0.0035 + 0.0165 * taille[k] ** 3) * vif * min(1, 8 * age) * max(0, 1 - age / vie[k]) ** 0.7)
                    e.append(v * math.exp(-2.2 * age) * 1.6)
        if p:
            self.eau.gouttes(np.array(p), np.array(r), np.array(e), mat=self.eau.claire)

    def lancer(self, t, encres):
        """Il lève les bras : deux grands jets d'eau jaillissent de ses mains et dessinent le logo au-dessus de lui."""
        n, veine = 3600, 2000  # les premières gouttes forment la veine du jet, soudées en nappes
        h = np.random.default_rng(3)
        depart = np.sort(h.uniform(0, 1.05, n))
        a = t - LANCER - depart
        if a[0] <= 0:
            return
        dans = h.permutation(n) < veine
        main = h.integers(0, 2, n)
        k = np.clip(((LANCER + depart - self.f["debut"]) * IPS).astype(int), 0, self.f["images"] - 1)
        p0 = self.os[k, np.array(MAINS)[main]]
        cote = np.where(p0[:, 0] > 0, 1, -1)
        # La veine : quatre cordes d'eau lisses par main, qui s'enroulent et s'ouvrent en montant ; les gouttes s'écartent.
        corde = h.integers(0, 4, n)
        tour = 4.2 * depart + corde * math.pi / 2 + main
        ouvre = 0.38 + 0.12 * corde / 3
        v0 = np.where(dans[:, None], np.stack([cote * 0.22 + ouvre * np.cos(tour), ouvre * np.sin(tour), 3.3 + 0.28 * corde + 0.25 * np.sin(9 * depart + corde)], 1) + h.normal(0, 0.035, (n, 3)),
                      np.stack([cote * h.uniform(-0.5, 0.9, n), h.normal(0, 0.45, n), h.uniform(1.6, 4.6, n)], 1))
        age = np.maximum(a, 0)[:, None]
        p = p0 + v0 * (1 - np.exp(-1.7 * age)) / 1.7
        but, encre = LOGO_POINTS[:, :2], LOGO_POINTS[:, 2].astype(int)
        j = h.permutation(n) % len(but)
        cible = np.stack([but[j, 0] * LOGO_LARGEUR, 0 * j, LOGO_Z + but[j, 1] * LOGO_LARGEUR], 1)
        u = np.clip((t - LANCER - 1.45 - h.uniform(0, 0.55, n)) / 1.35, 0, 1)
        u = (u**3 * (u * (6 * u - 15) + 10))[:, None]
        q, tour = p - [0, 0, LOGO_Z], 2.2 * u[:, 0]
        q = np.stack([q[:, 0] * np.cos(tour) - q[:, 2] * np.sin(tour), q[:, 1], q[:, 0] * np.sin(tour) + q[:, 2] * np.cos(tour)], 1) + [0, 0, LOGO_Z]
        q = q * (1 - u) + cible * u
        gros = np.where(dans, 0.040 + 0.010 * np.sin(17 * depart + corde), 0.005 + 0.024 * h.random(n) ** 3) * np.exp(-0.35 * age[:, 0])
        taille = (gros * (1 - u[:, 0]) + 0.0070 * u[:, 0]) * np.clip(a * 10, 0, 1)
        e, loin = v0 * np.exp(-1.7 * age) * 0.5 * (1 - u), u[:, 0] < 0.55
        s = dans & loin & (taille > 0.0012)
        if s.any():
            o = self.eau.gouttes(q[s], taille[s], e[s], mat=self.eau.claire, nom="jets")
            x = o.modifiers.new("fusion", "REMESH")
            x.mode, x.voxel_size, x.use_smooth_shade = "VOXEL", 0.0085, True
            x = o.modifiers.new("lisse", "SMOOTH")
            x.factor, x.iterations = 0.5, 6
        s = ~dans & loin
        self.eau.gouttes(q[s], taille[s], e[s], mat=self.eau.claire)
        for i, m in enumerate(encres):
            s = (encre[j] == i) & ~loin
            self.eau.gouttes(q[s], taille[s], mat=m)


def chaise(assise, mat):
    """La chaise n'est qu'un trait de néon."""
    t, h = lieu.Tas(), assise - 0.085
    e = 0.0085
    for x in (-1, 1):
        t.tube([(x * 0.21, 0.22, h), (x * 0.23, 0.0, h), (x * 0.215, -0.17, h), (x * 0.245, -0.24, 0)], e, mat, 10)
    t.tube([(-0.245, 0.29, 0), (-0.21, 0.22, h), (-0.215, 0.27, h + 0.32), (-0.16, 0.30, h + 0.46), (0, 0.31, h + 0.49), (0.16, 0.30, h + 0.46), (0.215, 0.27, h + 0.32), (0.21, 0.22, h), (0.245, 0.29, 0)], e, mat, 10)
    return t.objet("chaise", True)


def fontaines(eau, t, mats):
    """Au fond, des jets d'eau dansent avec la musique et renvoient les couleurs de la ville."""
    r = np.random.default_rng(8)
    nz, nc = 110, 6
    c = np.arange(nc) / nc * math.tau
    f = np.array([(i * nc + k, i * nc + (k + 1) % nc, (i + 1) * nc + (k + 1) % nc, (i + 1) * nc + k) for i in range(nz - 1) for k in range(nc)])
    eclat = 0.75 + 0.25 * ss((t - IMPACT) / 2) + 0.35 * ss((t - LANCER) / 0.8)
    groupes = [([], []) for _ in mats]
    for n, a in enumerate(np.linspace(-1.25, 1.25, 15)):
        x0, y0 = 8.2 * math.sin(a), 8.2 * math.cos(a)
        haut = (1.35 + 0.35 * math.cos(3 * a)) * eclat * (1 + 0.16 * math.sin(math.tau * (t - DANSE) / (3 * TEMPO) + 0.9 * n))
        v, k = groupes[n % len(mats)]
        for brin in range(18):  # chaque jet : des brins fins qui montent et s'ouvrent en gerbe
            u, ph = np.linspace(0, r.uniform(0.5, 0.68), nz), r.uniform(0, 6.28, 3)
            b = brin * 2.4 + 0.4 * n
            portee = haut * (0.015 + 0.075 * r.random())
            z = haut * (0.35 + 0.65 * r.random()) * 4 * u * (1 - u)
            ax = x0 + math.cos(b) * portee * 2 * u + 0.02 * np.sin(14 * u - 9 * t + ph[0])
            ay = y0 + math.sin(b) * portee * 2 * u + 0.02 * np.sin(12 * u - 9 * t + ph[1])
            e = 0.010 * (1 + 0.98 * np.clip(6 * u - 0.6, 0, 1) * np.sin(150 * u - 38 * t + ph[2]))  # la veine se découpe en perles
            e *= np.clip((u[-1] - u) * 9, 0, 1) ** 0.6  # et s'efface à la crête : l'eau monte, elle ne dégouline pas
            p = np.stack([ax[:, None] + e[:, None] * np.cos(c), ay[:, None] + e[:, None] * np.sin(c), np.repeat(z[:, None], nc, 1)], -1).reshape(-1, 3)
            k.append(f + len(v) * nz * nc)
            v.append(p)
    for (v, k), m in zip(groupes, mats):
        eau.maillage("fontaines", np.concatenate(v), np.concatenate(k), m)


def reglages(hauteur, echantillons):
    s, c = bpy.context.scene, bpy.context.scene.cycles
    s.render.engine = "CYCLES"
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = hauteur * 9 // 16, hauteur, 100
    s.render.use_persistent_data = True
    c.device, c.samples, c.use_adaptive_sampling = "CPU", echantillons, False
    c.use_denoising, c.denoiser, c.denoising_input_passes = True, "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 9, 1, 3, 9
    c.sample_clamp_indirect, c.blur_glossy = 5, 0.2
    c.caustics_reflective = c.caustics_refractive = False
    s.render.image_settings.media_type = "IMAGE"
    s.render.image_settings.file_format, s.render.image_settings.color_depth = "OPEN_EXR", "16"


def main():
    a = argparse.ArgumentParser()
    a.add_argument("dossier", type=Path)
    a.add_argument("--images", help="instants en secondes, pour contrôler")
    a.add_argument("--hauteur", type=int, default=1024)
    a.add_argument("--echantillons", type=int, default=16)
    a.add_argument("--part", default="0/1", help="numéro/nombre : partager le calcul")
    o = a.parse_args()
    calques = o.dossier / "calques"
    calques.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    lieu.ciel()
    lieu.sol()
    lieu.ville()
    lieu.guirlandes()
    lieu.stand(5.4, 9.6, -0.5, "Crêpes", lieu.CYAN, 1)
    lieu.stand(-5.4, 9.8, 0.5, "Limonade", lieu.OR, 2)
    reglages(o.hauteur, o.echantillons)
    eau = Eau()
    danseur = Danseur(o.dossier / "corps", eau)
    danseur.repere = lieu.poser("repère", None)
    miroir = lieu.matiere("flaque", (0.004, 0.005, 0.012), 0.03)
    encres = [matiere_eau(9, (0.10, 0.26, 1)), matiere_eau(8, (1, 0.05, 0.08))]  # l'eau du logo, aux couleurs de la marque
    jets = [matiere_eau(2.2, c) for c in ((0.22, 0.68, 1), (1, 0.32, 0.62), (0.55, 0.40, 1))]
    neon = lieu.matiere("néon", (0.02, 0.02, 0.03), 0.3, lueur=(0.05, 0.55, 1), force=1)
    siege = chaise(danseur.f["assise"], neon)
    # Contre-jours : deux hautes lames de lumière, bleue et rose, dessinent les bords de l'eau.
    lames = []
    for x, c, w in ((-2.3, (0.07, 0.42, 1), 420), (2.3, (1, 0.05, 0.32), 380)):
        l = lieu.lampe("lame", (x, 2.4, 1.5), (0, 0, 1.0), c, w, 0.35)
        l.data.shape, l.data.size_y = "RECTANGLE", 3.0
        lames.append(l)
    hautes = [lieu.lampe("lame haute", (x, 1.8, 3.3), (0, 0, 3.0), c, 1, 0.5) for x, c in ((-2.4, (0.05, 0.45, 1)), (2.4, (1, 0.06, 0.38)), (0.3, (1, 0.50, 0.12)))]  # pour les jets d'eau
    haut = lieu.lampe("haut", (0, 1.6, 4.4), (0, 0, 0.9), (0.75, 0.87, 1), 230, 0.9)
    for l in (*lames, *hautes, haut):
        l.light_linking.receiver_collection = eau.eclairee
    suite = [lieu.lampe("suite bleue", (0, 0, 0), (0, 0, 1), (0.25, 0.6, 1), 130, 0.8), lieu.lampe("suite rose", (0, 0, 0), (0, 0, 1), (1, 0.08, 0.4), 90, 0.6)]
    cam = bpy.data.cameras.new("caméra")
    vue = lieu.poser("caméra", cam)
    bpy.context.scene.camera = vue
    cam.sensor_fit, cam.dof.use_dof, cam.clip_start, cam.clip_end = "VERTICAL", True, 0.02, 300
    grosse, faces = sphere(6)
    pluie = np.random.default_rng(4)
    pp = np.stack([pluie.uniform(-3, 3, 900), pluie.uniform(-1.6, 7, 900), pluie.uniform(-4, 4, 900)], 1)
    pr = 0.004 + 0.022 * pluie.random(900) ** 2

    def preparer(t):
        eau.vider()
        flaque(eau, t, miroir)
        fontaines(eau, t, jets)
        z = hauteur_goutte(t)
        if t < IMPACT:
            v = grosse.copy()
            chute = ss((t - CHUTE) / 1.5)
            for k, (axe, w) in enumerate(((0, 2.1), (1, 2.7), (2, 1.7))):  # elle tremble comme une vraie goutte
                v += 0.030 * np.sin(2.6 * grosse[:, [(axe + 1) % 3]] + w * t + k) * grosse
            v[:, 2] *= 1 + 0.16 * chute
            v[:, :2] *= (1 - (0.05 + 0.16 * chute) * grosse[:, 2:3])
            eau.maillage("goutte", v * (0.44 - 0.20 * chute) + [0, 0, z], faces)
            q = pp.copy()
            q[:, 2] = (q[:, 2] + (0.32 if t < CHUTE else 0.32 + 1.5 * chute) * t + 4) % 8 - 4
            loin = np.hypot(q[:, 0], q[:, 2]) > 0.62
            q[:, 2] += z
            for k, m in enumerate(jets):  # une pluie fine, qui prend les couleurs des néons
                eau.gouttes(q[k::3], np.where(loin & (q[:, 2] > 0.05), pr, 0)[k::3], np.tile([0, 0, 1.6 + 0.4 * chute], (len(q[k::3]), 1)), m)
            suite[0].location, suite[1].location = (-2.0, 1.4, z + 2.0), (2.2, 1.0, z - 0.4)
            for l in suite:
                l.rotation_euler = (Vector((0, 0, z)) - l.location).to_track_quat("-Z", "Y").to_euler()
        couronne(eau, t, IMPACT, 0.62, 1)
        couronne(eau, t, NAISSANCE + 0.7, 0.85, 2, 2.6)
        danseur.poser(t)
        couronne(eau, t, LANCER, 0.95, 5, 2.1)
        danseur.semis(t)
        danseur.lancer(t, encres)
        for l in suite:
            l.hide_render = t > IMPACT
        s = ss((t - IMPACT + 0.05) / 0.5)
        fin = 1 + 0.35 * ss((t - LANCER) / 0.8)  # la fin est le moment le plus lumineux
        for l, w in zip((*lames, haut), (420, 380, 230)):
            l.data.energy = w * s * fin
            l.hide_render = s <= 0
        for l in hautes:
            l.data.energy = 520 * ss((t - LANCER) / 0.3)
            l.hide_render = t <= LANCER
        # Le néon s'allume en hésitant, puis respire avec la musique.
        a = t - 9.7
        allume = 0 if a < 0 else (1 if a > 0.7 else float(math.sin(a * 47) > 0.1) * 0.8)
        neon.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 4.0 * allume * (0.88 + 0.12 * math.cos(math.tau * (t - DANSE) / TEMPO)) * fin
        siege.hide_render = a < 0
        ou, vers, champ, ouverture = camera(t)
        vue.location = ou
        axe = Vector(vers) - Vector(ou)
        vue.rotation_euler = axe.to_track_quat("-Z", "Y").to_euler()
        cam.angle = math.radians(champ)
        cam.dof.focus_distance = axe.length - (0.25 if t < IMPACT else 0.05)
        cam.dof.aperture_fstop = ouverture
        # Où tombe le logo à l'image : finition.py y pose le vrai.
        bpy.context.view_layer.update()
        q = [world_to_camera_view(bpy.context.scene, vue, Vector((x, 0, LOGO_Z))) for x in (-LOGO_LARGEUR / 2, LOGO_LARGEUR / 2)]
        g = [world_to_camera_view(bpy.context.scene, vue, Vector((x, 0, z))) for x in (0, 0.5)]
        return dict(goutte=[g[0].x, 1 - g[0].y, abs(g[1].x - g[0].x)] if t < IMPACT else None, logo=[(q[0].x + q[1].x) / 2, 1 - q[0].y, q[1].x - q[0].x])

    if o.images:
        liste = [round(float(x) * IPS) for x in o.images.split(",")]
    else:
        k, n = map(int, o.part.split("/"))
        liste = range(k, DUREE * IPS, n)
    for i in liste:
        f = calques / f"{i:04d}.exr"
        if f.exists() and not o.images:
            continue
        debut = time.time()
        (calques / f"{i:04d}.json").write_text(json.dumps(preparer(i / IPS)))
        pret = time.time()
        bpy.context.scene.render.filepath = str(calques / f"en-cours-{i:04d}.exr")
        bpy.ops.render.render(write_still=True)
        (calques / f"en-cours-{i:04d}.exr").replace(f)
        print(f"image {i} : {pret - debut:.1f} + {time.time() - pret:.1f} s", flush=True)


if __name__ == "__main__":
    main()
