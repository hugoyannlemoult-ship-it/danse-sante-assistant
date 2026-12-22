"""Fonction F2 — rédiger le texte de chaque publication, adapté à son réseau.

Les textes sont **assemblés à partir des fiches de cible** (config/activites.toml) : sujet,
paragraphe de l'angle, message clé, appel à l'action, hashtags. C'est déterministe,
gratuit et explicable : la même entrée donne toujours le même texte, et chaque phrase vient
d'une fiche validée. Un modèle de langue pourra plus tard proposer des variantes, en passant
par le même contrôle.

Chaque texte est ensuite **contrôlé** : les règles des fiches (pas de prix, pas de cours
gratuit, pas de certificat obligatoire, pas de promesse de guérison) et les limites de
longueur du réseau. Les écarts sont listés dans `publication.alertes`, pour Christelle.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .modeles import Activite, Publication, Reseau


@dataclass(frozen=True)
class RegleReseau:
    longueur_max: int  # au-delà, le texte est jugé trop long pour le réseau
    nb_hashtags: int
    liens_cliquables: bool


# Longueurs volontairement plus courtes que les limites techniques des réseaux :
# un texte court est davantage lu, surtout sur téléphone.
REGLES = {
    Reseau.FACEBOOK: RegleReseau(longueur_max=800, nb_hashtags=3, liens_cliquables=True),
    Reseau.INSTAGRAM: RegleReseau(longueur_max=1000, nb_hashtags=8, liens_cliquables=False),
    Reseau.YOUTUBE: RegleReseau(longueur_max=1000, nb_hashtags=3, liens_cliquables=True),
}
TITRE_YOUTUBE_MAX = 100  # limite imposée par YouTube

INTERDITS = [
    (r"€|\d+\s*euros?\b", "Prix affiché : les tarifs ne sont pas encore fixés"),
    (r"\bgratuit", "« Gratuit » : il n'existe pas de cours d'essai gratuit"),
    (r"certificat[^.]{0,30}\b(obligatoire|exigé|requis|indispensable)",
     "Certificat médical présenté comme obligatoire (il ne l'est pas nécessairement)"),
    (r"\bgu[ée]ri|\bsoign(e|er|ez|ons)\b|\bth[ée]rapeuti|\bmiracle|\bsoulag",
     "Promesse de soin ou de guérison : rester informatif"),
]


def ecarts(texte: str) -> list[str]:
    """Règles des fiches non respectées par un texte quelconque (vide si tout va bien)."""
    return [message for motif, message in INTERDITS if re.search(motif, texte, re.IGNORECASE)]


def controler(publication: Publication) -> list[str]:
    """Liste des règles non respectées par le texte (vide si tout va bien)."""
    alertes = ecarts(f"{publication.titre}\n{publication.texte}")
    regle = REGLES[publication.reseau]
    if len(publication.texte) > regle.longueur_max:
        alertes.append(f"Texte long pour {publication.reseau.value} : "
                       f"{len(publication.texte)} caractères (conseillé : {regle.longueur_max})")
    if publication.reseau is Reseau.YOUTUBE and len(publication.titre) > TITRE_YOUTUBE_MAX:
        alertes.append(f"Titre YouTube trop long : {len(publication.titre)} caractères (maximum {TITRE_YOUTUBE_MAX})")
    return alertes


def _hashtags(activites: list[Activite], reseau: Reseau) -> str:
    vus: list[str] = ["#Shorts"] if reseau is Reseau.YOUTUBE else []
    # On prend les hashtags à tour de rôle dans chaque activité, du plus important au moins important.
    for rang in range(max(len(a.hashtags) for a in activites)):
        for a in activites:
            if rang < len(a.hashtags) and a.hashtags[rang] not in vus:
                vus.append(a.hashtags[rang])
    return " ".join(vus[: REGLES[reseau].nb_hashtags])


def _adapter_liens(texte: str, reseau: Reseau) -> str:
    if REGLES[reseau].liens_cliquables:
        return texte
    return texte.replace("dansesante.fr", "dansesante.fr (lien en bio)")


def rediger(publication: Publication, activites: dict[str, Activite]) -> Publication:
    """Remplit `titre`, `texte` et `alertes` de la publication, et la renvoie."""
    concernees = [activites[c] for c in publication.activite.split("+")]
    reseau = publication.reseau

    if len(concernees) == 1:
        a = concernees[0]
        corps = [p for p in (publication.developpement, a.message_cle, a.appel) if p]
    else:  # événement commun à plusieurs activités
        corps = [f"• {a.nom} : {a.message_cle}" for a in concernees]
        corps = ["\n".join(corps),
                 "Pour toute question ou pour vous inscrire, écrivez à Christelle en message privé "
                 "ou rendez-vous sur dansesante.fr."]

    hashtags = _hashtags(concernees, reseau)
    if reseau is Reseau.YOUTUBE:
        publication.titre = f"{publication.sujet} | Danse Santé"
        texte = "\n\n".join(corps + [hashtags])
    else:
        publication.titre = ""
        texte = "\n\n".join([publication.sujet] + corps + [hashtags])

    publication.texte = _adapter_liens(texte, reseau)
    publication.alertes = controler(publication)
    return publication


def rediger_tout(publications: list[Publication], activites: dict[str, Activite]) -> list[Publication]:
    for p in publications:
        rediger(p, activites)
    return publications
