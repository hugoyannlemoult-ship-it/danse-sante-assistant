# Architecture

> Version 0.1 — 19/12/2026. Ce document évolue à chaque brique livrée.

## Principes

| Principe | Pourquoi |
|---|---|
| **Python, bibliothèque standard d'abord** | Gratuit (C1), tourne sur le Raspberry Pi (C2), Hugo peut tout expliquer (C4) |
| **Configuration en fichiers TOML** | Lisibles et modifiables sans coder ; lus par Python sans dépendance |
| **Une brique = un module = une fonction du cahier des besoins** | Chaque PR livre une étape testable et démontrable |
| **L'assistant propose, Christelle décide** | Tout sort au statut `proposee` ; seule la validation débloque la publication (R1, R2) |
| **Tests automatiques sur chaque PR** | GitHub Actions lance `pytest` sous Python 3.11 (Raspberry Pi OS) et 3.13 |

## Vue d'ensemble

```mermaid
flowchart LR
    A[config/activites.toml<br/>fiches de cible] --> P
    B[donnees/MOIS/priorites.toml<br/>choix de Christelle] --> P
    P[planification<br/>F1] --> T[textes<br/>F2]
    T --> V[visuels<br/>F2]
    V --> I[interface de validation<br/>F3 · R1 R2 R3]
    I -->|validée| D[publication<br/>F3]
    D --> E[bilan<br/>F4]
```

## Modules

| Module | Rôle | État |
|---|---|---|
| `assistant/modeles.py` | Objets métier : activité, priorités, publication, statut | ✅ v0.1 |
| `assistant/config.py` | Lecture et contrôle des fichiers TOML, erreurs lisibles | ✅ v0.1 |
| `assistant/planification.py` | **F1** : calendrier du mois (sujet, public, objectif, date, réseau) | ✅ v0.1 |
| `assistant/export.py` | Calendrier en Markdown et CSV (tableur, séparateur `;`) | ✅ v0.1 |
| `assistant/__main__.py` | Ligne de commande `python -m assistant …` | ✅ v0.1 |
| `assistant/web.py` | Application web installable PC et téléphone (calendrier, filtres, CSV, hors ligne) | ✅ v0.2 (lecture seule) |
| `assistant/montage.py` | **F2** : plusieurs vidéos brutes -> un film de 20 à 30 s (FFmpeg) | ✅ v0.3 |
| `assistant/atelier.py` | Vidéos déposées, file d'attente des montages, validation (R1, R2, R3) | ✅ v0.3 |
| `assistant/web_montage.py` | Page `/montage` et adresses `/api/montages` | ✅ v0.3 |
| `assistant/statique/` | Icônes, page de montage, police Inter (licence libre OFL) | ✅ v0.3 |
| `assistant/textes.py` | **F2** : texte de chaque publication adapté au réseau, contrôle des règles | ✅ v0.3 |
| `assistant/visuels.py` | **F2** : visuels à partir de modèles, médias manquants signalés | Semaines 2-3 |
| `assistant/acces.py` | Mot de passe (empreinte scrypt), sessions, blocage après 5 essais | ✅ v0.4 |
| `assistant/validation.py` | **F3** : valider (3 vérifications R3), modifier (R2), reporter, refuser ; `decisions.json` | ✅ v0.4 |
| `assistant/publication.py` | **F3** : publication des contenus validés du jour, échecs signalés — **simulation** | ✅ v0.4 |
| `assistant/videotheque.py` | **F2** : vidéos déjà prêtes, ajoutées aux publications (`medias/videos/`) | ✅ v0.7 |
| `assistant/conseils.py`, `config/conseils.toml` | **F1** : heure, musique et jours conseillés, avec leurs sources | ✅ v0.7 |
| `fabrique/`, `videos/styles/` | **F2** : pubs animées, fabriquées à part de l'appli (styles, variantes, idées, IA locale) | ✅ v0.7 |
| `assistant/pubs.py`, `config/pubs.toml` | **F1, F3** : les huit pubs de l'année, dates et textes proposés, envoi à l'heure dite | ✅ v0.8 |
| `assistant/web_pubs.py`, `statique/pubs.html` | Page d'accueil : planning, « Publier une vidéo », validation | ✅ v0.8 |
| `assistant/son.py` | **F2** : met une musique du projet dans une vidéo muette, sans toucher à l'image | ✅ v0.8 |
| `assistant/meta.py` | **F3** : envoi vers Facebook et Instagram, éteint par défaut | ✅ v0.8, à essayer avec les vrais comptes |
| `assistant/marque.py`, `marque/` | Logo déposé dans `marque/logo.png`, posé sur l'écran de fin de chaque pub | ✅ v0.5 |
| `assistant/musiques.py`, `musiques/` | Six musiques originales, recomposées à la durée exacte de chaque vidéo | ✅ v0.5 |
| `assistant/statique/calendrier.html` | Page du calendrier : textes, vidéos, conseils, validation | ✅ v0.4 |
| `assistant/agenda.py` | Lecture d'un agenda iCal : heures de Paris, répétitions, séances déplacées ou annulées | ✅ v0.5 |
| `assistant/planning.py`, `web_planning.py` | **F1** : agenda connecté, événements à annoncer, ajout au calendrier ; page `/planning` | ✅ v0.5 |
| `assistant/habillage.py`, `statique/commun.css` | Menu et feuille de style partagés par toutes les pages | ✅ v0.5 |
| `deploiement/` | Installation sur le Raspberry Pi (service, sauvegardes) | Semaine 4 |

## Algorithme de planification (F1)

1. **Créneaux** : pour chaque réseau, les jours du mois qui correspondent à son rythme
   (ex. Facebook mardi, jeudi, samedi), sans les jours exclus. Un plafond `max_par_mois`
   répartit régulièrement les publications (ex. 2 Shorts YouTube sur 4 dimanches).
2. **Événements** : placés en premier à leur date. Sur chaque réseau, seules les activités
   qui y visent leur public sont mentionnées.
3. **Remplissage** : pour chaque créneau, on choisit parmi les activités présentes sur ce
   réseau celle qui a le plus petit rapport *publications déjà placées / poids*. Une activité
   qui vient d'être publiée compte une publication de plus, ce qui évite les répétitions.
   Chaque activité fait tourner ses angles (sujets) dans l'ordre.

Résultat sur les données de test de mars 2027 (poids 3/3/2/2) : 26 publications,
8 Bien-être, 8 Santé, 6 Assise, 6 Loisir, soit exactement la proportion demandée.

## Montage vidéo automatique (F2)

Sur la page **Monter une vidéo**, Christelle dépose ses vidéos, choisit l'activité, le texte et
le style, puis reçoit un film à valider. Tout se passe sur le Pi, sans IA ni envoi sur Internet.

1. **Analyse** : quatre fois par seconde, FFmpeg mesure le mouvement (différence avec l'image
   précédente), la lumière et le flou, sur une copie réduite de la vidéo.
2. **Note** : un passage est bien noté s'il bouge, s'il est éclairé et net. Une secousse du
   téléphone, une image noire ou floue font baisser la note. Les seuils sont relatifs au lot
   déposé : une séance calme n'est pas pénalisée.
3. **Choix des plans** : chaque vidéo a au moins un passage (sauf s'il y en a trop pour la durée),
   puis une programmation dynamique place les plans aux meilleurs endroits, sans chevauchement.
4. **Film** : mise au format du réseau, fondus ou coupes franches, texte au début, carton de fin
   avec le contact, volume normalisé.

| Choix | Raison |
|---|---|
| Vidéo couchée posée entière sur un fond flou | La recadrer en vertical couperait des participants |
| Sans son par défaut | La musique d'un cours est souvent protégée (R3) |
| Deux cases à cocher avant de valider et télécharger | Droit à l'image et musique (R3) ; un film refait repasse à la validation (R2) |
| Un seul montage à la fois, état sur le disque | Puissance du Pi ; reprise automatique après une coupure |
| `medias/` ignoré par Git, bouton « Effacer » | Les participants filmés peuvent être des patients |

**Limites connues** : l'outil mesure le mouvement, il ne reconnaît ni les visages ni la qualité
d'un geste, et ne sous-titre pas la parole. Le temps de montage sur le Raspberry Pi reste à
mesurer (issue #9).

## Utilisation

```bash
python -m assistant planifier donnees/mars-2027/priorites.toml                         # affiche le calendrier
python -m assistant planifier donnees/mars-2027/priorites.toml --sortie sorties/mars-2027  # calendrier, textes, CSV, HTML
python -m assistant serveur donnees/mars-2027/priorites.toml                           # interface web
python -m pytest -q                                                                     # tests
```

## Rédaction des textes (F2)

Chaque texte est **assemblé à partir des fiches de cible** validées : sujet, paragraphe de
l'angle, message clé, appel à l'action, hashtags. Pas de modèle de langue pour les publications :
c'est gratuit, explicable et chaque phrase vient d'une fiche validée.

| Réseau | Particularités |
|---|---|
| Facebook | Sujet en accroche, 3 hashtags, lien vers dansesante.fr cliquable |
| Instagram | Jusqu'à 8 hashtags ; les liens n'étant pas cliquables, « (lien en bio) » est ajouté |
| YouTube | Titre séparé (≤ 100 caractères), `#Shorts` en premier hashtag |

Puis chaque texte est **contrôlé** ; les écarts s'affichent en rouge dans l'appli :
prix, « gratuit », certificat présenté comme obligatoire, promesse de soin ou de guérison,
texte trop long pour le réseau. L'appli rappelle aussi les vérifications de Christelle (R3) :
informations, autorisations d'image, droits musicaux.

## Parcours de Christelle (V1)

1. Elle ouvre l'appli et tape le mot de passe (session de 30 jours, cookie `HttpOnly`,
   `SameSite=Strict` ; 5 essais ratés bloquent l'adresse une minute).
2. **Calendrier** : chaque carte montre le texte prêt à publier. Elle peut *valider* (après
   avoir coché informations, autorisations d'image, droits musicaux ; un texte avec alerte ne
   peut pas être validé), *modifier* (la publication repasse « à valider »), *reporter* ou
   *refuser*. Les décisions sont enregistrées dans `donnees/<mois>/decisions.json`.
3. **Compléter chaque carte** : *Ajouter la vidéo* (un MP4 déjà prêt, réutilisable d'un réseau à
   l'autre) et *Heure et musique* (conseils à suivre ou à changer). « Comment la publier » liste les
   étapes. Sur une publication validée, chaque changement demande une nouvelle validation (R2).
4. **Publier** : le bouton (ou `python -m assistant publier`, à planifier chaque jour) envoie les
   publications validées dont la date est arrivée. Simulation pour l'instant :
   [relier les réseaux](publication-reseaux.md).

Les requêtes qui modifient quelque chose exigent l'en-tête `X-Assistant`, qu'un autre site ne
peut pas ajouter : une page piégée ne peut rien valider ni publier à la place de Christelle.

## Les pubs de l'année

Page d'accueil ([décision 0013](decisions/0013-pubs-de-l-annee.md)). Le planning vient de `config/pubs.toml`.

1. **Ma vidéo** : on choisit la pub et le fichier. Les consignes de Christelle sont affichées à côté.
2. **Le son** : FFmpeg mesure si la vidéo est muette. Si oui, l'appli propose une musique selon l'ambiance
   et la fait entendre avec la vidéo. À la fin, elle crée une copie avec ce son ; l'original est gardé.
3. **Où et quand** : premier soir fort du réseau, à 7 jours au moins d'une autre pub et 14 jours de la
   même. Le texte tourne à chaque passage.
4. **Validation** par Christelle (R1 à R3), puis envoi à l'heure dite par un fil qui regarde toutes les
   30 secondes. Voir [Publier directement](publication-reseaux.md).

Les vidéos, passages et décisions sont dans `medias/`, jamais versionné.

## Agenda des cours et événements

Sur la page **Agenda**, on connecte Google Agenda (ou Outlook, iCloud) par son adresse iCal, ou
on dépose un fichier `.ics` ([décision 0011](decisions/0011-planning-par-agenda-ical.md)).

1. L'appli lit les titres, lieux et dates du mois affiché et du suivant. Elle ne garde ni les
   descriptions ni les invités, et ignore les événements marqués « privés ».
2. L'activité est reconnue dans le titre (`mots_planning` dans `config/activites.toml`) et la date
   proposée est sept jours avant l'événement. On ajuste, puis « Ajouter au calendrier ».
3. L'annonce prend la place de la publication habituelle du même jour sur le même réseau, sauf si
   celle-ci a déjà reçu une décision. Le reste du mois ne bouge pas.
4. L'agenda est relu quand la page Agenda s'ouvre et avant chaque publication (au plus toutes les
   15 minutes). Événement modifié : annonce à revalider (R2). Événement supprimé : annonce retirée.
   Sans Internet, la dernière copie sert.

L'adresse et la copie de l'agenda sont dans `secrets/`, les annonces choisies dans
`donnees/<mois>/planning.json` ; rien de cela n'est versionné.

## Conseils de publication (F1)

| Conseil | D'où il vient |
|---|---|
| **Heure** | Un créneau par réseau et par jour, tiré d'études de 2026 citées dans `config/conseils.toml`. L'heure suit la date en cas de report. Une annonce qui paraît le jour de l'événement part à 9 h |
| **Meilleur jour** | Compare le rythme du mois aux jours forts et faibles de chaque réseau, et propose un échange |
| **Musique** | Mots à chercher selon l'activité, et musique originale équivalente ; ils tournent d'une publication à l'autre |
| **Étapes** | Déduites de la carte : vidéo, musique, texte, date et heure, suivi |

Ce sont des **moyennes générales**, et les études se contredisent parfois. L'écran le dit. Les
statistiques des vraies pages les remplaceront une fois les comptes reliés.

## Interface

Toutes les pages partagent le menu et la feuille de style (`habillage.py`, `commun.css`).
Ajouter un écran au menu demande une ligne dans `ENTREES`.

| Choix | Raison |
|---|---|
| Conseils et étapes repliés dans chaque carte | La carte reste courte ; on ouvre ce dont on a besoin |
| Durée et sens de la vidéo lus par le navigateur | Prévenir d'une vidéo horizontale ou trop longue sans installer FFmpeg |
| Contrastes d'au moins 4,5:1 (texte) et 3:1 (bords), cibles d'au moins 44 px | Critères d'accessibilité WCAG 2.1 AA, contrôlés avec axe-core en clair et en sombre |

## Des pubs variées dans un même style (F2)

> Depuis la [décision 0012](decisions/0012-creation-a-part.md), cette partie est dans `fabrique/`, hors de l'appli.

```mermaid
flowchart LR
    H[pubs déjà faites] --> V[variantes.py<br/>3 ambiances éloignées]
    V --> I[ia.py<br/>écrit 3 textes]
    F[fiches de cible] --> I
    I --> C{règles<br/>respectées ?}
    C -->|non : redemandé une fois,<br/>puis texte des fiches| C2[3 idées]
    C -->|oui| C2
    C2 --> K[on choisit,<br/>on modifie] --> R[rendre.mjs<br/>fabrique la vidéo]
```

- **Variante** : mise en scène (8), teinte (4), décor (3), danseur vedette (7), pas (4) et animation du
  texte (5), soit 13 440 combinaisons par style, plus le sens de l'image. On en tire 200 au hasard et
  on garde la plus différente des huit dernières pubs du style, la mise en scène comptant le plus ;
  une combinaison déjà faite n'est jamais reprise.
- **IA** : elle n'écrit que l'accroche, avec un sujet et une forme imposés, et choisit le message
  parmi trois phrases des fiches.
  Pourquoi ces limites : [décision 0009](decisions/0009-ia-locale-encadree.md).
- **Chacun son tour** : l'IA et la fabrication d'une vidéo utilisent tout le processeur. L'IA attend la
  fin de la vidéo en cours, puis passe avant celles qui attendent.
- **Sans IA**, trop lente ou arrêtée : textes des fiches, les moins récemment utilisés d'abord.

## Accès depuis un PC ou un téléphone

Le serveur web est celui de la bibliothèque standard Python (`http.server`) : rien à
installer, assez léger pour le Raspberry Pi. Lancé sur le Pi, il affiche les adresses à
ouvrir ; tout appareil **sur le même Wi-Fi** y accède (ex. `http://192.168.1.20:8000`).

- La page s'adapte à l'écran : cartes en grille sur PC, une colonne sur téléphone.
- **Application installable** (PWA) : manifeste web, icônes 192 et 512 px et service worker.
  Chrome (PC et Android), Edge et Safari (iPhone) proposent « Installer l'application » ou
  « Ajouter à l'écran d'accueil » : l'appli a son icône et s'ouvre en plein écran, sans store.
- **Hors ligne** : le service worker garde la dernière version du calendrier, consultable
  même quand le Pi ne répond pas (stratégie « réseau d'abord »).
- **Condition à connaître** : les navigateurs n'installent une vraie appli qu'en **HTTPS**
  (ou sur `localhost`). Sur `http://192.168…` on obtient seulement un raccourci. La mise en
  ligne sécurisée se fait à l'étape d'installation sur le Pi ; piste gratuite à vérifier :
  un réseau privé type Tailscale (HTTPS fourni, accessible hors du Wi-Fi, sans ouvrir le Pi
  à tout Internet), avec un mot de passe ajouté par la brique de validation.
- Les fichiers TOML sont relus à chaque visite : une priorité modifiée apparaît sans redémarrer.
- Accès hors de la maison et mot de passe : à ajouter avec la validation (F3), avant
  d'ouvrir quoi que ce soit sur Internet.

## Choix restant à faire

| Question | Quand |
|---|---|
| Utiliser aussi l'IA locale pour les textes des publications | Après l'avis de Christelle sur les pubs |
| Stockage des propositions et de leur statut : SQLite (fichier unique, sauvegarde simple) | Brique validation |
| Garder `http.server` ou passer à Flask quand il faudra des formulaires et un mot de passe | Brique validation |
| Montage vidéo : FFmpeg sur le Pi ou sur un ordinateur, selon le temps mesuré sur le Pi | Installation sur le Pi |
