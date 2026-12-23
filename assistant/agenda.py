"""Lire un agenda au format iCalendar (.ics), celui de Google Agenda, Outlook et iCloud.

Ce module ne fait que transformer le texte d'un agenda en événements datés. Il ne garde que
le titre, le lieu et les dates : ni la description, ni les invités, qui peuvent contenir des
informations personnelles. Les événements marqués « privés » dans l'agenda sont ignorés.

Les heures sont ramenées à l'heure de Paris. La règle européenne d'heure d'été est écrite ici
parce que Python sous Windows n'a pas la base des fuseaux horaires sans module à installer.
Une heure notée dans un autre fuseau que UTC est gardée telle quelle.

Répétitions comprises : tous les jours, semaines, mois ou ans, avec intervalle, nombre de
fois, date de fin, jours de la semaine (y compris « 2e samedi du mois »), dates supprimées et
dates déplacées. Une règle plus rare n'est pas devinée : seule la première date est gardée.
"""

from __future__ import annotations

import calendar
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

JOURS_ICS = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")
LIGNE = re.compile(r'^([A-Za-z0-9-]+)((?:;[^=;:]+=(?:"[^"]*"|[^;:"]*))*):(.*)$')
REGLES_CONNUES = {"FREQ", "INTERVAL", "COUNT", "UNTIL", "BYDAY", "BYMONTHDAY", "BYMONTH", "WKST"}


class AgendaIllisible(ValueError):
    """Le contenu n'est pas un agenda (message à afficher tel quel)."""


@dataclass
class Fiche:
    """Un événement tel qu'écrit dans l'agenda, avant de dérouler ses répétitions."""

    uid: str
    titre: str
    lieu: str
    debut: datetime
    journee: bool  # événement « toute la journée », sans heure
    jours_en_plus: int = 0  # 1 pour un stage sur deux jours
    regle: dict[str, str] = field(default_factory=dict)
    exclus: set[datetime] = field(default_factory=set)
    remplace: datetime | None = None  # date d'origine, si c'est une séance déplacée ou modifiée
    annule: bool = False


@dataclass(frozen=True)
class Occurrence:
    """Une date précise d'un événement."""

    cle: str  # repère stable : reste le même si la séance est déplacée
    titre: str
    lieu: str
    jour: date
    jour_fin: date
    heure: time | None
    regulier: bool


def heure_de_paris(utc: datetime) -> datetime:
    """UTC -> Paris : +2 h du dernier dimanche de mars à celui d'octobre (à 1 h UTC), sinon +1 h."""
    def dernier_dimanche(mois: int) -> datetime:
        fin = datetime(utc.year, mois, 31, 1)
        return fin - timedelta(days=(fin.weekday() + 1) % 7)

    ete = dernier_dimanche(3) <= utc < dernier_dimanche(10)
    return utc + timedelta(hours=2 if ete else 1)


def _moment(valeur: str) -> tuple[datetime, bool]:
    """« 20270320T133000Z » -> (heure de Paris, faux) ; « 20270320 » -> (minuit, vrai)."""
    valeur = valeur.strip()
    if len(valeur) == 8:
        return datetime.strptime(valeur, "%Y%m%d"), True
    moment = datetime.strptime(valeur.rstrip("Z"), "%Y%m%dT%H%M%S")
    return (heure_de_paris(moment) if valeur.endswith("Z") else moment), False


def _texte(valeur: str, longueur: int = 200) -> str:
    valeur = re.sub(r"\\(.)", lambda m: " " if m.group(1) in "nN" else m.group(1), valeur)
    return " ".join(valeur.split())[:longueur]


def _fiche(champs: dict[str, list[str]]) -> Fiche | None:
    def un(nom: str) -> str:
        return champs.get(nom, [""])[0]

    if un("CLASS").upper() in ("PRIVATE", "CONFIDENTIAL") or not un("DTSTART"):
        return None
    debut, journee = _moment(un("DTSTART"))
    en_plus = 0
    if un("DTEND"):
        fin, _ = _moment(un("DTEND"))
        if journee:
            en_plus = max(0, (fin - debut).days - 1)  # la date de fin n'est pas comprise
        elif fin - debut >= timedelta(days=1):  # une soirée qui finit après minuit reste sur un jour
            en_plus = (fin.date() - debut.date()).days
    regle = dict(p.split("=", 1) for p in un("RRULE").upper().split(";") if "=" in p)
    return Fiche(
        uid=un("UID"),
        titre=_texte(un("SUMMARY")) or "Sans titre",
        lieu=_texte(un("LOCATION")),
        debut=debut, journee=journee, jours_en_plus=en_plus, regle=regle,
        exclus={_moment(v)[0] for ligne in champs.get("EXDATE", []) for v in ligne.split(",") if v},
        remplace=_moment(un("RECURRENCE-ID"))[0] if un("RECURRENCE-ID") else None,
        annule=un("STATUS").upper() == "CANCELLED",
    )


def lire(contenu: str) -> tuple[str, list[Fiche]]:
    """Nom de l'agenda et événements. Un événement mal écrit est ignoré, pas tout l'agenda."""
    contenu = contenu.lstrip("\ufeff \r\n")
    if not contenu[:15].upper().startswith("BEGIN:VCALENDAR"):
        raise AgendaIllisible("Ce n'est pas un agenda au format iCal (.ics).")
    nom, fiches = "", []
    pile: list[str] = []  # composants ouverts : une alarme dans un événement a ses propres champs
    champs: dict[str, list[str]] = {}
    # Les lignes longues sont coupées : la suite commence par une espace ou une tabulation.
    for ligne in re.sub(r"\r?\n[ \t]", "", contenu).splitlines():
        trouve = LIGNE.match(ligne)
        if not trouve:
            continue
        cle, valeur = trouve.group(1).upper(), trouve.group(3)
        if cle == "BEGIN":
            pile.append(valeur.strip().upper())
            if pile[-1] == "VEVENT":
                champs = {}
        elif cle == "END":
            if pile and pile.pop() == "VEVENT":
                try:
                    fiche = _fiche(champs)
                except (ValueError, OverflowError):
                    continue
                if fiche:
                    fiches.append(fiche)
        elif pile and pile[-1] == "VEVENT":
            champs.setdefault(cle, []).append(valeur)
        elif cle == "X-WR-CALNAME":
            nom = _texte(valeur, 80)
    return nom, fiches


def _jours_du_mois(annee: int, mois: int, regle: dict[str, str], defaut: int) -> list[date]:
    nb = calendar.monthrange(annee, mois)[1]
    if "BYMONTHDAY" in regle:
        numeros = [int(n) for n in regle["BYMONTHDAY"].split(",")]
        jours = {n if n > 0 else nb + 1 + n for n in numeros}
    elif "BYDAY" in regle:
        jours = set()
        for code in regle["BYDAY"].split(","):
            rang, semaine = int(code[:-2] or 0), JOURS_ICS.index(code[-2:])
            memes = [j for j in range(1, nb + 1) if date(annee, mois, j).weekday() == semaine]
            if rang == 0:
                jours.update(memes)
            elif abs(rang) <= len(memes):
                jours.add(memes[rang - 1 if rang > 0 else rang])
    else:
        jours = {defaut}
    return [date(annee, mois, j) for j in sorted(jours) if 1 <= j <= nb]


def _dates(debut: date, regle: dict[str, str], fin: date) -> Iterator[date]:
    """Dates données par la règle de répétition, dans l'ordre, jusqu'à `fin`."""
    pas = max(1, int(regle.get("INTERVAL", 1)))
    frequence = regle["FREQ"]
    if frequence == "DAILY":
        permis = {JOURS_ICS.index(c) for c in regle["BYDAY"].split(",")} if "BYDAY" in regle else set(range(7))
        jour = debut
        while jour <= fin:
            if jour.weekday() in permis:
                yield jour
            jour += timedelta(days=pas)
    elif frequence == "WEEKLY":
        premier = JOURS_ICS.index(regle.get("WKST", "MO"))
        codes = regle["BYDAY"].split(",") if "BYDAY" in regle else [JOURS_ICS[debut.weekday()]]
        decalages = sorted((JOURS_ICS.index(c) - premier) % 7 for c in codes)
        semaine = debut - timedelta(days=(debut.weekday() - premier) % 7)
        while semaine <= fin:
            for d in decalages:
                if debut <= semaine + timedelta(days=d) <= fin:
                    yield semaine + timedelta(days=d)
            semaine += timedelta(weeks=pas)
    else:  # MONTHLY, ou YEARLY traité comme « tous les 12 mois »
        rang = debut.year * 12 + debut.month - 1
        while rang <= fin.year * 12 + fin.month - 1:
            for jour in _jours_du_mois(rang // 12, rang % 12 + 1, regle, debut.day):
                if debut <= jour <= fin:
                    yield jour
            rang += pas * (12 if frequence == "YEARLY" else 1)


def _comprise(f: Fiche) -> bool:
    r = f.regle
    if set(r) - REGLES_CONNUES or r.get("FREQ") not in ("DAILY", "WEEKLY", "MONTHLY", "YEARLY"):
        return False
    if "BYMONTH" in r and not (r["FREQ"] == "YEARLY" and r["BYMONTH"] == str(f.debut.month)):
        return False
    if r["FREQ"] == "YEARLY" and "BYDAY" in r and "BYMONTH" not in r:
        return False  # « 20e lundi de l'année »
    return not (("BYDAY" in r and "BYMONTHDAY" in r) or (r["FREQ"] in ("DAILY", "WEEKLY") and "BYMONTHDAY" in r))


def _repetitions(f: Fiche, fin: date) -> Iterator[datetime]:
    if not f.regle or not _comprise(f):
        yield f.debut
        return
    limite = _moment(f.regle["UNTIL"]) if "UNTIL" in f.regle else None
    maximum = int(f.regle["COUNT"]) if "COUNT" in f.regle else None
    for n, jour in enumerate(_dates(f.debut.date(), f.regle, fin)):
        moment = datetime.combine(jour, f.debut.time())
        if maximum is not None and n >= maximum:
            return
        if limite and (jour > limite[0].date() if limite[1] else moment > limite[0]):
            return
        yield moment


def occurrences(fiches: list[Fiche], debut: date, fin: date) -> list[Occurrence]:
    """Toutes les dates entre `debut` et `fin` compris, triées."""
    remplacees = {(f.uid, f.remplace) for f in fiches if f.remplace}
    resultat = []
    for f in fiches:
        if f.annule:
            continue
        try:
            moments = [f.debut] if f.remplace else [
                m for m in _repetitions(f, fin) if m not in f.exclus and (f.uid, m) not in remplacees]
        except (ValueError, OverflowError):  # règle mal écrite
            moments = [f.debut]
        for m in moments:
            if debut <= m.date() <= fin:
                resultat.append(Occurrence(
                    cle=f"{f.uid}|{(f.remplace or m).isoformat()}" if f.regle or f.remplace else f.uid,
                    titre=f.titre, lieu=f.lieu, jour=m.date(),
                    jour_fin=m.date() + timedelta(days=f.jours_en_plus),
                    heure=None if f.journee else m.time(),
                    regulier=bool(f.regle or f.remplace),
                ))
    resultat.sort(key=lambda o: (o.jour, o.heure or time.min, o.titre))
    return resultat
