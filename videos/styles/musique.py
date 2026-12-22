"""Musique originale de chaque style, entièrement synthétisée (aucun échantillon, aucun droit tiers).

Usage : python3 musique.py <style> <sortie.wav>
Valse à 80 battements par minute, six mesures, calée sur les coupes de commun.js.
"""
import sys
import wave

import numpy as np

SR = 48000
TEMPS = 0.75
DUREE = 13.5

# (basse, accord, mélodie) par mesure ; la mélodie donne (temps, note MIDI).
MESURES = [
    (48, (60, 64, 67), [(0, 76), (1, 79), (2, 76)]),
    (45, (60, 64, 69), [(0, 81), (1.5, 79), (2, 76)]),
    (41, (60, 65, 69), [(0, 77), (1, 81), (2, 84)]),
    (43, (59, 62, 67), [(0, 83), (1.5, 81), (2, 79)]),
    (48, (60, 64, 67), [(0, 84), (1, 79), (2, 76)]),
    (48, (60, 64, 67), [(0, 72)]),
]


def freq(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def lame(note, duree, partiels, chute):
    """Lame ou cloche : quelques partiels qui s'éteignent, les aigus plus vite."""
    t = np.arange(int(duree * SR)) / SR
    son = sum(a * np.sin(2 * np.pi * freq(note) * r * t) * np.exp(-t * chute * (1 + 0.6 * i))
              for i, (r, a) in enumerate(partiels))
    return son * np.minimum(1, t / 0.003)


def corde(note, duree, brillance, graine):
    """Corde pincée (Karplus-Strong), calculée période par période."""
    periode = SR / freq(note)
    n = int(periode)
    rng = np.random.default_rng(graine)
    boucle = rng.uniform(-1, 1, n)
    for _ in range(brillance):
        boucle = (boucle + np.roll(boucle, 1)) / 2
    tours = [boucle]
    for _ in range(int(duree * SR / n) + 1):
        boucle = 0.997 * (0.5 * boucle + 0.5 * np.roll(boucle, 1))
        tours.append(boucle)
    son = np.concatenate(tours)
    # Rééchantillonnage : la boucle a une longueur entière (plus un demi-échantillon de filtre).
    son = np.interp(np.arange(int(duree * SR)) * (n + 0.5) / periode, np.arange(len(son)), son)
    return son * np.linspace(1, 0, len(son)) ** 0.5


MARIMBA = [(1, 1), (3.93, 0.28), (9.2, 0.08)]
VIBRAPHONE = [(1, 1), (4, 0.22), (10, 0.05)]
BOITE = [(1, 1), (2.0, 0.25), (5.4, 0.3), (8.9, 0.1)]

STYLES = {
    "silhouettes": dict(
        chant=lambda n, i: lame(n - 12, 1.4, MARIMBA, 5), accord=lambda n, i: lame(n, 0.9, MARIMBA, 7),
        basse=lambda n, i: corde(n, 2.0, 6, i), pouls="tambour"),
    "serigraphie": dict(
        chant=lambda n, i: lame(n, 2.2, VIBRAPHONE, 2.4), accord=lambda n, i: corde(n, 0.7, 3, i),
        basse=lambda n, i: corde(n, 1.6, 8, i), pouls="maracas"),
    "trait": dict(
        chant=lambda n, i: corde(n - 12, 2.6, 2, i), accord=lambda n, i: corde(n - 12, 2.2, 4, i) * 0.7,
        basse=lambda n, i: corde(n, 2.4, 5, i), pouls=None),
    "popup": dict(
        chant=lambda n, i: lame(n + 12, 2.0, BOITE, 3.2), accord=lambda n, i: corde(n, 0.45, 3, i),
        basse=lambda n, i: corde(n, 0.9, 6, i), pouls="papier"),
}


def bruit(duree, chute, passe_haut, graine):
    t = np.arange(int(duree * SR)) / SR
    b = np.random.default_rng(graine).normal(0, 1, len(t))
    if passe_haut:
        b = np.diff(b, prepend=0)
    else:
        b = np.convolve(b, np.ones(12) / 12, "same")
    return b * np.exp(-t * chute) * np.minimum(1, t / 0.004)


def composer(style):
    s = STYLES[style]
    piste = np.zeros((int((DUREE + 3) * SR), 2))

    def poser(son, quand, volume, pan=0.0):
        i = int(quand * SR)
        fin = min(len(piste), i + len(son))
        son = son[: fin - i, None]
        piste[i:fin] += son * volume * np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)])

    for m, (basse, accord, melodie) in enumerate(MESURES):
        debut = m * 3 * TEMPS
        derniere = m == len(MESURES) - 1
        poser(s["basse"](basse, m), debut, 0.42)
        for temps, note in melodie:
            poser(s["chant"](note, m * 10 + int(temps * 2)), debut + temps * TEMPS, 0.34, 0.15)
        if derniere:  # accord final égrené
            for i, note in enumerate((*accord, accord[0] + 12)):
                poser(s["accord"](note, 90 + i), debut + (1 + i * 0.12) * TEMPS, 0.2, -0.3 + 0.2 * i)
            continue
        for temps in (1, 2):
            for i, note in enumerate(accord):
                poser(s["accord"](note, m * 20 + temps * 5 + i), debut + temps * TEMPS + i * 0.012, 0.13, -0.35 + 0.2 * i)
        if s["pouls"] == "tambour":
            t = np.arange(int(0.35 * SR)) / SR
            poser(np.sin(2 * np.pi * (62 * t + 3.2 * (1 - np.exp(-t * 28)))) * np.exp(-t * 11), debut, 0.5)
        if s["pouls"] == "maracas":
            for k in range(6):
                poser(bruit(0.09, 45, True, m * 6 + k), debut + k * TEMPS / 2, 0.05 if k % 2 else 0.028, 0.4)

    if s["pouls"] == "papier":  # cartes qui se relèvent et pancartes qui tombent
        for quand in (0.02, 4.5, 4.6, 5.35, 9.0):
            poser(bruit(0.22, 16, False, int(quand * 100)), quand, 0.3, 0.1)
    if s["pouls"] == "tambour":  # souffle de la mer
        n = np.random.default_rng(3).normal(0, 1, len(piste))
        n = np.convolve(n, np.ones(60) / 60, "same")
        poser(n * (0.6 + 0.4 * np.sin(np.arange(len(n)) / SR * 1.4)), 0, 0.12)

    # Petite pièce : quelques échos courts, croisés entre les deux oreilles.
    sec = piste.copy()
    for retard, gain in ((0.031, 0.2), (0.053, 0.16), (0.089, 0.12), (0.137, 0.08)):
        d = int(retard * SR)
        piste[d:] += sec[:-d, ::-1] * gain
    piste = piste[: int(DUREE * SR)]
    fondu = int(0.6 * SR)
    piste[-fondu:] *= np.linspace(1, 0, fondu)[:, None]
    return piste / np.abs(piste).max() * 0.7


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in STYLES:
        sys.exit(f"usage : musique.py <{'|'.join(STYLES)}> <sortie.wav>")
    son = (composer(sys.argv[1]) * 32767).astype("<i2")
    with wave.open(sys.argv[2], "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(son.tobytes())


if __name__ == "__main__":
    main()
