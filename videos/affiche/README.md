# Pub illustrée : « Danse Assise, la fête de quartier »

Pub verticale de 15 secondes, entièrement dessinée en code (canvas), sans photo, sans modèle 3D et sans Lemo-Opuscar.
Un homme reste assis du début à la fin ; il tape dans ses mains, la nuit s'ouvre et tout le quartier vient danser autour de lui.

- `dessin.js` : formes, ombres à l'aérographe, bords éclairés
- `personnage.js` : un personnage articulé, assis ou debout, et ses tenues (`TENUES`)
- `danse.js` : la chorégraphie, posée sur les temps de la musique (127 BPM)
- `ville.js` : piste lumineuse, immeubles, balcons, guirlandes, boule à facettes, confettis
- `film.js` : caméra, déroulé et textes (`TEXTES`)

Voir la pub : servir le dépôt (`python3 -m http.server`) puis ouvrir `/videos/affiche/film.html` (`?t=6.9` fige un instant).
Produire le MP4 : `node videos/affiche/rendre.mjs` (environ une minute ; Playwright, ffmpeg, Python avec numpy).
