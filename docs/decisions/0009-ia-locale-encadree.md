# 0009 — Une IA locale écrit les idées, l'appli les contrôle

- **Statut** : Proposée
- **Date** : 23/12/2026
- **Décideurs** : Hugo

## Contexte
Deux pubs du même style se ressemblaient : mêmes couleurs, mêmes danseurs, mêmes textes. Hugo veut
des pubs variées même à l'intérieur d'un style, avec une IA qui tourne sur un ordinateur ordinaire,
sans abonnement.

## Options étudiées
| Option | Avantages | Inconvénients | Coût |
|---|---|---|---|
| IA locale qui fabrique la vidéo | Images nouvelles à chaque fois | Demande une carte graphique ; textes et corps souvent déformés | 0 € mais matériel |
| IA locale qui écrit le code de l'animation | Liberté totale | Un modèle assez petit pour un PC ordinaire n'est pas fiable pour cela | 0 € |
| IA locale qui écrit les textes, moteur à règles pour l'image | Rapide, contrôlable, marche sans IA | L'image ne varie que dans les limites prévues | 0 € |

## Décision
La troisième. Le modèle `gemma3:4b`, lancé par Ollama, écrit trois accroches à la fois et choisit
le message parmi les phrases des fiches. L'appli choisit la mise en scène, les couleurs, les danseurs,
les pas et la musique en s'éloignant des pubs déjà faites.

## Justification
- Mesuré sur 4 cœurs, sans carte graphique : [essai du 23/12/2026](../essais/2026-12-23-ia-locale.md).
- Quand le modèle choisissait aussi l'ambiance, il reprenait presque toujours la même. Un tirage qui
  compare avec les pubs précédentes varie mieux, et s'explique en quelques lignes.
- Un petit modèle se trompe : ses textes passent par les règles des fiches (prix, promesses de
  santé, informations inventées, longueur). Un texte refusé est redemandé une fois, puis remplacé
  par un texte des fiches.

## Conséquences
- 3,3 Go à télécharger, une seule fois. L'IA est facultative : sans elle, les vidéos varient
  quand même et les textes viennent de `config/activites.toml`.
- Les règles attrapent les écarts connus, pas toutes les maladresses de style : Christelle choisit
  l'idée, la modifie, puis valide la vidéo (décision 0005).
- Sur téléphone, l'appli s'ouvre dans le navigateur et l'ordinateur calcule. Faire tourner l'IA sur
  le téléphone lui-même n'a pas été essayé.
