# Brancher Facebook, Instagram et YouTube

> État : **simulation**. L'appli fait tout le parcours (valider, publier à la date prévue,
> signaler les échecs) mais n'envoie rien : chaque « envoi » est écrit dans
> `donnees/<mois>/journal-publication.jsonl`.

## Où vont les accès

- Modèle : [`config/reseaux.exemple.toml`](../config/reseaux.exemple.toml).
- Copie remplie : `secrets/reseaux.toml`, **sur l'ordinateur qui fait tourner l'appli**.
  Le dossier `secrets/` n'est jamais versionné.
- Les accès ne passent **jamais** par un chat, un e-mail ou le dépôt GitHub.

## Ce qu'il faudra préparer (à vérifier au moment du branchement)

| Réseau | À préparer | Point d'attention |
|---|---|---|
| Facebook | Une Page Facebook, une application sur le portail développeurs de Meta, un jeton d'accès de la Page | Droits de publication sur la Page à demander dans l'application |
| Instagram | Un compte Instagram **professionnel** relié à la Page Facebook | L'API de publication d'Instagram va chercher l'image ou la vidéo à une **adresse publique** : il faudra héberger le fichier en ligne au moment de l'envoi |
| YouTube | Un projet Google Cloud avec l'API YouTube Data v3 et un identifiant OAuth | Les vidéos envoyées par une application non vérifiée par Google peuvent rester privées tant que l'application n'a pas passé son contrôle |

## Côté code

`assistant/publication.py` : chaque réseau aura une classe avec une méthode `envoyer(publication)`,
comme `DiffuseurSimulation`. `choisir_diffuseur()` prendra la vraie classe quand
`secrets/reseaux.toml` sera rempli. Le reste (validation, dates, journal, échecs) ne change pas.
