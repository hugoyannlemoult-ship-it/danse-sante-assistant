// Outils communs aux styles dessinés en 2D : textes, placements, danseurs, textures.
import { clamp, back, mulberry, TAU } from './moteurs/lib-decoupe.js';
import { L, H, TEMPS, COUPES, toile, tailleQuiTient } from './commun.js';
import { TROUPE, pose, dessinerDanseur, contourDanseur, lisser } from './danseurs.js';

// Plan en cours : n = 0 (accroche), 1 (message) ou 2 (fin) ; u = secondes depuis la coupe.
export function plan(t) {
  if (t < COUPES.message) return { n: 0, u: t };
  return t < COUPES.fin ? { n: 1, u: t - COUPES.message } : { n: 2, u: t - COUPES.fin };
}

// Placements : [personnage, x, pieds, pixels par mètre].
export const SOLO = [['claire', 540, 1600, 520]];
export const TRIO = [['claire', 235, 1600, 300], ['odile', 540, 1640, 300], ['marc', 835, 1600, 300]];
export const DIAGONALE = [['claire', 290, 1090, 285], ['marc', 775, 1370, 285], ['odile', 320, 1700, 300]];

// Retourne le dessin déjà posé sur un calque (gauche et droite échangées), avant d'écrire les textes.
let copie;
export function retourner(ctx) {
  if (!retourner.actif) return;
  const c = copie ??= toile(), x = effacer(c); x.drawImage(ctx.canvas, 0, 0);
  ctx.save(); ctx.setTransform(-1, 0, 0, 1, L, 0); ctx.globalAlpha = 1; ctx.filter = 'none'; ctx.shadowColor = 'transparent'; ctx.globalCompositeOperation = 'copy'; ctx.drawImage(c, 0, 0); ctx.restore();
}

// Le solo démarre bras ouverts, pour une première image déjà dansante.
export const instant = (nom, t) => (nom === 'claire' && t < COUPES.message ? t + 1.1 : t);

// Trace un danseur. peindre(partie, regle, teintes) reçoit chaque morceau du corps, chemin déjà tracé.
export function danser(ctx, [nom, x, y, k], t, peindre, ips = 0) {
  const u = instant(nom, t), perso = TROUPE[nom];
  ctx.save(); ctx.translate(x, y); ctx.scale(k, -k);
  dessinerDanseur(ctx, perso, pose(perso, ips ? Math.floor(u * ips) / ips : u), (partie, regle) => peindre(partie, regle || 'nonzero', nom));
  ctx.restore();
}
export const uni = (ctx, couleur) => (partie, regle) => { if (partie !== 'visage') { ctx.fillStyle = couleur; ctx.fill(regle); } };
// Contour lissé, en pixels.
export function contour([nom, x, y, k], t, ips = 0) {
  const u = instant(nom, t), perso = TROUPE[nom];
  return lisser(contourDanseur(perso, pose(perso, ips ? Math.floor(u * ips) / ips : u))).map(([a, b]) => [x + a * k, y - b * k]);
}
export function tracer(ctx, pts, de = 0, a = pts.length) {
  ctx.beginPath();
  for (let i = Math.max(0, Math.floor(de)); i < Math.min(pts.length, a); i++) ctx.lineTo(pts[i][0], pts[i][1]);
}

// Écrit le texte du plan en cours. o : titre et petit (taille → police), couleur, et en option
// y, x, aligne, largeur, max, majuscules, mode ('monte' | 'pop' | 'coupe' | 'trace' | 'machine'),
// ligne(ctx, texte, x, y, taille, info) pour un tracé particulier.
export function ecrire(ctx, t, textes, o) {
  retourner(ctx);
  const { n, u } = plan(t);
  const { x = L / 2, aligne = 'center', largeur = 900, mode = 'monte', interligne = 1.12 } = o;
  const couleur = Array.isArray(o.couleur) ? o.couleur[n] : o.couleur;
  const y = Array.isArray(o.y) ? o.y[n] : o.y ?? 300;
  const maj = l => (o.majuscules ? l.toLocaleUpperCase('fr') : l);
  const poser = (texte, py, taille, police, debut, i, genre) => {
    // La première image de la vidéo montre déjà l'accroche.
    const v = n === 0 ? u + 1.5 : u - debut;
    if (v < 0) return;
    const e = clamp(v / 0.35);
    ctx.save(); ctx.font = police(taille); ctx.fillStyle = couleur; ctx.textAlign = aligne; ctx.textBaseline = 'alphabetic';
    if (mode === 'monte') { ctx.globalAlpha *= e; ctx.translate(0, 34 * (1 - back(e))); }
    if (mode === 'pop') { const s = 0.4 + 0.6 * back(e, 2.4); ctx.translate(x, py - taille * 0.35); ctx.scale(s, s); ctx.translate(-x, -(py - taille * 0.35)); }
    if (mode === 'machine') { texte = texte.slice(0, Math.ceil(v * 30)); }
    if (mode === 'trace') {
      const l = ctx.measureText(texte).width + 80, g = aligne === 'center' ? x - l / 2 : x - 40;
      ctx.beginPath(); ctx.rect(g, py - taille * 1.3, l * clamp(v / 0.7), taille * 2); ctx.clip();
    }
    if (o.ligne) o.ligne(ctx, texte, x, py, taille, { i, genre, u: v, n, t }); else ctx.fillText(texte, x, py);
    ctx.restore();
  };
  if (n < 2) {
    const lignes = (n ? textes.message : textes.accroche).map(maj);
    const s = tailleQuiTient(ctx, lignes, o.titre, largeur, n ? o.max?.[1] ?? 112 : o.max?.[0] ?? 150);
    lignes.forEach((l, i) => poser(l, y + i * s * interligne, s, o.titre, i * TEMPS / 2, i, 'titre'));
    return;
  }
  const s = tailleQuiTient(ctx, [maj(textes.activite)], o.titre, largeur, o.max?.[2] ?? 160);
  poser(maj(textes.activite), y, s, o.titre, 0, 0, 'titre');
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
