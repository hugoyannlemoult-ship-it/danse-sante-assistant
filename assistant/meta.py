"""Publier un reel sur la Page Facebook et le compte Instagram de Danse Santé (API de Meta).

La vidéo part directement de l'ordinateur : aucun hébergement en ligne n'est nécessaire.

- Facebook : ouvrir l'envoi, envoyer le fichier, publier (Reels Publishing API).
- Instagram : créer le contenu, envoyer le fichier, attendre qu'il soit prêt, publier.

Ce module ne sert que si `secrets/reseaux.toml` contient les accès **et** `envoi_reel = true`
(voir `choisir_diffuseur`). Il a été écrit d'après la documentation de Meta du 23/12/2026 et essayé
contre un faux serveur, pas encore contre les vrais comptes.
"""

from __future__ import annotations

import json
import os
import re
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from .modeles import Publication, Reseau
from .publication import EchecEnvoi, controler_envoi, noter
from .videotheque import Videotheque

VERSION = "v27.0"  # parue le 4 novembre 2026
GRAPH = "https://graph.facebook.com"
DEPOT = "https://rupload.facebook.com"
DROITS = ("pages_show_list", "pages_read_engagement", "pages_manage_posts", "instagram_basic", "instagram_content_publish")
VERIFIER = "Regardez sur la page si la pub y est avant de recommencer."


class ErreurMeta(EchecEnvoi):
    """Meta a refusé, ou n'a pas répondu ; le message est à afficher tel quel."""


class Meta:
    """Appels à l'API. `graph` et `depot` changent seulement dans les tests."""

    def __init__(self, jeton: str = "", graph: str = GRAPH, depot: str = DEPOT, attente: float = 10, patience: float = 300):
        self.jeton, self.graph, self.depot = jeton, graph, depot
        self.attente, self.patience = attente, patience

    def appeler(self, methode: str, chemin: str, **parametres) -> dict:
        if self.jeton:
            parametres["access_token"] = self.jeton
        champs = urllib.parse.urlencode(parametres)
        url = f"{self.graph}/{VERSION}/{chemin}"
        if methode == "GET":
            return self._ouvrir(urllib.request.Request(f"{url}?{champs}"))
        return self._ouvrir(urllib.request.Request(url, data=champs.encode(), method=methode))

    def televerser(self, url: str, video: Path) -> None:
        # Le jeton part avec le fichier : jamais ailleurs que chez Meta.
        if not url.startswith(self.depot + "/"):
            raise ErreurMeta("Adresse d'envoi inattendue : envoi annulé.")
        with video.open("rb") as f:
            taille = str(video.stat().st_size)
            r = self._ouvrir(urllib.request.Request(url, data=f, method="POST", headers={
                "Authorization": f"OAuth {self.jeton}", "offset": "0", "file_size": taille,
                "Content-Length": taille, "Content-Type": "application/octet-stream"}), delai=900)
        if not r.get("success"):
            raise ErreurMeta("La vidéo n'a pas été reçue en entier : recommencez.")

    def attendre(self, chemin: str, champs: str, etat) -> dict:
        """Interroge Meta jusqu'à ce que `etat(réponse)` soit vrai, ou jusqu'au bout de la patience."""
        fin = time.monotonic() + self.patience
        while True:
            r = self.appeler("GET", chemin, fields=champs)
            if etat(r) or time.monotonic() > fin:
                return r
            time.sleep(self.attente)

    def _ouvrir(self, requete: urllib.request.Request, delai: float = 60) -> dict:
        try:
            with urllib.request.urlopen(requete, timeout=delai) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            raise ErreurMeta(self._expliquer(e)) from None
        except (OSError, ValueError):  # coupure, délai dépassé, réponse illisible
            raise ErreurMeta("Meta ne répond pas. Vérifiez la connexion Internet.") from None

    def _expliquer(self, e: urllib.error.HTTPError) -> str:
        try:
            contenu = json.loads(e.read())
            erreur = contenu.get("error") or contenu.get("debug_info") or {}
            code, message = erreur.get("code"), str(erreur.get("error_user_msg") or erreur.get("message") or "")
        except (OSError, ValueError, AttributeError):
            code, message = None, ""
        if self.jeton:
            message = message.replace(self.jeton, "…")
        if code == 190:
            return "L'accès à Facebook n'est plus valable : relancez « relier-reseaux »."
        if code in (10, 200):
            return f"Il manque une autorisation dans l'application Meta : {message}"
        return f"Meta a refusé : {message or f'erreur {e.code}'}"


class DiffuseurMeta:
    """Même rôle que `DiffuseurSimulation`, mais la pub part vraiment."""

    nom = "réel"

    def __init__(self, acces: dict, journal: Path, videos: Videotheque, meta: Meta | None = None):
        self.page = acces["facebook"]["page_id"]
        self.instagram = acces.get("instagram", {}).get("compte_id", "")
        self.meta = meta or Meta(acces["facebook"]["jeton_page"])
        self.journal, self.videos = journal, videos

    def envoyer(self, p: Publication) -> str:
        controler_envoi(p, self.videos)
        if p.reseau is Reseau.YOUTUBE:
            raise EchecEnvoi("L'envoi vers YouTube n'est pas encore prêt : publiez cette vidéo à la main.")
        if not p.video:
            raise EchecEnvoi("Ajoutez une vidéo : l'appli ne publie que des vidéos.")
        if p.musique and p.musique["type"] == "reseau":
            raise EchecEnvoi(f"« {p.musique['titre']} » s'ajoute dans l'appli du réseau : publiez cette vidéo à la main.")
        video = self.videos.chemin(p.video["id"])
        detail = self._facebook(p, video) if p.reseau is Reseau.FACEBOOK else self._instagram(p, video)
        noter(self.journal, p, self.nom)
        return detail

    def _facebook(self, p: Publication, video: Path) -> str:
        ouverture = self.meta.appeler("POST", f"{self.page}/video_reels", upload_phase="start")
        numero = ouverture["video_id"]
        self.meta.televerser(ouverture["upload_url"], video)
        self._derniere_etape(f"{self.page}/video_reels", video_id=numero, upload_phase="finish",
                             video_state="PUBLISHED", description=p.texte)

        def fini(r: dict) -> bool:
            s = r.get("status", {})
            return _en_erreur(s) or s.get("publishing_phase", {}).get("status") == "complete"

        s = self._suivre(numero, "status", fini).get("status", {})
        if _en_erreur(s):
            raise EchecEnvoi(f"Facebook n'a pas pu traiter la vidéo. {_raison(s)}".strip())
        if s.get("publishing_phase", {}).get("status") != "complete":
            return "Envoyée à Facebook, qui la prépare encore. Elle apparaîtra bientôt sur la Page."
        return "En ligne sur la Page Facebook"

    def _instagram(self, p: Publication, video: Path) -> str:
        if not self.instagram:
            raise EchecEnvoi("Aucun compte Instagram professionnel n'est relié à la Page Facebook.")
        contenu = self.meta.appeler("POST", f"{self.instagram}/media", media_type="REELS", upload_type="resumable",
                                    caption=p.texte, share_to_feed="true")
        numero = contenu["id"]
        self.meta.televerser(contenu.get("uri") or f"{self.meta.depot}/ig-api-upload/{VERSION}/{numero}", video)
        etat = self.meta.attendre(numero, "status_code", lambda r: r.get("status_code") != "IN_PROGRESS").get("status_code")
        if etat != "FINISHED":
            raise EchecEnvoi("Instagram met trop de temps à préparer la vidéo : recommencez plus tard." if etat == "IN_PROGRESS"
                             else "Instagram n'a pas pu traiter la vidéo.")
        self._derniere_etape(f"{self.instagram}/media_publish", creation_id=numero)
        return "En ligne sur Instagram"

    def _derniere_etape(self, chemin: str, **parametres) -> None:
        """Après celle-ci, la pub est publique : si la réponse se perd, on ne sait pas si elle l'est."""
        try:
            self.meta.appeler("POST", chemin, **parametres)
        except ErreurMeta as e:
            raise EchecEnvoi(f"{e} {VERIFIER}") from e

    def _suivre(self, numero: str, champs: str, fini) -> dict:
        try:
            return self.meta.attendre(numero, champs, fini)
        except ErreurMeta:
            return {}  # déjà publiée : ne pas l'annoncer en échec, elle serait renvoyée


def _en_erreur(statut: dict) -> bool:
    return statut.get("video_status") == "error" or any(
        isinstance(v, dict) and v.get("status") == "error" for v in statut.values())


def _raison(statut: dict) -> str:
    erreurs = [e.get("message", "") for v in statut.values() if isinstance(v, dict)
               for e in [*v.get("errors", []), *([v["error"]] if isinstance(v.get("error"), dict) else [])]]
    return " ".join(e for e in erreurs if e)


# --- Relier les comptes, une fois --------------------------------------------------------------------

def echanger(app_id: str, secret: str, jeton_court: str, meta: Meta | None = None) -> list[dict]:
    """Jeton provisoire -> Pages gérées par la personne, avec leur jeton durable et leur compte Instagram."""
    meta = meta or Meta()
    long = meta.appeler("GET", "oauth/access_token", grant_type="fb_exchange_token", client_id=app_id,
                        client_secret=secret, fb_exchange_token=jeton_court)["access_token"]
    pages = meta.appeler("GET", "me/accounts", access_token=long, limit=100,
                         fields="id,name,access_token,instagram_business_account{id,username}").get("data", [])
    return [{"page_id": p["id"], "nom": p["name"], "jeton_page": p["access_token"],
             "compte_id": p.get("instagram_business_account", {}).get("id", ""),
             "instagram": p.get("instagram_business_account", {}).get("username", "")} for p in pages]


def ecrire_acces(chemin: Path, page: dict, envoi_reel: bool) -> None:
    """`secrets/reseaux.toml`, lisible par son propriétaire seulement."""
    for valeur in (page["page_id"], page["jeton_page"], page["compte_id"]):
        if not re.fullmatch(r"[\w.|-]*", valeur):
            raise ErreurMeta("Réponse inattendue de Meta : rien n'a été enregistré.")
    contenu = (f"# Créé par « python -m assistant relier-reseaux ». Ne transmettez ce fichier à personne.\n"
               f"envoi_reel = {str(envoi_reel).lower()}  # true : les pubs validées partent vraiment\n\n"
               f'[facebook]\npage_id = "{page["page_id"]}"\njeton_page = "{page["jeton_page"]}"\n\n'
               f'[instagram]\ncompte_id = "{page["compte_id"]}"\n')
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(".tmp")
    temporaire.touch(mode=0o600)
    temporaire.write_text(contenu, encoding="utf-8")
    os.replace(temporaire, chemin)


def lire_acces(chemin: Path) -> dict:
    """Les accès, ou {} s'ils manquent, sont incomplets ou si l'envoi réel n'est pas activé."""
    try:
        acces = tomllib.loads(chemin.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as e:
        print(f"{chemin.name} illisible, l'appli reste en simulation : {type(e).__name__}")
        return {}
    complet = acces.get("facebook", {}).get("page_id") and acces["facebook"].get("jeton_page")
    return acces if acces.get("envoi_reel") is True and complet else {}
