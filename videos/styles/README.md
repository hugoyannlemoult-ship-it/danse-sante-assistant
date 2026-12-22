# Quatre styles de pub vidéo

Le même message de 13,5 s (vertical 1080 × 1920, 24 images/s), dans quatre styles inspirés du
plugin [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar), pour que Christelle choisisse.

| Style | Fichier | Style d'origine |
|---|---|---|
| Silhouettes au couchant | `films/silhouettes.js` | Silhouette Rhythm |
| Sérigraphie | `films/serigraphie.js` | Risograph Print |
| Un seul trait | `films/trait.js` | One-line Drawing |
| Livre pop-up | `films/popup.js` | Paper Pop-up Book |

## Changer les textes et refaire les vidéos

Les textes sont dans `textes.json`. Le rendu ne consomme **aucun crédit Claude**.
Il faut Node 20+, ffmpeg (dans le PATH) et Python 3 avec numpy (`pip install numpy`).
Sous Windows, le programme lancé est `python` ; ailleurs, `python3`. La variable
d'environnement `PYTHON` permet d'en choisir un autre.

```sh
npm install && npx playwright install chromium
node rendre.mjs                               # les quatre vidéos, dans sortie/
node rendre.mjs trait --textes assise.json    # un style, avec d'autres textes
node rendre.mjs popup --images 0,3,7,12       # quelques images, pour contrôler
```

La taille des titres s'adapte à la longueur des lignes. Au-delà d'environ 25 caractères par
ligne, le texte devient petit : mieux vaut couper en deux lignes. Le fichier donné à `--textes`
doit se trouver dans ce dossier.

## Comment c'est fait

- `danseurs.js` : les danseurs, communs aux quatre styles. Une fonction `pose(personnage, t)`
  calcule la position du corps ; chaque style la dessine à sa façon.
- `commun.js` : format, durée et moments des coupes (calés sur la musique).
- `films/` : un fichier par style. Chacun exporte `creer(textes)`, qui renvoie `dessine(t)`.
- `musique.py` : une valse originale, synthétisée, avec des instruments différents selon le style.
- `rendre.mjs` : filme la page image par image, puis ajoute la musique.

## Droits

- `moteurs/ciel.js`, `riso.js`, `papier-trait.js`, `papier-decoupe.js`, `lib-decoupe.js` : code de
  Lemo-Opuscar (révision `439b98a`), licence MIT (`moteurs/LICENCE-MIT.txt`), imports adaptés.
  Son fichier `LICENSE` précise que les films réalisés avec la bibliothèque appartiennent à leur
  auteur, usage commercial compris, sans mention obligatoire.
- `moteurs/noyer.jpg` : Poly Haven, *American Walnut Veneer*, CC0.
- `polices/` : Google Fonts, licence SIL OFL 1.1 (Anton, Barlow Condensed, Bricolage Grotesque,
  Caveat, Fredoka, Lilita One, Sacramento).
- Musique : composée et synthétisée pour ce projet. Pas de voix.
