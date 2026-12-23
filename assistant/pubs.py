"""Les huit pubs de l'année, et leur passage sur Facebook et Instagram.

    config/pubs.toml           le planning : ambiance, posture, mois, consignes, textes
    medias/pubs/pubs.json      la vidéo de chaque pub, et les passages préparés
    medias/pubs/decisions.json les décisions de Christelle (mêmes règles que le calendrier)

Un **passage** est une pub publiée un jour, à une heure, sur un réseau. La même pub repasse
plusieurs fois pendant son trimestre, avec un autre texte. Le parcours :

    ma vidéo -> un son proposé -> texte, jour et heure proposés -> validation (R1, R3) -> envoi

`Facteur` envoie les passages validés à l'heure dite, tant que l'appli est ouverte.
"""

from __future__ import annotations

import calendar
import secrets
import tempfile
import threading
import tomllib
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

from . import conseils, musiques, son
from .config import ErreurConfiguration
from .fichiers import ecrire_json, lire_json
from .modeles import Activite, Publication, Reseau, Statut
from .publication import EchecEnvoi
from .textes import controler, rediger
from .validation import ActionImpossible, Registre, lire_heure, lire_musique
from .videotheque import Videotheque

FICHIER = Path(__file__).resolve().parent.parent / "config" / "pubs.toml"
RESEAUX = (Reseau.FACEBOOK, Reseau.INSTAGRAM)  # YouTube : par le calendrier
RETARD_MAX = timedelta(hours=12)  # appli fermée à l'heure dite : au-delà, on ne publie plus tout seul
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
        "octobre", "novembre", "décembre")


@dataclass(frozen=True)
class Pub:
    code: str
    nom: str
    ambiance: str
    couleur: str
    posture: str  # nom affiché
    consignes: tuple[str, ...]
    mois: tuple[int, ...]  # mois consécutifs d'une même année
    activite: str
    maison: tuple[str, ...]
    recherches: tuple[str, ...]
    textes: tuple[dict, ...]  # {"accroche", "texte"}

    def periode(self, aujourd_hui: date) -> tuple[date, date]:
        """La période en cours, sinon la prochaine."""
        annee = aujourd_hui.year + (aujourd_hui.month > self.mois[-1])
        fin = calendar.monthrange(annee, self.mois[-1])[1]
        return date(annee, self.mois[0], 1), date(annee, self.mois[-1], fin)


@dataclass(frozen=True)
class Occasion:
    code: str
    nom: str
    accroche: str
    texte: str
    fixe: tuple[int, int] | None = None  # (mois, jour)
    premier_dimanche: int | None = None  # numéro du mois

    def jour(self, annee: int) -> date:
        if self.fixe:
            return date(annee, *self.fixe)
        premier = date(annee, self.premier_dimanche, 1)
        return premier + timedelta(days=(6 - premier.weekday()) % 7)


@dataclass(frozen=True)
class Plan:
    pubs: dict[str, Pub]
    occasions: dict[str, Occasion]
    ecart_jours: int
    ecart_meme_pub: int

    def occasions_de(self, pub: Pub, aujourd_hui: date) -> list[tuple[Occasion, date]]:
        """Celles qui tombent dans la période de la pub et ne sont pas passées."""
        debut, fin = pub.periode(aujourd_hui)
        jours = ((o, o.jour(debut.year)) for o in self.occasions.values())
        return [(o, j) for o, j in jours if max(debut, aujourd_hui) <= j <= fin]


def charger_plan(activites: dict[str, Activite], chemin: Path = FICHIER) -> Plan:
    d = tomllib.loads(Path(chemin).read_text(encoding="utf-8"))
    try:
        pubs = {}
        for p in d["pub"]:
            posture = d["posture"][p["posture"]]
            pub = Pub(p["code"], p["nom"], p["ambiance"], p["couleur"], posture["nom"],
                      (f"Ambiance : {p['ambiance']}", *posture["consignes"], *d["consignes"]),
                      tuple(p["mois"]), p["activite"], tuple(p["maison"]), tuple(p["recherches"]), tuple(p["textes"]))
            if pub.activite not in activites:
                raise ValueError(f"activité inconnue « {pub.activite} »")
            if not pub.textes or not all(t["accroche"] and t["texte"] for t in pub.textes):
                raise ValueError(f"textes manquants pour « {pub.nom} »")
            pubs[pub.code] = pub
        occasions = {o["code"]: Occasion(o["code"], o["nom"], o["accroche"], o["texte"],
                                         tuple(o["jour"]) if "jour" in o else None, o.get("premier_dimanche"))
                     for o in d.get("occasion", [])}
        return Plan(pubs, occasions, d["ecart_jours"], d["ecart_meme_pub"])
    except (KeyError, ValueError, IndexError) as e:
        raise ErreurConfiguration(f"{chemin} : {e}") from e


def proposer_date(pub: Pub, reseau: Reseau, passages: list[Publication], plan: Plan,
                  maintenant: datetime) -> tuple[date, str, str]:
    """(jour, heure, pourquoi) : le prochain bon créneau du réseau, assez loin des autres pubs."""
    reperes = conseils.reperes()
    debut, fin = pub.periode(maintenant.date())
    pris = [p for p in passages if p.reseau is reseau and p.statut is not Statut.REFUSEE]

    def libre(jour: date) -> bool:
        return all(abs((p.jour - jour).days) >= (plan.ecart_meme_pub if p.sujet == pub.nom else plan.ecart_jours)
                   for p in pris)

    jours = []
    jour = max(debut, maintenant.date())
    while jour <= fin:
        heure, pourquoi = reperes.creneaux[reseau][jour.weekday()]
        if datetime.fromisoformat(f"{jour}T{heure}") > maintenant:
            jours.append((jour, heure, pourquoi))
        jour += timedelta(days=1)
    if not jours:  # dernier soir de la période
        demain = maintenant.date() + timedelta(days=1)
        return demain, *reperes.creneaux[reseau][demain.weekday()]
    libres = [c for c in jours if libre(c[0])]
    if libres:
        return next((c for c in libres if c[0].weekday() in reperes.forts[reseau]), libres[0])
    return max(jours, key=lambda c: min(abs((p.jour - c[0]).days) for p in pris))  # le plus loin des autres


class Pubs:
    """Les vidéos et les passages des pubs, partagés par tous les appareils connectés."""

    def __init__(self, dossier: Path, videos: Videotheque, diffuseur, chemin_plan: Path = FICHIER):
        self.fichier = Path(dossier) / "pubs.json"
        self.registre = Registre(Path(dossier) / "decisions.json")
        self.videos = videos
        self.diffuseur = diffuseur
        self.chemin_plan = chemin_plan
        self.en_cours: set[str] = set()
        self.reveil = threading.Event()  # « publier maintenant » n'attend pas le prochain tour
        self._verrou = threading.RLock()

    def plan(self, activites: dict[str, Activite]) -> Plan:
        return charger_plan(activites, self.chemin_plan)

    # --- Données ------------------------------------------------------------------------------
    def _lire(self) -> dict:
        return lire_json(self.fichier, {"videos": {}, "passages": []})

    def _changer(self, ident: str, **valeurs) -> None:
        with self._verrou:
            d = self._lire()
            next(x for x in d["passages"] if x["id"] == ident).update(valeurs)
            ecrire_json(self.fichier, d)

    def _essais(self) -> set[str]:
        """Passages « publiés » en simulation : personne ne les a vus."""
        return {x["id"] for x in self._lire()["passages"] if x.get("essai")}

    def passages(self, activites: dict[str, Activite]) -> list[Publication]:
        """Du plus proche au plus lointain, avec les décisions de Christelle."""
        plan, d = self.plan(activites), self._lire()
        resultat = []
        for x in d["passages"]:
            pub = plan.pubs.get(x["pub"])
            a = activites[pub.activite if pub else x["activite"]]
            resultat.append(Publication(
                jour=date.fromisoformat(x["jour"]), reseau=Reseau(x["reseau"]), activite=a.code,
                sujet=pub.nom if pub else x["nom"], public=a.public, objectif=a.action, format="Vidéo verticale",
                repere=x["id"], texte=x["texte"]))
        self.registre.appliquer(resultat)
        details = {x["id"]: x for x in d["passages"]}
        for p in resultat:  # ici, l'heure, la musique et la vidéo sont gardées avec le passage
            x = details[p.repere]
            p.heure, p.musique, p.video = x["heure"], x["musique"], x["video"]
            p.alertes = controler(p)
        return sorted(resultat, key=lambda p: (p.jour, p.heure, p.reseau.value))

    def _passage(self, ident: str, activites: dict[str, Activite]) -> Publication:
        p = next((p for p in self.passages(activites) if p.repere == ident), None)
        if p is None:
            raise ActionImpossible("Ce passage n'existe plus : rechargez la page.")
        if ident in self.en_cours:
            raise ActionImpossible("L'envoi est en cours : attendez qu'il se termine.")
        return p

    def _pub(self, code: str, activites: dict[str, Activite]) -> Pub:
        pub = self.plan(activites).pubs.get(code)
        if pub is None:
            raise ActionImpossible("Cette pub n'est pas dans le planning.")
        return pub

    # --- Étape 1 : ma vidéo ---------------------------------------------------------------------
    def choisir_video(self, code: str, video: str, activites: dict[str, Activite]) -> None:
        self._pub(code, activites)
        fiche = self.videos.lire(video)
        with self._verrou:
            d = self._lire()
            d["videos"][code] = {"id": fiche["id"], "nom": fiche["nom"]}
            ecrire_json(self.fichier, d)

    # --- Étape 2 et 3 : le son, le texte et le moment proposés -------------------------------------
    def proposer(self, code: str, activites: dict[str, Activite], video: str = "", occasion: str = "",
                 maintenant: datetime | None = None) -> dict:
        maintenant = maintenant or datetime.now()
        plan, pub = self.plan(activites), self._pub(code, activites)
        essais = self._essais() if self.diffuseur.nom != "simulation" else set()
        passages = [p for p in self.passages(activites) if p.repere not in essais]
        fete = next(((o, j) for o, j in plan.occasions_de(pub, maintenant.date()) if o.code == occasion), None)
        entendu = son.a_du_son(self.videos.chemin(video)) if video else None
        catalogue, activite = musiques.catalogue(), activites[pub.activite]
        reseaux = {}
        for r in RESEAUX:
            deja = sum(p.sujet == pub.nom and p.reseau is r and p.statut is not Statut.REFUSEE for p in passages)
            jour, heure, pourquoi = proposer_date(pub, r, passages, plan, maintenant)
            t = pub.textes[deja % len(pub.textes)]
            if fete:
                jour, heure = fete[1], conseils.MATIN
                pourquoi = f"C'est le jour de la {fete[0].nom[0].lower()}{fete[0].nom[1:]} : le texte en parle dès le matin."
                t = {"accroche": fete[0].accroche, "texte": fete[0].texte}
            texte = rediger(Publication(jour=jour, reseau=r, activite=pub.activite, sujet=t["accroche"], public="",
                                        objectif="", format="", developpement=t["texte"]), activites).texte
            reseaux[r.value] = {"choisi": r in activite.reseaux, "jour": jour.isoformat(), "heure": heure,
                                "pourquoi": pourquoi, "texte": texte, "deja": deja}
        return {"son": entendu, "maison": [c for c in pub.maison if c in catalogue],
                "recherches": pub.recherches, "reseaux": reseaux}

    def preparer(self, code: str, demande: dict, activites: dict[str, Activite],
                 maintenant: datetime | None = None) -> list[str]:
        """Crée un passage par réseau, à valider. Met la musique du projet dans la vidéo si besoin."""
        pub = self._pub(code, activites)
        musique = lire_musique(demande.get("musique"))
        if musique is None:
            raise ActionImpossible("Choisissez le son de la vidéo.")
        envois = demande.get("envois")
        if not isinstance(envois, list) or not envois:
            raise ActionImpossible("Choisissez au moins un réseau.")
        nouveaux = []
        for e in envois:
            if e.get("reseau") not in [r.value for r in RESEAUX]:
                raise ActionImpossible("Réseau inconnu.")
            nouveaux.append({"id": f"pub-{secrets.token_hex(4)}", "pub": code, "nom": pub.nom,
                             "activite": pub.activite, "reseau": e["reseau"], "musique": musique,
                             **self._moment(e, maintenant or datetime.now()), "texte": self._texte(e)})
        fiche = self.videos.lire(str(demande.get("video", "")))
        self.choisir_video(code, fiche["id"], activites)
        if musique["type"] == "maison":
            fiche = self._sonoriser(fiche, musique)
        with self._verrou:
            d = self._lire()
            for n in nouveaux:
                n["video"] = {"id": fiche["id"], "nom": fiche["nom"]}
            d["passages"] += nouveaux
            ecrire_json(self.fichier, d)
        return [n["id"] for n in nouveaux]

    @staticmethod
    def _texte(demande: dict) -> str:
        texte = str(demande.get("texte", "")).strip()
        if not texte:
            raise ActionImpossible("Le texte ne peut pas être vide.")
        return texte

    @staticmethod
    def _moment(demande: dict, maintenant: datetime) -> dict:
        heure = lire_heure(demande.get("heure"))
        try:
            moment = datetime.fromisoformat(f"{date.fromisoformat(str(demande.get('jour')))}T{heure}")
        except ValueError:
            raise ActionImpossible("Date invalide.") from None
        if moment < maintenant - timedelta(minutes=5):
            raise ActionImpossible("Ce moment est déjà passé : choisissez une date à venir.")
        return {"jour": moment.date().isoformat(), "heure": heure}

    def _sonoriser(self, fiche: dict, musique: dict) -> dict:
        origine = {"video": fiche["id"], "musique": musique["code"]}
        deja = next((v for v in self.videos.lister() if v.get("origine") == origine), None)
        if deja:
            return deja
        with tempfile.TemporaryDirectory(dir=self.videos.racine) as dossier:
            sortie = Path(dossier) / "sortie.mp4"
            son.sonoriser(self.videos.chemin(fiche["id"]), musique["code"], sortie)
            with sortie.open("rb") as f:
                return self.videos.ajouter(f"{fiche['nom']} + {musique['titre']}", f, sortie.stat().st_size, origine)

    # --- Étape 4 : validation, puis envoi ------------------------------------------------------------
    def agir(self, ident: str, action: str, demande: dict, activites: dict[str, Activite],
             maintenant: datetime | None = None) -> None:
        maintenant = maintenant or datetime.now()
        with self._verrou:
            p = self._passage(ident, activites)
            if action == "valider":
                moment = {}
                if demande.get("maintenant"):
                    moment = {"jour": maintenant.date().isoformat(), "heure": f"{maintenant:%H:%M}"}
                else:  # validé trop tard, ou nouvel essai après un échec : il faut une autre date
                    self._moment({"jour": p.jour.isoformat(), "heure": p.heure}, maintenant)
                self.registre.decider(p, "valider", demande)
                self._changer(ident, **moment, envoi_commence=False, valide_en=self.diffuseur.nom)
                self.reveil.set()
            elif action == "modifier":
                moment = self._moment(demande, maintenant)
                self.registre.decider(p, "modifier", demande)  # R2 : à revalider
                self._changer(ident, **moment)
            elif action == "refuser":
                self.registre.decider(p, "refuser", demande)
            elif action == "fait" and p.statut is Statut.VALIDEE and a_la_main(p):
                self.registre.marquer(p, Statut.PUBLIEE, "Publiée à la main")
            else:
                raise ActionImpossible("Action impossible.")

    def envoyer_les_prets(self, activites: dict[str, Activite], maintenant: datetime | None = None) -> int:
        """Envoie les passages validés dont l'heure est arrivée (R1). Renvoie le nombre traité."""
        maintenant = maintenant or datetime.now()
        n = 0
        for p in self.passages(activites):
            with self._verrou:
                # Relu à chaque fois : la décision a pu changer pendant l'envoi précédent.
                p = next(x for x in self.passages(activites) if x.repere == p.repere)
                moment = datetime.fromisoformat(f"{p.jour}T{p.heure}")
                if p.statut is not Statut.VALIDEE or a_la_main(p) or moment > maintenant:
                    continue
                fiche = next(x for x in self._lire()["passages"] if x["id"] == p.repere)
                if not fiche.get("envoi_commence"):
                    self._changer(p.repere, envoi_commence=True, essai=self.diffuseur.nom == "simulation")
                self.en_cours.add(p.repere)
            n += 1
            try:
                if fiche.get("valide_en") != self.diffuseur.nom:
                    raise EchecEnvoi("Validée pendant les essais, quand rien ne partait. Validez-la à nouveau.")
                if fiche.get("envoi_commence"):  # l'appli s'est arrêtée au milieu : ne jamais risquer de publier deux fois
                    raise EchecEnvoi("L'envoi a été interrompu. Regardez sur la page si la pub y est avant de recommencer.")
                if maintenant - moment > RETARD_MAX:
                    raise EchecEnvoi("L'appli était fermée à l'heure prévue. Choisissez un nouveau moment.")
                self.registre.marquer(p, Statut.PUBLIEE, self.diffuseur.envoyer(p))
            except EchecEnvoi as e:
                self.registre.marquer(p, Statut.EN_ECHEC, str(e))
            except Exception as e:  # noqa: BLE001 — un imprévu doit se voir, pas bloquer les suivants
                self.registre.marquer(p, Statut.EN_ECHEC, f"Erreur inattendue ({type(e).__name__}). Vérifiez la page avant de recommencer.")
            finally:
                self.en_cours.discard(p.repere)
        return n

    # --- Affichage --------------------------------------------------------------------------------------
    def pour_ecran(self, activites: dict[str, Activite], aujourd_hui: date | None = None) -> dict:
        aujourd_hui = aujourd_hui or date.today()
        plan, videos, passages = self.plan(activites), self._lire()["videos"], self.passages(activites)
        pubs = []
        for pub in sorted(plan.pubs.values(), key=lambda p: p.periode(aujourd_hui)[0]):
            debut, fin = pub.periode(aujourd_hui)
            pubs.append({
                "code": pub.code, "nom": pub.nom, "ambiance": pub.ambiance, "couleur": pub.couleur, "posture": pub.posture,
                "consignes": pub.consignes, "debut": debut.isoformat(), "fin": fin.isoformat(),
                "en_ce_moment": debut <= aujourd_hui <= fin, "video": videos.get(pub.code),
                "occasions": [{"code": o.code, "nom": o.nom, "jour": j.isoformat()}
                              for o, j in plan.occasions_de(pub, aujourd_hui)]})
        essais = self._essais()
        historique = {p.repere: self.registre.historique(p.repere) for p in passages}
        return {
            "simulation": self.diffuseur.nom == "simulation", "pubs": pubs,
            "passages": [{
                "id": p.repere, "pub": p.sujet, "reseau": p.reseau.value, "jour": p.jour.isoformat(), "heure": p.heure,
                "texte": p.texte, "alertes": p.alertes, "musique": p.musique, "video": p.video,
                "statut": "en_cours" if p.repere in self.en_cours else p.statut.value, "a_la_main": a_la_main(p), "essai": p.repere in essais,
                "detail": historique[p.repere][-1]["detail"] if historique[p.repere] else "",
            } for p in passages if p.statut is not Statut.REFUSEE]}


def a_la_main(p: Publication) -> bool:
    """Un morceau du catalogue de Facebook ou d'Instagram s'ajoute dans leur appli, pas par la nôtre."""
    return bool(p.musique) and p.musique["type"] == "reseau"


class Facteur(threading.Thread):
    """Regarde toutes les 30 secondes s'il y a un passage validé à envoyer."""

    def __init__(self, pubs: Pubs, activites, pause: float = 30):
        super().__init__(daemon=True, name="facteur")
        self.pubs, self.activites, self.pause = pubs, activites, pause

    def run(self) -> None:
        while True:
            self.pubs.reveil.clear()
            try:
                self.pubs.envoyer_les_prets(self.activites())
            except Exception as e:  # noqa: BLE001 — fichier à corriger : on réessaie au tour suivant
                print(f"Envoi des pubs impossible pour l'instant : {e}")
            self.pubs.reveil.wait(self.pause)
