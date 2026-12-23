"""Atelier vidéo : garde les vidéos déposées et fait les montages un par un.

Chaque montage est un dossier de `medias/` :

    medias/3f9c…/montage.json     réglages, liste des vidéos, état, vérifications
    medias/3f9c…/source-ab12.mov  vidéos déposées
    medias/3f9c…/film.mp4         résultat

Un seul montage tourne à la fois : le Raspberry Pi n'a pas la puissance d'en faire deux. L'état est
écrit sur le disque, donc un montage interrompu par une coupure de courant repart tout seul.
"""

from __future__ import annotations

import json
import queue
import re
import secrets
import shutil
import sys
import tempfile
import threading
from datetime import datetime
from pathlib import Path
from typing import BinaryIO

from . import marque, musiques
from .montage import (ErreurMontage, Plan, Reglages, creer_vignette, lire_infos, monter,
                      verifier_musique)

TAILLE_MAX = 2 * 1024**3  # 2 Go par fichier, soit environ 5 min de 4K
VIDEOS_MAX = 20
RESERVE_DISQUE = 1024**3  # on garde toujours 1 Go libre pour le Pi et le montage

VERIFICATIONS = ("image", "musique")  # règle R3


class Introuvable(LookupError):
    """Montage ou fichier inexistant."""


class Atelier:
    def __init__(self, racine: Path, demarrer: bool = True):
        self.racine = Path(racine)
        self.racine.mkdir(parents=True, exist_ok=True)
        self._verrou = threading.RLock()
        self._file: queue.Queue[str] = queue.Queue()
        self._avancements: dict[str, tuple[float, str]] = {}  # en mémoire : évite d'user la carte SD
        for montage in self.lister():
            if montage["etat"] in ("en_attente", "en_cours"):
                self._file.put(montage["id"])
        if demarrer:
            threading.Thread(target=self._travailler, daemon=True).start()

    # --- Lecture et écriture ---

    def _dossier(self, identifiant: str) -> Path:
        # Le format imposé empêche de sortir de `medias/` avec un identifiant comme « ../.. ».
        dossier = self.racine / identifiant
        if not re.fullmatch(r"[0-9a-f]{16}", identifiant) or not (dossier / "montage.json").is_file():
            raise Introuvable("Montage introuvable.")
        return dossier

    def _lire(self, identifiant: str) -> dict:
        return json.loads((self._dossier(identifiant) / "montage.json").read_text(encoding="utf-8"))

    def _ecrire(self, montage: dict) -> None:
        fichier = self.racine / montage["id"] / "montage.json"
        provisoire = fichier.with_suffix(".tmp")
        provisoire.write_text(json.dumps(montage, ensure_ascii=False, indent=1), encoding="utf-8")
        provisoire.replace(fichier)  # jamais de fichier à moitié écrit

    def lire(self, identifiant: str) -> dict:
        with self._verrou:
            montage = self._lire(identifiant)
            avancement, etape = self._avancements.get(identifiant, (0.0, "En attente"))
            return {**montage, "avancement": avancement, "etape": etape}

    def lister(self) -> list[dict]:
        """Montages, du plus récent au plus ancien."""
        identifiants = [f.parent.name for f in self.racine.glob("*/montage.json")]
        with self._verrou:
            montages = [self.lire(i) for i in identifiants if re.fullmatch(r"[0-9a-f]{16}", i)]
        return sorted(montages, key=lambda m: m["cree_le"], reverse=True)

    def _modifiable(self, identifiant: str) -> dict:
        montage = self._lire(identifiant)
        if montage["etat"] in ("en_attente", "en_cours"):
            raise ErreurMontage("Ce montage est en cours : attendez qu'il soit terminé.")
        return montage

    # --- Actions de l'interface ---

    def creer(self) -> dict:
        identifiant = secrets.token_hex(8)
        (self.racine / identifiant).mkdir()
        self._ecrire({
            "id": identifiant, "cree_le": datetime.now().isoformat(timespec="microseconds"),
            "etat": "brouillon", "videos": [], "musique": None, "reglages": {}, "plans": [],
            "deja_vus": [], "duree": None, "erreur": None, "verifications": [], "version": 0,
        })
        return self.lire(identifiant)

    def _recevoir(self, dossier: Path, nom: str, flux: BinaryIO, taille: int) -> Path:
        """Copie le fichier par morceaux, sans jamais le charger entier en mémoire."""
        if taille <= 0:
            raise ErreurMontage("Le fichier est vide.")
        if taille > TAILLE_MAX:
            raise ErreurMontage("Fichier trop lourd : 2 Go maximum.")
        if shutil.disk_usage(self.racine).free < taille + RESERVE_DISQUE:
            raise ErreurMontage("Il n'y a plus assez de place : supprimez d'anciens montages.")
        # Le nom d'origine ne sert qu'à l'affichage, jamais comme chemin.
        chemin = dossier / f"{nom}-{secrets.token_hex(4)}"
        try:
            with chemin.open("wb") as sortie:
                reste = taille
                while reste:
                    morceau = flux.read(min(reste, 1024 * 1024))
                    if not morceau:
                        raise ErreurMontage("L'envoi a été interrompu : recommencez.")
                    sortie.write(morceau)
                    reste -= len(morceau)
        except BaseException:
            chemin.unlink(missing_ok=True)
            raise
        return chemin

    def ajouter_video(self, identifiant: str, nom: str, flux: BinaryIO, taille: int) -> dict:
        dossier = self._dossier(identifiant)
        with self._verrou:
            if len(self._modifiable(identifiant)["videos"]) >= VIDEOS_MAX:
                raise ErreurMontage(f"{VIDEOS_MAX} vidéos au maximum par montage.")
        chemin = self._recevoir(dossier, "source", flux, taille)
        vignette = chemin.with_name(chemin.name + ".jpg")
        try:
            infos = lire_infos(chemin)
            creer_vignette(chemin, vignette, infos.duree / 2)
            with self._verrou:
                montage = self._modifiable(identifiant)
                video = {"fichier": chemin.name, "nom": nom[:120], "duree": round(infos.duree, 1),
                         "couchee": infos.largeur > infos.hauteur}
                montage["videos"].append(video)
                self._ecrire(montage)
        except BaseException:
            chemin.unlink(missing_ok=True)
            vignette.unlink(missing_ok=True)
            raise
        return video

    def ajouter_musique(self, identifiant: str, nom: str, flux: BinaryIO, taille: int) -> dict:
        dossier = self._dossier(identifiant)
        with self._verrou:
            self._modifiable(identifiant)
        chemin = self._recevoir(dossier, "musique", flux, taille)
        try:
            verifier_musique(chemin)
            with self._verrou:
                montage = self._modifiable(identifiant)
                ancienne = montage["musique"]
                montage["musique"] = {"fichier": chemin.name, "nom": nom[:120]}
                self._ecrire(montage)
        except BaseException:
            chemin.unlink(missing_ok=True)
            raise
        if ancienne:
            (dossier / ancienne["fichier"]).unlink(missing_ok=True)
        return montage["musique"]

    def retirer_video(self, identifiant: str, fichier: str) -> None:
        with self._verrou:
            montage = self._modifiable(identifiant)
            restantes = [v for v in montage["videos"] if v["fichier"] != fichier]
            if len(restantes) == len(montage["videos"]):
                raise Introuvable("Vidéo introuvable.")
            montage["videos"], montage["deja_vus"] = restantes, []
            self._ecrire(montage)
            for nom in (fichier, fichier + ".jpg"):
                (self.racine / identifiant / nom).unlink(missing_ok=True)

    def lancer(self, identifiant: str, reglages: dict, ordre: list[str], autre: bool = False) -> dict:
        """Met le montage en file. `autre=True` évite les passages déjà montrés."""
        with self._verrou:
            montage = self._modifiable(identifiant)
            par_nom = {v["fichier"]: v for v in montage["videos"]}
            if sorted(ordre) != sorted(par_nom):
                raise ErreurMontage("La liste des vidéos a changé : rechargez la page.")
            if not ordre:
                raise ErreurMontage("Ajoutez au moins une vidéo.")
            montage["videos"] = [par_nom[f] for f in ordre]
            montage["deja_vus"] = montage["deja_vus"] + montage["plans"] if autre else []
            montage["reglages"] = {
                "titre": str(reglages.get("titre", ""))[:90],
                "activite": str(reglages.get("activite", ""))[:40],
                "action": str(reglages.get("action", ""))[:140],
                "couleur": str(reglages.get("couleur", "")),
                "format": str(reglages.get("format", "")),
                "rythme": str(reglages.get("rythme", "")),
                "duree": float(reglages.get("duree", 25)),
                "son": str(reglages.get("son", "")),
            }
            if montage["reglages"]["son"] == "maison":
                morceau = str(reglages.get("morceau", ""))
                if morceau not in musiques.catalogue():
                    raise ErreurMontage("Choisissez une musique de la liste.")
                montage["reglages"]["morceau"] = morceau
            self._reglages(montage).verifier()
            # Règle R2 : un film refait doit être vérifié et validé à nouveau.
            montage.update(etat="en_attente", erreur=None, verifications=[])
            self._ecrire(montage)
            self._avancements[identifiant] = (0.0, "En attente")
        self._file.put(identifiant)
        return self.lire(identifiant)

    def valider(self, identifiant: str, verifications: list[str]) -> dict:
        """Règles R1 et R3 : le film n'est validé qu'une fois image et musique vérifiées."""
        with self._verrou:
            montage = self._lire(identifiant)
            if montage["etat"] not in ("a_valider", "valide"):
                raise ErreurMontage("Il n'y a pas encore de film à valider.")
            if set(verifications) != set(VERIFICATIONS):
                raise ErreurMontage("Cochez les deux vérifications avant de valider.")
            montage.update(etat="valide", verifications=sorted(verifications))
            self._ecrire(montage)
        return self.lire(identifiant)

    def supprimer(self, identifiant: str) -> None:
        """Efface le montage et toutes ses vidéos d'origine."""
        with self._verrou:
            self._modifiable(identifiant)
            shutil.rmtree(self._dossier(identifiant))
            self._avancements.pop(identifiant, None)

    def fichier(self, identifiant: str, nom: str) -> Path:
        """Film ou vignette à montrer dans le navigateur (les sources ne ressortent jamais)."""
        chemin = self._dossier(identifiant) / nom
        if not re.fullmatch(r"film\.mp4|source-[0-9a-f]{8}\.jpg", nom) or not chemin.is_file():
            raise Introuvable("Fichier introuvable.")
        return chemin

    # --- Montage en arrière-plan ---

    def _reglages(self, montage: dict, travail: Path | None = None) -> Reglages:
        reglages = dict(montage["reglages"])
        morceau = reglages.pop("morceau", None)
        if morceau:  # musique du projet : composée à la durée du film, dans son dossier de travail
            reglages["son"] = "musique"
            musique = musiques.preparer(morceau, reglages["duree"], travail) if travail else musiques.ecoute(morceau)
        else:
            depose = montage["musique"]
            musique = self.racine / montage["id"] / depose["fichier"] if depose else None
        positions = {v["fichier"]: i for i, v in enumerate(montage["videos"])}
        return Reglages(
            **reglages,
            musique=musique,
            logo=marque.logo(),
            deja_vus=[Plan(positions[p["fichier"]], p["debut"], p["duree"])
                      for p in montage["deja_vus"] if p["fichier"] in positions],
        )

    def _travailler(self) -> None:
        while True:
            identifiant = self._file.get()
            try:
                self.traiter(identifiant)
            except Exception as e:  # noqa: BLE001 (l'atelier doit survivre à un montage raté)
                print(f"Montage {identifiant} : {e!r}", file=sys.stderr)
            finally:
                self._file.task_done()

    def traiter(self, identifiant: str) -> None:
        with self._verrou:
            montage = self._lire(identifiant)
            montage["etat"] = "en_cours"
            self._ecrire(montage)
        dossier = self.racine / identifiant
        for reste in dossier.glob("travail-*"):  # laissé par une coupure de courant
            shutil.rmtree(reste, ignore_errors=True)

        def suivi(avancement: float, etape: str) -> None:
            self._avancements[identifiant] = (avancement, etape)

        try:
            with tempfile.TemporaryDirectory(prefix="travail-", dir=dossier) as travail:
                suivi(0.0, "Je prépare la musique et les réglages")
                plans, duree = monter([dossier / v["fichier"] for v in montage["videos"]],
                                      self._reglages(montage, Path(travail)), dossier / "film.mp4", suivi)
            montage.update(
                etat="a_valider", duree=round(duree, 1), version=montage["version"] + 1,
                plans=[{"fichier": montage["videos"][p.video]["fichier"], "debut": p.debut,
                        "duree": round(p.duree, 3)} for p in plans],
            )
        except ErreurMontage as e:
            montage.update(etat="erreur", erreur=str(e))
        except Exception as e:  # noqa: BLE001
            print(f"Montage {identifiant} : {e!r}", file=sys.stderr)
            montage.update(etat="erreur", erreur="Le montage a échoué. Réessayez, ou retirez la dernière vidéo ajoutée.")
        with self._verrou:
            self._ecrire(montage)
