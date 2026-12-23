"""L'IA locale : contrôle des textes, reprises et textes de réserve, avec un faux serveur Ollama."""

import io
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
from assistant.ia import (Equipe, IAGemini, IAIndisponible, IALocale, Reglages, ReglagesGemini, controler_texte, couper,
                          lire_reglages, lire_reglages_gemini, nettoyer, ressemble)
from assistant.textes import ecarts
from assistant.web import fabrique_gestionnaire
from test_web import _calculer

RACINE = Path(__file__).resolve().parent.parent
ACTIVITES = charger_activites(RACINE / "config" / "activites.toml")
BIEN_ETRE = ACTIVITES["bien_etre"]
IDEES = [("On enlève les chaussures ?", "Et hop, on danse !"),
         ("Qui danse avec vous ?", "Votre voisine danse déjà"),
         ("Les chaises sont poussées", "On met la musique ?")]
MESSAGES = [["Premier message.", "Deuxième message."]] * 3


def reponse(*accroches, premiere=1, message=2):
    return {f"idee{i}": {"a": a, "b": b, "message": message} for i, (a, b) in enumerate(accroches, premiere)}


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


@pytest.mark.parametrize("accroche, attendu", [
    ("Dansez dès lundi 5", "chiffre"),
    ("Premier cours gratuit", "Gratuit"),
    ("Un cours offert pour vous", "prix"),
    ("Viens danser avec tes amis", "vouvoie"),
    ("Laissez votre énergie vibrer", "mot à éviter"),
    ("Vous vous sentez un peu perdu ?", "mot à éviter"),
    ("Rouge, on tourne ensemble", "mot à éviter"),
    ("Qui danse avec vous ce soir ?", "ressemble"),
    ("Venez danser avec nous toute l'année dans une ambiance joyeuse", "maximum"),
])
def test_accroches_refusees(accroche, attendu):
    assert attendu in " ".join(controler_texte(accroche, ["Qui danse avec vous ?"]))


def test_ressemble():
    assert ressemble("Envie de bouger ?", "Envie de danser ce soir ?")
    assert not ressemble("Un pas, puis un autre", "Laissez la musique vous porter")


@pytest.mark.parametrize("activite", ACTIVITES.values(), ids=lambda a: a.code)
def test_textes_des_fiches_utilisables(activite):
    assert len(activite.pub_accroches) >= 10 and len(activite.pub_messages) >= 9
    for textes, lignes in ((activite.pub_accroches, 2), (activite.pub_messages, 3)):
        for texte in textes:
            assert couper(texte, lignes), texte
            assert not ecarts(texte), texte


# --- Conversation avec le modèle ---

def test_trois_idees_du_premier_coup(ollama):
    ia, recues = ollama(reponse(*IDEES))
    assert ia.prete()
    textes = ia.proposer(BIEN_ETRE, ["bleu", "rouge", "violet"], MESSAGES, ["Déjà vue"], alea=random.Random(1))
    assert [" ".join(a) for a, _ in textes] == [a for a, _ in IDEES]
    assert textes[0][1] == ["Deuxième message."]
    assert len(recues) == 1
    demande = recues[0]["messages"][1]["content"]
    assert "Déjà vue" in demande and "Ambiance : rouge" in demande and "Nouveau en" not in demande
    assert "2) Deuxième message." in demande


def test_la_seconde_accroche_remplace_la_premiere(ollama):
    ia, recues = ollama(reponse(("Un cours gratuit", "Et hop, on danse !"), *IDEES[1:]))
    textes = ia.proposer(BIEN_ETRE, ["a", "b", "c"], MESSAGES, [])
    assert textes[0][0] == ["Et hop, on danse !"] and len(recues) == 1


def test_seule_l_idee_refusee_est_redemandee(ollama):
    mauvaise = ("Un cours offert", "Un cours gratuit")
    ia, recues = ollama(reponse(IDEES[0], mauvaise, IDEES[2]), reponse(IDEES[1], premiere=2))
    textes = ia.proposer(BIEN_ETRE, ["a", "b", "c"], MESSAGES, [])
    assert " ".join(textes[1][0]) == IDEES[1][0]
    assert recues[1]["format"]["required"] == ["idee2"] and "Gratuit" in recues[1]["messages"][-1]["content"]


def test_accroches_qui_commencent_pareil(ollama):
    pareilles = ("On oublie sa journée", "On chante un peu, aussi")
    ia, recues = ollama(reponse(IDEES[0], pareilles, IDEES[2]), reponse(IDEES[1], premiere=2))
    ia.proposer(BIEN_ETRE, ["a", "b", "c"], MESSAGES, [])
    assert "un autre mot que « On »" in recues[1]["messages"][-1]["content"]


def test_idee_toujours_refusee_ou_illisible(ollama):
    ia, _ = ollama(reponse(IDEES[0], (IDEES[0][0],) * 2, IDEES[2]), "pas du JSON")
    textes = ia.proposer(BIEN_ETRE, ["a", "b", "c"], MESSAGES, [])
    assert textes[0] and textes[1] is None and textes[2]


def test_ia_arretee(ollama):
    with pytest.raises(IAIndisponible):
        ollama()[0].proposer(BIEN_ETRE, ["a"], [["Un message."]], [])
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
    assert len({i["variante"]["scene"] for i in r["idees"]}) == 3
    assert len({i["musique"] for i in r["idees"]}) == 3
    assert len({" ".join(i["accroche"]) for i in r["idees"]}) == 3


def test_idees_completees_par_les_fiches(generateur, ollama):
    ia, _ = ollama(reponse(IDEES[0], (IDEES[0][0],) * 2, IDEES[2]), "pas du JSON")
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


def test_le_texte_le_plus_ancien_revient_en_premier():
    alea = random.Random(1)
    assert idees.moins_utilises(["a", "b", "c"], ["B", "a", "c"], alea) == ["c", "a", "b"]
    assert idees.moins_utilises(["a", "b", "c"], ["a", "b"], alea)[0] == "c"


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


# --- Gemini, avec l'IA locale en secours ---

@pytest.fixture
def gemini(monkeypatch):
    recues = []

    def lancer(*reponses):
        reste = list(reponses)

        def ouvrir(requete, timeout):
            recues.append((requete, json.loads(requete.data)))
            if not reste:
                raise urllib.error.HTTPError(requete.full_url, 429, "Too Many Requests", {}, None)
            return io.BytesIO(json.dumps({"steps": [
                {"type": "thought", "content": [{"type": "text", "text": "hum"}]},
                {"type": "model_output", "content": [{"type": "text", "text": json.dumps(reste.pop(0))}]}]}).encode())

        ia = IAGemini(ReglagesGemini("cle-secrete"))
        monkeypatch.setattr(ia, "_ouvrir", ouvrir)
        return ia, recues

    return lancer


def test_gemini_ecrit_et_corrige(gemini):
    ia, recues = gemini(reponse(IDEES[0], ("Cours à 10 € seulement",) * 2, IDEES[2]), {"idee2": reponse(*IDEES)["idee2"]})
    assert all(ia.proposer(BIEN_ETRE, ["a", "b", "c"], MESSAGES, []))
    requete, corps = recues[0]
    assert requete.get_header("X-goog-api-key") == "cle-secrete" and "cle-secrete" not in requete.full_url
    assert corps["model"] == "gemini-helium" and corps["store"] is False
    assert "seulement" in recues[1][1]["input"] and "À corriger" in recues[1][1]["input"]  # tout l'échange repart


def test_gemini_en_panne_puis_ia_locale(gemini, ollama, generateur, capsys):
    en_ligne, _ = gemini()
    locale, _ = ollama(reponse(*IDEES))
    r = idees.proposer(generateur, Equipe(en_ligne, locale), BIEN_ETRE, "neon")
    assert r["ia"]
    assert "429" in (erreur := capsys.readouterr().err) and "cle-secrete" not in erreur


def test_cle_gemini(tmp_path, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    config, cle = RACINE / "config" / "ia.toml", tmp_path / "gemini.key"
    assert not IAGemini(lire_reglages_gemini(config, cle)).prete()
    cle.write_text("abc\n")
    reglages = lire_reglages_gemini(config, cle)
    assert reglages.cle == "abc" and "abc" not in repr(reglages)
