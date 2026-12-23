"""Ligne de commande de l'assistant.

Exemples :
    python -m assistant planifier donnees/mars-2027/priorites.toml --sortie sorties/mars-2027
    python -m assistant serveur donnees/mars-2027/priorites.toml       # interface web, port 8000
    python -m assistant monter cours1.mp4 cours2.mp4 --activite bien_etre  # film de 20 à 30 s
"""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

from . import marque
from .acces import LONGUEUR_MIN, Acces, definir_mot_de_passe
from .atelier import Atelier
from .config import ErreurConfiguration, charger_activites, charger_priorites
from .export import en_csv, en_markdown, textes_markdown
from .montage import FORMATS, RYTHMES, ErreurMontage, Reglages, ffmpeg_disponible, monter
from .planification import planifier
from .meta import DROITS, ErreurMeta, echanger, ecrire_acces
from .planning import Planning
from .publication import DiffuseurSimulation, choisir_diffuseur, publier_le_jour
from .pubs import Pubs, charger_plan
from .textes import rediger_tout
from .validation import Registre
from .videotheque import Videotheque
from .web import COULEURS, page_calendrier, servir

RACINE = Path(__file__).resolve().parent.parent


def _calculer(args: argparse.Namespace):
    activites = charger_activites(args.activites)
    priorites = charger_priorites(args.priorites, activites)
    calendrier = _planning(args).completer(planifier(priorites, activites), activites, priorites,
                                           _registre(args).decidees())
    publications = rediger_tout(calendrier, activites)
    return publications, activites, priorites.annee, priorites.mois


def commande_planifier(args: argparse.Namespace) -> int:
    publications, activites, annee, mois = _calculer(args)
    texte = en_markdown(publications, activites, annee, mois)

    if args.sortie is None:
        print(texte)
        return 0
    args.sortie.mkdir(parents=True, exist_ok=True)
    (args.sortie / "calendrier.md").write_text(texte, encoding="utf-8")
    (args.sortie / "textes.md").write_text(textes_markdown(publications, activites, annee, mois), encoding="utf-8")
    (args.sortie / "calendrier.csv").write_text(en_csv(publications), encoding="utf-8")
    (args.sortie / "calendrier.html").write_text(
        page_calendrier(publications, activites, annee, mois), encoding="utf-8")
    print(f"{len(publications)} publications proposées -> {args.sortie}/calendrier.md, .csv, .html et textes.md")
    return 0


def _registre(args: argparse.Namespace) -> Registre:
    """Les décisions de Christelle sont rangées à côté des priorités du mois."""
    return Registre(args.priorites.parent / "decisions.json")


def _planning(args: argparse.Namespace) -> Planning:
    """L'agenda connecté vaut pour tous les mois ; les annonces choisies, pour un seul."""
    return Planning(RACINE / "secrets", args.priorites.parent / "planning.json")


def _videos(args: argparse.Namespace) -> Videotheque:
    """Les vidéos prêtes valent pour tous les mois."""
    return Videotheque(args.medias / "videos")


def _diffuseur(args: argparse.Namespace) -> DiffuseurSimulation:
    """Le calendrier du mois reste en simulation : seules les pubs de l'année peuvent partir vraiment."""
    return DiffuseurSimulation(args.priorites.parent / "journal-publication.jsonl", _videos(args))


def commande_serveur(args: argparse.Namespace) -> int:
    charger_plan(_calculer(args)[1])  # vérifie les fichiers avant de démarrer
    if args.sans_mot_de_passe:
        acces, hote = None, "127.0.0.1"  # sans mot de passe : jamais ouvert au réseau
    elif not args.acces.exists():
        print("Aucun mot de passe défini. Lancez d'abord : python -m assistant mot-de-passe", file=sys.stderr)
        return 2
    else:
        acces, hote = Acces(args.acces), args.hote
    if not ffmpeg_disponible():
        print("FFmpeg est absent : le montage vidéo ne marchera pas (sudo apt install ffmpeg).", file=sys.stderr)
    videos = _videos(args)
    diffuseur = choisir_diffuseur(RACINE / "secrets", args.medias / "pubs" / "journal.jsonl", videos)
    if diffuseur.nom != "simulation":
        print("Envoi réel activé : les pubs validées partent sur Facebook et Instagram.")
    servir(lambda: _calculer(args), hote=hote, port=args.port, atelier=Atelier(args.medias),
           registre=_registre(args), acces=acces, diffuseur=_diffuseur(args),
           videos=videos, planning=_planning(args), pubs=Pubs(args.medias / "pubs", videos, diffuseur))
    return 0


def _vider_clavier() -> None:
    """Oublie les touches tapées avant la question, par exemple Entrée pendant les téléchargements."""
    try:
        import msvcrt  # Windows
    except ImportError:
        import termios
        try:
            termios.tcflush(sys.stdin, termios.TCIFLUSH)
        except (termios.error, OSError, ValueError):  # l'entrée n'est pas un clavier
            pass
        return
    while msvcrt.kbhit():
        msvcrt.getwch()


def commande_mot_de_passe(args: argparse.Namespace) -> int:
    print("Rien ne s'affiche pendant la frappe, c'est normal. Terminez par la touche Entrée.")
    _vider_clavier()
    try:
        while True:
            mot = getpass.getpass("Nouveau mot de passe : ")
            if not mot:
                print("Rien n'a été saisi. Recommençons.")
            elif len(mot) < LONGUEUR_MIN:
                print(f"Il faut au moins {LONGUEUR_MIN} caractères. Recommençons.")
            elif mot != getpass.getpass("Le même, encore une fois : "):
                print("Les deux saisies sont différentes. Recommençons.")
            else:
                break
    except (EOFError, KeyboardInterrupt):
        print("\nAucun mot de passe enregistré.", file=sys.stderr)
        return 2
    definir_mot_de_passe(args.acces, mot)
    print(f"Mot de passe enregistré (empreinte seulement) dans {args.acces}. "
          "Si l'appli est ouverte, relancez-la.")
    return 0


def commande_publier(args: argparse.Namespace) -> int:
    """À lancer chaque jour (tâche planifiée) : publie les contenus validés du jour."""
    erreur = _planning(args).actualiser()  # un cours annulé entre-temps ne doit pas être annoncé
    if erreur:
        print(f"Planning non relu, dernière copie utilisée : {erreur}", file=sys.stderr)
    publications = _registre(args).appliquer(_calculer(args)[0])
    r = publier_le_jour(publications, _registre(args), _diffuseur(args))
    print(f"Simulation : {len(r.publiees)} publiée(s), {len(r.echecs)} en échec, "
          f"{r.en_attente} validée(s) pour plus tard. Rien n'a été envoyé sur les réseaux.")
    for ident, raison in r.echecs:
        print(f"  échec {ident} : {raison}", file=sys.stderr)
    return 1 if r.echecs else 0


def commande_relier(args: argparse.Namespace) -> int:
    """Relie la Page Facebook et le compte Instagram. Tout reste sur cet ordinateur."""
    print("Guide pas à pas : docs/publication-reseaux.md. Rien ne s'affiche pendant la saisie des codes.")
    print("Le jeton provisoire doit avoir ces autorisations : " + ", ".join(DROITS))
    _vider_clavier()
    try:
        app_id = input("Identifiant de l'application Meta : ").strip()
        secret = getpass.getpass("Clé secrète de l'application : ").strip()
        jeton = getpass.getpass("Jeton provisoire : ").strip()
        pages = echanger(app_id, secret, jeton)
        if not pages:
            print("Aucune Page trouvée : vérifiez que vous gérez la Page et que vous l'avez cochée.", file=sys.stderr)
            return 2
        for i, page in enumerate(pages, 1):
            print(f"  {i}. {page['nom']}" + (f" (Instagram : {page['instagram']})" if page["compte_id"] else " (pas d'Instagram relié)"))
        choix = input("Numéro de la Page à relier : ").strip() if len(pages) > 1 else "1"
        if not choix.isdigit() or not 1 <= int(choix) <= len(pages):
            print("Ce numéro n'est pas dans la liste. Rien n'a été enregistré.", file=sys.stderr)
            return 2
        print("Envoi réel : les pubs validées par Christelle partiront vraiment, visibles par tout le monde.")
        reel = input("Tapez OUI pour l'activer, ou Entrée pour rester en simulation : ").strip().lower() == "oui"
        ecrire_acces(args.fichier, pages[int(choix) - 1], reel)
    except (EOFError, KeyboardInterrupt):
        print("\nRien n'a été enregistré.", file=sys.stderr)
        return 2
    except ErreurMeta as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 2
    print(f"« {pages[int(choix) - 1]['nom']} » est reliée. " + ("L'envoi réel est activé." if reel else "L'appli reste en simulation.")
          + " Si l'appli est ouverte, relancez-la.")
    return 0


def commande_monter(args: argparse.Namespace) -> int:
    activites = charger_activites(args.activites)
    if args.activite not in activites:
        raise ErreurConfiguration(f"activité inconnue : {args.activite} (choix : {', '.join(activites)})")
    activite = activites[args.activite]
    reglages = Reglages(
        titre=activite.angles[0].sujet if args.titre is None else args.titre,
        activite=activite.nom, action=activite.action, couleur=COULEURS.get(activite.code, "#17a398"),
        format=args.format, rythme=args.rythme, duree=args.duree,
        son="musique" if args.musique else args.son, musique=args.musique, logo=marque.logo(),
    )
    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    plans, duree = monter(args.videos, reglages, args.sortie,
                          suivi=lambda avancement, etape: print(f"{avancement:4.0%}  {etape}"))
    print(f"{len(plans)} passages, {duree:.0f} s -> {args.sortie}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="assistant", description="Assistant de communication Danse Santé")
    sous = parser.add_subparsers(dest="commande", required=True)

    p = sous.add_parser("planifier", help="Proposer le calendrier et les textes du mois (F1, F2)")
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
    s.add_argument("--medias", type=Path, default=RACINE / "medias",
                   help="Dossier des vidéos déposées et montées (défaut : medias/, jamais versionné)")
    s.add_argument("--acces", type=Path, default=RACINE / "secrets" / "acces.json",
                   help="Fichier du mot de passe (défaut : secrets/acces.json, jamais versionné)")
    s.add_argument("--sans-mot-de-passe", action="store_true",
                   help="Pour essayer sur cet ordinateur seulement : l'appli n'est pas ouverte au réseau")
    s.set_defaults(fonction=commande_serveur)

    w = sous.add_parser("mot-de-passe", help="Définir ou changer le mot de passe de l'appli")
    w.add_argument("--acces", type=Path, default=RACINE / "secrets" / "acces.json")
    w.set_defaults(fonction=commande_mot_de_passe)

    x = sous.add_parser("relier-reseaux", help="Relier la Page Facebook et le compte Instagram")
    x.add_argument("--fichier", type=Path, default=RACINE / "secrets" / "reseaux.toml")
    x.set_defaults(fonction=commande_relier)

    d = sous.add_parser("publier", help="Publier les contenus validés du jour (simulation, F3)")
    d.add_argument("priorites", type=Path, help="Fichier des priorités du mois (TOML)")
    d.add_argument("--activites", type=Path, default=RACINE / "config" / "activites.toml")
    d.add_argument("--medias", type=Path, default=RACINE / "medias", help="Dossier des vidéos (défaut : medias/)")
    d.set_defaults(fonction=commande_publier)

    m = sous.add_parser("monter", help="Monter des vidéos en un film de 20 à 30 s (F2)")
    m.add_argument("videos", type=Path, nargs="+", help="Vidéos brutes, dans l'ordre souhaité")
    m.add_argument("--sortie", type=Path, default=Path("sorties/montage.mp4"))
    m.add_argument("--activites", type=Path, default=RACINE / "config" / "activites.toml")
    m.add_argument("--activite", default="loisir", help="Code de l'activité (défaut : loisir)")
    m.add_argument("--titre", help="Texte du début (défaut : premier angle de l'activité)")
    m.add_argument("--format", choices=FORMATS, default="vertical")
    m.add_argument("--rythme", choices=RYTHMES, default="doux")
    m.add_argument("--duree", type=float, default=25, help="De 20 à 30 secondes (défaut : 25)")
    m.add_argument("--son", choices=("aucun", "original"), default="aucun")
    m.add_argument("--musique", type=Path, help="Fichier de musique libre de droits")
    m.set_defaults(fonction=commande_monter)

    args = parser.parse_args(argv)
    try:
        return args.fonction(args)
    except (ErreurConfiguration, ErreurMontage) as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
