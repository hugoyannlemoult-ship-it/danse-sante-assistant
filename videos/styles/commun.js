// Découpage et outils partagés par les quatre films.
import { LOGO } from './charte.js';

export const L = 1080, H = 1920;
export const IPS = 24;
// Valse à 80 battements par minute : une mesure dure 2,25 s, les coupes tombent sur le premier temps.
export const TEMPS = 0.75;
// La coupe de l'accroche au message dépend du récit (mise-en-scene.js) ; celle de l'écran de fin ne bouge pas.
export const COUPES = { message: 4.5, fin: 9 };
export const DUREE = 13.5;

export async function police(nom, fichier, poids = '100 900') {
  const f = new FontFace(nom, `url(/polices/${fichier})`, { weight: poids });
  document.fonts.add(await f.load());
}
export function toile(l = L, h = H) { const c = document.createElement('canvas'); c.width = l; c.height = h; return c; }
export async function image(url) { const i = new Image(); i.src = url; await i.decode(); return i; }
// Plus grande taille de police (≤ max) qui fait tenir toutes les lignes dans la largeur donnée.
export function tailleQuiTient(ctx, lignes, police, largeur, max) {
  ctx.font = police(100);
  const plusLongue = Math.max(...lignes.map(l => ctx.measureText(l).width));
  return Math.min(max, 100 * largeur / plusLongue);
}

// Pastille blanche adaptée aux proportions du logo, entre les textes et les danseurs.
export function poserLogo(ctx, logo, t) {
  const u = Math.min(1, (t - COUPES.fin - 2 * TEMPS) / 0.4);
  if (u <= 0) return;
  const e = Math.min(250 / logo.height, 480 / logo.width), l = logo.width * e, h = logo.height * e, marge = 22;
  const v = u - 1, zoom = 1 + v * v * (2.8 * v + 1.8); // léger rebond
  ctx.save(); ctx.translate(540, 800);
  // Deux ondes, bleue puis rouge comme le logo, partent avec les notes de la signature sonore.
  [LOGO.bleu, LOGO.rouge].forEach((couleur, i) => {
    const o = (t - COUPES.fin - 2 * TEMPS - i * 0.3) / 1.1; if (o <= 0 || o >= 1) return;
    ctx.globalAlpha = 1 - o; ctx.strokeStyle = couleur; ctx.lineWidth = 16 * (1 - o) + 2; ctx.beginPath(); ctx.arc(0, 0, 170 + 190 * (1 - (1 - o) ** 3), 0, 7); ctx.stroke();
  });
  ctx.globalAlpha = 1; ctx.scale(zoom, zoom);
  ctx.shadowColor = 'rgba(0,0,0,.25)'; ctx.shadowBlur = 18; ctx.shadowOffsetY = 6;
  ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.roundRect(-l / 2 - marge, -h / 2 - marge, l + 2 * marge, h + 2 * marge, 40); ctx.fill();
  ctx.shadowColor = 'transparent'; ctx.imageSmoothingQuality = 'high'; ctx.drawImage(logo, -l / 2, -h / 2, l, h); ctx.restore();
}
