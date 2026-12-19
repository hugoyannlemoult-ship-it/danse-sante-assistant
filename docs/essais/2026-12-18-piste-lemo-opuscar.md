# Piste vidéo : Lemo-Opuscar (films générés en code)

- **Date** : 18/12/2026
- **Résultat** : ⚠️ piste candidate, à confirmer pendant l'étape 03
- **Participants** : Hugo (test personnel préalable, puis premier test Danse Bien-être le 19/12/2026)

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

## Test n° 1 — Danse Bien-être (19/12/2026)

### Brief
- **Activité** : Danse Bien-être
- **Format** : vidéo verticale (9:16) de 30 s
- **Style Lemo-Opuscar** : *Watercolor Brush* (aquarelle)
- **Voix** : Denise (voix de synthèse Microsoft)

### Rendu (évalué sur 6 images extraites de la vidéo)
- ✅ Très réussi, **sans aspect « IA »** : aquarelle douce et cohérente d'une scène à l'autre.
- ✅ Personnages variés ; une personne assise fait aussi écho à Danse Assise.
- ✅ Logo bien intégré.
- ✅ Voix jugée correcte pour un test par Hugo.
- ❌ Écran final : l'accent de « Bien-être » flotte au-dessus du mot (problème de typographie).
- ❌ Première scène : une simple tache rouge, trop vide pour une accroche de 3 s. Sur les
  réseaux, les 3 premières secondes décident si la personne continue à regarder.

### Mesures

| Critère | Valeur |
|---|---|
| Sujet testé | Danse Bien-être |
| Durée et format du film | 30 s, vertical 9:16 |
| Temps total (prompt, génération, rendu, retouches) | Environ 1 h (estimation d'Hugo) |
| Tokens / part du quota consommés | Non mesuré : à relever au prochain test |
| Coût | 0 € supplémentaire (abonnement existant), à confirmer avec la consommation de quota |
| Machine de rendu et temps de rendu | Non relevé : à noter au prochain test |
| Droits de la voix | Voix Denise (Microsoft) : **usage commercial à vérifier** avant toute diffusion |
| Avis de Christelle | À recueillir |

### À corriger au prochain test
1. Accroche : remplacer la tache rouge par une scène qui montre tout de suite le sujet
   (une personne qui danse, ou le message clé en texte).
2. Écran final : corriger le placement de l'accent de « Bien-être » (police ou rendu du texte).
3. Relever la consommation de tokens et le temps de rendu.
4. Vérifier les conditions d'usage commercial de la voix Denise, ou prévoir une autre voix.

## Conclusion
Premier test encourageant sur le rendu. À confirmer après l'essai comparatif de l'étape 03
(captation, montage, film en code), avec les mesures de tokens et l'avis de Christelle. Si la piste est retenue, rédiger une décision
dans `docs/decisions/`.
