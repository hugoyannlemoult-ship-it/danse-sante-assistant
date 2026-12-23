"""L'IA locale : contrôle des textes, reprises et textes de réserve, avec un faux serveur Ollama."""

import json
import random
import shutil
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from assistant import idees, variantes
from assistant.config import charger_activites
from assistant.generation import Generateur
from assistant.ia import (IAIndisponible, IALocale, Reglages, controler_texte, couper, lire_reglages, nettoyer,
                          ressemble)
from assistant.textes import ecarts
from assistant.web import fabrique_gestionnaire
from test_web import _calculer

RACINE = Path(__file__).resolve().parent.parent
ACTIVITES = charger_activites(RACINE / "config" / "activites.toml")
BIEN_ETRE = ACTIVITES["bien_etre"]
IDEES = [("Laissez la musique vous porter", "Chacun danse comme il le sent."),
         ("Un pas, puis un autre", "On apprend ensemble, sans se presser."),
         ("Qui danse avec vous ?", "Le groupe vous attend avec le sourire.")]


def reponse(*textes, premiere=1):
    return {f"idee{i}": {"accroche": a, "message": m} for i, (a, m) in enumerate(textes, premiere)}


@pytest.fixture
def ollama():
    """Lance un faux Ollama ; `ollama(r1, r2…)` renvoie l'IA et la liste des demandes reçues."""
    serveurs = []

    def lancer(*reponses, delai_s=5.0):
        recues, reste = [], list(reponses)

        class Faux(BaseHTTPRequestHandler):
            def _json(self, corps):
                octets = json.dumps(corps).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(octets)))
                self.end_headers()
                self.wfile.write(octets)

            def do_GET(self):  # noqa: N802
                self._json({"models": [{"name": "petit:latest"}]})

            def do_POST(self):  # noqa: N802
                recues.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                if not reste:
                    return self.send_error(500)
                r = reste.pop(0)
                self._json({"message": {"content": r if isinstance(r, str) else json.dumps(r)}})

            def log_message(self, *args):
                pass

        srv = ThreadingHTTPServer(("127.0.0.1", 0), Faux)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        serveurs.append(srv)
        return IALocale(Reglages(True, "petit", f"http://127.0.0.1:{srv.server_address[1]}", delai_s)), recues

    yield lancer
    for srv in serveurs:
        srv.shutdown()
        srv.server_close()


@pytest.fixture
def generateur(tmp_path):
    styles = tmp_path / "styles"
    styles.mkdir()
    for f in ("styles.json", "variantes.json"):
        shutil.copy(RACINE / "videos" / "styles" / f, styles)
    return Generateur(tmp_path / "generations", styles, demarrer=False, logo=lambda: None)


# --- Contrôle des textes ---

def test_couper_equilibre_les_lignes():
    assert couper("Chaque semaine, un pas de plus.", 3) == ["Chaque semaine,", "un pas de plus."]
    assert couper("Envie de danser ?", 2) == ["Envie de danser ?"]
    assert couper("mot " * 30, 3) is None
    assert couper("anticonstitutionnellementvôtre", 3) is None


def test_nettoyer():
    assert nettoyer(' "Dansez**,  c’est l\'heure" 💃') == "Dansez, c'est l'heure"
    assert nettoyer("On danse?") == "On danse ?"


@pytest.mark.parametrize("accroche, message, attendu", [
    ("Dansez dès lundi 5", "Le groupe vous attend.", "chiffre"),
    ("La danse guérit tout", "Le groupe vous attend.", ""),
    ("Venez danser avec nous", "Un cours offert pour vous.", "prix"),
    ("Viens danser avec tes amis", "Le groupe vous attend.", "vouvoie"),
    ("Venez danser avec nous", "Tout le matériel est fourni.", "n'invente rien"),
    ("Qui danse avec vous ce soir ?", "Le groupe vous attend.", "ressemble"),
    ("Venez danser avec nous toute l'année dans une ambiance joyeuse", "Le groupe vous attend.", "maximum"),
])
def test_textes_refuses(accroche, message, attendu):
    problemes = controler_texte(accroche, message, ["Qui danse avec vous ?"])
    assert problemes and attendu in " ".join(problemes)


def test_ressemble():
    assert ressemble("Envie de bouger ?", "Envie de danser ce soir ?")
    assert not ressemble("Un pas, puis un autre", "Laissez la musique vous porter")


@pytest.mark.parametrize("activite", ACTIVITES.values(), ids=lambda a: a.code)
def test_textes_des_fiches_utilisables(activite):
    textes = idees.textes_de_reserve(activite, [], 99)
    assert len(textes) >= 5
    for accroche, message in textes:
        assert len(accroche) <= 2 and len(message) <= 3
        assert all(len(x) <= 25 for x in accroche + message)
        assert not ecarts(" ".join(accroche + message))


# --- Conversation avec le modèle ---

def test_trois_idees_du_premier_coup(ollama):
    ia, recues = ollama(reponse(*IDEES))
    assert ia.prete()
    textes = ia.proposer(BIEN_ETRE, ["bleu", "rouge", "violet"], ["Déjà vue"], alea=random.Random(1))
    assert [" ".join(a) for a, _ in textes] == [a for a, _ in IDEES]
    assert len(recues) == 1
    demande = recues[0]["messages"][1]["content"]
    assert "Déjà vue" in demande and "Ambiance : rouge" in demande and "Nouveau en" not in demande


def test_seule_l_idee_refusee_est_redemandee(ollama):
    mauvaise = ("Un cours gratuit", "Le groupe vous attend.")
    ia, recues = ollama(reponse(IDEES[0], mauvaise, IDEES[2]), reponse(IDEES[1], premiere=2))
    textes = ia.proposer(BIEN_ETRE, ["a", "b", "c"], [])
    assert " ".join(textes[1][0]) == IDEES[1][0]
    assert recues[1]["format"]["required"] == ["idee2"] and "Gratuit" in recues[1]["messages"][-1]["content"]


def test_accroches_qui_commencent_pareil(ollama):
    pareille = ("Laissez vos soucis au vestiaire", "Le groupe vous attend.")
    ia, recues = ollama(reponse(IDEES[0], pareille, IDEES[2]), reponse(IDEES[1], premiere=2))
    ia.proposer(BIEN_ETRE, ["a", "b", "c"], [])
    assert "un autre mot que « Laissez »" in recues[1]["messages"][-1]["content"]


def test_idee_toujours_refusee_ou_illisible(ollama):
    ia, _ = ollama(reponse(IDEES[0], IDEES[0], IDEES[2]), "pas du JSON")
    textes = ia.proposer(BIEN_ETRE, ["a", "b", "c"], [])
    assert textes[0] and textes[1] is None and textes[2]


def test_ia_arretee(ollama):
    with pytest.raises(IAIndisponible):
        ollama()[0].proposer(BIEN_ETRE, ["a"], [])
    assert not IALocale(Reglages(True, "petit", "http://127.0.0.1:9")).prete()
    assert not IALocale(Reglages(True, "autre", ollama()[0].reglages.adresse)).prete()  # modèle pas téléchargé


def test_reglages(tmp_path):
    assert lire_reglages(RACINE / "config" / "ia.toml").modele
    assert not lire_reglages(tmp_path / "absent.toml").active
    (tmp_path / "faux.toml").write_text("modele = ")
    assert not lire_reglages(tmp_path / "faux.toml").active


# --- Idées complètes ---

def test_idees_sans_ia(generateur):
    r = idees.proposer(generateur, None, BIEN_ETRE, "neon")
    assert not r["ia"] and len(r["idees"]) == 3
    for cle in ("teinte", "scene"):
        assert len({i["variante"][cle] for i in r["idees"]}) >= 2
    assert len({i["musique"] for i in r["idees"]}) == 3
    assert len({" ".join(i["accroche"]) for i in r["idees"]}) == 3


def test_idees_completees_par_les_fiches(generateur, ollama):
    ia, _ = ollama(reponse(IDEES[0], IDEES[0], IDEES[2]), "pas du JSON")
    r = idees.proposer(generateur, ia, BIEN_ETRE, "neon")
    assert r["ia"] and [i["source"] for i in r["idees"]] == ["ia", "fiche", "ia"]


def test_l_ia_et_le_rendu_chacun_son_tour(generateur, monkeypatch):
    journal, rendu, fin_rendu = [], threading.Event(), threading.Event()

    def faux_rendu(identifiant):
        journal.append(identifiant)
        rendu.set()
        fin_rendu.wait(5)

    monkeypatch.setattr(generateur, "_fabriquer", faux_rendu)
    premiere = threading.Thread(target=generateur.fabriquer, args=("video 1",))
    premiere.start()
    rendu.wait(5)
    with generateur.tour_ia(0.05) as libre:
        assert not libre  # vidéo trop longue : l'IA n'attend pas indéfiniment
    fin_rendu.set()
    with generateur.tour_ia(5) as libre:
        assert libre
        seconde = threading.Thread(target=generateur.fabriquer, args=("video 2",))
        seconde.start()
        premiere.join(5)
        journal.append("ia")
    seconde.join(5)
    assert journal == ["video 1", "ia", "video 2"]


def test_texte_de_reserve_le_plus_ancien():
    toutes = [" ".join(a) for a, _ in idees.textes_de_reserve(BIEN_ETRE, [], 99)]
    assert " ".join(idees.textes_de_reserve(BIEN_ETRE, toutes, 1)[0][0]) == toutes[-1]


def test_autres_idees_sans_repetition(generateur):
    premieres = [" ".join(i["accroche"]) for i in idees.proposer(generateur, None, BIEN_ETRE, "neon")["idees"]]
    suite = [" ".join(i["accroche"]) for i in idees.proposer(generateur, None, BIEN_ETRE, "neon", premieres)["idees"]]
    assert not set(premieres) & set(suite)


def test_catalogue_de_variantes(tmp_path):
    assert variantes.charger(tmp_path) is None
    catalogue = variantes.charger(RACINE / "videos" / "styles")
    passees = []
    for _ in range(40):
        v = variantes.tirer(catalogue, passees)
        assert v not in passees
        passees.insert(0, v)


def test_par_le_web(generateur):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), fabrique_gestionnaire(_calculer, generateur=generateur))
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def poster(corps, entetes):
        req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/api/idees", json.dumps(corps).encode(),
                                     {"Content-Type": "application/json", **entetes}, method="POST")
        with urllib.request.urlopen(req) as r:
            return json.load(r)

    try:
        ok = {"X-Assistant": "1"}
        assert len(poster({"activite": "bien_etre", "style": "neon"}, ok)["idees"]) == 3
        for corps, entetes, code in (({}, {}, 403), ({"activite": "x"}, ok, 400),
                                     ({"activite": "loisir", "style": "popup"}, ok, 400)):
            with pytest.raises(urllib.error.HTTPError) as e:
                poster(corps, entetes)
            assert e.value.code == code
    finally:
        srv.shutdown()
        srv.server_close()
