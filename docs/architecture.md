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
| `assistant/statique/` | Icônes de l'application | ✅ v0.2 |
| `assistant/textes.py` | **F2** : texte de chaque publication adapté au réseau, contrôle des règles | Semaine 1 |
| `assistant/visuels.py` | **F2** : visuels à partir de modèles, médias manquants signalés | Semaines 2-3 |
| `assistant/web.py` (suite) | **F3** : boutons valider, modifier, reporter, refuser | Semaines 2-3 |
| `assistant/publication.py` | **F3** : publication automatique des contenus validés, échecs signalés | Semaine 4 |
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

## Utilisation

```bash
python -m assistant planifier donnees/mars-2027/priorites.toml                         # affiche le calendrier
python -m assistant planifier donnees/mars-2027/priorites.toml --sortie sorties/mars-2027  # écrit .md et .csv
python -m assistant serveur donnees/mars-2027/priorites.toml                           # interface web
python -m pytest -q                                                                     # tests
```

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
| Génération des textes : modèles à trous (déterministes, 0 €) ou modèle de langue local (Ollama) | Brique textes |
| Stockage des propositions et de leur statut : SQLite (fichier unique, sauvegarde simple) | Brique validation |
| Garder `http.server` ou passer à Flask quand il faudra des formulaires et un mot de passe | Brique validation |
| Montage vidéo : FFmpeg sur le Pi ou sur l'ordinateur de Pierre-Yves | Brique visuels, après l'essai vidéo |
