# Dossier de reprise

Ce dossier permet à n'importe qui (Christelle, Pierre-Yves, un futur développeur ou Hugo
dans six mois) de comprendre où en est le projet et de le reprendre sans perte d'information.
Le cahier des besoins exige qu'il soit **tenu à jour** dans GitHub.

## Organisation

```
docs/
├── README.md                    ← ce fichier : mode d'emploi du dossier
├── methode.md                   ← COMMENT ON TRAVAILLE : sprints, rôles, rituels
├── specifications-generales.md  ← QUOI : le besoin et le périmètre
├── decisions/                   ← POURQUOI : un fichier par décision importante
│   ├── README.md                   (index + modèle)
│   └── 0001-....md
├── cadrage/                     ← BROUILLONS DU SPRINT 0 : à valider avec Pierre-Yves
├── essais/                      ← CE QU'ON A ESSAYÉ : réussis et abandonnés
│   ├── README.md                   (index + modèle)
│   └── AAAA-MM-JJ-....md
├── tests/                       ← COMMENT ON VÉRIFIE : plan de tests et retours
│   └── README.md
├── backlog.md                   ← CE QUI RESTE À FAIRE
└── prochaine-etape.md           ← CE QU'ON FAIT MAINTENANT
```

## Règles de mise à jour

| Quand… | Mettre à jour… |
|---|---|
| On fait un choix qui engage la suite (outil, format, hébergement…) | Ajouter une décision dans `decisions/` |
| On teste une idée (même ratée) | Ajouter un essai dans `essais/` |
| Pierre-Yves ou Christelle teste quelque chose | Noter ses retours dans `tests/README.md` |
| Une idée nouvelle apparaît | L'ajouter au `backlog.md` |
| Une étape se termine | Réécrire `prochaine-etape.md` |
| Le besoin change | Modifier `specifications-generales.md` et le noter dans l'historique en bas du fichier |

Une décision ou un essai **ne se supprime jamais** : s'il est remplacé, on change son statut
(« remplacée par 0007 », « abandonné ») pour garder la trace du raisonnement.

## Conventions

- Tout est rédigé en français, en Markdown.
- Les décisions sont numérotées : `0001-titre-court.md`, `0002-…`.
- Les essais sont datés : `2027-01-15-captation-smartphone.md`.
- Chaque changement passe par une branche et une pull request, pour garder l'historique.
