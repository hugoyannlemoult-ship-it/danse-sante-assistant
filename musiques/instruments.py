"""Instruments synthétisés : chaque son est calculé, aucun échantillon n'est utilisé.

Chaque fonction renvoie un son mono (tableau numpy) d'amplitude proche de 1.
"""
import numpy as np

SR = 48000


def freq(note: float) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


def _temps(duree: float) -> np.ndarray:
    return np.arange(int(duree * SR)) / SR


def _enveloppe(n: int, attaque: float, relache: float) -> np.ndarray:
    e = np.ones(n)
    a, r = min(n, int(attaque * SR)), min(n, int(relache * SR))
    if a:
        e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    if r:
        e[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return e


def _crete(son: np.ndarray) -> np.ndarray:
    return son / (np.abs(son).max() + 1e-9)


def bruit(duree: float, bas: float, haut: float, chute: float, graine: int = 0) -> np.ndarray:
    """Bruit filtré entre deux fréquences, qui s'éteint."""
    t = _temps(duree)
    spectre = np.fft.rfft(np.random.default_rng(graine).normal(0, 1, len(t)))
    f = np.fft.rfftfreq(len(t), 1 / SR) + 1e-6
    spectre *= 1 / np.sqrt(1 + (bas / f) ** 6) / np.sqrt(1 + (f / haut) ** 6)
    return _crete(np.fft.irfft(spectre, len(t)) * np.exp(-t * chute) * np.minimum(1, t / 0.001))


# --- Cordes frappées et pincées ------------------------------------------------------------

def piano(note, duree, force=0.8):
    t = _temps(duree + 0.22)
    f0 = freq(note)
    son = np.zeros(len(t))
    for k in range(1, min(18, int(10000 / f0)) + 1):
        f = k * f0 * np.sqrt(1 + 0.00035 * k * k)
        ampli = (abs(np.sin(np.pi * k / 7.5)) + 0.08) / k ** (1.0 + 0.9 * (1 - force))
        chute = (0.7 + f0 / 500) * (1 + 0.28 * k)
        env = 0.75 * np.exp(-t * chute * 1.7) + 0.25 * np.exp(-t * chute * 0.45)
        son += ampli * env * (np.sin(2 * np.pi * f * t) + 0.6 * np.sin(2 * np.pi * f * 1.0007 * t + k))
    son = _crete(son) + 0.10 * force * _place(bruit(0.05, 200, 2500, 90, note), len(t))
    return son * np.minimum(1, t / 0.0015) * _enveloppe(len(t), 0, 0.2)


def _place(son, n):
    sortie = np.zeros(n)
    sortie[: min(n, len(son))] = son[:n]
    return sortie


def guitare(note, duree, force=0.7):
    """Corde nylon (Karplus-Strong), calculée période par période."""
    periode = SR / freq(note)
    n = int(periode)
    boucle = np.random.default_rng(int(note)).uniform(-1, 1, n)
    for _ in range(int(3 + 5 * (1 - force))):
        boucle = (boucle + np.roll(boucle, 1)) / 2
    boucle -= boucle.mean()
    duree += 0.15
    tours = []
    for _ in range(int(duree * SR / n) + 2):
        tours.append(boucle)
        boucle = 0.996 * (0.5 * boucle + 0.5 * np.roll(boucle, 1))
    son = np.concatenate(tours)
    son = np.interp(np.arange(int(duree * SR)) * (n + 0.5) / periode, np.arange(len(son)), son)
    return _crete(son) * _enveloppe(len(son), 0.001, 0.12)


def contrebasse(note, duree, force=0.8):
    t = _temps(duree + 0.08)
    f0 = freq(note)
    son = sum(a * np.sin(2 * np.pi * f0 * k * t) * np.exp(-t * c)
              for k, a, c in ((1, 1, 1.6), (2, 0.55, 2.6), (3, 0.28, 4), (4, 0.14, 6), (5, 0.07, 9)))
    son = _crete(son) + 0.12 * force * _place(bruit(0.04, 80, 900, 80, 1), len(t))
    return son * _enveloppe(len(t), 0.004, 0.07)


def marimba(note, duree=0.9, force=0.7):
    t = _temps(max(duree, 0.7))
    f0 = freq(note)
    son = sum(a * np.sin(2 * np.pi * f0 * r * t) * np.exp(-t * c)
              for r, a, c in ((1, 1, 4.5), (3.93, 0.25 * force, 11), (9.2, 0.08 * force, 24)))
    return _crete(son) * _enveloppe(len(t), 0.002, 0.1)


# --- Souffles et archets -------------------------------------------------------------------

def _tenu(note, duree, partiels, attaque, relache, voix, desaccord, vibrato, eclat, graine, montee=0.0):
    """Son tenu : somme d'harmoniques, plusieurs voix légèrement désaccordées, vibrato."""
    rng = np.random.default_rng(graine + int(note * 7))
    t = _temps(duree + relache)
    env = _enveloppe(len(t), attaque, relache)
    f0 = freq(note)
    son = np.zeros(len(t))
    for v in range(voix):
        cents = desaccord * (0 if voix == 1 else 2 * v / (voix - 1) - 1) + rng.normal(0, 1)
        vitesse = rng.uniform(4.9, 5.7)
        cents = (cents - montee * np.exp(-t / 0.025)
                 + vibrato * np.minimum(1, t / 0.45) ** 2 * np.sin(2 * np.pi * vitesse * t + rng.uniform(0, 6)))
        phase = 2 * np.pi * np.cumsum(f0 * 2 ** (cents / 1200)) / SR
        for k, ampli in enumerate(partiels, 1):
            if k * f0 > 13000:
                break
            # Les aigus n'apparaissent que quand le son est fort : c'est ce qui fait le cuivre.
            son += ampli * env ** (1 + eclat * (k - 1)) * np.sin(k * phase + rng.uniform(0, 6))
    return _crete(son)


def _spectre(note, pente, coupure, nombre=24):
    f0 = freq(note)
    return [1 / k ** pente / (1 + (k * f0 / coupure) ** 2.4) for k in range(1, nombre + 1)]


def trompette(note, duree, force=0.9):
    son = _tenu(note, duree, _spectre(note, 0.45, 2300 + 1500 * force), 0.022, 0.06, 2, 5, 9, 0.35, 11, 45)
    return son * _creuse(len(son))


def trombone(note, duree, force=0.9):
    son = _tenu(note, duree, _spectre(note, 0.5, 1100 + 900 * force), 0.03, 0.07, 2, 6, 7, 0.3, 23, 60)
    return son * _creuse(len(son))


def _creuse(n):
    """Attaque marquée, puis le son se pose."""
    t = np.arange(n) / SR
    return 0.72 + 0.28 * np.exp(-t * 9)


def cordes(note, duree, force=0.6, graine=0):
    return _tenu(note, duree, _spectre(note, 1.0, 1500 + 1500 * force, 20), 0.28, 0.45, 5, 9, 8, 0.05, 31 + graine)


def accordeon(note, duree, force=0.8):
    partiels = [a * (1.25 if k % 2 else 0.8) for k, a in enumerate(_spectre(note, 0.75, 3000, 18), 1)]
    return _tenu(note, duree, partiels, 0.018, 0.05, 3, 11, 0, 0.05, 41)


def flute(note, duree, force=0.7):
    son = _tenu(note, duree, [1, 0.32, 0.14, 0.05, 0.02], 0.05, 0.1, 1, 0, 11, 0.4, 53, 20)
    souffle = bruit(len(son) / SR, 1500, 5000, 0, int(note))
    return _crete(son + 0.05 * souffle[: len(son)] * _enveloppe(len(son), 0.02, 0.1))


# --- Percussions ---------------------------------------------------------------------------

def _peau(f, chute, glisse, duree, claque, graine):
    t = _temps(duree)
    phase = 2 * np.pi * (f * t + f * glisse * (1 - np.exp(-t * 45)) / 45)
    son = np.sin(phase) * np.exp(-t * chute) + 0.35 * np.sin(1.59 * phase) * np.exp(-t * chute * 2)
    son += claque * _place(bruit(0.06, 700, 4500, 70, graine), len(t))
    return _crete(son) * _enveloppe(len(t), 0.001, 0.02)


def percussion(nom: str) -> np.ndarray:
    t = _temps(0.5)
    if nom == "conga":
        return _peau(218, 10, 0.35, 0.45, 0.25, 1)
    if nom == "tumba":
        return _peau(158, 8.5, 0.35, 0.5, 0.18, 2)
    if nom == "claque":
        return _crete(bruit(0.12, 900, 5200, 38, 3) + 0.5 * _place(_peau(330, 40, 0.2, 0.1, 0, 4), int(0.12 * SR)))
    if nom == "paume":
        return bruit(0.08, 130, 900, 50, 5)
    if nom == "bongo":
        return _peau(415, 17, 0.25, 0.25, 0.35, 6)
    if nom == "timbale":
        return _crete(_peau(305, 9, 0.12, 0.4, 0.5, 7) + 0.25 * _place(bruit(0.3, 2000, 7000, 18, 8), int(0.4 * SR)))
    if nom == "clave":
        return _crete(np.sin(2 * np.pi * 2450 * t) * np.exp(-t * 48) + 0.2 * np.sin(2 * np.pi * 5100 * t) * np.exp(-t * 90))
    if nom == "coque":  # bord de la timbale (cáscara)
        return _crete(sum(np.sin(2 * np.pi * f * t + f) * np.exp(-t * c) for f, c in
                          ((1730, 60), (2870, 70), (4350, 85), (6400, 100))))
    if nom == "cloche":
        return _crete(sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * c) for f, a, c in
                          ((585, 1, 15), (862, 0.9, 17), (1490, 0.4, 24), (2240, 0.35, 30), (3510, 0.2, 40))))
    if nom == "maracas":
        return bruit(0.07, 4500, 12000, 55, 9)
    if nom == "grosse caisse":
        return _crete(np.sin(2 * np.pi * (50 * t + 75 * (1 - np.exp(-t * 32)) / 32)) * np.exp(-t * 8.5)
                      + 0.15 * _place(bruit(0.02, 1500, 6000, 200, 10), len(t)))
    if nom == "mains":  # plusieurs mains, jamais tout à fait ensemble
        son = np.zeros(int(0.3 * SR))
        for i, retard in enumerate((0, 0.009, 0.017, 0.026)):
            d = int(retard * SR)
            son[d:] += _place(bruit(0.2, 900, 3800, 34 if i == 3 else 120, 12 + i), len(son) - d)
        return _crete(son)
    if nom == "charleston":
        return bruit(0.06, 7000, 15000, 70, 17)
    if nom == "ouvert":
        return bruit(0.25, 6500, 14000, 16, 18)
    if nom == "balai":
        return bruit(0.22, 2500, 9000, 17, 19) * _enveloppe(int(0.22 * SR), 0.03, 0.05)
    if nom == "cymbale":
        return bruit(2.4, 3500, 14000, 2.2, 20)
    raise KeyError(nom)
