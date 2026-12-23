import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from assistant.web import fabrique_gestionnaire, page_calendrier
from test_planification import ACTIVITES, MARS_2027  # noqa: F401  (chemins partagés)
from assistant.config import charger_activites, charger_priorites
from assistant.planification import planifier
from assistant.textes import rediger_tout


def _calculer():
    activites = charger_activites(ACTIVITES)
    prio = charger_priorites(MARS_2027, activites)
    return rediger_tout(planifier(prio, activites), activites), activites, prio.annee, prio.mois


def test_page_autonome_et_echappee():
    publications, activites, annee, mois = _calculer()
    publications[0].sujet = "</script><b>piège</b>"
    html = page_calendrier(publications, activites, annee, mois)
    assert html.startswith("<!DOCTYPE html>")
    assert "Mars 2027" in html and 'name="viewport"' in html
    assert "</script><b>" not in html  # le texte ne peut pas fermer la balise de données
    donnees = html.split('type="application/json">')[1].split("</script>")[0]
    assert len(json.loads(donnees)["publications"]) == len(publications)
    assert "{{" not in html and 'class="menu"' not in html  # repères remplacés, pas de menu
    assert "manifest" not in html  # export statique : pas d'installation d'appli
    # Un « \n » Python non échappé couperait une chaîne JavaScript en deux et viderait la page.
    assert '+ "\n' not in html


@pytest.fixture
def serveur():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), fabrique_gestionnaire(_calculer))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def _lire(url):
    with urllib.request.urlopen(url) as r:
        return r.status, r.headers.get_content_type(), r.read().decode("utf-8")


def test_serveur_pages(serveur):
    statut, type_mime, corps = _lire(serveur + "/")
    assert (statut, type_mime) == (200, "text/html") and "/manifest.webmanifest" in corps
    statut, type_mime, corps = _lire(serveur + "/calendrier.csv")
    assert type_mime == "text/csv" and corps.startswith("date;heure;reseau")
    assert json.loads(_lire(serveur + "/manifest.webmanifest")[2])["display"] == "standalone"


def test_appli_installable(serveur):
    """Conditions d'installation : manifeste complet, icônes PNG 192 et 512, service worker."""
    manifeste = json.loads(_lire(serveur + "/manifest.webmanifest")[2])
    assert {"name", "short_name", "start_url", "display", "icons"} <= manifeste.keys()
    tailles = {i["sizes"] for i in manifeste["icons"]}
    assert {"192x192", "512x512"} <= tailles
    for icone in manifeste["icons"]:
        with urllib.request.urlopen(serveur + icone["src"]) as r:
            assert r.status == 200 and r.headers.get_content_type() == icone["type"]
    statut, type_mime, corps = _lire(serveur + "/sw.js")
    assert type_mime == "text/javascript" and "fetch" in corps
    assert "serviceWorker" in _lire(serveur + "/")[2]


def test_serveur_404(serveur):
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(serveur + "/../secrets")
    assert e.value.code == 404
