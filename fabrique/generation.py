"""Générer une pub vidéo à partir d'un style (dossier `videos/styles/`).

Christelle choisit un style, une activité et ses textes ; l'appli lance le moteur de rendu
des styles (`node videos/styles/rendre.mjs`), qui filme une animation image par image et y
ajoute une musique originale. Aucun crédit d'IA n'est consommé : les styles ont été écrits
une fois, chaque nouvelle vidéo est un simple calcul sur l'ordinateur.

Deux pubs du même style ne se ressemblent pas : chaque demande reçoit une variante (couleurs,
danseurs, pas, placements, décor) éloignée des pubs précédentes (`variantes.py`).

Une seule vidéo est fabriquée à la fois (le rendu occupe tout le processeur) ; les autres
attendent leur tour. Chaque génération a son dossier : `demande.json`, puis la vidéo.

Comme pour le montage, une vidéo générée n'est utilisable qu'une fois validée par Christelle,
avec les trois vérifications (R1, R3).
"""

from __future__ import annotations

import json
import queue
import re
import secrets
import os
import shutil
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Callable

from assistant import marque, musiques
from assistant.textes import ecarts
from assistant.validation import VERIFICATIONS

from . import variantes

STYLES = {  # secours si videos/styles/styles.json est absent ; durées mesurées sur un PC à 4 cœurs
    "silhouettes": "Coucher de soleil (environ 48 s)",
    "neon": "Néons (environ 24 s)",
    "lucioles": "Lucioles (environ 22 s)",
    "lanterne": "Papier et lumière (environ 26 s)",
}
LIGNE_MAX = 25  # au-delà, le moteur réduit fortement la taille du texte
MUSIQUE_AUTO = "auto"  # l'appli choisit la musique la moins récemment utilisée
DUREE_VIDEO = 13.5  # secondes, comme DUREE dans videos/styles/commun.js
MUSIQUE_DE_SECOURS = "valse-lente"
DUREE_MAX = 30 * 60  # secondes : au-delà, on considère que le rendu est bloqué


def _duree(secondes) -> str:
    if not isinstance(secondes, (int, float)) or secondes <= 0:
        return ""
    return f" (environ {round(secondes)} s)" if secondes < 90 else f" (environ {round(secondes / 60)} min)"


def charger_styles(dossier: Path) -> dict[str, dict]:
    """Styles proposés : ceux de videos/styles/styles.json, sinon les mêmes, sans aperçu.

    Chaque style : nom (avec la durée de fabrication), description, duree_rendu_s, apercu
    (True si videos/styles/apercus/CODE.jpg existe).
    """
    fichier = Path(dossier) / "styles.json"
    styles: dict[str, dict] = {}
    try:
        liste = json.loads(fichier.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        liste = None
    for s in liste if isinstance(liste, list) else []:
        code = s.get("code") if isinstance(s, dict) else None
        if not isinstance(code, str) or not re.fullmatch(r"[a-z0-9-]{1,40}", code):
            continue
        styles[code] = {"nom": str(s.get("nom") or code) + _duree(s.get("duree_rendu_s")),
                        "description": str(s.get("description") or ""),
                        "duree_rendu_s": s.get("duree_rendu_s"),
                        "apercu": (Path(dossier) / "apercus" / f"{code}.jpg").is_file()}
    if not styles:
        styles = {code: {"nom": nom, "description": "", "duree_rendu_s": None, "apercu": False}
                  for code, nom in STYLES.items()}
    return styles


class ErreurGeneration(ValueError):
    """Demande impossible, avec un message à afficher tel quel."""


def _lignes(valeur, nombre_max: int, nom: str) -> list[str]:
    if isinstance(valeur, str):
        valeur = valeur.splitlines()
    lignes = [str(x).strip() for x in (valeur or []) if str(x).strip()]
    if not lignes:
        raise ErreurGeneration(f"{nom} : écrivez au moins une ligne.")
    if len(lignes) > nombre_max:
        raise ErreurGeneration(f"{nom} : {nombre_max} lignes au maximum.")
    trop_longues = [x for x in lignes if len(x) > LIGNE_MAX]
    if trop_longues:
        raise ErreurGeneration(f"{nom} : coupez « {trop_longues[0]} » en deux lignes "
                               f"({LIGNE_MAX} caractères au plus par ligne).")
    return lignes


class Generateur:
    def __init__(self, racine: Path, styles: Path, demarrer: bool = True,
                 logo: Callable[[], Path | None] = marque.logo):
        self.racine = Path(racine)
        self.styles = Path(styles)
        self.logo = logo  # relu à chaque vidéo : déposer le logo suffit, sans redémarrer
        self.racine.mkdir(parents=True, exist_ok=True)
        self._verrou = threading.RLock()
        self._tour = threading.Condition()  # l'IA et le rendu, chacun son tour (voir tour_ia)
        self._ia_en_attente, self._rendu_en_cours = 0, False
        self._file: queue.Queue[str] = queue.Queue()
        for g in self.lister():  # reprise après un redémarrage
            if g["etat"] in ("en_attente", "en_cours"):
                g["etat"] = "en_attente"
                self._ecrire(g)
                self._file.put(g["id"])
        if demarrer:
            threading.Thread(target=self._travailler, daemon=True).start()

    # --- Ce qu'il faut sur l'ordinateur ---------------------------------------------------

    def liste_styles(self) -> dict[str, dict]:
        return charger_styles(self.styles)

    def liste_musiques(self) -> dict[str, dict]:
        """Les musiques au choix ; aucune si le moteur des styles ne sait pas les recevoir."""
        return musiques.catalogue() if (self.styles / "styles.json").is_file() else {}

    def manques(self) -> list[str]:
        """Ce qui manque pour générer une vidéo (liste vide : tout est prêt)."""
        manques = []
        if not (self.styles / "rendre.mjs").is_file():
            manques.append("les styles vidéo (dossier videos/styles)")
        elif not (self.styles / "node_modules").is_dir():
            manques.append("les modules des styles (npm install dans videos/styles)")
        for programme, nom in (("node", "Node.js"), ("ffmpeg", "FFmpeg")):
            if shutil.which(programme) is None:
                manques.append(nom)
        return manques

    # --- Lecture et écriture ---------------------------------------------------------------

    def _dossier(self, identifiant: str) -> Path:
        dossier = self.racine / identifiant
        if not re.fullmatch(r"[0-9a-f]{16}", identifiant) or not (dossier / "demande.json").is_file():
            raise KeyError("Génération introuvable.")
        return dossier

    def lire(self, identifiant: str) -> dict:
        return json.loads((self._dossier(identifiant) / "demande.json").read_text(encoding="utf-8"))

    def _ecrire(self, g: dict) -> None:
        fichier = self.racine / g["id"] / "demande.json"
        provisoire = fichier.with_suffix(".tmp")
        provisoire.write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")
        provisoire.replace(fichier)

    def lister(self) -> list[dict]:
        liste = []
        for d in self.racine.iterdir():
            if (d / "demande.json").is_file():
                liste.append(json.loads((d / "demande.json").read_text(encoding="utf-8")))
        return sorted(liste, key=lambda g: g["cree"], reverse=True)

    def video(self, identifiant: str) -> Path:
        chemin = self._dossier(identifiant) / "pub.mp4"
        if not chemin.is_file():
            raise KeyError("Vidéo pas encore prête.")
        return chemin

    # Les pubs déjà demandées, la plus récente d'abord : la suivante doit s'en éloigner.

    def variantes_passees(self, style: str) -> list[dict]:
        return [g["variante"] for g in self.lister() if g["style"] == style and g.get("variante")]

    def musiques_passees(self) -> list[str]:
        return [g["musique"] for g in self.lister() if g.get("musique")]

    def accroches_passees(self) -> list[str]:
        return [" ".join(g["textes"]["accroche"]) for g in self.lister()]

    def messages_passes(self) -> list[str]:
        return [" ".join(g["textes"]["message"]) for g in self.lister()]

    # --- Actions de Christelle -------------------------------------------------------------

    def demander(self, demande: dict) -> dict:
        style = demande.get("style")
        styles = self.liste_styles()
        if style not in styles:
            raise ErreurGeneration("Choisissez un style.")
        musique = str(demande.get("musique") or "")  # vide : la musique du style
        if musique == MUSIQUE_AUTO:
            activite = str(demande.get("activite", "")).strip()
            musique = variantes.choisir_musique(self.liste_musiques(), activite, self.musiques_passees())
        if musique and musique not in self.liste_musiques():
            raise ErreurGeneration("Choisissez une musique de la liste.")
        textes = {
            "accroche": _lignes(demande.get("accroche"), 2, "Accroche"),
            "message": _lignes(demande.get("message"), 3, "Message"),
            "activite": str(demande.get("activite", "")).strip()[:40] or "Danse Santé",
            "contact": str(demande.get("contact", "")).strip()[:40] or "Contactez Christelle",
            "site": "dansesante.fr",
        }
        probleme = ecarts(" ".join(textes["accroche"] + textes["message"] + [textes["contact"]]))
        if probleme:
            raise ErreurGeneration("Texte à revoir : " + " ; ".join(probleme))
        manques = self.manques()
        if manques:
            raise ErreurGeneration("Il manque sur cet ordinateur : " + ", ".join(manques) + ".")
        catalogue = variantes.charger(self.styles)
        variante = None
        if catalogue:  # une idée choisie apporte sa variante ; sinon on en tire une nouvelle
            choisie = variantes.valider(catalogue, demande.get("variante"))
            tiree = variantes.tirer(catalogue, self.variantes_passees(style))
            variante = variantes.completer({**tiree, **choisie}, textes["activite"])
        g = {"id": secrets.token_hex(8), "cree": datetime.now().isoformat(timespec="seconds"),
             "style": style, "nom_style": styles[style]["nom"], "textes": textes, "musique": musique,
             "variante": variante, "ambiance": variantes.decrire(catalogue, variante),
             "etat": "en_attente", "erreur": "", "duree_rendu": None}
        (self.racine / g["id"]).mkdir()
        self._ecrire(g)
        self._file.put(g["id"])
        return g

    def decider(self, identifiant: str, action: str, demande: dict) -> dict:
        with self._verrou:
            g = self.lire(identifiant)
            if g["etat"] not in ("prete", "validee", "refusee"):
                raise ErreurGeneration("La vidéo n'est pas encore prête.")
            if action == "valider":
                manquantes = [v for k, v in VERIFICATIONS.items() if k not in demande.get("verifications", [])]
                if manquantes:
                    raise ErreurGeneration("À vérifier avant de valider : " + ", ".join(manquantes) + ".")
                g["etat"] = "validee"
            elif action == "refuser":
                g["etat"] = "refusee"
            else:
                raise ErreurGeneration("Action inconnue.")
            self._ecrire(g)
            return g

    # --- Fabrication ---------------------------------------------------------------------

    def _travailler(self) -> None:
        while True:
            self.fabriquer(self._file.get())

    @contextmanager
    def tour_ia(self, attente: float):
        """Réserve le processeur à l'IA locale : en même temps qu'un rendu, elle est plus de cinq fois plus lente.

        Elle passe avant les vidéos en attente. Donne False si la vidéo en cours dure plus que `attente` secondes.
        """
        with self._tour:
            self._ia_en_attente += 1
            libre = self._tour.wait_for(lambda: not self._rendu_en_cours, attente)
        try:
            yield libre
        finally:
            with self._tour:
                self._ia_en_attente -= 1
                self._tour.notify_all()

    def fabriquer(self, identifiant: str) -> None:
        with self._tour:
            self._tour.wait_for(lambda: not self._ia_en_attente)
            self._rendu_en_cours = True
        try:
            self._fabriquer(identifiant)
        finally:
            with self._tour:
                self._rendu_en_cours = False
                self._tour.notify_all()

    def _fabriquer(self, identifiant: str) -> None:
        with self._verrou:
            g = self.lire(identifiant)
            g["etat"] = "en_cours"
            self._ecrire(g)
        dossier = self._dossier(identifiant)
        # Le moteur exige que le fichier de textes soit dans son propre dossier.
        textes = self.styles / f".textes-{identifiant}.json"
        textes.write_text(json.dumps(g["textes"], ensure_ascii=False), encoding="utf-8")
        commande = ["node", "rendre.mjs", g["style"], "--textes", textes.name, "--sortie", str(dossier)]
        variante = self.styles / f".variante-{identifiant}.json"
        if g.get("variante"):  # absente des demandes faites avant l'arrivée des variantes
            variante.write_text(json.dumps(g["variante"]), encoding="utf-8")
            commande += ["--variante", variante.name]
        logo = self.logo()
        # Seul le moteur qui publie styles.json sait poser le logo sur l'écran de fin.
        if logo is not None and (self.styles / "styles.json").is_file():
            commande += ["--logo", str(Path(logo).resolve())]
        debut = time.monotonic()
        composee = None
        try:
            if g["style"] not in self.liste_styles():
                raise ErreurGeneration("Ce style n'est plus proposé. Refaites la pub avec un autre style.")
            if g.get("musique"):  # absente des demandes faites avant l'arrivée des musiques
                composee = musiques.preparer(g["musique"], DUREE_VIDEO, dossier)
                commande += ["--musique", str(composee)]
            elif not musiques.numpy_disponible() and self.liste_musiques():
                # La musique du style se calcule avec numpy : sans lui, la valse enregistrée la remplace.
                commande += ["--musique", str(musiques.ecoute(MUSIQUE_DE_SECOURS))]
            r = subprocess.run(
                commande,
                cwd=self.styles, capture_output=True, timeout=DUREE_MAX,
                # Node écrit en UTF-8 ; sous Windows, Python lirait sinon en cp1252.
                encoding="utf-8", errors="replace",
                # Le moteur appelle Python pour la musique : on lui donne celui de l'appli,
                # qui a numpy (sous Windows, « python » peut ouvrir le Microsoft Store).
                env={**os.environ, "PYTHON": sys.executable})
            produit = dossier / f"{g['style']}.mp4"
            if r.returncode != 0 or not produit.is_file():
                raise ErreurGeneration((r.stderr or r.stdout or "rendu interrompu").strip()[-600:])
            produit.replace(dossier / "pub.mp4")
            g.update(etat="prete", duree_rendu=round(time.monotonic() - debut))
        except subprocess.TimeoutExpired:
            g.update(etat="echec", erreur="Rendu trop long : arrêté au bout de 30 minutes.")
        except Exception as e:  # noqa: BLE001 — une panne ne doit jamais bloquer la file d'attente
            g.update(etat="echec", erreur=str(e) or e.__class__.__name__)
        finally:
            textes.unlink(missing_ok=True)
            variante.unlink(missing_ok=True)
            if composee is not None and composee.parent == dossier.resolve():
                composee.unlink(missing_ok=True)  # la musique est dans la vidéo ; jamais le MP3 du catalogue
        with self._verrou:
            self._ecrire(g)
