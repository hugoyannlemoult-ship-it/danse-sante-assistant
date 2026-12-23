// La charte de Danse Santé, commune aux styles retenus : ce qui ne change jamais d'une pub à l'autre.
// - couleurs : celles du logo, du bleu au rouge en passant par le violet, et une lumière chaude ;
// - une seule police, arrondie comme le lettrage du logo ;
// - l'accroche, le message et l'écran de fin toujours à la même place ;
// - le logo et la signature sonore (musique.py) arrivent ensemble.
// Le reste (technique, danseurs, pas, placements, décor, musique) varie : voir variante.js.
import { police } from './commun.js';

export const LOGO = { bleu: '#3e49d3', rouge: '#ee2730' };
export const LUMIERE = '#fff3d6'; // textes, lune, lanternes : la lumière chaude des quatre styles

export const chargerPolice = () => police('Quicksand', 'Quicksand.ttf');
// À passer à ecrire() ; un style n'y ajoute que son effet de lumière (`ligne`).
export const TEXTES = {
  titre: s => `700 ${s}px Quicksand`, petit: s => `700 ${s}px Quicksand`, couleur: LUMIERE,
  y: 300, largeur: 900, max: [138, 104, 140], petite: 62,
};
