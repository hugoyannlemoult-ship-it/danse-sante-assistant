"""Vidéos déjà prêtes, fabriquées en dehors de l'appli et déposées par Christelle ou Hugo.

    medias/videos/3f9c….mp4    la vidéo, telle quelle
    medias/videos/3f9c….json   son nom d'origine, sa taille et la date du dépôt

Une même vidéo peut servir à plusieurs publications (Facebook puis Instagram). L'appli ne la
modifie jamais ; ajouter une musique (`son.py`) crée une copie. Pour le dépôt, ni FFmpeg ni aucun autre programme n'est nécessaire. Une vidéo retirée d'une
publication reste dans le dossier, car le calendrier d'un autre mois peut l'utiliser.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import BinaryIO

from .atelier import Introuvable, recevoir
from .montage import ErreurMontage


class Videotheque:
    def __init__(self, racine: Path):
        self.racine = Path(racine)
        self.racine.mkdir(parents=True, exist_ok=True)

    def ajouter(self, nom: str, flux: BinaryIO, taille: int, origine: dict | None = None) -> dict:
        """`origine` : {"video", "musique"} pour une copie à laquelle l'appli a ajouté une musique."""
        provisoire = recevoir(self.racine, "envoi", flux, taille)
        try:
            with provisoire.open("rb") as f:
                debut = f.read(12)
            if debut[4:8] != b"ftyp":  # signature commune aux fichiers .mp4 et .mov
                raise ErreurMontage("Choisissez une vidéo au format MP4.")
            identifiant = provisoire.name.removeprefix("envoi-")
            fiche = {"id": identifiant, "nom": nom.strip()[:120] or "Vidéo", "taille": taille,
                     "ajoutee_le": datetime.now().isoformat(timespec="microseconds")}
            if origine:
                fiche["origine"] = origine
            (self.racine / f"{identifiant}.json").write_text(json.dumps(fiche, ensure_ascii=False), encoding="utf-8")
            provisoire.replace(self.racine / f"{identifiant}.mp4")
        except BaseException:
            provisoire.unlink(missing_ok=True)
            raise
        return fiche

    def chemin(self, identifiant: str) -> Path:
        # Le format imposé empêche de sortir du dossier avec un identifiant comme « ../.. ».
        chemin = self.racine / f"{identifiant}.mp4"
        if not re.fullmatch(r"[0-9a-f]{16}", identifiant) or not chemin.is_file():
            raise Introuvable("Vidéo introuvable : ajoutez-la à nouveau.")
        return chemin

    def lire(self, identifiant: str) -> dict:
        return json.loads(self.chemin(identifiant).with_suffix(".json").read_text(encoding="utf-8"))

    def lister(self) -> list[dict]:
        """De la plus récente à la plus ancienne."""
        return sorted((self.lire(f.stem) for f in self.racine.glob("*.mp4")),
                      key=lambda v: v["ajoutee_le"], reverse=True)
