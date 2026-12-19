# 0007 — Commencer le code en parallèle de la fin du cadrage

- **Statut** : Acceptée (remplace en partie [0002](0002-cadrer-avant-de-coder.md))
- **Date** : 19/12/2026
- **Décideurs** : Hugo

## Contexte
La décision 0002 prévoyait d'attendre l'essai manuel de mars 2027 et l'arbitrage de
Christelle avant de coder. Mais les fiches de cible sont validées, le calendrier visé est
court (un mois), et les médias de comparaison (vidéos, photos de Christelle) ne sont pas
encore disponibles.

## Options étudiées
| Option | Avantages | Inconvénients |
|---|---|---|
| Attendre la fin du sprint 0 | Priorités fondées sur l'essai réel | Un mois de code perdu sur un planning d'un mois |
| Coder maintenant les briques sûres | Démontrable vite ; l'essai manuel peut s'appuyer sur l'outil | Risque de recoder si l'essai change les priorités |

## Décision
Coder dès maintenant les briques qui ne dépendent pas de l'essai vidéo, dans cet ordre :
planification du mois et textes par réseau (semaine 1), interface de validation et visuels à
partir de modèles (semaines 2-3), publication automatique et installation sur le Raspberry Pi
(semaine 4). Le calendrier de mars 2027 sert de données de test.

## Justification
La planification et les textes reposent sur les fiches de cible, déjà validées. Tout est
paramétrable (poids, rythmes, angles) : si l'essai ou Christelle changent les priorités, on
modifie un fichier de configuration, pas le code.

## Conséquences
- Une PR par brique, avec tests automatiques.
- Les poids de mars 2027 sont une **hypothèse** d'Hugo, à faire confirmer par Christelle.
- Le montage vidéo attend l'essai de comparaison (captation, montage, génération).
