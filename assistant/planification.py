"""Fonction F1 — proposer le calendrier du mois à partir des priorités de Christelle.

Principe, en trois temps :

1. On liste les **créneaux** du mois : chaque jour où un réseau publie selon son rythme
   (par exemple Facebook le mardi, jeudi et samedi).
2. On place d'abord les **événements** imposés (lancement, portes ouvertes…) sur leur date.
3. On remplit les autres créneaux en donnant la main, à chaque fois, à l'activité la plus
   « en retard » par rapport à son poids : celle qui a le plus petit rapport
   publications déjà placées / poids. On évite aussi de publier deux fois de suite sur la
   même activité. Chaque activité fait tourner ses angles (sujets) dans l'ordre.

Le résultat est une **proposition** : chaque publication a le statut « proposee » et devra
être validée par Christelle (règle R1).
"""

from __future__ import annotations

import calendar
from collections import Counter
from datetime import date

from .modeles import Activite, Angle, Priorites, Publication, Reseau, Rythme

ORDRE_RESEAUX = {r: i for i, r in enumerate(Reseau)}


def _repartir(jours: list[date], maximum: int) -> list[date]:
    """Garde `maximum` jours répartis régulièrement dans la liste (ex. 2 vendredis sur 4)."""
    if maximum <= 0:
        return []
    if len(jours) <= maximum:
        return jours
    pas = len(jours) / maximum
    return [jours[int(i * pas + pas / 2)] for i in range(maximum)]


def creneaux(priorites: Priorites) -> list[tuple[date, Rythme]]:
    """Tous les couples (jour, rythme) où une publication est prévue, triés par date."""
    nb_jours = calendar.monthrange(priorites.annee, priorites.mois)[1]
    jours_du_mois = [
        date(priorites.annee, priorites.mois, j)
        for j in range(1, nb_jours + 1)
        if date(priorites.annee, priorites.mois, j) not in priorites.jours_exclus
    ]
    resultat: list[tuple[date, Rythme]] = []
    for rythme in priorites.rythmes:
        jours = [j for j in jours_du_mois if j.weekday() in rythme.jours]
        if rythme.max_par_mois is not None:
            jours = _repartir(jours, rythme.max_par_mois)
        resultat.extend((j, rythme) for j in jours)
    resultat.sort(key=lambda c: (c[0], ORDRE_RESEAUX[c[1].reseau]))
    return resultat


class _Tourniquet:
    """Mémorise ce qui a déjà été placé pour choisir l'activité et l'angle suivants."""

    def __init__(self, activites: dict[str, Activite], poids: dict[str, int]):
        self.activites = activites
        self.poids = {code: p for code, p in poids.items() if p > 0}
        self.compte: Counter[str] = Counter()
        self.angle_suivant: Counter[str] = Counter()
        self.derniere: str | None = None

    def choisir(self, reseau: Reseau) -> Activite | None:
        candidates = [
            code for code in self.poids if reseau in self.activites[code].reseaux
        ]
        if not candidates:
            return None

        def retard(code: str) -> tuple[float, int, str]:
            # Répéter la même activité compte comme une publication de plus.
            deja = self.compte[code] + (1 if code == self.derniere else 0)
            return (deja / self.poids[code], -self.poids[code], code)

        return self.activites[min(candidates, key=retard)]

    def angle(self, activite: Activite) -> Angle:
        i = self.angle_suivant[activite.code]
        self.angle_suivant[activite.code] += 1
        return activite.angles[i % len(activite.angles)]

    def noter(self, codes: tuple[str, ...]) -> None:
        self.compte.update(codes)
        self.derniere = codes[-1]


def planifier(priorites: Priorites, activites: dict[str, Activite]) -> list[Publication]:
    """Construit le calendrier proposé pour le mois."""
    tourniquet = _Tourniquet(activites, priorites.poids)
    publications: list[Publication] = []
    places: set[tuple[date, Reseau]] = set()
    formats = {r.reseau: r.format for r in priorites.rythmes}

    # 1. Les événements passent en premier, même hors des jours habituels.
    for ev in priorites.evenements:
        for reseau in ev.reseaux:
            # Sur chaque réseau, on ne parle que des activités qui y visent leur public.
            concernees = [activites[c] for c in ev.activites if reseau in activites[c].reseaux]
            if not concernees:
                continue
            publications.append(
                Publication(
                    jour=ev.jour,
                    reseau=reseau,
                    activite="+".join(a.code for a in concernees),
                    sujet=ev.sujet,
                    public=" ; ".join(a.public for a in concernees),
                    objectif=" ; ".join(a.action for a in concernees),
                    format=formats.get(reseau, ""),
                    evenement=True,
                )
            )
            places.add((ev.jour, reseau))
            tourniquet.noter(tuple(a.code for a in concernees))

    # 2. Les créneaux habituels, dans l'ordre chronologique.
    for jour, rythme in creneaux(priorites):
        if (jour, rythme.reseau) in places:
            continue
        activite = tourniquet.choisir(rythme.reseau)
        if activite is None:
            continue  # aucune activité prioritaire ce mois-ci ne vise ce réseau
        angle = tourniquet.angle(activite)
        publications.append(
            Publication(
                jour=jour,
                reseau=rythme.reseau,
                activite=activite.code,
                sujet=angle.sujet,
                developpement=angle.texte,
                public=activite.public,
                objectif=activite.action,
                format=rythme.format,
            )
        )
        tourniquet.noter((activite.code,))

    publications.sort(key=lambda p: (p.jour, ORDRE_RESEAUX[p.reseau]))
    return publications


def repartition(publications: list[Publication]) -> Counter[str]:
    """Nombre de publications par activité (un événement compte pour chacune)."""
    compte: Counter[str] = Counter()
    for p in publications:
        compte.update(p.activite.split("+"))
    return compte
