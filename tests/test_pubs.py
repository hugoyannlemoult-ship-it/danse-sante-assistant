"""Le planning de l'année, et le parcours : ma vidéo, un son, validation, envoi."""

import json
import subprocess
import threading
from datetime import date, datetime
from http.server import ThreadingHTTPServer

import pytest

from assistant import musiques, son
from assistant.config import charger_activites
from assistant.modeles import Publication, Reseau, Statut
from assistant.montage import ffmpeg_disponible, lire_infos
from assistant.publication import DiffuseurSimulation, EchecEnvoi
from assistant.pubs import Pubs, charger_plan
from assistant.textes import controler, rediger
from assistant.validation import ActionImpossible
from assistant.videotheque import Videotheque
from assistant.web import fabrique_gestionnaire
from test_conseils import MP4, TOUT_VERIFIE, demander
from test_planification import ACTIVITES
from test_web import _calculer

ACTIVITES_LUES = charger_activites(ACTIVITES)
PLAN = charger_plan(ACTIVITES_LUES)
NOEL = datetime(2026, 12, 23, 10, 0)  # un mercredi
avec_ffmpeg = pytest.mark.skipif(not ffmpeg_disponible(), reason="FFmpeg absent")


@pytest.fixture
def pubs(tmp_path):
    videos = Videotheque(tmp_path / "videos")
    return Pubs(tmp_path / "pubs", videos, DiffuseurSimulation(tmp_path / "journal.jsonl", videos))


def deposer(pubs, contenu=MP4):
    import io
    return pubs.videos.ajouter("ma pub.mp4", io.BytesIO(contenu), len(contenu))["id"]


def preparer(pubs, code="noel", musique="aucune", jour="2026-12-27", heure="20:00", reseaux=("facebook",), **m):
    return pubs.preparer(code, {
        "video": deposer(pubs), "musique": {"type": musique, **m},
        "envois": [{"reseau": r, "jour": jour, "heure": heure, "texte": "On danse ?"} for r in reseaux]}, ACTIVITES_LUES, NOEL)


def poster(url, corps):
    return demander(url, json.dumps(corps).encode())


def statut(pubs, ident):
    return next(p for p in pubs.passages(ACTIVITES_LUES) if p.repere == ident).statut


# --- Le planning ---------------------------------------------------------------------------------

def test_huit_pubs_couvrent_l_annee():
    pubs = PLAN.pubs.values()
    assert len(pubs) == 8
    assert {m for p in pubs for m in p.mois} == set(range(1, 13))
    for mois in range(1, 10):  # une assise et une debout par trimestre
        assert {p.posture for p in pubs if mois in p.mois} == {"Assise", "Debout"}
    assert [p.nom for p in pubs if 10 in p.mois] == ["Halloween"]


def test_textes_conformes_et_sans_date():
    for pub in PLAN.pubs.values():
        assert set(pub.maison) <= set(musiques.catalogue()) and pub.recherches
        for t in pub.textes:
            for r in (Reseau.FACEBOOK, Reseau.INSTAGRAM):
                p = rediger(Publication(date(2027, 1, 1), r, pub.activite, t["accroche"], "", "", "",
                                        developpement=t["texte"]), ACTIVITES_LUES)
                assert controler(p) == [], pub.nom
            assert not any(c.isdigit() for c in t["accroche"] + t["texte"])


def test_periode_en_cours_ou_prochaine():
    assert PLAN.pubs["noel"].periode(date(2026, 12, 23)) == (date(2026, 11, 1), date(2026, 12, 31))
    assert PLAN.pubs["nuit-assise"].periode(date(2026, 12, 23)) == (date(2027, 1, 1), date(2027, 3, 31))
    assert PLAN.pubs["halloween"].periode(date(2027, 10, 31))[0] == date(2027, 10, 1)


def test_occasions_a_la_bonne_date():
    o = PLAN.occasions
    assert o["grands-meres"].jour(2027) == date(2027, 3, 7)
    assert o["musique"].jour(2027) == date(2027, 6, 21)
    assert [x.code for x, _ in PLAN.occasions_de(PLAN.pubs["nuit-debout"], date(2027, 3, 7))] == ["grands-meres"]
    assert PLAN.occasions_de(PLAN.pubs["nuit-debout"], date(2027, 3, 8)) == []


# --- Les propositions ------------------------------------------------------------------------------

def test_propose_un_bon_soir_puis_espace_les_passages(pubs):
    p = pubs.proposer("noel", ACTIVITES_LUES, maintenant=NOEL)
    assert p["reseaux"]["facebook"]["jour"] == "2026-12-26" and p["reseaux"]["facebook"]["heure"] == "20:00"
    assert p["maison"][0] == "valse-lente"

    en_mars = datetime(2027, 3, 1, 9)
    premier = pubs.proposer("nuit-debout", ACTIVITES_LUES, maintenant=en_mars)["reseaux"]["facebook"]
    pubs.preparer("nuit-debout", {"video": deposer(pubs), "musique": {"type": "aucune"},
                                  "envois": [{"reseau": "facebook", **premier}]}, ACTIVITES_LUES, en_mars)
    second = pubs.proposer("nuit-debout", ACTIVITES_LUES, maintenant=en_mars)["reseaux"]["facebook"]
    ecart = date.fromisoformat(second["jour"]) - date.fromisoformat(premier["jour"])
    assert ecart.days >= PLAN.ecart_meme_pub and second["texte"] != premier["texte"]
    autre = pubs.proposer("nuit-assise", ACTIVITES_LUES, maintenant=en_mars)["reseaux"]["facebook"]
    assert (date.fromisoformat(autre["jour"]) - date.fromisoformat(premier["jour"])).days >= PLAN.ecart_jours


def test_dernier_soir_de_la_periode(pubs):
    p = pubs.proposer("noel", ACTIVITES_LUES, maintenant=datetime(2026, 12, 31, 23, 0))
    assert p["reseaux"]["facebook"]["jour"] == "2027-01-01"


def test_occasion_change_le_texte_et_la_date(pubs):
    p = pubs.proposer("printemps-debout", ACTIVITES_LUES, occasion="musique", maintenant=datetime(2027, 4, 2))
    assert p["reseaux"]["instagram"]["jour"] == "2027-06-21"
    assert "fête de la musique" in p["reseaux"]["instagram"]["texte"]


def test_pub_ou_date_refusee(pubs):
    with pytest.raises(ActionImpossible, match="pas dans le planning"):
        pubs.proposer("inconnue", ACTIVITES_LUES)
    with pytest.raises(ActionImpossible, match="déjà passé"):
        preparer(pubs, jour="2026-12-20")
    with pytest.raises(ActionImpossible, match="Heure invalide"):
        preparer(pubs, heure="25:00")
    with pytest.raises(ActionImpossible, match="au moins un réseau"):
        preparer(pubs, reseaux=())


# --- Validation puis envoi ---------------------------------------------------------------------------

def test_rien_ne_part_sans_validation(pubs):
    ident, = preparer(pubs)
    apres = datetime(2026, 12, 27, 20, 1)
    assert pubs.envoyer_les_prets(ACTIVITES_LUES, apres) == 0  # R1
    with pytest.raises(ActionImpossible, match="À vérifier"):  # R3
        pubs.agir(ident, "valider", {"verifications": ["images"]}, ACTIVITES_LUES, NOEL)
    pubs.agir(ident, "valider", TOUT_VERIFIE, ACTIVITES_LUES, NOEL)
    assert pubs.envoyer_les_prets(ACTIVITES_LUES, datetime(2026, 12, 27, 19, 59)) == 0  # pas avant l'heure
    assert pubs.envoyer_les_prets(ACTIVITES_LUES, apres) == 1
    assert statut(pubs, ident) is Statut.PUBLIEE
    assert pubs.envoyer_les_prets(ACTIVITES_LUES, apres) == 0  # une seule fois


def test_modifier_demande_une_nouvelle_validation(pubs):
    ident, = preparer(pubs)
    pubs.agir(ident, "valider", TOUT_VERIFIE, ACTIVITES_LUES, NOEL)
    pubs.agir(ident, "modifier", {"jour": "2026-12-28", "heure": "19:00", "texte": "Un autre texte"}, ACTIVITES_LUES, NOEL)
    p, = pubs.passages(ACTIVITES_LUES)
    assert (p.statut, p.jour, p.heure, p.texte) == (Statut.MODIFIEE, date(2026, 12, 28), "19:00", "Un autre texte")  # R2
    assert p.video and p.musique
    assert pubs.envoyer_les_prets(ACTIVITES_LUES, datetime(2026, 12, 28, 19, 1)) == 0


def test_texte_interdit_bloque_la_validation(pubs):
    ident, = preparer(pubs)
    pubs.agir(ident, "modifier", {"jour": "2026-12-27", "heure": "20:00", "texte": "Cours à 10 €"}, ACTIVITES_LUES, NOEL)
    with pytest.raises(ActionImpossible, match="Prix"):
        pubs.agir(ident, "valider", TOUT_VERIFIE, ACTIVITES_LUES, NOEL)


def test_publier_maintenant(pubs):
    ident, = preparer(pubs)
    pubs.agir(ident, "valider", {**TOUT_VERIFIE, "maintenant": True}, ACTIVITES_LUES, NOEL)
    assert pubs.reveil.is_set()
    pubs.envoyer_les_prets(ACTIVITES_LUES, NOEL)
    assert statut(pubs, ident) is Statut.PUBLIEE


def test_appli_fermee_a_l_heure_prevue(pubs):
    ident, = preparer(pubs)
    pubs.agir(ident, "valider", TOUT_VERIFIE, ACTIVITES_LUES, NOEL)
    pubs.envoyer_les_prets(ACTIVITES_LUES, datetime(2026, 12, 29, 9, 0))
    assert statut(pubs, ident) is Statut.EN_ECHEC
    assert "fermée" in pubs.pour_ecran(ACTIVITES_LUES)["passages"][0]["detail"]
    with pytest.raises(ActionImpossible, match="déjà passé"):  # il faut choisir un autre moment
        pubs.agir(ident, "valider", TOUT_VERIFIE, ACTIVITES_LUES, datetime(2026, 12, 29, 9, 0))


def test_envoi_interrompu_jamais_refait_tout_seul(pubs):
    class Coupure:
        nom = "simulation"
        appels = 0

        def envoyer(self, p):
            self.appels += 1
            raise KeyboardInterrupt  # l'ordinateur s'éteint pendant l'envoi

    pubs.diffuseur = Coupure()
    ident, = preparer(pubs)
    pubs.agir(ident, "valider", {**TOUT_VERIFIE, "maintenant": True}, ACTIVITES_LUES, NOEL)
    with pytest.raises(KeyboardInterrupt):
        pubs.envoyer_les_prets(ACTIVITES_LUES, NOEL)
    pubs.envoyer_les_prets(ACTIVITES_LUES, NOEL)
    assert pubs.diffuseur.appels == 1 and statut(pubs, ident) is Statut.EN_ECHEC


def test_un_echec_ne_bloque_pas_les_autres(pubs):
    class Capricieux:
        nom = "simulation"

        def envoyer(self, p):
            if p.reseau is Reseau.FACEBOOK:
                raise EchecEnvoi("Refusée")
            return "ok"

    pubs.diffuseur = Capricieux()
    a, b = preparer(pubs, reseaux=("facebook", "instagram"))
    for i in (a, b):
        pubs.agir(i, "valider", {**TOUT_VERIFIE, "maintenant": True}, ACTIVITES_LUES, NOEL)
    assert pubs.envoyer_les_prets(ACTIVITES_LUES, NOEL) == 2
    assert (statut(pubs, a), statut(pubs, b)) == (Statut.EN_ECHEC, Statut.PUBLIEE)


def test_validee_pendant_les_essais_ne_part_pas_vraiment(pubs):
    class Reel:
        nom = "réel"

        def envoyer(self, p):
            raise AssertionError("ne doit pas partir")

    ident, = preparer(pubs)
    pubs.agir(ident, "valider", TOUT_VERIFIE, ACTIVITES_LUES, NOEL)
    pubs.diffuseur = Reel()  # les comptes sont reliés entre-temps
    pubs.envoyer_les_prets(ACTIVITES_LUES, datetime(2026, 12, 27, 20, 1))
    assert statut(pubs, ident) is Statut.EN_ECHEC


def test_morceau_du_reseau_se_publie_a_la_main(pubs):
    ident, = preparer(pubs, musique="reseau", titre="Un tube")
    pubs.agir(ident, "valider", TOUT_VERIFIE, ACTIVITES_LUES, NOEL)
    assert pubs.envoyer_les_prets(ACTIVITES_LUES, datetime(2026, 12, 27, 20, 1)) == 0
    pubs.agir(ident, "fait", {}, ACTIVITES_LUES, NOEL)
    assert statut(pubs, ident) is Statut.PUBLIEE


# --- Le son --------------------------------------------------------------------------------------------

@avec_ffmpeg
def test_met_la_musique_dans_une_video_muette(pubs, tmp_path):
    muette = tmp_path / "muette.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=180x320:r=10:d=4", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(muette)], check=True)
    assert son.a_du_son(muette) is False
    video = deposer(pubs, muette.read_bytes())
    demande = {"video": video, "musique": {"type": "maison", "code": "valse-lente"},
               "envois": [{"reseau": "facebook", "jour": "2026-12-27", "heure": "20:00", "texte": "On danse ?"}]}
    pubs.preparer("noel", demande, ACTIVITES_LUES, NOEL)
    pubs.preparer("noel", demande, ACTIVITES_LUES, NOEL)
    assert len(pubs.videos.lister()) == 2  # la copie avec musique sert deux fois, l'original est gardé
    sortie = pubs.videos.chemin(pubs.passages(ACTIVITES_LUES)[0].video["id"])
    assert son.a_du_son(sortie) is True and abs(lire_infos(sortie).duree - 4) < 0.2


# --- Les pages -------------------------------------------------------------------------------------------

def test_parcours_par_le_serveur(pubs):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), fabrique_gestionnaire(_calculer, videos=pubs.videos, pubs=pubs))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    adresse = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        page = demander(adresse + "/")[1].decode()
        assert "Les pubs de l'année" in page and "{{" not in page
        assert "Mars 2027" in demander(adresse + "/calendrier")[1].decode()
        code, corps = demander(f"{adresse}/api/pubs/noel?video=&occasion=")
        assert code == 200 and set(json.loads(corps)["reseaux"]) == {"facebook", "instagram"}
        video = deposer(pubs)
        demande = {"video": video, "musique": {"type": "aucune"}, "envois": [
            {"reseau": "facebook", "jour": "2099-01-01", "heure": "20:00", "texte": "On danse ?"}]}
        code, corps = poster(adresse + "/api/pubs/noel/preparer", demande)
        etat = json.loads(corps)
        assert code == 200 and etat["simulation"] is True and len(etat["passages"]) == 1
        ident = etat["passages"][0]["id"]
        assert poster(f"{adresse}/api/passages/{ident}/valider", {"verifications": []})[0] == 400
        code, corps = poster(f"{adresse}/api/passages/{ident}/valider", TOUT_VERIFIE)
        assert json.loads(corps)["passages"][0]["statut"] == "validee"
        assert poster(f"{adresse}/api/passages/inconnu/valider", TOUT_VERIFIE)[0] == 400
        assert poster(adresse + "/api/pubs/noel/preparer", {**demande, "video": "../../secrets"})[0] == 404
    finally:
        srv.shutdown()
        srv.server_close()
