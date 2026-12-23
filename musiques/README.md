# Musiques originales de Danse Santé

Six morceaux écrits pour le projet, à choisir et à écouter dans le calendrier
(« Heure et musique ») et sur la page « Montage ». Tout est calculé par programme : aucun échantillon, aucune parole,
aucune mélodie reprise. Les playlists fournies par Hugo n'ont servi qu'à fixer le style,
le tempo et l'ambiance.

| Morceau | Activité | Tempo (BPM) | Début, montée, fin | Instruments |
|---|---|---|---|---|
| **Salsa de soirée** (`salsa-soiree`) | Soirée dansante | 170 à 190 | Percussions et piano (2 s), appel des cuivres, phrase haute avec la cloche, trois coups ensemble et accent final. | Piano montuno, trompettes, trombones, contrebasse, congas, timbales, bongos, clave 2-3 |
| **Salsa douce** (`salsa-douce`) | Danse Bien-être | 146 à 160 | Guitare et congas, puis la flûte chante, marimba et cordes en soutien, accord égrené. | Guitare nylon, flûte, marimba, cordes, contrebasse, congas, maracas, clave 2-3 |
| **Valse lente** (`valse-lente`) | Danse Bien-être | 84 à 90 | Piano seul, entrée des violons, montée, fin en fondu sur l'accord de tonique. | Piano, cordes, guitare, contrebasse, balais très discrets |
| **Valse respirée** (`valse-assise`) | Danse Assise | 84 à 90 | Guitare et flûte, cordes qui portent la respiration, fin en fondu. | Flûte, guitare nylon, cordes, contrebasse, sans percussion |
| **Danse en ligne** (`ligne-soiree`) | Soirée dansante | 120 à 130 | Rythme seul pour caler les pas, refrain à l'accordéon, cuivres en réponse, accent final. | Accordéon, batterie, claps, basse, piano, trompettes, trombone |
| **Danse en ligne assise** (`ligne-assise`) | Danse Assise | 118 à 122 | Marimba et claps, mélodie en notes longues, deuxième phrase plus haute, dernier clap. | Marimba, accordéon doux, guitare, cordes, contrebasse, claps, maracas |

La valse est en 3/4, les autres morceaux en 4/4.

## Comment ça marche

- `composer.py` : les partitions (accords, mélodies, rythmes) et le mixage.
- `instruments.py` : les sons, calculés avec numpy.
- `musiques.json` : ce que l'appli affiche.
- `CODE.mp3` : la version de 28 secondes, pour l'écoute.

Pour une vidéo, le morceau est **recomposé à sa durée exacte** : le nombre de mesures et le
tempo s'ajustent pour que l'accord final tombe à la fin. Sans numpy, le MP3 est utilisé et
coupé en fondu.

```bash
python musiques/composer.py salsa-soiree salsa.wav 20     # 20 secondes de salsa
```

Après une modification, refaire le MP3 d'écoute :

```bash
python musiques/composer.py salsa-soiree salsa.wav
ffmpeg -y -t 28 -i salsa.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -b:a 160k musiques/salsa-soiree.mp3
```
