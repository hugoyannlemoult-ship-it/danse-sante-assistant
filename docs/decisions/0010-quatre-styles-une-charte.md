# 0010 — Quatre styles et une charte commune

- **Statut** : Proposée
- **Date** : 23/12/2026
- **Décideurs** : Hugo

## Contexte
Avec vingt-quatre styles, chaque pub semblait venir d'une association différente.

## Options étudiées
| Option | Avantages | Inconvénients |
|---|---|---|
| Garder les 24 styles | Beaucoup de choix | Aucune identité ; chaque amélioration est à refaire 24 fois |
| Un seul style | Identité très forte | Lassant |
| Quatre styles proches, qui varient beaucoup | Identité reconnaissable et pubs différentes | Moins de choix de techniques |

## Décision
Garder coucher de soleil, néons, lucioles, papier et lumière. Les autres sont retirés de l'appli et
conservés sur la branche `archive/24-styles`.

**Ce qui ne change jamais** : couleurs entre le bleu et le rouge du logo, avec des lumières dorées ;
police Quicksand ; texte au même endroit ; écran de fin (logo, deux cercles bleu et rouge,
contact) ; trois notes de signature à la fin ; ton chaleureux, sans promesse de santé.

**Ce qui change à chaque pub** : mise en scène (cadrages, mouvements de caméra, groupes),
teinte, danseurs, pas, décor, musique, textes et façon de les animer.

**Ajout du 23/12/2026** : un cinquième style, « Fête de quartier », demandé par Christelle : ville
moderne la nuit, touches fluo, danseurs en ombre bleu nuit avec un halo clair, marché de Noël en
hiver. Il garde la charte ; les couleurs fluo ne servent qu'aux lumières.

## Justification
Les quatre styles sont des scènes de lumière sur fond sombre : ils vont naturellement ensemble.

## Conséquences
- Reprendre un style archivé demande de l'adapter à la charte (`charte.js`, `variante.js`).
- Le coucher de soleil est calculé en plus petit puis agrandi : 48 s de fabrication au lieu de 6 min.
