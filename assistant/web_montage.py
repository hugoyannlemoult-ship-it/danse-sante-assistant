"""Pages et adresses du montage vidéo, ajoutées au serveur de `web.py`.

    GET    /montage                          la page
    GET    /api/montages                     liste des montages
    POST   /api/montages                     nouveau montage
    GET    /api/montages/ID                  état et avancement
    DELETE /api/montages/ID                  tout effacer
    POST   /api/montages/ID/videos?nom=…     déposer une vidéo (corps = le fichier)
    DELETE /api/montages/ID/videos/FICHIER   retirer une vidéo
    POST   /api/montages/ID/musique?nom=…    déposer la musique
    POST   /api/montages/ID/lancer           {reglages, ordre, autre}
    POST   /api/montages/ID/valider          {verifications}
    GET    /api/montages/ID/fichiers/NOM     film ou vignette (?telecharger=1)
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from . import musiques
from .atelier import Atelier, Introuvable
from .habillage import en_json, page
from .montage import ErreurMontage, ffmpeg_disponible

TAILLE_JSON_MAX = 64 * 1024


class RoutesMontage:
    """À combiner avec BaseHTTPRequestHandler, qui fournit la connexion."""

    atelier: Atelier | None = None

    def concerne_montage(self, chemin: str) -> bool:
        return self.atelier is not None and (chemin == "/montage" or chemin.startswith("/api/"))

    def do_POST(self):  # noqa: N802 (nom imposé par http.server)
        self.repondre_montage("POST")

    def do_DELETE(self):  # noqa: N802
        self.repondre_montage("DELETE")

    def _json(self, code: int, contenu) -> None:
        self._envoyer(code, "application/json", json.dumps(contenu, ensure_ascii=False))

    def _erreur(self, code: int, message: str) -> None:
        # Le corps de la requête n'a peut-être pas été lu : la connexion ne peut pas resservir.
        self.close_connection = True
        self._json(code, {"erreur": message})

    def _corps_json(self) -> dict:
        taille = int(self.headers.get("Content-Length") or 0)
        if taille > TAILLE_JSON_MAX:
            raise ErreurMontage("Demande trop longue.")
        contenu = json.loads(self.rfile.read(taille) or b"{}")
        if not isinstance(contenu, dict):
            raise ErreurMontage("Demande invalide.")
        return contenu

    def repondre_montage(self, methode: str) -> None:
        url = urlsplit(self.path)
        if not self.concerne_montage(url.path):
            return self._erreur(404, "Page introuvable")
        # Cet en-tête ne peut pas être ajouté par un autre site : une page piégée ouverte sur
        # le même Wi-Fi ne peut donc ni déposer ni effacer de vidéos.
        if methode != "GET" and self.headers.get("X-Assistant") != "1":
            return self._erreur(403, "Demande refusée.")
        try:
            self._aiguiller(methode, url.path, parse_qs(url.query))
        except Introuvable as e:
            self._erreur(404, str(e))
        except ErreurMontage as e:
            self._erreur(400, str(e))
        except (ValueError, TypeError, AttributeError):
            self._erreur(400, "Demande invalide.")
        except ConnectionError:
            self.close_connection = True  # l'appareil est parti : personne à qui répondre

    def _aiguiller(self, methode: str, chemin: str, parametres: dict[str, list[str]]) -> None:
        atelier = self.atelier
        if chemin == "/montage" and methode == "GET":
            donnees = en_json({"activites": self.activites_montage(), "ffmpeg": ffmpeg_disponible(),
                               "musiques": list(musiques.catalogue().values())})
            return self._envoyer(200, "text/html", page("montage.html", "/montage", DONNEES=donnees))
        if chemin == "/api/montages":
            return self._json(200, atelier.lister() if methode == "GET" else atelier.creer())

        trouve = re.fullmatch(r"/api/montages/([^/]+)(?:/([a-z]+)(?:/([^/]+))?)?", chemin)
        if not trouve:
            raise Introuvable("Page introuvable")
        identifiant, action, reste = trouve.groups()
        nom = parametres.get("nom", ["sans nom"])[0]
        taille = int(self.headers.get("Content-Length") or 0)

        match (methode, action, reste):
            case ("GET", None, None):
                self._json(200, atelier.lire(identifiant))
            case ("DELETE", None, None):
                atelier.supprimer(identifiant)
                self._json(200, {})
            case ("POST", "videos", None):
                self._json(200, atelier.ajouter_video(identifiant, nom, self.rfile, taille))
            case ("DELETE", "videos", str()):
                atelier.retirer_video(identifiant, reste)
                self._json(200, {})
            case ("POST", "musique", None):
                self._json(200, atelier.ajouter_musique(identifiant, nom, self.rfile, taille))
            case ("POST", "lancer", None):
                demande = self._corps_json()
                self._json(200, atelier.lancer(identifiant, demande.get("reglages", {}),
                                               demande.get("ordre", []), bool(demande.get("autre"))))
            case ("POST", "valider", None):
                self._json(200, atelier.valider(identifiant, self._corps_json().get("verifications", [])))
            case ("GET", "fichiers", str()):
                self._fichier(atelier.fichier(identifiant, unquote(reste)), "telecharger" in parametres)
            case _:
                raise Introuvable("Page introuvable")

    def _fichier(self, chemin: Path, telecharger: bool) -> None:
        """Envoie un fichier, en entier ou par morceaux : Safari (iPhone) refuse de lire une
        vidéo si le serveur ne sait pas répondre aux demandes partielles (en-tête Range)."""
        with chemin.open("rb") as f:
            taille = f.seek(0, 2)
            debut, fin, code = 0, taille - 1, 200
            plage = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
            if plage and any(plage.groups()):
                a, b = plage.groups()
                if a:
                    debut, fin = int(a), min(int(b), fin) if b else fin
                else:  # « bytes=-500 » : les 500 derniers octets
                    debut = max(0, taille - int(b))
                code = 206
                if debut > fin:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{taille}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
            self.send_response(code)
            self.send_header("Content-Type", {".mp4": "video/mp4", ".mp3": "audio/mpeg"}.get(chemin.suffix, "image/jpeg"))
            self.send_header("Content-Length", str(fin - debut + 1))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-store")
            if code == 206:
                self.send_header("Content-Range", f"bytes {debut}-{fin}/{taille}")
            if telecharger:
                self.send_header("Content-Disposition", 'attachment; filename="danse-sante.mp4"')
            self.end_headers()
            f.seek(debut)
            reste = fin - debut + 1
            while reste and (morceau := f.read(min(reste, 256 * 1024))):
                self.wfile.write(morceau)
                reste -= len(morceau)
