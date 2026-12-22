// Découpage et outils partagés par les quatre films.
export const L = 1080, H = 1920;
export const IPS = 24;
// Valse à 80 battements par minute : une mesure dure 2,25 s, les coupes tombent sur le premier temps.
export const TEMPS = 0.75;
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
