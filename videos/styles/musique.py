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
VALSE = [
    (48, (60, 64, 67), [(0, 76), (1, 79), (2, 76)]),
    (45, (60, 64, 69), [(0, 81), (1.5, 79), (2, 76)]),
    (41, (60, 65, 69), [(0, 77), (1, 81), (2, 84)]),
    (43, (59, 62, 67), [(0, 83), (1.5, 81), (2, 79)]),
    (48, (60, 64, 67), [(0, 84), (1, 79), (2, 76)]),
    (48, (60, 64, 67), [(0, 72)]),
]
BALADE = [
    (50, (62, 65, 69), [(0, 81), (1, 79), (2, 77)]),
    (43, (59, 62, 67), [(0, 79), (1.5, 81), (2, 83)]),
    (48, (60, 64, 67), [(0, 84), (1, 83), (2, 79)]),
    (41, (60, 65, 69), [(0, 81), (1, 77), (2, 76)]),
    (43, (59, 62, 67), [(0, 74), (1, 79), (2, 83)]),
    (48, (60, 64, 67), [(0, 84)]),
]
# Cinq notes seulement (do, ré, mi, sol, la), pour les styles venus d'Asie.
CINQ_NOTES = [
    (45, (57, 64, 69), [(0, 76), (1.5, 79), (2, 81)]),
    (48, (60, 67, 72), [(0, 84), (1, 81), (2, 79)]),
    (50, (62, 69, 74), [(0, 81), (1.5, 79), (2, 76)]),
    (43, (62, 67, 74), [(0, 74), (1, 76), (2, 79)]),
    (45, (57, 64, 69), [(0, 81), (1.5, 79), (2, 76)]),
    (45, (57, 64, 69), [(0, 69)]),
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


def nappe(note, duree, partiels, attaque):
    """Son tenu (orgue, verre, synthétiseur) : attaque douce et léger vibrato."""
    t = np.arange(int(duree * SR)) / SR
    phase = 2 * np.pi * freq(note) * t + 0.12 * np.sin(2 * np.pi * 4.8 * t)
    son = sum(a * np.sin(r * phase) for r, a in partiels)
    return son * np.minimum(1, t / attaque) * np.minimum(1, (duree - t) / (duree * 0.45))


MARIMBA = [(1, 1), (3.93, 0.28), (9.2, 0.08)]
VIBRAPHONE = [(1, 1), (4, 0.22), (10, 0.05)]
PIANO = [(1, 1), (2.001, 0.45), (3.003, 0.22), (4.007, 0.12), (5.012, 0.05)]
VERRE = [(1, 1), (2, 0.18), (3, 0.05)]
ORGUE = [(1, 1), (2, 0.5), (3, 0.22), (4, 0.15), (6, 0.06)]
SYNTHE = [(1, 1), (2, 0.5), (3, 0.33), (4, 0.2), (5, 0.12)]

STYLES = {
    "silhouettes": dict(
        chant=lambda n, i: lame(n - 12, 1.4, MARIMBA, 5), accord=lambda n, i: lame(n, 0.9, MARIMBA, 7),
        basse=lambda n, i: corde(n, 2.0, 6, i), pouls="tambour"),
}


# Ambiances des autres styles : les mêmes réglages, partagés par plusieurs films.
AMBIANCES = {
    "verre": dict(
        chant=lambda n, i: nappe(n, 1.5, VERRE, 0.05), accord=lambda n, i: nappe(n, 0.8, VERRE, 0.08) * 0.6,
        basse=lambda n, i: nappe(n, 2.2, ORGUE, 0.12) * 0.7, pouls=None),
    "synthe": dict(
        chant=lambda n, i: nappe(n, 1.1, SYNTHE, 0.02) * 0.6, accord=lambda n, i: nappe(n - 12, 0.9, SYNTHE, 0.06) * 0.6,
        basse=lambda n, i: nappe(n - 12, 1.8, SYNTHE, 0.01), pouls="battement"),
}
# style : (ambiance, mélodie, transposition en demi-tons)
PARTITIONS = {
    "lanterne": ("verre", BALADE, -2), "neon": ("synthe", BALADE, 0), "lucioles": ("verre", CINQ_NOTES, 0),
    "fete": ("synthe", VALSE, 0),
}
MORCEAUX = {nom: (son, VALSE, 0) for nom, son in STYLES.items()}
MORCEAUX |= {nom: (AMBIANCES[a], melodie, ton) for nom, (a, melodie, ton) in PARTITIONS.items()}


def composer(style):
    s, mesures, ton = MORCEAUX[style]
    mesures = [(b + ton, tuple(n + ton for n in a), [(t, n + ton) for t, n in m]) for b, a, m in mesures]
    piste = np.zeros((int((DUREE + 3) * SR), 2))

    def poser(son, quand, volume, pan=0.0):
        i = int(quand * SR)
        fin = min(len(piste), i + len(son))
        son = son[: fin - i, None]
        piste[i:fin] += son * volume * np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)])

    for m, (basse, accord, melodie) in enumerate(mesures):
        debut = m * 3 * TEMPS
        derniere = m == len(mesures) - 1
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
        if s["pouls"] in ("tambour", "battement"):
            t = np.arange(int(0.35 * SR)) / SR
            poser(np.sin(2 * np.pi * (62 * t + 3.2 * (1 - np.exp(-t * 28)))) * np.exp(-t * 11), debut, 0.5)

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


def signature():
    """La signature sonore de Danse Santé : trois notes qui montent, avec le logo (sol, do, mi)."""
    piste = np.zeros((int(3 * SR), 2))
    for quand, note, volume in ((0, 67, 0.7), (0.3, 72, 0.8), (0.6, 76, 1), (0.6, 60, 0.5), (0.6, 67, 0.35)):
        son = lame(note, 2.4, VIBRAPHONE, 2.0) + 0.5 * lame(note, 2.4, PIANO, 2.4)
        i = int(quand * SR)
        piste[i:i + len(son)] += son[: len(piste) - i, None] * volume
    piste[-int(0.5 * SR):] *= np.linspace(1, 0, int(0.5 * SR))[:, None]
    return piste / np.abs(piste).max() * 0.6


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in (*MORCEAUX, "signature"):
        sys.exit(f"usage : musique.py <signature|{'|'.join(MORCEAUX)}> <sortie.wav>")
    son = ((signature() if sys.argv[1] == "signature" else composer(sys.argv[1])) * 32767).astype("<i2")
    with wave.open(sys.argv[2], "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(son.tobytes())


if __name__ == "__main__":
    main()
