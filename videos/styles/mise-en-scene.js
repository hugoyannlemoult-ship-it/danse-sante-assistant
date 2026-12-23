// La mise en scène : ce que raconte une pub, quel que soit son style. Un récit est une suite de
// plans ; chaque plan place les danseurs dans l'espace et déplace la caméra. Les films dessinent
// ensuite les danseurs à l'écran, chacun avec sa technique.
//
// Espace : x en mètres (0 = milieu), z = profondeur en mètres (0 = premier plan, positif = au fond).
// Caméra : { x, zoom, sol } : mètre visé, pixels par mètre au premier plan, hauteur des pieds à l'écran.
// L'accroche et le message ont une durée propre à chaque récit ; l'écran de fin est toujours à 9 s.
import { lerp, ss, eio, eo, clamp, TAU } from './moteurs/lib-decoupe.js';
import { L, H, COUPES, DUREE } from './commun.js';

const OEIL = 0.5; // hauteur de l'horizon en mètres : assez basse pour que les danseurs se détachent
const RECUL = 6;  // plus c'est grand, moins la profondeur rapetisse
const reglage = { recit: 'rejoindre', assis: false, final: 0 };

// --- Outils des récits ------------------------------------------------------------------------
const cam = (x, zoom, sol) => ({ x, zoom, sol });
const glisse = (a, b, u, d) => { const e = ss(u / d); return cam(lerp(a.x, b.x, e), lerp(a.zoom, b.zoom, e), lerp(a.sol, b.sol, e)); };
// Quelqu'un arrive ou se déplace en dansant. Assis, il est déjà à sa place : on ne fait pas glisser une chaise.
const va = (de, a, u, depart, duree) => (reglage.assis ? a : lerp(de, a, eio((u - depart) / duree)));
// Deux partenaires qui dansent vraiment ensemble (rôle « couple ») ; assis, deux personnes côte à côte.
const duo = (x = 0, z = 0) => (reglage.assis ? [['claire', x - 0.5, z], ['marc', x + 0.5, z]] : [['couple', x, z]]);
const EN_PIED = cam(0, 500, 1660), BUSTE = cam(0, 830, 2260), LARGE = cam(0, 330, 1650);

// Écran de fin : tout le monde se retrouve, sous le logo. La formation change d'une pub à l'autre.
const FORMATIONS = [
  [['odile', 0, -0.4], ['claire', -0.95, 0.3], ['marc', 0.95, 0.3], ['nadia', -1.75, 1.3], ['paul', 1.75, 1.3]], // en V
  [['claire', -1.35, 0.1], ['marc', -0.55, 0.1], ['odile', 0.4, 0], ['nadia', 1.35, 0.1]],                         // côte à côte
  [['claire', -1, 0.1], ['odile', 0, 0], ['marc', 1, 0.1]],                                                        // en trio
];
const EN_COUPLE = [['couple', 0, 0.2], ['odile', -1.35, -0.2], ['paul', 1.4, 0.3]];
const COTE = { claire: 1, marc: -1, nadia: 1, odile: 0, paul: -1, mei: 1, ines: 0 };
// deja : ceux qui étaient à l'image juste avant ; les autres les rejoignent.
const fin = (deja, depart = LARGE) => ({
  duree: DUREE - COUPES.fin,
  camera: u => glisse(depart, cam(0, reglage.final === 2 ? 345 : 305, 1665), u, 3),
  qui: u => (deja.includes('couple') && !reglage.assis ? EN_COUPLE : FORMATIONS[reglage.final]).map(([nom, x, z], i) => (deja.includes(nom) || !COTE[nom]
    ? [nom, x, z] : [nom, va(x + COTE[nom] * (1.6 + 0.5 * i), x, u, 0.1 * i, 1.6), z])),
});

// --- Les récits ---------------------------------------------------------------------------------
const RECITS = {
  // Deux personnes s'approchent l'une de l'autre, puis dansent à deux.
  rencontre: [
    { duree: 1.5, camera: u => glisse(cam(0, 370, 1645), cam(0, 430, 1660), u, 1.5),
      qui: u => [['claire', va(-1.25, -0.6, u, -0.4, 2), 0], ['marc', va(1.25, 0.6, u, -0.4, 2), 0]] },
    { duree: 3, camera: u => glisse(cam(0.1, 470, 1670), cam(-0.05, 520, 1690), u, 3), qui: () => duo() },
    { duree: 2.25, camera: u => glisse(cam(-0.25, 760, 2150), cam(0.2, 780, 2170), u, 2.25), qui: () => duo() },
    { duree: 2.25, camera: u => glisse(cam(0.1, 430, 1660), cam(0, 370, 1650), u, 2.25), qui: () => duo() },
    fin(['couple'], cam(0, 370, 1650)),
  ],
  // Une personne danse seule ; à chaque mesure, quelqu'un la rejoint et la caméra recule.
  rejoindre: [
    { duree: 3.75, camera: u => glisse(EN_PIED, cam(0, 430, 1660), u, 3.75),
      qui: u => [['claire', 0, 0], ['marc', va(-2.3, -0.92, u, 1.5, 1.5), 0.5]] },
    { duree: 5.25, camera: u => glisse(cam(0, 430, 1660), cam(0, 315, 1650), u, 4.6),
      qui: u => [['claire', 0, 0], ['marc', -0.92, 0.5], ['nadia', va(2.3, 0.92, u, 0, 1.4), 0.5], ['paul', va(-3, -1.5, u, 1.3, 1.5), 1.8], ['mei', va(3, 1.5, u, 2.3, 1.5), 1.8]] },
    fin(['claire', 'marc', 'nadia', 'paul', 'mei'], cam(0, 315, 1650)),
  ],
  // Des portraits en gros plan, coupés sur la musique, puis tout le monde ensemble.
  portraits: [
    { duree: 1.5, camera: u => glisse(cam(0.06, 860, 2320), cam(-0.04, 890, 2370), u, 1.5), qui: () => [['claire', 0, 0]] },
    { duree: 1.5, camera: u => glisse(cam(-0.1, 830, 2260), cam(0.06, 830, 2260), u, 1.5), qui: () => [['marc', 0, 0], ['ines', 0.95, 2.5]] },
    { duree: 1.5, camera: u => glisse(cam(0.05, 890, 2370), cam(-0.02, 850, 2300), u, 1.5), qui: () => [['nadia', 0, 0]] },
    { duree: 2.25, camera: u => glisse(cam(-0.2, 560, 1690), cam(0.1, 540, 1680), u, 2.25), qui: () => [['odile', -0.4, 0], ['paul', 0.55, 0.5]] },
    { duree: 2.25, camera: u => glisse(cam(0.15, 400, 1660), cam(0, 350, 1650), u, 2.25), qui: () => [['claire', -0.8, 0], ['nadia', 0, 0.8], ['marc', 0.8, 0]] },
    fin(['claire', 'marc', 'nadia', 'odile', 'paul', 'mei', 'ines'], cam(0, 280, 1650)),
  ],
  // La caméra longe une file de danseurs, dans un sens puis dans l'autre.
  travelling: [
    { duree: 4.5, camera: u => cam(lerp(-2.7, 0.5, u / 4.5), 520, 1680), qui: () => [['claire', -2.5, 0], ['marc', -1.4, 0.2], ['nadia', -0.3, 0], ['paul', 0.8, 0.2], ['mei', 1.9, 0]] },
    { duree: 4.5, camera: u => cam(lerp(2.4, -0.4, eo(u / 4.5) * 0.35 + u / 4.5 * 0.65), 420, 1660), qui: () => [['odile', 2.3, 0], ['mei', 1.2, 0.3], ['paul', 0.2, 0], ['marc', -0.8, 0.3]] },
    fin(['claire', 'marc', 'nadia', 'odile', 'paul', 'mei', 'ines'], cam(-0.7, 340, 1660)),
  ],
  // Une ronde, puis une ronde autour d'un couple ; la caméra y entre et en ressort.
  ronde: [
    { duree: 4.5, camera: u => glisse(cam(0, 350, 1590), cam(0, 420, 1640), u, 4.5), qui: (u, t) => ronde(['claire', 'nadia', 'paul', 'mei'], t, 1.2) },
    { duree: 4.5, camera: u => glisse(cam(0, 620, 1830), cam(0, 330, 1600), u, 4), qui: (u, t) => [...ronde(['odile', 'nadia', 'paul', 'mei'].filter(n => n !== 'odile' || reglage.assis), t, 1.5), ...duo(0, 2.4)] },
    fin(['claire', 'marc', 'nadia', 'odile', 'paul', 'mei', 'ines'], cam(0, 330, 1620)),
  ],
  // Deux danseurs échangent leurs places, puis deux lignes se croisent.
  croisements: [
    { duree: 4.5, camera: u => glisse(cam(0, 440, 1650), cam(0, 480, 1670), u, 4.5), qui: u => croiser(['claire', 'marc'], u, 0.62) },
    { duree: 4.5, camera: u => glisse(cam(0, 370, 1650), cam(0, 345, 1650), u, 4.5),
      qui: u => { const e = reglage.assis ? 0 : ss((u - 1.2) / 1.6); return [['claire', -0.95, 2.4 * e], ['marc', 0.95, 2.4 * e], ['nadia', -0.5, 2.4 * (1 - e)], ['paul', 0.5, 2.4 * (1 - e)]]; } },
    fin(['claire', 'marc', 'nadia', 'odile', 'paul']),
  ],
  // On ne voit d'abord que des bras qui se lèvent ; la caméra descend et découvre les danseurs.
  bras: [
    { duree: 5.25, camera: u => glisse(cam(-0.1, 760, 2620), cam(0, 440, 1660), u - 0.3, 4), qui: () => [['claire', 0, 0], ['marc', -1.05, 0.7], ['nadia', 1.05, 0.7]] },
    { duree: 1.875, camera: u => glisse(cam(-0.75, 760, 2130), cam(-0.55, 760, 2130), u, 1.875), qui: () => [['marc', -0.65, 0]] },
    { duree: 1.875, camera: u => glisse(cam(0.55, 760, 2130), cam(0.75, 760, 2130), u, 1.875), qui: () => [['nadia', 0.65, 0]] },
    fin(['claire', 'marc', 'nadia'], cam(0, 350, 1650)),
  ],
  // Des plans courts, coupés sur la musique : un couple, des visages, tout le groupe.
  eclats: [
    { duree: 1.5, camera: u => glisse(cam(0, 430, 1655), cam(0, 540, 1690), u, 1.5), qui: () => duo() },
    { duree: 1.5, camera: u => glisse(cam(0.1, 610, 1800), cam(0.35, 640, 1830), u, 1.5), qui: () => [['nadia', -0.25, 0], ['paul', 0.8, 0.4]] },
    { duree: 1.5, camera: u => glisse(cam(0, 350, 1640), cam(0, 420, 1655), u, 1.5), qui: () => [['claire', -0.95, 0], ['marc', 0.95, 0], ['mei', 0, 1.4]] },
    { duree: 2.25, camera: u => cam(lerp(-1.1, 1, u / 2.25), 560, 1700), qui: () => [['paul', -1.3, 0], ['ines', -0.2, 0.3], ['nadia', 0.9, 0], ['marc', 1.9, 0.3]] },
    { duree: 2.25, camera: u => glisse(cam(0, 520, 1690), cam(0, 330, 1645), u, 2), qui: () => [...duo(0, 0), ['nadia', -1.25, 1], ['mei', 1.25, 1]] },
    fin(['couple', 'nadia', 'mei'], cam(0, 330, 1645)),
  ],
  // Une petite silhouette au loin s'approche ; les autres apparaissent derrière elle.
  horizon: [
    { duree: 4.5, camera: u => glisse(cam(0, 520, 1600), cam(0, 500, 1670), u, 4), qui: u => [['claire', 0, reglage.assis ? 3 * (1 - ss(u / 4)) : 15 * (1 - ss((u + 0.5) / 4.4))]] },
    { duree: 4.5, camera: u => glisse(cam(0, 500, 1670), cam(0, 360, 1650), u, 4),
      qui: u => [['claire', 0, 0], ...[['marc', -0.8], ['nadia', 0.8], ['paul', -1.6], ['mei', 1.6]].map(([nom, x], i) => [nom, x, va(16, 0.9 + (i > 1 ? 1.1 : 0), u, 0.35 * i, 2.4)])] },
    fin(['claire', 'marc', 'nadia', 'paul', 'mei'], cam(0, 360, 1650)),
  ],
};
function ronde(noms, t, rayon) {
  const tour = reglage.assis ? 0.6 + 0.12 * Math.sin(t * 0.5) : t * 0.42;
  return noms.map((nom, i) => { const a = tour + i / noms.length * TAU; return [nom, rayon * Math.cos(a), rayon * 1.6 * (1 - Math.sin(a))]; });
}
function croiser([a, b], u, x) {
  if (reglage.assis) return [[a, -x, 0], [b, x, 0]];
  // Un échange de places par mesure : l'un passe devant, l'autre derrière.
  const e = ss((u - 0.9) / 1.1) - ss((u - 3.1) / 1.1), z = 1.1 * Math.sin(Math.PI * e);
  return [[a, lerp(-x, x, e), 0], [b, lerp(x, -x, e), z]];
}

// --- Pour les films -----------------------------------------------------------------------------
export function mettreEnScene({ scene, assis, graine = 0 }) {
  if (scene in RECITS) reglage.recit = scene;
  reglage.assis = assis === 'tous'; reglage.final = graine % FORMATIONS.length;
  regler();
}
let debuts;
function regler() {
  let s = 0; debuts = RECITS[reglage.recit].map(p => { const d = s; s += p.duree; return d; });
  // L'accroche dure jusqu'à la première coupe à 3,75 s ou plus : le temps de la lire.
  COUPES.message = debuts.find(d => d >= 3.75);
}
regler();

// Tout ce qu'il faut pour dessiner l'instant t : numéro du plan, temps écoulé et durée, caméra,
// danseurs à l'écran [nom, x, pieds, pixels par mètre], du plus loin au plus proche.
export function scene(t, dy = 0, i = debuts.findLastIndex(d => t >= d)) {
  const p = RECITS[reglage.recit][i], u = Math.max(0, t - debuts[i]), c = p.camera(u);
  let qui = p.qui(u, t);
  if (reglage.assis) { // têtes plus basses, chaises plus larges : on descend les gros plans et on espace
    c.sol -= 0.35 * c.zoom * clamp((c.sol - 1750) / 300);
    qui = qui.filter(([nom], _, tous) => tous.length < 4 || reglage.recit === 'travelling' || !['paul', 'mei'].includes(nom)).map(([nom, x, z]) => [nom, x * 1.12, z]);
  }
  c.sol += dy; c.horizon = c.sol - OEIL * c.zoom;
  const places = qui.sort((a, b) => b[2] - a[2]).map(([nom, x, z]) => {
    const r = 1 / Math.max(0.35, 1 + z / RECUL);
    return [nom, L / 2 + (x - c.x) * c.zoom * r, c.horizon + OEIL * c.zoom * r, c.zoom * r];
  });
  return { plan: i, u, duree: p.duree, camera: c, qui: places };
}
export const visible = ([, x, y, k]) => x > -0.7 * k && x < L + 0.7 * k && y - 2.2 * k < H;
// Pose une couche de décor à la profondeur z : la caméra la déplace et l'agrandit, de moins en moins
// au loin. Elle est prolongée en miroir des deux côtés, pour les travellings.
const PLUS_LARGE = 280; // zoom sous lequel une couche ne couvrirait plus l'image
export function poserCouche(ctx, image, c, z, x = 0, pivot = 1500) {
  const r = 1 / (1 + z / 3), s = Math.max(1, (c.zoom / PLUS_LARGE) ** (r * 0.8));
  ctx.save(); ctx.translate(L / 2 - c.x * LARGE.zoom * r * s, pivot + (c.sol - LARGE.sol) * r * 0.5); ctx.scale(s, s); ctx.translate(x - L / 2, -pivot);
  for (const [bord, sens] of [[0, -1], [0, 1], [2 * image.width, -1]]) { ctx.save(); ctx.translate(bord, 0); ctx.scale(sens, 1); ctx.drawImage(image, 0, 0); ctx.restore(); }
  ctx.restore();
}
