"""Fabriquer une pub animée en ligne de commande, sans l'appli.

    python -m fabrique --activite bien_etre --style neon --musique valse-lente
    python -m fabrique --activite loisir --accroche "Envie de danser|ce printemps ?" --muette
    python -m fabrique --idees --activite assise          # trois idées de textes, sans vidéo

La vidéo est prête à être ajoutée à une publication dans l'appli. `--muette` retire toute musique :
elle se choisit alors dans Facebook ou Instagram au moment de publier.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from assistant.config import ErreurConfiguration, charger_activites

from .generation import MUSIQUE_AUTO, ErreurGeneration, Generateur
from .ia import IALocale, lire_reglages
from .idees import proposer

RACINE = Path(__file__).resolve().parent.parent


def rendre_muette(video: Path, sortie: Path) -> None:
    """Remplace le son par une piste silencieuse : certains réseaux refusent une vidéo sans piste audio."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest",
                    "-movflags", "+faststart", str(sortie)], check=True)


def main(argv: list[str] | None = None, generateur: Generateur | None = None) -> int:
    p = argparse.ArgumentParser(prog="fabrique", description="Fabriquer une pub animée Danse Santé")
    p.add_argument("--activite", default="loisir", help="Code de l'activité (config/activites.toml)")
    p.add_argument("--style", default="silhouettes")
    p.add_argument("--accroche", help="Deux lignes au plus, séparées par « | » (défaut : la fiche)")
    p.add_argument("--message", help="Trois lignes au plus, séparées par « | » (défaut : la fiche)")
    p.add_argument("--musique", default=MUSIQUE_AUTO, help="Code de musiques.json (défaut : la moins récente)")
    p.add_argument("--muette", action="store_true", help="Sans musique, à ajouter au moment de publier")
    p.add_argument("--sortie", type=Path, default=RACINE / "sorties", help="Dossier de la vidéo (défaut : sorties/)")
    p.add_argument("--idees", action="store_true", help="Proposer trois idées au lieu de fabriquer")
    args = p.parse_args(argv)
    generateur = generateur or Generateur(RACINE / "generations", RACINE / "videos" / "styles", demarrer=False)
    try:
        activites = charger_activites(RACINE / "config" / "activites.toml")
        if args.activite not in activites:
            raise ErreurConfiguration(f"activité inconnue : {args.activite} (choix : {', '.join(activites)})")
        activite = activites[args.activite]
        if args.idees:
            ia = IALocale(lire_reglages(RACINE / "config" / "ia.toml"))
            for i in proposer(generateur, ia, activite, args.style)["idees"]:
                print("|".join(i["accroche"]), "—", "|".join(i["message"]), "—", i["musique"], "—", i["ambiance"])
            return 0
        g = generateur.demander({
            "style": args.style, "activite": activite.nom, "musique": args.musique,
            "accroche": args.accroche.split("|") if args.accroche else list(activite.pub_accroche),
            "message": args.message.split("|") if args.message else list(activite.pub_message),
        })
        print("Fabrication en cours, une à deux minutes…")
        generateur.fabriquer(g["id"])
        g = generateur.lire(g["id"])
        if g["etat"] != "prete":
            raise ErreurGeneration(g["erreur"])
    except (ErreurGeneration, ErreurConfiguration) as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 2
    args.sortie.mkdir(parents=True, exist_ok=True)
    sortie = args.sortie / f"{args.activite}-{args.style}-{g['id'][:6]}{'-muette' if args.muette else ''}.mp4"
    if args.muette:
        rendre_muette(generateur.video(g["id"]), sortie)
    else:
        shutil.copyfile(generateur.video(g["id"]), sortie)
    print(sortie)
    return 0


if __name__ == "__main__":
    sys.exit(main())
