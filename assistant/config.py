"""Lecture des fichiers de configuration (format TOML, lu par la bibliothèque standard).

- config/activites.toml : les fiches de cible, qui changent rarement ;
- donnees/<mois>/priorites.toml : les choix de Christelle pour un mois donné.
"""

from __future__ import annotations

import tomllib
from datetime import date
from pathlib import Path

from .modeles import Activite, Angle, Evenement, Priorites, Reseau, Rythme

JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")


class ErreurConfiguration(ValueError):
    """Fichier de configuration incomplet ou incohérent (message lisible par un humain)."""


def _lire(chemin: Path) -> dict:
    try:
        with open(chemin, "rb") as f:
            return tomllib.load(f)
    except FileNotFoundError as e:
        raise ErreurConfiguration(f"Fichier introuvable : {chemin}") from e
    except tomllib.TOMLDecodeError as e:
        raise ErreurConfiguration(f"{chemin} : syntaxe TOML invalide ({e})") from e


def _reseau(nom: str, chemin: Path) -> Reseau:
    try:
        return Reseau(nom.lower())
    except ValueError as e:
        connus = ", ".join(r.value for r in Reseau)
        raise ErreurConfiguration(f"{chemin} : réseau inconnu « {nom} » (attendu : {connus})") from e


def _jour_semaine(nom: str, chemin: Path) -> int:
    try:
        return JOURS.index(nom.lower())
    except ValueError as e:
        raise ErreurConfiguration(f"{chemin} : jour inconnu « {nom} »") from e


def charger_activites(chemin: Path) -> dict[str, Activite]:
    donnees = _lire(chemin)
    activites: dict[str, Activite] = {}
    for a in donnees.get("activite", []):
        try:
            activite = Activite(
                code=a["code"],
                nom=a["nom"],
                public=a["public"],
                message_cle=a["message_cle"],
                action=a["action"],
                indicateur=a["indicateur"],
                reseaux=tuple(_reseau(r, chemin) for r in a["reseaux"]),
                angles=tuple(
                    Angle(x) if isinstance(x, str) else Angle(x["sujet"], x.get("texte", ""))
                    for x in a["angles"]
                ),
                appel=a.get("appel", ""),
                hashtags=tuple(a.get("hashtags", ())),
                pub_accroche=tuple(a.get("pub_accroche", ())),
                pub_message=tuple(a.get("pub_message", ())),
                pub_accroches=tuple(a.get("pub_accroches", ())),
                pub_messages=tuple(a.get("pub_messages", ())),
                mots_planning=tuple(a.get("mots_planning", ())),
            )
        except KeyError as e:
            raise ErreurConfiguration(f"{chemin} : champ manquant {e} dans une activité") from e
        if not activite.angles:
            raise ErreurConfiguration(f"{chemin} : l'activité {activite.code} n'a aucun angle")
        activites[activite.code] = activite
    if not activites:
        raise ErreurConfiguration(f"{chemin} : aucune activité définie")
    return activites


def charger_priorites(chemin: Path, activites: dict[str, Activite]) -> Priorites:
    d = _lire(chemin)
    annee, mois = d.get("annee"), d.get("mois")
    if not isinstance(annee, int) or not isinstance(mois, int) or not 1 <= mois <= 12:
        raise ErreurConfiguration(f"{chemin} : « annee » et « mois » (1 à 12) sont obligatoires")

    poids = dict(d.get("poids", {}))
    for code, valeur in poids.items():
        if code not in activites:
            raise ErreurConfiguration(f"{chemin} : activité inconnue « {code} » dans [poids]")
        if not isinstance(valeur, int) or valeur < 0:
            raise ErreurConfiguration(f"{chemin} : le poids de {code} doit être un entier positif")
    if not any(poids.values()):
        raise ErreurConfiguration(f"{chemin} : au moins une activité doit avoir un poids > 0")

    rythmes = tuple(
        Rythme(
            reseau=_reseau(r["reseau"], chemin),
            jours=tuple(_jour_semaine(j, chemin) for j in r["jours"]),
            format=r.get("format", ""),
            max_par_mois=r.get("max_par_mois"),
        )
        for r in d.get("rythme", [])
    )
    if not rythmes:
        raise ErreurConfiguration(f"{chemin} : aucun [[rythme]] de publication défini")

    evenements = []
    for e in d.get("evenement", []):
        jour = e["jour"]
        if not isinstance(jour, date) or (jour.year, jour.month) != (annee, mois):
            raise ErreurConfiguration(f"{chemin} : l'événement « {e.get('sujet')} » n'est pas dans le mois")
        for code in e["activites"]:
            if code not in activites:
                raise ErreurConfiguration(f"{chemin} : activité inconnue « {code} » dans un événement")
        evenements.append(
            Evenement(
                jour=jour,
                sujet=e["sujet"],
                activites=tuple(e["activites"]),
                reseaux=tuple(_reseau(r, chemin) for r in e.get("reseaux", [x.value for x in Reseau])),
            )
        )

    return Priorites(
        annee=annee,
        mois=mois,
        poids=poids,
        rythmes=rythmes,
        evenements=tuple(evenements),
        jours_exclus=tuple(d.get("jours_exclus", [])),
    )
