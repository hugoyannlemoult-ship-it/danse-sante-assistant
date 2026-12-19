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
| `assistant/textes.py` | **F2** : texte de chaque publication adapté au réseau, contrôle des règles | Semaine 1 |
| `assistant/visuels.py` | **F2** : visuels à partir de modèles, médias manquants signalés | Semaines 2-3 |
| `assistant/web/` | **F3** : interface de validation (valider, modifier, reporter, refuser) | Semaines 2-3 |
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
python -m pytest -q                                                                     # tests
```

## Choix restant à faire

| Question | Quand |
|---|---|
| Génération des textes : modèles à trous (déterministes, 0 €) ou modèle de langue local (Ollama) | Brique textes |
| Stockage des propositions et de leur statut : SQLite (fichier unique, sauvegarde simple) | Brique validation |
| Framework web léger pour l'interface (Flask ou bibliothèque standard) | Brique validation |
| Montage vidéo : FFmpeg sur le Pi ou sur l'ordinateur de Pierre-Yves | Brique visuels, après l'essai vidéo |
