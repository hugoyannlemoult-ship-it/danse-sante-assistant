"""Fonction F3 — décisions de Christelle sur chaque publication (règles R1, R2, R3).

Le calendrier est recalculé à chaque visite à partir des fichiers de configuration ; les
décisions, elles, sont enregistrées à part dans `decisions.json`, à côté des priorités du
mois. Chaque publication y est repérée par sa date prévue et son réseau (ex. 2027-03-02-facebook).

Ce qui est permis selon le statut :

| Statut                 | Valider | Modifier | Préparer, vidéo | Reporter | Refuser |
|------------------------|---------|----------|-----------------|----------|---------|
| proposée, modifiée,    |   oui   |   oui    |       oui       |   oui    |   oui   |
| reportée, en échec     |         |          |                 |          |         |
| validée                |   —     | oui (R2) |    oui (R2)     |   oui    |   oui   |
| refusée                |   —     | oui (la repropose) | —     |    —     |    —    |
| publiée                |   —     |    —     |        —        |    —     |    —    |

- Valider demande les trois vérifications de R3 et un texte sans alerte.
- Modifier une publication, même validée, la remet « modifiée » : à revalider (R2).
- « Préparer » fixe l'heure et la musique, « vidéo » ajoute ou retire la vidéo. Sur une
  publication validée, c'est aussi une modification (R2).
"""

from __future__ import annotations

import json
import os
import re
import threading
from datetime import date, datetime
from pathlib import Path

from . import conseils, musiques
from .modeles import Publication, Reseau, Statut
from .textes import controler

VERIFICATIONS = {
    "informations": "Informations exactes (dates, lieux, contact)",
    "images": "Autorisations d'image des personnes visibles",
    "musique": "Droits de la musique utilisée",
}

MUSIQUES = {  # d'où vient la musique d'une publication
    "reseau": "Morceau choisi dans Facebook ou Instagram",
    "maison": "Musique du projet",
    "video": "Déjà dans la vidéo",
    "aucune": "Sans musique",
}

MODIFIABLES = {Statut.PROPOSEE, Statut.MODIFIEE, Statut.REPORTEE, Statut.EN_ECHEC, Statut.VALIDEE}
ACTIONS = {
    "valider": {Statut.PROPOSEE, Statut.MODIFIEE, Statut.REPORTEE, Statut.EN_ECHEC},
    "modifier": MODIFIABLES | {Statut.REFUSEE},
    "preparer": MODIFIABLES,
    "video": MODIFIABLES,
    "reporter": MODIFIABLES,
    "refuser": MODIFIABLES,
}

LIBELLES = {Statut.PROPOSEE: "à valider", Statut.MODIFIEE: "modifiée", Statut.VALIDEE: "validée",
            Statut.REPORTEE: "reportée", Statut.REFUSEE: "refusée", Statut.PUBLIEE: "publiée",
            Statut.EN_ECHEC: "en échec"}


class ActionImpossible(ValueError):
    """Action refusée, avec un message à afficher tel quel."""


def identifiant(p: Publication) -> str:
    """Repère stable : date prévue à l'origine (même après un report) et réseau.
    Une annonce tirée du planning porte son propre repère (voir planning.py)."""
    return p.repere or f"{(p.jour_prevu or p.jour).isoformat()}-{p.reseau.value}"


def lire_musique(demande) -> dict | None:
    """Contrôle la musique choisie. None : pas encore choisie."""
    if not demande:
        return None
    genre = demande.get("type") if isinstance(demande, dict) else None
    if genre not in MUSIQUES:
        raise ActionImpossible("Choisissez une musique de la liste.")
    if genre == "maison":
        morceau = musiques.catalogue().get(str(demande.get("code")))
        if morceau is None:
            raise ActionImpossible("Choisissez une musique de la liste.")
        return {"type": genre, "code": morceau["code"], "titre": morceau["nom"]}
    if genre == "reseau":
        titre = " ".join(str(demande.get("titre", "")).split())[:120]
        if not titre:
            raise ActionImpossible("Notez le titre du morceau choisi.")
        return {"type": genre, "titre": titre}
    return {"type": genre, "titre": MUSIQUES[genre]}


class Registre:
    """Fichier des décisions, partagé par tous les appareils connectés."""

    def __init__(self, chemin: Path):
        self.chemin = chemin
        self._verrou = threading.Lock()

    def _lire(self) -> dict:
        try:
            return json.loads(self.chemin.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}

    def _ecrire(self, donnees: dict) -> None:
        # Écriture dans un fichier temporaire puis remplacement : une coupure de courant
        # au mauvais moment ne laisse jamais un fichier à moitié écrit.
        self.chemin.parent.mkdir(parents=True, exist_ok=True)
        temporaire = self.chemin.with_suffix(".tmp")
        temporaire.write_text(json.dumps(donnees, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(temporaire, self.chemin)

    def appliquer(self, publications: list[Publication]) -> list[Publication]:
        """Reporte sur le calendrier calculé les décisions enregistrées."""
        decisions = self._lire()
        for p in publications:
            d = decisions.get(identifiant(p))
            if not d:
                continue
            p.statut = Statut(d["statut"])
            if "texte" in d:
                p.texte = d["texte"]
                p.titre = d.get("titre", p.titre)
            p.heure, p.musique, p.video = d.get("heure", ""), d.get("musique"), d.get("video")
            if "report" in d:
                p.notes.append(f"Prévue initialement le {p.jour.strftime('%d/%m')}")
                p.jour_prevu, p.jour = p.jour, date.fromisoformat(d["report"])
            if d.get("motif"):
                p.notes.append(d["motif"])
            p.alertes = controler(p)
        publications.sort(key=lambda p: (p.jour, p.reseau.value))
        return publications

    def decidees(self) -> set[str]:
        """Identifiants des publications sur lesquelles une décision existe."""
        return set(self._lire())

    def historique(self, ident: str) -> list[dict]:
        return self._lire().get(ident, {}).get("historique", [])

    def decider(self, publication: Publication, action: str, demande: dict) -> Publication:
        """Applique une action de Christelle et l'enregistre. `publication` doit déjà
        porter les décisions précédentes (voir `appliquer`)."""
        if action not in ACTIONS:
            raise ActionImpossible("Action inconnue.")
        if publication.statut not in ACTIONS[action]:
            raise ActionImpossible(
                f"Impossible de {action} une publication {LIBELLES[publication.statut]}.")

        with self._verrou:
            decisions = self._lire()
            ident = identifiant(publication)
            d = decisions.setdefault(ident, {})
            detail = ""

            if action == "valider":
                manquantes = [v for k, v in VERIFICATIONS.items() if k not in demande.get("verifications", [])]
                if manquantes:
                    raise ActionImpossible("À vérifier avant de valider : " + ", ".join(manquantes) + ".")
                if publication.alertes:
                    raise ActionImpossible("Corrigez d'abord le texte : " + " ; ".join(publication.alertes))
                if publication.reseau is Reseau.YOUTUBE and not publication.video:
                    raise ActionImpossible("YouTube n'accepte que des vidéos : ajoutez-la avant de valider.")
                publication.statut = Statut.VALIDEE

            elif action == "modifier":
                texte = str(demande.get("texte", "")).strip()
                if not texte:
                    raise ActionImpossible("Le texte ne peut pas être vide.")
                publication.texte = texte
                publication.titre = str(demande.get("titre", publication.titre)).strip()
                publication.alertes = controler(publication)
                publication.statut = Statut.MODIFIEE  # R2 : toujours à revalider
                d["texte"], d["titre"] = publication.texte, publication.titre
                d.pop("motif", None)

            elif action in ("preparer", "video"):
                avant = (publication.heure, publication.musique, publication.video)
                if action == "preparer":
                    heure = str(demande.get("heure", ""))
                    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", heure):
                        raise ActionImpossible("Heure invalide.")
                    # L'heure conseillée n'est pas recopiée : elle suivra la date en cas de report.
                    publication.heure = "" if heure == conseils.heure_conseillee(publication)[0] else heure
                    publication.musique = lire_musique(demande.get("musique"))
                    detail = " · ".join([heure, *([publication.musique["titre"]] if publication.musique else [])])
                else:  # la vidéo a déjà été cherchée dans la vidéothèque par web.py
                    v = demande.get("video")
                    publication.video = {"id": v["id"], "nom": v["nom"]} if v else None
                    detail = v["nom"] if v else "vidéo retirée"
                if (publication.heure, publication.musique, publication.video) == avant:
                    return publication  # rien n'a changé : une validation reste valable
                if publication.statut is Statut.VALIDEE:
                    publication.statut = Statut.MODIFIEE  # R2
                d.update(heure=publication.heure, musique=publication.musique, video=publication.video)

            elif action == "reporter":
                try:
                    nouvelle = date.fromisoformat(str(demande.get("date")))
                except ValueError as e:
                    raise ActionImpossible("Date de report invalide.") from e
                if nouvelle <= publication.jour:
                    raise ActionImpossible("La nouvelle date doit être après la date prévue.")
                if publication.limite and nouvelle > publication.limite:
                    raise ActionImpossible(
                        f"L'événement a lieu le {publication.limite:%d/%m} : choisissez une date avant.")
                if publication.jour_prevu is None:
                    publication.notes.append(f"Prévue initialement le {publication.jour.strftime('%d/%m')}")
                    publication.jour_prevu = publication.jour
                publication.jour = nouvelle
                publication.statut = Statut.REPORTEE
                d["report"] = nouvelle.isoformat()
                detail = nouvelle.strftime("%d/%m/%Y")

            elif action == "refuser":
                publication.statut = Statut.REFUSEE
                d["motif"] = str(demande.get("motif", "")).strip()[:300]
                detail = d["motif"]

            d["statut"] = publication.statut.value
            d.setdefault("historique", []).append(
                {"quand": datetime.now().isoformat(timespec="seconds"), "action": action, "detail": detail})
            self._ecrire(decisions)
        return publication

    def marquer(self, publication: Publication, statut: Statut, detail: str) -> None:
        """Utilisé par la publication : publiée ou en échec."""
        with self._verrou:
            decisions = self._lire()
            d = decisions.setdefault(identifiant(publication), {})
            d["statut"] = statut.value
            d.setdefault("historique", []).append(
                {"quand": datetime.now().isoformat(timespec="seconds"), "action": statut.value, "detail": detail})
            self._ecrire(decisions)
        publication.statut = statut
