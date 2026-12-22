from datetime import date

import pytest

from assistant.config import charger_activites, charger_priorites
from assistant.modeles import Publication, Reseau
from assistant.planification import planifier
from assistant.textes import REGLES, controler, rediger, rediger_tout
from test_planification import ACTIVITES, MARS_2027


@pytest.fixture(scope="module")
def activites():
    return charger_activites(ACTIVITES)


@pytest.fixture(scope="module")
def mars(activites):
    return rediger_tout(planifier(charger_priorites(MARS_2027, activites), activites), activites)


def test_chaque_publication_a_un_texte_sans_alerte(mars):
    """Les fiches validées ne doivent produire aucun texte contraire aux règles."""
    for p in mars:
        assert p.texte
        assert p.alertes == [], (p.sujet, p.alertes)


def test_texte_contient_l_appel_a_l_action(mars, activites):
    for p in mars:
        if "+" not in p.activite:
            assert activites[p.activite].appel in p.texte.replace(" (lien en bio)", "")


def test_nombre_de_hashtags_par_reseau(mars):
    for p in mars:
        nb = sum(mot.startswith("#") for mot in p.texte.split())
        assert 1 <= nb <= REGLES[p.reseau].nb_hashtags, p


def test_youtube_a_un_titre_court_et_le_hashtag_shorts(mars):
    youtube = [p for p in mars if p.reseau is Reseau.YOUTUBE]
    assert youtube
    for p in youtube:
        assert 0 < len(p.titre) <= 100
        assert "#Shorts" in p.texte


def test_instagram_signale_le_lien_en_bio(activites):
    p = Publication(date(2027, 3, 3), Reseau.INSTAGRAM, "sante", "Sujet", "", "", "")
    rediger(p, activites)
    assert "dansesante.fr (lien en bio)" in p.texte


def test_evenement_cite_chaque_activite(mars, activites):
    lancement = next(p for p in mars if p.evenement and p.reseau is Reseau.FACEBOOK)
    for code in lancement.activite.split("+"):
        assert activites[code].nom in lancement.texte


def _avec(texte, reseau=Reseau.FACEBOOK):
    return Publication(date(2027, 3, 2), reseau, "sante", "Sujet", "", "", "", texte=texte)


@pytest.mark.parametrize("texte, mot", [
    ("Séance à 12 € seulement", "Prix"),
    ("La séance coûte 10 euros", "Prix"),
    ("Premier cours GRATUIT !", "Gratuit"),
    ("Un certificat médical est obligatoire", "Certificat"),
    ("La danse qui guérit", "guérison"),
    ("Une approche thérapeutique", "guérison"),
])
def test_controle_detecte_les_ecarts(texte, mot):
    alertes = controler(_avec(texte))
    assert any(mot.lower() in a.lower() for a in alertes), alertes


@pytest.mark.parametrize("texte", [
    "Soignants, associations : orientez vos patients",
    "Le tarif est communiqué sur demande",
    "Le certificat n'est pas nécessairement demandé",
])
def test_controle_ne_signale_pas_les_textes_corrects(texte):
    assert controler(_avec(texte)) == []


def test_controle_longueur():
    alertes = controler(_avec("a" * 900))
    assert any("long" in a for a in alertes)
