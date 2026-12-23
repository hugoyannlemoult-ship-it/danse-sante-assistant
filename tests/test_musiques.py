"""Musiques originales du projet : durée exacte, volume, choix dans l'appli."""

import json
import sys

import pytest

from assistant import musiques

CODES = ["salsa-soiree", "salsa-douce", "valse-lente", "valse-assise", "ligne-soiree", "ligne-assise"]


def test_catalogue_complet():
    morceaux = musiques.catalogue()
    assert list(morceaux) == CODES
    for m in morceaux.values():
        assert m["nom"] and m["ambiance"] and m["structure"] and m["instruments"] and 15 <= m["duree_s"] <= 30
    with pytest.raises(KeyError):
        musiques.ecoute("../secrets")


@pytest.fixture
def composer(monkeypatch):
    pytest.importorskip("numpy")
    monkeypatch.syspath_prepend(str(musiques.DOSSIER))
    import composer
    return composer


def test_accord_final_a_l_heure(composer):
    """Le tempo reste dans le style et l'accord final tombe juste avant la fin, à toute durée utile."""
    for duree in (13.5, 15, 20, 25, 30):
        for temps, lent, rapide, resonance, minimum in (
                (4, 170, 190, 1.7, 6), (4, 146, 160, 2.2, 6), (3, 84, 90, 2.6, 5), (3, 84, 90, 2.9, 5),
                (4, 120, 130, 1.8, 5), (4, 118, 122, 1.8, 5)):
            mesures, t = composer.caler(duree, temps, lent, rapide, resonance, minimum)
            assert lent - 0.1 <= 60 / t <= rapide + 0.1
            assert 1.0 <= duree - mesures * temps * t <= 3.6, (duree, lent)


@pytest.mark.parametrize("code", CODES)
def test_morceau_compose(composer, code):
    son, _ = composer.composer(code, 13.5)
    assert son.shape == (int(13.5 * composer.SR), 2)
    assert 0.8 < abs(son).max() < 0.95                      # fort, sans saturer
    assert abs(son[: composer.SR]).max() > 0.1              # on l'entend dès la première seconde
    assert abs(son[-200:]).max() < 0.02                     # fin propre, sans claquement
    assert (composer.composer(code, 13.5)[0] == son).all()  # toujours le même morceau


def test_sans_numpy_le_mp3_prend_le_relais(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "executable", "/introuvable/python")
    assert musiques.preparer("valse-lente", 13.5, tmp_path) == musiques.ecoute("valse-lente")


def test_catalogue_absent(tmp_path, monkeypatch):
    monkeypatch.setattr(musiques, "DOSSIER", tmp_path)
    assert musiques.catalogue() == {}
    (tmp_path / "musiques.json").write_text(json.dumps([{"code": "x"}]))
    assert musiques.catalogue() == {}  # pas de MP3 : pas proposé
