"""Choix du mot de passe dans la fenêtre d'installation."""

import os
import subprocess
import sys

import pytest

from assistant import __main__ as cli
from assistant.acces import Acces


def lancer(monkeypatch, chemin, *saisies):
    reponses = iter(saisies)

    def saisir(question):
        r = next(reponses)
        if isinstance(r, type):
            raise r
        return r

    monkeypatch.setattr(cli.getpass, "getpass", saisir)
    monkeypatch.setattr(sys, "argv", ["assistant", "mot-de-passe", "--acces", str(chemin)])
    return cli.main()


def test_redemande_jusqu_a_une_saisie_correcte(tmp_path, monkeypatch, capsys):
    chemin = tmp_path / "secrets" / "acces.json"
    code = lancer(monkeypatch, chemin, "", "court", "bonjour-danse", "bonjour-dense", "bonjour-danse", "bonjour-danse")
    assert code == 0 and Acces(chemin).connecter("ici", "bonjour-danse")
    sortie = capsys.readouterr().out
    assert "Rien ne s'affiche" in sortie and "Rien n'a été saisi" in sortie
    assert "au moins 8" in sortie and "différentes" in sortie


@pytest.mark.parametrize("arret", [KeyboardInterrupt, EOFError])
def test_abandon_sans_rien_enregistrer(tmp_path, monkeypatch, arret):
    chemin = tmp_path / "acces.json"
    assert lancer(monkeypatch, chemin, arret) == 2
    assert not chemin.exists()


@pytest.mark.skipif(sys.platform == "win32", reason="terminal simulé : Linux et macOS seulement")
def test_entree_tapee_trop_tot_est_oubliee(tmp_path):
    """Dans un vrai terminal : une touche Entrée déjà tapée ne répond pas à la première question."""
    import pty
    import select
    maitre, esclave = pty.openpty()
    os.write(maitre, b"\n\n")  # tapé pendant les téléchargements
    chemin = tmp_path / "acces.json"
    p = subprocess.Popen([sys.executable, "-m", "assistant", "mot-de-passe", "--acces", str(chemin)],
                         stdin=esclave, stdout=esclave, stderr=esclave, start_new_session=True)
    os.close(esclave)
    vu = ""

    def attendre(texte):
        nonlocal vu
        while texte not in vu:
            assert select.select([maitre], [], [], 20)[0], vu
            vu += os.read(maitre, 1024).decode("utf-8", "replace")

    try:
        attendre("Nouveau mot de passe : ")
        os.write(maitre, b"bonjour-danse\n")
        attendre("encore une fois : ")
        os.write(maitre, b"bonjour-danse\n")
        assert p.wait(20) == 0
    finally:
        p.kill()
        os.close(maitre)
    assert "Rien n'a été saisi" not in vu
    assert Acces(chemin).connecter("ici", "bonjour-danse")


def test_clavier_vide_sous_windows(monkeypatch):
    """Le module msvcrt (Windows) est simulé : toutes les touches en attente sont lues, puis on s'arrête."""
    from types import SimpleNamespace
    touches = ["\r", "\r", "a"]
    monkeypatch.setitem(sys.modules, "msvcrt",
                        SimpleNamespace(kbhit=lambda: bool(touches), getwch=lambda: touches.pop(0)))
    cli._vider_clavier()
    assert touches == []
