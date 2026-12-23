"""Identité visuelle de Danse Santé : le logo affiché à la fin de chaque pub.

Le logo se dépose dans le dossier `marque/` du projet, sous le nom `logo.png` (de préférence
sur fond transparent) ou `logo.jpg`. Sans fichier, les pubs se terminent sans logo.
"""

from __future__ import annotations

from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent / "marque"


def logo(dossier: Path = DOSSIER) -> Path | None:
    for nom in ("logo.png", "logo.jpg", "logo.jpeg"):
        if (dossier / nom).is_file():
            return dossier / nom
    return None
