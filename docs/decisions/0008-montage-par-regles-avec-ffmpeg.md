# 0008 — Monter les vidéos avec FFmpeg et des règles simples

- **Statut** : Proposée
- **Date** : 21/12/2026
- **Décideurs** : Hugo

## Contexte
Hugo demande un outil où Christelle dépose ses vidéos et reçoit un film de 20 à 30 secondes pour
les réseaux. La décision 0007 faisait attendre le montage jusqu'à l'essai de comparaison ; cette
demande l'avance.

## Options étudiées
| Option | Avantages | Inconvénients |
|---|---|---|
| FFmpeg et règles (mouvement, lumière, netteté) | 0 €, tourne sur le Pi, explicable ligne par ligne, vidéos gardées chez Christelle | Ne comprend pas le contenu de l'image |
| Service de montage en ligne | Rendu riche | Souvent payant ou avec filigrane ; vidéos de participants envoyées à un tiers |
| Modèle d'IA de vision en local | Pourrait repérer sourires et gestes | Lourd pour un Raspberry Pi, plus difficile à expliquer |

## Décision
FFmpeg avec des règles simples, dans l'interface web existante.

## Justification
Respecte le budget nul (C1), le Raspberry Pi (C2) et la maîtrise du code (C4). Christelle garde la
main : elle peut demander d'autres passages et valide chaque film.

## Conséquences
- FFmpeg devient une dépendance système.
- À confirmer avec de vraies vidéos de Christelle et une mesure du temps de montage sur le Pi.
