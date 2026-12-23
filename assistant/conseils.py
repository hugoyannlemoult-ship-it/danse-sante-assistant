"""Conseils de publication : à quelle heure publier, avec quelle musique, quel jour essayer.

Les repères sont dans `config/conseils.toml`, avec leurs sources. Ce sont des moyennes générales,
présentées comme telles : les statistiques des vraies pages les remplaceront.

L'appli conseille, Christelle décide : l'heure et la musique se changent sur chaque publication.
"""

from __future__ import annotations

import tomllib
import zlib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from . import musiques
from .config import JOURS, ErreurConfiguration
from .modeles import Publication, Reseau

FICHIER = Path(__file__).resolve().parent.parent / "config" / "conseils.toml"
MATIN = "09:00"  # une annonce qui paraît le jour de l'événement doit partir avant lui


@dataclass(frozen=True)
class Reperes:
    avertissement: str
    sources: tuple[dict, ...]
    creneaux: dict[Reseau, dict[int, tuple[str, str]]]  # réseau -> jour (0 = lundi) -> (heure, pourquoi)
    forts: dict[Reseau, tuple[int, ...]]
    faibles: dict[Reseau, tuple[int, ...]]
    constats: dict[Reseau, str]
    musique: dict[str, dict]


@lru_cache
def reperes(chemin: Path = FICHIER) -> Reperes:
    d = tomllib.loads(Path(chemin).read_text(encoding="utf-8"))
    try:
        creneaux = {r: {JOURS.index(j): (c["heure"], c["pourquoi"])
                        for c in d["reseau"][r.value]["creneau"] for j in c["jours"]} for r in Reseau}
        lu = Reperes(
            avertissement=d["avertissement"], sources=tuple(d["source"]), creneaux=creneaux,
            forts={r: tuple(JOURS.index(j) for j in d["reseau"][r.value]["jours_forts"]) for r in Reseau},
            faibles={r: tuple(JOURS.index(j) for j in d["reseau"][r.value]["jours_faibles"]) for r in Reseau},
            constats={r: d["reseau"][r.value]["constat"] for r in Reseau},
            musique=d["musique"],
        )
    except (KeyError, ValueError) as e:
        raise ErreurConfiguration(f"{chemin} : {e}") from e
    for r, jours in creneaux.items():
        if len(jours) != 7:
            raise ErreurConfiguration(f"{chemin} : il manque un jour pour {r.value}")
    return lu


def heure_conseillee(p: Publication) -> tuple[str, str]:
    """(« 19:00 », la raison)"""
    if p.limite and p.jour >= p.limite:
        return MATIN, "L'événement a lieu ce jour-là : l'annonce doit paraître avant."
    return reperes().creneaux[p.reseau][p.jour.weekday()]


def heure(p: Publication) -> str:
    """L'heure choisie par Christelle, sinon l'heure conseillée."""
    return p.heure or heure_conseillee(p)[0]


def heure_lisible(valeur: str) -> str:
    """« 19:00 » -> « 19 h », « 08:30 » -> « 8 h 30 »"""
    h, m = valeur.split(":")
    return f"{int(h)} h" + (f" {m}" if m != "00" else "")


def musique_conseillee(p: Publication) -> dict:
    """Mots à chercher dans la musique du réseau, et musique du projet équivalente."""
    c = reperes().musique.get(p.activite.split("+")[0])
    if c is None:
        return {"recherche": "", "maison": "", "pourquoi": ""}
    # Stable pour une publication donnée, même reportée, mais différent de l'une à l'autre.
    n = zlib.crc32(f"{p.jour_prevu or p.jour}{p.reseau.value}{p.repere}".encode())
    maison = [m for m in c["maison"] if m in musiques.catalogue()]
    return {"recherche": c["recherches"][n % len(c["recherches"])],
            "maison": maison[n % len(maison)] if maison else "", "pourquoi": c["pourquoi"]}


def pour_ecran(p: Publication) -> dict:
    conseillee, pourquoi = heure_conseillee(p)
    return {"heure": conseillee, "pourquoi": pourquoi, "musique": musique_conseillee(p)}


def du_mois(publications: list[Publication]) -> list[str]:
    """Conseils sur le rythme du mois : un meilleur jour à essayer sur chaque réseau."""
    conseils = []
    for r in Reseau:
        # Les événements ont leur propre date : seul le rythme habituel peut changer.
        jours = {(p.jour_prevu or p.jour).weekday() for p in publications if p.reseau is r and not p.evenement}
        fort = next((j for j in reperes().forts[r] if j not in jours), None)
        faible = next((j for j in reperes().faibles[r] if j in jours), None)
        if fort is None or faible is None:
            continue
        h = heure_lisible(reperes().creneaux[r][fort][0])
        nom = {"facebook": "Facebook", "instagram": "Instagram", "youtube": "YouTube"}[r.value]
        conseils.append(f"{nom} : essayez le {JOURS[fort]} à {h} à la place du {JOURS[faible]}. "
                        f"En moyenne, {reperes().constats[r]}.")
    return conseils
