# Piste vidéo : Lemo-Opuscar (films générés en code)

- **Date** : 18/12/2026
- **Résultat** : ⚠️ piste candidate, à confirmer pendant l'étape 03
- **Participants** : Hugo (test personnel préalable, hors projet)

## Objectif
Savoir si Lemo-Opuscar peut servir à produire des vidéos publicitaires courtes qui ne
« font pas IA », comme troisième piste à comparer avec la captation de Christelle et le
montage de médias existants (étape 03, issue #7).

## Ce que c'est
- Plugin pour Claude Code : une boîte à outils de styles de films (99 styles prêts à
  l'emploi, et la possibilité d'en créer). Dépôt d'origine : `lemomo-ai/lemo-opuscar`.
- Les vidéos sont **entièrement produites en code** (canvas / WebGL), sans modèle de génération
  vidéo : Claude écrit le code de l'animation, puis le film est rendu.
- Musique libre de droits et voix de synthèse possibles.
- Licence annoncée : MIT (GitHub ne détecte pas automatiquement la licence du dépôt d'origine :
  vérifier le fichier `LICENSE`, ainsi que la licence des films de démonstration, publiés à part en CC-BY-4.0).

## Ce qui a été fait
Hugo l'a déjà testé à titre personnel et juge le rendu **très bon**, avec un aspect moins
« généré par IA » que les vidéos produites par les modèles de génération. Aucun essai n'a encore
été fait sur un sujet Danse Santé.

## Pourquoi c'est intéressant pour Danse Santé
- Peu de photos et vidéos disponibles, de qualité variable : un film en code (typographie
  animée, formes, couleurs de la marque) ne dépend pas des médias existants.
- Un rendu sobre, sans visages générés, convient bien aux publics sensibles (Danse Santé,
  Danse Assise) et évite les questions de droit à l'image.
- Peut se combiner avec de vraies séquences de Christelle (montage hybride).

## Points de vigilance

| Sujet | Risque | Ce qu'il faudra mesurer ou vérifier |
|---|---|---|
| Coût en tokens et quota | Environ 30 à 60 min et beaucoup de tokens par film. La contrainte C1 interdit tout coût supplémentaire. | Consommation réelle pour un film de 15 à 30 s ; compatibilité avec l'abonnement existant ; nombre de films faisables par mois |
| Code tiers exécuté en local | Le plugin et le code qu'il génère tournent sur la machine | Relire le plugin avant de l'installer, l'épingler à une version précise, l'exécuter dans un dossier isolé |
| Droits voix et musique | Règle R3 : Christelle vérifie les droits musicaux avant diffusion | Source et licence de chaque musique ; conditions d'usage commercial de la voix de synthèse ; validation par Christelle |
| Raspberry Pi (contrainte C2) | Le rendu canvas / WebGL est lourd | Le rendu se fait-il sur le Pi, ou sur l'ordinateur d'Hugo et le Pi ne fait qu'héberger l'interface ? Temps de rendu mesuré (issue #9) |
| Maîtrise du code (contrainte C4) | Hugo doit pouvoir expliquer et modifier ce qui est produit | Hugo sait-il modifier un film généré (texte, couleurs, durée) sans tout régénérer ? |
| Formats des réseaux | Instagram et YouTube Shorts en 9:16, Facebook en 1:1 ou 4:5 | Export dans chaque format, sous-titres incrustés |

## Mesures (à remplir pendant l'étape 03)

| Critère | Valeur |
|---|---|
| Sujet testé | |
| Durée et format du film | |
| Temps total (prompt, génération, rendu, retouches) | |
| Tokens / part du quota consommés | |
| Coût | |
| Machine de rendu et temps de rendu | |
| Avis de Christelle | |

## Conclusion
À compléter après l'essai comparatif de l'étape 03. Si la piste est retenue, rédiger une décision
dans `docs/decisions/`.
