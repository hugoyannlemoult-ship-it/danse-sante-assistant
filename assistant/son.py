"""Mettre une musique du projet dans une vidéo déjà prête (FFmpeg, sur l'ordinateur).

L'image n'est pas recalculée : elle est copiée telle quelle, seule la bande-son change. C'est
rapide et sans perte. L'API de Facebook ne sait pas ajouter une musique à un reel : pour que la
pub parte toute seule, le son doit déjà être dans le fichier.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path

from . import musiques
from .montage import ENTREE_SURE, ErreurMontage, _ffmpeg, ffmpeg_disponible, lire_infos

SILENCE = -60.0  # en dBFS : en dessous, la piste existe mais on n'entend rien
FONDU = 1.5  # secondes, à la fin


def a_du_son(video: Path) -> bool | None:
    """Vrai si on entend quelque chose. None : FFmpeg est absent ou ne lit pas ce fichier."""
    if not ffmpeg_disponible():
        return None
    try:
        if not lire_infos(video).a_du_son:
            return False
        # Beaucoup d'outils exportent une piste muette : on mesure le volume le plus fort.
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *ENTREE_SURE, "-i", str(video.resolve()), "-map", "0:a:0",
                            "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True,
                           errors="replace", stdin=subprocess.DEVNULL, timeout=300)
    except (ErreurMontage, OSError, subprocess.TimeoutExpired):
        return None
    pic = re.search(r"max_volume: (-?[\d.]+) dB", r.stderr)
    return None if r.returncode or not pic else float(pic[1]) > SILENCE


def sonoriser(video: Path, code: str, sortie: Path) -> None:
    """Écrit dans `sortie` la vidéo avec la musique `code`, à la durée exacte."""
    duree = lire_infos(video).duree
    with tempfile.TemporaryDirectory() as travail:
        piste = musiques.preparer(code, duree, Path(travail))
        debut_fondu = max(0.0, duree - FONDU)
        # Volume habituel des réseaux (-14 LUFS), comme dans montage.py.
        _ffmpeg(*ENTREE_SURE, "-i", video.resolve(), "-stream_loop", "-1", *ENTREE_SURE, "-i", piste.resolve(),
                "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,afade=t=out:st={debut_fondu:.3f}:d={FONDU}",
                "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-t", f"{duree:.3f}",
                "-map_metadata", "-1", "-movflags", "+faststart", "-f", "mp4", sortie.resolve())
