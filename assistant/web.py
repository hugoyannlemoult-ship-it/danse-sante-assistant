"""Interface web : l'assistant dans le navigateur, sur PC comme sur téléphone.

- `page_calendrier()` fabrique une page HTML autonome (styles et script inclus) à partir
  du calendrier. La même page sert au serveur et à l'export statique.
- `servir()` lance un petit serveur HTTP de la bibliothèque standard, prévu pour tourner
  sur le Raspberry Pi : on l'ouvre depuis n'importe quel appareil du réseau Wi-Fi.

Le montage vidéo a ses propres pages, dans `web_montage.py`.
Le calendrier est en lecture seule ; les boutons valider, modifier, reporter
et refuser arrivent avec la brique de validation (F3).
"""

from __future__ import annotations

import json
import socket
from pathlib import Path
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .export import MOIS, en_csv
from .atelier import Atelier
from .modeles import Activite, Publication
from .web_montage import RoutesMontage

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

STATIQUE = Path(__file__).parent / "statique"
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


def _donnees(publications: list[Publication], activites: dict[str, Activite]) -> dict:
    """Ce que le navigateur reçoit : des données brutes, mises en page par le script."""
    return {
        "activites": [
            {"code": a.code, "nom": a.nom, "couleur": COULEURS.get(a.code, "#666")}
            for a in activites.values()
        ],
        "publications": [
            {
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
            }
            for p in publications
        ],
    }


def page_calendrier(
    publications: list[Publication],
    activites: dict[str, Activite],
    annee: int,
    mois: int,
    application: bool = False,
) -> str:
    """Page HTML complète. `application=True` ajoute le manifeste (installation sur téléphone)."""
    # « </ » est échappé pour qu'aucun texte ne puisse fermer la balise <script>.
    donnees = json.dumps(_donnees(publications, activites), ensure_ascii=False).replace("</", "<\\/")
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
    lien_montage = '<a class="lien" href="/montage">Monter une vidéo</a>' if application else ""
    return GABARIT.replace("{{TITRE}}", titre).replace("{{MONTAGE}}", lien_montage).replace("{{APPLI}}", tete_appli).replace("{{DONNEES}}", donnees)


GABARIT = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Assistant Danse Santé — {{TITRE}}</title>
<meta name="claude:search" content="Calendrier mensuel de publications sur les réseaux sociaux proposé par un assistant de communication pour une école de danse. On filtre par réseau et par activité, chaque publication affiche son sujet, son objectif, son public et son format. Liste de cartes par semaine, en-tête bleu nuit, couleurs par activité.">
{{APPLI}}
<style>
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0f1522);--ink:light-dark(#14171f,#e9edf5);--doux:light-dark(#5b6272,#9aa3b5);--ligne:light-dark(#e3e6ec,#263048);--carte:light-dark(#f6f7f9,#161e2f);--nuit:#14213d;--vif:#fca311}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-x:clip}
header{background:var(--nuit);color:#fff;padding:20px 16px 18px}
.large{max-width:1240px;margin:0 auto}
header p{margin:0;color:#c9d2e3;font-size:14px}
h1{margin:4px 0 14px;font-size:clamp(30px,6vw,46px);line-height:1.05;font-weight:800}
h1 b{color:var(--vif);font-weight:800}
#barres{display:grid;gap:6px;max-width:560px}
.barre{display:grid;grid-template-columns:7.5em 1fr 2em;align-items:center;gap:10px;font-size:14px}
.barre i{display:block;height:12px;border-radius:6px}
.barre span:last-child{text-align:right;font-weight:700}
.lien{display:inline-flex;align-items:center;min-height:44px;margin-top:16px;padding:0 18px;border-radius:22px;background:var(--vif);color:var(--nuit);font-weight:700;text-decoration:none}
.lien:focus-visible{outline:3px solid #fff;outline-offset:2px}
nav{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--ligne);padding:10px 16px}
.filtres{display:flex;gap:8px;overflow-x:auto;padding-bottom:2px}
.filtres+.filtres{margin-top:8px}
button{font:inherit;font-size:15px;min-height:40px;padding:0 14px;border-radius:20px;border:1px solid var(--ligne);background:var(--carte);color:var(--ink);cursor:pointer;flex:none;display:flex;align-items:center;gap:7px}
button[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
button:focus-visible{outline:3px solid var(--vif);outline-offset:2px}
.pt{width:10px;height:10px;border-radius:50%;display:inline-block;flex:none}
main{padding:8px 16px 40px}
h2{font-size:15px;color:var(--doux);font-weight:600;margin:22px 0 10px}
.grille{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,290px),1fr));gap:12px}
article{background:var(--carte);border:1px solid var(--ligne);border-radius:14px;padding:14px;display:flex;flex-direction:column;gap:8px}
article.ev{border:2px solid var(--vif)}
.haut{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:14px}
.jour{font-weight:700}
.res{font-size:13px;font-weight:700;padding:2px 9px;border-radius:10px;color:#fff}
.facebook{background:#1b5fd1}.instagram{background:#c13584}.youtube{background:#d11a1a}
h3{margin:0;font-size:17px;line-height:1.3}
.act{display:flex;flex-wrap:wrap;gap:6px 12px;font-size:14px}
.act span{display:flex;align-items:center;gap:6px}
dl{margin:0;font-size:14px;display:grid;gap:4px}
dt{color:var(--doux);font-size:13px}dd{margin:0}
.bas{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:13px;color:var(--doux);margin-top:auto;padding-top:6px;border-top:1px solid var(--ligne)}
.statut{font-weight:700;color:light-dark(#9a5b00,var(--vif))}
.texte{white-space:pre-wrap;background:var(--bg);border:1px solid var(--ligne);border-radius:10px;padding:10px 12px;font-size:15px;margin:0}
.titre-yt{font-weight:700;font-size:15px}
.alerte{background:light-dark(#fdecea,#3a1714);color:light-dark(#8a1c12,#ffb4a8);border-radius:8px;padding:6px 10px;font-size:14px}
.copier{min-height:44px;align-self:flex-start;font-size:14px}
details summary{cursor:pointer;color:var(--doux);font-size:14px;min-height:28px}
#vide{color:var(--doux);padding:30px 0;text-align:center}
footer{color:var(--doux);font-size:13px;padding:0 16px 30px}
@media(prefers-reduced-motion:no-preference){button{transition:background .15s}}
</style>
</head>
<body>
<header><div class="large">
<p>Assistant Danse Santé · calendrier proposé</p>
<h1>{{TITRE}} : <b id="total"></b> publications à valider</h1>
<div id="barres"></div>
{{MONTAGE}}
</div></header>
<nav><div class="large">
<div class="filtres" id="f-reseau" role="group" aria-label="Réseau"></div>
<div class="filtres" id="f-activite" role="group" aria-label="Activité"></div>
</div></nav>
<main class="large" id="liste"></main>
<footer class="large">Proposition de l'assistant : rien n'est publié sans l'accord de Christelle.
Avant chaque publication, vérifier les informations, les autorisations d'image et les droits musicaux.
Les boutons valider, modifier, reporter et refuser arrivent avec la prochaine étape.</footer>
<script id="donnees" type="application/json">{{DONNEES}}</script>
<script>
{
const D = JSON.parse(document.getElementById("donnees").textContent);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const act = Object.fromEntries(D.activites.map(a => [a.code, a]));
const RES = {facebook: "Facebook", instagram: "Instagram", youtube: "YouTube"};
const JOURS = ["dim.", "lun.", "mar.", "mer.", "jeu.", "ven.", "sam."];
const STATUTS = {proposee: "À valider", validee: "Validée", modifiee: "Modifiée, à revalider",
  reportee: "Reportée", refusee: "Refusée", publiee: "Publiée", en_echec: "Échec"};
const filtre = {reseau: "", activite: ""};
try { Object.assign(filtre, JSON.parse(localStorage.getItem("ds-filtre") || "{}")); } catch (e) {}

const jourDe = iso => { const [a, m, j] = iso.split("-").map(Number); return new Date(a, m - 1, j); };
const lundi = d => { const x = new Date(d); x.setDate(d.getDate() - (d.getDay() + 6) % 7); return x; };

function barres() {
  const n = {};
  D.publications.forEach(p => p.activites.forEach(c => n[c] = (n[c] || 0) + 1));
  const max = Math.max(1, ...Object.values(n));
  document.getElementById("total").textContent = D.publications.length;
  document.getElementById("barres").innerHTML = D.activites.filter(a => n[a.code]).map(a =>
    `<div class="barre"><span>${esc(a.nom.replace("Danse ", ""))}</span>
     <i style="width:${100 * n[a.code] / max}%;background:${a.couleur}"></i><span>${n[a.code]}</span></div>`).join("");
}

function boutons(id, cle, options) {
  const el = document.getElementById(id);
  el.innerHTML = options.map(([v, label, couleur]) =>
    `<button data-v="${esc(v)}" aria-pressed="${filtre[cle] === v}">${couleur ? `<span class="pt" style="background:${couleur}"></span>` : ""}${esc(label)}</button>`).join("");
  el.onclick = e => {
    const b = e.target.closest("button"); if (!b) return;
    filtre[cle] = b.dataset.v;
    try { localStorage.setItem("ds-filtre", JSON.stringify(filtre)); } catch (e) {}
    boutons(id, cle, options); liste();
  };
}

function carte(p) {
  const d = jourDe(p.jour);
  return `<article class="${p.evenement ? "ev" : ""}">
    <div class="haut"><span class="jour">${JOURS[d.getDay()]} ${d.getDate()}</span>
      <span class="res ${esc(p.reseau)}">${esc(RES[p.reseau] || p.reseau)}</span></div>
    <h3>${esc(p.sujet)}</h3>
    <div class="act">${p.activites.map(c => `<span><span class="pt" style="background:${act[c]?.couleur || "#666"}"></span>${esc(act[c]?.nom || c)}</span>`).join("")}</div>
    ${p.alertes.map(a => `<div class="alerte">${esc(a)}</div>`).join("")}
    ${p.titre ? `<div class="titre-yt">${esc(p.titre)}</div>` : ""}
    ${p.texte ? `<p class="texte">${esc(p.texte)}</p>
    <button class="copier" data-i="${D.publications.indexOf(p)}">Copier le texte</button>` : ""}
    <details><summary>Objectif, public et format</summary><dl><dt>Objectif</dt><dd>${esc(p.objectif)}</dd><dt>Public</dt><dd>${esc(p.public)}</dd><dt>Format</dt><dd>${esc(p.format)}</dd></dl></details>
    <div class="bas"><span>${p.evenement ? "Événement" : "Publication"}</span><span class="statut">${esc(STATUTS[p.statut] || p.statut)}</span></div>
  </article>`;
}

function liste() {
  const visibles = D.publications.filter(p =>
    (!filtre.reseau || p.reseau === filtre.reseau) && (!filtre.activite || p.activites.includes(filtre.activite)));
  const semaines = new Map();
  visibles.forEach(p => {
    const l = lundi(jourDe(p.jour)), k = l.getTime();
    if (!semaines.has(k)) semaines.set(k, {l, pubs: []});
    semaines.get(k).pubs.push(p);
  });
  document.getElementById("liste").innerHTML = visibles.length ? [...semaines.values()].map(({l, pubs}) =>
    `<h2>Semaine du ${l.getDate()}/${String(l.getMonth() + 1).padStart(2, "0")} · ${pubs.length} publication${pubs.length > 1 ? "s" : ""}</h2>
     <div class="grille">${pubs.map(carte).join("")}</div>`).join("")
    : `<p id="vide">Aucune publication pour ce filtre.</p>`;
}

document.getElementById("liste").addEventListener("click", async e => {
  const b = e.target.closest(".copier"); if (!b) return;
  const p = D.publications[+b.dataset.i];
  try {
    await navigator.clipboard.writeText(p.titre ? p.titre + "\\n\\n" + p.texte : p.texte);
    b.textContent = "Copié ✓";
  } catch (err) { b.textContent = "Copie impossible : sélectionnez le texte"; }
  setTimeout(() => b.textContent = "Copier le texte", 2000);
});

barres();
boutons("f-reseau", "reseau", [["", "Tous les réseaux"], ...Object.entries(RES)]);
boutons("f-activite", "activite", [["", "Toutes les activités"], ...D.activites.map(a => [a.code, a.nom, a.couleur])]);
liste();
addEventListener("claude:export", e => e.detail.setRows("#liste", D.publications.map(p => ({
  Date: p.jour, Réseau: RES[p.reseau], Activité: p.activites.map(c => act[c]?.nom || c).join(" + "),
  Sujet: p.sujet, Titre: p.titre, Texte: p.texte, Alertes: p.alertes.join(" ; "), Objectif: p.objectif, Public: p.public, Format: p.format, Statut: STATUTS[p.statut]}))));
}
</script>
</body>
</html>
"""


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


def fabrique_gestionnaire(
    calculer: Callable[[], tuple[list[Publication], dict[str, Activite], int, int]],
    atelier: Atelier | None = None,
):
    """Crée la classe qui répond aux requêtes. `calculer` relit les fichiers à chaque visite,
    pour qu'une modification des priorités apparaisse sans redémarrer le serveur.
    Sans `atelier`, les pages de montage répondent « introuvable »."""

    class Gestionnaire(RoutesMontage, BaseHTTPRequestHandler):
        def activites_montage(self) -> list[dict]:
            return [{"code": a.code, "nom": a.nom, "couleur": COULEURS.get(a.code, "#666666"),
                     "action": a.action, "angles": [x.sujet for x in a.angles]} for a in calculer()[1].values()]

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

        def do_GET(self):  # noqa: N802 (nom imposé par http.server)
            chemin = self.path.split("?", 1)[0]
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
                publications, activites, annee, mois = calculer()
            except ValueError as e:  # fichier de configuration à corriger
                return self._envoyer(500, "text/plain", f"Erreur de configuration : {e}")
            if chemin == "/calendrier.csv":
                nom = f"calendrier-{annee}-{mois:02d}.csv"
                return self._envoyer(200, "text/csv", en_csv(publications),
                                     {"Content-Disposition": f'attachment; filename="{nom}"'})
            return self._envoyer(200, "text/html", page_calendrier(publications, activites, annee, mois, application=True))

        def log_message(self, format, *args):  # noqa: A002
            pass  # pas de journal à chaque requête : la carte SD du Pi s'use moins

    Gestionnaire.atelier = atelier
    return Gestionnaire


def servir(calculer, hote: str = "0.0.0.0", port: int = 8000, atelier: Atelier | None = None) -> None:
    serveur = ThreadingHTTPServer((hote, port), fabrique_gestionnaire(calculer, atelier))
    print("Assistant Danse Santé disponible :")
    for url in adresses_locales(port):
        print(f"  {url}")
    print("Ctrl+C pour arrêter.")
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        serveur.server_close()
