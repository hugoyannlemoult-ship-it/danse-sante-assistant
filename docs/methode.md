# Méthode de travail

Le projet suit une méthode **agile inspirée de Scrum**. Le choix est justifié dans la
[décision 0001](decisions/0001-methode-agile.md).

## Rôles

| Rôle Scrum | Personne | Ce que ça veut dire ici |
|---|---|---|
| Product Owner | Christelle | Fixe et arbitre les priorités du backlog, valide ce qui est livré |
| Testeur / utilisateur clé | Pierre-Yves | Teste chaque livraison en revue de sprint, relais au quotidien |
| Équipe de réalisation | Hugo | Conçoit, développe, teste et documente |

## Sprints de 2 semaines

| Moment | Durée | Contenu | Trace écrite |
|---|---|---|---|
| Planification (début de sprint) | 30 min | Choisir les éléments du backlog à réaliser, avec Christelle ou Pierre-Yves | Issues du sprint dans GitHub Projects |
| Point d'avancement (chaque semaine) | 15 min | Où j'en suis, ce qui bloque | — |
| Revue de sprint (fin de sprint) | 30 min | Démonstration à Pierre-Yves, qui teste | Retours dans [`tests/`](tests/README.md) |
| Rétrospective (fin de sprint) | 15 min | Ce qui a bien marché, ce qu'on change | Quelques lignes en bas de ce fichier |

## Outils

- **GitHub Projects** : tableau du backlog (colonnes *À faire*, *En cours*, *À tester*, *Terminé*),
  **une issue par fonctionnalité**, avec l'exigence concernée (F1, R2…) dans la description.
- **Branches et pull requests** : chaque changement passe par une PR, fusionnée une fois relue.
- **Dossier de reprise** (`docs/`) : mis à jour à chaque fin de sprint.

## Définition de « terminé »

Un élément est terminé quand :
1. il fonctionne et Pierre-Yves l'a testé ;
2. les tests correspondants sont écrits ou mis à jour ;
3. le dossier de reprise est à jour (décision, essai, backlog si besoin) ;
4. la PR est fusionnée.

## Sprint 0 : le cadrage

Les étapes 01 à 04 du cahier des besoins (formation, observation, essai sur mars, choix
de la première version) forment le **sprint 0**, sans code applicatif
(voir [décision 0002](decisions/0002-cadrer-avant-de-coder.md)).

## Rétrospectives

| Sprint | Ce qui a marché | Ce qu'on change |
|---|---|---|
| | | |
