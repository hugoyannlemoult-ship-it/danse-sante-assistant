"""Ligne de commande de l'assistant.

Exemple :
    python -m assistant planifier donnees/mars-2027/priorites.toml --sortie sorties/mars-2027
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import ErreurConfiguration, charger_activites, charger_priorites
from .export import en_csv, en_markdown
from .planification import planifier

RACINE = Path(__file__).resolve().parent.parent


def commande_planifier(args: argparse.Namespace) -> int:
    activites = charger_activites(args.activites)
    priorites = charger_priorites(args.priorites, activites)
    publications = planifier(priorites, activites)
    texte = en_markdown(publications, activites, priorites.annee, priorites.mois)

    if args.sortie is None:
        print(texte)
        return 0
    args.sortie.mkdir(parents=True, exist_ok=True)
    (args.sortie / "calendrier.md").write_text(texte, encoding="utf-8")
    (args.sortie / "calendrier.csv").write_text(en_csv(publications), encoding="utf-8")
    print(f"{len(publications)} publications proposées -> {args.sortie}/calendrier.md et .csv")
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

    args = parser.parse_args(argv)
    try:
        return args.fonction(args)
    except ErreurConfiguration as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
