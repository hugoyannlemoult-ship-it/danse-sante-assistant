"""Mise en forme du calendrier : Markdown (lecture humaine) et CSV (tableur)."""

from __future__ import annotations

import csv
import io

from .conseils import heure, heure_lisible
from .modeles import Activite, Publication
from .planification import repartition

JOURS_COURTS = ("lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim.")
MOIS = (
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
)
COLONNES = ("date", "heure", "reseau", "activite", "sujet", "public", "objectif", "format", "evenement", "statut",
            "titre", "texte", "alertes", "musique", "video")


def _nom_activite(code: str, activites: dict[str, Activite]) -> str:
    return " + ".join(activites[c].nom if c in activites else c for c in code.split("+"))


def en_markdown(publications: list[Publication], activites: dict[str, Activite], annee: int, mois: int) -> str:
    lignes = [
        f"# Calendrier proposé — {MOIS[mois - 1]} {annee}",
        "",
        "> Proposition générée par l'assistant : chaque ligne doit être validée par Christelle (règle R1).",
        "",
        "| Date | Réseau | Activité | Sujet | Objectif | Format |",
        "|---|---|---|---|---|---|",
    ]
    for p in publications:
        sujet = f"**{p.sujet}**" if p.evenement else p.sujet
        lignes.append(
            f"| {JOURS_COURTS[p.jour.weekday()]} {p.jour.day:02d}/{p.jour.month:02d}, {heure_lisible(heure(p))} "
            f"| {p.reseau.value.capitalize()} | {_nom_activite(p.activite, activites)} "
            f"| {sujet} | {p.objectif} | {p.format} |"
        )
    lignes += ["", "## Répartition", "", "| Activité | Publications |", "|---|---|"]
    for code, nb in sorted(repartition(publications).items(), key=lambda x: -x[1]):
        lignes.append(f"| {_nom_activite(code, activites)} | {nb} |")
    lignes += ["", f"Total : {len(publications)} publications.", ""]
    return "\n".join(lignes)


def textes_markdown(publications: list[Publication], activites: dict[str, Activite], annee: int, mois: int) -> str:
    """Les textes prêts à relire, un par publication."""
    lignes = [f"# Textes proposés — {MOIS[mois - 1]} {annee}", "",
              "> À relire par Christelle : informations, autorisations d'image, droits musicaux (R3).", ""]
    for p in publications:
        lignes.append(f"## {JOURS_COURTS[p.jour.weekday()]} {p.jour.day:02d}/{p.jour.month:02d} · "
                      f"{p.reseau.value.capitalize()} · {_nom_activite(p.activite, activites)}")
        lignes.append("")
        if p.titre:
            lignes += [f"**Titre :** {p.titre}", ""]
        lignes += ["```text", p.texte, "```", ""]
        lignes += [f"> ⚠️ {a}" for a in p.alertes] + ([""] if p.alertes else [])
    return "\n".join(lignes)


def en_csv(publications: list[Publication]) -> str:
    sortie = io.StringIO()
    ecrivain = csv.writer(sortie, delimiter=";")  # « ; » : ouverture directe dans un tableur français
    ecrivain.writerow(COLONNES)
    for p in publications:
        ecrivain.writerow(
            (p.jour.isoformat(), heure(p), p.reseau.value, p.activite, p.sujet, p.public,
             p.objectif, p.format, "oui" if p.evenement else "", p.statut.value,
             p.titre, p.texte, " | ".join(p.alertes),
             p.musique["titre"] if p.musique else "", p.video["nom"] if p.video else "")
        )
    return sortie.getvalue()
