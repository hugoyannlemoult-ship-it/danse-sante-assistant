# Comparaison de quatre styles de vidéo

- **Date** : 22/12/2026
- **Résultat** : ⚠️ partiel, en attente du choix de Christelle
- **Participants** : Hugo (demande), Christelle (choix à venir)

## Objectif
Quel style de film en code convient à Christelle, après le premier essai en aquarelle ?

## Ce qui a été fait
- Relecture du code de Lemo-Opuscar utilisé ici (outils de rendu et moteurs des quatre styles) :
  rien de suspect trouvé. Le plugin n'a pas été installé ; seuls cinq fichiers de dessin sous
  licence MIT sont repris.
- Quatre vidéos de 13,5 s sur le même message, même découpage et mêmes personnages :
  silhouettes au couchant, sérigraphie, un seul trait, livre pop-up.
- Code, textes modifiables et mode d'emploi : [`videos/styles/`](../../videos/styles/README.md).

Défauts du premier essai corrigés : quelqu'un danse dès la première image, et l'accent de
« Bien-être » est bien placé dans les quatre styles.

## Mesures

| Critère | Valeur |
|---|---|
| Rendu d'une vidéo (4 cœurs, sans carte graphique) | 20 s (trait), 1 min 50 (sérigraphie), 3 min (pop-up), 6 min (silhouettes) |
| Crédits Claude pour refaire une vidéo avec d'autres textes | Aucun |
| Crédits Claude pour créer les quatre styles | Non mesuré |
| Droits musique | Musique originale synthétisée |
| Voix | Aucune (droits de la voix Denise toujours à vérifier) |
| Avis de Christelle | À recueillir |

## Suite du 23/12/2026 : vingt styles de plus
À la demande de Hugo, vingt autres styles ont été écrits pour le projet (liste dans
[`videos/styles/README.md`](../../videos/styles/README.md)), avec le même message et les mêmes
personnages. La page de comparaison en montre maintenant vingt-quatre.

| Critère | Valeur |
|---|---|
| Rendu d'une vidéo (4 cœurs, sans carte graphique) | 8 à 26 s selon le style |
| Contrôles | 12 images par vidéo, aucune image noire, 13,5 s, volume entre −13,9 et −15,5 LUFS |
| Autres textes | Essai « Danse Assise » lisible dans les vingt styles |
| Logo | Ajouté à la fin (`--logo marque/logo.png`), vérifié dans les vingt-quatre styles |
| Rendu sous Windows | Pas encore essayé |

## Limites
- `marque/logo.png` est une capture agrandie : le fichier d'origine serait plus net.
- Les vidéos n'ont pas été essayées sur le Raspberry Pi.

## Conclusion
Le 23/12/2026, Hugo a retenu quatre styles : coucher de soleil, néons, lucioles, papier et lumière
([décision 0010](../decisions/0010-quatre-styles-une-charte.md)). Les autres restent sur la branche
`archive/24-styles`. L'avis de Christelle reste à recueillir.
