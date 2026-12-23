# Les danseurs

Les gestes viennent de **vrais danseurs**, enregistrés en studio avec des capteurs. Ils animent des corps
3D habillés, que chaque style dessine à sa façon : ombre, tube de néon, lucioles ou papier découpé.
Aucun visage, aucune personne reconnaissable.

| Fichier | Rôle |
|---|---|
| `corps3d.js` | Anime un corps, fait bouger la jupe et calcule la silhouette. Sans carte graphique. |
| `corps/` | Les sept personnages, fabriqués par `corps.py`. |
| `mouvements/` | Les mouvements, découpés par `mouvements.py` selon `catalogue.json`. |

Les données sont déjà là : l'application n'a besoin de lancer aucun de ces deux programmes Python.

## Ce que l'on peut danser

- `salsa` : chacun ses pas ; `ensemble` : tous le même pas, comme en cours ;
- `twist` : twist et danses des années 60 ; `gestes` : grands gestes des bras ;
- le rôle `couple` : deux partenaires qui dansent vraiment ensemble, mains jointes ;
- assis : le haut du corps suit un vrai mouvement, le bassin reste sur la chaise.

## Ajouter un mouvement

1. Choisir un enregistrement sur [mocap.cs.cmu.edu](https://mocap.cs.cmu.edu) (sujet et numéro).
2. L'ajouter dans `catalogue.json` : `"salsal": ["061_08", 100, 900]` (images de début et de fin, 33 par
   seconde ; au moins 15 secondes). Le début du nom (`salsa`, `twist`, `geste`) décide où il sert.
3. Relancer `python mouvements.py cmu_2020_dfe3e9e0.h5` (mode d'emploi en tête du fichier).

## Droits

- **Mouvements** : [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/faqs.php),
  « may be copied, modified, or redistributed without permission ». Version mise en forme par
  [dm_control](https://github.com/google-deepmind/dm_control) (Apache 2.0).
- **Corps** : [Anny](https://github.com/naver/anny) (Naver, Apache 2.0), d'après MakeHuman (CC0).
- Vêtements, coiffures, jupes et code : écrits pour ce projet.

## Et de vraies vidéos ?

Pour les futures vidéos de Christelle, il faudra l'accord des personnes filmées. Cette piste n'a pas été
essayée : les banques de vidéos n'étaient pas accessibles pendant l'essai. Les mouvements captés ont
deux avantages : on change l'angle, la tenue et la coiffure à volonté, et personne n'est reconnaissable.
