# 0004 — Héberger l'interface sur le Raspberry Pi

- **Statut** : Acceptée
- **Date** : 18/12/2026
- **Décideurs** : Christelle (cahier des besoins)

## Contexte
Un Raspberry Pi est disponible ; un hébergement payant est exclu par le budget.

## Décision
L'interface de l'assistant est hébergée sur le Raspberry Pi.

## Conséquences
- Ressources limitées (processeur, mémoire) : les traitements lourds, comme le montage ou
  la génération vidéo, devront être testés sur le Pi ou exécutés ailleurs (par exemple sur
  l'ordinateur de Pierre-Yves) — à trancher par un essai.
- Il faudra prévoir l'accès à distance sécurisé, les sauvegardes et la reprise après coupure.
- Le modèle (Pi 4, Pi 5…) et sa mémoire sont à relever : _à compléter_.
