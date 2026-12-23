"""Envoi vers Facebook et Instagram, contre un faux serveur qui imite l'API de Meta."""

import io
import json
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest

from assistant.meta import DiffuseurMeta, Meta, echanger, ecrire_acces, lire_acces
from assistant.modeles import Publication, Reseau
from assistant.publication import DiffuseurSimulation, EchecEnvoi, choisir_diffuseur
from assistant.videotheque import Videotheque
from test_conseils import MP4

JETON = "jeton-secret"


@pytest.fixture
def faux(tmp_path):
    """Un faux Meta : `recu` garde les demandes, `reponses` remplace une réponse par (code, contenu)."""
    recu, reponses = [], {}

    class Faux(BaseHTTPRequestHandler):
        def repondre(self, methode):
            url = urlsplit(self.path)
            corps = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            depot = "upload" in url.path
            champs = {} if depot else {k: v[0] for k, v in parse_qs(corps.decode() or url.query).items()}
            recu.append((methode, url.path, champs, dict(self.headers), corps if depot else b""))
            fin = url.path.rsplit("/", 1)[1]
            cle = f"{fin}:{champs['upload_phase']}" if "upload_phase" in champs else "depot" if depot else fin
            code, contenu = reponses.get(cle) or (200, {
                "video_reels:start": {"video_id": "V1", "upload_url": f"{base}/video-upload/v27.0/V1"},
                "video_reels:finish": {"success": True},
                "V1": {"status": {"video_status": "ready", "publishing_phase": {"status": "complete"}}},
                "media": {"id": "C1", "uri": f"{base}/ig-api-upload/v27.0/C1"},
                "C1": {"status_code": "FINISHED"}, "media_publish": {"id": "M1"}, "depot": {"success": True},
                "access_token": {"access_token": "long"},
                "accounts": {"data": [{"id": "10", "name": "Danse Santé", "access_token": "jeton-page",
                                       "instagram_business_account": {"id": "20", "username": "dansesante"}}]},
            }[cle])
            octets = json.dumps(contenu).encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(octets)))
            self.end_headers()
            self.wfile.write(octets)

        def do_GET(self):  # noqa: N802
            self.repondre("GET")

        def do_POST(self):  # noqa: N802
            self.repondre("POST")

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Faux)
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    videos = Videotheque(tmp_path / "videos")
    fiche = videos.ajouter("pub.mp4", io.BytesIO(MP4), len(MP4))
    meta = Meta(JETON, graph=base, depot=base, attente=0.01, patience=0.05)
    diffuseur = DiffuseurMeta({"facebook": {"page_id": "10", "jeton_page": JETON}, "instagram": {"compte_id": "20"}},
                              tmp_path / "journal.jsonl", videos, meta)

    def pub(reseau, **plus):
        return Publication(date(2027, 1, 2), reseau, "loisir", "Pub", "", "", "", texte="On danse ?", heure="20:00",
                           video={"id": fiche["id"], "nom": "pub.mp4"}, **plus)
    yield type("F", (), {"recu": recu, "reponses": reponses, "diffuseur": diffuseur, "pub": staticmethod(pub),
                         "base": base, "journal": tmp_path / "journal.jsonl"})
    srv.shutdown()
    srv.server_close()


def test_reel_facebook(faux):
    assert "En ligne" in faux.diffuseur.envoyer(faux.pub(Reseau.FACEBOOK))
    debut, depot, fin, _ = faux.recu
    assert debut[1] == "/v27.0/10/video_reels" and debut[2]["upload_phase"] == "start"
    assert depot[4] == MP4 and depot[3]["Authorization"] == f"OAuth {JETON}"
    entetes = {k.lower(): v for k, v in depot[3].items()}
    assert (entetes["offset"], entetes["file_size"]) == ("0", str(len(MP4)))
    assert fin[2] == {"video_id": "V1", "upload_phase": "finish", "video_state": "PUBLISHED",
                      "description": "On danse ?", "access_token": JETON}
    journal = faux.journal.read_text(encoding="utf-8")
    assert '"mode": "réel"' in journal and JETON not in journal


def test_reel_instagram(faux):
    assert "Instagram" in faux.diffuseur.envoyer(faux.pub(Reseau.INSTAGRAM))
    assert [r[1].rsplit("/", 1)[1] for r in faux.recu] == ["media", "C1", "C1", "media_publish"]
    assert faux.recu[0][2]["upload_type"] == "resumable" and faux.recu[0][2]["caption"] == "On danse ?"
    assert faux.recu[1][4] == MP4 and faux.recu[3][2]["creation_id"] == "C1"


@pytest.mark.parametrize("etat", ["ERROR", "IN_PROGRESS"])
def test_instagram_pas_pret_rien_n_est_publie(faux, etat):
    faux.reponses["C1"] = (200, {"status_code": etat})
    with pytest.raises(EchecEnvoi, match="Instagram"):
        faux.diffuseur.envoyer(faux.pub(Reseau.INSTAGRAM))
    assert not any(r[1].endswith("media_publish") for r in faux.recu) and not faux.journal.exists()


def test_erreurs_expliquees_sans_montrer_le_jeton(faux):
    faux.reponses["video_reels:start"] = (400, {"error": {"code": 190, "message": f"bad token {JETON}"}})
    with pytest.raises(EchecEnvoi, match="relier-reseaux"):
        faux.diffuseur.envoyer(faux.pub(Reseau.FACEBOOK))
    faux.reponses["video_reels:start"] = (400, {"error": {"code": 1, "message": f"boum {JETON}"}})
    with pytest.raises(EchecEnvoi, match="boum") as e:
        faux.diffuseur.envoyer(faux.pub(Reseau.FACEBOOK))
    assert JETON not in str(e.value)


def test_reponse_perdue_a_la_derniere_etape(faux):
    faux.reponses["video_reels:finish"] = (500, {"error": {"code": 2, "message": "panne"}})
    with pytest.raises(EchecEnvoi, match="avant de recommencer"):
        faux.diffuseur.envoyer(faux.pub(Reseau.FACEBOOK))


def test_le_jeton_ne_part_pas_ailleurs(faux):
    faux.reponses["video_reels:start"] = (200, {"video_id": "V1", "upload_url": "https://exemple.org/vol"})
    with pytest.raises(EchecEnvoi, match="inattendue"):
        faux.diffuseur.envoyer(faux.pub(Reseau.FACEBOOK))


def test_refuse_ce_que_l_api_ne_sait_pas_faire(faux):
    with pytest.raises(EchecEnvoi, match="à la main"):
        faux.diffuseur.envoyer(faux.pub(Reseau.FACEBOOK, musique={"type": "reseau", "titre": "Un tube"}))
    with pytest.raises(EchecEnvoi, match="YouTube"):
        faux.diffuseur.envoyer(faux.pub(Reseau.YOUTUBE))
    assert faux.recu == []


def test_relier_puis_activer(faux, tmp_path):
    page, = echanger("1", "s", "court", Meta(graph=faux.base, depot=faux.base))
    assert (page["page_id"], page["compte_id"], page["jeton_page"]) == ("10", "20", "jeton-page")
    fichier, videos = tmp_path / "secrets" / "reseaux.toml", Videotheque(tmp_path / "v")
    assert isinstance(choisir_diffuseur(fichier.parent, tmp_path / "j", videos), DiffuseurSimulation)
    ecrire_acces(fichier, page, envoi_reel=False)
    assert isinstance(choisir_diffuseur(fichier.parent, tmp_path / "j", videos), DiffuseurSimulation)
    ecrire_acces(fichier, page, envoi_reel=True)
    assert lire_acces(fichier)["instagram"]["compte_id"] == "20"
    assert isinstance(choisir_diffuseur(fichier.parent, tmp_path / "j", videos), DiffuseurMeta)
