"""Générer une pub à partir d'un style, avec un faux moteur de rendu (rapide, sans navigateur)."""

import json
import shutil
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from assistant import generation
from assistant.generation import ErreurGeneration, Generateur
from assistant.web import fabrique_gestionnaire
from test_web import _calculer

FAUX_MOTEUR = """
import fs from 'node:fs'; import path from 'node:path';
const a = process.argv.slice(2), style = a[0], sortie = a[a.indexOf('--sortie') + 1];
const textes = JSON.parse(fs.readFileSync(a[a.indexOf('--textes') + 1], 'utf8'));
if (textes.accroche[0] === 'PANNE') { console.error('moteur en panne'); process.exit(1); }
fs.writeFileSync(path.join(sortie, style + '.mp4'), 'video:' + JSON.stringify(textes) + ' args:' + a.join(' '));
"""

DEMANDE = {"style": "neon", "activite": "Danse Bien-être", "accroche": "Envie de bouger,\nsans pression ?",
           "message": ["Chacun avance", "à son rythme."], "contact": "Contactez Christelle"}

DOSSIER_STYLES = Path(__file__).resolve().parent.parent / "videos" / "styles"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js absent")


@pytest.fixture
def generateur(tmp_path, monkeypatch):
    styles = tmp_path / "styles"
    (styles / "node_modules").mkdir(parents=True)
    (styles / "rendre.mjs").write_text(FAUX_MOTEUR)
    vrai_which = shutil.which
    monkeypatch.setattr(generation.shutil, "which", lambda p: "/bin/" + p if p == "ffmpeg" else vrai_which(p))
    return Generateur(tmp_path / "generations", styles, demarrer=False, logo=lambda: None)


def test_manques_signales(tmp_path):
    g = Generateur(tmp_path / "g", tmp_path / "rien", demarrer=False)
    assert any("styles" in m for m in g.manques())
    with pytest.raises(ErreurGeneration, match="Il manque"):
        g.demander(DEMANDE)


@pytest.mark.parametrize("modif, message", [
    ({"style": "inconnu"}, "style"),
    ({"accroche": ""}, "au moins une ligne"),
    ({"message": "a\nb\nc\nd"}, "3 lignes"),
    ({"message": "Une ligne beaucoup trop longue pour la vidéo"}, "coupez"),
    ({"message": "Premier cours gratuit"}, "Gratuit"),
])
def test_demandes_refusees(generateur, modif, message):
    with pytest.raises(ErreurGeneration, match=message):
        generateur.demander({**DEMANDE, **modif})


def test_fabrication_puis_validation(generateur):
    g = generateur.demander(DEMANDE)
    assert g["etat"] == "en_attente"
    generateur.fabriquer(g["id"])
    g = generateur.lire(g["id"])
    assert g["etat"] == "prete", g["erreur"]
    contenu = generateur.video(g["id"]).read_text()
    assert "Envie de bouger," in contenu and "dansesante.fr" in contenu
    assert not list(generateur.styles.glob(".textes-*"))  # fichier temporaire effacé
    with pytest.raises(ErreurGeneration, match="vérifier"):
        generateur.decider(g["id"], "valider", {"verifications": ["images"]})
    g = generateur.decider(g["id"], "valider", {"verifications": ["informations", "images", "musique"]})
    assert g["etat"] == "validee"


def test_styles_lus_dans_styles_json(generateur):
    assert set(generateur.liste_styles()) == set(generation.STYLES)  # pas de styles.json : secours
    (generateur.styles / "apercus").mkdir()
    (generateur.styles / "apercus" / "aquarelle.jpg").write_bytes(b"jpg")
    (generateur.styles / "styles.json").write_text(json.dumps([
        {"code": "aquarelle", "nom": "Aquarelle", "description": "Couleurs qui coulent", "duree_rendu_s": 150},
        {"code": "neon", "nom": "Néons", "duree_rendu_s": 20},
        {"code": "../piege", "nom": "Piège"},
    ]), encoding="utf-8")
    styles = generateur.liste_styles()
    assert list(styles) == ["aquarelle", "neon"]
    assert styles["aquarelle"]["nom"] == "Aquarelle (environ 2 min)" and styles["aquarelle"]["apercu"]
    assert styles["neon"]["nom"] == "Néons (environ 20 s)" and not styles["neon"]["apercu"]
    with pytest.raises(ErreurGeneration, match="style"):
        generateur.demander({**DEMANDE, "style": "lucioles"})  # plus proposé
    assert generateur.demander({**DEMANDE, "style": "aquarelle"})["nom_style"] == "Aquarelle (environ 2 min)"


def test_logo_transmis_au_moteur_qui_le_gere(generateur, tmp_path):
    logo = tmp_path / "logo.png"
    logo.write_bytes(b"png")
    generateur.logo = lambda: logo
    g = generateur.demander(DEMANDE)
    generateur.fabriquer(g["id"])
    assert "--logo" not in generateur.video(g["id"]).read_text()  # ancien moteur : option inconnue
    (generateur.styles / "styles.json").write_text('[{"code": "neon", "nom": "Néons"}]')
    g = generateur.demander(DEMANDE)
    generateur.fabriquer(g["id"])
    assert f"--logo {logo.resolve()}" in generateur.video(g["id"]).read_text()


def test_musique_choisie(generateur, monkeypatch):
    with pytest.raises(ErreurGeneration, match="musique"):
        generateur.demander({**DEMANDE, "musique": "valse-lente"})  # ancien moteur : option inconnue
    (generateur.styles / "styles.json").write_text('[{"code": "neon", "nom": "Néons"}]')
    with pytest.raises(ErreurGeneration, match="musique"):
        generateur.demander({**DEMANDE, "musique": "../../secret"})

    def preparer(code, duree, dossier):
        assert (code, duree) == ("valse-lente", 13.5)
        (dossier / "m.wav").write_bytes(b"wav")
        return dossier.resolve() / "m.wav"

    monkeypatch.setattr(generation.musiques, "preparer", preparer)
    g = generateur.demander({**DEMANDE, "musique": "valse-lente"})
    generateur.fabriquer(g["id"])
    assert "--musique" in generateur.video(g["id"]).read_text()
    assert not (generateur.racine / g["id"] / "m.wav").exists()
    # Une demande enregistrée avant l'arrivée des musiques se fabrique toujours.
    monkeypatch.setattr(generation.musiques, "numpy_disponible", lambda: True)
    g = generateur.demander(DEMANDE)
    generateur._ecrire({k: v for k, v in g.items() if k != "musique"})
    generateur.fabriquer(g["id"])
    assert "--musique" not in generateur.video(g["id"]).read_text()


def test_sans_numpy_la_valse_enregistree_remplace_la_musique_du_style(generateur, monkeypatch):
    (generateur.styles / "styles.json").write_text('[{"code": "neon", "nom": "Néon"}]')
    monkeypatch.setattr(generation.musiques, "numpy_disponible", lambda: False)
    g = generateur.demander(DEMANDE)
    generateur.fabriquer(g["id"])
    assert "valse-lente.mp3" in generateur.video(g["id"]).read_text()
    assert generation.musiques.ecoute("valse-lente").is_file()  # le MP3 du catalogue n'est pas effacé


def test_echec_du_moteur_signale(generateur):
    g = generateur.demander({**DEMANDE, "accroche": "PANNE"})
    generateur.fabriquer(g["id"])
    g = generateur.lire(g["id"])
    assert g["etat"] == "echec" and "panne" in g["erreur"]


def test_deux_pubs_du_meme_style_different(generateur):
    shutil.copy(DOSSIER_STYLES / "variantes.json", generateur.styles)
    pubs = [generateur.demander(DEMANDE) for _ in range(6)]
    for g, suivante in zip(pubs, pubs[1:]):
        differents = [d for d in ("teinte", "scene", "vedette", "pas") if g["variante"][d] != suivante["variante"][d]]
        assert len(differents) >= 3
    generateur.fabriquer(pubs[0]["id"])
    assert f"--variante .variante-{pubs[0]['id']}.json" in generateur.video(pubs[0]["id"]).read_text()
    assert not list(generateur.styles.glob(".variante-*"))  # fichier temporaire effacé


def test_variante_choisie_et_danse_assise(generateur):
    shutil.copy(DOSSIER_STYLES / "variantes.json", generateur.styles)
    choix = {"teinte": "rouge", "scene": "ronde", "vedette": "paul", "pas": "../piege", "graine": "x"}
    g = generateur.demander({**DEMANDE, "activite": "Danse Assise", "variante": choix})
    v = g["variante"]
    assert (v["teinte"], v["scene"], v["vedette"], v["assis"]) == ("rouge", "ronde", "paul", "tous")
    assert v["pas"] != "../piege" and isinstance(v["graine"], int)
    assert generateur.demander(DEMANDE)["variante"]["assis"] == "un"


def test_musique_automatique(generateur):
    (generateur.styles / "styles.json").write_text('[{"code": "neon", "nom": "Néons"}]')
    musiques = [generateur.demander({**DEMANDE, "musique": "auto"})["musique"] for _ in range(4)]
    assert len(set(musiques)) == 4 and "ligne-assise" not in musiques


def test_style_retire_echoue_proprement(generateur):
    g = generateur.demander(DEMANDE)
    generateur._ecrire({**g, "style": "popup"})
    generateur.fabriquer(g["id"])
    assert "plus proposé" in generateur.lire(g["id"])["erreur"]


def test_reprise_apres_redemarrage(generateur):
    g = generateur.demander(DEMANDE)
    repris = Generateur(generateur.racine, generateur.styles, demarrer=False)
    assert repris._file.get_nowait() == g["id"]


def test_par_le_web(generateur):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), fabrique_gestionnaire(_calculer, generateur=generateur))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        with urllib.request.urlopen(url + "/creer") as r:
            page = r.read().decode()
        assert "Générer une pub" in page and "Papier et lumière" in page
        assert "{{" not in page and 'href="/creer" aria-current="page"' in page
        apercus = generateur.styles / "apercus"
        apercus.mkdir()
        (apercus / "neon.jpg").write_bytes(b"image")
        with urllib.request.urlopen(url + "/apercus/neon.jpg") as r:
            assert r.headers.get_content_type() == "image/jpeg" and r.read() == b"image"
        for absent in ("/apercus/inconnu.jpg", "/apercus/../rendre.jpg"):
            with pytest.raises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(url + absent)
            assert e.value.code == 404
        req = urllib.request.Request(url + "/api/generations", json.dumps(DEMANDE).encode(),
                                     {"Content-Type": "application/json", "X-Assistant": "1"}, method="POST")
        with urllib.request.urlopen(req) as r:
            ident = json.loads(r.read())["id"]
        generateur.fabriquer(ident)
        with urllib.request.urlopen(url + f"/api/generations/{ident}/video") as r:
            assert r.headers.get_content_type() == "video/mp4"
    finally:
        srv.shutdown()
        srv.server_close()
