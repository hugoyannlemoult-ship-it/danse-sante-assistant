# 0001 — Travailler en agile plutôt qu'en cycle en V

- **Statut** : Acceptée
- **Date** : 18/12/2026
- **Décideurs** : Hugo (à présenter à Christelle et Pierre-Yves)

## Contexte
Il faut choisir comment organiser le projet. Les besoins ne sont pas figés : le cahier des
besoins demande d'essayer sur un mois réel, de faire tester **à chaque étape** par
Pierre-Yves et de laisser Christelle arbitrer les priorités. Les retours des réseaux
(réactions, inscriptions) feront aussi évoluer ce qu'on attend de l'outil.

## Options étudiées
| Option | Avantages | Inconvénients |
|---|---|---|
| Cycle en V | Cadre clair, documentation complète en amont, tests prévus dès la conception | Besoins figés au départ ; on découvre les erreurs tard, à la recette ; peu adapté à un besoin qui va bouger |
| Agile (Scrum allégé) | Livraisons fréquentes testées par Pierre-Yves ; priorités réajustées par Christelle à chaque sprint ; on s'arrête sur une version utile même si tout n'est pas fait | Demande de la rigueur dans le suivi (backlog, comptes rendus) ; documentation à tenir au fil de l'eau |

## Décision
Travailler en **agile**, inspiré de Scrum, avec des **sprints de 2 semaines**.

## Justification
- Le cahier des besoins décrit déjà une démarche itérative (essayer, faire tester, noter les
  retours, arbitrer).
- L'échéance de mars 2027 impose d'avoir vite quelque chose d'utilisable, même partiel.
- Le cycle en V supposerait des spécifications détaillées stables dès le départ, ce qui n'est
  pas le cas.

## Conséquences
- Le fonctionnement est décrit dans [`methode.md`](../methode.md).
- Le backlog est suivi dans **GitHub Projects**, une issue par fonctionnalité ; `backlog.md`
  en garde la vue d'ensemble.
- Le dossier de reprise est mis à jour à la fin de chaque sprint.
