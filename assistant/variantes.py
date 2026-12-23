"""Faire varier les pubs d'un même style : couleurs, danseurs, pas, récit, décor, musique.

Un style décrit une technique (néon, papier…). Une **variante** décrit une pub précise dans ce
style. Les possibilités sont dans `videos/styles/variantes.json`, lu aussi par le moteur
(`variante.js`) ; ce module choisit, le moteur dessine.

Le choix ne dépend d'aucune IA : on tire des variantes au hasard et on garde la plus éloignée
des pubs déjà faites dans ce style, les plus récentes comptant davantage.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

# Ce qui se remarque le plus d'une pub à l'autre pèse le plus lourd.
POIDS = {"scene": 5, "teinte": 3, "decor": 2, "vedette": 2, "pas": 2, "texte": 1}
LISTES = {"scene": "scenes", "teinte": "teintes", "decor": "decors", "vedette": "vedettes", "pas": "pas", "texte": "textes"}
TIRAGES = 200
RECENTES = 8  # nombre de pubs du même style comparées en détail
ASSISE = "Danse Assise"


def charger(dossier: Path) -> dict | None:
    """Les possibilités : dimension -> {code: description}. None si le moteur ne sait pas varier."""
    try:
        d = json.loads((Path(dossier) / "variantes.json").read_text(encoding="utf-8"))
        catalogue = {dimension: dict(d[liste]) for dimension, liste in LISTES.items()}
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return catalogue if all(catalogue.values()) else None


def de_saison(catalogue: dict | None, style: dict, mois: int) -> dict | None:
    """Sans les décors hors saison du style : le marché de Noël ne sort qu'en novembre et décembre.

    `style` vient de styles.json ; `decors_saison` y associe un décor à ses mois.
    """
    if not catalogue:
        return catalogue
    saisons = style.get("decors_saison") or {}
    decors = {c: nom for c, nom in catalogue["decor"].items() if mois in saisons.get(c, [mois])}
    return {**catalogue, "decor": decors or catalogue["decor"]}


def valider(catalogue: dict, variante) -> dict[str, str]:
    """Ne garde que des choix connus : la demande vient du navigateur."""
    if not isinstance(variante, dict):
        return {}
    return {d: variante[d] for d, codes in catalogue.items()
            if isinstance(variante.get(d), str) and variante[d] in codes}


def _ecart(a: dict, b: dict) -> int:
    return sum(poids for d, poids in POIDS.items() if a.get(d) != b.get(d))


def tirer(catalogue: dict, passees: list[dict], alea: random.Random | None = None) -> dict[str, str]:
    """Une nouvelle variante, différente des `passees` (variantes du style, la plus récente d'abord)."""
    alea = alea or random.SystemRandom()

    def note(v: dict) -> float:
        # La pub la plus proche décide ; une pub récente paraît plus proche qu'une ancienne.
        proches = [_ecart(v, p) + rang * 0.5 for rang, p in enumerate(passees[:RECENTES])]
        return min(proches, default=0) - (100 if any(_ecart(v, p) == 0 for p in passees) else 0)

    candidates = [{d: alea.choice(list(codes)) for d, codes in catalogue.items()} for _ in range(TIRAGES)]
    return max(candidates, key=note)


def completer(variante: dict, activite: str, alea: random.Random | None = None) -> dict:
    """Ajoute ce que Christelle ne choisit pas : qui est assis, le sens de l'image et le décor."""
    alea = alea or random.SystemRandom()
    return {**variante, "assis": "tous" if activite == ASSISE else "un", "miroir": alea.random() < 0.5,
            "graine": alea.randrange(1, 1_000_000)}


def decrire(catalogue: dict | None, variante: dict | None) -> str:
    """Résumé lisible, ex. « deux personnes se rejoignent ; bleu nuit, calme ; pas de côté, simples »."""
    if not catalogue or not variante:
        return ""
    noms = [catalogue[d].get(variante.get(d)) for d in ("scene", "teinte", "pas")]
    return " ; ".join(n for n in noms if n)


def ton(catalogue: dict | None, variante: dict | None) -> str:
    """Le ton de la teinte sans sa couleur, ex. « calme » pour « bleu nuit, calme »."""
    teinte = (catalogue or {}).get("teinte", {}).get((variante or {}).get("teinte"), "")
    return teinte.partition(", ")[2]


def choisir_musique(musiques: dict[str, dict], activite: str, passees: list[str],
                    alea: random.Random | None = None) -> str:
    """La musique la moins récemment utilisée parmi celles qui vont à l'activité ("" s'il n'y en a pas)."""
    alea = alea or random.SystemRandom()
    if activite == ASSISE:  # rien de trop rapide pour danser sur une chaise
        adaptees = [c for c, m in musiques.items() if m.get("activite") in (ASSISE, "Danse Bien-être")]
    else:
        adaptees = [c for c, m in musiques.items() if m.get("activite") != ASSISE]
    # Jamais utilisée : en tête ; sinon, la plus ancienne d'abord ; à égalité, au hasard.
    return max(adaptees or list(musiques), default="",
               key=lambda c: (passees.index(c) if c in passees else len(passees), alea.random()))
