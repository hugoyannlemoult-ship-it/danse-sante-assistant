from datetime import date
from pathlib import Path

import pytest

from assistant.__main__ import main
from assistant.config import ErreurConfiguration, charger_activites, charger_priorites
from assistant.export import en_csv, en_markdown
from assistant.modeles import Priorites, Reseau, Rythme, Statut
from assistant.planification import creneaux, planifier, repartition

RACINE = Path(__file__).resolve().parent.parent
ACTIVITES = RACINE / "config" / "activites.toml"
MARS_2027 = RACINE / "donnees" / "mars-2027" / "priorites.toml"


@pytest.fixture(scope="module")
def activites():
    return charger_activites(ACTIVITES)


@pytest.fixture(scope="module")
def mars(activites):
    return charger_priorites(MARS_2027, activites)


@pytest.fixture(scope="module")
def calendrier(mars, activites):
    return planifier(mars, activites)


# --- Le calendrier de mars 2027 -------------------------------------------------------

def test_chaque_publication_a_sujet_public_objectif_date_reseau(calendrier):
    """Exigence F1 : un public, un objectif, une date, un réseau pour chaque sujet."""
    assert calendrier
    for p in calendrier:
        assert p.sujet and p.public and p.objectif and p.format
        assert (p.jour.year, p.jour.month) == (2027, 3)
        assert isinstance(p.reseau, Reseau)


def test_tout_est_propose_rien_n_est_valide(calendrier):
    """Règle R1 : l'assistant propose, seule Christelle valide."""
    assert {p.statut for p in calendrier} == {Statut.PROPOSEE}


def test_le_lancement_est_le_1er_mars_sur_facebook_et_instagram(calendrier):
    lancement = {p.reseau: p for p in calendrier if p.evenement}
    assert set(lancement) == {Reseau.FACEBOOK, Reseau.INSTAGRAM}
    assert {p.jour for p in lancement.values()} == {date(2027, 3, 1)}
    # Facebook annonce les trois activités ; Instagram seulement celle qui y vise son public.
    assert lancement[Reseau.FACEBOOK].activite == "bien_etre+sante+assise"
    assert lancement[Reseau.INSTAGRAM].activite == "bien_etre"


def test_repartition_respecte_les_poids(calendrier, mars):
    compte = repartition(calendrier)
    rapports = [compte[code] / poids for code, poids in mars.poids.items() if poids]
    assert max(rapports) - min(rapports) <= 1


def test_une_activite_ne_va_que_sur_ses_reseaux(calendrier, activites):
    for p in calendrier:
        for code in p.activite.split("+"):
            assert p.reseau in activites[code].reseaux, p


def test_youtube_limite_a_deux_publications(calendrier):
    assert sum(p.reseau is Reseau.YOUTUBE for p in calendrier) == 2


def test_pas_deux_fois_la_meme_activite_le_meme_jour(calendrier):
    vus = set()
    for p in calendrier:
        if p.evenement:
            continue  # un événement est volontairement annoncé sur plusieurs réseaux
        assert (p.jour, p.activite) not in vus, p
        vus.add((p.jour, p.activite))


def test_aucun_prix_ni_cours_gratuit_dans_les_sujets(calendrier):
    """Fiches de cible : pas de prix, pas de cours d'essai gratuit, pas de certificat obligatoire."""
    for p in calendrier:
        texte = f"{p.sujet} {p.objectif}".lower()
        for interdit in ("€", "gratuit", "certificat", "guéri"):
            assert interdit not in texte, p


# --- Briques isolées -------------------------------------------------------------------

def test_creneaux_exclut_les_jours_feries():
    rythme = Rythme(Reseau.FACEBOOK, jours=(0,), format="")
    sans = Priorites(2027, 3, {"loisir": 1}, (rythme,))
    avec = Priorites(2027, 3, {"loisir": 1}, (rythme,), jours_exclus=(date(2027, 3, 8),))
    assert len(creneaux(sans)) == 5  # 5 lundis en mars 2027
    assert date(2027, 3, 8) not in [j for j, _ in creneaux(avec)]


def test_activite_a_poids_nul_absente(activites):
    rythme = Rythme(Reseau.FACEBOOK, jours=(1, 3), format="")
    prio = Priorites(2027, 3, {"loisir": 0, "sante": 1}, (rythme,))
    assert {p.activite for p in planifier(prio, activites)} == {"sante"}


def test_reseau_sans_activite_eligible_ignore(activites):
    """Instagram n'est visé que par Loisir et Bien-être : avec Santé seule, rien sur Instagram."""
    rythme = Rythme(Reseau.INSTAGRAM, jours=(0,), format="")
    prio = Priorites(2027, 3, {"sante": 1}, (rythme,))
    assert planifier(prio, activites) == []


def test_erreur_lisible_si_activite_inconnue(tmp_path, activites):
    f = tmp_path / "p.toml"
    f.write_text('annee = 2027\nmois = 3\n[poids]\nzumba = 1\n', encoding="utf-8")
    with pytest.raises(ErreurConfiguration, match="zumba"):
        charger_priorites(f, activites)


# --- Sorties ---------------------------------------------------------------------------

def test_exports(calendrier, activites):
    md = en_markdown(calendrier, activites, 2027, 3)
    assert "mars 2027" in md and "Danse Assise" in md
    csv = en_csv(calendrier)
    assert csv.splitlines()[0].startswith("date;heure;reseau;activite")
    assert len(csv.splitlines()) == len(calendrier) + 1


def test_ligne_de_commande(tmp_path):
    assert main(["planifier", str(MARS_2027), "--sortie", str(tmp_path)]) == 0
    assert (tmp_path / "calendrier.md").exists()
    assert (tmp_path / "calendrier.csv").exists()
