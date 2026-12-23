"""Planning : lecture d'un agenda iCal, annonces dans le calendrier, page web."""

import io
import json
import threading
import urllib.error
import zipfile
from datetime import date, datetime, time
from http.server import ThreadingHTTPServer

import pytest

from assistant.agenda import AgendaIllisible, heure_de_paris, lire, occurrences
from assistant.config import charger_activites, charger_priorites
from assistant.modeles import Reseau, Statut
from assistant.planification import planifier
from assistant.planning import ErreurPlanning, Planning, decoder, deviner_activite, verifier_adresse
from assistant.publication import DiffuseurSimulation, publier_le_jour
from assistant.textes import rediger_tout
from assistant.validation import ActionImpossible, Registre
from assistant.web import fabrique_gestionnaire
from test_planification import ACTIVITES, MARS_2027
from test_validation import TOUT_VERIFIE, _requete

ADRESSE = "https://calendar.google.com/calendar/ical/exemple/private-0000/basic.ics"
AVANT = date(2027, 2, 1)

STAGE = """BEGIN:VEVENT
UID:stage
DTSTART:20270320T133000Z
DTEND:20270320T160000Z
SUMMARY:Stage Danse Bien-être\\, printemps
LOCATION:Salle des fêtes
DESCRIPTION:Mme Dupont a payé
END:VEVENT
"""


def ics(*evenements):
    return "BEGIN:VCALENDAR\r\nX-WR-CALNAME:Cours\r\n" + "".join(evenements).replace("\n", "\r\n") + "END:VCALENDAR\r\n"


def evenement(champs, uid="cours"):
    return f"BEGIN:VEVENT\nUID:{uid}\nSUMMARY:Cours\n{champs}\nEND:VEVENT\n"


def jours(*evenements, debut=date(2027, 3, 1), fin=date(2027, 4, 30)):
    return [o.jour.strftime("%d/%m") for o in occurrences(lire(ics(*evenements))[1], debut, fin)]


# --- Lire l'agenda ----------------------------------------------------------------------------

def test_evenement_simple_a_l_heure_de_paris():
    nom, fiches = lire(ics(STAGE))
    o, = occurrences(fiches, date(2027, 3, 1), date(2027, 3, 31))
    assert nom == "Cours"
    assert (o.titre, o.lieu) == ("Stage Danse Bien-être, printemps", "Salle des fêtes")
    assert (o.jour, o.heure, o.regulier) == (date(2027, 3, 20), time(14, 30), False)
    assert "Dupont" not in repr(fiches)  # la description n'est jamais gardée


def test_heure_d_ete():
    assert heure_de_paris(datetime(2027, 3, 28, 0, 59)).hour == 1
    assert heure_de_paris(datetime(2027, 3, 28, 1, 0)).hour == 3
    assert heure_de_paris(datetime(2027, 10, 31, 0, 59)).hour == 2
    assert heure_de_paris(datetime(2027, 10, 31, 1, 0)).hour == 2


def test_repetition_hebdomadaire_avec_absence_et_deplacement():
    cours = evenement("DTSTART;TZID=Europe/Paris:20260908T183000\nRRULE:FREQ=WEEKLY;BYDAY=TU\n"
                      "EXDATE;TZID=Europe/Paris:20270309T183000")
    deplace = evenement("DTSTART;TZID=Europe/Paris:20270318T200000\nRECURRENCE-ID;TZID=Europe/Paris:20270316T183000")
    annule = evenement("DTSTART;TZID=Europe/Paris:20270323T183000\nRECURRENCE-ID;TZID=Europe/Paris:20270323T183000\n"
                       "STATUS:CANCELLED")
    assert jours(cours, deplace, annule, fin=date(2027, 3, 31)) == ["02/03", "18/03", "30/03"]


@pytest.mark.parametrize("regle, attendu", [
    ("FREQ=WEEKLY;INTERVAL=2;COUNT=3", ["02/03", "16/03", "30/03"]),
    ("FREQ=WEEKLY;BYDAY=TU,TH;UNTIL=20270311T173000Z", ["02/03", "04/03", "09/03", "11/03"]),
    ("FREQ=DAILY;UNTIL=20270304", ["02/03", "03/03", "04/03"]),
    ("FREQ=MONTHLY;BYDAY=1TU", ["02/03", "06/04"]),
    ("FREQ=MONTHLY;BYDAY=-1TU", ["30/03", "27/04"]),
    ("FREQ=MONTHLY", ["02/03", "02/04"]),
    ("FREQ=YEARLY", ["02/03"]),
    ("FREQ=MONTHLY;BYDAY=MO,TU,WE;BYSETPOS=1", ["02/03"]),  # règle rare : première date seulement
])
def test_regles_de_repetition(regle, attendu):
    assert jours(evenement(f"DTSTART;TZID=Europe/Paris:20270302T183000\nRRULE:{regle}")) == attendu


def test_evenements_prives_alarmes_et_lignes_abimees():
    prive = evenement("DTSTART:20270305\nCLASS:PRIVATE", "prive")
    abime = evenement("DTSTART:pas-une-date", "abime")
    alarme = ("BEGIN:VEVENT\nUID:a\nDTSTART;VALUE=DATE:20270306\nDTEND;VALUE=DATE:20270308\nSUMMARY:Portes \n"
              " ouvertes\nBEGIN:VALARM\nSUMMARY:Rappel\nEND:VALARM\nEND:VEVENT\n")
    o, = occurrences(lire(ics(prive, abime, alarme))[1], date(2027, 3, 1), date(2027, 3, 31))
    assert (o.titre, o.jour, o.jour_fin, o.heure) == ("Portes ouvertes", date(2027, 3, 6), date(2027, 3, 7), None)


def test_page_web_a_la_place_d_un_agenda():
    with pytest.raises(AgendaIllisible):
        lire("<!DOCTYPE html><html></html>")


def test_fichier_zip_de_google():
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        z.writestr("cours.ics", ics(STAGE))
    assert decoder(tampon.getvalue()).startswith("BEGIN:VCALENDAR")


@pytest.mark.parametrize("adresse", [
    "http://calendar.google.com/a/basic.ics", "https://192.168.1.1/a.ics", "file:///etc/passwd",
    "https://calendar.google.com.pirate.fr/a.ics", "https://moi@calendar.google.com/a.ics",
    "https://calendar.google.com/calendar/u/0/r", "https://[mauvais/a.ics", "",
])
def test_adresses_refusees(adresse):
    with pytest.raises(ErreurPlanning):
        verifier_adresse(adresse)


# --- Annoncer un événement ----------------------------------------------------------------------

@pytest.fixture(scope="module")
def activites():
    return charger_activites(ACTIVITES)


class FauxAgenda:
    """Remplace Internet dans les tests."""

    def __init__(self):
        self.contenu, self.panne = ics(STAGE), False

    def __call__(self, adresse):
        if self.panne:
            raise ErreurPlanning("Impossible de joindre l'agenda.")
        return self.contenu.encode()


@pytest.fixture
def agenda():
    return FauxAgenda()


@pytest.fixture
def planning(tmp_path, agenda):
    p = Planning(tmp_path / "secrets", tmp_path / "planning.json", agenda)
    p.connecter(ADRESSE)
    return p


@pytest.fixture
def registre(tmp_path):
    return Registre(tmp_path / "decisions.json")


def demande(**autres):
    return {"cle": "stage", "activite": "bien_etre", "jour": "2027-03-13", "reseaux": ["facebook"],
            "titre": "Stage Danse Bien-être, printemps", "lieu": "Salle des fêtes", **autres}


def calendrier(planning, registre, activites):
    prio = charger_priorites(MARS_2027, activites)
    pubs = planning.completer(planifier(prio, activites), activites, prio, registre.decidees())
    return registre.appliquer(rediger_tout(pubs, activites))


def annonce(planning, registre, activites):
    trouvees = [p for p in calendrier(planning, registre, activites) if p.repere]
    return trouvees[0] if trouvees else None


@pytest.mark.parametrize("titre, code", [
    ("Stage bien-être", "bien_etre"), ("Atelier assis EHPAD Les Lilas", "assise"), ("DANSE SANTE", "sante"),
    ("Danse Santé : danse assise", "assise"), ("Dentiste", None), ("Loisir et bien-être", None),
])
def test_activite_reconnue_dans_le_titre(titre, code, activites):
    assert deviner_activite(titre, activites) == code


def test_rien_n_est_annonce_sans_choix(planning, registre, activites):
    assert annonce(planning, registre, activites) is None
    e, = planning.pour_ecran(activites, 2027, 3, AVANT)["evenements"]
    assert (e["activite"], e["propose"], e["quand"]) == ("bien_etre", "2027-03-13", "samedi 20 mars à 14 h 30")


def test_annonce_proposee_a_la_place_du_creneau(planning, registre, activites):
    avant = calendrier(planning, registre, activites)
    planning.annoncer(demande(), activites, 2027, 3, AVANT)
    apres = calendrier(planning, registre, activites)
    p = annonce(planning, registre, activites)
    assert (p.jour, p.reseau, p.statut) == (date(2027, 3, 13), Reseau.FACEBOOK, Statut.PROPOSEE)
    assert "samedi 20 mars à 14 h 30, Salle des fêtes" in p.texte and not p.alertes
    # Le samedi 13 avait déjà une publication Facebook : elle est remplacée, rien d'autre ne bouge.
    assert len(apres) == len(avant)
    assert [(x.jour, x.sujet) for x in apres if x is not p and not x.repere] == [
        (x.jour, x.sujet) for x in avant if (x.jour, x.reseau) != (p.jour, p.reseau)]


def test_une_publication_deja_validee_n_est_pas_remplacee(planning, registre, activites):
    prevue = next(p for p in calendrier(planning, registre, activites)
                  if (p.jour, p.reseau) == (date(2027, 3, 13), Reseau.FACEBOOK))
    registre.decider(prevue, "valider", TOUT_VERIFIE)
    planning.annoncer(demande(), activites, 2027, 3, AVANT)
    ce_jour = [p for p in calendrier(planning, registre, activites) if p.jour == date(2027, 3, 13)]
    assert {p.statut for p in ce_jour} == {Statut.VALIDEE, Statut.PROPOSEE}


def test_changement_dans_l_agenda_a_revalider(planning, agenda, registre, activites):
    """R2 : une validation ne vaut que pour la date et l'heure qui ont été validées."""
    planning.annoncer(demande(), activites, 2027, 3, AVANT)
    registre.decider(annonce(planning, registre, activites), "valider", TOUT_VERIFIE)
    planning.actualiser(force=True)
    assert annonce(planning, registre, activites).statut is Statut.VALIDEE  # rien n'a changé
    agenda.contenu = agenda.contenu.replace("20270320", "20270321")
    planning.actualiser(force=True)
    p = annonce(planning, registre, activites)
    assert p.statut is Statut.PROPOSEE and "dimanche 21 mars" in p.texte


def test_evenement_supprime_annonce_retiree(planning, agenda, registre, activites):
    planning.annoncer(demande(), activites, 2027, 3, AVANT)
    agenda.contenu = ics()
    planning.actualiser(force=True)
    assert annonce(planning, registre, activites) is None


def test_titre_et_lieu_publics(planning, registre, activites):
    planning.annoncer(demande(titre="Stage découverte", lieu=""), activites, 2027, 3, AVANT)
    p = annonce(planning, registre, activites)
    assert p.sujet.startswith("Stage découverte") and "Salle" not in p.texte


@pytest.mark.parametrize("change", [
    {"cle": "autre"}, {"activite": "zumba"}, {"reseaux": []}, {"reseaux": "facebook"}, {"jour": "2027-03-21"},
    {"jour": "2027-02-28"}, {"jour": "demain"}, {"titre": " "},
    {"activite": "sante", "reseaux": ["instagram"]},  # réseau où l'activité ne vise personne
])
def test_annonces_refusees(change, planning, activites):
    with pytest.raises(ErreurPlanning):
        planning.annoncer(demande(**change), activites, 2027, 3, AVANT)


def test_jamais_apres_l_evenement(planning, registre, activites, tmp_path):
    planning.annoncer(demande(), activites, 2027, 3, AVANT)
    with pytest.raises(ActionImpossible, match="20/03"):
        registre.decider(annonce(planning, registre, activites), "reporter", {"date": "2027-03-22"})
    registre.decider(annonce(planning, registre, activites), "valider", TOUT_VERIFIE)
    r = publier_le_jour(calendrier(planning, registre, activites), registre,
                        DiffuseurSimulation(tmp_path / "j"), date(2027, 3, 21))
    assert not r.publiees and "déjà passé" in r.echecs[0][1]


def test_panne_garde_la_derniere_copie(planning, agenda, activites):
    agenda.panne = True
    assert "joindre" in planning.actualiser(force=True)
    ecran = planning.pour_ecran(activites, 2027, 3, AVANT)
    assert ecran["source"]["erreur"] and len(ecran["evenements"]) == 1
    agenda.panne = False
    assert planning.actualiser(force=True) is None
    assert planning.source()["erreur"] is None


# --- Par le serveur web ---------------------------------------------------------------------------

@pytest.fixture
def serveur(planning, registre, activites, tmp_path):
    def calculer():
        prio = charger_priorites(MARS_2027, activites)
        pubs = planning.completer(planifier(prio, activites), activites, prio, registre.decidees())
        return rediger_tout(pubs, activites), activites, 2027, 3
    srv = ThreadingHTTPServer(("127.0.0.1", 0), fabrique_gestionnaire(
        calculer, registre=registre, diffuseur=DiffuseurSimulation(tmp_path / "j"), planning=planning))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def test_page_planning_au_menu(serveur):
    page = _requete(serveur + "/planning")[2]
    assert "{{" not in page and '<a href="/planning" aria-current="page">' in page
    assert '<a href="/planning">' in _requete(serveur + "/")[2]


def test_l_adresse_secrete_n_est_jamais_renvoyee(serveur, planning, agenda):
    for chemin in ("/", "/planning", "/api/planning"):
        statut, _, corps = _requete(serveur + chemin)
        assert statut == 200 and "private-0000" not in corps
    agenda.panne = True
    assert "private-0000" not in _requete(serveur + "/api/planning/actualiser", "POST", {})[2]


def test_deposer_un_fichier_puis_deconnecter(serveur, planning):
    statut, _, corps = _requete(serveur + "/api/planning/fichier", "POST", ics(STAGE).encode(), json_=False)
    assert statut == 200 and json.loads(corps)["source"]["type"] == "fichier"
    statut, _, corps = _requete(serveur + "/api/planning/fichier", "POST", b"bonjour", json_=False)
    assert statut == 400 and "iCal" in corps
    assert json.loads(_requete(serveur + "/api/planning/deconnecter", "POST", {})[2])["source"] is None
    assert not planning.reglages.exists() and not planning.copie.exists()


def test_requete_d_un_autre_site_refusee(serveur):
    import urllib.request
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(serveur + "/api/planning/deconnecter", b"{}")
    assert e.value.code == 403
