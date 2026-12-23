"""Musiques originales du projet (dossier `musiques/`), au choix pour une publication ou un montage.

`musiques.json` décrit les morceaux ; chaque `CODE.mp3` sert à l'écoute. Pour une vidéo, le
morceau est recomposé à sa durée exacte par `composer.py` (il faut numpy) ; à défaut, le MP3
est utilisé, et le moteur vidéo le coupe en fondu.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent / "musiques"
TEMPS_MAX = 180  # secondes : une composition en prend une dizaine


def catalogue() -> dict[str, dict]:
    """Les morceaux proposés : code -> description. Un morceau sans MP3 n'est pas proposé."""
    try:
        liste = json.loads((DOSSIER / "musiques.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {m["code"]: m for m in liste if (DOSSIER / f"{m['code']}.mp3").is_file()}


def ecoute(code: str) -> Path:
    """Le MP3 d'un morceau du catalogue. KeyError si le morceau n'existe pas."""
    if code not in catalogue():
        raise KeyError("Musique introuvable.")
    return DOSSIER / f"{code}.mp3"


def numpy_disponible() -> bool:
    """Faux si numpy manque, ou si Windows refuse de charger ses fichiers (ils ne sont pas signés)."""
    try:
        import numpy  # noqa: F401
    except ImportError:
        return False
    return True


def preparer(code: str, duree: float, dossier: Path) -> Path:
    """Compose le morceau à la durée de la vidéo dans `dossier`, et renvoie le fichier à utiliser."""
    secours = ecoute(code)
    sortie = Path(dossier).resolve() / f"{code}.wav"
    try:
        r = subprocess.run([sys.executable, str(DOSSIER / "composer.py"), code, str(sortie), f"{duree:.2f}"],
                           capture_output=True, timeout=TEMPS_MAX, encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"Musique {code} : {e}", file=sys.stderr)
        return secours
    if r.returncode != 0 or not sortie.is_file():
        print(f"Musique {code} : {r.stderr.strip()[-300:]}", file=sys.stderr)
        return secours
    return sortie
