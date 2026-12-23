# Décisions motivées

Chaque décision importante a son fichier : ce qu'on a choisi, **pourquoi**, et ce qu'on a
écarté. Cela évite de refaire les mêmes débats et permet de justifier ses choix en soutenance.

## Index

| N° | Décision | Statut | Date |
|---|---|---|---|
| [0001](0001-methode-agile.md) | Travailler en agile (sprints de 2 semaines) plutôt qu'en cycle en V | Acceptée | 18/12/2026 |
| [0002](0002-cadrer-avant-de-coder.md) | Cadrer et essayer sur un mois réel avant de coder | Remplacée en partie par 0007 | 18/12/2026 |
| [0003](0003-budget-zero-outils-gratuits.md) | N'utiliser que des outils gratuits ou open source | Acceptée | 18/12/2026 |
| [0004](0004-hebergement-raspberry-pi.md) | Héberger l'interface sur le Raspberry Pi | Acceptée | 18/12/2026 |
| [0005](0005-validation-humaine-obligatoire.md) | Validation humaine obligatoire avant chaque publication | Acceptée | 18/12/2026 |
| [0006](0006-cadrage-confie-a-hugo.md) | Cadrage confié à Hugo, sans entretien avec Pierre-Yves | Acceptée | 18/12/2026 |
| [0007](0007-coder-en-parallele-du-cadrage.md) | Commencer le code en parallèle de la fin du cadrage | Acceptée | 19/12/2026 |
| [0008](0008-montage-par-regles-avec-ffmpeg.md) | Monter les vidéos avec FFmpeg et des règles simples | Proposée | 21/12/2026 |
| [0009](0009-ia-locale-encadree.md) | Une IA locale écrit les idées, l'appli les contrôle | Proposée | 23/12/2026 |
| [0010](0010-quatre-styles-une-charte.md) | Quatre styles et une charte commune | Proposée | 23/12/2026 |
| [0011](0011-planning-par-agenda-ical.md) | Lire le planning par l'adresse iCal de l'agenda | Proposée | 23/12/2026 |
| [0012](0012-creation-a-part.md) | Fabriquer les pubs à part, l'appli planifie et conseille | Acceptée | 23/12/2026 |
| [0013](0013-pubs-de-l-annee.md) | Un planning de huit pubs, de la vidéo à la publication | Acceptée | 23/12/2026 |

Statuts possibles : *Proposée*, *Acceptée*, *Remplacée par NNNN*, *Abandonnée*.

## Modèle

Copier ce bloc dans un nouveau fichier `NNNN-titre-court.md` :

```markdown
# NNNN — Titre de la décision

- **Statut** : Proposée | Acceptée | Remplacée par NNNN | Abandonnée
- **Date** : JJ/MM/AAAA
- **Décideurs** : Christelle / Pierre-Yves / Hugo

## Contexte
Quel problème ou quelle question se pose ?

## Options étudiées
| Option | Avantages | Inconvénients | Coût |
|---|---|---|---|
| A | | | |
| B | | | |

## Décision
Ce qu'on a choisi, en une phrase.

## Justification
Pourquoi cette option plutôt que les autres (lien vers les essais si besoin).

## Conséquences
Ce que ça implique pour la suite (positif et négatif).
```
