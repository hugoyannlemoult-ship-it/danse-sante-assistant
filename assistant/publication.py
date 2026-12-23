"""Fonction F3 — publier les contenus validés et signaler les échecs.

Pour l'instant, la publication est une **simulation** : rien n'est envoyé sur Facebook,
Instagram ou YouTube. Chaque « envoi » est écrit dans un journal (`journal-publication.jsonl`)
et la publication passe « publiée » ou « en échec ». Les vrais envois (API Meta et YouTube)
prendront la place de `DiffuseurSimulation` sans rien changer d'autre : il suffira d'écrire
une classe avec la même méthode `envoyer`.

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


class DiffuseurSimulation:
    """Fait semblant de publier : écrit ce qui serait envoyé, sans rien envoyer."""

    nom = "simulation"

    def __init__(self, journal: Path, videos: Videotheque | None = None):
        self.journal = journal
        self.videos = videos

    def envoyer(self, p: Publication) -> str:
        # Les mêmes vérifications qu'un vrai réseau ferait avant d'accepter le contenu.
        if not p.texte.strip():
            raise EchecEnvoi("Texte vide")
        if p.alertes:
            raise EchecEnvoi("Texte non conforme : " + " ; ".join(p.alertes))
        if p.video and self.videos:
            try:
                self.videos.chemin(p.video["id"])
            except LookupError as e:
                raise EchecEnvoi(str(e)) from e
        self.journal.parent.mkdir(parents=True, exist_ok=True)
        with open(self.journal, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "quand": datetime.now().isoformat(timespec="seconds"),
                "reseau": p.reseau.value, "date_prevue": p.jour.isoformat(), "heure": heure(p),
                "titre": p.titre, "texte": p.texte, "video": p.video and p.video["nom"],
                "musique": p.musique and p.musique["titre"], "mode": self.nom,
            }, ensure_ascii=False) + "\n")
        return f"Simulation : publication {p.reseau.value} écrite dans {self.journal.name}"


def choisir_diffuseur(secrets: Path, journal: Path, videos: Videotheque | None = None):
    """Simulation tant que les accès aux réseaux ne sont pas fournis.

    Les accès iront dans `secrets/reseaux.toml` (modèle : config/reseaux.exemple.toml).
    Les envois réels (Graph API de Meta, YouTube Data API) seront branchés ici ; en attendant,
    même avec ce fichier, l'appli reste en simulation et le dit.
    """
    if (secrets / "reseaux.toml").exists():
        print("Accès aux réseaux trouvés, mais l'envoi réel n'est pas encore branché : simulation.")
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
