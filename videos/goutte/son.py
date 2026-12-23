"""La musique de « La goutte », entièrement synthétisée : python son.py sortie.wav

Nappe grave et gouttes, chute, silence, impact ; puis une basse profonde et un rythme souple (100 à la minute),
calé sur la danse ; enfin la lumière jaillit, et les trois notes du logo.
"""
import sys
import wave
from pathlib import Path

import numpy as np

SR, DUREE, TEMPS = 48000, 30.0, 0.6
CHUTE, IMPACT, DANSE, LANCER, LOGO = 4.6, 6.6, 11.0, 23.0, 26.5
hasard = np.random.default_rng(6)
N = int(SR * DUREE)
sec, salle = np.zeros((N, 2)), np.zeros((N, 2))


def f(note):
    return 440 * 2 ** ((note - 69) / 12)


def temps(d):
    return np.arange(int(d * SR)) / SR


def poser(son, quand, volume=1.0, pan=0.0, echo=0.3):
    i = int(quand * SR)
    son = son[: max(0, N - i)]
    a = (pan + 1) * np.pi / 4
    b = (son[:, None] if son.ndim == 1 else son) * volume * np.array([np.cos(a), np.sin(a)]) * 1.41
    sec[i:i + len(b)] += b * (1 - 0.4 * echo)
    salle[i:i + len(b)] += b * echo


def filtre(x, bas, haut, pente=2):
    s, q = np.fft.rfft(x, axis=0), np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    g = 1 / np.sqrt(1 + (bas / q) ** (2 * pente)) / np.sqrt(1 + (q / haut) ** (2 * pente))
    return np.fft.irfft(s * (g if x.ndim == 1 else g[:, None]), len(x), axis=0)


def nappe(notes, d, sombre=900, attaque=1.2, relache=1.5):
    t = temps(d + relache)
    x = np.zeros((len(t), 2))
    for n in notes:
        for v in range(6):
            w = f(n) * 2 ** (hasard.normal(0, 5) / 1200)
            ph = 2 * np.pi * w * t + hasard.uniform(0, 6) + 0.6 * np.sin(2 * np.pi * hasard.uniform(0.1, 0.3) * t)
            onde = sum(np.sin(k * ph) / k**1.2 for k in range(1, 9) if k * w < 6000)
            a = hasard.uniform(0, np.pi / 2)
            x += onde[:, None] * [np.cos(a), np.sin(a)]
    x = filtre(x, 60, sombre) / (len(notes) * 5)
    return x * (np.clip(t / attaque, 0, 1) ** 1.5 * np.clip((d + relache - t) / relache, 0, 1) ** 1.5)[:, None]


def goutte(note, d=0.9):
    t = temps(d)
    ph = 2 * np.pi * f(note) * (t + 0.010 * np.exp(-t * 45))  # la hauteur glisse un peu, comme une vraie goutte
    return (np.sin(ph) * np.exp(-t * 7) + 0.25 * np.sin(2.76 * ph) * np.exp(-t * 16)) * np.minimum(1, t / 0.002)


def verre(note, d=1.6):
    t = temps(d)
    m = 1.6 * np.exp(-t * 5) * np.sin(2 * np.pi * f(note) * 2 * t)
    return np.sin(2 * np.pi * f(note) * t + m) * np.exp(-t * 3.0) * np.minimum(1, t / 0.004)


def basse(note, d):
    t = temps(d)
    x = np.sin(2 * np.pi * f(note) * t) + 0.45 * np.sin(4 * np.pi * f(note) * t) * np.exp(-t * 2) + 0.22 * np.sin(6 * np.pi * f(note) * t) * np.exp(-t * 3)
    return np.tanh(1.5 * x) * np.minimum(1, t / 0.012) * np.clip((d - t) / 0.08, 0, 1)


def caisse():
    t = temps(0.55)
    return np.sin(2 * np.pi * (46 * t + 100 * (1 - np.exp(-t * 28)) / 28)) * np.exp(-t * 6.5) + 0.12 * filtre(hasard.normal(0, 1, len(t)), 1500, 6000) * np.exp(-t * 180)


def souffle(d, bas, haut):
    return filtre(hasard.normal(0, 1, (int(d * SR), 2)), bas, haut)


def claquement():
    t = temps(0.35)
    return filtre(hasard.normal(0, 1, len(t)), 900, 5200) * (np.exp(-t * 26) + 0.6 * np.exp(-np.abs(t - 0.012) * 300))


def grave(d=3.2):
    t = temps(d)
    return np.sin(2 * np.pi * (34 * t + 60 * (1 - np.exp(-t * 9)) / 9)) * np.exp(-t * 1.5) * np.minimum(1, t / 0.003)


# --- Suspension ---------------------------------------------------------------------------------
poser(nappe((33, 45, 52, 59), 5.0, 620, 1.6, 0.5), 0, 0.55, 0, 0.5)
poser(nappe((64, 71, 72), 4.6, 1500, 2.5, 0.5), 0.4, 0.16, 0, 0.8)
for q, n, p in ((0.35, 88, -0.3), (1.85, 83, 0.4), (2.6, 76, -0.1), (3.6, 84, 0.3), (4.1, 79, -0.4)):
    poser(goutte(n), q, 0.30, p, 0.85)
# --- Chute : un souffle qui enfle et descend, puis plus rien -------------------------------------
d = IMPACT - CHUTE - 0.14
t = temps(d)
x = sum(souffle(d, b, 2.2 * b) * np.exp(-((t / d - c) / 0.33) ** 2)[:, None] for b, c in ((3000, 0.2), (1400, 0.6), (500, 1.0)))
poser(x * (t / d)[:, None] ** 2, CHUTE, 0.75, 0, 0.2)
poser(np.sin(2 * np.pi * np.cumsum(520 * (90 / 520) ** (t / d)) / SR) * (t / d) ** 2, CHUTE, 0.16, 0, 0.3)
# --- Impact ---------------------------------------------------------------------------------------
poser(grave(), IMPACT, 1.0, 0, 0.25)
t = temps(1.8)
poser(souffle(1.8, 500, 7000) * (np.minimum(1, t / 0.006) * np.exp(-t * 3.2))[:, None], IMPACT, 0.42, 0, 0.6)
for _ in range(38):
    poser(goutte(hasard.integers(84, 104), 0.25), IMPACT + 0.12 + hasard.random() ** 1.6 * 2.6, 0.075 * hasard.random(), hasard.uniform(-0.9, 0.9), 0.7)
# --- L'homme d'eau apparaît : la nappe s'ouvre, un cœur bat ----------------------------
poser(nappe((33, 45, 52, 57, 60), 2.9, 1100, 1.6, 0.6), 8.2, 0.55, 0, 0.5)
for k in range(4):
    poser(caisse(), 8.6 + 0.6 * k, 0.35 + 0.12 * k, 0, 0.12)
t = temps(1.5)
poser(souffle(1.5, 2500, 9000) * ((t / 1.5) ** 4)[:, None], DANSE - 1.5, 0.35, 0, 0.3)
# --- Danse -------------------------------------------------------------------------------------------
ACCORDS = [(33, (57, 60, 64, 71)), (29, (57, 60, 64, 67)), (38, (57, 60, 65, 69)), (28, (56, 59, 64, 69)), (33, (57, 60, 64, 71)), (36, (60, 64, 67, 74))]
for m, (b, a) in enumerate(ACCORDS):
    q = DANSE + 4 * TEMPS * m
    poser(nappe(a, 4 * TEMPS, 1300 + 350 * m, 0.2, 0.7), q, 0.60, 0, 0.45)
    for s, n, l in ((0, b, 1.1), (1.5, b, 0.35), (2.0, b + 7, 0.5), (2.75, b + 12, 0.3), (3.25, b + 10, 0.5)):
        poser(basse(n, l * TEMPS), q + s * TEMPS, 0.38, 0, 0.03)
    for s in (0, 1, 2, 3, 3.5) if m % 2 else (0, 1, 2, 3):
        poser(caisse(), q + s * TEMPS, 0.66, 0, 0.06)
    for s in (1, 3):
        poser(claquement(), q + s * TEMPS, 0.30, 0.05, 0.45)
    for k in range(16):
        t = temps(0.09)
        poser(filtre(hasard.normal(0, 1, len(t)), 7000, 14000) * np.exp(-t * (70 if k % 4 != 2 else 32)), q + (k + (0.12 if k % 2 else 0)) * TEMPS / 4, (0.10, 0.045, 0.14, 0.06)[k % 4], 0.25, 0.1)
    arp = (a[0] + 12, a[2] + 12, a[3] + 12, a[1] + 24, a[3] + 12, a[2] + 12)
    for k, s in enumerate((0.5, 1.25, 1.5, 2.25, 3.0, 3.5)):
        for r in range(4):  # échos
            poser(verre(arp[k]), q + (s + 0.75 * r) * TEMPS, 0.20 * 0.45**r, (-0.5, 0.5)[(k + r) % 2], 0.55)
t = temps(2.2)
poser(souffle(2.2, 1500, 9000) * ((t / 2.2) ** 5)[:, None], LANCER - 2.2, 0.55, 0, 0.3)
# --- La lumière jaillit, puis les gouttes se posent une à une dans le logo ---------------------------------------
poser(grave(), LANCER, 0.9, 0, 0.3)
t = temps(2.5)
poser(souffle(2.5, 2500, 12000) * (np.minimum(1, t / 0.004) * np.exp(-t * 2.4))[:, None], LANCER, 0.35, 0, 0.7)
poser(nappe((36, 48, 55, 60, 64, 67), 4.6, 1700, 0.5, 1.4), LANCER, 0.5, 0, 0.55)
for k in range(70):
    u = k / 70
    poser(goutte([72, 76, 79, 84, 88, 91, 96][hasard.integers(7)] + (12 if hasard.random() < 0.3 else 0), 0.5), LANCER + 0.2 + 2.9 * u**0.8, 0.05 + 0.05 * u, hasard.uniform(-0.8, 0.8), 0.75)


def signature():
    """Les trois notes de la marque."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "styles"))
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        c = Path(d) / "s.wav"
        subprocess.run([sys.executable, Path(__file__).resolve().parents[1] / "styles/musique.py", "signature", c], check=True, stdout=subprocess.DEVNULL)
        with wave.open(str(c)) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()) / 32768
            assert w.getframerate() == SR
    return x if x.shape[1] == 2 else np.repeat(x, 2, 1)


def main():
    global sec, salle
    t = np.arange(int(3.4 * SR)) / SR
    echo = hasard.normal(0, 1, (len(t), 2)) * np.exp(-t * 2.3)[:, None]
    echo = filtre(echo, 220, 6500, 1)
    echo /= np.sqrt((echo**2).sum(0))
    n = 1 << int(np.ceil(np.log2(N + len(t))))
    mouille = np.fft.irfft(np.fft.rfft(salle, n, axis=0) * np.fft.rfft(echo, n, axis=0), n, axis=0)[:N]
    # Le grand silence juste avant l'impact.
    q = np.arange(N) / SR
    coupe = 1 - np.clip((q - IMPACT + 0.16) / 0.05, 0, 1) * (q < IMPACT)
    x = (sec + 0.9 * mouille) * coupe[:, None]
    x = filtre(x, 28, 16000)
    x /= np.percentile(np.abs(x), 99.6)
    x = np.tanh(1.05 * x) * 0.80
    x *= (1 - 0.55 * np.clip((q - LOGO + 0.3) / 0.3, 0, 1) * np.clip((LOGO + 2.2 - q) / 0.8, 0, 1))[:, None]
    s = signature()
    i = int(LOGO * SR)
    s = s[: N - i]
    x[i:i + len(s)] += s * 0.62 / np.abs(s).max()
    x *= np.clip((DUREE - q) / 0.7, 0, 1)[:, None]
    x *= 0.89 / np.abs(x).max()
    with wave.open(sys.argv[1], "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


main()
