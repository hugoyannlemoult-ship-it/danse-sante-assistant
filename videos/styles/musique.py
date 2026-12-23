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
BERCEUSE = [
    (53, (60, 65, 69), [(0, 81), (1, 84), (2, 81)]),
    (50, (62, 65, 69), [(0, 77), (1.5, 79), (2, 81)]),
    (46, (62, 65, 70), [(0, 82), (1, 81), (2, 77)]),
    (48, (60, 64, 67), [(0, 79), (1, 76), (2, 79)]),
    (53, (60, 65, 69), [(0, 81), (1, 77), (2, 72)]),
    (53, (60, 65, 69), [(0, 77)]),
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
BOITE = [(1, 1), (2.0, 0.25), (5.4, 0.3), (8.9, 0.1)]
PIANO = [(1, 1), (2.001, 0.45), (3.003, 0.22), (4.007, 0.12), (5.012, 0.05)]
VERRE = [(1, 1), (2, 0.18), (3, 0.05)]
ORGUE = [(1, 1), (2, 0.5), (3, 0.22), (4, 0.15), (6, 0.06)]
CARRE = [(1, 1), (3, 0.33), (5, 0.2), (7, 0.14), (9, 0.11)]
SYNTHE = [(1, 1), (2, 0.5), (3, 0.33), (4, 0.2), (5, 0.12)]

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


# Ambiances des autres styles : les mêmes réglages, partagés par plusieurs films.
AMBIANCES = {
    "piano": dict(
        chant=lambda n, i: lame(n, 2.4, PIANO, 1.9), accord=lambda n, i: lame(n, 1.4, PIANO, 2.6) * 0.7,
        basse=lambda n, i: lame(n, 2.4, PIANO, 1.5), pouls=None),
    "salon": dict(
        chant=lambda n, i: lame(n, 1.6, PIANO, 3), accord=lambda n, i: corde(n, 0.5, 3, i),
        basse=lambda n, i: corde(n - 12, 1.8, 7, i) * 1.3, pouls="maracas"),
    "verre": dict(
        chant=lambda n, i: nappe(n, 1.5, VERRE, 0.05), accord=lambda n, i: nappe(n, 0.8, VERRE, 0.08) * 0.6,
        basse=lambda n, i: nappe(n, 2.2, ORGUE, 0.12) * 0.7, pouls=None),
    "koto": dict(
        chant=lambda n, i: corde(n - 12, 2.8, 1, i), accord=lambda n, i: corde(n, 1.6, 3, i) * 0.6,
        basse=lambda n, i: corde(n, 2.4, 4, i), pouls="tambour doux"),
    "guitare": dict(
        chant=lambda n, i: corde(n - 12, 2.2, 3, i) * 1.1, accord=lambda n, i: corde(n - 12, 1.4, 4, i) * 0.8,
        basse=lambda n, i: corde(n - 12, 2.0, 6, i) * 1.2, pouls="maracas"),
    "jouet": dict(
        chant=lambda n, i: lame(n, 1.0, MARIMBA, 6), accord=lambda n, i: lame(n + 12, 0.6, BOITE, 7) * 0.6,
        basse=lambda n, i: corde(n, 0.8, 7, i), pouls="maracas"),
    "console": dict(
        chant=lambda n, i: nappe(n, 0.5, CARRE, 0.004) * 0.6, accord=lambda n, i: nappe(n, 0.22, CARRE, 0.004) * 0.6,
        basse=lambda n, i: nappe(n, 0.8, CARRE, 0.004) * 0.7, pouls="maracas"),
    "synthe": dict(
        chant=lambda n, i: nappe(n, 1.1, SYNTHE, 0.02) * 0.6, accord=lambda n, i: nappe(n - 12, 0.9, SYNTHE, 0.06) * 0.6,
        basse=lambda n, i: nappe(n - 12, 1.8, SYNTHE, 0.01), pouls="battement"),
}
# style : (ambiance, mélodie, transposition en demi-tons)
PARTITIONS = {
    "vitrail": ("verre", BERCEUSE, 0), "aquarelle": ("piano", BERCEUSE, 0), "encre": ("koto", CINQ_NOTES, 0),
    "lanterne": ("verre", BALADE, -2), "gravure": ("guitare", BERCEUSE, -2), "affiche": ("guitare", BALADE, 0),
    "popart": ("salon", BALADE, 2), "artdeco": ("salon", VALSE, -2), "bauhaus": ("jouet", BALADE, 0),
    "suisse": ("piano", BALADE, 2), "papiers": ("salon", BERCEUSE, 0), "pictogramme": ("jouet", VALSE, 2),
    "craie": ("guitare", VALSE, 2), "neon": ("synthe", BALADE, 0), "lucioles": ("verre", CINQ_NOTES, 0),
    "retro": ("salon", BERCEUSE, 3), "pixel": ("console", VALSE, 0), "crayon": ("jouet", BERCEUSE, 0),
    "huile": ("piano", VALSE, -3), "estampe": ("koto", CINQ_NOTES, 3),
}
MORCEAUX = {nom: (son, VALSE, 0) for nom, son in STYLES.items()}
MORCEAUX |= {nom: (AMBIANCES[a], melodie, ton) for nom, (a, melodie, ton) in PARTITIONS.items()}


def bruit(duree, chute, passe_haut, graine):
    t = np.arange(int(duree * SR)) / SR
    b = np.random.default_rng(graine).normal(0, 1, len(t))
    if passe_haut:
        b = np.diff(b, prepend=0)
    else:
        b = np.convolve(b, np.ones(12) / 12, "same")
    return b * np.exp(-t * chute) * np.minimum(1, t / 0.004)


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
        if s["pouls"] in ("tambour", "tambour doux", "battement"):
            t = np.arange(int(0.35 * SR)) / SR
            poser(np.sin(2 * np.pi * (62 * t + 3.2 * (1 - np.exp(-t * 28)))) * np.exp(-t * 11), debut, 0.25 if s["pouls"] == "tambour doux" else 0.5)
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
    if len(sys.argv) != 3 or sys.argv[1] not in MORCEAUX:
        sys.exit(f"usage : musique.py <{'|'.join(MORCEAUX)}> <sortie.wav>")
    son = (composer(sys.argv[1]) * 32767).astype("<i2")
    with wave.open(sys.argv[2], "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(son.tobytes())


if __name__ == "__main__":
    main()
