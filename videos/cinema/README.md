# Pubs en vraie 3D

Une deuxième façon de fabriquer les pubs, sans Lemo-Opuscar : une rue de ville la nuit, construite et
éclairée dans [Blender](https://www.blender.org) (gratuit). Les reflets, le flou et la lumière sont calculés
comme avec une vraie caméra.

**Le film d'essai** : « Danse Assise », ambiance boîte de nuit (janvier à mars), 15 s, 1080 × 1920.
Le cercle du logo devient un anneau de néon ; un homme assis danse devant, à contre-jour, du début à la fin.

| Consigne de Christelle | Dans le film |
|---|---|
| L'homme assis tout du long | Il est au centre des cinq plans |
| Touches fluo, spots de fête | Anneau et phrases en néon, boule à facettes, guirlandes |
| Fête de quartier, ville moderne | Immeubles allumés, stands, gens qui dansent debout |
| Personnages en ombre bleu foncé, halo clair | Ombres bleu nuit, contour lumineux |

## Fabriquer la vidéo

Il faut Python 3.13, Node 20+, ffmpeg, et environ 2 Go d'espace libre.

```sh
pip install bpy numpy opencv-python-headless pillow OpenEXR
python rendre.py --images 0,5,13     # quelques images, pour contrôler
python rendre.py                     # tout le film ; reprend où il s'était arrêté
python finition.py                   # halos, contact, logo, musique : sortie/film.mp4
```

Le calcul prend environ 1 h 15 sur 4 cœurs sans carte graphique (360 images de 12 s). Il n'a été essayé que
sous Linux. `--part 0/2` et `--part 1/2` le partagent entre deux machines.

## Changer quelque chose

- `film.py` : les phrases, les plans, la caméra, qui danse et où. Changer une phrase demande de recalculer
  les images de son plan : effacer leurs fichiers dans `sortie/calques/`.
- `lieu.py` : le lieu et ses lumières. C'est ce fichier qu'il faudra décliner pour les autres ambiances.
- `finition.py` : ce qui s'ajoute après le calcul. Il se relance en quelques minutes.
- `danseurs.mjs` : anime les corps de [`../styles/danseurs`](../styles/danseurs/README.md).

## Droits

Décor, images des fenêtres et vitrines : dessinés par ce code. Danseurs : mêmes sources libres que les autres
styles. Musique : `musiques/composer.py`. Blender est sous licence GPL, qui ne s'applique pas aux films produits.
