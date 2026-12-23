# Vingt-quatre styles de pub vidéo

Le même message de 13,5 s (vertical 1080 × 1920, 24 images/s) dans vingt-quatre styles, pour que
Christelle choisisse. Les quatre premiers sont adaptés du plugin
[Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar) (Silhouette Rhythm, Risograph Print, One-line Drawing, Paper Pop-up Book) ;
les vingt autres sont écrits pour ce projet.

| Style | Code | Description |
|---|---|---|
| Coucher de soleil | `silhouettes` | Des silhouettes dansent devant la mer, dans la lumière du soir. |
| Affiche sérigraphiée | `serigraphie` | Des couleurs franches et un grain d'impression, comme une affiche d'atelier. |
| Dessin au trait | `trait` | Un seul trait se dessine sur le papier et devient danseuse. |
| Livre animé | `popup` | Des danseurs en papier se relèvent dans un livre qui s'ouvre. |
| Vitrail | `vitrail` | Une grande fenêtre de verre coloré, traversée par la lumière. |
| Aquarelle | `aquarelle` | Des couleurs douces et transparentes, posées à l'eau sur du papier. |
| Encre japonaise | `encre` | Des silhouettes au pinceau, des montagnes dans la brume et un soleil rouge. |
| Papier et lumière | `lanterne` | Un paysage en papier découpé, éclairé de l'intérieur. |
| Gravure ancienne | `gravure` | Des hachures fines, comme dans un vieux livre illustré. |
| Affiche de voyage | `affiche` | Un paysage ensoleillé, dans l'esprit des anciennes affiches de vacances. |
| Pop art | `popart` | Des couleurs vives, des points et des rayons, comme dans une bande dessinée. |
| Art déco | `artdeco` | De l'or sur fond de nuit, pour une ambiance de bal des années 20. |
| Formes géométriques | `bauhaus` | Des cercles, des triangles et trois couleurs primaires qui dansent. |
| Grandes lettres | `suisse` | De très gros mots et peu d'images, pour un message qui se lit vite. |
| Papiers découpés | `papiers` | Des morceaux de papier colorés, comme un générique des années 60. |
| Pictogrammes | `pictogramme` | Les petits bonshommes des panneaux se mettent à danser. |
| Tableau noir | `craie` | Un dessin à la craie qui se trace et s'anime. |
| Néons | `neon` | Des enseignes lumineuses qui s'allument sur un mur de briques. |
| Lucioles | `lucioles` | Des points de lumière se rassemblent la nuit et forment les danseurs. |
| Années 50 | `retro` | Un dessin animé rétro, gai, aux couleurs pastel. |
| Jeu vidéo rétro | `pixel` | De gros pixels et une boîte de dialogue, comme sur une vieille console. |
| Crayons de couleur | `crayon` | Un dessin d'enfant, avec un soleil, une maison et un arc-en-ciel. |
| Peinture à l'huile | `huile` | Un tableau repeint sans cesse, avec des touches épaisses et colorées. |
| Estampe japonaise | `estampe` | Une grande vague bleue, un soleil rouge et des vêtements à motifs. |

La liste lue par l'application est `styles.json` ; l'image de chaque style est `apercus/CODE.jpg`.

## Changer les textes et refaire les vidéos

Les textes sont dans `textes.json`. Le rendu ne consomme **aucun crédit Claude**.
Il faut Node 20+, ffmpeg (dans le PATH) et Python 3 avec numpy (`pip install numpy`).
Sous Windows, le programme lancé est `python` ; ailleurs, `python3`. La variable
d'environnement `PYTHON` permet d'en choisir un autre.

```sh
npm install && npx playwright install chromium
node rendre.mjs                               # toutes les vidéos, dans sortie/
node rendre.mjs trait --textes assise.json    # un style, avec d'autres textes
node rendre.mjs popup --images 0,3,7,12       # quelques images, pour contrôler
```

Deux options facultatives :

- `--logo marque/logo.png` : pose le logo dans une pastille blanche sur la dernière scène.
- `--musique morceau.mp3` : remplace la valse du style par ce morceau, répété si besoin et baissé
  à la fin.

La taille des titres s'adapte à la longueur des lignes. Au-delà d'environ 25 caractères par
ligne, le texte devient petit : mieux vaut couper en deux lignes. Le fichier donné à `--textes`
doit se trouver dans ce dossier.

## Comment c'est fait

- `danseurs.js` : les danseurs, communs à tous les styles. Une fonction `pose(personnage, t)`
  calcule la position du corps ; chaque style la dessine à sa façon.
- `commun.js` : format, durée et moments des coupes (calés sur la musique).
- `base2d.js` : outils des styles dessinés à plat (plans, placements, textes, textures).
- `films/` : un fichier par style. Chacun exporte `creer(textes)`, qui renvoie `dessine(t)`.
- `musique.py` : des valses originales, synthétisées ; mélodie et instruments changent selon le style.
- `rendre.mjs` : filme la page image par image, puis ajoute la musique.

Pour ajouter un style : écrire `films/CODE.js`, l'ajouter dans `styles.json` et dans `PARTITIONS`
(`musique.py`), puis enregistrer son image dans `apercus/` (360 × 640, moins de 40 Ko).

## Droits

- `moteurs/ciel.js`, `riso.js`, `papier-trait.js`, `papier-decoupe.js`, `lib-decoupe.js` : code de
  Lemo-Opuscar (révision `439b98a`), licence MIT (`moteurs/LICENCE-MIT.txt`), imports adaptés.
  Son fichier `LICENSE` précise que les films réalisés avec la bibliothèque appartiennent à leur
  auteur, usage commercial compris, sans mention obligatoire.
- `moteurs/noyer.jpg` : Poly Haven, *American Walnut Veneer*, CC0.
- `polices/` : Google Fonts, licence SIL OFL 1.1 (Alfa Slab One, Anton, Archivo, Bangers, Barlow
  Condensed, Bebas Neue, Bricolage Grotesque, Cabin Sketch, Caveat, Caveat Brush, Cinzel, Cormorant,
  Figtree, Fredoka, Jost, Lilita One, Limelight, Lobster, Londrina Solid, Marcellus, Patrick Hand,
  Pixelify Sans, Playfair, Quicksand, Sacramento, Tilt Neon).
- Musique : composée et synthétisée pour ce projet. Pas de voix.
