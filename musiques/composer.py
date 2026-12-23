"""Musiques originales de Danse Santé : écrites pour le projet et entièrement calculées.

Aucun échantillon, aucune mélodie reprise. Chaque morceau est composé à la durée exacte de la
vidéo : le nombre de mesures et le tempo s'ajustent pour que l'accord final tombe à la fin.

Usage : python composer.py CODE SORTIE.wav [DUREE]     (CODE : voir musiques.json ; durée en secondes)
"""
import functools
import json
import sys
import wave
from pathlib import Path

import numpy as np

import instruments as ins
from instruments import SR

CATALOGUE = Path(__file__).resolve().parent / "musiques.json"
DUREE_MIN, DUREE_MAX = 10, 60


@functools.lru_cache(maxsize=None)
def _jouer(nom, *reglages):
    return ins.percussion(nom) if not reglages else getattr(ins, nom)(*reglages)


class Piste:
    """Une bande stéréo sur laquelle on pose des sons, avec un envoi vers la réverbération."""

    def __init__(self, duree: float, graine: int, mixage: dict[str, float]):
        self.n = int(duree * SR)
        self.sec = np.zeros((self.n, 2))
        self.salle = np.zeros((self.n, 2))
        self.mixage = mixage  # volume de chaque instrument, 1 par défaut
        self.hasard = np.random.default_rng(graine)

    def poser(self, son, quand, volume, pan=0.0, salle=0.2, souplesse=0.004):
        """`son` : nom d'une percussion, ou (instrument, note, durée, force).
        `souplesse` : décalage humain, en secondes. `pan` : -1 à gauche, 1 à droite."""
        nom = son if isinstance(son, str) else son[0]
        volume *= self.mixage.get(nom, 1.0)
        son = _jouer(nom, *(() if isinstance(son, str) else son[1:]))
        i = max(0, int((quand + self.hasard.normal(0, 1) * souplesse) * SR))
        fin = min(self.n, i + len(son))
        if i >= fin:
            return
        angle = (pan + 1) * np.pi / 4
        volume *= 1 + self.hasard.normal(0, 0.05)
        bloc = son[: fin - i, None] * volume * np.array([np.cos(angle), np.sin(angle)])
        self.sec[i:fin] += bloc
        self.salle[i:fin] += bloc * salle

    def mixer(self, reverb: float, montee: float, plein: float, graves=0.0, aigus=0.0) -> np.ndarray:
        """`reverb` en secondes. Le volume part de `montee` et atteint 1 à l'instant `plein`.
        `graves` et `aigus` : correction en décibels (les téléphones rendent peu les graves)."""
        t = np.arange(int(reverb * 1.3 * SR)) / SR
        echo = np.random.default_rng(5).normal(0, 1, (len(t), 2)) * np.exp(-6.9 * t / reverb)[:, None]
        taille = 1 << int(np.ceil(np.log2(self.n + len(t))))
        f = np.fft.rfftfreq(taille, 1 / SR)[:, None] + 1e-6
        couleur = 1 / np.sqrt(1 + (220 / f) ** 4) / np.sqrt(1 + (f / 5200) ** 4)
        echo = np.fft.irfft(np.fft.rfft(echo, taille, axis=0) * couleur, taille, axis=0)
        echo /= np.sqrt((echo ** 2).sum(axis=0))
        mouille = np.fft.irfft(np.fft.rfft(self.salle, taille, axis=0) * np.fft.rfft(echo, taille, axis=0),
                               taille, axis=0)[: self.n]
        total = self.sec + np.roll(mouille, int(0.012 * SR), axis=0)
        total *= np.interp(np.arange(self.n) / SR, [0, plein], [montee, 1])[:, None]
        correction = 10 ** ((graves / (1 + (f / 130) ** 4) + aigus / (1 + (2600 / f) ** 2)) / 20)
        spectre = np.fft.rfft(total, taille, axis=0) * correction / np.sqrt(1 + (38 / f) ** 6)
        total = np.fft.irfft(spectre, taille, axis=0)[: self.n]
        total /= np.percentile(np.abs(total), 99.7)
        total = np.tanh(total * 0.85)  # arrondit les pointes sans les couper net
        sortie = int(0.12 * SR)
        total[-sortie:] *= np.linspace(1, 0, sortie)[:, None]
        return total / np.abs(total).max() * 0.89


# --- Outils d'écriture ---------------------------------------------------------------------

def caler(duree, temps_par_mesure, tempo_min, tempo_max, resonance, minimum=5):
    """Nombre de mesures avant l'accord final et durée d'un temps, pour finir à l'heure.

    `resonance` : durée souhaitée entre l'accord final et la fin de la vidéo.
    """
    choix = []
    for mesures in range(minimum, 200):
        temps = (duree - resonance) / (mesures * temps_par_mesure)
        borne = min(max(temps, 60 / tempo_max), 60 / tempo_min)
        ecart = abs(duree - mesures * temps_par_mesure * borne - resonance)
        choix.append((round(ecart, 3), abs(borne - 120 / (tempo_min + tempo_max)), mesures, borne))
    _, _, mesures, temps = min(choix)
    return mesures, temps


def dessous(note, accord, ecart=3):
    """La note de l'accord juste sous la mélodie, pour la deuxième voix."""
    classes = {a % 12 for a in accord}
    return next(n for n in range(note - ecart, note - 16, -1) if n % 12 in classes)


def blocs(mesures, taille=4):
    """Découpe depuis la fin : une entrée de 1 à 4 mesures, puis des phrases de 4 mesures."""
    entree = mesures % taille or taille
    return entree, (mesures - entree) // taille


# --- Salsa ---------------------------------------------------------------------------------
# Accords en sol majeur, une mesure chacun ; notes : (croche dans la phrase, note, durée en croches).

SALSA = [(43, (59, 62, 67)), (40, (56, 62, 64)), (45, (57, 60, 67)), (38, (57, 60, 66))]
SALSA_APPEL = [(2, 71, 1), (4, 74, 1), (5, 76, 2), (7, 74, 3), (11, 71, 1), (13, 68, 1), (14, 71, 2),
               (18, 72, 1), (20, 76, 1), (21, 79, 2), (23, 76, 2), (27, 78, 1), (29, 76, 1), (30, 74, 2)]
SALSA_SOMMET = [(0, 74, 2), (3, 79, 2), (6, 83, 3), (10, 80, 1), (11, 76, 2), (14, 74, 1), (15, 76, 2),
                (18, 79, 1), (19, 76, 1), (21, 72, 2), (24, 81, 2), (27, 78, 2), (30, 81, 2)]
SALSA_FLUTE = [(1, 74, 2), (3, 71, 1), (4, 67, 3), (9, 68, 1), (10, 71, 1), (11, 76, 4), (17, 79, 2), (19, 76, 1),
               (20, 72, 3), (24, 74, 1), (25, 78, 1), (27, 76, 2), (30, 74, 2)]
SALSA_FLUTE_2 = [(0, 79, 3), (3, 78, 1), (4, 74, 3), (8, 76, 2), (11, 80, 1), (12, 83, 3), (17, 81, 1), (18, 79, 1),
                 (19, 76, 3), (24, 78, 2), (27, 74, 1), (28, 76, 1), (30, 78, 2)]
MONTUNO = (0, 2, 3, 5, 7, 9, 11, 13, 15)  # sur deux mesures, clave 2-3
CLAVE = (2, 4, 8, 11, 14)
CASCARA = (0, 2, 4, 5, 7, 8, 10, 11, 13, 15)


def salsa(duree, douce=False):
    p = Piste(duree, 7, dict(contrebasse=0.72, guitare=1.5, conga=1.3, tumba=1.2, claque=1.4, maracas=1.7) if douce else
              dict(contrebasse=0.7, piano=0.75, trompette=1.7, trombone=1.55, conga=1.25, claque=1.4, coque=2.0,
                   cloche=1.8, maracas=2.0, bongo=1.3, clave=1.3))
    mesures, temps = caler(duree, 4, *((146, 160, 2.2) if douce else (170, 190, 1.7)), minimum=6)
    c = temps / 2  # une croche
    entree, phrases = blocs(mesures)
    clavier = "guitare" if douce else "piano"

    for m in range(mesures):
        debut = m * 8 * c
        rang = (m - entree) // 4 if m >= entree else -1      # phrase en cours, -1 pour l'entrée
        reste = phrases - 1 - rang                           # 0 : dernière phrase
        place = (m - entree) % 4
        basse, accord = SALSA[place]
        suivant = SALSA[(place + 1) % 4]
        cote = (m - entree) % 2                              # 0 : côté 2 de la clave, 1 : côté 3
        pause = not douce and reste == 0 and place == 3      # tous ensemble avant l'accord final

        # Rythme
        for h in CLAVE:
            if h // 8 == cote:
                p.poser("clave", debut + (h % 8) * c, 0.16 if douce else 0.2, 0.35, 0.3, 0.001)
        if not pause:
            for h, (nom, v) in enumerate((("paume", .16), ("paume", .08), ("claque", .26), ("paume", .08),
                                          ("paume", .16), ("paume", .08), ("conga", .42), ("conga", .36))):
                nom = "tumba" if h == 7 and cote else nom
                p.poser(nom, debut + h * c, v * (0.75 if douce else 1), -0.35, 0.18)
            for h in range(8):
                p.poser("maracas", debut + h * c, 0.075 if h % 2 == 0 else 0.045, 0.55, 0.1)
            if not douce:
                if rang >= 0 and reste > 0 or m == 0:
                    for h in CASCARA:
                        if h // 8 == cote:
                            p.poser("coque", debut + (h % 8) * c, 0.12, 0.25, 0.2, 0.002)
                if reste == 0:  # la cloche porte la dernière phrase
                    for h, v in ((0, .2), (3, .09), (4, .2), (6, .1), (7, .09)):
                        p.poser("cloche", debut + h * c, v, 0.2, 0.2, 0.002)
                for h in (1, 3, 5, 7):
                    p.poser("bongo", debut + h * c, 0.09, 0.45, 0.15)
        if not douce and place == 3 and (rang >= 0 or m == entree - 1) and not pause:  # relance
            for k, h in enumerate((5, 5.5, 6, 6.5, 7, 7.5)):
                p.poser("timbale", debut + h * c, 0.16 + 0.03 * k, 0.15, 0.25)

        # Basse : elle anticipe l'accord suivant sur le quatrième temps
        if m == 0:
            p.poser(("contrebasse", basse, 3 * c), debut, 0.5, 0, 0.05)
        if not pause:
            p.poser(("contrebasse", basse + (7 if basse <= 43 else -5), 2.6 * c), debut + 3 * c, 0.44, 0, 0.05)
            p.poser(("contrebasse", suivant[0], 4.5 * c), debut + 6 * c, 0.52, 0, 0.05)

        # Clavier en montuno : octaves à contretemps, tierces entre elles
        if not pause:
            tours = [h for h in MONTUNO if h // 8 == cote]
            for k, h in enumerate(tours):
                a = suivant[1] if h % 8 == 7 else accord     # la dernière croche annonce l'accord suivant
                note = a[(k * 2 + cote) % 3]
                notes = (note, note + 12, note + 24) if k % 2 == 0 else (a[1], a[2] if a[2] != note else a[0])
                force = 0.6 if rang >= 0 else 0.8
                for n in notes:
                    p.poser((clavier, n, 1.3 * c, force), debut + (h % 8) * c,
                            (0.15 if douce else 0.17) * (1.15 if rang < 0 else 0.9), -0.2, 0.2, 0.003)
        if douce and rang >= 0:
            for k, n in enumerate(accord):
                p.poser(("cordes", n, 7 * c, 0.4, k), debut, 0.055, (-0.6, 0, 0.6)[k], 0.5)

        # Pause : trois coups ensemble sur la clave, puis l'accord final
        if pause:
            for h in (0, 3, 6):
                for n in (*accord, accord[0] + 12):
                    p.poser(("piano", n, 1.6 * c, 0.95), debut + h * c, 0.17, -0.2, 0.2, 0.002)
                p.poser(("contrebasse", basse, 1.6 * c), debut + h * c, 0.55, 0, 0.05, 0.002)
                p.poser("timbale", debut + h * c, 0.32, 0.15, 0.3, 0.002)
                p.poser("claque", debut + h * c, 0.24, -0.35, 0.2, 0.002)

    # Mélodie : une phrase d'appel, puis la phrase haute ; la dernière phrase est toujours la haute
    for q in range(phrases):
        debut = (entree + 4 * q) * 8 * c
        sommet = (phrases - 1 - q) % 2 == 0
        if douce:
            for h, n, d in SALSA_FLUTE_2 if sommet else SALSA_FLUTE:
                p.poser(("flute", n, d * c * 0.92), debut + h * c, 0.19, 0.12, 0.4)
                if sommet and d > 1:
                    p.poser(("marimba", n - 12, 1.0, 0.5), debut + h * c, 0.12, 0.4, 0.3)
            continue
        fort = 1.0 if q == phrases - 1 else 0.8
        for h, n, d in SALSA_SOMMET if sommet else SALSA_APPEL:
            accord = SALSA[min(3, h // 8)][1]
            tenue = min(d * c * (0.62 if d == 1 else 0.85), 0.8)
            p.poser(("trompette", n, tenue, fort), debut + h * c, 0.24 * fort, 0.22, 0.25)
            p.poser(("trompette", dessous(n, accord), tenue, fort * 0.9), debut + h * c, 0.16 * fort, 0.42, 0.25)
            p.poser(("trombone", n - 12, tenue, fort), debut + h * c, 0.2 * fort, -0.45, 0.25)
            if sommet:
                p.poser(("trombone", dessous(n, accord) - 12, tenue, fort), debut + h * c, 0.15, -0.6, 0.25)

    # Fin
    fin = mesures * 8 * c
    if douce:
        for k, n in enumerate((43, 55, 59, 62, 66, 69, 74)):
            p.poser(("guitare", n, 2.2), fin + k * 0.035, 0.2, -0.3 + 0.1 * k, 0.4)
        p.poser(("flute", 79, 1.3, 0.5), fin, 0.17, 0.12, 0.5)
        for k, n in enumerate((59, 62, 67)):
            p.poser(("cordes", n, 1.5, 0.4, k), fin, 0.07, (-0.6, 0, 0.6)[k], 0.5)
        p.poser(("contrebasse", 43, 1.8), fin, 0.5, 0, 0.05)
        p.poser("conga", fin, 0.3, -0.35, 0.3)
    else:
        for n in (43, 55, 59, 62, 67, 71, 74, 79):
            p.poser(("piano", n, 1.2, 1.0), fin, 0.17, -0.2, 0.3, 0.002)
        for nom, n, v, pan in (("trompette", 83, .26, .22), ("trompette", 79, .2, .42), ("trompette", 74, .16, .1),
                               ("trombone", 67, .22, -.45), ("trombone", 59, .18, -.6), ("trombone", 55, .16, -.3)):
            p.poser((nom, n, 0.34, 1.0), fin, v, pan, 0.45, 0.003)
        p.poser(("contrebasse", 43, 0.9), fin, 0.6, 0, 0.05, 0.002)
        for nom, v in (("cymbale", .16), ("timbale", .38), ("tumba", .4), ("cloche", .16), ("grosse caisse", .4)):
            p.poser(nom, fin, v, 0.1, 0.3, 0.002)
    return p.mixer(1.6 if douce else 1.2, 0.72, fin * 0.6, -2.5, 4.5 if douce else 6), 60 / temps


# --- Valse lente ---------------------------------------------------------------------------
# (basse, accord, mélodie de la mesure : temps, note, durée en temps)

VALSE_DEBUT = [
    (41, (57, 60, 65), [(0, 69, 2), (2, 72, 1)]),
    (38, (57, 62, 65), [(0, 77, 1.5), (1.5, 76, 0.5), (2, 74, 1)]),
    (43, (58, 62, 65), [(0, 70, 2), (2, 74, 1)]),
    (36, (58, 60, 64), [(0, 72, 1), (1, 67, 1), (2, 70, 1)]),
]
VALSE_MILIEU = [
    (38, (57, 62, 65), [(0, 69, 1), (1, 74, 1), (2, 77, 1)]),
    (45, (57, 60, 64), [(0, 76, 2), (2, 72, 1)]),
    (46, (58, 62, 65), [(0, 74, 1.5), (1.5, 77, 0.5), (2, 82, 1)]),
    (36, (58, 60, 67), [(0, 79, 2), (2, 76, 1)]),
]
VALSE_FIN = [
    (46, (58, 62, 65), [(0, 77, 2), (2, 79, 1)]),
    (45, (57, 60, 64), [(0, 81, 1.5), (1.5, 79, 0.5), (2, 76, 1)]),
    (43, (58, 62, 65), [(0, 77, 1), (1, 74, 1), (2, 70, 1)]),
    (36, (58, 60, 64), [(0, 74, 1), (1, 72, 1), (2, 76, 1)]),
]
# Danse Assise : une longue note par mesure, comme une respiration (en ré majeur).
ASSISE_DEBUT = [
    (38, (57, 62, 66), [(0, 78, 3)]),
    (47, (59, 62, 66), [(0, 74, 2), (2, 76, 1)]),
    (43, (59, 62, 67), [(0, 71, 3)]),
    (45, (57, 61, 64), [(0, 73, 2), (2, 69, 1)]),
]
ASSISE_MILIEU = [
    (47, (59, 62, 66), [(0, 74, 3)]),
    (42, (57, 61, 66), [(0, 81, 2), (2, 78, 1)]),
    (43, (59, 62, 67), [(0, 79, 3)]),
    (45, (57, 61, 64), [(0, 76, 2), (2, 73, 1)]),
]
ASSISE_FIN = [
    (43, (59, 62, 67), [(0, 83, 3)]),
    (42, (57, 62, 66), [(0, 81, 2), (2, 78, 1)]),
    (40, (59, 62, 67), [(0, 79, 2), (2, 76, 1)]),
    (45, (57, 61, 64), [(0, 73, 2), (2, 76, 1)]),
]


def valse(duree, assise=False):
    p = Piste(duree, 11, dict(contrebasse=0.8, guitare=1.2, balai=1.8) if assise else
              dict(contrebasse=0.8, guitare=1.8, piano=1.15, balai=2.0))
    mesures, temps = caler(duree, 3, 84, 90, 2.9 if assise else 2.6, minimum=5)
    entree, phrases = blocs(mesures)
    debut_, milieu, fin_ = (ASSISE_DEBUT, ASSISE_MILIEU, ASSISE_FIN) if assise else (VALSE_DEBUT, VALSE_MILIEU, VALSE_FIN)
    suite = [(-1, k, debut_[k]) for k in range(entree)]
    for q in range(phrases):
        motif = fin_ if q == phrases - 1 else (debut_ if entree < 4 and q == 0 else milieu)
        suite += [(q, k, motif[k]) for k in range(4)]

    for m, (q, k, (basse, accord, melodie)) in enumerate(suite):
        t0 = m * 3 * temps
        plein = q >= 0
        dernier = q == phrases - 1
        # Accompagnement : temps 1 marqué, 2 et 3 plus légers
        if assise:
            for j, n in enumerate((basse + 12, accord[0], accord[1], accord[2], accord[1], accord[0])):
                p.poser(("guitare", n, 1.5 * temps, 0.5), t0 + j * temps / 2, 0.32 if j == 0 else 0.23, -0.3, 0.35)
        else:
            p.poser(("piano", basse, 2.6 * temps, 0.55), t0, 0.26, -0.15, 0.35)
            for b in (1, 2):
                for n in accord:
                    p.poser(("piano", n, 0.8 * temps, 0.35), t0 + b * temps, 0.095 if b == 1 else 0.08, -0.2, 0.35)
                    if plein:
                        p.poser(("guitare", n, 0.8 * temps, 0.4), t0 + b * temps + 0.012 * (n % 5), 0.055, 0.4, 0.3)
        if plein:
            p.poser(("contrebasse", basse if basse >= 40 else basse + 12, 2.4 * temps, 0.5), t0, 0.3, 0, 0.1)
            for j, n in enumerate((*accord, accord[1] + 12)):
                p.poser(("cordes", n, 3 * temps, 0.7 if dernier else 0.45, j), t0 - (0.1 if m else 0),
                        0.1 if dernier else 0.07, (-0.7, 0.25, 0.7, -0.3)[j], 0.5)
            if not assise:
                p.poser("balai", t0 + temps, 0.03, 0.3, 0.3)
                p.poser("balai", t0 + 2 * temps, 0.025, 0.3, 0.3)
        # Mélodie : piano seul, puis violons (ou flûte) par-dessus
        for b, n, d in melodie:
            quand = t0 + b * temps
            if assise:
                p.poser(("flute", n, d * temps * 0.95, 0.5), quand, 0.17 if plein else 0.14, 0.1, 0.5)
                if dernier:
                    p.poser(("cordes", n, d * temps, 0.6, 9), quand - 0.08, 0.13, 0.4, 0.5)
            else:
                p.poser(("piano", n, d * temps, 0.75), quand, 0.3 if not plein else 0.2, 0.1, 0.4)
                if plein:
                    p.poser(("cordes", n, d * temps, 0.8, 9), quand - 0.09, 0.24 if dernier else 0.17, 0.25, 0.5)
                    if dernier:
                        p.poser(("cordes", n - 12, d * temps, 0.7, 10), quand - 0.09, 0.13, -0.35, 0.5)

    fin = len(suite) * 3 * temps
    tonique = (38, 50, 57, 62, 66, 69, 74) if assise else (41, 53, 57, 60, 65, 69, 77)
    for j, n in enumerate(tonique):  # accord de tonique égrené, qui s'éteint
        p.poser(("guitare" if assise else "piano", n, 2.8, 0.5), fin + j * 0.09, 0.2, -0.3 + 0.1 * j, 0.45)
    p.poser(("contrebasse", tonique[0] + (12 if tonique[0] < 40 else 0), 2.2, 0.5), fin, 0.28, 0, 0.1)
    for j, n in enumerate(tonique[2:5]):
        p.poser(("cordes", n, 1.6, 0.5, j), fin - 0.1, 0.1, (-0.6, 0.2, 0.6)[j], 0.6)
    p.poser(("flute" if assise else "cordes", tonique[-1], 1.6, 0.5), fin, 0.13 if assise else 0.14, 0.2, 0.6)
    son = p.mixer(2.4, 0.75, fin * 0.7, 0 if assise else -1, 5)
    n = int(1.5 * SR)
    son[-n:] *= (np.cos(np.linspace(0, np.pi / 2, n)) ** 1.5)[:, None]
    return son, 60 / temps


# --- Danses en ligne -----------------------------------------------------------------------

LIGNE = [(38, (57, 62, 66)), (35, (59, 62, 66)), (43, (59, 62, 67)), (45, (57, 61, 64))]
LIGNE_REFRAIN = [(0, 78, 1), (1, 81, 1), (3, 78, 1), (4, 76, 1), (6, 74, 2), (8, 74, 1), (9, 78, 1), (11, 74, 1),
                 (12, 71, 3), (16, 71, 1), (17, 74, 1), (19, 79, 1), (20, 78, 1), (22, 76, 2), (24, 76, 1),
                 (25, 73, 1), (27, 76, 1), (28, 81, 3)]
LIGNE_SOMMET = [(0, 81, 2), (2, 78, 1), (3, 81, 2), (6, 83, 1), (7, 81, 1), (8, 78, 3), (12, 74, 1), (13, 76, 1),
                (14, 78, 2), (16, 79, 2), (18, 83, 1), (19, 79, 2), (22, 76, 1), (23, 74, 1), (24, 73, 2),
                (26, 76, 2), (28, 81, 1), (29, 79, 1), (30, 76, 2)]
# Danse Assise : des noires, faciles à suivre avec les bras et les mains (en sol majeur).
ASSISE_LIGNE = [(43, (59, 62, 67)), (48, (60, 64, 67)), (45, (57, 60, 64)), (38, (57, 62, 66))]
ASSISE_REFRAIN = [(0, 71, 2), (2, 74, 2), (4, 79, 3), (8, 76, 2), (10, 74, 2), (12, 72, 3), (16, 72, 2), (18, 76, 2),
                  (20, 81, 3), (24, 78, 2), (26, 76, 2), (28, 74, 3)]
ASSISE_SOMMET = [(0, 79, 2), (2, 78, 2), (4, 74, 3), (8, 76, 2), (10, 79, 2), (12, 84, 3), (16, 81, 2), (18, 79, 2),
                 (20, 76, 3), (24, 74, 2), (26, 76, 2), (28, 78, 3)]


def ligne(duree, assise=False):
    p = Piste(duree, 13, dict(contrebasse=0.8, guitare=1.3, mains=1.5, maracas=1.8) if assise else
              {"contrebasse": 0.68, "grosse caisse": 0.85, "piano": 1.5, "mains": 1.5, "charleston": 1.9,
               "ouvert": 1.9, "trompette": 1.8, "trombone": 1.8, "cordes": 1.3})
    mesures, temps = caler(duree, 4, *((118, 122) if assise else (120, 130)), 1.8, minimum=5)
    c = temps / 2
    entree, phrases = blocs(mesures)
    accords = ASSISE_LIGNE if assise else LIGNE

    for m in range(mesures):
        debut = m * 8 * c
        q = (m - entree) // 4 if m >= entree else -1
        reste = phrases - 1 - q
        place = (m - entree) % 4
        basse, accord = accords[place]
        # Rythme : régulier du début à la fin, pour caler les pas
        for h in (0, 4) if assise else (0, 2, 4, 6):
            p.poser("grosse caisse", debut + h * c, 0.38 if assise else 0.55, 0, 0.04, 0.001)
        for h in (2, 6):
            p.poser("mains", debut + h * c, 0.3, 0.1, 0.3, 0.002)
        for h in range(8):
            if assise:
                p.poser("maracas", debut + h * c, 0.07 if h % 2 == 0 else 0.045, 0.4, 0.1)
            else:
                p.poser("ouvert" if h % 2 else "charleston", debut + h * c, 0.075 if h % 2 else 0.09, 0.35, 0.08, 0.002)
        if place == 3 and not assise:  # relance de fin de phrase
            for k, h in enumerate((5, 6, 6.5, 7, 7.5)):
                p.poser("bongo" if k % 2 else "conga", debut + h * c, 0.2 + 0.03 * k, -0.3, 0.25)
        if assise and q < 0:  # l'accord égrené au marimba, reconnaissable dès la première seconde
            for h, n in ((0, accord[0]), (1, accord[1]), (2, accord[2]), (3, accord[1] + 12), (4, accord[0] + 12), (6, accord[2])):
                p.poser(("marimba", n + 12, 0.9, 0.8), debut + h * c, 0.3, 0.15, 0.3)
        # Basse et accords (dès la deuxième mesure d'entrée pour laisser le rythme seul au début)
        if q >= 0 or m >= max(1, entree - 1):
            if assise:
                for h, n in ((0, basse), (4, basse + 7 if basse < 44 else basse - 5)):
                    p.poser(("contrebasse", n, 3 * c), debut + h * c, 0.4, 0, 0.05)
            else:
                for h in range(8):
                    p.poser(("contrebasse", basse + (12 if h % 2 or basse < 37 else 0), 0.85 * c),
                            debut + h * c, 0.42 if h % 2 == 0 else 0.3, 0, 0.04, 0.002)
        if q >= 0:
            for h in (2, 6) if assise else (1, 3, 5, 7):
                for j, n in enumerate(accord):
                    if assise:
                        p.poser(("guitare", n, 1.6 * c, 0.55), debut + h * c + 0.012 * j, 0.12, -0.35, 0.25)
                    else:
                        p.poser(("piano", n + 12, 0.7 * c, 0.75), debut + h * c, 0.085, -0.35, 0.2, 0.002)
            if assise or reste == 0:
                for j, n in enumerate(accord):
                    p.poser(("cordes", n + 12, 7.5 * c, 0.5, j), debut, 0.05, (-0.7, 0, 0.7)[j], 0.4)
            if not assise and reste == 0:  # cuivres en réponse dans la dernière phrase
                for h, d in ((0, 1), (3, 1), (5, 2)) if place != 3 else ((0, 1), (2, 1), (4, 1), (6, 2)):
                    for j, n in enumerate(accord):
                        p.poser(("trombone" if j == 0 else "trompette", n + (0 if j == 0 else 12), d * c * 0.75, 0.9),
                                debut + h * c, 0.11, (-0.5, 0.5, 0.3)[j], 0.25)

    for q in range(phrases):
        debut = (entree + 4 * q) * 8 * c
        sommet = (phrases - 1 - q) % 2 == 0
        if assise:
            for h, n, d in ASSISE_SOMMET if sommet else ASSISE_REFRAIN:
                p.poser(("marimba", n, 1.0, 0.8), debut + h * c, 0.3, 0.15, 0.3)
                p.poser(("accordeon", n, d * c * 0.9, 0.5), debut + h * c, 0.15 if sommet else 0.1, -0.1, 0.3)
            continue
        for h, n, d in LIGNE_SOMMET if sommet else LIGNE_REFRAIN:
            accord = LIGNE[min(3, h // 8)][1]
            p.poser(("accordeon", n, d * c * 0.85), debut + h * c, 0.27, 0.12, 0.25)
            p.poser(("accordeon", dessous(n, accord), d * c * 0.85), debut + h * c, 0.15, 0.3, 0.25)

    fin = mesures * 8 * c
    tonique = (43, 55, 59, 62, 67, 71, 79) if assise else (38, 50, 57, 62, 66, 74, 81, 86)
    for j, n in enumerate(tonique):
        p.poser(("guitare" if assise else "piano", n, 1.5, 0.9), fin + (0.02 * j if assise else 0), 0.19, -0.2, 0.35, 0.002)
    for n in tonique[-3:]:
        p.poser(("accordeon", n, 0.9 if assise else 0.5), fin, 0.13 if assise else 0.19, 0.1, 0.4, 0.002)
    p.poser(("contrebasse", tonique[0], 1.2), fin, 0.5, 0, 0.05, 0.002)
    for nom, v in ((("mains", .32), ("grosse caisse", .4)) if assise
                   else (("mains", .35), ("grosse caisse", .6), ("cymbale", .16))):
        p.poser(nom, fin, v, 0, 0.35, 0.001)
    if assise:
        p.poser(("marimba", 79, 1.2, 0.8), fin, 0.3, 0.15, 0.4)
    else:
        for nom, n, pan in (("trombone", 62, -.5), ("trompette", 74, .5), ("trompette", 78, .3)):
            p.poser((nom, n, 0.35, 1.0), fin, 0.18, pan, 0.45, 0.002)
    return p.mixer(1.3, 0.78, fin * 0.6, -3, 7), 60 / temps


MORCEAUX = {
    "salsa-soiree": salsa,
    "salsa-douce": functools.partial(salsa, douce=True),
    "valse-lente": valse,
    "valse-assise": functools.partial(valse, assise=True),
    "ligne-soiree": ligne,
    "ligne-assise": functools.partial(ligne, assise=True),
}


def composer(code: str, duree: float) -> tuple[np.ndarray, float]:
    """Le morceau (stéréo, 48 kHz) et son tempo en battements par minute."""
    if not DUREE_MIN <= duree <= DUREE_MAX:
        raise ValueError(f"durée entre {DUREE_MIN} et {DUREE_MAX} secondes")
    return MORCEAUX[code](duree)


def main():
    if len(sys.argv) not in (3, 4) or sys.argv[1] not in MORCEAUX:
        sys.exit(f"usage : composer.py <{'|'.join(MORCEAUX)}> <sortie.wav> [durée]")
    catalogue = {m["code"]: m for m in json.loads(CATALOGUE.read_text(encoding="utf-8"))}
    duree = float(sys.argv[3]) if len(sys.argv) == 4 else catalogue[sys.argv[1]]["duree_s"]
    son, tempo = composer(sys.argv[1], duree)
    with wave.open(sys.argv[2], "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((son * 32767).astype("<i2").tobytes())
        f.writeframes(bytes(SR * 2))  # une demi-seconde de silence : la vidéo ne reprend jamais le début
    print(f"{sys.argv[1]} : {duree:g} s à {tempo:.0f} battements par minute")


if __name__ == "__main__":
    main()
