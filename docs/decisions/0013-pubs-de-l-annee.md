# 0013 — Un planning de huit pubs, de la vidéo à la publication

- **Statut** : Acceptée
- **Date** : 23/12/2026
- **Décideurs** : Hugo, d'après la feuille de Christelle

## Contexte
Christelle a écrit une ambiance par trimestre, avec une pub assise et une pub debout. Hugo a validé une
version à huit pubs : six de saison et deux de fête (Halloween, marché de Noël). Il veut ajouter sa
vidéo, recevoir une proposition de son, puis publier directement sur les réseaux.

## Options étudiées
| Option | Avantages | Inconvénients | Coût |
|---|---|---|---|
| Glisser les pubs dans le calendrier du mois | Un seul écran | 26 cartes par mois pour 8 pubs par an ; le calendrier ne couvre qu'un mois | 0 € |
| Une page « Pubs » pour l'année, en accueil | Suit la feuille ; un seul parcours, tout proposé d'avance | Deux écrans à terme | 0 € |
| Un service de publication en ligne | Rien à relier soi-même | Abonnement ou compte tiers, musique et règles de Christelle hors de l'appli | Variable |

## Décision
La deuxième. Le planning est dans `config/pubs.toml`. Le calendrier du mois reste accessible dans le menu.

## Conséquences
- Une pub repasse pendant son trimestre avec un autre texte ; une petite occasion ne change que le texte.
- L'appli met la musique dans la vidéo (FFmpeg), car l'API de Facebook ne sait pas en ajouter.
- L'envoi réel est écrit mais éteint : voir [Publier directement](../publication-reseaux.md).
- L'appli doit être ouverte à l'heure prévue pour publier.
