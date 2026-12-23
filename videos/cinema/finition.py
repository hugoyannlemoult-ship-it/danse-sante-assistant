"""Transforme les calques de Blender en film : python finition.py [--images 0,3.2,12]

Pour chaque image : rayons des projecteurs, contour lumineux des danseurs, éclat des lumières, couleurs,
textes et logo. Puis la musique du projet et la signature sonore. Quelques dixièmes de seconde par image.
"""
import argparse
import functools
import json
import multiprocessing
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import OpenEXR
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import film

ICI = Path(__file__).resolve().parent
DEPOT = ICI.parents[1]
L, H = 1080, 1920
LUMIERE, BLEU, ROUGE = (255, 243, 214), (62, 73, 211), (238, 39, 48)  # charte.js
LOGO = film.FIN + 2 * film.BATTEMENT + 0.35


def flou(x, s):
    """Flou large, calculé en petit."""
    k = max(1, int(s / 3))
    p = cv2.resize(x, (max(8, x.shape[1] // k), max(8, x.shape[0] // k)), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(p, (0, 0), s / k), (x.shape[1], x.shape[0]), interpolation=cv2.INTER_LINEAR)


def rayons(clair, centre):
    """La lumière de l'anneau traverse la brume : chaque point clair s'étire en s'éloignant du centre,
    et les corps qui passent devant y découpent leur ombre."""
    e = 4
    p = cv2.resize(clair, None, fx=1 / e, fy=1 / e, interpolation=cv2.INTER_AREA)
    c = (centre[0] * p.shape[1], centre[1] * p.shape[0])
    for pas in (0.035, 0.07, 0.14, 0.28):  # chaque passe double la longueur des rayons
        z = 1 + pas
        m = np.float32([[z, 0, c[0] * (1 - z)], [0, z, c[1] * (1 - z)]])
        p = 0.52 * p + 0.48 * cv2.warpAffine(p, m, (p.shape[1], p.shape[0]), flags=cv2.INTER_LINEAR)
    return cv2.resize(cv2.GaussianBlur(p, (0, 0), 1.5), (clair.shape[1], clair.shape[0]), interpolation=cv2.INTER_LINEAR)


def etalonner(x):
    """De la lumière calculée à l'image : les hautes lumières s'adoucissent sans perdre leur couleur."""
    x = np.maximum(x, 0)
    pic = x.max(2, keepdims=True) + 1e-6
    doux = 1 - np.exp(-1.15 * pic)
    y = x / pic * doux
    y += (doux - y) * np.clip((pic - 2.2) / 14, 0, 0.7)  # le cœur des lampes blanchit
    y = np.clip(y, 0, 1) ** (1 / 2.2)
    return np.clip(y + 0.10 * (y - 0.42) * (4 * y * (1 - y)), 0, 1)


@functools.cache
def police(taille):
    f = ImageFont.truetype(str(DEPOT / "videos/styles/polices/Quicksand.ttf"), taille)
    f.set_variation_by_axes([700])
    return f


@functools.cache
def mots(lignes, largeur, maxi, interligne=1.16):
    """Chaque mot dans son petit calque : (image du mot avec son halo, x, y)."""
    taille = maxi
    while max(police(taille).getlength(s) for s in lignes) > largeur:
        taille -= 2
    sortie, f = [], police(taille)
    for i, ligne in enumerate(lignes):
        x = (L - f.getlength(ligne)) / 2
        for mot in ligne.split(" "):
            m, l = 60, int(f.getlength(mot))
            im = Image.new("L", (l + 2 * m, int(taille * 1.4) + 2 * m))
            ImageDraw.Draw(im).text((m, m), mot, 255, font=f)
            a, halo = np.asarray(im, np.float32) / 255, np.asarray(im.filter(ImageFilter.GaussianBlur(20)), np.float32) / 255
            sortie.append((a, halo, x - m, i * taille * interligne - m))
            x += f.getlength(mot + " ")
    return sortie


def coller(image, alpha, couleur, x, y):
    x, y = round(x), round(y)
    h, l = alpha.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(L, x + l), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    a = alpha[y0 - y:y1 - y, x0 - x:x1 - x, None]
    c = couleur[y0 - y:y1 - y, x0 - x:x1 - x] if isinstance(couleur, np.ndarray) else np.float32(couleur) / 255
    image[y0:y1, x0:x1] = image[y0:y1, x0:x1] * (1 - a) + c * a


def texte(image, lignes, t, debut, fin, maxi, haut, largeur=930, vite=1.0):
    """Les mots arrivent l'un après l'autre, en montant ; tout s'efface ensemble."""
    if not debut <= t < fin:
        return
    sortie = np.clip((fin - t) / 0.2, 0, 1)
    for i, (a, halo, x, y) in enumerate(mots(tuple(lignes), largeur, maxi)):
        u = np.clip((t - debut - 0.12 - i * 0.11 / vite) / 0.35, 0, 1)
        if u <= 0:
            continue
        e = 1 - (1 - u) ** 3
        dy = 34 * (1 - e)
        coller(image, np.clip(halo * 1.5, 0, 1) * 0.55 * e * sortie, (6, 8, 40), x, haut + y + dy + 4)  # ombre : toujours lisible
        coller(image, a * e * sortie, LUMIERE, x, haut + y + dy)


@functools.cache
def pastille():
    im = Image.open(DEPOT / "marque/logo.png").convert("RGB")
    im.thumbnail((165, 165), Image.LANCZOS)
    l, h = im.width + 44, im.height + 44
    fond = Image.new("RGB", (l, h), "white")
    fond.paste(im, (22, 22))
    m = Image.new("L", (4 * l, 4 * h))
    ImageDraw.Draw(m).rounded_rectangle((0, 0, 4 * l - 1, 4 * h - 1), 160, 255)
    return np.asarray(fond, np.float32) / 255, np.asarray(m.resize((l, h), Image.LANCZOS), np.float32) / 255


def logo(image, t, cx, cy):
    for i, c in enumerate((BLEU, ROUGE)):  # deux ondes, avec les notes de la signature
        o = (t - LOGO - i * 0.3) / 1.1
        if 0 < o < 1:
            m = np.zeros((H, L), np.uint8)
            cv2.circle(m, (cx, cy), int(150 + 170 * (1 - (1 - o) ** 3)), 255, int(16 * (1 - o)) + 2, cv2.LINE_AA)
            coller(image, m.astype(np.float32) / 255 * (1 - o), c, 0, 0)
    u = min(1, (t - LOGO) / 0.4)
    if u <= 0:
        return
    v = u - 1
    z = max(0.02, 1 + v * v * (2.8 * v + 1.8))
    im, m = pastille()
    d = (max(2, round(im.shape[1] * z)), max(2, round(im.shape[0] * z)))
    im, m = cv2.resize(im, d, interpolation=cv2.INTER_AREA), cv2.resize(m, d, interpolation=cv2.INTER_AREA)
    coller(image, m, im, cx - d[0] / 2, cy - d[1] / 2)


def finir(i, calques):
    t = i / film.IPS
    parts = {}
    for p in OpenEXR.File(str(calques / f"{i:04d}.exr")).parts:
        parts |= {k: v.pixels for k, v in p.channels.items()}
    x = parts["ViewLayer.Combined"][..., :3].astype(np.float32)
    masque = np.clip(parts["ViewLayer.halo.X"].astype(np.float32), 0, 1)
    masque = cv2.medianBlur((masque * 255).astype(np.uint8), 5).astype(np.float32) / 255  # bords nets, sans grain
    masque = cv2.GaussianBlur(masque, (0, 0), 0.8)
    h, l = masque.shape
    infos = json.loads((calques / f"{i:04d}.json").read_text())
    brume = np.clip(parts["ViewLayer.Mist.Z"].astype(np.float32), 0, 1)[..., None]
    vedette = np.clip((masque - 0.4) / 0.6, 0, 1)
    dehors, e = 1 - vedette, h / 1280
    foule = np.clip(masque / 0.35, 0, 1) * dehors
    # Des ombres bleu nuit : on garde le modelé et un peu de la couleur des contre-jours.
    gris = x @ np.float32((0.25, 0.55, 0.20))
    for m, garde, fond in ((vedette, 0.45, (0.004, 0.012, 0.062)), (foule, 0.12, (0.004, 0.009, 0.050))):
        nuit = garde * x + (0.75 * garde + 0.1) * gris[..., None] * np.float32((0.25, 0.6, 2.0)) + np.float32(fond)
        x = x + (nuit - x) * m[..., None]
    # Brume de nuit : le fond recule et se teinte de bleu violet.
    brume = brume * (1 - 0.7 * np.maximum(foule, vedette))[..., None]
    x = x * (1 - 0.45 * brume) + 0.045 * brume * np.float32((0.42, 0.30, 1))
    # Éclat des lampes et des néons, puis rayons dans la brume.
    forts = np.minimum(np.maximum(x - 0.9, 0), 10)
    x += 0.14 * flou(forts, 4 * e) + 0.15 * flou(forts, 16 * e) + 0.13 * flou(forts, 70 * e)
    x += 0.24 * rayons(forts, infos["centre"]) * (0.35 + 0.65 * dehors[..., None])
    # Halo clair autour des ombres du premier plan ; à peine un voile autour de la foule.
    trait = np.clip(cv2.GaussianBlur(vedette, (0, 0), 1.2 * e) * 2.4, 0, 1) * dehors
    x += (trait * 0.75 + flou(vedette, 4 * e) * dehors * 0.42 + flou(vedette, 20 * e) * dehors * 0.30)[..., None] * np.float32((0.50, 0.76, 1))
    libre = (1 - foule) * dehors
    x += (np.clip(cv2.GaussianBlur(foule, (0, 0), 1.0 * e) * 2, 0, 1) * libre * 0.22 + flou(foule, 5 * e) * libre * 0.16)[..., None] * np.float32((0.5, 0.7, 1))
    x = cv2.GaussianBlur(etalonner(x), (0, 0), 0.6)  # adoucit les bords crénelés des néons
    x = np.clip(cv2.resize(x, (L, H), interpolation=cv2.INTER_LANCZOS4), 0, 1)
    x = np.clip(x + 0.30 * (x - cv2.GaussianBlur(x, (0, 0), 2.0)), 0, 1)
    yy, xx = np.mgrid[0:H, 0:L].astype(np.float32)
    x *= (1 - 0.45 * np.clip(((xx / L - 0.5) ** 2 * 1.3 + (yy / H - 0.5) ** 2) * 2 - 0.12, 0, 1))[..., None]  # coins plus sombres
    x *= (1 - 0.45 * np.clip((yy / H - 0.80) / 0.20, 0, 1))[..., None]  # le sol tout proche s'éteint
    x += np.random.default_rng(i).normal(0, 0.010, (H, L, 1)).astype(np.float32)  # grain très fin, évite les bandes
    if t >= film.FIN:
        (_, y), (lx, ly) = infos["contact"], infos["logo"]
        texte(x, film.CONTACT, t, film.FIN + 1.2, 99, 60, round(y * H - 75))
        logo(x, t, round(lx * L), round(ly * H))
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)


def son(sortie):
    """La musique composée à la durée du film ; elle s'efface sous les trois notes de la signature."""
    m, s = sortie / "musique.wav", sortie / "signature.wav"
    subprocess.run([sys.executable, DEPOT / "musiques/composer.py", film.MUSIQUE, m, str(film.DUREE)], check=True)
    subprocess.run([sys.executable, DEPOT / "videos/styles/musique.py", "signature", s], check=True)
    return ["-i", m, "-i", s, "-filter_complex",
            f"[1:a]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,volume='1-0.75*clip((t-{LOGO - 0.5})/0.5,0,1)':eval=frame[m];"
            f"[2:a]adelay={int(LOGO * 1000)}:all=1[s];[m][s]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.84:level=0[a]"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--images", help="instants en secondes, pour contrôler")
    p.add_argument("--sortie", type=Path, default=ICI / "sortie")
    o = p.parse_args()
    calques = o.sortie / "calques"
    if o.images:
        for x in o.images.split(","):
            i = round(float(x) * film.IPS)
            cv2.imwrite(str(o.sortie / f"{i:04d}.jpg"), finir(i, calques)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
        return
    total = round(film.DUREE * film.IPS)
    manque = [i for i in range(total) if not (calques / f"{i:04d}.exr").exists()]
    if manque:
        sys.exit(f"il manque {len(manque)} images (la première : {manque[0]}) : lancez d'abord rendre.py")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(film.IPS), "-i", "-", *son(o.sortie),
                           "-map", "0:v", "-map", "[a]", "-vf", "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                           "-color_trc", "bt709", "-color_range", "tv", "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                           "-t", str(film.DUREE), "-movflags", "+faststart", o.sortie / "film.mp4"], stdin=subprocess.PIPE)
    cv2.setNumThreads(1)
    with multiprocessing.Pool() as pool:
        for image in pool.imap(functools.partial(finir, calques=calques), range(total)):
            ff.stdin.write(image.tobytes())
    ff.stdin.close()
    sys.exit(ff.wait())


if __name__ == "__main__":
    main()
