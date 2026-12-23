"""Page et adresses du planning, ajoutées au serveur de `web.py`.

    GET  /planning                       la page
    GET  /api/planning                   agenda connecté, événements, annonces choisies
    POST /api/planning/connecter         {adresse}
    POST /api/planning/fichier           déposer un .ics (corps = le fichier)
    POST /api/planning/actualiser        relire l'agenda maintenant
    POST /api/planning/deconnecter       oublier l'agenda
    POST /api/planning/annoncer          {cle, activite, jour, reseaux, titre, lieu}
    POST /api/planning/retirer           {cle}
"""

from __future__ import annotations

from pathlib import Path

from .montage import ErreurMontage
from .planning import TAILLE_MAX, ErreurPlanning, Planning

PAGE = Path(__file__).parent / "statique" / "planning.html"


class RoutesPlanning:
    """À combiner avec RoutesMontage, qui fournit `_json`, `_erreur` et `_corps_json`."""

    planning: Planning | None = None

    def concerne_planning(self, chemin: str) -> bool:
        return self.planning is not None and (chemin == "/planning" or chemin.startswith("/api/planning"))

    def repondre_planning(self, methode: str, chemin: str) -> None:
        if methode == "GET" and chemin == "/planning":
            return self._envoyer(200, "text/html", PAGE.read_text(encoding="utf-8"))
        if methode == "POST" and self.headers.get("X-Assistant") != "1":
            return self._erreur(403, "Demande refusée.")
        action = chemin.removeprefix("/api/planning").removeprefix("/")
        planning = self.planning
        try:
            if methode == "GET" and action == "":
                planning.actualiser()
            elif methode == "POST" and action == "connecter":
                planning.connecter(str(self._corps_json().get("adresse", "")))
            elif methode == "POST" and action == "fichier":
                taille = int(self.headers.get("Content-Length") or 0)
                if not 0 < taille <= TAILLE_MAX:
                    return self._erreur(400, "Ce fichier est vide ou trop gros (5 Mo au plus).")
                planning.deposer(self.rfile.read(taille))
            elif methode == "POST" and action == "actualiser":
                planning.actualiser(force=True)
            elif methode == "POST" and action == "deconnecter":
                planning.deconnecter()
            elif methode == "POST" and action == "annoncer":
                _, activites, annee, mois = self.calcul_planning()
                planning.annoncer(self._corps_json(), activites, annee, mois)
            elif methode == "POST" and action == "retirer":
                planning.retirer(str(self._corps_json().get("cle", "")))
            else:
                return self._erreur(404, "Page introuvable")
            _, activites, annee, mois = self.calcul_planning()
            self._json(200, {**planning.pour_ecran(activites, annee, mois),
                             "activites": self.activites_planning(activites)})
        except (ErreurPlanning, ErreurMontage) as e:
            self._erreur(400, str(e))
        except ValueError:
            self._erreur(400, "Demande invalide.")
