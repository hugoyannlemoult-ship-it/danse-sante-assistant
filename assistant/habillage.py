"""Ce que toutes les pages ont en commun : la feuille de style et le menu.

Chaque gabarit de `statique/` contient des repères `{{NOM}}`. `page()` remplace `{{COMMUN}}`
par `commun.css`, `{{MENU}}` par le menu, puis les repères propres à la page. Les styles sont
insérés dans la page, et non liés, pour que l'export du calendrier reste un fichier autonome.

Ajouter un écran au menu : une ligne dans `ENTREES`.
"""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

STATIQUE = Path(__file__).parent / "statique"

ENTREES = [  # (adresse, nom affiché)
    ("/", "Pubs"),
    ("/calendrier", "Calendrier"),
    ("/planning", "Agenda"),
    ("/montage", "Montage"),
]

# Appli installable : à mettre dans l'en-tête des pages servies par le serveur.
TETE_APPLI = """<link rel="manifest" href="/manifest.webmanifest">
<link rel="icon" href="/icone.svg">
<link rel="apple-touch-icon" href="/icone-192.png">
<meta name="theme-color" content="#14213d">
<script>if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js')</script>"""


def menu(actif: str) -> str:
    """Le menu du haut ; `actif` est l'adresse de l'entrée à marquer comme ouverte."""
    liens = "".join(_lien(adresse, nom, adresse == actif) for adresse, nom in ENTREES)
    return ('<nav class="menu" aria-label="Menu principal"><img src="/icone.svg" width="36" height="36" alt="">'
            f"{liens}</nav>")


def _lien(adresse: str, nom: str, ouvert: bool) -> str:
    marque = ' aria-current="page"' if ouvert else ""
    return f'<a href="{adresse}"{marque}>{escape(nom)}</a>'


def en_json(donnees) -> str:
    """Données pour une balise <script> : « </ » est échappé pour qu'aucun texte ne la ferme."""
    return json.dumps(donnees, ensure_ascii=False).replace("</", "<\\/")


def page(gabarit: str, menu_actif: str | None = None, **reperes: str) -> str:
    """Page complète à partir de `statique/<gabarit>`. Sans `menu_actif`, pas de menu."""
    html = (STATIQUE / gabarit).read_text(encoding="utf-8")
    html = html.replace("{{COMMUN}}", (STATIQUE / "commun.css").read_text(encoding="utf-8"))
    html = html.replace("{{OUTILS}}", (STATIQUE / "outils.js").read_text(encoding="utf-8"))
    html = html.replace("{{CHOIX_MUSIQUE}}", (STATIQUE / "choix-musique.js").read_text(encoding="utf-8"))
    html = html.replace("{{MENU}}", menu(menu_actif) if menu_actif else "")
    # Les données en dernier : un texte de Christelle contenant « {{…}} » reste tel quel.
    for nom, valeur in sorted(reperes.items(), key=lambda r: r[0] == "DONNEES"):
        html = html.replace("{{" + nom + "}}", valeur)
    return html
