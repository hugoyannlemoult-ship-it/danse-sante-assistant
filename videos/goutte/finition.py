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
L, H, IPS, DUREE = 1080, 1920, 24, 30
CHUTE, IMPACT, LANCER, LOGO = 4.6, 6.6, 21.08, 25.12  # comme dans film.py
BLANC = (1.0, 0.985, 0.95)
EXTRAIT = 204.21  # début de l'extrait dans la valse : l'impact, le lancer et l'accord final (25,2 s) tombent chacun sur un premier temps
# Phrase, taille, ligne de base, apparition, disparition. Gros, épais, contrasté : lisible par tous.
TEXTES = [("Qui a dit qu'il fallait", 92, 250, 0.15, 4.9), ("se lever ?", 206, 445, 0.8, 4.9),
          ("On danse", 118, 265, 11.4, 15.7), ("assis !", 250, 485, 11.9, 15.7),
          ("Avec les bras,", 108, 265, 16.1, 20.6), ("à son rythme", 148, 430, 16.7, 20.6),
          ("Danse Assise", 146, 832, LOGO + 0.2, 99), ("Contactez Christelle", 86, 938, LOGO + 0.45, 99), ("dansesante.fr", 86, 1032, LOGO + 0.6, 99)]


def ss(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


@functools.cache
def phrase(s, taille):
    """Les calques d'une phrase : lettres, bord intérieur, lueur, ombre, et la hauteur de la ligne de base."""
    f = ImageFont.truetype(str(DEPOT / "videos/styles/polices/Fraunces-BoldItalic.ttf"), taille)
    assert f.getlength(s) < 1000, (s, f.getlength(s))
    base, h = int(taille * 1.5), int(taille * 2.4)
    im = Image.new("L", (L, h))
    ImageDraw.Draw(im).text((L / 2, base), s, 255, font=f, anchor="ms")
    a = np.asarray(im)
    dedans = cv2.distanceTransform((a > 127).astype(np.uint8), cv2.DIST_L2, 5)
    a = a.astype(np.float32) / 255
    bord = a * np.exp(-((dedans - 1) / max(taille * 0.026, 3.4)) ** 2)
    lueur = cv2.GaussianBlur(a, (0, 0), taille * 0.11)
    return a, cv2.GaussianBlur(bord, (0, 0), 0.8), lueur, np.clip(cv2.GaussianBlur(a, (0, 0), 26) * 1.7, 0, 1), base


def ecrire(image, t):
    """Toutes les lettres ont un cœur clair et un bord d'eau bleu et rose, où court un reflet."""
    x = np.arange(L, dtype=np.float32)[None]
    for s, taille, y, debut, fin in TEXTES:
        if not debut < t < fin:
            continue
        a, bord, lueur, ombre, base = phrase(s, taille)
        v = float(ss((fin - t) / 0.4))
        pente = 0.35 * (np.arange(a.shape[0], dtype=np.float32)[:, None] - base)
        front = 40 + (t - debut) / (0.85 if taille > 140 else 0.6) * 1200  # la phrase se découvre de gauche à droite
        u = ss((front - x + pente) / 200)
        y0 = round(y - base + 16 * (1 - float(ss((t - debut) / 0.7))))
        d = max(0, -y0)
        zone = image[y0 + d:y0 + a.shape[0]]
        a, bord, lueur, ombre, u = (k[d:] * (v if k is u else 1) for k in (a, bord, lueur, ombre, u))
        zone *= 1 - 0.66 * (ombre * u)[..., None]
        coeur = 0.24 if taille > 140 else 0.14  # les petites lettres restent plus claires, pour être lues
        m = 0.5 + 0.5 * np.sin(x / 210 - 1.6 * t + pente[d:] / 90)
        teinte = np.float32((0.16, 0.62, 1.0)) * (1 - m[..., None]) + np.float32((1.0, 0.16, 0.55)) * m[..., None]
        zone += (1 - np.clip(zone, 0, 1)) * teinte * (0.55 * lueur * u)[..., None]
        zone += (np.float32(BLANC) * (1 - coeur) + teinte * coeur - zone) * (a * u)[..., None]
        zone += (teinte - zone) * ((0.9 if taille > 140 else 0.75) * bord * u)[..., None]
        reflet = np.exp(-((x - pente[d:] - ((t - debut) * 520 % 2600 - 200)) / 38) ** 2)
        zone += (0.45 + 0.55 * teinte - zone) * (a * u * reflet)[..., None]  # un reflet coloré, jamais blanc
        eclair = np.exp(-((front - x - 100) / 60) ** 2) * v  # le front de lumière qui écrit
        zone += (1 - np.clip(zone, 0, 1)) * np.float32((0.7, 0.88, 1)) * (np.clip(a + lueur, 0, 1) * eclair * 0.8)[..., None]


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
    """Une onde part du cœur du logo d'eau ; là où elle passe, l'eau devient le vrai logo."""
    a = t - LOGO
    if a <= 0:
        return
    cx, cy, larg = place[0] * L, place[1] * H, place[2] * L
    carte, m = pastille(round(larg))
    h, l = m.shape
    x0, y0, marge = round(cx - l / 2), round(cy - h / 2), 90
    X0, Y0, X1, Y1 = max(0, x0 - marge), max(0, y0 - marge), min(L, x0 + l + marge), min(H, y0 + h + marge)
    yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    r, angle = np.hypot(dx, dy) + 1e-3, np.arctan2(dy, dx)
    front = 1.25 * np.hypot(l, h) / 2 * (min(a, 1.4) / 0.85) ** 0.85
    d = front + (16 * np.sin(5 * angle + 3 * a) + 9 * np.sin(9 * angle - 5 * a)) * min(1, front / 120) - r
    zone = image[Y0:Y1, X0:X1].copy()
    voile = np.zeros(r.shape, np.float32)
    voile[y0 - Y0:y0 - Y0 + h, x0 - X0:x0 - X0 + l] = m
    pleine = zone.copy()
    pleine[y0 - Y0:y0 - Y0 + h, x0 - X0:x0 - X0 + l] = carte
    zone += (pleine - zone) * (voile * ss(d / 16 + 0.5))[..., None]
    if a < 1.6:  # l'onde courbe l'image comme une lentille, puis se calme
        force = float(ss((1.6 - a) / 0.7))
        onde = force * (24 * np.exp(-(d / 26) ** 2) + 7 * np.exp(-((d - 75) / 30) ** 2) - 4 * np.exp(-((d - 140) / 34) ** 2))
        zone = cv2.remap(zone, np.float32(xx - X0 - onde * dx / r), np.float32(yy - Y0 - onde * dy / r), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        crete = force * (np.exp(-((d - 5) / 9) ** 2) + 0.35 * np.exp(-(d / 45) ** 2))
        zone += (1 - np.clip(zone, 0, 1)) * np.float32((0.72, 0.88, 1)) * np.clip(crete, 0, 1)[..., None]
    bord = np.minimum.reduce([xx - X0, X1 - 1 - xx, yy - Y0, Y1 - 1 - yy]) / 30
    image[Y0:Y1, X0:X1] += (zone - image[Y0:Y1, X0:X1]) * ss(bord)[..., None]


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
    a = t - LANCER
    if 0 <= a < 0.5:
        y += (1 - y) * 0.30 * float(np.exp(-a * 9)) * np.float32((0.85, 0.93, 1))
    if t > LOGO - 0.6:  # la façade s'assombrit derrière le contact
        yy = np.arange(H, dtype=np.float32)
        bande = ss((yy - 600) / 120) * (1 - ss((yy - 1015) / 90))
        y *= (1 - 0.62 * bande * float(ss((t - LOGO + 0.6) / 1.0)))[:, None, None]
    poser_logo(y, t, infos["logo"])
    ecrire(y, t)
    y += np.random.default_rng(i).normal(0, 0.009, (H, L, 1)).astype(np.float32)
    return (np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("dossier", type=Path)
    a.add_argument("sortie", type=Path)
    a.add_argument("--images", help="instants en secondes : écrit des JPEG à côté de la sortie")
    a.add_argument("--musique", type=Path, help="« English Waltz » de JuliusH (Pixabay)")
    o = a.parse_args()
    calques = o.dossier / "calques"
    cv2.setNumThreads(1)
    if o.images:
        for x in o.images.split(","):
            Image.fromarray(finir(round(float(x) * IPS), calques)).save(o.sortie.with_name(f"{o.sortie.stem}-{x}.jpg"), quality=94)
        return
    if not o.musique:
        sys.exit("--musique : il faut le fichier de la valse")
    # Avant l'impact, la valse s'entend comme sous l'eau ; elle s'ouvre quand la goutte touche le sol.
    son = (f"[1:a]asplit[a][b];[a]lowpass=f=420,lowpass=f=420,volume=1.5,afade=t=in:d=0.5,afade=t=out:st={IMPACT - 0.08}:d=0.16[c];[b]afade=t=in:st={IMPACT - 0.08}:d=0.10[d];"
           f"[c][d]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,afade=t=out:st={DUREE - 1.4}:d=1.4[son]")
    f = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{L}x{H}", "-r", str(IPS), "-i", "-", "-ss", str(EXTRAIT), "-t", str(DUREE), "-i", o.musique,
                          "-filter_complex", son, "-map", "0:v", "-map", "[son]", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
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
