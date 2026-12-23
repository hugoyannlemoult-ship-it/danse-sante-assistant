# Publier directement sur Facebook et Instagram

> État au 23/12/2026 : **mode essai**. Le parcours est complet (ma vidéo, le son, la validation,
> l'envoi à l'heure dite) et l'envoi vers Meta est écrit, mais il n'a été essayé que contre un faux
> serveur. Rien ne part tant que les comptes ne sont pas reliés **et** l'envoi réel activé.

## C'est possible, et la vidéo part de l'ordinateur

| | Facebook (Page) | Instagram |
|---|---|---|
| Compte nécessaire | Une **Page**, pas un profil personnel | Un compte **professionnel** relié à cette Page |
| Envoi du fichier | Direct, sans hébergement en ligne | Direct aussi, avec `upload_type=resumable` |
| Vidéo | Verticale, de 3 à 90 s | De 3 s à 15 min, 300 Mo au plus |
| Limite | 30 reels par jour | 100 publications par jour |
| Musique du réseau | Rien de prévu dans la documentation | Possible par l'API, pas encore branché |
| Programmation | Par l'appli, qui doit être ouverte à l'heure prévue | Idem |

Les pages de documentation lues n'indiquent aucun prix pour ces envois.

**Le son** : l'appli met une musique du projet dans la vidéo avant l'envoi, donc la pub part toute
seule. Avec un morceau du catalogue de Facebook ou d'Instagram, l'appli prépare tout, mais la
publication se fait à la main dans leur appli.

## Ce que Hugo doit faire, une fois

Les noms des écrans de Meta changent souvent : suivre l'idée plus que le mot exact.

1. **Vérifier les comptes.** Être administrateur de la Page Facebook de Danse Santé. Passer le compte
   Instagram en compte professionnel et le relier à la Page.
2. **Créer une application** sur [developers.facebook.com](https://developers.facebook.com/), avec son
   compte Facebook. Y ajouter la connexion Facebook pour les entreprises.
3. **Publier l'application** (passer du mode « Développement » au mode « En ligne »). Sans cela, les
   pubs ne seraient visibles que des personnes ayant un rôle dans l'application. Meta demande une icône,
   une catégorie, l'adresse d'une page de confidentialité et celle d'instructions pour supprimer ses données.
4. **Obtenir un jeton provisoire** dans l'explorateur de l'API Graph, avec ces autorisations :
   `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `instagram_basic`,
   `instagram_content_publish`.
5. **Relier l'appli** : double-cliquer sur `relier-windows.bat` (ou `python -m assistant relier-reseaux`).
   Il demande l'identifiant et la clé secrète de l'application, puis le jeton provisoire. Il les échange
   contre un accès durable à la Page, trouve le compte Instagram et écrit `secrets/reseaux.toml`.
6. **Activer l'envoi réel** : répondre OUI à la dernière question. Sans OUI, l'appli reste en mode essai.

Ces codes se tapent **sur l'ordinateur seulement**, jamais dans un chat, un e-mail ou le dépôt GitHub.

La vérification complète de l'application par Meta ne devrait pas être nécessaire : l'accès standard
suffit quand la personne connectée a un rôle dans l'application. **À confirmer au premier essai réel.**

## Ce que l'appli garantit

- Rien ne part sans la validation de Christelle et ses trois vérifications (R1, R3) ; toute
  modification la redemande (R2).
- Une pub validée en mode essai ne part pas quand on active l'envoi réel : il faut la valider à nouveau.
- Envoi coupé au milieu, ou réponse perdue : l'appli ne recommence jamais seule, pour ne pas publier
  deux fois. Elle demande de regarder la Page.
- Appli fermée à l'heure prévue : la pub part à la réouverture dans les 12 heures, sinon elle attend une
  nouvelle date.
- Le calendrier du mois et YouTube restent en simulation.

## Sources

| Sujet | Page |
|---|---|
| Reels Facebook | [Reels Publishing API](https://developers.facebook.com/documentation/video-api/guides/reels-publishing) |
| Publication Instagram | [Content Publishing](https://developers.facebook.com/documentation/instagram-platform/content-publishing/) |
| Musique Instagram | [Audio API](https://developers.secure.facebook.com/documentation/instagram-platform/content-publishing/audio-api) |
| Accès standard sans vérification | [Access Levels](https://developers.facebook.com/documentation/development/graph-api/overview/access-levels) |
| Jeton durable de la Page | [Long-Lived Access Tokens](https://developers.facebook.com/documentation/facebook-login/guides/access-tokens/get-long-lived) |
| Mode Développement invisible du public | [Postiz](https://docs.postiz.com/self-host/providers/facebook) et un [retour d'expérience](https://github.com/AlCorey62/GitHub/pull/12) qui cite Meta (sources tierces) |

## Côté code

`assistant/meta.py` parle à Meta ; `assistant/pubs.py` garde les passages et les envoie à l'heure dite ;
`choisir_diffuseur()` (`publication.py`) choisit entre l'essai et le réel. Tests : `tests/test_meta.py`.
