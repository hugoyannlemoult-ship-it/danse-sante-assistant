# 0009 — Lire le planning par l'adresse iCal de l'agenda

- **Statut** : Proposée (agenda exact à confirmer avec Pierre-Yves)
- **Date** : 23/12/2026
- **Décideurs** : Hugo

## Contexte
Hugo veut connecter le planning des cours et événements à l'appli, pour annoncer chaque événement à
la bonne date. Le planning est sans doute dans Google Agenda ; à confirmer.

## Options étudiées
| Option | Avantages | Inconvénients | Coût |
|---|---|---|---|
| Adresse secrète iCal | Rien à installer, lecture seule, marche aussi avec Outlook et iCloud | L'adresse est un secret à protéger ; un compte professionnel peut la masquer | 0 € |
| API Google Agenda (OAuth) | Accès fin, écriture possible | Projet Google Cloud à créer, connexion et jetons à gérer, Google seulement | 0 € |
| Saisir les événements dans l'appli | Aucun lien extérieur | Double saisie, oublis | 0 € |

## Décision
Adresse iCal, avec le dépôt d'un fichier `.ics` en secours.

## Justification
L'appli n'a besoin que de lire. Un même format couvre les principaux agendas, sans dépendance
Python (C1, C4) et sans module de fuseaux horaires à installer sous Windows.

## Conséquences
- L'adresse reste dans `secrets/`, jamais versionnée ni renvoyée au navigateur. En cas de fuite, on
  la réinitialise dans les paramètres de Google Agenda.
- Rien n'est annoncé d'office : on choisit chaque événement, car un agenda contient aussi du privé.
- Un événement modifié dans l'agenda annule la validation de son annonce (R2).
- Les règles de répétition rares ne donnent que leur première date.
