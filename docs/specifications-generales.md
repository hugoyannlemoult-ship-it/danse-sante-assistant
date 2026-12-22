# Spécifications générales

> Source : *Danse Santé — Expression de besoin, Projet 2027*. Version initiale du 18/12/2026.

## 1. Objectif

Concevoir un assistant qui permet de préparer **en une séance** les publications d'un mois
sur Facebook, Instagram et YouTube, pour faire connaître trois nouvelles activités dès
**mars 2027** tout en continuant à promouvoir les cours à l'année.

## 2. Acteurs

| Rôle | Personne | Responsabilités |
|---|---|---|
| MOA | Christelle | Fixe les priorités, valide chaque contenu et les résultats |
| AMOA | Pierre-Yves | Gère les réseaux aujourd'hui, interlocuteur quotidien, testeur |
| Réalisation | Hugo | Conçoit, développe et documente l'assistant |

## 3. Activités et publics

| Activité | Public | Objectif de communication |
|---|---|---|
| Danse Loisir | Adultes débutants ou intermédiaires, élèves actuels | Faire rejoindre les cours à l'année, fidéliser |
| Danse Bien-être | Adultes et seniors actifs | Montrer qu'on peut reprendre en douceur, à son rythme |
| Danse Santé | Personnes vivant avec une maladie chronique | Expliquer le déroulement des séances et les modalités d'accès |
| Danse Assise | Équipes des EHPAD et résidences autonomie | Présenter l'atelier sur chaise, susciter des demandes d'intervention |

Message, action et indicateur par activité, validés par Hugo le 18/12/2026
([décision 0006](decisions/0006-cadrage-confie-a-hugo.md) ; détail et hypothèses dans
[cadrage/01-cibles-par-activite.md](cadrage/01-cibles-par-activite.md)) :

| Activité | Message clé | Action souhaitée | Indicateur de réussite |
|---|---|---|---|
| Danse Loisir | Commencer à tout âge, progresser toute l'année dans une ambiance bienveillante | Contacter Christelle pour s'inscrire / se réinscrire | Demandes de renseignements par mois, taux de réinscription |
| Danse Bien-être | Reprendre en douceur, à son rythme | Contacter Christelle | Messages ou appels reçus par mois |
| Danse Santé | Comment se déroule une séance et comment y accéder (informatif, sans promesse de guérison) | Consulter la page dédiée, contacter Christelle | Clics vers la page, premiers contacts par mois |
| Danse Assise | Un atelier sur chaise clé en main pour l'équipe d'animation | Demander une intervention | Demandes d'intervention par mois |

Règles de contenu qui en découlent : pas de cours d'essai gratuit annoncé, pas de prix tant que
les tarifs ne sont pas fixés, pas de certificat médical présenté comme obligatoire.

## 4. Fonctions attendues

### F1 — Planifier
- Christelle choisit les priorités du mois.
- L'assistant propose un calendrier : pour chaque sujet, **un public, un objectif, une date, un réseau**.

### F2 — Créer
- L'assistant prépare les **textes** adaptés à chaque réseau (longueur, ton, hashtags, formats).
- L'assistant prépare les **visuels** : images et vidéos courtes (montage de séquences
  existantes ou génération), aux formats de chaque réseau.
- L'assistant **signale les photos ou séquences manquantes**.

### F3 — Diffuser
- Christelle peut **modifier, reporter ou refuser** chaque proposition.
- Les contenus validés sont **publiés automatiquement** ; les échecs sont signalés.

### F4 — Évaluer
- Bilan des réactions, prises de contact et inscriptions (lorsqu'elles sont connues),
  pour préparer le mois suivant.

## 5. Règles métier impératives

- **R1** — Aucun contenu n'est diffusé sans l'accord explicite de Christelle.
- **R2** — Toute modification après validation est soumise à nouveau à Christelle.
- **R3** — Avant diffusion, Christelle vérifie les informations, les **autorisations d'image**
  et les **droits musicaux** ; l'assistant doit rendre cette vérification facile.

## 6. Contraintes

- **C1 — Budget de fonctionnement : 0 €.** Aucun abonnement ni service payant
  supplémentaire. Exception : 50 € au total pour la publicité estivale, avec l'accord de Christelle.
- **C2 — Hébergement** : l'interface est hébergée sur le Raspberry Pi disponible.
- **C3 — Indépendance** : l'outil reste indépendant de l'application de gestion des cours.
- **C4 — Maîtrise du code** : Hugo doit pouvoir expliquer et modifier tout le code produit.
- **C5 — Traçabilité** : versions du code et dossier de reprise tenus à jour dans GitHub.

## 7. Hors périmètre de la première version

- La **prospection** (gardée dans le backlog, à la demande du cahier des besoins).
- Toute intégration avec l'application de gestion des cours.

## 8. Données disponibles

- Images et vidéos **rares et de qualité variable** : l'assistant doit composer avec peu de
  matière et indiquer clairement ce qu'il faudrait filmer ou photographier.

## Historique des modifications

| Date | Modification | Par |
|---|---|---|
| 18/12/2026 | Création à partir de l'expression de besoin | Hugo |
| 18/12/2026 | Section 3 : message, action et indicateur validés par activité | Hugo |
