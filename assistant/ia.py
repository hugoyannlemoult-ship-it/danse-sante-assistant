"""L'IA qui écrit les accroches : elle propose, l'appli contrôle, Christelle décide.

Un petit modèle de langue, exécuté sur l'ordinateur par Ollama, écrit en une fois plusieurs
accroches, et choisit pour chacune le message qui va avec. Il ne fabrique pas la vidéo.
En option, Gemini (Google, en ligne) passe en premier ; l'IA locale prend le relais s'il ne répond
pas. Les deux reçoivent les mêmes questions et leurs textes passent les mêmes contrôles.

Un petit modèle se trompe souvent. On lui demande donc peu, et on vérifie :
1. le message, qui informe, est choisi parmi des phrases des fiches : rien ne peut y être inventé ;
2. l'accroche passe par `controler_texte` (règles des fiches, longueur, formules creuses, déjà vu) ;
   il en écrit deux par idée et la première qui convient est gardée ;
3. les idées refusées, et elles seules, lui sont redemandées une fois avec la raison ;
4. s'il échoue, s'il est trop lent ou absent, des textes des fiches prennent la place (`idees.py`).
"""

from __future__ import annotations

import json
import os
import random
import re
import sys
import threading
import time
import tomllib
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .export import MOIS
from .modeles import Activite
from .textes import ecarts

LIGNE_MAX = 25  # comme dans generation.py
LIGNES = {"accroche": 2, "message": 3}
ESSAIS = 2

# En plus des règles des fiches : ce qu'un modèle invente volontiers et que l'appli ne peut pas vérifier.
INVENTIONS = [
    (r"\d", "aucun chiffre, aucune date ni horaire"),
    (r"https?:|www\.|\.fr\b|\.com\b|@|#", "aucune adresse, aucun hashtag"),
    (r"\b(offert|promo|r[ée]duction|remise|tarif|prix)", "ne parle pas de prix"),
    (r"places? (limit|restant)|derni[èe]res? places?|d[ée]p[êe]che", "pas de fausse urgence"),
    (r"m[ée]decin|ordonnance|rembours|m[ée]dicament|douleur|r[ée]duire|am[ée]liore|pr[ée]vien(t|dra)|maigrir|perdre du poids",
     "aucune promesse sur la santé"),
    (r"mat[ée]riel|dipl[ôo]m|professionnel|certifi|expert|assurance", "n'invente rien sur l'organisation ni les diplômes"),
    (r"\b(tu|toi|ton|tes)\b", "vouvoie le lecteur"),
    (r"\(e\)|·", "pas d'écriture avec parenthèses ou points médians"),
    (r"\b(meilleure?s?|n°|num[ée]ro un|garanti\w*)\b", "pas de superlatif ni de garantie"),
]


Texte = tuple[list[str], list[str]]  # lignes de l'accroche, lignes du message


class IAIndisponible(RuntimeError):
    """L'IA n'a pas donné de réponse utilisable ; l'appli s'en passe."""


@dataclass(frozen=True)
class Reglages:
    active: bool = False
    modele: str = ""
    adresse: str = "http://127.0.0.1:11434"
    delai_s: float = 120


def lire_reglages(chemin: Path) -> Reglages:
    try:
        d = tomllib.loads(Path(chemin).read_text(encoding="utf-8"))
        return Reglages(bool(d.get("active", True)), str(d["modele"]), str(d.get("adresse", Reglages.adresse)).rstrip("/"),
                        float(d.get("delai_s", 120)))
    except (OSError, KeyError, TypeError, ValueError):  # fichier absent ou mal écrit : l'appli marche sans IA
        return Reglages()


@dataclass(frozen=True)
class ReglagesGemini:
    cle: str = field(default="", repr=False)  # jamais affichée
    modele: str = "gemini-helium"
    adresse: str = "https://generativelanguage.googleapis.com/v1beta"
    delai_s: float = 30


def lire_reglages_gemini(chemin: Path, fichier_cle: Path) -> ReglagesGemini:
    """Sans clé (variable GEMINI_API_KEY ou fichier secrets/gemini.key), rien n'est envoyé en ligne."""
    try:
        d = tomllib.loads(Path(chemin).read_text(encoding="utf-8")).get("gemini", {})
        cle = os.environ.get("GEMINI_API_KEY") or (
            Path(fichier_cle).read_text(encoding="utf-8-sig") if Path(fichier_cle).is_file() else "")
        return ReglagesGemini(cle.strip() if d.get("active", False) else "", str(d.get("modele", ReglagesGemini.modele)),
                              delai_s=float(d.get("delai_s", 30)))
    except (OSError, AttributeError, TypeError, ValueError):
        return ReglagesGemini()


# --- Contrôle des textes ---------------------------------------------------------------------

def _repartir(texte: str, largeur: int) -> list[str]:
    lignes: list[str] = []
    for mot in re.split(r"\s+(?![?!:;»])", texte.strip()):
        if lignes and len(lignes[-1]) + 1 + len(mot) <= largeur:
            lignes[-1] += " " + mot
        else:
            lignes.append(mot)
    return lignes


def couper(texte: str, lignes_max: int) -> list[str] | None:
    """Répartit une phrase en lignes de 25 caractères au plus ; None si elle est trop longue."""
    lignes = _repartir(texte, LIGNE_MAX)
    if len(lignes) > lignes_max or any(len(x) > LIGNE_MAX for x in lignes):
        return None
    for largeur in range(LIGNE_MAX - 1, 0, -1):  # lignes de longueurs proches : pas de mot seul à la fin
        plus_etroites = _repartir(texte, largeur)
        if len(plus_etroites) > len(lignes) or any(len(x) > largeur for x in plus_etroites):
            break
        lignes = plus_etroites
    return lignes


def nettoyer(texte) -> str:
    """Retire ce qu'un modèle ajoute souvent : guillemets, astérisques, émojis (absents des polices)."""
    texte = re.sub(r"[\"“”*_`]|[^\u0000-\u024F\u2010-\u2027\u20AC\s]", "", str(texte or "")).replace("’", "'")
    texte = re.sub(r"\s+", " ", texte).strip()
    return re.sub(r"(?<=[^\s?!])([?!])", r" \1", texte)


def ressemble(a: str, b: str) -> bool:
    """Deux accroches trop proches : au moins 60 % de mots en commun, ou les deux mêmes premiers mots."""
    ma, mb = (re.findall(r"\w+", x.casefold()) for x in (a, b))
    if not ma or not mb:
        return False
    return ma[:2] == mb[:2] or len(set(ma) & set(mb)) >= 0.6 * min(len(set(ma)), len(set(mb)))


def controler_texte(accroche: str, deja_vues: list[str]) -> list[str]:
    """Ce qui ne va pas dans une accroche (vide si tout va bien)."""
    problemes = ecarts(accroche)
    problemes += [aide for motif, aide in INVENTIONS if re.search(motif, accroche, re.IGNORECASE)]
    if creux := re.search(CREUX, accroche, re.IGNORECASE):
        problemes.append(f"mot à éviter (« {creux.group()} »), dis quelque chose de concret et de gai")
    if len(accroche) < 8:
        problemes.append("accroche trop courte")
    elif couper(accroche, LIGNES["accroche"]) is None:
        problemes.append(f"{LIGNES['accroche'] * 20} caractères au maximum (tu en as écrit {len(accroche)})")
    if any(ressemble(accroche, vue) for vue in deja_vues):
        problemes.append("ressemble à une autre accroche, trouve une autre idée")
    return problemes


# --- Le modèle ---------------------------------------------------------------------------------

CONSIGNE = """Tu écris l'accroche de courtes pubs vidéo en français pour Danse Santé, l'association de danse de Christelle.
Parle comme une personne chaleureuse et drôle qui invite une voisine : mots de tous les jours, vouvoiement, français correct.
Pour chaque idée :
- a et b : deux accroches différentes, de 3 à 7 mots ({a} caractères au maximum). Concret : un geste, une chaise, une chanson, un rire, une hésitation. Jamais de formule vague comme « Laissez votre énergie vibrer ».
- message : le numéro du message qui répond le mieux à tes accroches.
Interdits : prix, « gratuit », chiffres, dates, horaires, lieux, promesse de guérison ou de bienfait médical, émojis.
Les idées doivent être très différentes les unes des autres. L'ambiance donne le ton."""


# Une par idée, tirée au sort : sans elle, un petit modèle commence toujours par « Envie de… ».
FORMES = [
    "une question simple sur une envie ou un souvenir",
    "une excuse du lecteur, retournée avec humour",
    "une invitation directe et rassurante",
    "un petit moment vécu pendant le cours",
    "trois groupes de mots rythmés",
    "un contraste entre ce que le lecteur redoute et ce qu'il va vivre",
    "une phrase que se dit le lecteur",
]

# Les formules creuses qu'un petit modèle affectionne : elles sonnent bien et ne disent rien. Et des
# mots qui supposent une fragilité du lecteur (« perdu », « inhibitions »), déplacés dans une pub.
CREUX = (r"vibr|[ée]nergie|harmoni|reconnect|ressourc|s'exprimer|[ée]panoui|lib[ée]r|voyage|magie|souffle|[âa]me\b"
         r"|int[ée]rieur|laissez-vous|votre corps|espace (de|pour|bienveillant)|sensation|instant pr[ée]sent|s'[ée]veill"
         r"|\bperdue?\b|inhibition|rem[ée]mor|\bc'est ça\b|\b(bleu|violet|prune|rouge)")


def _saison(jour: date) -> str:
    return ["hiver", "printemps", "été", "automne"][(jour.month % 12) // 3]


def demande(activite: Activite, ambiances: list[str], messages: list[list[str]], deja_vues: list[str], jour: date, alea: random.Random) -> str:
    """La fiche, puis une ligne par idée avec son sujet, sa forme et son ambiance."""
    lignes = [f"Activité : {activite.nom}", f"Public : {activite.public}", f"À faire comprendre : {activite.message_cle}",
              f"Saison : {_saison(jour)} ({MOIS[jour.month - 1]}). N'en parle que si c'est naturel."]
    exemples = alea.sample(activite.pub_accroches, min(4, len(activite.pub_accroches)))
    if exemples:
        lignes.append("Le ton attendu, à ne pas recopier : " + " / ".join(exemples))
    if deja_vues:
        lignes.append("Accroches déjà utilisées, à ne pas imiter : " + " / ".join(deja_vues[:5]))
    angles = alea.sample(activite.angles, len(activite.angles))
    formes = alea.sample(FORMES, len(FORMES))
    for i, ambiance in enumerate(ambiances):
        angle = angles[i % len(angles)]
        sujet = re.sub(r"^Nouveau en \w+ : ", "", angle.sujet)
        lignes.append(f"idee{i + 1}. Sujet : {sujet}. {angle.texte} Accroche : {formes[i % len(formes)]}. Ambiance : {ambiance}. "
                      + "Messages : " + " ".join(f"{n}) {m}" for n, m in enumerate(messages[i], 1)))
    return "\n".join(lignes)


def schema(choix: dict[str, int]) -> dict:
    """`choix` : pour chaque idée, le nombre de messages proposés."""
    texte = {"type": "string"}
    return {"type": "object", "required": list(choix), "properties": {
        cle: {"type": "object", "required": ["a", "b", "message"], "properties": {
            "a": texte, "b": texte, "message": {"type": "integer", "enum": list(range(1, n + 1))}}}
        for cle, n in choix.items()}}


class IALocale:
    locale = True  # occupe le processeur : elle attend son tour avec les vidéos

    def __init__(self, reglages: Reglages):
        self.reglages = reglages
        self._verrou = threading.Lock()  # une question à la fois : le modèle occupe tout le processeur
        # Sans proxy : l'adresse est sur cet ordinateur.
        self._ouvrir = urllib.request.build_opener(urllib.request.ProxyHandler({})).open

    @property
    def moteurs(self) -> list[IALocale]:
        return [self]

    def _appel(self, chemin: str, corps: dict | None, delai: float) -> dict:
        requete = urllib.request.Request(self.reglages.adresse + chemin, headers={"Content-Type": "application/json"},
                                         data=None if corps is None else json.dumps(corps).encode())
        with self._ouvrir(requete, timeout=delai) as r:
            return json.load(r)

    def prete(self) -> bool:
        """Ollama répond et le modèle est téléchargé."""
        if not self.reglages.active:
            return False
        try:
            noms = {m.get("name", "") for m in self._appel("/api/tags", None, 1.5).get("models", [])}
        except (OSError, ValueError, AttributeError):
            return False
        modele = self.reglages.modele
        return modele in noms or f"{modele}:latest" in noms

    def _converser(self, messages: list[dict], format_: dict, limite: float) -> str:
        reste = limite - time.monotonic()
        if reste <= 1:
            raise IAIndisponible("trop lente")
        try:
            r = self._appel("/api/chat", {
                "model": self.reglages.modele, "messages": messages, "format": format_, "stream": False, "think": False,
                "keep_alive": "3m",  # puis la mémoire est rendue, pour la fabrication des vidéos
                "options": {"temperature": 0.9, "num_predict": 400, "num_ctx": 3072}}, reste)
            return r["message"]["content"]
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise IAIndisponible(str(e)) from e

    def proposer(self, activite: Activite, ambiances: list[str], messages: list[list[str]], deja_vues: list[str],
                 jour: date | None = None, alea: random.Random | None = None) -> list[Texte | None]:
        """Pour chaque ambiance, une accroche et un des `messages` proposés ; None si l'idée est refusée."""
        limite = time.monotonic() + self.reglages.delai_s
        if not self._verrou.acquire(timeout=self.reglages.delai_s):
            raise IAIndisponible("déjà occupée")
        try:
            possibles = {f"idee{i + 1}": m for i, m in enumerate(messages)}
            idees: dict[str, Texte | None] = dict.fromkeys(possibles)
            vues, debuts = [*deja_vues, *activite.pub_accroches], set()  # il aime recopier ses exemples
            echange = [{"role": "system", "content": CONSIGNE.format(a=LIGNES["accroche"] * 20)},
                       {"role": "user", "content": demande(activite, ambiances, messages, deja_vues, jour or date.today(),
                                                           alea or random.SystemRandom())}]
            for _ in range(ESSAIS):
                manquantes = [c for c, texte in idees.items() if texte is None]
                if not manquantes:
                    break
                try:
                    brut = self._converser(echange, schema({c: len(possibles[c]) for c in manquantes}), limite)
                except IAIndisponible:
                    if len(manquantes) == len(idees):
                        raise
                    break  # les idées déjà acceptées restent bonnes
                refus = []
                for cle in manquantes:
                    accroche, message, problemes = self._lire(brut, cle, possibles[cle], vues, debuts)
                    if problemes:
                        refus.append(f"{cle} : {', '.join(problemes)}")
                    else:
                        vues.append(accroche)
                        debuts.add(accroche.split(" ")[0])
                        idees[cle] = (couper(accroche, LIGNES["accroche"]), couper(message, LIGNES["message"]))
                echange += [{"role": "assistant", "content": brut},
                            {"role": "user", "content": "À corriger. " + " ; ".join(refus) + ". Réécris seulement ces idées."}]
            return list(idees.values())
        finally:
            self._verrou.release()

    @staticmethod
    def _lire(brut: str, cle: str, messages: list[str], vues: list[str], debuts: set[str]) -> tuple[str, str, list[str]]:
        """La première des deux accroches qui convient, sinon les raisons du refus de la dernière."""
        try:
            idee = json.loads(brut)[cle]
            accroches, message = [nettoyer(idee["a"]), nettoyer(idee["b"])], messages[int(idee["message"]) - 1]
        except (ValueError, KeyError, TypeError, IndexError):
            return "", "", ["réponse illisible"]
        for accroche in accroches:
            problemes = controler_texte(accroche, vues)
            debut = accroche.split(" ")[0]
            if debut in debuts:
                problemes.append(f"commence par un autre mot que « {debut} »")
            if not problemes:
                break
        return accroche, message, problemes


class IAGemini(IALocale):
    """Gemini, par l'API Interactions de Google. N'envoie que la fiche d'activité et d'anciennes accroches."""

    locale = False

    def __init__(self, reglages: ReglagesGemini):
        super().__init__(reglages)
        self._ouvrir = urllib.request.urlopen

    def prete(self) -> bool:
        return bool(self.reglages.cle)

    def _converser(self, messages: list[dict], format_: dict, limite: float) -> str:
        reste = limite - time.monotonic()
        if reste <= 1:
            raise IAIndisponible("trop lente")
        consigne, *echange = [m["content"] for m in messages]
        # Une seule question sans mémoire chez Google : une correction renvoie donc tout l'échange.
        corps = {"model": self.reglages.modele, "store": False, "system_instruction": consigne, "input": "\n\n".join(echange),
                 "response_format": {"type": "text", "mime_type": "application/json", "schema": format_},
                 "generation_config": {"thinking_level": "low"}}
        requete = urllib.request.Request(self.reglages.adresse + "/interactions", data=json.dumps(corps).encode(), headers={
            "Content-Type": "application/json", "x-goog-api-key": self.reglages.cle})
        try:
            with self._ouvrir(requete, timeout=reste) as r:
                etapes = json.load(r)["steps"]
            return "".join(c.get("text", "") for e in etapes if e["type"] == "model_output" for c in e["content"])
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:  # clé refusée, quota atteint, hors ligne…
            print(f"Gemini n'a pas répondu ({e}).", file=sys.stderr)
            raise IAIndisponible(str(e)) from e


class Equipe:
    """Plusieurs IA, dans l'ordre où les essayer."""

    def __init__(self, *moteurs: IALocale):
        self.moteurs = list(moteurs)

    def prete(self) -> bool:
        return any(m.prete() for m in self.moteurs)
