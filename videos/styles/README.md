# Cinq styles de pub vidéo

Des pubs de 13,5 s (vertical 1080 × 1920, 24 images/s) dans cinq styles qui partagent la même
charte, et qui varient à chaque vidéo. Les vingt styles retirés le 23/12/2026 sont sur la branche
[`archive/24-styles`](https://github.com/hugoyannlemoult-ship-it/danse-sante-assistant/tree/archive/24-styles/videos/styles).

| Style | Code | Description | Fabrication (4 cœurs, sans carte graphique) |
|---|---|---|---|
| Coucher de soleil | `silhouettes` | Des silhouettes dansent devant la mer, dans la lumière du soir. | 48 s |
| Néons | `neon` | Des enseignes lumineuses qui s'allument sur un mur de briques. | 24 s |
| Lucioles | `lucioles` | Des points de lumière se rassemblent la nuit et forment les danseurs. | 22 s |
| Papier et lumière | `lanterne` | Un paysage en papier découpé, éclairé de l'intérieur. | 26 s |
| Fête de quartier | `fete` | Une place de ville la nuit, avec guirlandes, néons et spots fluo. | 40 s |

La liste lue par l'application est `styles.json` ; l'image de chaque style est `apercus/CODE.jpg`.

## La charte et ce qui varie

`charte.js` fixe ce qui ne change jamais : couleurs du logo, police, place des textes. L'écran de fin
(`poserLogo` dans `commun.js`) et les trois notes de signature (`musique.py`) sont communs aussi.

Une variante décrit le reste. Les choix possibles sont dans `variantes.json` :

```json
{"teinte": "violet", "scene": "rencontre", "decor": "deux", "vedette": "nadia", "pas": "ensemble",
 "texte": "mots", "assis": "un", "miroir": false, "graine": 42}
```

`assis` vaut `un`, `tous` (Danse Assise) ou `aucun` ; `graine` décide des autres danseurs et de
leur groupe final. `scene` est la mise en scène, ce qui change le plus d'une pub à l'autre :

| `scene` | Ce qu'on voit |
|---|---|
| `rencontre` | Deux personnes se rejoignent et dansent en couple |
| `rejoindre` | Une personne seule, puis d'autres viennent la rejoindre |
| `portraits` | Des gros plans, un danseur à la fois |
| `travelling` | La caméra longe une file de danseurs |
| `ronde` | Une ronde tourne |
| `croisements` | Les danseurs échangent leurs places |
| `bras` | Des bras qui se lèvent, puis la caméra découvre le corps |
| `eclats` | Des plans courts, coupés en rythme |
| `horizon` | Une personne arrive de loin |

Dans l'application, `assistant/variantes.py` choisit la variante pour s'éloigner des pubs précédentes.

Les décors de « Fête de quartier » : `un` rue en fête, `deux` marché de Noël, `trois` place avec grande
roue. Dans `styles.json`, `decors_saison` réserve un décor à certains mois : l'appli ne propose le
marché de Noël qu'en novembre et décembre.

## Changer les textes et refaire les vidéos

Les textes sont dans `textes.json`. Le rendu ne consomme **aucun crédit Claude**.
Il faut Node 20+, ffmpeg (dans le PATH) et Python 3 avec numpy (`pip install numpy`).
Sous Windows, le programme lancé est `python` ; ailleurs, `python3`. La variable
d'environnement `PYTHON` permet d'en choisir un autre.

```sh
npm install && npx playwright install chromium
node rendre.mjs                               # toutes les vidéos, dans sortie/
node rendre.mjs neon --textes assise.json     # un style, avec d'autres textes
node rendre.mjs lanterne --images 0,3,7,12    # quelques images, pour contrôler
```

Trois options facultatives :

- `--variante ma-variante.json` : couleurs, danseurs, pas et placements (voir plus bas).
- `--logo marque/logo.png` : pose le logo dans une pastille blanche sur la dernière scène.
- `--musique morceau.mp3` : remplace la valse du style par ce morceau, répété si besoin et baissé
  à la fin.

La taille des titres s'adapte à la longueur des lignes. Au-delà d'environ 25 caractères par
ligne, le texte devient petit : mieux vaut couper en deux lignes. Les fichiers donnés à `--textes`
et `--variante` doivent se trouver dans ce dossier.

## Comment c'est fait

- `danseurs.js` : les sept danseurs, leurs pas et leur dessin, en silhouette ou en contour.
- `danseurs/` : les corps 3D et les mouvements captés sur de vrais danseurs ([mode d'emploi et droits](danseurs/README.md)).
- `variante.js` : applique la variante avant de charger le film.
- `mise-en-scene.js` : les neuf récits. Chacun est une suite de plans qui donne la place des danseurs
  en mètres et le mouvement d'une caméra en perspective.
- `commun.js` : format, durée, moments des coupes (calés sur la musique) et écran de fin.
- `base2d.js` : plans, contours et animation des textes.
- `films/` : un fichier par style. Chacun exporte `creer(textes)`, qui renvoie `dessine(t)`.
- `musique.py` : une valse originale par style et la signature sonore, synthétisées.
- `rendre.mjs` : filme la page image par image, puis ajoute la musique.

## Droits

- `moteurs/ciel.js`, `lib-decoupe.js` : code de [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar)
  (révision `439b98a`), licence MIT (`moteurs/LICENCE-MIT.txt`), adapté. Son fichier `LICENSE` précise que
  les films réalisés avec la bibliothèque appartiennent à leur auteur, usage commercial compris, sans
  mention obligatoire.
- `danseurs/` : corps et mouvements de vrais danseurs, libres d'usage ; sources dans
  [danseurs/README.md](danseurs/README.md).
- `polices/Quicksand.ttf` : Google Fonts, licence SIL OFL 1.1.
- Danseurs : mouvements de la base CMU et corps Anny, réutilisables sans restriction
  ([détail](danseurs/README.md)).
- Musique : composée et synthétisée pour ce projet. Pas de voix.
