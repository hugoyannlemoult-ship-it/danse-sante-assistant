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

## État actuel

Le cadrage se termine et le code a commencé ([décision 0007](docs/decisions/0007-coder-en-parallele-du-cadrage.md)).
Livré : la **planification du mois** (F1), la **rédaction des textes par réseau** (F2), le
**montage automatique** de vidéos en films de 20 à 30 s et une **application web installable**
sur PC et téléphone. Voir [l'architecture](docs/architecture.md).

```bash
python -m assistant serveur donnees/mars-2027/priorites.toml   # puis ouvrir l'adresse affichée
python -m assistant planifier donnees/mars-2027/priorites.toml --sortie sorties/mars-2027
python -m assistant monter cours1.mp4 cours2.mp4 --activite bien_etre   # montage sans l'interface
python -m pytest -q
```

Python 3.11 ou plus, aucune dépendance Python (pytest seulement pour les tests). Le montage
vidéo demande FFmpeg : `sudo apt install ffmpeg`.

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
