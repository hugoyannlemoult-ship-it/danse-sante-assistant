# « La goutte » : film pour les réseaux, 30 secondes

Une goutte tombe sur la ville en fête ; de l'éclaboussure naît un homme d'eau, assis, qui danse avec les bras, puis lève les bras et lance deux jets d'eau qui dessinent le logo.
Tout est fabriqué en code : aucun modèle vidéo, aucune image extérieure. Seule la musique vient d'ailleurs : « English Waltz » de JuliusH (Pixabay), à fournir avec `--musique` ; elle n'est pas dans le dépôt.

- `film.py` : la scène, la caméra et l'eau, calculées par Blender (Cycles, sans carte graphique)
- `danseur.mjs` : la chorégraphie du danseur assis
- `lieu.py` : la rue, les immeubles, les stands, les guirlandes
- `finition.py` : couleurs, phrases (`TEXTES`), logo, montage

```
pip install bpy numpy opencv-python-headless pillow OpenEXR   # Python 3.13 ; il faut aussi Node 20+ et ffmpeg
python film.py /tmp/goutte --part 0/1        # environ 15 s par image sur 4 cœurs, soit 3 h ; reprend où il s'est arrêté
python finition.py /tmp/goutte goutte.mp4 --musique valse.mp3
```

Pour contrôler quelques instants : `--images 3,14,28` (avec `--hauteur 640` pour aller vite).
