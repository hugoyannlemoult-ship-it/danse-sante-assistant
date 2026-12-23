import io
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from assistant import atelier as module
from assistant.atelier import Atelier, Introuvable
from assistant.montage import ErreurMontage, InfosVideo, Plan
from assistant.web import fabrique_gestionnaire
from test_web import _calculer

REGLAGES = {"titre": "Bonjour", "activite": "Danse Loisir", "action": "", "couleur": "#e4572e",
            "format": "vertical", "rythme": "doux", "duree": 25, "son": "aucun"}


@pytest.fixture
def atelier(tmp_path, monkeypatch):
    """Atelier dont FFmpeg est remplacé : on teste ici le parcours, pas l'image."""
    monkeypatch.setattr(module, "lire_infos", lambda c: InfosVideo(12, 1080, 1920, True))
    monkeypatch.setattr(module, "creer_vignette", lambda c, s, t: s.write_bytes(b"jpg"))

    def faux_montage(sources, reglages, sortie, suivi):
        sortie.write_bytes(bytes(range(256)) * 4)
        return [Plan(0, 1.0, 4.0)], 25.0

    monkeypatch.setattr(module, "monter", faux_montage)
    return Atelier(tmp_path / "medias", demarrer=False)


def deposer(atelier, identifiant, contenu=b"video", nom="cours.mov"):
    return atelier.ajouter_video(identifiant, nom, io.BytesIO(contenu), len(contenu))["fichier"]


def test_parcours_jusqu_a_la_validation(atelier):
    ident = atelier.creer()["id"]
    a, b = deposer(atelier, ident), deposer(atelier, ident)
    atelier.lancer(ident, REGLAGES, [b, a])
    assert [v["fichier"] for v in atelier.lire(ident)["videos"]] == [b, a]
    with pytest.raises(ErreurMontage, match="en cours"):
        atelier.supprimer(ident)
    atelier.traiter(ident)
    assert atelier.lire(ident)["etat"] == "a_valider"

    with pytest.raises(ErreurMontage, match="deux vérifications"):
        atelier.valider(ident, ["image"])
    assert atelier.valider(ident, ["image", "musique"])["etat"] == "valide"

    # R2 : un film refait repasse devant Christelle, avec d'autres passages
    refait = atelier.lancer(ident, REGLAGES, [b, a], autre=True)
    assert refait["verifications"] == [] and refait["deja_vus"][0]["fichier"] == b
    atelier.traiter(ident)
    assert atelier.lire(ident)["etat"] == "a_valider"

    atelier.supprimer(ident)
    assert list(atelier.racine.iterdir()) == []


def test_reprise_apres_coupure(atelier):
    ident = atelier.creer()["id"]
    atelier.lancer(ident, REGLAGES, [deposer(atelier, ident)])
    relance = Atelier(atelier.racine)  # nouveau démarrage du Pi
    relance._file.join()
    assert relance.lire(ident)["etat"] == "a_valider"


def test_envois_refuses(atelier):
    ident = atelier.creer()["id"]
    with pytest.raises(ErreurMontage, match="interrompu"):
        atelier.ajouter_video(ident, "a", io.BytesIO(b"abc"), 10)
    with pytest.raises(ErreurMontage, match="trop lourd"):
        atelier.ajouter_video(ident, "a", io.BytesIO(b""), 3 * 1024**3)
    assert [f.name for f in (atelier.racine / ident).iterdir()] == ["montage.json"]  # rien ne traîne
    for mauvais in ("../..", "0" * 16):
        with pytest.raises(Introuvable):
            atelier.lire(mauvais)
    with pytest.raises(Introuvable):
        atelier.fichier(ident, "montage.json")


@pytest.fixture
def adresse(atelier):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), fabrique_gestionnaire(_calculer, atelier))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def demander(url, methode="GET", corps=None, **entetes):
    if methode != "GET":
        entetes = {"X-Assistant": "1", **entetes}
    requete = urllib.request.Request(url, corps, entetes, method=methode)
    try:
        with urllib.request.urlopen(requete) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def test_parcours_par_le_web(atelier, adresse):
    # Le calendrier mène à « Créer une pub », qui propose le montage.
    assert 'href="/creer"' in demander(adresse + "/")[2].decode()
    assert 'href="/montage"' in demander(adresse + "/creer")[2].decode()
    assert "Danse Assise" in demander(adresse + "/montage")[2].decode()

    api = adresse + "/api/montages"
    base = f"{api}/{json.loads(demander(api, 'POST')[2])['id']}"
    video = json.loads(demander(base + "/videos?nom=%C3%A9t%C3%A9.mov", "POST", b"contenu")[2])
    assert video["nom"] == "été.mov"
    assert demander(f"{base}/fichiers/{video['fichier']}.jpg")[2] == b"jpg"
    assert demander(f"{base}/fichiers/{video['fichier']}")[0] == 404  # la source ne ressort pas

    corps = json.dumps({"reglages": REGLAGES, "ordre": [video["fichier"]]}).encode()
    assert demander(base + "/lancer", "POST", corps)[0] == 200
    atelier.traiter(base.rsplit("/", 1)[1])
    assert json.loads(demander(base)[2])["etat"] == "a_valider"

    # Lecture par morceaux, exigée par Safari
    code, entetes, morceau = demander(base + "/fichiers/film.mp4", Range="bytes=10-19")
    assert (code, morceau, entetes["Content-Range"]) == (206, bytes(range(10, 20)), "bytes 10-19/1024")
    assert demander(base + "/fichiers/film.mp4", Range="bytes=-6")[2] == bytes(range(250, 256))
    assert demander(base + "/fichiers/film.mp4", Range="bytes=5000-")[0] == 416
    assert "attachment" in demander(base + "/fichiers/film.mp4?telecharger=1")[1]["Content-Disposition"]
    assert demander(base, "DELETE")[0] == 200 and demander(base)[0] == 404


def test_demandes_refusees(adresse):
    api = adresse + "/api/montages"
    assert demander(api, "POST", **{"X-Assistant": "0"})[0] == 403  # formulaire d'un autre site
    ident = json.loads(demander(api, "POST")[2])["id"]
    for corps in (b"[]", b"pas du json", b'{"reglages": 3}', b'{"reglages": {"duree": "x"}}'):
        assert demander(f"{api}/{ident}/lancer", "POST", corps)[0] == 400
    assert demander(f"{api}/..%2f..%2fetc", "GET")[0] == 404
    assert demander(adresse + "/ailleurs", "POST")[0] == 404


def test_musique_du_projet(atelier, monkeypatch):
    """La musique choisie est composée à la durée du film, puis effacée avec le dossier de travail."""
    from assistant import musiques
    vus = []

    def preparer(code, duree, dossier):
        (dossier / "m.wav").write_bytes(b"wav")
        return dossier / "m.wav"

    def faux_montage(sources, reglages, sortie, suivi):
        vus.append((reglages.son, reglages.musique, reglages.musique.is_file()))
        sortie.write_bytes(b"film")
        return [Plan(0, 1.0, 4.0)], 25.0

    monkeypatch.setattr(musiques, "preparer", preparer)
    monkeypatch.setattr(module, "monter", faux_montage)
    ident = atelier.creer()["id"]
    a = deposer(atelier, ident)
    with pytest.raises(ErreurMontage, match="musique"):
        atelier.lancer(ident, {**REGLAGES, "son": "maison", "morceau": "inconnu"}, [a])
    atelier.lancer(ident, {**REGLAGES, "son": "maison", "morceau": "valse-lente"}, [a])
    atelier.traiter(ident)
    fini = atelier.lire(ident)
    assert fini["etat"] == "a_valider" and fini["reglages"]["morceau"] == "valse-lente"
    (son, chemin, present), = vus
    assert son == "musique" and present and not chemin.exists()
