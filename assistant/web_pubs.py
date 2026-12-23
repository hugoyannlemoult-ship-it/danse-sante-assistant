"""Page d'accueil et adresses des pubs de l'année, ajoutées au serveur de `web.py`.

    GET  /                               le planning de l'année et les pubs en cours
    GET  /api/pubs                       les mêmes données
    GET  /api/pubs/CODE?video=&occasion= son, textes, jours et heures proposés
    POST /api/pubs/CODE/video            {video}
    POST /api/pubs/CODE/preparer         {video, musique, envois: [{reseau, jour, heure, texte}]}
    POST /api/passages/ID/valider        {verifications, maintenant}
    POST /api/passages/ID/modifier       {jour, heure, texte}
    POST /api/passages/ID/refuser        {}
    POST /api/passages/ID/fait           {} — publiée à la main

Après chaque POST, la réponse est l'état complet de la page.
"""

from __future__ import annotations

import re
from urllib.parse import parse_qs, urlsplit

from . import musiques
from .atelier import Introuvable
from .habillage import TETE_APPLI, en_json, page
from .montage import ErreurMontage, ffmpeg_disponible
from .pubs import Pubs
from .validation import VERIFICATIONS, ActionImpossible


class RoutesPubs:
    """À combiner avec RoutesMontage, qui fournit `_json`, `_erreur` et `_corps_json`."""

    pubs: Pubs | None = None

    def concerne_pubs(self, chemin: str) -> bool:
        return self.pubs is not None and (chemin == "/" or re.match(r"/api/(pubs|passages)(/|$)", chemin) is not None)

    def _etat_pubs(self, activites) -> dict:
        return {
            **self.pubs.pour_ecran(activites), "ffmpeg": ffmpeg_disponible(), "verifications": VERIFICATIONS,
            "musiques": {m["code"]: {"nom": m["nom"], "ambiance": m["ambiance"]} for m in musiques.catalogue().values()}}

    def repondre_pubs(self, methode: str, chemin: str) -> None:
        if methode == "POST" and self.headers.get("X-Assistant") != "1":
            return self._erreur(403, "Demande refusée.")
        try:
            activites = self.calcul_planning()[1]
            if methode == "GET" and chemin == "/":
                donnees = {**self._etat_pubs(activites), "connexion": self.protege}
                return self._envoyer(200, "text/html", page("pubs.html", "/", APPLI=TETE_APPLI, DONNEES=en_json(donnees)))
            _, _, genre, cle, action = [*chemin.split("/"), "", ""][:5]
            if methode == "GET" and genre == "pubs" and not cle:
                return self._json(200, self._etat_pubs(activites))
            if methode == "GET" and genre == "pubs" and not action:
                p = parse_qs(urlsplit(self.path).query)
                return self._json(200, self.pubs.proposer(cle, activites, p.get("video", [""])[0], p.get("occasion", [""])[0]))
            if methode == "POST" and genre == "pubs" and action == "video":
                self.pubs.choisir_video(cle, str(self._corps_json().get("video", "")), activites)
            elif methode == "POST" and genre == "pubs" and action == "preparer":
                self.pubs.preparer(cle, self._corps_json(), activites)
            elif methode == "POST" and genre == "passages" and action:
                self.pubs.agir(cle, action, self._corps_json(), activites)
            else:
                return self._erreur(404, "Page introuvable")
            self._json(200, self._etat_pubs(activites))
        except Introuvable as e:
            self._erreur(404, str(e))
        except (ActionImpossible, ErreurMontage) as e:
            self._erreur(400, str(e))
        except (ValueError, AttributeError, TypeError) as e:
            if methode == "GET":  # fichier de configuration à corriger
                return self._envoyer(500, "text/plain", f"Erreur de configuration : {e}")
            self._erreur(400, "Demande invalide.")
