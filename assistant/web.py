"""Interface web : l'assistant dans le navigateur, sur PC comme sur téléphone.

- `page_calendrier()` fabrique une page HTML autonome (styles et script inclus) à partir
  du calendrier. La même page sert au serveur et à l'export statique.
- `servir()` lance un petit serveur HTTP de la bibliothèque standard, prévu pour tourner
  sur le Raspberry Pi : on l'ouvre depuis n'importe quel appareil du réseau Wi-Fi.

Le montage vidéo a ses propres pages, dans `web_montage.py`.
Le calendrier permet de valider, modifier, reporter et refuser (F3, `validation.py`) et de
lancer la publication simulée (`publication.py`). Tout est derrière un mot de passe (`acces.py`).
"""

from __future__ import annotations

import json
import re
import socket
from urllib.parse import parse_qs
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import idees, musiques
from .export import MOIS, en_csv
from .atelier import Atelier
from .acces import COOKIE, DUREE_SESSION, PAGE_CONNEXION, Acces, jeton_du_cookie
from .generation import ErreurGeneration, Generateur
from .ia import IALocale
from .habillage import STATIQUE, en_json, page
from .modeles import Activite, Publication, Statut
from .publication import publier_le_jour
from .validation import ACTIONS, VERIFICATIONS, ActionImpossible, Registre, identifiant
from .planning import Planning
from .web_montage import RoutesMontage
from .web_planning import RoutesPlanning

COULEURS = {  # une couleur par activité, reprise partout dans l'interface
    "loisir": "#e4572e",
    "bien_etre": "#17a398",
    "sante": "#2f6fdf",
    "assise": "#d99a00",
}

ICONE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="14" fill="#14213d"/>
<circle cx="35" cy="15" r="6" fill="#fff"/>
<path d="M33 22l-9 14 10 4-4 16M33 22l10 8 9-3M24 36l-10 2" stroke="#fff" stroke-width="5"
 stroke-linecap="round" stroke-linejoin="round" fill="none"/>
</svg>"""

MANIFESTE = {
    "name": "Assistant Danse Santé",
    "short_name": "Danse Santé",
    "start_url": "/",
    "display": "standalone",
    "background_color": "#14213d",
    "theme_color": "#14213d",
    "lang": "fr",
    "icons": [
        {"src": "/icone-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "/icone-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "/icone-masquable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        {"src": "/icone.svg", "sizes": "any", "type": "image/svg+xml"},
    ],
}

FICHIERS_STATIQUES = {f"/{f.name}": f for f in STATIQUE.glob("*.png")}

# Service worker : rend l'appli installable et garde la dernière version du calendrier
# pour la consulter sans réseau. Stratégie « réseau d'abord » : on montre toujours la
# version à jour quand le Raspberry Pi répond, la copie sinon.
SERVICE_WORKER = """const CACHE = "danse-sante-v2";
self.addEventListener("install", e => e.waitUntil(
  caches.open(CACHE).then(c => c.addAll(["/", "/icone-192.png"])).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(
  caches.keys().then(noms => Promise.all(noms.filter(n => n !== CACHE).map(n => caches.delete(n))))
    .then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  // Les vidéos et l'avancement des montages ne sont jamais gardés en copie sur l'appareil.
  if (e.request.method !== "GET" || new URL(e.request.url).pathname.startsWith("/api/")) return;
  e.respondWith(fetch(e.request).then(r => {
    const copie = r.clone();
    if (r.ok) caches.open(CACHE).then(c => c.put(e.request, copie));
    return r;
  }).catch(() => caches.match(e.request)));
});
"""


def publication_json(p: Publication) -> dict:
    return {
        "id": identifiant(p),
        "jour": p.jour.isoformat(),
        "reseau": p.reseau.value,
        "activites": p.activite.split("+"),
        "sujet": p.sujet,
        "public": p.public,
        "objectif": p.objectif,
        "format": p.format,
        "evenement": p.evenement,
        "statut": p.statut.value,
        "titre": p.titre,
        "texte": p.texte,
        "alertes": p.alertes,
        "notes": p.notes,
        "actions": [a for a, permis in ACTIONS.items() if p.statut in permis],
    }


def _donnees(publications: list[Publication], activites: dict[str, Activite],
             mode: str = "demo", connexion: bool = False) -> dict:
    """Ce que le navigateur reçoit : des données brutes, mises en page par le script."""
    return {
        "mode": mode,  # « serveur » : les actions sont enregistrées ; « demo » : aperçu local
        "connexion": connexion,
        "verifications": VERIFICATIONS,
        "actions": {s.value: [a for a, permis in ACTIONS.items() if s in permis] for s in Statut},
        "activites": [
            {"code": a.code, "nom": a.nom, "couleur": COULEURS.get(a.code, "#666")}
            for a in activites.values()
        ],
        "publications": [publication_json(p) for p in publications],
    }


def page_calendrier(
    publications: list[Publication],
    activites: dict[str, Activite],
    annee: int,
    mois: int,
    application: bool = False,
    connexion: bool = False,
    decisions: bool = True,
) -> str:
    """Page HTML complète.

    `application=True` : servie par le serveur (installation sur téléphone, lien vers le
    montage, actions enregistrées si `decisions`). Sinon : aperçu autonome où les actions
    sont simulées dans le navigateur.
    """
    mode = "serveur" if application and decisions else ("lecture" if application else "demo")
    donnees = _donnees(publications, activites, mode, connexion)
    titre = f"{MOIS[mois - 1].capitalize()} {annee}"
    tete_appli = (
        '<link rel="manifest" href="/manifest.webmanifest">\n'
        '<link rel="icon" href="/icone.svg">\n'
        '<link rel="apple-touch-icon" href="/icone-192.png">\n'
        '<meta name="theme-color" content="#14213d">\n'
        "<script>if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js')</script>"
        if application
        else ""
    )
    return page("calendrier.html", "/" if application else None,
                TITRE=titre, APPLI=tete_appli, DONNEES=en_json(donnees))


def adresses_locales(port: int) -> list[str]:
    """Adresses à taper sur le téléphone (même Wi-Fi que le Raspberry Pi)."""
    adresses = {"127.0.0.1"}
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 80))  # adresse de documentation : aucun paquet n'est envoyé
            adresses.add(s.getsockname()[0])
    except OSError:
        pass
    return [f"http://{a}:{port}/" for a in sorted(adresses)]


PUBLICS = {"/connexion", "/manifest.webmanifest", "/icone.svg", "/sw.js"}  # sans mot de passe
TAILLE_FORMULAIRE_MAX = 4096


def fabrique_gestionnaire(
    calculer: Callable[[], tuple[list[Publication], dict[str, Activite], int, int]],
    atelier: Atelier | None = None,
    registre: Registre | None = None,
    acces: Acces | None = None,
    diffuseur=None,
    generateur: Generateur | None = None,
    ia: IALocale | None = None,
    planning: Planning | None = None,
):
    """Crée la classe qui répond aux requêtes. `calculer` relit les fichiers à chaque visite,
    pour qu'une modification des priorités apparaisse sans redémarrer le serveur.
    Sans `atelier`, les pages de montage répondent « introuvable » ; sans `registre`, le
    calendrier est en lecture seule ; sans `acces`, aucun mot de passe n'est demandé
    (réservé aux tests et à un usage sur l'ordinateur lui-même)."""

    def calendrier():
        publications, activites, annee, mois = calculer()
        if registre is not None:
            registre.appliquer(publications)
        return publications, activites, annee, mois

    class Gestionnaire(RoutesPlanning, RoutesMontage, BaseHTTPRequestHandler):
        def activites_montage(self) -> list[dict]:
            return [{"code": a.code, "nom": a.nom, "couleur": COULEURS.get(a.code, "#666666"),
                     "action": a.action, "angles": [x.sujet for x in a.angles]} for a in calculer()[1].values()]

        def calcul_planning(self):
            return calculer()

        def activites_planning(self, activites: dict[str, Activite]) -> list[dict]:
            return [{"code": a.code, "nom": a.nom, "couleur": COULEURS.get(a.code, "#666"),
                     "reseaux": [r.value for r in a.reseaux]} for a in activites.values()]

        def _envoyer(self, code: int, type_mime: str, corps: str | bytes, entetes: dict | None = None):
            if isinstance(corps, str):
                octets, type_mime = corps.encode("utf-8"), f"{type_mime}; charset=utf-8"
            else:
                octets = corps
            self.send_response(code)
            self.send_header("Content-Type", type_mime)
            self.send_header("Content-Length", str(len(octets)))
            self.send_header("Cache-Control", "no-store")
            for cle, valeur in (entetes or {}).items():
                self.send_header(cle, valeur)
            self.end_headers()
            self.wfile.write(octets)

        # --- Mot de passe ------------------------------------------------------------
        def _connecte(self) -> bool:
            return acces is None or acces.valide(jeton_du_cookie(self.headers.get("Cookie")))

        def _barriere(self, chemin: str) -> bool:
            """True si la requête peut continuer ; sinon la réponse est déjà envoyée."""
            if chemin in PUBLICS or chemin in FICHIERS_STATIQUES or self._connecte():
                return True
            self.close_connection = True  # le corps éventuel n'est pas lu
            if chemin.startswith("/api/"):
                self._envoyer(401, "application/json", json.dumps({"erreur": "Connexion nécessaire."}))
            else:
                self._envoyer(303, "text/plain", "", {"Location": "/connexion"})
            return False

        def _cookie(self, valeur: str, duree: int) -> str:
            securise = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
            return f"{COOKIE}={valeur}; Max-Age={duree}; Path=/; HttpOnly; SameSite=Strict{securise}"

        def _connexion(self) -> None:
            taille = int(self.headers.get("Content-Length") or 0)
            if taille > TAILLE_FORMULAIRE_MAX:
                self.close_connection = True
                return self._envoyer(413, "text/plain", "Demande trop longue")
            champs = parse_qs(self.rfile.read(taille).decode("utf-8", "replace"))
            adresse = self.client_address[0]
            jeton = acces.connecter(adresse, champs.get("mot_de_passe", [""])[0])
            if jeton:
                return self._envoyer(303, "text/plain", "", {"Location": "/", "Set-Cookie": self._cookie(jeton, DUREE_SESSION)})
            message = ("Trop d'essais : attendez une minute." if acces.bloque(adresse)
                       else "Mot de passe incorrect.")
            self._envoyer(401, "text/html", PAGE_CONNEXION.replace("{{ERREUR}}", f'<p class="erreur">{message}</p>'))

        # --- Créer une pub : monter ou générer --------------------------------------------
        def _page_creer(self) -> None:
            activites = calculer()[1]
            styles = generateur.liste_styles() if generateur else {}
            donnees = {
                "montage": atelier is not None,
                "generation": generateur is not None,
                "manques": generateur.manques() if generateur else [],
                # code → nom (lu par la page actuelle) ; détails : description, durée, aperçu
                "styles": {c: s["nom"] for c, s in styles.items()},
                "styles_details": styles,
                "musiques": list(generateur.liste_musiques().values()) if generateur else [],
                "ia": ia is not None and ia.prete(),
                "verifications": VERIFICATIONS,
                "activites": [{"code": a.code, "nom": a.nom, "couleur": COULEURS.get(a.code, "#666"),
                               "accroche": list(a.pub_accroche), "message": list(a.pub_message)}
                              for a in activites.values()],
            }
            self._envoyer(200, "text/html", page("creer.html", "/creer", DONNEES=en_json(donnees)))

        def _apercu_style(self, code: str) -> None:
            """Image d'exemple d'un style, pour la galerie de « Créer une pub »."""
            image = generateur.styles / "apercus" / f"{code}.jpg" if generateur else None
            if image is None or not image.is_file():
                return self._envoyer(404, "text/plain", "Pas d'aperçu pour ce style")
            self._envoyer(200, "image/jpeg", image.read_bytes())

        def _ecoute(self, code: str) -> None:
            """Extrait d'une musique du projet, à écouter avant de la choisir."""
            try:
                self._fichier(musiques.ecoute(code), False)
            except KeyError as e:
                self._envoyer(404, "text/plain", e.args[0])

        def _generations(self, methode: str, chemin: str) -> None:
            if generateur is None:
                return self._erreur(404, "Génération indisponible.")
            if methode == "POST" and self.headers.get("X-Assistant") != "1":
                return self._erreur(403, "Demande refusée.")
            trouve = re.fullmatch(r"/api/generations(?:/([0-9a-f]{16})(?:/([a-z]+))?)?", chemin)
            if not trouve:
                return self._erreur(404, "Page introuvable")
            ident, action = trouve.groups()
            try:
                if methode == "GET" and ident is None:
                    return self._json(200, generateur.lister())
                if methode == "GET" and action is None:
                    return self._json(200, generateur.lire(ident))
                if methode == "GET" and action == "video":
                    return self._fichier(generateur.video(ident), "telecharger" in self.path)
                if methode == "POST" and ident is None:
                    return self._json(200, generateur.demander(self._corps_json()))
                if methode == "POST" and action in ("valider", "refuser"):
                    return self._json(200, generateur.decider(ident, action, self._corps_json()))
                return self._erreur(404, "Page introuvable")
            except KeyError as e:
                self._erreur(404, e.args[0] if e.args else "Introuvable.")
            except ErreurGeneration as e:
                self._erreur(400, str(e))
            except ValueError:
                self._erreur(400, "Demande invalide.")
            except Exception as e:  # demande trop longue (ErreurMontage)
                self._erreur(400, str(e))

        def _idees(self) -> None:
            """Trois idées de pub différentes ; avec l'IA locale, la réponse peut prendre une minute."""
            if generateur is None:
                return self._erreur(404, "Génération indisponible.")
            if self.headers.get("X-Assistant") != "1":
                return self._erreur(403, "Demande refusée.")
            try:
                corps = self._corps_json()
                activite = calculer()[1].get(str(corps.get("activite")))
                if activite is None:
                    return self._erreur(400, "Choisissez une activité.")
                vues = corps.get("vues") if isinstance(corps.get("vues"), list) else []
                vues = [v[:80] for v in vues[:9] if isinstance(v, str)]
                self._json(200, idees.proposer(generateur, ia, activite, str(corps.get("style")), vues))
            except ErreurGeneration as e:
                self._erreur(400, str(e))
            except ValueError:
                self._erreur(400, "Demande invalide.")

        # --- Requêtes ----------------------------------------------------------------
        def do_GET(self):  # noqa: N802 (nom imposé par http.server)
            chemin = self.path.split("?", 1)[0]
            if not self._barriere(chemin):
                return
            if chemin == "/connexion":
                if acces is None or self._connecte():
                    return self._envoyer(303, "text/plain", "", {"Location": "/"})
                return self._envoyer(200, "text/html", PAGE_CONNEXION.replace("{{ERREUR}}", ""))
            if chemin == "/creer":
                return self._page_creer()
            if apercu := re.fullmatch(r"/apercus/([a-z0-9_-]+)\.jpg", chemin):
                return self._apercu_style(apercu[1])
            if morceau := re.fullmatch(r"/musiques/([a-z0-9-]+)\.mp3", chemin):
                return self._ecoute(morceau[1])
            if chemin.startswith("/api/generations"):
                return self._generations("GET", chemin)
            if chemin == "/api/publications":
                return self._envoyer(200, "application/json",
                                     json.dumps([publication_json(p) for p in calendrier()[0]], ensure_ascii=False))
            if self.concerne_planning(chemin):
                return self.repondre_planning("GET", chemin)
            if self.concerne_montage(chemin):
                return self.repondre_montage("GET")
            if chemin == "/manifest.webmanifest":
                return self._envoyer(200, "application/manifest+json", json.dumps(MANIFESTE))
            if chemin == "/icone.svg":
                return self._envoyer(200, "image/svg+xml", ICONE)
            if chemin == "/sw.js":
                return self._envoyer(200, "text/javascript", SERVICE_WORKER)
            if chemin in FICHIERS_STATIQUES:
                return self._envoyer(200, "image/png", FICHIERS_STATIQUES[chemin].read_bytes())
            if chemin not in ("/", "/calendrier.csv"):
                return self._envoyer(404, "text/plain", "Page introuvable")
            try:
                publications, activites, annee, mois = calendrier()
            except ValueError as e:  # fichier de configuration à corriger
                return self._envoyer(500, "text/plain", f"Erreur de configuration : {e}")
            if chemin == "/calendrier.csv":
                nom = f"calendrier-{annee}-{mois:02d}.csv"
                return self._envoyer(200, "text/csv", en_csv(publications),
                                     {"Content-Disposition": f'attachment; filename="{nom}"'})
            return self._envoyer(200, "text/html", page_calendrier(
                publications, activites, annee, mois, application=True, connexion=acces is not None,
                decisions=registre is not None))

        def do_POST(self):  # noqa: N802
            chemin = self.path.split("?", 1)[0]
            if chemin == "/connexion" and acces is not None:
                return self._connexion()
            if not self._barriere(chemin):
                return
            if chemin == "/deconnexion":
                if acces is not None:
                    acces.deconnecter(jeton_du_cookie(self.headers.get("Cookie")))
                return self._envoyer(303, "text/plain", "", {"Location": "/connexion", "Set-Cookie": self._cookie("", 0)})
            if chemin == "/api/idees":
                return self._idees()
            if chemin.startswith("/api/generations"):
                return self._generations("POST", chemin)
            if self.concerne_planning(chemin):
                return self.repondre_planning("POST", chemin)
            if registre is not None and (chemin == "/api/publier" or chemin.startswith("/api/publications/")):
                return self._decision(chemin)
            return self.repondre_montage("POST")

        def do_DELETE(self):  # noqa: N802
            if self._barriere(self.path.split("?", 1)[0]):
                self.repondre_montage("DELETE")

        def _decision(self, chemin: str) -> None:
            # Même protection que le montage : un autre site ne peut pas ajouter cet en-tête.
            if self.headers.get("X-Assistant") != "1":
                return self._erreur(403, "Demande refusée.")
            try:
                corps = self._corps_json()
            except ValueError:
                return self._erreur(400, "Demande invalide.")
            except Exception as e:  # ErreurMontage : demande trop longue ou mal formée
                return self._erreur(400, str(e))
            if chemin == "/api/publier" and planning is not None:
                planning.actualiser()  # un cours annulé entre-temps ne doit pas être annoncé
            publications = calendrier()[0]
            if chemin == "/api/publier":
                r = publier_le_jour(publications, registre, diffuseur)
                return self._json(200, {"publiees": len(r.publiees), "echecs": len(r.echecs),
                                        "detail_echecs": r.echecs, "en_attente": r.en_attente,
                                        "publications": [publication_json(p) for p in calendrier()[0]]})
            trouve = re.fullmatch(r"/api/publications/([0-9a-z-]+)/([a-z]+)", chemin)
            cible = next((p for p in publications if trouve and identifiant(p) == trouve.group(1)), None)
            if cible is None:
                return self._erreur(404, "Publication introuvable.")
            try:
                registre.decider(cible, trouve.group(2), corps)
            except ActionImpossible as e:
                return self._erreur(400, str(e))
            self._json(200, {"publication": publication_json(cible)})

        def log_message(self, format, *args):  # noqa: A002
            pass  # pas de journal à chaque requête : la carte SD du Pi s'use moins

    Gestionnaire.atelier = atelier
    Gestionnaire.planning = planning
    return Gestionnaire


def servir(calculer, hote: str = "0.0.0.0", port: int = 8000, atelier: Atelier | None = None,
           registre: Registre | None = None, acces: Acces | None = None, diffuseur=None,
           generateur: Generateur | None = None, ia: IALocale | None = None,
           planning: Planning | None = None) -> None:
    gestionnaire = fabrique_gestionnaire(calculer, atelier, registre, acces, diffuseur, generateur, ia, planning)
    serveur = ThreadingHTTPServer((hote, port), gestionnaire)
    print("Assistant Danse Santé disponible :")
    for url in adresses_locales(port):
        print(f"  {url}")
    if acces is None:
        print("Sans mot de passe : accessible depuis cet ordinateur seulement.")
    print("Ctrl+C pour arrêter.")
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        serveur.server_close()
