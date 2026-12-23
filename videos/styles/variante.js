// Fait varier une pub à l'intérieur d'un même style : couleurs, danseurs, pas, placements, décor.
//
// `appliquer(variante)` doit être appelé AVANT d'importer le film : les films lisent la teinte et
// les placements au chargement. Sans variante, le style garde son aspect par défaut.
// Variante : { teinte, vedette, pas, scene, assis, miroir, graine }, choisie par
// assistant/variantes.py parmi les possibilités de variantes.json.
import { semer } from './moteurs/lib-decoupe.js';
import { TROUPE, PERSONNAGES, choisirPas } from './danseurs.js';
import { SOLO, TRIO, DIAGONALE, retourner } from './base2d.js';

// --- Couleurs ------------------------------------------------------------------------------
// On tourne la teinte dans l'espace OKLCH, qui garde la clarté perçue : un texte lisible sur
// son fond le reste, quelle que soit la couleur choisie. Les angles vont du bleu au rouge du logo.
const ANGLES = { bleu: 268, violet: 305, prune: 340, rouge: 22 };
let rotation = 0, actif = false;
export let teinteChoisie = '';

const lineaire = v => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
const ecran = v => (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055);
function versOklch([r, g, b]) {
  [r, g, b] = [r, g, b].map(v => lineaire(v / 255));
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  const A = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, B = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s;
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, Math.hypot(A, B), Math.atan2(B, A)];
}
function depuisOklch([L, C, h]) {
  const A = C * Math.cos(h), B = C * Math.sin(h);
  const l = (L + 0.3963377774 * A + 0.2158037573 * B) ** 3, m = (L - 0.1055613458 * A - 0.0638541728 * B) ** 3, s = (L - 0.0894841775 * A - 1.291485548 * B) ** 3;
  return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s];
}
function teinterRVB(rvb) {
  let [L, C, h] = versOklch(rvb);
  // Les lumières (lune, lanternes, textes) restent dorées dans toutes les pubs.
  const degres = (h * 180 / Math.PI + 360) % 360;
  if (C > 0.015 && degres > 48 && degres < 115) return rvb;
  h += rotation;
  for (let i = 0; i < 24; i++) { // couleur impossible à afficher : on réduit la saturation, jamais la clarté
    const c = depuisOklch([L, C, h]);
    if (c.every(v => v > -0.002 && v < 1.002)) return c.map(v => Math.round(255 * ecran(Math.min(1, Math.max(0, v)))));
    C *= 0.92;
  }
  return rvb;
}
const memoire = new Map();
function teinter(couleur) {
  if (memoire.has(couleur)) return memoire.get(couleur);
  let sortie = couleur, m;
  if ((m = /^#([0-9a-f]{3,8})$/i.exec(couleur))) {
    const x = m[1].length < 6 ? [...m[1]].map(c => c + c).join('') : m[1];
    sortie = '#' + teinterRVB([0, 2, 4].map(i => parseInt(x.slice(i, i + 2), 16))).map(v => v.toString(16).padStart(2, '0')).join('') + x.slice(6);
  } else if ((m = /^rgba?\(([^)]+)\)$/.exec(couleur))) {
    const [r, g, b, a = 1] = m[1].split(',').map(Number);
    sortie = `rgba(${teinterRVB([r, g, b]).join(',')},${a})`;
  }
  if (memoire.size < 4096) memoire.set(couleur, sortie);
  return sortie;
}
// Pour ce qui garde ses propres couleurs : logo, lucioles, tubes de néon.
export function sansTeinte(dessin) { const avant = actif; actif = false; try { return dessin(); } finally { actif = avant; } }

// À appeler par un film dont les couleurs doivent suivre la variante ; `dominante` est l'angle de
// sa couleur principale telle qu'elle est écrite dans le code. Toutes les couleurs passent par ces
// propriétés du canevas : les intercepter évite de recopier chaque film en quatre palettes.
export function suivreTeinte(dominante) {
  if (!(teinteChoisie in ANGLES)) return;
  rotation = (ANGLES[teinteChoisie] - dominante) * Math.PI / 180; actif = true;
  const P = CanvasRenderingContext2D.prototype;
  for (const nom of ['fillStyle', 'strokeStyle', 'shadowColor']) {
    const d = Object.getOwnPropertyDescriptor(P, nom);
    Object.defineProperty(P, nom, { ...d, set(v) { d.set.call(this, actif && typeof v === 'string' ? teinter(v) : v); } });
  }
  const ajouter = CanvasGradient.prototype.addColorStop;
  CanvasGradient.prototype.addColorStop = function (o, c) { ajouter.call(this, o, actif ? teinter(c) : c); };
}

// --- Danseurs et placements ----------------------------------------------------------------
const QUATUOR = [['nadia', 175, 1570, 238], ['claire', 420, 1625, 238], ['marc', 660, 1625, 238], ['paul', 905, 1570, 238]];
const QUINTETTE = [['nadia', 350, 1440, 215], ['paul', 730, 1440, 215], ['claire', 205, 1600, 255], ['marc', 875, 1600, 255], ['odile', 540, 1655, 285]];
const ZIGZAG = [['marc', 775, 1090, 285], ['claire', 300, 1370, 285], ['odile', 760, 1700, 300]];
const SCENES = {
  soliste: {},
  duo: { solo: [['claire', 318, 1590, 405], ['marc', 748, 1610, 405]], trio: QUATUOR },
  vedette: { solo: [['marc', 200, 1480, 255], ['nadia', 880, 1480, 255], ['claire', 540, 1610, 455]], trio: QUINTETTE, diagonale: ZIGZAG },
  groupe: { solo: [['nadia', 232, 1560, 300], ['marc', 848, 1560, 300], ['claire', 540, 1625, 340]], trio: [['claire', 330, 1615, 330], ['marc', 750, 1615, 330]], diagonale: ZIGZAG },
};
const remplacer = (tableau, contenu) => contenu && tableau.splice(0, tableau.length, ...contenu);

export function appliquer(v) {
  semer(v.graine | 0); teinteChoisie = v.teinte;
  // La vedette prend le premier rôle ; la graine distribue les autres personnages.
  const hasard = i => Math.abs(Math.sin((v.graine % 9973) * (i + 1) * 12.9898) * 43758.5453) % 1;
  const vedette = v.vedette in PERSONNAGES ? v.vedette : 'claire';
  const autres = Object.keys(PERSONNAGES).filter(n => n !== vedette).map((n, i) => [hasard(i), n]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
  ['claire', 'marc', 'odile', 'nadia', 'paul'].forEach((role, i) => {
    Object.assign(TROUPE[role], PERSONNAGES[i ? autres[i - 1] : vedette], { assis: v.assis === 'tous' || (v.assis === 'un' && role === 'odile') });
  });
  choisirPas(v.pas);
  const s = SCENES[v.scene] ?? {};
  remplacer(SOLO, s.solo); remplacer(TRIO, s.trio); remplacer(DIAGONALE, s.diagonale);
  retourner.actif = !!v.miroir;
}
