"""Le film « Danse Assise, fête de nuit » : qui danse, où, et ce que voit la caméra à chaque plan."""
import math

IPS, DUREE = 24, 15.0
BATTEMENT = 60 / 127  # tempo de la musique (« ligne-soiree » composée pour 15 s)
MUSIQUE = "ligne-soiree"
CONTACT = ["Contactez Christelle", "dansesante.fr"]  # écrit par finition.py : petit, donc toujours net


def debout(corps, mouvement, depart, partenaire=None):
    d = dict(mouvement=mouvement, depart=depart, vitesse=1, tour=0)
    return dict(corps=corps, danse=d | (dict(partenaire=partenaire) if partenaire else {}))


# Les danseurs debout. Chacun sert à plusieurs figurants, vus sous d'autres angles.
DANSEURS = {
    "lui": debout("marc", "couple03m", 6.72, "couple03f"), "elle": debout("claire", "couple03f", 6.72, "couple03m"),
    "f1": debout("ines", "salsaa", 1.92), "f2": debout("paul", "twista", 9.12), "f3": debout("nadia", "salsae", 6.24), "f4": debout("mei", "salsag", 5.28),
}
# La fête, debout, autour de l'anneau : (danseur, x, y, rotation).
FOULE = [
    ("lui", -2.0, 2.6, 0.4), ("elle", -2.0, 2.6, 0.4), ("f1", 1.75, 2.5, -0.3), ("f3", -0.65, 3.1, 0.3), ("f2", 0.75, 3.3, -0.2), ("f4", 2.9, 3.3, -0.6), ("f4", -3.2, 3.6, 0.8),
    ("lui", 3.9, 4.4, 2.0), ("elle", 3.9, 4.4, 2.0), ("f1", -1.4, 5.8, 2.4), ("f2", -4.3, 5.0, 0.9), ("f3", 1.6, 6.0, -1.0), ("f1", 4.9, 6.2, -0.8), ("f4", 0.2, 6.6, 2.9),
]


def ss(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def mele(a, b, u):
    return tuple(p + (q - p) * u for p, q in zip(a, b))


def trajet(de, a, vise_de, vise_a, champ, net, ouverture=1.8):
    """La caméra va de `de` à `a` en visant de `vise_de` à `vise_a` ; `net` : distance de mise au point (None : le sujet)."""
    def camera(u):
        e = 0.35 * ss(u) + 0.65 * u  # départ et arrivée doux, sans jamais s'arrêter
        return dict(ou=mele(de, a, e), vers=mele(vise_de, vise_a, e), champ=champ if isinstance(champ, (int, float)) else champ[0] + (champ[1] - champ[0]) * e, net=net, ouverture=ouverture)
    return camera


def pose(camera, part):
    """La caméra fait l'essentiel du chemin au début du plan, puis glisse à peine : on peut lire."""
    return lambda u: camera(0.94 * (1 - (1 - min(1, u / part)) ** 3) + 0.06 * u)


def arc(rayon, a0, a1, z0, z1, vise, champ, net, ouverture=1.8):
    def camera(u):
        e = 0.35 * ss(u) + 0.65 * u
        a = math.radians(a0 + (a1 - a0) * e)
        return dict(ou=(vise[0] + rayon * math.sin(a), vise[1] - rayon * math.cos(a), z0 + (z1 - z0) * e), vers=vise, champ=champ, net=net, ouverture=ouverture)
    return camera


T = BATTEMENT * 4  # une mesure
BLANC, ROSE, BLEU = (1, 0.80, 0.62), (1, 0.06, 0.30), (0.12, 0.45, 1)


def cours(mouvement, moment, *qui):
    """Les assis d'un plan : comme en cours, tous font le même geste, à un souffle près.

    `moment` : l'instant de la capture (s) où commence le plan, choisi pour ses gestes amples."""
    return [dict(corps=c, mouvement=mouvement, moment=moment + 0.13 * k, place=(x, y), tour=tour) for k, (c, x, y, tour) in enumerate(qui)]


SEUL = [("paul", 0, 0, 0)]
TRIO = [*SEUL, ("mei", -1.12, 0.55, 0.3), ("marc", 1.12, 0.55, -0.3)]
TOUS = [*SEUL, ("mei", -1.0, 0.35, 0.22), ("marc", 1.0, 0.35, -0.22), ("nadia", -1.85, 1.15, 0.4), ("claire", 1.85, 1.15, -0.4)]
# Un plan : début (s), assis à l'image, fête visible ou non, caméra, phrases en néon (texte, taille, place, couleur, allumage).
PLANS = [
    dict(debut=0, assis=cours("gestea", 5.9, *SEUL), fete=False, camera=trajet((0, -7.4, 0.75), (0, -5.6, 0.95), (0, 0, 2.05), (0, 0, 1.95), 47, (0, 0, 1.0), 4),
         neons=[("Qui a dit", 0.92, (0, 4.4, 4.15), BLANC, -1), ("qu'il fallait", 0.80, (0, 4.4, 3.30), BLANC, BATTEMENT), ("se lever ?", 0.92, (0, 4.4, 2.42), ROSE, 2 * BATTEMENT)]),
    dict(debut=2 * T, assis=cours("gesteb", 9.4, *TRIO), fete=True, camera=arc(5.1, -12, 6, 0.7, 0.95, (0, 0.3, 1.55), 46, (0, 0, 1.0), 2.2),
         neons=[("On danse", 0.80, (0.3, 4.2, 3.95), BLANC, 2 * T), ("assis,", 0.80, (0.3, 4.2, 3.12), BLANC, 2 * T + BATTEMENT)]),
    dict(debut=3 * T, assis=cours("gesteb", 11.4, *SEUL), fete=True, camera=arc(2.9, 11, -2, 0.95, 1.1, (0, 0, 1.50), 47, (0, 0, 1.3), 1.6),
         neons=[("avec", 0.74, (-0.3, 4.2, 3.75), BLANC, 3 * T), ("les bras", 0.74, (-0.3, 4.2, 2.98), BLEU, 3 * T + BATTEMENT)]),
    dict(debut=4 * T, assis=cours("gesteb", 31.6, *TRIO), fete=True, camera=trajet((1.5, -3.9, 0.5), (0.7, -4.5, 0.6), (0, 0.4, 1.55), (0, 0.4, 1.6), 48, (0.5, 0.2, 1.0), 2.2),
         neons=[("et le", 0.78, (-0.6, 4.2, 3.90), BLANC, 4 * T), ("sourire.", 0.84, (-0.6, 4.2, 3.05), ROSE, 4 * T + BATTEMENT)]),
    dict(debut=5 * T, assis=cours("gestea", 5.4, *TOUS), fete=True, camera=pose(trajet((0, -4.7, 0.8), (0, -7.0, 1.25), (0, 0, 1.95), (0, 0, 2.15), 47, (0, 0, 1.0), 4), 0.32),
         neons=[("Danse Assise", 0.80, (0, 4.4, 4.15), BLANC, 5 * T)]),
]
CONTACT_OU, LOGO_OU = (0, 4.4, 3.40), (0, 4.4, 2.27)  # dans l'anneau, sous le néon de fin
FIN = PLANS[-1]["debut"]

for i, p in enumerate(PLANS):  # chaque assis n'est calculé que pour son plan
    fin = PLANS[i + 1]["debut"] if i + 1 < len(PLANS) else DUREE
    for k, a in enumerate(p["assis"]):
        a["nom"] = f"plan {i} assis {k}"
        DANSEURS[a["nom"]] = dict(corps=a["corps"], danse=dict(mouvement=a["mouvement"], depart=a["moment"] - p["debut"], vitesse=1, tour=0, assis=True),
                                  de=int(p["debut"] * IPS), a=min(round(DUREE * IPS), math.ceil(fin * IPS) + 1))


def plan(t):
    i = max(k for k, p in enumerate(PLANS) if t >= p["debut"] - 1e-6)
    p, fin = PLANS[i], PLANS[i + 1]["debut"] if i + 1 < len(PLANS) else DUREE
    c = p["camera"]((t - p["debut"]) / (fin - p["debut"]))
    # Un souffle de caméra à l'épaule.
    c["ou"] = tuple(v + 0.010 * math.sin(t * 1.7 + 2.1 * k) + 0.005 * math.sin(t * 3.1 + 4.2 * k) for k, v in enumerate(c["ou"]))
    return i, p, c


def allumage(t, debut):
    """Un néon qui s'allume : une hésitation, puis un éclat qui se calme. Jamais de clignotement brusque."""
    u = t - debut
    if u < 0:
        return 0.0
    if u < 0.17:
        return (0.35, 0.22, 0.45, 0.75)[min(3, int(u * 24))]
    return 1 + 0.9 * math.exp(-5 * (u - 0.17))
