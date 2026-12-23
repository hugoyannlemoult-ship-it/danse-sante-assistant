"""Fonction F3 — publier les contenus validés et signaler les échecs.

Pour le calendrier du mois, et par défaut pour les pubs de l'année, c'est une **simulation** : rien n'est envoyé sur Facebook, Instagram
ou YouTube. Chaque « envoi » est écrit dans un journal (`journal-publication.jsonl`) et la
publication passe « publiée » ou « en échec ». Quand les comptes sont reliés et l'envoi réel
activé sur l'ordinateur, `DiffuseurMeta` (`meta.py`) envoie vraiment les pubs de l'année (`pubs.py`).

Règle R1 : seules les publications au statut « validée » partent, et seulement à leur date.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from .conseils import heure
from .modeles import Publication, Statut
from .validation import Registre, identifiant
from .videotheque import Videotheque


class EchecEnvoi(Exception):
    """Le réseau a refusé la publication ; le message explique pourquoi."""


def controler_envoi(p: Publication, videos: Videotheque | None) -> None:
    """Dernières vérifications avant un envoi, réel ou simulé."""
    if not p.texte.strip():
        raise EchecEnvoi("Texte vide")
    if p.alertes:
        raise EchecEnvoi("Texte non conforme : " + " ; ".join(p.alertes))
    if p.video and videos:
        try:
            videos.chemin(p.video["id"])
        except LookupError as e:
            raise EchecEnvoi(str(e)) from e


def noter(journal: Path, p: Publication, mode: str) -> None:
    journal.parent.mkdir(parents=True, exist_ok=True)
    with open(journal, "a", encoding="utf-8") as f:
        f.write(json.dumps({
            "quand": datetime.now().isoformat(timespec="seconds"),
            "reseau": p.reseau.value, "date_prevue": p.jour.isoformat(), "heure": heure(p),
            "titre": p.titre, "texte": p.texte, "video": p.video and p.video["nom"],
            "musique": p.musique and p.musique["titre"], "mode": mode,
        }, ensure_ascii=False) + "\n")


class DiffuseurSimulation:
    """Fait semblant de publier : écrit ce qui serait envoyé, sans rien envoyer."""

    nom = "simulation"

    def __init__(self, journal: Path, videos: Videotheque | None = None):
        self.journal = journal
        self.videos = videos

    def envoyer(self, p: Publication) -> str:
        controler_envoi(p, self.videos)
        noter(self.journal, p, self.nom)
        return f"Simulation : publication {p.reseau.value} écrite dans {self.journal.name}"


def choisir_diffuseur(secrets: Path, journal: Path, videos: Videotheque | None = None):
    """Pour les pubs de l'année : simulation, sauf si `secrets/reseaux.toml` contient les accès et `envoi_reel = true`.

    Ce fichier est créé sur l'ordinateur par `python -m assistant relier-reseaux`.
    """
    from .meta import DiffuseurMeta, lire_acces  # ici : meta.py utilise les fonctions de ce module

    acces = lire_acces(secrets / "reseaux.toml")
    if acces and videos:
        return DiffuseurMeta(acces, journal, videos)
    return DiffuseurSimulation(journal, videos)


@dataclass
class Resultat:
    publiees: list[str]
    echecs: list[tuple[str, str]]  # (identifiant, raison)
    en_attente: int  # validées mais pas encore à leur date


def publier_le_jour(publications: list[Publication], registre: Registre, diffuseur,
                    aujourd_hui: date | None = None) -> Resultat:
    """Envoie les publications validées dont la date est arrivée."""
    aujourd_hui = aujourd_hui or date.today()
    resultat = Resultat([], [], 0)
    for p in publications:
        if p.statut is not Statut.VALIDEE:
            continue  # R1 : jamais sans validation
        if p.jour > aujourd_hui:
            resultat.en_attente += 1
            continue
        try:
            if p.limite and aujourd_hui > p.limite:
                raise EchecEnvoi("L'événement annoncé est déjà passé")
            detail = diffuseur.envoyer(p)
        except EchecEnvoi as e:
            registre.marquer(p, Statut.EN_ECHEC, str(e))
            resultat.echecs.append((identifiant(p), str(e)))
        else:
            registre.marquer(p, Statut.PUBLIEE, detail)
            resultat.publiees.append(identifiant(p))
    return resultat
