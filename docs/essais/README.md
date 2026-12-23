# Essais réussis ou abandonnés

On garde la trace de **tout** ce qui a été essayé, surtout ce qui n'a pas marché : un essai
abandonné évite à la personne suivante de perdre le même temps.

## Index

| Date | Essai | Résultat | Fichier |
|---|---|---|---|
| _à venir_ | Comparer captation courte, montage et illustration générée (étape 03) | — | — |
| 18/12/2026 | Piste vidéo Lemo-Opuscar : films générés en code | ⚠️ candidate | [2026-12-18-piste-lemo-opuscar.md](2026-12-18-piste-lemo-opuscar.md) |
| 23/12/2026 | IA locale pour les textes : quatre petits modèles comparés | ✅ réussi | [2026-12-23-ia-locale.md](2026-12-23-ia-locale.md) |

Résultats possibles : ✅ réussi, ⚠️ partiel, ❌ abandonné.

## Essais prévus

L'étape 03 du cahier des besoins demande de comparer, sur une même publication :

| Piste | Description | Critères à mesurer |
|---|---|---|
| Captation | Courte vidéo de Christelle filmée au smartphone | Rendu, temps de préparation, coût |
| Montage | Assemblage de photos et séquences existantes (texte, musique libre, sous-titres) | Rendu, temps de préparation, coût |
| Illustration générée | Image ou vidéo produite par un outil de génération gratuit | Rendu, temps, coût, droits d'usage |
| Film en code | Animation écrite en code avec Lemo-Opuscar ([fiche](2026-12-18-piste-lemo-opuscar.md)) | Rendu, temps, tokens consommés, droits voix et musique |

## Modèle

Copier ce bloc dans un nouveau fichier `AAAA-MM-JJ-titre-court.md` :

```markdown
# Titre de l'essai

- **Date** : JJ/MM/AAAA
- **Résultat** : ✅ réussi | ⚠️ partiel | ❌ abandonné
- **Participants** : 

## Objectif
Quelle question cet essai devait-il trancher ?

## Ce qui a été fait
Outils, versions, étapes, fichiers produits (lien).

## Mesures
| Critère | Valeur |
|---|---|
| Temps de préparation | |
| Coût | |
| Avis de Pierre-Yves | |
| Avis de Christelle | |

## Conclusion
Ce qu'on retient, et la décision éventuelle qui en découle (lien vers `decisions/`).
```
