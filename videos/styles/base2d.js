// Outils communs aux styles dessinés en 2D : textes, placements, danseurs, textures.
import { clamp, back, eo, mulberry, TAU } from './moteurs/lib-decoupe.js';
import { L, H, TEMPS, COUPES, toile, tailleQuiTient } from './commun.js';
import { dessiner, contours as contoursDe } from './danseurs.js';

// Plan en cours : n = 0 (accroche), 1 (message) ou 2 (fin) ; u = secondes depuis la coupe.
export function plan(t) {
  if (t < COUPES.message) return { n: 0, u: t };
  return t < COUPES.fin ? { n: 1, u: t - COUPES.message } : { n: 2, u: t - COUPES.fin };
}

// Retourne le dessin déjà posé sur un calque (gauche et droite échangées), avant d'écrire les textes.
let copie;
export function retourner(ctx) {
  if (!retourner.actif) return;
  const c = copie ??= toile(), x = effacer(c); x.drawImage(ctx.canvas, 0, 0);
  ctx.save(); ctx.setTransform(-1, 0, 0, 1, L, 0); ctx.globalAlpha = 1; ctx.filter = 'none'; ctx.shadowColor = 'transparent'; ctx.globalCompositeOperation = 'copy'; ctx.drawImage(c, 0, 0); ctx.restore();
}

// Trace un danseur. peindre(partie, regle, role) reçoit chaque morceau ('chaise', 'corps'), chemin déjà tracé.
export function danser(ctx, [nom, x, y, k], t, peindre) {
  ctx.save(); ctx.translate(x, y); ctx.scale(k, -k);
  dessiner(ctx, nom, t, partie => peindre(partie, 'nonzero', nom));
  ctx.restore();
}
export const uni = (ctx, couleur) => (partie, regle) => { ctx.fillStyle = couleur; ctx.fill(regle); };
// Contours en pixels : tous (danseurs, vides entre bras et buste), ou seulement le tour principal.
export const contours = ([nom, x, y, k], t) => contoursDe(nom, t).map(c => Object.assign(c.map(([a, b]) => [x + a * k, y - b * k]), { danseur: c.danseur }));
// Sans les petits vides entre bras et buste, qui se lisent mal quand seul le bord est dessiné.
const PETIT = 0.95; // mètres de tour
const tour = c => c.reduce((s, [a, b], i) => { const [x, y] = c[(i || c.length) - 1]; return s + Math.hypot(a - x, b - y); }, 0);
export const grandsContours = (place, t) => contours(place, t).filter((c, i) => !i || tour(c) > PETIT * place[3]);
export const contour = (place, t) => contours(place, t)[0];
export function tracer(ctx, pts, de = 0, a = pts.length) {
  ctx.beginPath();
  for (let i = Math.max(0, Math.floor(de)); i < Math.min(pts.length, a); i++) ctx.lineTo(pts[i][0], pts[i][1]);
}

// Façons d'animer les textes ; leur place, leur police et leur taille ne changent pas (charte).
export const animation = { mode: 'monte' };
// Écrit le texte du plan en cours. o : titre et petit (taille → police), couleur, et en option
// y, largeur, max et ligne(ctx, texte, x, y, taille, info) pour un tracé particulier.
export function ecrire(ctx, t, textes, o) {
  retourner(ctx);
  const { n, u } = plan(t), { largeur = 900, y = 300 } = o, interligne = 1.12, mode = animation.mode;
  const reste = [COUPES.message, COUPES.fin, 99][n] - t;
  const dessiner = (texte, x, py, taille, info) => (o.ligne ? o.ligne(ctx, texte, x, py, taille, info) : ctx.fillText(texte, x, py));
  let avant = 0; // mots des lignes précédentes, pour enchaîner d'une ligne à l'autre
  const poser = (texte, py, taille, police, debut, i, genre) => {
    // La première image de la vidéo montre déjà l'accroche.
    const v = n === 0 ? u + 1.5 : u - debut;
    if (v < 0) return;
    const e = clamp(v / 0.35), info = { i, genre, u: v, n, t };
    ctx.save(); ctx.font = police(taille); ctx.fillStyle = o.couleur; ctx.textBaseline = 'alphabetic';
    ctx.globalAlpha = n < 2 ? clamp(reste / 0.2) : 1;
    const l = ctx.measureText(texte).width, g = L / 2 - l / 2;
    if (genre === 'petit' || mode === 'monte' || mode === 'zoom') {
      const s = mode === 'zoom' && genre !== 'petit' ? 1 + 0.35 * (1 - back(e, 1.2)) : 1;
      ctx.globalAlpha *= e; ctx.textAlign = 'center'; ctx.translate(L / 2, py + (s === 1 ? 34 * (1 - back(e)) : 0)); ctx.scale(s, s); dessiner(texte, 0, 0, taille, info);
    } else if (mode === 'trace') { // une lumière découvre la ligne de gauche à droite
      ctx.beginPath(); ctx.rect(g - 60, py - taille * 1.4, (l + 120) * eo(v / 0.8), taille * 2.1); ctx.clip();
      ctx.textAlign = 'center'; dessiner(texte, L / 2, py, taille, info);
    } else { // 'mots' : un mot après l'autre ; 'vague' : lettre par lettre, puis une ondulation légère
      ctx.textAlign = 'left';
      const morceaux = mode === 'mots' ? texte.split(/(?<= )(?![?!:;»])/) : [...texte];
      let x = g, k = 0;
      for (const m of morceaux) {
        const rang = avant + k++, w = v - rang * (mode === 'mots' ? 0.16 : 0.018) + i * TEMPS / 2, f = n === 0 ? 1 : clamp(w / 0.3);
        const large = ctx.measureText(m).width;
        if (f > 0 && m.trim()) {
          ctx.save(); ctx.globalAlpha *= Math.min(1, f * 1.5);
          const s = mode === 'mots' ? 0.6 + 0.4 * back(f, 2.4) : 1, onde = mode === 'vague' ? 9 * Math.sin(t * 3.2 - rang * 0.32) + 40 * (1 - eo(f)) : 0;
          ctx.translate(x + large / 2, py - taille * 0.33 + onde); ctx.scale(s, s); dessiner(m, -large / 2, taille * 0.33, taille, info); ctx.restore();
        }
        x += large;
      }
      avant += k;
    }
    ctx.restore();
  };
  if (n < 2) {
    const lignes = n ? textes.message : textes.accroche;
    const s = tailleQuiTient(ctx, lignes, o.titre, largeur, n ? o.max?.[1] ?? 112 : o.max?.[0] ?? 150);
    lignes.forEach((l, i) => poser(l, y + i * s * interligne, s, o.titre, i * TEMPS / 2, i, 'titre'));
    return;
  }
  const s = tailleQuiTient(ctx, [textes.activite], o.titre, largeur, o.max?.[2] ?? 160);
  poser(textes.activite, y, s, o.titre, 0, 0, 'titre');
  const p = Math.min(o.petite ?? 64, tailleQuiTient(ctx, [textes.contact, textes.site], o.petit, largeur, 90));
  poser(textes.contact, y + p * 1.6, p, o.petit, TEMPS, 1, 'petit');
  poser(textes.site, y + p * 2.85, p, o.petit, 2 * TEMPS, 2, 'petit');
}

// Bruit fixe : points clairs et sombres semi-transparents, à poser sur l'image.
export function grain(l, h, force = 0.1, graine = 1, taille = 1) {
  const c = toile(Math.ceil(l / taille), Math.ceil(h / taille)), x = c.getContext('2d'), im = x.createImageData(c.width, c.height), r = mulberry(graine);
  for (let i = 0; i < im.data.length; i += 4) { const v = r(); im.data[i] = im.data[i + 1] = im.data[i + 2] = v < 0.5 ? 0 : 255; im.data[i + 3] = Math.abs(v - 0.5) * 510 * force; }
  x.putImageData(im, 0, 0);
  if (taille === 1) return c;
  const g = toile(l, h); g.getContext('2d').drawImage(c, 0, 0, l, h); return g;
}
// Dessine une seule fois, puis réutilise l'image.
export function decor(dessin, l = L, h = H) { const c = toile(l, h); dessin(c.getContext('2d'), l, h); return c; }
export function cercle(ctx, x, y, r) { ctx.beginPath(); ctx.arc(x, y, Math.max(0, r), 0, TAU); }
export function effacer(c) { const x = c.getContext('2d'); x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = 'source-over'; x.globalAlpha = 1; x.filter = 'none'; x.clearRect(0, 0, c.width, c.height); return x; }
