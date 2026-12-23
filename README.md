# Assistant de communication Danse Santé

Assistant pour préparer **en une seule séance** les publications mensuelles de Danse Santé
sur Facebook, Instagram et YouTube : calendrier, textes, visuels et vidéos courtes, avec
validation systématique par Christelle avant toute diffusion.

> Projet mené par Hugo (ING2, ECE Paris) pour Danse Santé — campagne cible : **mars 2027**.

## Pourquoi ce projet

Danse Santé lance en mars 2027 trois nouvelles activités (Danse Bien-être, Danse Santé,
Danse Assise) tout en continuant à promouvoir la Danse Loisir. Aujourd'hui, la préparation
des publications est manuelle et prend du temps. L'objectif est d'automatiser ce qui peut
l'être, en particulier la **création de publicités vidéo** (montage de séquences existantes
ou génération), sans jamais retirer la décision humaine.

## Le cycle d'un mois

| Étape | Ce que fait l'assistant | Ce que garde Christelle |
|---|---|---|
| Planifier | Propose un calendrier : sujet, public, objectif, date, réseau | Choisit les priorités |
| Créer | Prépare textes et visuels adaptés à chaque réseau, signale les médias manquants | Vérifie infos, droits image et musique |
| Diffuser | Publie automatiquement les contenus validés, signale les échecs | Modifie, reporte ou refuse chaque proposition |
| Évaluer | Fait le bilan des réactions, contacts et inscriptions | Prépare le mois suivant |

## Contraintes

- **Budget de fonctionnement : 0 €** (aucun abonnement ni service payant ; 50 € au total
  uniquement pour la publicité estivale, avec l'accord de Christelle).
- **Hébergement** de l'interface sur un Raspberry Pi.
- **Indépendant** de l'application de gestion des cours.
- **Aucun contenu ne part sans l'accord de Christelle** ; toute modification après
  validation lui est soumise à nouveau.

## État actuel : V1 utilisable sur PC

Le code a commencé en parallèle du cadrage ([décision 0007](docs/decisions/0007-coder-en-parallele-du-cadrage.md)).
L'appli, protégée par un mot de passe, permet de :

- **suivre les huit pubs de l'année** : une ambiance par trimestre, assise et debout, avec les
  consignes de Christelle ([`config/pubs.toml`](config/pubs.toml)) ;
- **publier une vidéo** : on l'ajoute, l'appli propose un son, un texte et le meilleur moment,
  Christelle valide, puis elle part ;
- **planifier le mois** (F1) et **rédiger les textes** de chaque publication par réseau (F2) ;
- **connecter l'agenda** (Google Agenda ou fichier `.ics`) et annoncer ses événements à la
  bonne date ;
- **ajouter une vidéo déjà prête** à chaque publication ;
- **suivre des conseils** : heure de publication, musique à chercher, meilleurs jours du mois et
  étapes pour publier, à partir d'études citées dans [`config/conseils.toml`](config/conseils.toml) ;
- **valider, modifier, reporter ou refuser** chaque publication, avec les trois vérifications
  de Christelle (F3, R1 à R3) ;
- **monter ses propres vidéos** en un clip de 20 à 30 s ;
- rester en **mode essai** tant que les comptes Facebook et Instagram ne sont pas reliés
  ([les relier](docs/publication-reseaux.md)).

Les pubs animées se fabriquent à part, avec le dossier [`fabrique/`](fabrique/README.md)
([décision 0012](docs/decisions/0012-creation-a-part.md)).

Voir [l'architecture](docs/architecture.md).

### Installer et lancer sur Windows

1. Télécharger le dépôt (bouton **Code → Download ZIP** sur GitHub). **Avant de l'extraire** :
   clic droit sur le ZIP → **Propriétés** → cocher **Débloquer** → **OK**. Sans cela, le Contrôle
   intelligent des applications de Windows 11 peut bloquer l'installation.
   Ensuite, clic droit sur le ZIP → **Extraire tout…**. Les fichiers ne se lancent pas depuis l'intérieur du ZIP.
   Un blocage persiste ? Voir [Installer sur Windows](docs/installation-windows.md).
2. Double-cliquer sur **`installer-windows.bat`** : il installe Python et FFmpeg s'ils manquent
   et demande de choisir le mot de passe.
   Si des programmes viennent d'être installés, il demande de le relancer une fois.
3. Double-cliquer sur **`lancer-windows.bat`** : l'appli s'ouvre dans le navigateur
   (`http://localhost:8000`). Garder la fenêtre noire ouverte pendant l'utilisation.

Un téléphone sur le même Wi-Fi peut aussi l'ouvrir, à l'adresse affichée dans la fenêtre.

### Pour développer (Linux, macOS ou Windows)

```bash
python -m assistant mot-de-passe                               # une fois
python -m assistant serveur donnees/mars-2027/priorites.toml   # puis ouvrir l'adresse affichée
python -m assistant serveur donnees/mars-2027/priorites.toml --sans-mot-de-passe   # essai local
python -m assistant planifier donnees/mars-2027/priorites.toml --sortie sorties/mars-2027
python -m assistant publier donnees/mars-2027/priorites.toml   # publication du jour (simulation)
python -m pytest -q
```

Python 3.11 ou plus, aucune dépendance Python pour l'appli (pytest pour les tests). Le montage
demande FFmpeg ; la [fabrique](fabrique/README.md) demande en plus Node.js et numpy.

## Dossier de reprise

Tout ce qu'il faut pour comprendre le projet et le reprendre se trouve dans [`docs/`](docs/README.md) :

| Document | Contenu |
|---|---|
| [Architecture](docs/architecture.md) | Modules, algorithme de planification, utilisation |
| [Méthode de travail](docs/methode.md) | Agile : sprints de 2 semaines, rôles, rituels |
| [Spécifications générales](docs/specifications-generales.md) | Besoin, acteurs, publics, périmètre, exigences |
| [Décisions](docs/decisions/README.md) | Chaque choix important et sa justification |
| [Essais](docs/essais/README.md) | Essais réussis ou abandonnés, avec leurs résultats |
| [Tests](docs/tests/README.md) | Plan de tests et retours de Pierre-Yves |
| [Backlog](docs/backlog.md) | Ce qui reste à faire, priorisé |
| [Prochaine étape](docs/prochaine-etape.md) | Ce sur quoi on travaille maintenant |

## Acteurs

- **Christelle** — maîtrise d'ouvrage (MOA) : fixe les priorités, valide les résultats.
- **Pierre-Yves** — assistance à maîtrise d'ouvrage (AMOA) : gère les réseaux sociaux, interlocuteur au quotidien.
- **Hugo** — conception et réalisation de l'assistant.

Site : [www.dansesante.fr](https://www.dansesante.fr)
