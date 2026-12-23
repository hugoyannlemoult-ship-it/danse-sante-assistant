"""Montage : le choix des plans se teste sans FFmpeg, la fabrication avec de vraies vidéos générées."""

import json
import subprocess

import pytest

from assistant.montage import (DUREE_FIN, RYTHMES, ErreurMontage, InfosVideo, Mesure, Plan, Reglages,
                               choisir_plans, ecrire_textes, ffmpeg_disponible, lire_infos,
                               lire_mesures, monter, _carton_fin)

avec_ffmpeg = pytest.mark.skipif(not ffmpeg_disponible(), reason="FFmpeg absent")


def mesures(duree, mouvement=lambda t: 5.0, lumiere=lambda t: 120.0):
    return [Mesure(i / 4, mouvement(i / 4), lumiere(i / 4), 4.0) for i in range(int(duree * 4))]


def duree_film(plans, reglages):
    return sum(p.duree - RYTHMES[reglages.rythme][1] for p in plans) + DUREE_FIN


@pytest.mark.parametrize("rythme", RYTHMES)
@pytest.mark.parametrize("cible", [20, 25, 30])
@pytest.mark.parametrize("durees", [[60], [18.5], [12, 9], [3, 4, 5, 6, 7], [2.5] * 12, [40, 2, 300], [8] * 20])
def test_duree_toujours_entre_20_et_30_s(durees, cible, rythme):
    reglages = Reglages(duree=cible, rythme=rythme)
    plans = choisir_plans(durees, [mesures(d) for d in durees], reglages)
    assert 19.9 <= duree_film(plans, reglages) <= cible + 0.1
    for i, p in enumerate(plans):
        assert p.debut >= 0 and p.debut + p.duree <= durees[p.video] + 0.01
        for q in plans[i + 1:]:  # aucun passage montré deux fois
            assert p.video != q.video or p.debut + p.duree <= q.debut + 0.01 or q.debut + q.duree <= p.debut + 0.01


def test_garde_le_mouvement_et_evite_le_noir():
    calme_puis_danse = mesures(60, mouvement=lambda t: 6.0 if 30 <= t < 56 else 0.2)
    plans = choisir_plans([60], [calme_puis_danse], Reglages(duree=20))
    assert all(29 <= p.debut and p.debut + p.duree <= 57 for p in plans)

    sombre_au_debut = mesures(60, lumiere=lambda t: 10.0 if t < 30 else 120.0)
    plans = choisir_plans([60], [sombre_au_debut], Reglages(duree=20))
    assert all(p.debut >= 29 for p in plans)


def test_chaque_video_apparait_et_on_alterne():
    durees = [30, 30, 30]
    plans = choisir_plans(durees, [mesures(d) for d in durees], Reglages())
    assert plans[0].video == 0 and {p.video for p in plans} == {0, 1, 2}
    assert all(a.video != b.video for a, b in zip(plans, plans[1:]))


def test_autre_montage_prend_d_autres_passages():
    videos = [mesures(90, mouvement=lambda t: 5 + t % 7)]
    premier = choisir_plans([90], videos, Reglages())
    second = choisir_plans([90], videos, Reglages(deja_vus=premier))
    commun = sum(max(0, min(p.debut + p.duree, q.debut + q.duree) - max(p.debut, q.debut))
                 for p in premier for q in second)
    assert commun < 2


def test_pas_assez_de_video():
    with pytest.raises(ErreurMontage, match="pas assez de vidéo"):
        choisir_plans([6], [mesures(6)], Reglages())
    with pytest.raises(ErreurMontage, match="au moins une"):
        choisir_plans([], [], Reglages())


@pytest.mark.parametrize("mauvais", [{"duree": 45}, {"duree": float("nan")}, {"son": "musique"}, {"format": "x"},
                                     {"couleur": "red;x"}])
def test_reglages_refuses(mauvais):
    with pytest.raises(ErreurMontage):
        Reglages(**mauvais).verifier()


def test_lecture_des_mesures_ffmpeg():
    texte = ("frame:0    pts:0       pts_time:0\nlavfi.signalstats.YAVG=101.5\nlavfi.signalstats.YDIF=0\n"
             "lavfi.blur=nan\nframe:1    pts:1       pts_time:0.25\nlavfi.signalstats.YAVG=99\n"
             "lavfi.signalstats.YDIF=3.5\nlavfi.blur=4.2\n")
    assert lire_mesures(texte) == [Mesure(0, 0, 101.5, 0), Mesure(0.25, 3.5, 99, 4.2)]


def test_textes_sans_code_ni_emoji():
    texte = ecrire_textes(Reglages(titre="On danse {\\b1}! 💃\nDialogue: piège"), 22, 25)
    assert "On danse b1! Dialogue: piège" in texte
    assert texte.count("\nDialogue: ") == 3  # titre, activité, site (pas d'action)


# --- Avec FFmpeg ---


def creer_video(chemin, duree=12, taille="640x360", son=True, options=()):
    commande = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s={taille}:r=25:d={duree}"]
    if son:
        commande += ["-f", "lavfi", "-i", f"sine=d={duree}"]
    subprocess.run([*commande, "-c:v", "libx264", "-preset", "ultrafast", *options, str(chemin)], check=True)
    return chemin


def sonder(chemin):
    return json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(chemin)],
        check=True, capture_output=True, text=True).stdout)


@avec_ffmpeg
@pytest.mark.parametrize("rythme, format_, son, taille", [
    ("doux", "vertical", "musique", (1080, 1920)),
    ("doux", "feed", "original", (1080, 1350)),
    ("dynamique", "feed", "original", (1080, 1350)),
    ("dynamique", "vertical", "musique", (1080, 1920)),
])
def test_montage_complet(tmp_path, rythme, format_, son, taille):
    """Vidéos couchée, debout et muette, plus un son : le film respecte le format des réseaux."""
    sources = [creer_video(tmp_path / "couchee.mp4"), creer_video(tmp_path / "debout.mp4", taille="360x640", son=False)]
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=4", str(tmp_path / "m.wav")], check=True)
    etapes = []
    plans, duree = monter(
        sources, Reglages(titre="Bonjour", duree=20, rythme=rythme, format=format_, son=son, musique=tmp_path / "m.wav"),
        tmp_path / "film.mp4", suivi=lambda a, e: etapes.append(a))
    sonde = sonder(tmp_path / "film.mp4")
    video, audio = (next(f for f in sonde["streams"] if f["codec_type"] == t) for t in ("video", "audio"))
    assert (video["width"], video["height"]) == taille
    assert (video["codec_name"], video["pix_fmt"], audio["codec_name"]) == ("h264", "yuv420p", "aac")
    assert 19.8 <= float(sonde["format"]["duration"]) <= 20.3 and abs(duree - 20) < 0.3
    assert {p.video for p in plans} == {0, 1}
    assert etapes == sorted(etapes) and etapes[-1] == 1
    assert not list(tmp_path.glob("travail-*"))


@avec_ffmpeg
def test_rotation_du_telephone(tmp_path):
    creer_video(tmp_path / "a.mp4", duree=1)
    subprocess.run(["ffmpeg", "-v", "error", "-display_rotation", "90", "-i", str(tmp_path / "a.mp4"),
                    "-c", "copy", str(tmp_path / "b.mp4")], check=True)
    infos = lire_infos(tmp_path / "b.mp4")
    assert isinstance(infos, InfosVideo) and (infos.largeur, infos.hauteur) == (360, 640)


@avec_ffmpeg
def test_fichiers_pieges_refuses(tmp_path):
    (tmp_path / "texte.mp4").write_text("bonjour")
    creer_video(tmp_path / "vraie.ts", duree=2)
    (tmp_path / "liste.mp4").write_text("#EXTM3U\n#EXT-X-TARGETDURATION:2\n#EXTINF:2,\nvraie.ts\n#EXT-X-ENDLIST\n")
    for nom in ("texte.mp4", "liste.mp4"):
        with pytest.raises(ErreurMontage):
            lire_infos(tmp_path / nom)


@avec_ffmpeg
@pytest.mark.parametrize("fond, attendu", [("red", "rouge"), ("red@0", "blanc"), (None, "activite")])
def test_logo_sur_l_ecran_de_fin(tmp_path, fond, attendu):
    """Le logo est posé dans une pastille blanche, visible aussi derrière un logo transparent."""
    logo = None
    if fond:
        logo = tmp_path / "logo.png"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c={fond}:s=300x100,format=rgba",
                        "-frames:v", "1", str(logo)], check=True)
    carton = tmp_path / "carton.mkv"
    _carton_fin(Reglages(format="vertical", logo=logo), carton)
    assert 2.9 <= float(sonder(carton)["format"]["duration"]) <= 3.1
    r, v, b = subprocess.run(  # centre de la zone du logo, ramené à 1 pixel
        ["ffmpeg", "-v", "error", "-ss", "1", "-i", str(carton), "-frames:v", "1",
         "-vf", "crop=20:20:530:430,scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        check=True, capture_output=True).stdout
    couleur = "blanc" if min(r, v, b) > 230 else "rouge" if r > 180 and v < 80 else "activite"
    assert couleur == attendu, (r, v, b)
