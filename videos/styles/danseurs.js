// Les danseurs, communs à tous les styles : des corps 3D qui rejouent les gestes de vrais danseurs
// (voir danseurs/README.md), dessinés en silhouette pleine (dessiner) ou en contour (contours).
// Unités : mètres, y vers le haut, origine au sol sous le danseur.
import { silhouette, squelette, chaise, robeAssise, LES_CORPS, MOUVEMENTS } from './danseurs/corps3d.js';

// Les personnages parmi lesquels une variante distribue les rôles de TROUPE. Les styles les montrent
// en silhouette : ils se distinguent par la tenue, la coiffure et la carrure.
export const PERSONNAGES = {
  claire: { corps: 'claire', tenue: 'robe', coiffure: 'chignon' },
  marc: { corps: 'marc', tenue: 'pantalon', coiffure: 'court' },
  odile: { corps: 'odile', tenue: 'robe', coiffure: 'carre' },
  ines: { corps: 'ines', tenue: 'robe', coiffure: 'long' },
  nadia: { corps: 'nadia', tenue: 'robe', coiffure: 'afro' },
  mei: { corps: 'mei', tenue: 'pantalon', coiffure: 'chignon' },
  paul: { corps: 'paul', tenue: 'pantalon', coiffure: 'chapeau' },
};
// Les rôles que placent les films. `rang` donne à chacun ses propres pas.
export const TROUPE = Object.fromEntries(['claire', 'marc', 'odile', 'nadia', 'paul', 'mei', 'ines']
  .map((nom, rang) => [nom, { ...PERSONNAGES[nom], rang, assis: nom === 'odile' }]));
// Un rôle de plus : deux partenaires qui dansent ensemble.
TROUPE.couple = { couple: true, rang: 0 };

// --- Quels pas ? ----------------------------------------------------------------------------
const nomsDe = debut => Object.keys(MOUVEMENTS).filter(n => n.startsWith(debut));
const SALSA = nomsDe('salsa'), TWIST = nomsDe('twist'), GESTES = nomsDe('geste');
const COUPLES = nomsDe('couple').filter(n => n.endsWith('m')).map(n => n.slice(0, -1));
// Chaque mouvement a ses meilleurs points de départ, choisis par mouvements.py : assez tôt pour que
// le film (13,5 s) finisse avant lui.
const depart = (nom, hasard) => { const d = MOUVEMENTS[nom].departs; return d[Math.floor(hasard * d.length)]; };
const PAS = {
  salsa: (rang, h) => { const m = SALSA[(rang * 3 + Math.floor(h(1) * SALSA.length)) % SALSA.length]; return { mouvement: m, depart: depart(m, h(rang + 2)) }; },
  // Comme en cours : tout le monde fait le même pas, avec le petit décalage de vraies personnes.
  ensemble: (rang, h) => { const m = SALSA[Math.floor(h(1) * SALSA.length)]; return { mouvement: m, depart: depart(m, h(2)) + 0.12 * ((rang * 0.618) % 1) }; },
  twist: (rang, h) => { const m = TWIST[(rang + Math.floor(h(1) * 2)) % TWIST.length]; return { mouvement: m, depart: depart(m, h(rang + 2)) }; },
  gestes: (rang, h) => { const m = GESTES[(rang + Math.floor(h(1) * GESTES.length)) % GESTES.length]; return { mouvement: m, depart: depart(m, h(rang + 2)) }; },
};
let pas = 'salsa', graine = 0;
// À appeler avant le premier dessin. La même graine redonne exactement la même danse.
export function choisirPas(nom, g = 0) { pas = nom in PAS ? nom : 'salsa'; graine = Math.abs(g | 0) % 9973; danses.clear(); }

const danses = new Map(); // rôle -> [{ corps, danse }]
function distribution(nom) {
  const role = TROUPE[nom], cle = [nom, role.corps, role.assis].join();
  if (danses.has(cle)) return danses.get(cle);
  const h = i => Math.abs(Math.sin((graine + 1) * (i + 1) * 12.9898) * 43758.5453) % 1, base = { vitesse: 1, tour: 0 };
  let qui;
  if (role.couple) {
    const m = COUPLES[Math.floor(h(1) * COUPLES.length)], d = { ...base, depart: depart(m + 'm', h(2)) };
    const lui = ['marc', 'paul'][Math.floor(h(3) * 2)], elle = ['claire', 'ines', 'nadia'][Math.floor(h(4) * 3)];
    qui = [{ corps: LES_CORPS[lui], danse: { ...d, mouvement: m + 'm', partenaire: m + 'f' } }, { corps: LES_CORPS[elle], danse: { ...d, mouvement: m + 'f', partenaire: m + 'm' } }];
  } else {
    // Assis, on voit surtout les bras : de grands gestes, de trois quarts.
    const danse = { ...base, ...(role.assis ? PAS.gestes : PAS[pas])(role.rang, h), assis: !!role.assis };
    if (role.assis) danse.tour = role.rang % 2 ? -0.6 : 0.6;
    qui = [{ corps: LES_CORPS[role.corps ?? nom], danse }];
  }
  danses.set(cle, qui); return qui;
}

// --- Dessin ---------------------------------------------------------------------------------
// Les films dessinent souvent deux fois la même image (reflet, liseré) : on garde les dernières.
const recentes = new Map();
function formes(nom, t) {
  const cle = nom + TROUPE[nom].corps + TROUPE[nom].assis + pas + graine + t.toFixed(4);
  let f = recentes.get(cle);
  if (!f) {
    f = distribution(nom).map(({ corps, danse }, danseur) => ({ corps, danse, danseur, S: squelette(corps, danse, t), boucles: [...silhouette(corps, danse, t), ...(danse.assis && corps.tenue === 'robe' ? robeAssise(corps, danse, t) : [])] }));
    // Un couple : le partenaire du fond d'abord, découpé autour de celui de devant (voir `autour`).
    if (f.length > 1) { f.sort((a, b) => a.S.P[0][2] - b.S.P[0][2]); f[0].devant = f[1].boucles; }
    if (recentes.size > 40) recentes.delete(recentes.keys().next().value);
    recentes.set(cle, f);
  }
  return f;
}
function tracerBoucles(ctx, boucles) {
  ctx.beginPath();
  for (const b of boucles) { ctx.moveTo(b[0], b[1]); for (let i = 2; i < b.length; i += 2) ctx.lineTo(b[i], b[i + 1]); ctx.closePath(); }
}
// peindre(partie) remplit le chemin courant. Parties : 'chaise', puis 'corps' (une fois par danseur).
export function dessiner(ctx, nom, t, peindre) {
  for (const { corps, danse, boucles, devant } of formes(nom, t)) {
    if (devant) { ctx.save(); tracerBoucles(ctx, autour(devant)); ctx.clip(); }
    if (danse.assis) for (const planche of chaise(corps, danse.tour)) { tracerBoucles(ctx, [planche]); peindre('chaise'); }
    tracerBoucles(ctx, boucles); peindre('corps');
    if (devant) ctx.restore();
  }
}

// Un filet vide sépare les deux partenaires : sans lui, deux silhouettes qui se croisent n'en font qu'une.
const FILET = 0.024;
const decoupes = new WeakMap();
function autour(devant) {
  if (!decoupes.has(devant)) {
    const bord = releverBord(devant, c => { c.fill(); c.lineWidth = 2 * FILET; c.lineJoin = 'round'; c.stroke(); });
    decoupes.set(devant, [[-9, -9, -9, 9, 9, 9, 9, -9], ...bord.map(c => c.flat())]); // tout, sauf cette zone
  }
  return decoupes.get(devant);
}

// Contours fermés, du plus long au plus court : chaque danseur, puis les vides entre bras et buste.
const FINESSE = 200, MARGE = 12; // pixels par mètre du calque où l'on suit le bord ; marge en pixels
let calque;
function releverBord(boucles, peindre) {
  let x0 = 9, x1 = -9, y0 = 9, y1 = -9;
  for (const b of boucles) for (let i = 0; i < b.length; i += 2) { x0 = Math.min(x0, b[i]); x1 = Math.max(x1, b[i]); y0 = Math.min(y0, b[i + 1]); y1 = Math.max(y1, b[i + 1]); }
  const l = Math.ceil((x1 - x0) * FINESSE) + 2 * MARGE, h = Math.ceil((y1 - y0) * FINESSE) + 2 * MARGE;
  calque ??= new OffscreenCanvas(l, h).getContext('2d', { willReadFrequently: true });
  calque.canvas.width = l; calque.canvas.height = h;
  calque.setTransform(FINESSE, 0, 0, FINESSE, MARGE - x0 * FINESSE, MARGE - y0 * FINESSE);
  tracerBoucles(calque, boucles); peindre(calque);
  return suivreBord(calque.getImageData(0, 0, l, h).data, l, h).filter(c => c.length > 40)
    .map(c => adoucir(c.map(([a, b]) => [(a + 0.5 - MARGE) / FINESSE + x0, (b + 0.5 - MARGE) / FINESSE + y0])));
}
const dernieres = new Map();
export function contours(nom, t) {
  const cle = nom + TROUPE[nom].corps + TROUPE[nom].assis + pas + graine + t.toFixed(4);
  if (dernieres.has(cle)) return dernieres.get(cle);
  const listes = formes(nom, t).flatMap(({ corps, danse, danseur, S, boucles, devant }) => {
    const planches = danse.assis ? chaise(corps, danse.tour) : [];
    // Le contour commence au sommet de la tête : les points restent à peu près à leur place d'une image à l'autre.
    const tete = [S.P[6][0], S.P[6][1] + 0.2];
    return releverBord([...boucles, ...planches], c => {
      c.fill();
      if (devant) { c.globalCompositeOperation = 'destination-out'; tracerBoucles(c, devant); c.lineWidth = 2 * FILET; c.lineJoin = 'round'; c.fill(); c.stroke(); }
    }).map(c => Object.assign(partirDe(c, tete), { danseur })); // 0, ou 1 pour le second partenaire d'un couple
  }).sort((a, b) => b.length - a.length);
  if (dernieres.size > 40) dernieres.delete(dernieres.keys().next().value);
  dernieres.set(cle, listes); return listes;
}
// Bord d'une forme pleine, au milieu de son dégradé d'opacité (« marching squares »).
function suivreBord(px, l, h) {
  const a = (x, y) => px[(y * l + x) * 4 + 3], suite = new Map(), lieu = new Map();
  const passe = (x, y, vertical) => { // point du bord sur une arête de la grille
    const cle = (y * l + x) * 2 + (vertical ? 1 : 0);
    if (!lieu.has(cle)) { const p = a(x, y), q = vertical ? a(x, y + 1) : a(x + 1, y), u = (127.5 - p) / (q - p); lieu.set(cle, vertical ? [x, y + u] : [x + u, y]); }
    return cle;
  };
  for (let y = 0; y + 1 < h; y++) for (let x = 0; x + 1 < l; x++) {
    const c = (a(x, y) > 127 ? 1 : 0) | (a(x + 1, y) > 127 ? 2 : 0) | (a(x + 1, y + 1) > 127 ? 4 : 0) | (a(x, y + 1) > 127 ? 8 : 0);
    if (c === 0 || c === 15) continue;
    const H = () => passe(x, y, false), D = () => passe(x + 1, y, true), B = () => passe(x, y + 1, false), G = () => passe(x, y, true);
    const rel = (p, q) => suite.set(p, q);
    // Intérieur toujours du même côté.
    switch (c) {
      case 1: rel(H(), G()); break; case 2: rel(D(), H()); break; case 3: rel(D(), G()); break; case 4: rel(B(), D()); break;
      case 5: rel(H(), G()); rel(B(), D()); break; case 6: rel(B(), H()); break; case 7: rel(B(), G()); break; case 8: rel(G(), B()); break;
      case 9: rel(H(), B()); break; case 10: rel(D(), H()); rel(G(), B()); break; case 11: rel(D(), B()); break; case 12: rel(G(), D()); break;
      case 13: rel(H(), D()); break; case 14: rel(G(), H()); break;
    }
  }
  const sortie = [];
  for (const debut of [...suite.keys()]) { const p = []; let k = debut; while (suite.has(k)) { p.push(lieu.get(k)); const s = suite.get(k); suite.delete(k); k = s; } if (p.length) sortie.push(p); }
  return sortie;
}
function adoucir(c) {
  const n = c.length, poids = [0.06, 0.24, 0.4, 0.24, 0.06];
  for (let r = 0; r < 4; r++) c = c.map((_, i) => { let x = 0, y = 0; for (let k = -2; k <= 2; k++) { const p = c[(i + k + n) % n]; x += p[0] * poids[k + 2]; y += p[1] * poids[k + 2]; } return [x, y]; });
  return c;
}
function partirDe(c, p) {
  let m = 0, d = 1e9; c.forEach(([x, y], i) => { const e = (x - p[0]) ** 2 + (y - p[1]) ** 2; if (e < d) { d = e; m = i; } });
  return [...c.slice(m), ...c.slice(0, m + 1)]; // fermé : le dernier point est le premier
}
