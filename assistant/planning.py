"""Relier le planning des cours et événements au calendrier de publications.

1. On connecte un agenda : par son **adresse iCal** (l'appli relit l'agenda toute seule) ou en
   déposant un **fichier .ics**. L'adresse est un secret (qui l'a peut lire l'agenda) : elle
   reste dans `secrets/agenda.json`, n'est jamais renvoyée au navigateur ni écrite dans un message.
2. On choisit les événements à annoncer. Rien n'est annoncé d'office : un agenda contient aussi
   des rendez-vous qui ne regardent personne. Les choix sont dans `donnees/<mois>/planning.json`.
3. Chaque annonce devient une publication « proposée », que Christelle valide comme les autres (R1).

Le repère d'une annonce est calculé à partir de tout ce qu'elle affirme (date, heure, lieu,
titre…). Si l'événement change dans l'agenda, le repère change aussi : l'ancienne validation ne
s'applique plus et l'annonce est à revalider (R2). Si l'événement est supprimé, elle disparaît.
"""

from __future__ import annotations

import calendar
import hashlib
import io
import json
import os
import threading
import unicodedata
import urllib.error
import urllib.request
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

from .agenda import AgendaIllisible, Fiche, Occurrence, lire, occurrences
from .config import JOURS
from .export import MOIS
from .modeles import Activite, Priorites, Publication, Reseau

TAILLE_MAX = 5 * 1024 * 1024
FRAICHEUR = timedelta(minutes=15)  # au-delà, l'agenda est relu
AVANCE = timedelta(days=7)  # on propose d'annoncer une semaine avant
# Seuls ces services sont contactés : l'appli ne peut pas servir à ouvrir une adresse quelconque.
SERVICES = ("calendar.google.com", "outlook.office365.com", "outlook.live.com", "icloud.com")


class ErreurPlanning(ValueError):
    """Message à afficher tel quel."""


def verifier_adresse(adresse: str) -> str:
    adresse = adresse.strip()
    if adresse.lower().startswith("webcal://"):
        adresse = "https://" + adresse[len("webcal://"):]
    try:
        morceaux = urlsplit(adresse)
        hote = (morceaux.hostname or "").lower()
        port = morceaux.port
    except ValueError as e:
        raise ErreurPlanning("Cette adresse n'est pas valide.") from e
    if morceaux.scheme != "https" or port not in (None, 443) or morceaux.username:
        raise ErreurPlanning("L'adresse doit commencer par https://")
    if not any(hote == s or hote.endswith("." + s) for s in SERVICES):
        raise ErreurPlanning("Adresse non reconnue : collez l'adresse iCal de Google Agenda, Outlook ou iCloud.")
    if hote == "calendar.google.com" and not morceaux.path.endswith(".ics"):
        raise ErreurPlanning("C'est l'adresse de la page de l'agenda. Copiez plutôt « Adresse secrète "
                             "au format iCal » : elle se termine par .ics")
    return adresse


class _RedirectionsSures(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        verifier_adresse(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def telecharger(adresse: str) -> bytes:
    try:
        ouvreur = urllib.request.build_opener(_RedirectionsSures)
        with ouvreur.open(verifier_adresse(adresse), timeout=15) as r:
            contenu = r.read(TAILLE_MAX + 1)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 404, 410):
            raise ErreurPlanning("L'agenda refuse cette adresse. Elle a peut-être été réinitialisée : "
                                 "copiez la nouvelle.") from None
        raise ErreurPlanning(f"Le service d'agenda répond par une erreur ({e.code}). Réessayez plus tard.") from None
    except OSError:  # pas de réseau, délai dépassé ; « from None » : l'adresse n'apparaît nulle part
        raise ErreurPlanning("Impossible de joindre l'agenda. Vérifiez la connexion Internet.") from None
    return contenu


def decoder(contenu: bytes) -> str:
    """Texte de l'agenda. Google exporte parfois un .zip qui contient le .ics."""
    if contenu[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(contenu)) as z:
                agendas = [i for i in z.infolist() if i.filename.lower().endswith(".ics")]
                if len(agendas) != 1:
                    raise ErreurPlanning("Ce fichier .zip doit contenir un seul agenda : extrayez-le et "
                                         "déposez le fichier .ics voulu.")
                with z.open(agendas[0]) as f:
                    contenu = f.read(TAILLE_MAX + 1)
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as e:
            raise ErreurPlanning("Ce fichier .zip est illisible.") from e
    if len(contenu) > TAILLE_MAX:
        raise ErreurPlanning("Cet agenda est trop gros (5 Mo au plus).")
    return contenu.decode("utf-8", "replace")


def _sans_accents(texte: str) -> str:
    decompose = unicodedata.normalize("NFD", texte.lower().replace("-", " "))
    return "".join(c for c in decompose if not unicodedata.combining(c))


def deviner_activite(titre: str, activites: dict[str, Activite]) -> str | None:
    """Activité reconnue dans le titre grâce à `mots_planning` (config/activites.toml)."""
    titre = f" {_sans_accents(titre)} "
    trouvees = [a.code for a in activites.values() if any(_sans_accents(m) in titre for m in a.mots_planning)]
    if len(trouvees) > 1 and "sante" in trouvees:
        trouvees.remove("sante")  # « Danse Santé » est aussi le nom de l'association
    return trouvees[0] if len(trouvees) == 1 else None


def _jour(d: date, mois: bool = True) -> str:
    numero = "1er" if d.day == 1 else str(d.day)
    return f"{JOURS[d.weekday()]} {numero}" + (f" {MOIS[d.month - 1]}" if mois else "")


def quand(o: Occurrence) -> str:
    """« samedi 20 mars à 14 h 30 », « du samedi 20 au dimanche 21 mars »."""
    if o.jour_fin > o.jour:
        return f"du {_jour(o.jour, o.jour.month != o.jour_fin.month)} au {_jour(o.jour_fin)}"
    if o.heure is None:
        return _jour(o.jour)
    return f"{_jour(o.jour)} à {o.heure.hour} h" + (f" {o.heure.minute:02d}" if o.heure.minute else "")


def _ecrire(chemin: Path, texte: str) -> None:
    # Fichier temporaire puis remplacement : jamais de fichier à moitié écrit.
    chemin.parent.mkdir(parents=True, exist_ok=True)
    temporaire = chemin.with_suffix(".tmp")
    temporaire.write_text(texte, encoding="utf-8")
    temporaire.chmod(0o600)
    os.replace(temporaire, chemin)


def _lire_json(chemin: Path) -> dict:
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


class Planning:
    def __init__(self, secrets: Path, choix: Path, telecharger=telecharger):
        self.reglages = secrets / "agenda.json"  # adresse, nom, date de lecture
        self.copie = secrets / "agenda.ics"  # dernière version lue, utilisée hors connexion
        self.choix = choix
        self._telecharger = telecharger
        self._verrou = threading.RLock()
        self._memoire: tuple[int, list[Fiche]] | None = None

    # --- Connexion de l'agenda ---------------------------------------------------------------
    def _enregistrer(self, contenu: bytes, reglages: dict) -> None:
        texte = decoder(contenu)
        try:
            nom, _ = lire(texte)
        except AgendaIllisible as e:
            raise ErreurPlanning(str(e)) from e
        _ecrire(self.copie, texte)
        self._memoire = None
        _ecrire(self.reglages, json.dumps(
            {**reglages, "nom": nom, "lu": datetime.now().isoformat(timespec="seconds")}, ensure_ascii=False))

    def connecter(self, adresse: str) -> None:
        adresse = verifier_adresse(adresse)
        contenu = self._telecharger(adresse)
        with self._verrou:
            self._enregistrer(contenu, {"adresse": adresse})

    def deposer(self, contenu: bytes) -> None:
        with self._verrou:
            self._enregistrer(contenu, {})

    def deconnecter(self) -> None:
        """Oublie l'adresse et la copie. Les choix d'annonces sont gardés, mais sans effet."""
        with self._verrou:
            self.reglages.unlink(missing_ok=True)
            self.copie.unlink(missing_ok=True)
            self._memoire = None

    def actualiser(self, force: bool = False) -> str | None:
        """Relit l'agenda s'il n'est plus frais. En cas d'échec, garde la copie et dit pourquoi."""
        r = _lire_json(self.reglages)
        if not r.get("adresse"):
            return None
        essai = datetime.fromisoformat(r.get("essai", r["lu"]))
        if not force and datetime.now() - essai < FRAICHEUR:
            return r.get("erreur")
        erreur = None
        try:
            contenu = self._telecharger(r["adresse"])
        except ErreurPlanning as e:
            contenu, erreur = None, str(e)
        with self._verrou:
            if _lire_json(self.reglages).get("adresse") != r["adresse"]:
                return None  # agenda changé ou déconnecté pendant la lecture
            if contenu is not None:
                try:
                    self._enregistrer(contenu, {"adresse": r["adresse"]})
                except ErreurPlanning as e:
                    erreur = str(e)
            if erreur:
                _ecrire(self.reglages, json.dumps(
                    {**r, "erreur": erreur, "essai": datetime.now().isoformat(timespec="seconds")}, ensure_ascii=False))
        return erreur

    def source(self) -> dict | None:
        """Ce que l'écran peut montrer : jamais l'adresse."""
        r = _lire_json(self.reglages)
        if not r or not self.copie.exists():
            return None
        return {"type": "lien" if r.get("adresse") else "fichier", "nom": r.get("nom", ""),
                "lu": r["lu"], "erreur": r.get("erreur")}

    # --- Événements et annonces ----------------------------------------------------------------
    def _fiches(self) -> list[Fiche]:
        with self._verrou:
            try:
                version = self.copie.stat().st_mtime_ns
            except FileNotFoundError:
                return []
            if self._memoire is None or self._memoire[0] != version:
                self._memoire = (version, lire(self.copie.read_text(encoding="utf-8"))[1])
            return self._memoire[1]

    def evenements(self, annee: int, mois: int) -> list[Occurrence]:
        """Du 1er du mois à la fin du mois suivant : on annonce fin mars un stage de début avril."""
        debut = date(annee, mois, 1)
        suivant = debut + timedelta(days=calendar.monthrange(annee, mois)[1])
        fin = date(suivant.year, suivant.month, calendar.monthrange(suivant.year, suivant.month)[1])
        return occurrences(self._fiches(), debut, fin)

    def annonces(self) -> dict[str, dict]:
        return _lire_json(self.choix)

    @staticmethod
    def periode(o: Occurrence, annee: int, mois: int, aujourd_hui: date) -> tuple[date, date] | None:
        """Premier et dernier jour possibles pour annoncer l'événement dans ce calendrier."""
        premier = max(date(annee, mois, 1), aujourd_hui)
        dernier = min(date(annee, mois, calendar.monthrange(annee, mois)[1]), o.jour)
        return (premier, dernier) if premier <= dernier else None

    def annoncer(self, demande: dict, activites: dict[str, Activite], annee: int, mois: int,
                 aujourd_hui: date | None = None) -> None:
        o = next((x for x in self.evenements(annee, mois) if x.cle == demande.get("cle")), None)
        if o is None:
            raise ErreurPlanning("Cet événement n'est plus dans le planning.")
        activite = activites.get(str(demande.get("activite")))
        if activite is None:
            raise ErreurPlanning("Choisissez l'activité concernée.")
        permis = [r.value for r in activite.reseaux]
        demandes = demande.get("reseaux")
        reseaux = [r for r in permis if isinstance(demandes, list) and r in demandes]
        if not reseaux:
            raise ErreurPlanning(f"Choisissez au moins un réseau pour {activite.nom}.")
        possible = self.periode(o, annee, mois, aujourd_hui or date.today())
        if possible is None:
            raise ErreurPlanning("Il n'y a plus de date possible pour annoncer cet événement ce mois-ci.")
        try:
            jour = date.fromisoformat(str(demande.get("jour")))
        except ValueError as e:
            raise ErreurPlanning("Date d'annonce invalide.") from e
        if not possible[0] <= jour <= possible[1]:
            raise ErreurPlanning(f"La date d'annonce doit être entre le {possible[0]:%d/%m} et le {possible[1]:%d/%m}.")
        titre = " ".join(str(demande.get("titre", "")).split())[:120]
        lieu = " ".join(str(demande.get("lieu", "")).split())[:200]
        if not titre:
            raise ErreurPlanning("Le titre ne peut pas être vide.")
        choix = {"activite": activite.code, "jour": jour.isoformat(), "reseaux": reseaux}
        # Un texte non retouché n'est pas recopié : il suivra les changements de l'agenda.
        if titre != o.titre:
            choix["titre"] = titre
        if lieu != o.lieu:
            choix["lieu"] = lieu
        with self._verrou:
            _ecrire(self.choix, json.dumps({**self.annonces(), o.cle: choix}, ensure_ascii=False, indent=1))

    def retirer(self, cle: str) -> None:
        with self._verrou:
            reste = {c: a for c, a in self.annonces().items() if c != cle}
            _ecrire(self.choix, json.dumps(reste, ensure_ascii=False, indent=1))

    def completer(self, publications: list[Publication], activites: dict[str, Activite],
                  priorites: Priorites, decidees: set[str]) -> list[Publication]:
        """Ajoute les annonces choisies au calendrier du mois, sans déplacer le reste.

        Une annonce prend la place de la publication habituelle du même jour sur le même réseau,
        sauf si Christelle a déjà pris une décision dessus (`decidees`) : on garde alors les deux.
        """
        from .validation import identifiant

        choix = self.annonces()
        if not choix:
            return publications
        formats = {r.reseau: r.format for r in priorites.rythmes}
        ajouts = []
        for o in self.evenements(priorites.annee, priorites.mois):
            a = choix.get(o.cle)
            if not a or a["activite"] not in activites:
                continue
            activite = activites[a["activite"]]
            titre, lieu = a.get("titre", o.titre), a.get("lieu", o.lieu)
            # Un événement avancé dans l'agenda : on l'annonce au plus tard le jour même.
            jour = min(date.fromisoformat(a["jour"]), o.jour)
            if (jour.year, jour.month) != (priorites.annee, priorites.mois):
                continue
            affirme = [o.cle, quand(o), str(o.jour), titre, lieu, activite.code, str(jour)]
            repere = hashlib.sha256(json.dumps(affirme).encode()).hexdigest()[:12]
            for reseau in activite.reseaux:
                if reseau.value not in a["reseaux"]:
                    continue
                ajouts.append(Publication(
                    jour=jour, reseau=reseau, activite=activite.code,
                    sujet=f"{titre} : {quand(o)}",
                    developpement=f"Rendez-vous {quand(o)}" + (f", {lieu}." if lieu else "."),
                    public=activite.public, objectif=activite.action, format=formats.get(reseau, ""),
                    evenement=True, notes=["D'après le planning"],
                    repere=f"planning-{repere}-{reseau.value}", limite=o.jour,
                ))
        prises = {(p.jour, p.reseau) for p in ajouts}
        gardees = [p for p in publications
                   if p.evenement or (p.jour, p.reseau) not in prises or identifiant(p) in decidees]
        ordre = list(Reseau)
        return sorted(gardees + ajouts, key=lambda p: (p.jour, ordre.index(p.reseau)))

    def pour_ecran(self, activites: dict[str, Activite], annee: int, mois: int,
                   aujourd_hui: date | None = None) -> dict:
        aujourd_hui = aujourd_hui or date.today()
        choix = self.annonces()
        liste = []
        for o in self.evenements(annee, mois):
            possible = self.periode(o, annee, mois, aujourd_hui)
            liste.append({
                "cle": o.cle, "titre": o.titre, "lieu": o.lieu, "quand": quand(o), "jour": o.jour.isoformat(),
                "regulier": o.regulier, "activite": deviner_activite(o.titre, activites),
                "premier": possible and possible[0].isoformat(), "dernier": possible and possible[1].isoformat(),
                "propose": possible and min(max(o.jour - AVANCE, possible[0]), possible[1]).isoformat(),
                "annonce": choix.get(o.cle),
            })
        return {"source": self.source(), "mois": f"{MOIS[mois - 1]} {annee}", "evenements": liste}
