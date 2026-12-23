"""Transforme les images de film.py en film : python finition.py dossier sortie.mp4 [--images 2,16.5]

Éclat des lumières, flou de la chute, couleurs, phrases, logo et musique.
Demande ffmpeg et : pip install numpy opencv-python-headless pillow OpenEXR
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
from PIL import Image, ImageDraw, ImageFont

ICI = Path(__file__).resolve().parent
DEPOT = ICI.parents[1]
L, H, IPS, DUREE = 1080, 1920, 24, 29
CHUTE, IMPACT, ECLAT, LOGO = 4.6, 6.6, 23.0, 26.1  # comme dans film.py
BLANC = (1.0, 0.985, 0.96)
# Phrase, taille, hauteur, apparition, disparition.
TEXTES = [("Qui a dit", 92, 300, 0.25, 4.9), ("qu'il fallait se lever ?", 92, 412, 1.0, 4.9),
          ("On danse assis.", 104, 330, 12.6, 17.0), ("Avec les bras,", 92, 300, 17.6, 22.4), ("à son rythme.", 92, 412, 18.3, 22.4),
          ("Danse Assise", 112, 1235, LOGO + 0.25, 99), ("Contactez Christelle", 66, 1395, LOGO + 0.5, 99), ("dansesante.fr", 66, 1487, LOGO + 0.65, 99)]


def ss(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


@functools.cache
def phrase(s, taille):
    """Lettres fines et espacées, en gris : (texte, ombre large)."""
    f = ImageFont.truetype(str(DEPOT / "videos/styles/polices/Quicksand.ttf"), taille)
    f.set_variation_by_axes([500])
    espace = taille * 0.02
    larg = sum(f.getlength(c) + espace for c in s) - espace
    assert larg < 960, s
    im = Image.new("L", (L, int(taille * 2.4)))
    d, x = ImageDraw.Draw(im), (L - larg) / 2
    for c in s:
        d.text((x, taille * 0.6), c, 255, font=f)
        x += f.getlength(c) + espace
    a = np.asarray(im, np.float32) / 255
    return a, np.clip(cv2.GaussianBlur(a, (0, 0), taille * 0.28) * 1.9, 0, 1)


def ecrire(image, t):
    for s, taille, y, debut, fin in TEXTES:
        if not debut < t < fin:
            continue
        a, ombre = phrase(s, taille)
        u, v = ss((t - debut) / 0.9), ss((fin - t) / 0.5)
        flou = 9 * (1 - u) + 7 * (1 - v)  # la phrase se forme comme une mise au point
        if flou > 0.3:
            a = cv2.GaussianBlur(a, (0, 0), flou)
        y0 = round(y - taille * 0.6)
        zone = image[y0:y0 + a.shape[0]]
        zone *= 1 - 0.62 * (ombre * u * v)[..., None]
        zone += (np.float32(BLANC) - zone) * (a * u * v)[..., None]


@functools.cache
def pastille(largeur):
    """Le vrai logo, intact, sur sa carte blanche."""
    im = Image.open(DEPOT / "marque/logo.png").convert("RGB")
    im = im.resize((largeur, round(largeur * im.height / im.width)), Image.LANCZOS)
    m = round(largeur * 0.09)
    l, h = im.width + 2 * m, im.height + 2 * m
    fond = Image.new("RGB", (l, h), im.getpixel((2, 2)))
    fond.paste(im, (m, m))
    masque = Image.new("L", (3 * l, 3 * h))
    ImageDraw.Draw(masque).rounded_rectangle((0, 0, 3 * l - 1, 3 * h - 1), 3 * m * 1.5, 255)
    return np.asarray(fond, np.float32) / 255, np.asarray(masque.resize((l, h), Image.LANCZOS), np.float32) / 255


def poser_logo(image, t, place):
    """Un éclat parcourt le logo de gouttes ; le vrai logo apparaît derrière lui."""
    a = t - LOGO
    if a < -0.25:
        return
    cx, cy, larg = place[0] * L, place[1] * H, place[2] * L
    carte, m = pastille(round(larg))
    h, l = m.shape
    x0, y0 = round(cx - l / 2), round(cy - h / 2)
    zone = image[y0:y0 + h, x0:x0 + l]
    yy, xx = np.mgrid[0:h, 0:l].astype(np.float32)
    front = (a / 0.75) * (l + 0.5 * h + 260) - 130  # le bord de l'éclat, en biais
    d = front - (xx + 0.5 * yy)
    voile = m * ss(d / 130 + 0.5)
    zone += (carte - zone) * voile[..., None]
    lueur = np.zeros((H, L), np.float32)
    lueur[y0:y0 + h, x0:x0 + l] = m * np.exp(-(d / 60) ** 2)
    if a < 1.1:
        p = cv2.resize(lueur, (L // 4, H // 4), interpolation=cv2.INTER_AREA)
        large = cv2.resize(cv2.GaussianBlur(p, (0, 0), 14), (L, H))
        image += (np.clip(lueur * 0.9 + large * 1.4, 0, 1.5)[..., None] * np.float32((0.75, 0.88, 1))) * (1 - np.clip(image, 0, 1))


def flou_chute(x, t, goutte):
    """Pendant la chute le décor file ; la goutte, suivie par la caméra, reste nette."""
    u = (t - CHUTE) / (IMPACT - CHUTE)
    if not goutte or u <= 0.05:
        return x
    h, l = x.shape[:2]
    n = int(0.050 * h * u**1.6) * 2 + 1
    if n < 3:
        return x
    flou = cv2.blur(cv2.blur(x, (1, n)), (1, max(1, n // 2)))
    yy, xx = np.mgrid[0:h, 0:l].astype(np.float32)
    r = goutte[2] * l * (0.94 - 0.42 * float(ss((t - CHUTE) / 1.5)))  # 0,5 m à l'image ; la goutte fait 0,44 puis 0,24 m
    d = np.hypot(xx - goutte[0] * l, (yy - goutte[1] * h) / 1.15) / r
    net = 1 - ss((d - 0.93) / 0.14)
    return flou + (x - flou) * net[..., None].astype(np.float32)


def etalonner(x, i):
    """Éclat des lumières, contraste de film, ombres bleu nuit, léger grain."""
    h, l = x.shape[:2]
    e = h / 1280
    forts = np.minimum(np.maximum(x - 0.9, 0), 12)

    def halo(s):
        k = max(1, int(s * e / 4))
        p = cv2.resize(forts, (l // k, h // k), interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(p, (0, 0), s * e / k), (l, h))
    x = x + 0.10 * halo(3) + 0.12 * halo(14) + 0.11 * halo(60)
    p = cv2.resize(forts, (l // 4, h), interpolation=cv2.INTER_AREA)
    x = x + 0.22 * cv2.resize(cv2.GaussianBlur(p, (0, 0), sigmaX=22 * e, sigmaY=1.2 * e), (l, h)) * np.float32((0.12, 0.22, 0.5))  # fin trait bleu des objectifs de cinéma
    pic = x.max(2, keepdims=True) + 1e-6
    doux = 1 - np.exp(-1.35 * pic)
    y = x / pic * doux
    y += (doux - y) * np.clip((pic - 2.2) / 12, 0, 0.75)
    y = np.clip(y, 0, 1) ** (1 / 2.2)
    y = np.clip(y + 0.16 * (y - 0.42) * (4 * y * (1 - y)), 0, 1)
    y = np.clip(cv2.resize(y, (L, H), interpolation=cv2.INTER_LANCZOS4), 0, 1)
    y = np.clip(y + 0.40 * (y - cv2.GaussianBlur(y, (0, 0), 1.6)), 0, 1)
    yy, xx = np.mgrid[0:H, 0:L].astype(np.float32)
    y *= (1 - 0.5 * np.clip(((xx / L - 0.5) ** 2 * 1.3 + (yy / H - 0.5) ** 2) * 2 - 0.1, 0, 1))[..., None]
    return y


def finir(i, calques):
    t = i / IPS
    c = OpenEXR.File(str(calques / f"{i:04d}.exr")).channels()
    x = (c["RGB"] if "RGB" in c else c["RGBA"]).pixels[..., :3].astype(np.float32)
    infos = json.loads((calques / f"{i:04d}.json").read_text())
    y = etalonner(flou_chute(x, t, infos["goutte"]), i)
    if t < 0.7:
        y *= float(ss(0.35 + t / 0.7))
    a = t - IMPACT
    if 0 <= a < 0.35:
        y += (1 - y) * 0.55 * float(np.exp(-a * 14))
    a = t - ECLAT
    if 0 <= a < 0.5:
        y += (1 - y) * 0.45 * float(np.exp(-a * 11)) * np.float32((0.85, 0.93, 1))
    if t > LOGO - 0.6:  # la rue s'assombrit derrière le contact
        yy = np.arange(H, dtype=np.float32)
        bande = ss((yy - 1040) / 170) * (1 - 0.6 * ss((yy - 1560) / 260))
        y *= (1 - 0.68 * bande * float(ss((t - LOGO + 0.6) / 1.0)))[:, None, None]
    poser_logo(y, t, infos["logo"])
    ecrire(y, t)
    y += np.random.default_rng(i).normal(0, 0.009, (H, L, 1)).astype(np.float32)
    return (np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("dossier", type=Path)
    a.add_argument("sortie", type=Path)
    a.add_argument("--images", help="instants en secondes : écrit des JPEG à côté de la sortie")
    o = a.parse_args()
    calques = o.dossier / "calques"
    cv2.setNumThreads(1)
    if o.images:
        for x in o.images.split(","):
            Image.fromarray(finir(round(float(x) * IPS), calques)).save(o.sortie.with_name(f"{o.sortie.stem}-{x}.jpg"), quality=94)
        return
    musique = o.dossier / "musique.wav"
    subprocess.run([sys.executable, ICI / "son.py", musique], check=True)
    f = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(IPS), "-i", "-", "-i", musique,
                          "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                          "-maxrate", "16M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-c:a", "aac", "-b:a", "192k", "-t", str(DUREE), "-movflags", "+faststart", o.sortie], stdin=subprocess.PIPE)
    with multiprocessing.Pool() as p:
        for im in p.imap(functools.partial(finir, calques=calques), range(DUREE * IPS), 4):
            f.stdin.write(im.tobytes())
    f.stdin.close()
    if f.wait():
        sys.exit("ffmpeg a échoué")


if __name__ == "__main__":
    main()
