# 0012 — Fabriquer les pubs à part, l'appli planifie et conseille

- **Statut** : Acceptée
- **Date** : 23/12/2026
- **Décideurs** : Hugo

## Contexte
L'appli fabriquait des pubs animées. Cela demandait Node.js, FFmpeg, numpy et une IA locale sur
l'ordinateur. L'installation était longue, et le Contrôle intelligent des applications de Windows en
bloquait une partie. Hugo a choisi d'abandonner la génération dans l'appli et de créer les vidéos à part.

## Options étudiées
| Option | Avantages | Inconvénients | Coût |
|---|---|---|---|
| Garder la génération dans l'appli | Tout au même endroit | Installation lourde et bloquée, PC occupé pendant le rendu | 0 € |
| Créer les vidéos à part, les ajouter dans l'appli | Installation courte, vidéos plus soignées, relues avant l'ajout | Une étape de plus : ajouter le fichier | 0 € |

## Décision
La seconde. L'appli garde le calendrier, les textes, la validation et la publication simulée. Elle
gagne l'ajout d'une vidéo prête et des conseils d'heure et de musique.

## Conséquences
- « Créer une pub » disparaît du menu. L'installation se limite à Python et FFmpeg, ce dernier pour
  la page « Montage » seulement.
- Le code de génération passe dans [`fabrique/`](../../fabrique/README.md), testé comme avant et
  utilisable en ligne de commande. L'ancien écran reste dans l'historique Git (commit `d59ba3f`).
- Les vidéos peuvent être faites sans musique : elle s'ajoute dans Facebook ou Instagram au moment de publier.
- La décision 0009 (IA locale) ne concerne plus que la fabrique.
