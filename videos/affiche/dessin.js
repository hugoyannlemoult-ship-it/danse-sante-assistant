// Outils de dessin : formes pleines, ombres à l'aérographe (petits points) et bords éclairés.
export const TAU = Math.PI * 2;
export const borne = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const mele = (a, b, u) => a + (b - a) * u;
export const doux = (u) => { u = borne(u); return u * u * (3 - 2 * u); };
export const sortie = (u) => 1 - (1 - borne(u)) ** 4;
export const elastique = (u) => (u <= 0 ? 0 : u >= 1 ? 1 : 1 - Math.exp(-6 * u) * Math.cos(u * 11) * (1 - u));
export function hasard(graine) {
  let a = graine >>> 0;
  return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

const brosses = new Map();
/** Disque de petits points, dense au centre et rare au bord : une touche d'aérographe. */
function brosse(couleur) {
  if (brosses.has(couleur)) return brosses.get(couleur);
  const n = 640, c = new OffscreenCanvas(n, n), x = c.getContext("2d");
  x.fillStyle = couleur; x.fillRect(0, 0, n, n);
  const im = x.getImageData(0, 0, n, n), h = hasard(7);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const r = Math.hypot(i - n / 2, j - n / 2) / (n / 2), d = borne(1 - r) ** 1.25;
    im.data[4 * (j * n + i) + 3] = 255 * borne(0.55 * d + 0.45 * borne((d * 1.15 - h()) * 5 + 0.5) * Math.min(1, d * 6));
  }
  x.putImageData(im, 0, 0);
  brosses.set(couleur, c);
  return c;
}

/** Ombre ou lumière à l'aérographe, retenue par la forme. */
export function ombre(c, forme, couleur, x, y, rx, ry = rx, a = 1, angle = 0) {
  c.save(); if (forme) c.clip(forme); c.globalAlpha *= a;
  c.translate(x, y); c.rotate(angle); c.drawImage(brosse(couleur), -rx, -ry, 2 * rx, 2 * ry); c.restore();
}

/** Croissant de lumière net le long d'un bord. */
export function bord(c, forme, couleur, dx, dy, a = 1) {
  if (a <= 0) return;
  const p = new Path2D(); p.rect(-4000, -4000, 8000, 8000); p.addPath(forme, new DOMMatrix([1, 0, 0, 1, dx, dy]));
  c.save(); c.clip(forme); c.globalAlpha *= a; c.fillStyle = couleur; c.fill(p, "evenodd"); c.restore();
}

export function plein(c, forme, couleur) { c.fillStyle = couleur; c.fill(forme); return forme; }

/** Courbe lisse et fermée passant par les points. */
export function galbe(pts, k = 1) {
  const p = new Path2D(), n = pts.length;
  p.moveTo(...pts[0]);
  for (let i = 0; i < n; i++) {
    const a = pts[(i + n - 1) % n], b = pts[i], d = pts[(i + 1) % n], e = pts[(i + 2) % n];
    p.bezierCurveTo(b[0] + (d[0] - a[0]) / 6 * k, b[1] + (d[1] - a[1]) / 6 * k, d[0] - (e[0] - b[0]) / 6 * k, d[1] - (e[1] - b[1]) / 6 * k, d[0], d[1]);
  }
  p.closePath();
  return p;
}

/** Membre : tube d'épaisseur variable autour d'une ligne brisée arrondie au milieu. */
export function membre(a, b, d, la, lb, ld, arrondi = 0.42, bout = true) {
  const m1 = [mele(b[0], a[0], arrondi), mele(b[1], a[1], arrondi)], m2 = [mele(b[0], d[0], arrondi), mele(b[1], d[1], arrondi)];
  const pts = [], N = 9;
  for (let i = 0; i <= 4; i++) pts.push([mele(a[0], m1[0], i / 4), mele(a[1], m1[1], i / 4), mele(la, lb, 0.6 * i / 4)]);
  for (let i = 1; i <= N; i++) { const u = i / N, v = 1 - u; pts.push([v * v * m1[0] + 2 * u * v * b[0] + u * u * m2[0], v * v * m1[1] + 2 * u * v * b[1] + u * u * m2[1], u < 0.5 ? mele(mele(la, lb, 0.6), lb, u * 2) : mele(lb, mele(lb, ld, 0.4), u * 2 - 1)]); }
  for (let i = 1; i <= 4; i++) pts.push([mele(m2[0], d[0], i / 4), mele(m2[1], d[1], i / 4), mele(mele(lb, ld, 0.4), ld, i / 4)]);
  const g = [], r = [];
  pts.forEach((p, i) => {
    const q = pts[Math.max(0, i - 1)], s = pts[Math.min(pts.length - 1, i + 1)], l = Math.hypot(s[0] - q[0], s[1] - q[1]) || 1;
    const nx = -(s[1] - q[1]) / l * p[2] / 2, ny = (s[0] - q[0]) / l * p[2] / 2;
    g.push([p[0] + nx, p[1] + ny]); r.unshift([p[0] - nx, p[1] - ny]);
  });
  const p = new Path2D(); p.moveTo(...g[0]);
  for (const q of g.slice(1)) p.lineTo(...q);
  const f = Math.atan2(d[1] - m2[1], d[0] - m2[0]);
  if (bout) p.arc(d[0], d[1], ld / 2, f + Math.PI / 2, f - Math.PI / 2, true); else p.lineTo(...r[0]);
  for (const q of r) p.lineTo(...q);
  const f0 = Math.atan2(m1[1] - a[1], m1[0] - a[0]);
  p.arc(a[0], a[1], la / 2, f0 - Math.PI / 2, f0 + Math.PI / 2, true);
  p.closePath();
  return p;
}

/** Coude ou genou : deux segments de longueurs fixes, pliés du côté demandé. */
export function plier(a, d, l1, l2, cote) {
  let dx = d[0] - a[0], dy = d[1] - a[1], r = Math.hypot(dx, dy) || 1;
  const m = Math.min(r, (l1 + l2) * 0.985); dx *= m / r; dy *= m / r;
  const x = (l1 * l1 - l2 * l2 + m * m) / (2 * m), h = Math.sqrt(Math.max(0, l1 * l1 - x * x));
  return { b: [a[0] + dx / m * x - dy / m * h * cote, a[1] + dy / m * x + dx / m * h * cote], d: [a[0] + dx, a[1] + dy] };
}
