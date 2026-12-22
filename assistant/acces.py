"""Mot de passe de l'appli : personne n'ouvre le calendrier ni le montage sans lui.

- Le mot de passe n'est jamais enregistré en clair : on garde une empreinte `scrypt`
  (bibliothèque standard) avec un sel aléatoire, dans `secrets/acces.json` (jamais versionné).
- Une connexion réussie crée une **session** : un jeton aléatoire envoyé dans un cookie
  `HttpOnly` (illisible par un script) et `SameSite=Strict` (jamais envoyé par un autre site).
- Après 5 essais ratés depuis la même adresse, il faut attendre une minute.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

LONGUEUR_MIN = 8
DUREE_SESSION = 30 * 24 * 3600  # 30 jours : Christelle ne se reconnecte pas à chaque fois
ESSAIS_MAX = 5
ATTENTE = 60
COOKIE = "ds_session"


class MotDePasseInvalide(ValueError):
    pass


def _empreinte(mot_de_passe: str, sel: bytes) -> bytes:
    return hashlib.scrypt(mot_de_passe.encode("utf-8"), salt=sel, n=2**14, r=8, p=1)


def definir_mot_de_passe(chemin: Path, mot_de_passe: str) -> None:
    if len(mot_de_passe) < LONGUEUR_MIN:
        raise MotDePasseInvalide(f"Le mot de passe doit faire au moins {LONGUEUR_MIN} caractères.")
    sel = os.urandom(16)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps({"sel": sel.hex(), "empreinte": _empreinte(mot_de_passe, sel).hex()}))
    chemin.chmod(0o600)  # lisible par son seul propriétaire


class Acces:
    def __init__(self, chemin: Path):
        donnees = json.loads(chemin.read_text())
        self._sel = bytes.fromhex(donnees["sel"])
        self._empreinte = bytes.fromhex(donnees["empreinte"])
        self._sessions: dict[str, float] = {}  # jeton -> fin de validité
        self._echecs: dict[str, list[float]] = {}  # adresse -> instants des essais ratés
        self._verrou = threading.Lock()

    def bloque(self, adresse: str) -> bool:
        with self._verrou:
            recents = [t for t in self._echecs.get(adresse, []) if time.time() - t < ATTENTE]
            self._echecs[adresse] = recents
            return len(recents) >= ESSAIS_MAX

    def connecter(self, adresse: str, mot_de_passe: str) -> str | None:
        """Renvoie un jeton de session si le mot de passe est bon, sinon None."""
        if self.bloque(adresse):
            return None
        # compare_digest prend le même temps que l'empreinte soit bonne ou non.
        if hmac.compare_digest(_empreinte(mot_de_passe, self._sel), self._empreinte):
            jeton = secrets.token_urlsafe(32)
            with self._verrou:
                self._sessions[jeton] = time.time() + DUREE_SESSION
            return jeton
        with self._verrou:
            self._echecs.setdefault(adresse, []).append(time.time())
        return None

    def valide(self, jeton: str | None) -> bool:
        if not jeton:
            return False
        with self._verrou:
            fin = self._sessions.get(jeton)
            if fin is None or fin < time.time():
                self._sessions.pop(jeton, None)
                return False
            return True

    def deconnecter(self, jeton: str | None) -> None:
        with self._verrou:
            self._sessions.pop(jeton or "", None)


def jeton_du_cookie(entete: str | None) -> str | None:
    for morceau in (entete or "").split(";"):
        nom, _, valeur = morceau.strip().partition("=")
        if nom == COOKIE:
            return valeur
    return None


PAGE_CONNEXION = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Connexion — Assistant Danse Santé</title>
<meta name="theme-color" content="#14213d">
<link rel="manifest" href="/manifest.webmanifest"><link rel="icon" href="/icone.svg">
<style>
:root{color-scheme:light dark}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;background:#14213d;color:#fff;
font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;padding:16px}
form{width:min(100%,360px);display:grid;gap:14px}
h1{margin:0 0 6px;font-size:34px;line-height:1.05}
p{margin:0;color:#c9d2e3}
input,button{font:inherit;min-height:48px;border-radius:12px;padding:0 14px;border:0}
input{background:#fff;color:#14171f}
button{background:#fca311;color:#14213d;font-weight:700;cursor:pointer}
:focus-visible{outline:3px solid #fca311;outline-offset:2px}
.erreur{background:#5c1a14;color:#ffd5cf;border-radius:10px;padding:8px 12px}
</style></head><body>
<form method="post" action="/connexion">
<img src="/icone.svg" width="56" height="56" alt="">
<h1>Assistant Danse Santé</h1>
<p>Entrez le mot de passe pour ouvrir l'appli.</p>
{{ERREUR}}
<input type="password" name="mot_de_passe" id="mdp" autocomplete="current-password"
 aria-label="Mot de passe" placeholder="Mot de passe" required autofocus>
<button>Se connecter</button>
</form></body></html>"""
