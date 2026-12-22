"""Validation (F3), publication simulée et mot de passe."""

import json
import threading
import urllib.error
import urllib.request
from datetime import date
from http.server import ThreadingHTTPServer

import pytest

from assistant.acces import Acces, MotDePasseInvalide, definir_mot_de_passe
from assistant.modeles import Statut
from assistant.publication import DiffuseurSimulation, publier_le_jour
from assistant.validation import ActionImpossible, Registre, identifiant
from assistant.web import fabrique_gestionnaire
from test_web import _calculer

TOUT_VERIFIE = {"verifications": ["informations", "images", "musique"]}


@pytest.fixture
def registre(tmp_path):
    return Registre(tmp_path / "decisions.json")


def _calendrier(registre):
    return registre.appliquer(_calculer()[0])


def _trouver(registre, ident):
    return next(p for p in _calendrier(registre) if identifiant(p) == ident)


IDENT = "2027-03-02-facebook"


# --- Décisions ---------------------------------------------------------------------------

def test_valider_exige_les_trois_verifications(registre):
    p = _trouver(registre, IDENT)
    with pytest.raises(ActionImpossible, match="musique"):
        registre.decider(p, "valider", {"verifications": ["informations", "images"]})
    registre.decider(p, "valider", TOUT_VERIFIE)
    assert _trouver(registre, IDENT).statut is Statut.VALIDEE  # enregistré dans le fichier


def test_modifier_apres_validation_remet_a_valider(registre):
    """R2 : toute modification après validation repasse devant Christelle."""
    registre.decider(_trouver(registre, IDENT), "valider", TOUT_VERIFIE)
    registre.decider(_trouver(registre, IDENT), "modifier", {"texte": "Nouveau texte"})
    p = _trouver(registre, IDENT)
    assert (p.statut, p.texte) == (Statut.MODIFIEE, "Nouveau texte")


def test_texte_modifie_non_conforme_bloque_la_validation(registre):
    registre.decider(_trouver(registre, IDENT), "modifier", {"texte": "Premier cours gratuit !"})
    p = _trouver(registre, IDENT)
    assert p.alertes
    with pytest.raises(ActionImpossible, match="Corrigez"):
        registre.decider(p, "valider", TOUT_VERIFIE)


def test_reporter_deplace_la_publication(registre):
    registre.decider(_trouver(registre, IDENT), "reporter", {"date": "2027-03-09"})
    p = _trouver(registre, IDENT)
    assert (p.jour, p.statut) == (date(2027, 3, 9), Statut.REPORTEE)
    assert any("initialement" in n for n in p.notes)
    with pytest.raises(ActionImpossible):
        registre.decider(p, "reporter", {"date": "2027-03-01"})  # pas dans le passé


def test_refuser_puis_impossible_de_valider(registre):
    registre.decider(_trouver(registre, IDENT), "refuser", {"motif": "Photo floue"})
    p = _trouver(registre, IDENT)
    assert p.statut is Statut.REFUSEE and "Photo floue" in p.notes
    with pytest.raises(ActionImpossible):
        registre.decider(p, "valider", TOUT_VERIFIE)
    registre.decider(p, "modifier", {"texte": "Version corrigée"})  # la repropose
    assert _trouver(registre, IDENT).statut is Statut.MODIFIEE


def test_historique_garde_chaque_decision(registre):
    registre.decider(_trouver(registre, IDENT), "valider", TOUT_VERIFIE)
    registre.decider(_trouver(registre, IDENT), "refuser", {})
    assert [h["action"] for h in registre.historique(IDENT)] == ["valider", "refuser"]


# --- Publication simulée -----------------------------------------------------------------

def test_seules_les_validees_du_jour_partent(registre, tmp_path):
    """R1 : rien ne part sans validation, et pas avant sa date."""
    journal = tmp_path / "journal.jsonl"
    registre.decider(_trouver(registre, IDENT), "valider", TOUT_VERIFIE)
    registre.decider(_trouver(registre, "2027-03-04-facebook"), "valider", TOUT_VERIFIE)
    r = publier_le_jour(_calendrier(registre), registre, DiffuseurSimulation(journal), date(2027, 3, 2))
    assert (r.publiees, r.echecs, r.en_attente) == ([IDENT], [], 1)
    assert _trouver(registre, IDENT).statut is Statut.PUBLIEE
    lignes = journal.read_text(encoding="utf-8").splitlines()
    assert len(lignes) == 1 and json.loads(lignes[0])["mode"] == "simulation"
    # Une fois publiée, plus aucune action n'est possible.
    with pytest.raises(ActionImpossible):
        registre.decider(_trouver(registre, IDENT), "modifier", {"texte": "x"})


def test_echec_signale(registre, tmp_path):
    class Refus(DiffuseurSimulation):
        def envoyer(self, p):
            from assistant.publication import EchecEnvoi
            raise EchecEnvoi("Jeton expiré")
    registre.decider(_trouver(registre, IDENT), "valider", TOUT_VERIFIE)
    r = publier_le_jour(_calendrier(registre), registre, Refus(tmp_path / "j"), date(2027, 3, 31))
    assert r.echecs == [(IDENT, "Jeton expiré")]
    assert _trouver(registre, IDENT).statut is Statut.EN_ECHEC


# --- Mot de passe --------------------------------------------------------------------------

def test_mot_de_passe_trop_court(tmp_path):
    with pytest.raises(MotDePasseInvalide):
        definir_mot_de_passe(tmp_path / "a.json", "court")


def test_empreinte_seulement(tmp_path):
    definir_mot_de_passe(tmp_path / "a.json", "danse-2027!")
    assert "danse-2027" not in (tmp_path / "a.json").read_text()
    acces = Acces(tmp_path / "a.json")
    assert acces.connecter("1.2.3.4", "mauvais") is None
    assert acces.valide(acces.connecter("1.2.3.4", "danse-2027!"))


def test_blocage_apres_cinq_essais(tmp_path):
    definir_mot_de_passe(tmp_path / "a.json", "danse-2027!")
    acces = Acces(tmp_path / "a.json")
    for _ in range(5):
        acces.connecter("1.2.3.4", "mauvais")
    assert acces.connecter("1.2.3.4", "danse-2027!") is None  # même le bon est refusé une minute
    assert acces.connecter("5.6.7.8", "danse-2027!")  # les autres appareils ne sont pas bloqués


# --- Par le serveur web ----------------------------------------------------------------------

class SansRedirection(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


ouvrir = urllib.request.build_opener(SansRedirection).open


def _requete(url, methode="GET", corps=None, cookie=None, json_=True):
    entetes = {"X-Assistant": "1"}
    if cookie:
        entetes["Cookie"] = cookie
    if corps is not None and json_:
        corps, entetes["Content-Type"] = json.dumps(corps).encode(), "application/json"
    try:
        with ouvrir(urllib.request.Request(url, corps, entetes, method=methode)) as r:
            return r.status, dict(r.headers), r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode()


@pytest.fixture
def serveur(tmp_path, registre):
    definir_mot_de_passe(tmp_path / "acces.json", "danse-2027!")
    gestionnaire = fabrique_gestionnaire(_calculer, registre=registre, acces=Acces(tmp_path / "acces.json"),
                                         diffuseur=DiffuseurSimulation(tmp_path / "journal.jsonl"))
    srv = ThreadingHTTPServer(("127.0.0.1", 0), gestionnaire)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def _connexion(url, mot="danse-2027!"):
    return _requete(url + "/connexion", "POST", f"mot_de_passe={mot}".encode(), json_=False)


def test_tout_est_ferme_sans_connexion(serveur):
    for chemin in ("/", "/calendrier.csv"):
        statut, entetes, _ = _requete(serveur + chemin)
        assert (statut, entetes["Location"]) == (303, "/connexion")
    assert _requete(serveur + "/api/publications")[0] == 401
    assert _requete(serveur + f"/api/publications/{IDENT}/refuser", "POST", {})[0] == 401
    assert _requete(serveur + "/connexion")[0] == 200
    assert _requete(serveur + "/manifest.webmanifest")[0] == 200  # nécessaire à l'installation


def test_connexion_et_decision(serveur, registre):
    assert _connexion(serveur, "mauvais")[0] == 401
    statut, entetes, _ = _connexion(serveur)
    assert statut == 303
    cookie = entetes["Set-Cookie"].split(";")[0]
    assert "HttpOnly" in entetes["Set-Cookie"] and "SameSite=Strict" in entetes["Set-Cookie"]

    statut, _, corps = _requete(serveur + "/", cookie=cookie)
    assert statut == 200 and '"mode": "serveur"' in corps

    statut, _, corps = _requete(serveur + f"/api/publications/{IDENT}/valider", "POST", {"verifications": []}, cookie)
    assert statut == 400 and "vérifier" in json.loads(corps)["erreur"]
    statut, _, corps = _requete(serveur + f"/api/publications/{IDENT}/valider", "POST", TOUT_VERIFIE, cookie)
    assert statut == 200 and json.loads(corps)["publication"]["statut"] == "validee"
    assert _trouver(registre, IDENT).statut is Statut.VALIDEE

    statut, _, corps = _requete(serveur + "/api/publier", "POST", {}, cookie)
    assert statut == 200 and "publiees" in json.loads(corps)

    # Sans l'en-tête X-Assistant (page piégée d'un autre site) : refusé.
    req = urllib.request.Request(serveur + f"/api/publications/{IDENT}/refuser", b"{}",
                                 {"Cookie": cookie, "Content-Type": "application/json"}, method="POST")
    with pytest.raises(urllib.error.HTTPError) as e:
        ouvrir(req)
    assert e.value.code == 403

    statut, entetes, _ = _requete(serveur + "/deconnexion", "POST", b"", cookie, json_=False)
    assert statut == 303
    assert _requete(serveur + "/", cookie=cookie)[0] == 303  # la session ne vaut plus rien
