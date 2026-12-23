"""Fabrique la pub en 3D : python rendre.py [--images 0,3.2,12] [--echantillons 24] [--hauteur 1280] [--part 0/2]

Demande Python 3.13, Node 20+, ffmpeg et : pip install bpy numpy opencv-python-headless pillow OpenEXR
Trois étapes : danseurs.mjs calcule les corps, Blender (Cycles, sans carte graphique) calcule la lumière,
finition.py ajoute halos, textes, logo et musique. Les images déjà calculées ne sont pas refaites.
"""
import argparse
import json
import math
import subprocess
import time
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

import film
import lieu

ICI = Path(__file__).resolve().parent


class Danseur:
    """Un corps (et sa jupe) dont on change les points à chaque image."""

    def __init__(self, nom, f, dossier, matieres):
        brut = np.memmap(dossier / f"{nom}.bin", np.int32, "r")
        n, m, self.f = f["sommets"], f["faces"], f
        self.pas = 3 * (n + f["articulations"] + (440 if f["tissu"] else 0))
        self.images, self.n = brut[(m + n) * 3:], n
        self.corps = self.maillage(nom, brut[: m * 3].reshape(-1, 3), n, matieres[0])
        plis = self.corps.attributes.new("repos", "FLOAT_VECTOR", "POINT")
        plis.data.foreach_set("vector", brut[m * 3:(m + n) * 3].astype(np.float32) / 1e4)
        self.objets = [self.corps]
        if f["tissu"]:
            q = [(j * 40 + i, j * 40 + (i + 1) % 40, (j + 1) * 40 + (i + 1) % 40, (j + 1) * 40 + i) for j in range(10) for i in range(40)]
            self.jupe = self.maillage(nom + " jupe", q, 440, matieres[1])
            self.objets.append(self.jupe)

    @staticmethod
    def maillage(nom, faces, n, mat):
        me = bpy.data.meshes.new(nom)
        me.from_pydata(np.zeros((n, 3)), [], np.asarray(faces).tolist())
        me.materials.append(mat)
        me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
        return me

    def bouger(self, i):
        i -= self.f["de"]
        a = self.images[i * self.pas: (i + 1) * self.pas].astype(np.float32) / 1e4
        n = self.n * 3
        self.corps.vertices.foreach_set("co", a[:n])
        self.corps.update()
        if self.f["tissu"]:
            self.jupe.vertices.foreach_set("co", a[-1320:])
            self.jupe.update()


def chaise(assise, mat):
    """Une chaise en bois courbé ; `assise` : hauteur du bassin de la personne."""
    t, h = lieu.Tas(), assise - 0.075
    t.boite(-0.225, 0.225, -0.22, 0.23, h - 0.035, h, mat)
    t.boite(-0.20, 0.20, -0.205, -0.18, h - 0.13, h - 0.03, mat)
    for x in (-0.20, 0.20):
        t.tube([(x, -0.18, h - 0.02), (x * 1.08, -0.21, 0)], 0.016, mat, 8)
        t.tube([(x * 1.08, 0.27, 0), (x, 0.21, h), (x, 0.245, h + 0.28), (x * 0.92, 0.28, h + 0.47)], 0.016, mat, 8)
        t.tube([(x * 1.05, -0.195, 0.2), (x * 1.05, 0.24, 0.2)], 0.010, mat, 6)
    for z, y, e in ((0.45, 0.275, 0.03), (0.30, 0.25, 0.018), (0.17, 0.235, 0.018)):
        t.tube([(-0.20 + 0.04 * k, y + 0.03 * math.sin(k / 10 * math.pi), h + z) for k in range(11)], e, mat, 8)
    return t.objet("chaise", True)


class Confettis:
    """Des confettis qui tombent en tournoyant ; les plus proches deviennent des ronds flous."""

    def __init__(self, n=900):
        r = np.random.default_rng(5)
        self.p0 = np.stack([r.uniform(-7, 7, n), r.uniform(-1.2, 9, n), r.uniform(0, 7, n)], 1)
        self.phase, self.chute, self.axe = r.uniform(0, 6.28, (n, 2)), r.uniform(0.45, 0.8, n), r.uniform(2, 6, n)
        mats = [lieu.matiere(f"confetti {i}", c, 0.4, lueur=c, force=0.5, eclaire=False) for i, c in enumerate((lieu.CYAN, lieu.ROSE, lieu.OR, (0.8, 0.85, 1)))]
        self.me = bpy.data.meshes.new("confettis")
        self.me.from_pydata(np.zeros((n * 4, 3)), [], np.arange(n * 4).reshape(-1, 4).tolist())
        for m in mats:
            self.me.materials.append(m)
        self.me.polygons.foreach_set("material_index", np.arange(n) % 4)
        self.objet = lieu.poser("confettis", self.me)

    def bouger(self, t):
        p = self.p0.copy()
        p[:, 2] = (p[:, 2] - self.chute * t) % 7
        p[:, 0] += 0.25 * np.sin(1.3 * t + self.phase[:, 0])
        a, b = self.axe * t + self.phase[:, 0], self.phase[:, 1] + 0.7 * t
        u = np.stack([np.cos(b), np.sin(b), 0 * a], 1) * 0.016
        v = np.stack([-np.sin(b) * np.cos(a), np.cos(b) * np.cos(a), np.sin(a)], 1) * 0.024
        self.me.vertices.foreach_set("co", np.stack([p - u - v, p + u - v, p + u + v, p - u + v], 1).astype(np.float32).ravel())
        self.me.update()


def reglages(hauteur, echantillons):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = hauteur * 9 // 16, hauteur, 100
    s.render.use_persistent_data = True  # la ville n'est préparée qu'une fois
    c = s.cycles
    c.device, c.samples, c.use_adaptive_sampling = "CPU", echantillons, False
    c.use_denoising, c.denoiser, c.denoising_input_passes = True, "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 3, 1, 2, 0
    c.sample_clamp_indirect, c.sample_clamp_direct, c.blur_glossy = 2.5, 0, 0.5
    c.caustics_reflective = c.caustics_refractive = False
    s.render.film_transparent = False
    s.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
    s.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    s.render.image_settings.color_depth, s.render.image_settings.exr_codec = "16", "DWAA"
    vue = bpy.context.view_layer
    a = vue.aovs.add()
    a.name, a.type = "halo", "VALUE"
    vue.use_pass_mist = True  # la distance, pour la brume
    s.world.mist_settings.start, s.world.mist_settings.depth = 7, 45


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--images", help="instants en secondes, pour contrôler")
    p.add_argument("--echantillons", type=int, default=24)
    p.add_argument("--hauteur", type=int, default=1280)
    p.add_argument("--part", default="0/1", help="numéro/nombre : partager le calcul entre plusieurs machines")
    p.add_argument("--sortie", type=Path, default=ICI / "sortie")
    o = p.parse_args()
    total = round(film.DUREE * film.IPS)
    corps, calques = o.sortie / "danseurs", o.sortie / "calques"
    demande = json.dumps(dict(ips=film.IPS, images=total, danseurs=film.DANSEURS))
    corps.mkdir(parents=True, exist_ok=True)
    if not (corps / "demande.json").exists() or (corps / "demande.json").read_text() != demande:
        (o.sortie / "demande.json").write_text(demande)
        subprocess.run(["node", ICI / "danseurs.mjs", o.sortie / "demande.json", corps], check=True)
        (o.sortie / "demande.json").replace(corps / "demande.json")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bouge = lieu.construire()
    reglages(o.hauteur, o.echantillons)
    vedette = [lieu.matiere_danseur("ombre", (0.004, 0.010, 0.055), 0.6, 1)]
    foule = [lieu.matiere_danseur("ombre du fond", (0.004, 0.008, 0.045), 0.35, 0.35), lieu.matiere_danseur("jupe du fond", (0.008, 0.012, 0.075), 0.35, 0.35)]
    bois = lieu.matiere("chaise", (0.008, 0.018, 0.085), 0.35)
    n = bois.node_tree
    a = n.nodes.new("ShaderNodeOutputAOV")
    a.aov_name, a.inputs["Value"].default_value = "halo", 1
    fiches = json.loads((corps / "danseurs.json").read_text())
    D = {nom: Danseur(nom, f, corps, vedette if f["assis"] else foule) for nom, f in fiches.items()}
    assis = {nom: [lieu.poser(nom, x) for x in d.objets] + [chaise(d.f["assise"], bois)] for nom, d in D.items() if d.f["assis"]}
    fete = []
    for nom, x, y, tour in film.FOULE:
        for x_ in D[nom].objets:
            ob = lieu.poser("figurant", x_)
            ob.location, ob.rotation_euler = (x, y, 0), (0, 0, tour)
            fete.append(ob)
    confettis = Confettis()
    neons = []  # une série de phrases par plan ; seules celles du plan en cours sont visibles
    for k, p_ in enumerate(film.PLANS):
        for texte, taille, ou, couleur, debut in p_["neons"]:
            neons.append((k, debut, lieu.neon(texte, taille, ou, couleur, 1)))
    cam = bpy.data.cameras.new("caméra")
    camera = lieu.poser("caméra", cam)
    bpy.context.scene.camera = camera
    cam.sensor_fit, cam.dof.use_dof, cam.clip_end = "VERTICAL", True, 300

    def a_l_image(p):
        q = world_to_camera_view(bpy.context.scene, camera, Vector(p))
        return [q.x, 1 - q.y]

    def preparer(i):
        t = i / film.IPS
        i_plan, p_, c = film.plan(t)
        places = {a["nom"]: (*a["place"], a["tour"]) for a in p_["assis"]}
        for d in D.values():
            if d.f["de"] <= i < d.f["a"]:
                d.bouger(i)
        for nom, objets in assis.items():
            for ob in objets:
                ob.hide_render = nom not in places
                if nom in places:
                    x, y, tour = places[nom]
                    ob.location, ob.rotation_euler = (x, y, 0), (0, 0, tour)
        for ob in fete:
            ob.hide_render = not p_["fete"]
        confettis.objet.hide_render = not p_["fete"]
        confettis.bouger(t)
        pouls = math.exp(-3.5 * (t / film.BATTEMENT % 1))
        for k, debut, ob in neons:
            ob.hide_render = k != i_plan
            ob.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 4.2 * film.allumage(t, debut)
        for k, m in enumerate(bouge["anneau"]):  # l'anneau bat, et une lueur en fait le tour
            tour = max(0, math.cos(math.tau * (k / 48 - t / (4 * film.BATTEMENT)))) ** 12
            m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 4.5 + 3 * pouls + 7 * tour
        for lampe, w in zip(bouge["contre"], bouge["puissances"]):
            lampe.data.energy = w * (0.85 + 0.3 * pouls)
        bouge["boule"].rotation_euler.z = 0.5 * t
        bouge["taches"].rotation_euler = (0, 0, 0.12 * t)
        ou, vers = Vector(c["ou"]), Vector(c["vers"])
        camera.location, camera.rotation_euler = ou, (vers - ou).to_track_quat("-Z", "Y").to_euler()
        cam.angle = math.radians(c["champ"])
        axe = (vers - ou).normalized()
        cam.dof.focus_distance, cam.dof.aperture_fstop = (Vector(c["net"]) - ou).dot(axe), c["ouverture"]
        # Où tombent à l'image l'anneau, le contact et le logo : finition.py en a besoin.
        bpy.context.view_layer.update()
        (calques / f"{i:04d}.json").write_text(json.dumps(dict(centre=a_l_image(lieu.CENTRE), contact=a_l_image(film.CONTACT_OU), logo=a_l_image(film.LOGO_OU))))

    calques.mkdir(exist_ok=True)
    if o.images:
        liste = [round(float(x) * film.IPS) for x in o.images.split(",")]
    else:
        k, n_ = map(int, o.part.split("/"))
        liste = range(k, total, n_)
    for i in liste:
        f = calques / f"{i:04d}.exr"
        if f.exists() and not o.images:
            continue
        debut = time.time()
        preparer(i)
        bpy.context.scene.render.filepath = str(calques / f".{i:04d}.exr")
        bpy.ops.render.render(write_still=True)
        (calques / f".{i:04d}.exr").replace(f)
        print(f"image {i} : {time.time() - debut:.1f} s", flush=True)


if __name__ == "__main__":
    main()
