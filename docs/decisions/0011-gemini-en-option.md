# 0011 — Gemini en option pour les textes, l'IA locale en secours

- **Statut** : Proposée
- **Date** : 23/12/2026
- **Décideurs** : Hugo

## Contexte
L'IA locale écrit des accroches correctes mais parfois maladroites, et demande un PC assez récent.
Hugo utilise déjà Gemini.

## Décision
Si une clé existe, Gemini Helium (`gemini-helium`) écrit les accroches. S'il ne répond pas (hors ligne,
quota atteint, clé refusée), l'IA locale prend le relais, puis les textes des fiches. Les règles de
contrôle sont les mêmes dans les trois cas.

## Conditions à connaître
- Offre gratuite, sans carte bancaire ; les limites se lisent dans
  [AI Studio](https://aistudio.google.com/rate-limit).
- **En Europe**, les [conditions de Google](https://ai.google.dev/gemini-api/terms-archive/terms_12_18_25)
  (version du 18/12/2025, la plus récente consultée) demandent l'offre **payante** pour une application
  mise à disposition d'autres utilisateurs. L'offre gratuite convient donc aux essais de Hugo ; pour
  un usage régulier par Christelle, il faut activer la facturation ou garder l'IA locale.
- Google ne reçoit que la fiche d'activité, d'anciennes accroches et le ton de la pub. Aucune donnée
  d'adhérent. L'appli demande de ne pas conserver l'échange (`store: false`).

## Conséquences
- La clé reste sur l'ordinateur, dans `secrets/gemini.key`, que Git ignore : le dépôt est public.
- Pour créer la clé : [AI Studio](https://aistudio.google.com/apikey), puis coller la clé seule dans ce fichier.
- Pas encore essayé avec une vraie clé : seul un faux serveur a servi aux tests.
