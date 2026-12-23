# Fabrique : les pubs animées, à part de l'appli

L'appli de Christelle ne génère plus de pub ([décision 0012](../docs/decisions/0012-creation-a-part.md)).
Les vidéos sont préparées ici, puis ajoutées à une publication avec le bouton « Ajouter la vidéo ».

```bash
cd videos/styles && npm install && cd ../..                       # une fois
python -m fabrique --activite bien_etre --style neon --muette     # -> sorties/…mp4
python -m fabrique --activite assise --idees                      # trois idées de textes
python -m fabrique --help
```

Il faut Node.js, FFmpeg et Python ; numpy pour recomposer les musiques à la durée exacte.

| Fichier | Rôle |
|---|---|
| `generation.py` | Contrôle les textes et lance le moteur de [`videos/styles`](../videos/styles/README.md) |
| `variantes.py` | Couleurs, danseurs, pas et décor éloignés des pubs déjà faites |
| `idees.py`, `ia.py` | Idées de textes, avec l'IA locale si Ollama est installé (`config/ia.toml`) |

L'ancien écran « Créer une pub » est dans l'historique Git :
`git show d59ba3f:assistant/statique/creer.html`.
