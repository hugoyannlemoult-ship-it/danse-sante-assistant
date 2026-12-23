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

## La musique (vérifié le 23/12/2026)

| Réseau | Ce que l'API permet | Ce que fait l'appli |
|---|---|---|
| Instagram | Chercher un morceau autorisé (`GET /ig_audio`) et l'attacher à un Reel (`audio_configuration`). Il faut un compte professionnel relié à une Page Facebook. Le choix peut être plus réduit que dans l'appli Instagram, et `is_ads_eligible` dit si le morceau est permis dans une publicité | Aujourd'hui, note le morceau à ajouter à la main. L'ajout automatique viendra avec le compte |
| Facebook | La documentation des Reels ne décrit **aucun** réglage pour ajouter une musique | Donne le morceau à ajouter à la main dans Facebook, ou une musique du projet déjà dans la vidéo |
| YouTube | Non étudié : réseau moins prioritaire | Conseille une musique du projet, déjà dans la vidéo |

Sources : [Instagram, Audio API](https://developers.secure.facebook.com/documentation/instagram-platform/content-publishing/audio-api),
[Facebook, Reels Publishing API](https://developers.facebook.com/documentation/video-api/guides/reels-publishing).
Un reel publié par l'API Facebook dure de 3 à 90 secondes.

Pour une page professionnelle, le catalogue complet est en général réservé à un usage personnel :
prendre un morceau de la Collection de sons de Meta
([Epidemic Sound](https://www.epidemicsound.com/blog/brands-using-music-on-social-media/), source tierce).

## Côté code

`assistant/publication.py` : chaque réseau aura une classe avec une méthode `envoyer(publication)`,
comme `DiffuseurSimulation`. `choisir_diffuseur()` prendra la vraie classe quand
`secrets/reseaux.toml` sera rempli. Le reste (validation, dates, journal, échecs) ne change pas.
