"""Ligne de commande de l'assistant.

Exemples :
    python -m assistant planifier donnees/mars-2027/priorites.toml --sortie sorties/mars-2027
    python -m assistant serveur donnees/mars-2027/priorites.toml       # interface web, port 8000
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import ErreurConfiguration, charger_activites, charger_priorites
from .export import en_csv, en_markdown
from .planification import planifier
from .web import page_calendrier, servir

RACINE = Path(__file__).resolve().parent.parent


def _calculer(args: argparse.Namespace):
    activites = charger_activites(args.activites)
    priorites = charger_priorites(args.priorites, activites)
    return planifier(priorites, activites), activites, priorites.annee, priorites.mois


def commande_planifier(args: argparse.Namespace) -> int:
    publications, activites, annee, mois = _calculer(args)
    texte = en_markdown(publications, activites, annee, mois)

    if args.sortie is None:
        print(texte)
        return 0
    args.sortie.mkdir(parents=True, exist_ok=True)
    (args.sortie / "calendrier.md").write_text(texte, encoding="utf-8")
    (args.sortie / "calendrier.csv").write_text(en_csv(publications), encoding="utf-8")
    (args.sortie / "calendrier.html").write_text(
        page_calendrier(publications, activites, annee, mois), encoding="utf-8")
    print(f"{len(publications)} publications proposées -> {args.sortie}/calendrier.md, .csv et .html")
    return 0


def commande_serveur(args: argparse.Namespace) -> int:
    _calculer(args)  # vérifie les fichiers avant de démarrer
    servir(lambda: _calculer(args), hote=args.hote, port=args.port)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="assistant", description="Assistant de communication Danse Santé")
    sous = parser.add_subparsers(dest="commande", required=True)

    p = sous.add_parser("planifier", help="Proposer le calendrier du mois (F1)")
    p.add_argument("priorites", type=Path, help="Fichier des priorités du mois (TOML)")
    p.add_argument("--activites", type=Path, default=RACINE / "config" / "activites.toml",
                   help="Fiches de cible (défaut : config/activites.toml)")
    p.add_argument("--sortie", type=Path, help="Dossier où écrire calendrier.md et calendrier.csv")
    p.set_defaults(fonction=commande_planifier)

    s = sous.add_parser("serveur", help="Ouvrir l'interface web (PC et téléphone)")
    s.add_argument("priorites", type=Path, help="Fichier des priorités du mois (TOML)")
    s.add_argument("--activites", type=Path, default=RACINE / "config" / "activites.toml")
    s.add_argument("--hote", default="0.0.0.0", help="0.0.0.0 = accessible depuis le Wi-Fi (défaut)")
    s.add_argument("--port", type=int, default=8000)
    s.set_defaults(fonction=commande_serveur)

    args = parser.parse_args(argv)
    try:
        return args.fonction(args)
    except ErreurConfiguration as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
