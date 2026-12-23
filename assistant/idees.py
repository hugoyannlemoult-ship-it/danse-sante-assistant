"""Proposer plusieurs idées de pub, toutes différentes : textes, musique et ambiance.

L'appli tire les ambiances et les musiques en s'éloignant des pubs déjà faites ; l'IA locale
écrit les textes. Une idée sans texte utilisable reçoit un texte des fiches : Christelle a
toujours trois idées, même sans IA.
"""

from __future__ import annotations

import random

from . import variantes
from .generation import ErreurGeneration, Generateur
from .ia import IAIndisponible, IALocale, Texte
from .modeles import Activite

NOMBRE = 3
ATTENTE_RENDU = 60  # secondes laissées à la vidéo en cours pour se terminer


def textes_de_reserve(activite: Activite, deja_vues: list[str], nombre: int) -> list[Texte]:
    """Les textes des fiches jamais utilisés, puis ceux utilisés il y a le plus longtemps."""
    vues = [x.casefold() for x in deja_vues]

    def anciennete(texte) -> int:
        accroche = " ".join(texte[0]).casefold()
        return vues.index(accroche) if accroche in vues else len(vues)

    fiches = [(activite.pub_accroche, activite.pub_message), *activite.pub_textes]
    choisis = sorted((t for t in fiches if t[0] and t[1]), key=anciennete, reverse=True)[:nombre]
    return [(list(accroche), list(message)) for accroche, message in choisis]


def proposer(generateur: Generateur, ia: IALocale | None, activite: Activite, style: str,
             vues: list[str] | None = None, alea: random.Random | None = None) -> dict:
    """{"ia": True si au moins un texte vient de l'IA, "idees": [accroche, message, musique, variante…]}"""
    if style not in generateur.liste_styles():
        raise ErreurGeneration("Choisissez un style.")
    catalogue, morceaux = variantes.charger(generateur.styles), generateur.liste_musiques()
    passees, musiques = generateur.variantes_passees(style), generateur.musiques_passees()
    idees = []
    for _ in range(NOMBRE):
        variante = variantes.tirer(catalogue, passees, alea) if catalogue else {}
        musique = variantes.choisir_musique(morceaux, activite.nom, musiques, alea)
        passees, musiques = [variante, *passees], [musique, *musiques]
        idees.append({"musique": musique, "nom_musique": morceaux.get(musique, {}).get("nom", ""),
                      "variante": variante, "ambiance": variantes.decrire(catalogue, variante)})

    accroches = [*(vues or []), *generateur.accroches_passees()]  # vues : proposées à l'instant, pas retenues
    textes: list[Texte | None] = [None] * NOMBRE
    if ia is not None and ia.prete():
        ambiances = [" ; ".join(x for x in (i["ambiance"], morceaux.get(i["musique"], {}).get("ambiance", "")) if x) for i in idees]
        try:
            with generateur.tour_ia(ATTENTE_RENDU) as libre:
                if libre:
                    textes = ia.proposer(activite, ambiances, accroches, alea=alea)
        except IAIndisponible:
            pass  # trop lente, occupée ou arrêtée : les textes des fiches suffisent
    reserve = iter(textes_de_reserve(activite, accroches, NOMBRE))
    completes = []
    for idee, texte in zip(idees, textes):
        source = "ia" if texte else "fiche"
        texte = texte or next(reserve, None)
        if texte:
            completes.append({"accroche": texte[0], "message": texte[1], "source": source, **idee})
    return {"ia": any(i["source"] == "ia" for i in completes), "idees": completes}
