// Style « Un seul trait » (d'après One-line Drawing de Lemo-Opuscar) : le stylo ne quitte jamais la feuille.
import { makePaper, drawPaper, vignette } from '../moteurs/papier-trait.js';
import { clamp, lerp, eio, ss, vnoise } from '../moteurs/lib-decoupe.js';
import { L, H, TEMPS, COUPES, DUREE, police, toile, tailleQuiTient } from '../commun.js';
import { TROUPE, pose, contourDanseur } from '../danseurs.js';

const ENCRE = '#1d1a17', ROUGE = '#c2382f';
// Place de chaque danseur sur la feuille ; inverse = tracé de droite à gauche.
const PLACES = [
  { perso: TROUPE.claire, x: -0.72, y: 2.05 },
  { perso: TROUPE.marc, x: 0.72, y: 1.0 },
  { perso: TROUPE.odile, x: -0.62, y: 0.0, inverse: true },
];

// Courbe lisse (Catmull-Rom) échantillonnée tous les ~6 mm.
function lisser(pts) {
  const sortie = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[i], c = pts[i + 1], d = pts[Math.min(pts.length - 1, i + 2)];
    const n = 12;
    for (let j = 0; j < n; j++) {
      const u = j / n, u2 = u * u, u3 = u2 * u;
      sortie.push([0, 1].map(k => 0.5 * (2 * b[k] + (c[k] - a[k]) * u + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u2 + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * u3)));
    }
  }
  return sortie;
}
const coeur = (cx, cy, r) => Array.from({ length: 25 }, (_, i) => {
  const a = Math.PI + i / 24 * 2 * Math.PI;
  return [cx + r * Math.pow(Math.sin(a), 3), cy + r * (13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a)) / 16];
});

export async function creer(textes) {
  await Promise.all([police('Caveat', 'Caveat.ttf'), police('Sacramento', 'Sacramento.ttf', '400')]);
  const papier = makePaper(), ecran = toile(), ctx = ecran.getContext('2d');

  // Toute la ligne à l'instant t : elle continue de danser une fois dessinée.
  function ligne(t) {
    const morceaux = PLACES.map(({ perso, x, y, inverse }) => {
      const pts = contourDanseur(perso, pose(perso, t)).map(([a, b]) => [a + x, b + y]);
      return inverse ? pts.reverse() : pts;
    });
    const points = [[-2.4, 2.02], [-1.5, 2.07], ...morceaux[0],
      [-0.3, 1.98], [-0.2, 1.75], [-0.28, 1.4], [-0.12, 1.08], [0.2, 1.0], ...morceaux[1],
      [1.25, 1.0], [1.5, 0.86], [1.3, 0.7], [0.75, 0.72], [0.28, 0.5], [0.1, 0.06], ...morceaux[2]];
    const finDanseurs = points.length;
    points.push([-1.25, 0.0], [-1.45, -0.12], [-1.2, -0.24], [-0.2, -0.22], [0.5, -0.16], ...coeur(0.82, 0.24, 0.24), [1.2, -0.12], [1.7, -0.16], [2.6, -0.14]);
    const bornes = [0, 2 + morceaux[0].length, 2 + morceaux[0].length + 5 + morceaux[1].length, finDanseurs, points.length - 1];
    return { pts: lisser(points), bornes: bornes.map(b => b * 12), coeur: [(finDanseurs + 5) * 12, (finDanseurs + 29) * 12] };
  }
  // Où en est la pointe du stylo.
  function pointe(t, b) {
    if (t < COUPES.message) return lerp(b[1] * 0.5, b[1], ss(t / 2.4));
    if (t < COUPES.fin) return lerp(b[1], b[3], eio((t - COUPES.message + 0.3) / 3.6));
    return lerp(b[3], b[4], ss((t - COUPES.fin) / 1.8));
  }
  function encrer(pts, de, a, k, ecranDe, couleur) {
    const fin = Math.min(a, pts.length - 1), n = Math.floor(fin);
    if (n <= de) return;
    ctx.fillStyle = couleur;
    const g = [], d = [];
    for (let i = de; i <= n; i++) {
      const p = ecranDe(pts[i]), q = ecranDe(pts[Math.min(pts.length - 1, i + 1)]), o = ecranDe(pts[Math.max(0, i - 1)]);
      const dx = q[0] - o[0], dy = q[1] - o[1], l = Math.hypot(dx, dy) || 1;
      // Trait plus gras là où la main ralentit (points serrés), plus fin dans les élans.
      const e = Math.max(6.5, 0.0145 * k) * (0.72 + 0.5 * Math.exp(-l / (0.02 * k))) * (0.92 + 0.16 * vnoise(i / 5)) / 2;
      g.push([p[0] - dy / l * e, p[1] + dx / l * e]); d.push([p[0] + dy / l * e, p[1] - dx / l * e]);
    }
    ctx.beginPath(); for (const p of g) ctx.lineTo(...p); for (const p of d.reverse()) ctx.lineTo(...p); ctx.closePath(); ctx.fill('nonzero');
  }
  // Texte écrit de gauche à droite.
  function ecrire(texte, police, y, debut, t, duree, couleur = ENCRE) {
    const u = clamp((t - debut) / duree); if (u <= 0) return;
    ctx.save(); ctx.font = police; ctx.textAlign = 'center'; ctx.fillStyle = couleur;
    const l = ctx.measureText(texte).width + 120;
    ctx.beginPath(); ctx.rect(L / 2 - l / 2, y - 300, l * u, 480); ctx.clip();
    ctx.fillText(texte, L / 2, y); ctx.restore();
  }
  const CADRES = { un: [-0.72, 3.12, 500], tous: [0, 2.3, 298] };

  return function dessine(t) {
    const { pts, bornes, coeur: c } = ligne(t);
    const v = eio((t - COUPES.message + 0.4) / 1.8), [a, b] = [CADRES.un, CADRES.tous];
    const pousse = 1 + 0.03 * t / DUREE;
    const [cx, cy, k] = [lerp(a[0], b[0], v), lerp(a[1], b[1], v), lerp(a[2], b[2], v) * pousse];
    const ecranDe = ([x, y]) => [L / 2 + (x - cx) * k, H / 2 - (y - cy) * k];
    drawPaper(ctx, papier, { cx: cx * 300, cy: -cy * 300, k: k / 300, r: 0 }, L, H);
    const tete = pointe(t, bornes);
    encrer(pts, 0, Math.min(tete, c[0]), k, ecranDe, ENCRE);
    encrer(pts, c[0], Math.min(tete, c[1]), k, ecranDe, ROUGE);
    encrer(pts, c[1], tete, k, ecranDe, ENCRE);

    // L'ombre du stylo, tant qu'il écrit.
    const p = ecranDe(pts[Math.min(pts.length - 1, Math.floor(tete))]);
    if (p[0] < L + 100 && t < COUPES.fin + 1.8) {
      ctx.save(); ctx.filter = 'blur(14px)'; ctx.fillStyle = 'rgba(70,55,40,.2)';
      ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(p[0] + 150, p[1] + 235); ctx.lineTo(p[0] + 205, p[1] + 200); ctx.closePath(); ctx.fill(); ctx.restore();
    }
    vignette(ctx, L, H);

    const manuscrit = s => `600 ${s}px Caveat`;
    if (t < COUPES.message - 0.2) {
      const s = tailleQuiTient(ctx, textes.accroche, manuscrit, L - 160, 150);
      ctx.globalAlpha = clamp((COUPES.message - 0.2 - t) / 0.3);
      textes.accroche.forEach((l, i) => ecrire(l, manuscrit(s), 270 + i * s * 1.0, -0.6 + i * 0.7, t, 0.8));
    } else if (t < COUPES.fin) {
      const [premiere, ...suite] = textes.message, deux = [premiere, suite.join(' ')];
      const s = tailleQuiTient(ctx, deux, manuscrit, L - 150, 112);
      ctx.globalAlpha = clamp((COUPES.fin - t) / 0.3);
      deux.forEach((l, i) => ecrire(l, manuscrit(s), 235 + i * s * 1.05, COUPES.message + i * 0.7, t, 0.8));
    } else {
      const s = tailleQuiTient(ctx, [textes.activite], x => `${x}px Sacramento`, L - 200, 210);
      ecrire(textes.activite, `${s}px Sacramento`, 255, COUPES.fin, t, 0.9);
      ecrire(`${textes.contact} · ${textes.site}`, manuscrit(70), 370, COUPES.fin + 2 * TEMPS, t, 0.8);
    }
    ctx.globalAlpha = 1;
    return ecran;
  };
}
