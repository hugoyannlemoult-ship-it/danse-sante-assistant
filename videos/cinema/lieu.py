"""Construit le lieu dans Blender : une rue de ville moderne, la nuit, et un grand anneau de néon.

Unités : mètres ; x vers la droite, y vers le fond, z vers le haut. Le milieu de la place est (0, 0),
la caméra se tient du côté des y négatifs. Tout est fabriqué ici, sans aucun modèle ni image extérieurs.
"""
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter

POLICE = Path(__file__).resolve().parents[1] / "styles" / "polices" / "Quicksand.ttf"
CYAN, ROSE, OR, VERT, VIOLET = (0.02, 0.75, 1), (1, 0.03, 0.42), (1, 0.52, 0.14), (0.1, 1, 0.35), (0.32, 0.1, 1)
AMPOULES = [OR, OR, CYAN, ROSE, OR, VERT]


# --- Matières ---------------------------------------------------------------------------------
def matiere(nom, couleur=(0.5, 0.5, 0.5), rugosite=0.6, metal=0.0, lueur=None, force=1.0, eclaire=True):
    """`eclaire` à False : la matière brille à l'image et dans les reflets, sans servir de lampe (moins de bruit)."""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*couleur, 1)
    p.inputs["Roughness"].default_value = rugosite
    p.inputs["Metallic"].default_value = metal
    if lueur:
        p.inputs["Emission Color"].default_value = (*lueur, 1)
        p.inputs["Emission Strength"].default_value = force
    if not eclaire:
        m.cycles.emission_sampling = "NONE"
    return m


def image(nom, pixels):
    """Image Blender à partir d'un tableau PIL ou numpy (haut en premier)."""
    a = np.asarray(pixels, np.float32) / 255
    h, l = a.shape[:2]
    im = bpy.data.images.new(nom, l, h)
    rgba = np.ones((h, l, 4), np.float32)
    rgba[..., :3] = a[::-1, :, :3]
    im.pixels.foreach_set(rgba.ravel())
    im.pack()
    return im


def matiere_image(nom, im, force, couleur=(0.05, 0.06, 0.1), rugosite=0.25):
    m = matiere(nom, couleur, rugosite, lueur=(1, 1, 1), force=force, eclaire=False)
    n = m.node_tree
    t = n.nodes.new("ShaderNodeTexImage")
    t.image = im
    n.links.new(t.outputs["Color"], n.nodes["Principled BSDF"].inputs["Emission Color"])
    return m


# --- Formes -----------------------------------------------------------------------------------
class Tas:
    """Beaucoup de petites formes réunies en un seul objet."""

    def __init__(self):
        self.v, self.f, self.uv, self.m, self.mats = [], [], [], [], []

    def ajouter(self, v, f, mat, uv=None):
        b = len(self.v)
        if mat not in self.mats:
            self.mats.append(mat)
        k = self.mats.index(mat)
        self.v += [tuple(p) for p in v]
        for i, face in enumerate(f):
            self.f.append([b + j for j in face])
            self.uv += uv[i] if uv else [(0, 0)] * len(face)
            self.m.append(k)
        return self

    def boite(self, x0, x1, y0, y1, z0, z1, mat, m=None):
        v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        f = [(0, 4, 5, 1), (4, 6, 7, 5), (6, 2, 3, 7), (2, 0, 1, 3), (1, 5, 7, 3), (0, 2, 6, 4)]
        L, P = x1 - x0, y1 - y0
        uv = [[(0, z0), (c, z0), (c, z1), (0, z1)] for c in (L, P, L, P)] + [[(0, 0)] * 4] * 2
        if m:
            v = [m @ Vector(p) for p in v]
        return self.ajouter(v, f, mat, uv)

    def tube(self, points, rayon, mat, cotes=6, ferme=False):
        pts = [Vector(p) for p in points]
        n, v, f = len(pts), [], []
        for i, p in enumerate(pts):
            a = pts[i - 1] if i or ferme else p
            b = pts[(i + 1) % n] if i < n - 1 or ferme else p
            q = (b - a).to_track_quat("Z", "Y")
            v += [p + q @ Vector((rayon * math.cos(k / cotes * math.tau), rayon * math.sin(k / cotes * math.tau), 0)) for k in range(cotes)]
        for i in range(n if ferme else n - 1):
            for k in range(cotes):
                j = (i + 1) % n
                f.append((i * cotes + k, i * cotes + (k + 1) % cotes, j * cotes + (k + 1) % cotes, j * cotes + k))
        return self.ajouter(v, f, mat)

    def boule(self, c, r, mat, etire=(1, 1, 1), n=8):
        v, f = [], []
        for i in range(n // 2 + 1):
            a = math.pi * i / (n // 2)
            v += [(c[0] + r * etire[0] * math.sin(a) * math.cos(b / n * math.tau), c[1] + r * etire[1] * math.sin(a) * math.sin(b / n * math.tau), c[2] + r * etire[2] * math.cos(a)) for b in range(n)]
        for i in range(n // 2):
            f += [(i * n + b, (i + 1) * n + b, (i + 1) * n + (b + 1) % n, i * n + (b + 1) % n) for b in range(n)]
        return self.ajouter(v, f, mat)

    def objet(self, nom, lisse=False):
        me = bpy.data.meshes.new(nom)
        me.from_pydata(self.v, [], self.f)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.m)
        me.polygons.foreach_set("use_smooth", [lisse] * len(self.f))
        me.uv_layers.new().uv.foreach_set("vector", np.asarray(self.uv, np.float32).ravel())
        me.update()
        return poser(nom, me)


def poser(nom, donnees):
    o = bpy.data.objects.new(nom, donnees)
    bpy.context.scene.collection.objects.link(o)
    return o


def lampe(nom, ou, vers, couleur, puissance, taille=1.0, forme="AREA", angle=None):
    d = bpy.data.lights.new(nom, forme)
    d.color, d.energy = couleur, puissance
    if forme == "AREA":
        d.size = taille
    elif forme == "SPOT":
        d.spot_size, d.spot_blend, d.shadow_soft_size = angle, 0.5, taille
    else:
        d.shadow_soft_size = taille
    o = poser(nom, d)
    o.location = ou
    o.rotation_euler = (Vector(vers) - Vector(ou)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o


def neon(texte, taille, ou, couleur, force=14, trait=0.026, rotation=0.0):
    """Un mot en tube de néon. `trait` : épaisseur du tube, pour une lettre d'un mètre."""
    c = bpy.data.curves.new(texte, "FONT")
    c.body, c.size, c.align_x, c.align_y = texte, taille, "CENTER", "CENTER"
    c.font = bpy.data.fonts.load(str(POLICE), check_existing=True)
    c.fill_mode, c.bevel_depth, c.bevel_resolution, c.resolution_u = "NONE", trait * taille, 1, 6
    c.materials.append(matiere(f"neon {texte}", (0.05, 0.05, 0.07), 0.3, lueur=couleur, force=force, eclaire=False))
    o = poser(f"neon {texte}", c)
    o.location, o.rotation_euler = ou, (math.pi / 2, 0, rotation)
    return o


# --- Images peintes par code ------------------------------------------------------------------
def fenetres(graine, chaud, allumees):
    """16 fenêtres sur 20 étages : rideaux, plafonniers, meubles, vitres éteintes qui reflètent la nuit."""
    r = np.random.default_rng(graine)
    l, h = 64, 80
    im = Image.new("RGB", (16 * l, 20 * h), (3, 4, 9))
    d = ImageDraw.Draw(im)
    tons = [(255, 190, 105), (255, 214, 150), (255, 160, 80)] if chaud else [(150, 205, 255), (205, 225, 255), (255, 214, 160)]
    for e in range(20):
        bureau = r.random() < (0.12 if chaud else 0.35)  # un étage entier allumé
        for f in range(16):
            x, y = f * l + 6, e * h + 14
            boite = (x, y, x + l - 12, y + h - 26)
            if not bureau and r.random() > allumees:
                d.rectangle(boite, fill=(5, 8, 18))
                continue
            k = r.uniform(0.35, 1)
            t = np.array(tons[r.integers(3)]) * k
            for i in range(h - 26):  # plus clair près du plafond
                d.line((x, y + i, x + l - 12, y + i), fill=tuple(int(c * (1.05 - 0.6 * i / (h - 26))) for c in t))
            if r.random() < 0.35:
                d.rectangle((x, y, x + int(r.integers(8, 24)), y + h - 26), fill=tuple(int(c * 0.35) for c in t))
            if r.random() < 0.4:
                a = x + int(r.integers(8, 34))
                d.rectangle((a, y + h - 26 - int(r.integers(10, 26)), a + 12, y + h - 26), fill=tuple(int(c * 0.18) for c in t))
            d.line((x + (l - 12) // 2, y, x + (l - 12) // 2, y + h - 26), fill=(4, 5, 10), width=3)
    return im


def vitrine(graine, ton):
    """Une boutique vue de la rue : lampes suspendues, étagères, plantes, comptoir."""
    r = np.random.default_rng(graine)
    l, h = 1024, 448
    y, x = np.mgrid[0:h, 0:l]
    fond = np.clip(1.1 - y / h * 0.75, 0, 1)[..., None] * np.array(ton) * (0.75 + 0.25 * np.sin(x / l * math.pi))[..., None]
    im = Image.fromarray(np.clip(fond, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    sombre = tuple(int(c * 0.16) for c in ton)
    for s in range(4):
        x0 = 40 + s * 250
        for e in range(3):
            yy = 170 + e * 70
            d.rectangle((x0, yy, x0 + 190, yy + 6), fill=sombre)
            xx = x0 + 6
            while xx < x0 + 175:
                w, hh = int(r.integers(10, 24)), int(r.integers(18, 50))
                d.rounded_rectangle((xx, yy - hh, xx + w, yy), 5, fill=tuple(int(c) for c in np.array(ton) * r.uniform(0.2, 0.9) * r.uniform(0.5, 1, 3)))
                xx += w + int(r.integers(3, 12))
    d.rectangle((0, 385, l, h), fill=sombre)
    im = im.filter(ImageFilter.GaussianBlur(1.6))
    d = ImageDraw.Draw(im)
    for s in range(7):
        cx = 80 + s * 145
        d.line((cx, 0, cx, 62), fill=(10, 8, 8), width=3)
        d.ellipse((cx - 22, 55, cx + 22, 92), fill=(255, 240, 205))
    for s in range(1, 4):
        d.rectangle((s * 256 - 5, 0, s * 256 + 5, h), fill=(6, 7, 12))
    return im


# --- Éléments de la place ---------------------------------------------------------------------
def sol():
    """Un bitume mouillé, presque un miroir : il double l'anneau, les néons et les danseurs."""
    m = matiere("bitume", (0.010, 0.011, 0.020), 0.2)
    n, p = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    N, lier = n.nodes.new, n.links.new
    pos = N("ShaderNodeTexCoord").outputs["Object"]

    def bruit(echelle, detail):
        b = N("ShaderNodeTexNoise")
        b.inputs["Scale"].default_value, b.inputs["Detail"].default_value = echelle, detail
        lier(pos, b.inputs["Vector"])
        return b.outputs[0]

    def rampe(entree, a, b, ca, cb):
        r = N("ShaderNodeValToRGB")
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = a, b
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (ca, ca, ca, 1), (cb, cb, cb, 1)
        lier(entree, r.inputs[0])
        return r.outputs[0]
    eau = rampe(bruit(0.42, 4), 0.40, 0.58, 0, 1)  # 1 dans les flaques, 0 sur le bitume seulement humide
    lier(rampe(eau, 0, 1, 0.30, 0.035), p.inputs["Roughness"])
    relief = N("ShaderNodeBump")
    relief.inputs["Distance"].default_value = 0.01
    lier(rampe(eau, 0, 1, 0.42, 0.012), relief.inputs["Strength"])
    lier(bruit(38, 5), relief.inputs["Height"])
    lier(relief.outputs[0], p.inputs["Normal"])
    Tas().ajouter([(-60, -20, 0), (60, -20, 0), (60, 120, 0), (-60, 120, 0)], [(0, 1, 2, 3)], m).objet("sol")


def ville():
    facades = []
    for i, (chaud, part, force) in enumerate([(True, 0.45, 1.5), (False, 0.35, 1.3), (True, 0.3, 1.2), (False, 0.55, 1.4)]):
        m = matiere_image(f"façade {i}", image(f"fenêtres {i}", fenetres(i, chaud, part)), force)
        n = m.node_tree
        c, e = n.nodes.new("ShaderNodeUVMap"), n.nodes.new("ShaderNodeVectorMath")
        e.operation = "DIVIDE"
        e.inputs[1].default_value = (16 * 1.7, 20 * 3.1, 1)
        n.links.new(c.outputs[0], e.inputs[0])
        n.links.new(e.outputs[0], next(x for x in n.nodes if x.type == "TEX_IMAGE").inputs[0])
        facades.append(m)
    beton, metal = matiere("béton", (0.07, 0.08, 0.13), 0.7), matiere("métal", (0.05, 0.055, 0.08), 0.35, 0.8)
    tubes = [matiere(f"tube {i}", lueur=c, force=11, eclaire=False) for i, c in enumerate((CYAN, ROSE, VIOLET, OR))]
    tas = Tas()

    def immeuble(x0, x1, y0, y1, h, k, tube=None, socle=4.2):
        tas.boite(x0, x1, y0, y1, socle, h, facades[k])
        tas.boite(x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, socle - 0.35, socle, beton)
        tas.boite(x0 - 0.12, x1 + 0.12, y0 - 0.12, y1 + 0.12, h, h + 0.5, beton)
        tas.boite(x0 + 0.8, x0 + 2.2, y0 + 1, y0 + 3, h, h + 1.6, metal)
        # Poteaux de façade : le relief accroche la lumière.
        cx = x1 if x1 < 0 else x0
        for y in np.arange(y0, y1 + 0.1, 3.4):
            tas.boite(cx - 0.12, cx + 0.12, y - 0.09, y + 0.09, socle, h, metal)
        for x in np.arange(x0, x1 + 0.1, 3.4):
            tas.boite(x - 0.09, x + 0.09, y0 - 0.12, y0 + 0.05, socle, h, metal)
        if tube is not None:
            for x in ((x1, x0) if x1 < 0 else (x0, x1)):
                tas.tube([(x, y0 - 0.2, socle + 0.3), (x, y0 - 0.2, h + 0.4)], 0.055, tubes[tube])
            tas.tube([(x0, y0 - 0.2, h + 0.4), (x1, y0 - 0.2, h + 0.4)], 0.055, tubes[tube])
    # Deux rangées de part et d'autre, puis des tours au fond.
    immeuble(-19, -9.2, -2, 9, 15.5, 0)
    immeuble(-21, -9.8, 10, 19, 22, 1)
    immeuble(-24, -8.6, 20, 32, 31, 3, 2)
    immeuble(9.2, 19, -3, 7.5, 18.5, 2)
    immeuble(9.8, 21, 8.5, 18, 14, 0, 1)
    immeuble(8.8, 24, 19, 31, 27, 1)
    for x0, x1, y0, h, k, t in [(-7.6, -2.2, 46, 13.5, 2, None), (3.4, 9.4, 42, 11, 3, None), (-19, -8.6, 54, 25, 1, None), (12.5, 20, 52, 29, 0, 2),
                                (-3.4, 2.4, 74, 17, 3, None), (-34, -22, 40, 38, 0, None), (24, 36, 38, 34, 1, None)]:
        immeuble(x0, x1, y0, y0 + 9, h, k, t)
        tas.tube([((x0 + x1) / 2, y0 + 3, h), ((x0 + x1) / 2, y0 + 3, h + 7)], 0.08, metal)
    # Boutiques au pied des immeubles.
    tons = [(255, 178, 95), (255, 205, 140), (255, 150, 110), (190, 215, 255)]
    boutiques = [matiere_image(f"boutique {i}", image(f"vitrine {i}", vitrine(i, t)), 2.6) for i, t in enumerate(tons)]
    for cote, x, plages in ((-1, -9.2, [(-2, 3.4, 0), (3.8, 9, 2)]), (-1, -9.8, [(10.3, 18.7, 1)]), (1, 9.2, [(-3, 2, 1), (2.4, 7.4, 3)]), (1, 9.8, [(8.8, 17.6, 0)])):
        for y0, y1, k in plages:
            tas.ajouter([(x, y0, 0.5), (x, y1, 0.5), (x, y1, 3.4), (x, y0, 3.4)], [(0, 1, 2, 3)], boutiques[k], [[(0, 0), (1, 0), (1, 1), (0, 1)]])
            tas.boite(x - 0.3, x + 0.3, y0, y1, 0, 0.5, beton)
            tas.boite(min(x, x - cote * 1.1), max(x, x - cote * 1.1), y0, y1, 3.4, 3.52, metal)
        tas.boite(min(x, x + cote * 9), max(x, x + cote * 9), plages[0][0], plages[-1][1], 3.6, 4, beton)
    tas.objet("ville")
    neon("CAFÉ", 1.5, (-9.0, 1.2, 5.4), OR, rotation=math.pi / 2)
    neon("MUSIQUE", 1.25, (-9.0, 6.8, 7.2), CYAN, rotation=math.pi / 2)
    neon("SALSA", 1.5, (9.0, 1.0, 6.2), ROSE, rotation=-math.pi / 2)
    neon("BISTROT", 1.2, (9.0, 5.6, 5.0), VERT, rotation=-math.pi / 2)


def guirlandes():
    """Des guirlandes tendues au-dessus de la place, dans tous les sens, entre des mâts et les façades."""
    tas, fil, bois = Tas(), matiere("fil", (0.01, 0.01, 0.015), 0.6), matiere("mât", (0.03, 0.03, 0.05), 0.4, 0.6)
    mats = [matiere(f"ampoule {i}", lueur=c, force=26, eclaire=False) for i, c in enumerate(AMPOULES)]
    m_ = [(-6.2, -1.5), (-6.4, 6), (6.2, -1), (6.4, 6.5)]
    for x, y in m_:
        tas.tube([(x, y, 0), (x, y, 5.4)], 0.05, bois, 8)
    # Tendues au-dessus et sur les côtés : rien ne passe dans l'anneau, où se lisent les phrases.
    lignes = [((-6.2, -1.5, 5.3), (6.2, -1, 5.3)), ((-6.2, -1.5, 5.3), (-6.4, 6, 5.3)), ((6.2, -1, 5.3), (6.4, 6.5, 5.3)), ((-9.2, 2, 8.2), (9.2, 2.5, 8.4)),
              ((-9.2, 6, 10), (9.2, 6.5, 10.2)), ((-9.8, 12, 13), (9.8, 11, 13.2)), ((-9.2, 0, 7), (-6.4, 6, 5.3)), ((9.2, 0, 7), (6.4, 6.5, 5.3)),
              ((-6.4, 6, 5.3), (-9.8, 14, 7)), ((6.4, 6.5, 5.3), (9.8, 14, 7))]
    for i, (a, b) in enumerate(lignes):
        a, b = Vector(a), Vector(b)
        n = max(8, int((b - a).length / 0.55))
        creux = 0.085 * (b - a).length
        pts = [a.lerp(b, k / n) - Vector((0, 0, creux * 4 * (k / n) * (1 - k / n))) for k in range(n + 1)]
        tas.tube(pts, 0.009, fil, 4)
        for k, p in enumerate(pts[1:-1]):
            tas.boule(p - Vector((0, 0, 0.075)), 0.05, mats[(k + i) % len(mats)], (1, 1, 1.25))
    tas.objet("guirlandes", True)


def stand(x, y, tourne, nom, couleur, graine):
    """Un stand de fête : comptoir en bois, toile rayée, ampoules."""
    r, tas = np.random.default_rng(graine), Tas()
    m = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(tourne, 4, "Z")
    planches = [matiere(f"bois {graine}{i}", c, 0.7) for i, c in enumerate(((0.16, 0.075, 0.035), (0.125, 0.056, 0.026), (0.19, 0.09, 0.042)))]
    dedans = matiere(f"intérieur {graine}", (0.7, 0.4, 0.2), 0.8, lueur=(1, 0.46, 0.15), force=0.9, eclaire=False)
    ampoule = matiere(f"ampoules {graine}", lueur=OR, force=30, eclaire=False)
    l, p, h = 1.7, 1.0, 2.35
    for k in range(9):  # planches du comptoir et des murs
        z = k * 0.115
        tas.boite(-l, l, -p - 0.03, -p, z, z + 0.108, planches[r.integers(3)], m)
    for k in range(20):
        z = k * 0.118
        for s in (-1, 1):
            tas.boite(s * l - 0.03, s * l + 0.03, -p, p, z, z + 0.111, planches[r.integers(3)], m)
    tas.boite(-l, l, p - 0.05, p, 0, h, dedans, m)
    tas.boite(-l - 0.1, l + 0.1, -p - 0.28, -p + 0.25, 1.03, 1.09, planches[2], m)
    for s in (-1, 1):
        tas.boite(s * l - 0.07, s * l + 0.07, -p - 0.07, -p + 0.07, 0, h, planches[0], m)
    # Ce qui est à vendre : bocaux, gobelets, boîtes, sur le comptoir et deux étagères.
    objets = [matiere(f"objet {graine}{i}", c, 0.3) for i, c in enumerate(((0.7, 0.08, 0.06), (0.8, 0.5, 0.15), (0.1, 0.3, 0.5), (0.75, 0.7, 0.6), (0.12, 0.35, 0.15)))]
    for z, yy in ((1.09, -p), (1.35, p - 0.22), (1.8, p - 0.22)):
        if z > 1.1:
            tas.boite(-l, l, p - 0.35, p - 0.05, z - 0.03, z, planches[0], m)
        xx = -l + 0.2
        while xx < l - 0.2:
            t = r.uniform(0.05, 0.10)
            c = m @ Vector((xx, yy, z))
            if r.random() < 0.5:
                tas.tube([c, c + Vector((0, 0, r.uniform(0.12, 0.26)))], t, objets[r.integers(5)], 10)
                tas.boule(c + Vector((0, 0, 0.2)), t * 0.9, objets[r.integers(5)])
            else:
                tas.boule(c + Vector((0, 0, t)), t, objets[r.integers(5)])
            xx += 2 * t + r.uniform(0.03, 0.16)
    raye = [matiere(f"toile {graine}a", couleur, 0.7), matiere(f"toile {graine}b", (0.8, 0.78, 0.8), 0.7)]
    n = 12
    for k in range(n):
        a, b = -l - 0.2 + k * (2 * l + 0.4) / n, -l - 0.2 + (k + 1) * (2 * l + 0.4) / n
        q = [(a, p, h + 0.75), (b, p, h + 0.75), (b, -p - 0.7, h + 0.02), (a, -p - 0.7, h + 0.02), (b, -p - 0.72, h - 0.2), ((a + b) / 2, -p - 0.72, h - 0.28), (a, -p - 0.72, h - 0.2)]
        tas.ajouter([m @ Vector(c) for c in q], [(0, 1, 2, 3), (3, 2, 4, 5, 6)], raye[k % 2])
    for k in range(14):
        tas.boule(m @ Vector((-l - 0.1 + k * (2 * l + 0.2) / 13, -p - 0.75, h - 0.34)), 0.042, ampoule, n=6)
    tas.objet(f"stand {nom}")
    ou = m @ Vector((0, -p - 0.60, h + 0.42))
    neon(nom, 0.42, ou, couleur, 12, 0.026, tourne)
    lampe(f"lampe {nom}", m @ Vector((0, 0, h - 0.15)), m @ Vector((0, -2.5, 0)), (1, 0.56, 0.22), 130, 1.4)


def ciel():
    w = bpy.data.worlds.new("nuit")
    bpy.context.scene.world = w
    w.use_nodes = True
    n = w.node_tree
    c, s, r = n.nodes.new("ShaderNodeTexCoord"), n.nodes.new("ShaderNodeSeparateXYZ"), n.nodes.new("ShaderNodeValToRGB")
    n.links.new(c.outputs["Generated"], s.inputs[0])
    n.links.new(s.outputs[2], r.inputs[0])
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.10, 0.045, 0.20, 1)
    e[1].position, e[1].color = 0.75, (0.004, 0.008, 0.045, 1)
    m = e.new(0.28)
    m.color = (0.022, 0.03, 0.16, 1)
    n.links.new(r.outputs[0], n.nodes["Background"].inputs[0])


def matiere_danseur(nom, couleur, lisere, halo):
    """Une ombre bleu nuit : presque rien de face, des bords qui s'allument à contre-jour, des plis de tissu.

    La passe « halo » dit à finition.py où sont les danseurs."""
    m = matiere(nom, couleur, 0.5)
    n, p = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    N, lier = n.nodes.new, n.links.new
    p.inputs["Specular IOR Level"].default_value = 0.18
    p.inputs["Sheen Weight"].default_value, p.inputs["Sheen Roughness"].default_value = 0.12, 0.35
    p.inputs["Sheen Tint"].default_value = (0.5, 0.7, 1, 1)
    f, q, k = N("ShaderNodeLayerWeight"), N("ShaderNodeMath"), N("ShaderNodeMath")
    f.inputs["Blend"].default_value = 0.35
    q.operation, k.operation = "POWER", "MULTIPLY"
    q.inputs[1].default_value, k.inputs[1].default_value = 4, lisere
    lier(f.outputs["Facing"], q.inputs[0])
    lier(q.outputs[0], k.inputs[0])
    lier(k.outputs[0], p.inputs["Emission Strength"])
    p.inputs["Emission Color"].default_value = (0.35, 0.6, 1, 1)
    # Les plis suivent le corps au repos : ils restent accrochés au vêtement quand la personne bouge.
    repos, etire, plis, relief = N("ShaderNodeAttribute"), N("ShaderNodeMapping"), N("ShaderNodeTexNoise"), N("ShaderNodeBump")
    repos.attribute_name = "repos"
    etire.inputs["Scale"].default_value = (9, 9, 15)
    etire.inputs["Rotation"].default_value = (0.5, 0.3, 0)
    plis.inputs["Scale"].default_value, plis.inputs["Detail"].default_value, plis.inputs["Distortion"].default_value = 1, 2, 1.2
    relief.inputs["Strength"].default_value, relief.inputs["Distance"].default_value = 0.9, 0.03
    lier(repos.outputs["Vector"], etire.inputs["Vector"])
    lier(etire.outputs[0], plis.inputs["Vector"])
    lier(plis.outputs[0], relief.inputs["Height"])
    lier(relief.outputs[0], p.inputs["Normal"])
    m.cycles.emission_sampling = "NONE"
    a = N("ShaderNodeOutputAOV")
    a.aov_name = "halo"
    a.inputs["Value"].default_value = halo
    return m


def boule_a_facettes(ou, rayon):
    """La boule et les taches de lumière qu'elle promène sur la place."""
    v, f, k = [], [], 26
    for i in range(k // 2):
        a0, a1 = math.pi * (i + 0.06) / (k // 2), math.pi * (i + 0.94) / (k // 2)
        n = max(5, int(k * math.sin((a0 + a1) / 2)))
        for j in range(n):
            b0, b1 = math.tau * (j + 0.05) / n, math.tau * (j + 0.95) / n
            f.append(tuple(range(len(v), len(v) + 4)))
            v += [(rayon * math.sin(a) * math.cos(b), rayon * math.sin(a) * math.sin(b), rayon * math.cos(a)) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
    miroir, noyau = matiere("miroir", (0.95, 0.95, 1), 0.04, 1.0), matiere("noyau", (0.02, 0.02, 0.03), 0.5)
    boule = Tas().ajouter(v, f, miroir).boule((0, 0, 0), rayon * 0.97, noyau, n=24).objet("boule à facettes")
    boule.location = ou
    Tas().tube([ou, (ou[0], ou[1], ou[2] + 6)], 0.012, noyau).objet("câble")
    # Une lampe ponctuelle dont l'image est un semis de taches.
    o = lampe("taches", ou, (ou[0], ou[1], 0), (0.75, 0.85, 1), 2600, 0.01, "POINT")
    o.data.use_nodes = True
    n = o.data.node_tree
    c, t, m = n.nodes.new("ShaderNodeTexCoord"), n.nodes.new("ShaderNodeTexVoronoi"), n.nodes.new("ShaderNodeMath")
    t.inputs["Scale"].default_value = 7.0
    m.operation, m.inputs[1].default_value = "LESS_THAN", 0.17
    n.links.new(c.outputs["Normal"], t.inputs["Vector"])
    n.links.new(t.outputs["Distance"], m.inputs[0])
    e = next(x for x in n.nodes if x.type == "EMISSION")
    n.links.new(m.outputs[0], e.inputs["Strength"])
    boule.visible_shadow = False
    return boule, o


CENTRE, RAYON = (0, 4.6, 2.75), 2.35


def anneau():
    """Le cercle du logo devient un anneau de néon, du bleu au rouge. Renvoie ses matières, pour le faire battre."""
    n, mats, tas = 48, [], Tas()
    for i in range(n):
        u = 0.5 + 0.5 * math.cos(i / n * math.tau - 0.5)  # rouge à droite et en haut, bleu à gauche et en bas
        c = Vector((0.05, 0.16, 1)).lerp(Vector((1, 0.03, 0.12)), u) + Vector((0.25, 0, 0.35)) * (4 * u * (1 - u))
        mats.append(matiere(f"anneau {i}", lueur=tuple(c), force=20, eclaire=False))
        for rayon, e in ((RAYON, 0.055), (RAYON + 0.24, 0.016)):
            pts = [(CENTRE[0] + rayon * math.cos(t), CENTRE[1], CENTRE[2] + rayon * math.sin(t)) for t in (math.tau * (i + k / 4) / n for k in range(5))]
            tas.tube(pts, e, mats[-1], 10)
    tas.objet("anneau", True)
    metal, monture = matiere("monture", (0.02, 0.02, 0.035), 0.4, 0.7), Tas()
    monture.tube([(CENTRE[0] + (RAYON + 0.12) * math.cos(t), CENTRE[1] + 0.12, CENTRE[2] + (RAYON + 0.12) * math.sin(t)) for t in (math.tau * k / 96 for k in range(96))], 0.09, metal, 8, True)
    for s in (-1, 1):
        monture.tube([(s * 1.5, CENTRE[1] + 0.2, 0), (s * 1.18, CENTRE[1] + 0.14, 0.60)], 0.05, metal, 8)
    monture.objet("monture")
    return mats


def construire():
    """Toute la rue. Renvoie ce qui bouge avec la musique."""
    ciel()
    sol()
    ville()
    guirlandes()
    stand(5.4, 8.6, -0.5, "Crêpes", CYAN, 1)
    stand(-5.4, 8.8, 0.5, "Limonade", OR, 2)
    stand(-7.0, 3.0, 1.1, "Glaces", VERT, 4)
    stand(7.0, 3.2, -1.1, "Gaufres", ROSE, 3)
    boule, taches = boule_a_facettes((0, 2.6, 6.2), 0.5)
    # Tout l'éclairage vient de derrière : les corps restent des ombres, leurs bords s'allument.
    bleu, rouge, mauve = (0.10, 0.30, 1), (1, 0.05, 0.22), (0.45, 0.25, 1)
    contre = [lampe("contre-jour bleu", (-2.6, 4.3, 2.4), (0, 0, 0.9), bleu, 900, 1.6), lampe("contre-jour rouge", (2.6, 4.3, 2.6), (0, 0, 0.9), rouge, 800, 1.6),
              lampe("contre-jour du haut", (0, 3.2, 5.6), (0, 0, 0.6), (0.6, 0.75, 1), 260, 1.2)]
    lampe("face", (-3, -7, 4.5), (0, 0, 0.9), (0.35, 0.45, 1), 25, 4)
    lampe("guirlandes", (0, 6, 5.2), (0, 6, 0), (1, 0.6, 0.28), 140, 5)
    lampe("fond", (0, 12, 6), (0, 16, 2), mauve, 260, 5)
    return dict(anneau=anneau(), contre=contre, puissances=[c.data.energy for c in contre], boule=boule, taches=taches)
