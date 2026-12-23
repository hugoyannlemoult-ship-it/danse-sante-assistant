"""Écriture sûre des petits fichiers de données de l'appli."""

from __future__ import annotations

import json
import os
from pathlib import Path


def ecrire_json(chemin: Path, donnees) -> None:
    """Fichier temporaire puis remplacement : une coupure de courant au mauvais moment ne
    laisse jamais un fichier à moitié écrit."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(".tmp")
    temporaire.write_text(json.dumps(donnees, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(temporaire, chemin)


def lire_json(chemin: Path, defaut):
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return defaut
