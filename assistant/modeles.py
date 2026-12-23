"""Objets métier de l'assistant.

Ce module ne fait aucun calcul : il décrit seulement les données manipulées par les
autres modules (planification, textes, visuels, validation, publication).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum


class Reseau(str, Enum):
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    YOUTUBE = "youtube"


class Statut(str, Enum):
    """Cycle de vie d'une publication (décision 0005).

    proposee -> validee | modifiee | reportee | refusee -> publiee | en_echec
    Seule une publication « validee » peut partir automatiquement (règle R1).
    """

    PROPOSEE = "proposee"
    MODIFIEE = "modifiee"  # modifiée après validation : repasse devant Christelle (R2)
    VALIDEE = "validee"
    REPORTEE = "reportee"
    REFUSEE = "refusee"
    PUBLIEE = "publiee"
    EN_ECHEC = "en_echec"


@dataclass(frozen=True)
class Angle:
    """Un sujet possible pour une activité, et le paragraphe qui le développe."""

    sujet: str
    texte: str = ""


@dataclass(frozen=True)
class Activite:
    """Une fiche de cible (docs/cadrage/01-cibles-par-activite.md)."""

    code: str
    nom: str
    public: str
    message_cle: str
    action: str
    indicateur: str
    reseaux: tuple[Reseau, ...]
    angles: tuple[Angle, ...]  # sujets possibles, utilisés à tour de rôle
    appel: str = ""  # phrase d'appel à l'action, à la fin des textes
    hashtags: tuple[str, ...] = ()
    pub_accroche: tuple[str, ...] = ()  # textes par défaut d'une pub vidéo (dossier fabrique/)
    pub_message: tuple[str, ...] = ()
    pub_accroches: tuple[str, ...] = ()  # autres accroches
    pub_messages: tuple[str, ...] = ()  # messages qui vont avec toutes les accroches
    mots_planning: tuple[str, ...] = ()  # mots qui la désignent dans l'agenda


@dataclass(frozen=True)
class Evenement:
    """Date imposée par Christelle (lancement, portes ouvertes, spectacle…)."""

    jour: date
    sujet: str
    activites: tuple[str, ...]
    reseaux: tuple[Reseau, ...]


@dataclass(frozen=True)
class Rythme:
    """Jours de publication habituels sur un réseau."""

    reseau: Reseau
    jours: tuple[int, ...]  # 0 = lundi … 6 = dimanche
    format: str
    max_par_mois: int | None = None


@dataclass(frozen=True)
class Priorites:
    """Ce que Christelle choisit pour le mois (fonction F1)."""

    annee: int
    mois: int
    poids: dict[str, int]  # code activité -> poids relatif (0 = pas ce mois-ci)
    rythmes: tuple[Rythme, ...]
    evenements: tuple[Evenement, ...] = ()
    jours_exclus: tuple[date, ...] = ()


@dataclass
class Publication:
    """Une proposition du calendrier : un sujet, un public, un objectif, une date, un réseau."""

    jour: date
    reseau: Reseau
    activite: str
    sujet: str
    public: str
    objectif: str
    format: str
    evenement: bool = False
    statut: Statut = Statut.PROPOSEE
    notes: list[str] = field(default_factory=list)
    developpement: str = ""  # paragraphe de l'angle choisi
    jour_prevu: date | None = None  # date d'origine, si la publication a été reportée
    repere: str = ""  # identifiant propre, pour une annonce tirée du planning
    limite: date | None = None  # jour de l'événement annoncé : inutile de publier après
    # Préparation de l'envoi (voir conseils.py et videotheque.py) :
    heure: str = ""  # « 19:00 » choisie par Christelle ; vide : l'heure conseillée
    musique: dict | None = None  # {"type", "titre", "code"}, voir MUSIQUES dans validation.py
    video: dict | None = None  # {"id", "nom"} : une vidéo de la vidéothèque
    # Rempli par textes.py (F2) :
    titre: str = ""  # YouTube uniquement
    texte: str = ""
    alertes: list[str] = field(default_factory=list)  # règles des fiches non respectées
