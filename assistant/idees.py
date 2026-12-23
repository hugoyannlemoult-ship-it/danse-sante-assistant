"""Proposer plusieurs idées de pub, toutes différentes : textes, musique et ambiance.

L'appli tire les ambiances et les musiques en s'éloignant des pubs déjà faites ; l'IA locale
écrit les textes. Une idée sans texte utilisable reçoit un texte des fiches : Christelle a
toujours trois idées, même sans IA.
"""

from __future__ import annotations

import random
from contextlib import nullcontext
from datetime import date

from . import variantes
from .generation import ErreurGeneration, Generateur
from .ia import Equipe, IAIndisponible, IALocale, Texte, couper, ressemble
from .modeles import Activite

NOMBRE = 3
ATTENTE_RENDU = 60  # secondes laissées à la vidéo en cours pour se terminer


def moins_utilises(textes: list[str], passes: list[str], alea: random.Random) -> list[str]:
    """Du jamais utilisé au plus récent ; à égalité, au hasard."""
    passes = [x.casefold() for x in passes]
    return sorted(textes, key=lambda t: (-passes.index(t.casefold()) if t.casefold() in passes else -len(passes) - 1,
                                         alea.random()))


def proposer(generateur: Generateur, ia: IALocale | Equipe | None, activite: Activite, style: str,
             vues: list[str] | None = None, alea: random.Random | None = None) -> dict:
    """{"ia": True si au moins un texte vient de l'IA, "idees": [accroche, message, musique, variante…]}"""
    alea = alea or random.SystemRandom()
    styles = generateur.liste_styles()
    if style not in styles:
        raise ErreurGeneration("Choisissez un style.")
    catalogue = variantes.de_saison(variantes.charger(generateur.styles), styles[style], date.today().month)
    morceaux = generateur.liste_musiques()
    passees, musiques = generateur.variantes_passees(style), generateur.musiques_passees()
    idees = []
    for _ in range(NOMBRE):
        variante = variantes.tirer(catalogue, passees, alea) if catalogue else {}
        musique = variantes.choisir_musique(morceaux, activite.nom, musiques, alea)
        passees, musiques = [variante, *passees], [musique, *musiques]
        idees.append({"musique": musique, "nom_musique": morceaux.get(musique, {}).get("nom", ""),
                      "variante": variante, "ambiance": variantes.decrire(catalogue, variante)})

    accroches = [*(vues or []), *generateur.accroches_passees()]  # vues : proposées à l'instant, pas retenues
    messages = moins_utilises([" ".join(activite.pub_message), *activite.pub_messages], generateur.messages_passes(), alea)
    choix = [messages[i::NOMBRE][:3] for i in range(NOMBRE)]  # chaque idée a ses propres messages
    textes: list[Texte | None] = [None] * NOMBRE
    # L'IA reçoit le ton, jamais les images : elle recopiait la couleur du décor dans l'accroche.
    ambiances = [" ; ".join(x for x in (variantes.ton(catalogue, i["variante"]), morceaux.get(i["musique"], {}).get("ambiance", "")) if x) for i in idees]
    for moteur in ia.moteurs if ia else []:
        if not moteur.prete():
            continue
        try:
            with generateur.tour_ia(ATTENTE_RENDU) if moteur.locale else nullcontext(True) as libre:
                if libre:
                    textes = moteur.proposer(activite, ambiances, choix, accroches, alea=alea)
        except IAIndisponible:
            continue  # trop lente, occupée, arrêtée ou hors ligne : on essaie la suivante, sinon les fiches
        if any(textes):
            break
    retenues = [" ".join(t[0]) for t in textes if t]
    reserve = iter(moins_utilises([a for a in (" ".join(activite.pub_accroche), *activite.pub_accroches)
                                   if not any(ressemble(a, x) for x in retenues)], accroches, alea))
    for idee, texte, possibles in zip(idees, textes, choix):
        idee["source"] = "ia" if texte else "fiche"
        idee["accroche"], idee["message"] = texte or (couper(next(reserve), 2), couper(possibles[0], 3))
    return {"ia": any(i["source"] == "ia" for i in idees), "idees": idees}
