"""Vidéos déjà prêtes, heure et musique conseillées, et leur effet sur la validation (R2)."""

import io
import json
import threading
import urllib.error
import urllib.request
from datetime import date
from http.server import ThreadingHTTPServer

import pytest

from assistant import conseils, musiques
from assistant.atelier import Introuvable
from assistant.config import charger_activites
from assistant.modeles import Reseau, Statut
from assistant.montage import ErreurMontage
from assistant.publication import DiffuseurSimulation, publier_le_jour
from assistant.validation import ActionImpossible, Registre, identifiant
from assistant.videotheque import Videotheque
from assistant.web import fabrique_gestionnaire
from test_planification import ACTIVITES
from test_web import _calculer

TOUT_VERIFIE = {"verifications": ["informations", "images", "musique"]}
IDENT = "2027-03-02-facebook"
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"image" * 100


@pytest.fixture
def registre(tmp_path):
    return Registre(tmp_path / "decisions.json")


@pytest.fixture
def videos(tmp_path):
    return Videotheque(tmp_path / "videos")


def trouver(registre, ident):
    return next(p for p in registre.appliquer(_calculer()[0]) if identifiant(p) == ident)


# --- Conseils ------------------------------------------------------------------------------------

def test_reperes_complets():
    r = conseils.reperes()
    assert r.sources and "pas encore" in r.avertissement
    assert all(len(jours) == 7 for jours in r.creneaux.values())
    activites = charger_activites(ACTIVITES)
    assert set(r.musique) == set(activites)
    for c in r.musique.values():
        assert c["recherches"] and set(c["maison"]) <= set(musiques.catalogue())


def test_heure_selon_le_jour_et_le_report(registre):
    p = trouver(registre, IDENT)  # un mardi
    assert conseils.heure(p) == "19:00"
    registre.decider(p, "reporter", {"date": "2027-03-06"})  # un samedi
    assert conseils.heure(trouver(registre, IDENT)) == "20:00"


def test_annonce_le_jour_meme_avant_l_evenement(registre):
    p = trouver(registre, IDENT)
    p.limite = p.jour
    assert conseils.heure(p) == "09:00"


def test_musique_conseillee_stable_et_variee(registre):
    pubs = registre.appliquer(_calculer()[0])
    choix = [conseils.musique_conseillee(p) for p in pubs]
    assert choix == [conseils.musique_conseillee(p) for p in pubs]
    assert all(c["recherche"] and c["maison"] for c in choix)
    bien_etre = {c["recherche"] for p, c in zip(pubs, choix) if p.activite == "bien_etre"}
    assert len(bien_etre) > 1


def test_conseils_du_mois():
    conseil = conseils.du_mois(_calculer()[0])
    assert "Facebook : essayez le dimanche à 20 h à la place du jeudi" in conseil[0]
    assert len(conseil) == 2  # YouTube publie déjà le dimanche


def test_heure_lisible():
    assert (conseils.heure_lisible("19:00"), conseils.heure_lisible("08:30")) == ("19 h", "8 h 30")


# --- Préparer une publication --------------------------------------------------------------------

def test_choisir_heure_et_musique(registre):
    registre.decider(trouver(registre, IDENT), "preparer",
                     {"heure": "18:30", "musique": {"type": "reseau", "titre": "  La valse   d'Amélie "}})
    p = trouver(registre, IDENT)
    assert (p.heure, p.musique["titre"], p.statut) == ("18:30", "La valse d'Amélie", Statut.PROPOSEE)
    registre.decider(p, "preparer", {"heure": "19:00", "musique": {"type": "maison", "code": "valse-lente"}})
    p = trouver(registre, IDENT)
    assert p.heure == "" and p.musique["titre"] == "Valse lente"  # heure conseillée : elle suivra un report


@pytest.mark.parametrize("demande", [
    {"heure": "25:00"}, {"heure": ""}, {"heure": "19:00", "musique": {"type": "reseau", "titre": " "}},
    {"heure": "19:00", "musique": {"type": "maison", "code": "../secrets"}},
    {"heure": "19:00", "musique": {"type": "autre"}}, {"heure": "19:00", "musique": "valse"},
])
def test_choix_invalides(registre, demande):
    with pytest.raises(ActionImpossible):
        registre.decider(trouver(registre, IDENT), "preparer", demande)


def test_tout_changement_apres_validation_est_a_revalider(registre):
    """R2 : la vidéo, l'heure et la musique comptent autant que le texte."""
    video = {"id": "a" * 16, "nom": "pub.mp4"}
    for action, demande in (("video", {"video": video}), ("preparer", {"heure": "18:00"}), ("video", {"video": None})):
        registre.decider(trouver(registre, IDENT), "valider", TOUT_VERIFIE)
        registre.decider(trouver(registre, IDENT), action, demande)
        assert trouver(registre, IDENT).statut is Statut.MODIFIEE


def test_enregistrer_sans_rien_changer_garde_la_validation(registre):
    registre.decider(trouver(registre, IDENT), "valider", TOUT_VERIFIE)
    registre.decider(trouver(registre, IDENT), "preparer", {"heure": "19:00", "musique": None})
    assert trouver(registre, IDENT).statut is Statut.VALIDEE
    assert len(registre.historique(IDENT)) == 1


def test_youtube_demande_une_video(registre):
    ident = next(identifiant(p) for p in _calculer()[0] if p.reseau is Reseau.YOUTUBE)
    with pytest.raises(ActionImpossible, match="YouTube"):
        registre.decider(trouver(registre, ident), "valider", TOUT_VERIFIE)
    registre.decider(trouver(registre, ident), "video", {"video": {"id": "a" * 16, "nom": "pub.mp4"}})
    registre.decider(trouver(registre, ident), "valider", TOUT_VERIFIE)
    assert trouver(registre, ident).statut is Statut.VALIDEE


# --- Vidéothèque et publication --------------------------------------------------------------------

def test_deposer_une_video(videos):
    v = videos.ajouter("Pub de mars.mp4", io.BytesIO(MP4), len(MP4))
    assert videos.chemin(v["id"]).read_bytes() == MP4 and videos.lister() == [v]


@pytest.mark.parametrize("contenu, taille", [(b"bonjour, je suis un texte", 25), (MP4, len(MP4) + 5), (b"", 0)])
def test_depot_refuse_sans_rien_laisser(videos, contenu, taille):
    with pytest.raises(ErreurMontage):
        videos.ajouter("x.mp4", io.BytesIO(contenu), taille)
    assert list(videos.racine.iterdir()) == []


def test_identifiant_piege(videos):
    for ident in ("../../secrets", "a" * 16, ""):
        with pytest.raises(Introuvable):
            videos.chemin(ident)


def test_journal_et_video_disparue(registre, videos, tmp_path):
    v = videos.ajouter("pub.mp4", io.BytesIO(MP4), len(MP4))
    diffuseur = DiffuseurSimulation(tmp_path / "j", videos)
    for ident in (IDENT, "2027-03-04-facebook"):
        registre.decider(trouver(registre, ident), "video", {"video": v})
        registre.decider(trouver(registre, ident), "valider", TOUT_VERIFIE)
    publier_le_jour(registre.appliquer(_calculer()[0]), registre, diffuseur, date(2027, 3, 2))
    ligne = json.loads((tmp_path / "j").read_text(encoding="utf-8"))
    assert (ligne["heure"], ligne["video"], ligne["mode"]) == ("19:00", "pub.mp4", "simulation")
    videos.chemin(v["id"]).unlink()
    r = publier_le_jour(registre.appliquer(_calculer()[0]), registre, diffuseur, date(2027, 3, 4))
    assert "Vidéo introuvable" in r.echecs[0][1]


# --- Par le serveur web ----------------------------------------------------------------------------

@pytest.fixture
def serveur(registre, videos, tmp_path):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), fabrique_gestionnaire(
        _calculer, registre=registre, diffuseur=DiffuseurSimulation(tmp_path / "j", videos), videos=videos))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def demander(url, corps=None, entetes=None):
    requete = urllib.request.Request(url, corps, {"X-Assistant": "1"} if entetes is None else entetes)
    try:
        with urllib.request.urlopen(requete) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_parcours_par_le_web(serveur):
    v = json.loads(demander(serveur + "/api/videos?nom=Pub%20de%20mars.mp4", MP4)[1])
    assert v["nom"] == "Pub de mars.mp4"
    code, corps = demander(f"{serveur}/api/publications/{IDENT}/video", json.dumps({"video": v["id"]}).encode())
    p = json.loads(corps)["publication"]
    assert code == 200 and p["video"] == {"id": v["id"], "nom": v["nom"]}
    assert demander(f"{serveur}/api/videos/{v['id']}", entetes={"Range": "bytes=4-7"}) == (206, b"ftyp")
    assert [x["id"] for x in json.loads(demander(serveur + "/api/videos")[1])] == [v["id"]]


def test_refus_par_le_web(serveur):
    assert demander(serveur + "/api/videos?nom=x", MP4, {})[0] == 403  # demande d'un autre site
    assert demander(serveur + "/api/videos?nom=x", b"pas une video")[0] == 400
    assert demander(serveur + "/api/videos/" + "a" * 16)[0] == 404
    # On ne peut choisir qu'une vidéo déposée dans l'appli.
    assert demander(f"{serveur}/api/publications/{IDENT}/video", json.dumps({"video": "a" * 16}).encode())[0] == 400


def test_plus_de_generation_dans_l_appli(serveur):
    page = demander(serveur + "/")[1].decode()
    assert "Créer une pub" not in page and "Ajouter la vidéo" in page
    assert demander(serveur + "/creer")[0] == 404
