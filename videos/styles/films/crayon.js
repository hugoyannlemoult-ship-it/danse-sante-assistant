// Style « Crayons de couleur » : un dessin d'enfant à la cire qui s'anime.
import { mulberry, vnoise, clamp, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, police, toile } from '../commun.js';
import { plan, SOLO, RONDE, TRIO, habiller, danser, visage, ecrire, decor, grain, effacer, cercle } from '../base2d.js';

const TEINTES = habiller({ claire: '#9a4fc0', marc: '#2b7fd0', odile: '#e8452f', nadia: '#f29a1f', paul: '#38a35a' }, { jambe: '#3f5aa8', chaussure: '#6a3f2a', chaise: '#a5682f' });
for (const n of ['claire', 'odile', 'nadia']) TEINTES[n].jambe = TEINTES[n].peau;

export async function creer(textes) {
  await police('Patrick Hand', 'PatrickHand.ttf', '400');
  const ecran = toile(), ctx = ecran.getContext('2d'), a = toile(), creux = grain(L, H, 1, 3, 3);
  const papier = decor(x => { x.fillStyle = '#fffaf0'; x.fillRect(0, 0, L, H); x.drawImage(grain(L, H, 0.05, 8, 2), 0, 0); });
  // Remplit la forme courante d'allers-retours de crayon ; u = unité du repère (1 px ou 1 m / k).
  function cire(x, regle, couleur, u, [x0, y0, x1, y1], g, angle = -0.6) {
    x.save(); x.clip(regle); x.fillStyle = couleur; x.globalAlpha *= 0.42; x.fillRect(x0, y0, x1 - x0, y1 - y0); x.globalAlpha /= 0.42;
    x.strokeStyle = couleur; x.lineWidth = 7 * u; x.lineCap = 'round'; const r = mulberry(g), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, d = Math.hypot(x1 - x0, y1 - y0) / 2; x.translate(cx, cy); x.rotate(angle); x.beginPath();
    for (let y = -d; y < d; y += 9.5 * u) { x.moveTo(-d, y + r() * 6 * u); x.lineTo(d, y + r() * 9 * u); } x.stroke(); x.restore();
  }
  const scene = [0, 1].map(k => decor(x => {
    const px = 1, tout = [0, 0, L, H];
    x.beginPath(); x.moveTo(0, H); for (let i = 0; i <= 54; i++) x.lineTo(i * 20, 1500 - 90 * Math.sin(i / 54 * Math.PI) + 6 * vnoise(i + k * 50)); x.lineTo(L, H); x.closePath(); cire(x, 'nonzero', '#5cb548', px, [0, 1380, L, H], 3 + k, 0.2);
    x.beginPath(); x.rect(700, 1210, 230, 240); cire(x, 'nonzero', '#f2c14e', px, [690, 1200, 940, 1460], 5 + k); x.beginPath(); x.moveTo(670, 1215); x.lineTo(815, 1080); x.lineTo(960, 1215); x.closePath(); cire(x, 'nonzero', '#d8452f', px, [660, 1070, 970, 1225], 6 + k, 0.5); x.beginPath(); x.rect(785, 1330, 65, 120); cire(x, 'nonzero', '#7a4a2a', px, [780, 1320, 860, 1460], 7 + k);
    x.beginPath(); x.rect(120, 1230, 44, 210); cire(x, 'nonzero', '#8a5a34', px, [110, 1220, 170, 1450], 8 + k, 1.4); cercle(x, 142, 1160, 118); cire(x, 'nonzero', '#3f9a44', px, [20, 1040, 264, 1280], 9 + k);
    [[70, 1690], [220, 1810], [990, 1700], [860, 1830], [500, 1850]].forEach(([p, y], i) => { x.strokeStyle = '#2f7d36'; x.lineWidth = 8; x.beginPath(); x.moveTo(p, y); x.lineTo(p + 3, y - 60); x.stroke(); for (let j = 0; j < 5; j++) { cercle(x, p + Math.cos(j * TAU / 5) * 17, y - 74 + Math.sin(j * TAU / 5) * 17, 13); x.fillStyle = ['#f0619a', '#fff', '#8a5be0'][i % 3]; x.fill(); x.strokeStyle = '#d04a80'; x.lineWidth = 3; x.stroke(); } cercle(x, p, y - 74, 10); x.fillStyle = '#ffc72e'; x.fill(); });
    x.globalCompositeOperation = 'destination-out'; x.globalAlpha = 0.55; x.drawImage(creux, 0, 0);
  }));
  return function dessine(t) {
    const { n, u } = plan(t), cran = Math.floor(t * 6), A = effacer(a); ctx.drawImage(papier, 0, 0); ctx.drawImage(scene[cran % 2], 0, 0);
    // Soleil qui tourne et arc-en-ciel sur la fin.
    const sx = 930, sy = 760; A.strokeStyle = '#ffb51e'; A.lineWidth = 13; A.lineCap = 'round'; for (let i = 0; i < 12; i++) { const b = i * TAU / 12 + t * 0.35; A.beginPath(); A.moveTo(sx + Math.cos(b) * 95, sy + Math.sin(b) * 95); A.lineTo(sx + Math.cos(b) * 135, sy + Math.sin(b) * 135); A.stroke(); } cercle(A, sx, sy, 78); cire(A, 'nonzero', '#ffc72e', 1, [sx - 80, sy - 80, sx + 80, sy + 80], cran % 2);
    if (n === 2) ['#e8452f', '#f29a1f', '#ffd23e', '#5cb548', '#2b7fd0', '#9a4fc0'].forEach((c, i) => { A.strokeStyle = c; A.lineWidth = 24; A.globalAlpha = 0.8; A.beginPath(); A.arc(540, 1440, 500 - i * 27, Math.PI, Math.PI + Math.PI * clamp(u / 1.6 - i * 0.05)); A.stroke(); }); A.globalAlpha = 1;
    [SOLO, RONDE, TRIO][n].forEach((d, i) => {
      if (n === 1 && u < i * 0.3) return; const e = [d[0], d[1], d[2] + 40, d[3]], m = 1 / d[3];
      A.save(); A.globalCompositeOperation = 'destination-out'; danser(A, e, t, (p, r) => p !== 'visage' && A.fill(r), 8); A.restore(); // le papier reste vierge dessous
      danser(ctx, e, t, (p, r) => { if (p !== 'visage') { ctx.fillStyle = '#fffaf0'; ctx.fill(r); } }, 8);
      danser(A, e, t, (p, r, nom) => { if (p === 'visage') { visage(A, '#4a2f2a', 0.011); return; } const c = TEINTES[nom][p]; A.strokeStyle = 'rgba(70,40,45,.9)'; A.lineWidth = 12 * m; A.lineJoin = 'round'; A.stroke(); A.save(); // le trait d'abord : la cire remplace ensuite le contour courant
        if (p === 'peau' || (p === 'jambe' && c === TEINTES[nom].peau)) { A.fillStyle = c; A.globalAlpha = 0.8; A.fill(r); } else cire(A, r, c, m, [-0.8, 0, 0.8, 1.9], cran % 2 + p.length); A.restore(); }, 8);
    });
    A.save(); A.setTransform(1, 0, 0, 1, 0, 0); A.globalCompositeOperation = 'destination-out'; A.globalAlpha = 0.42; A.drawImage(creux, cran % 2 * 6, 0, L, H); A.restore(); ctx.drawImage(a, 0, 0);
    ecrire(ctx, t, textes, { titre: s => `${s}px "Patrick Hand"`, petit: s => `${s}px "Patrick Hand"`, couleur: ['#2b62b8', '#c23a26', '#7a37a8'], mode: 'trace', max: [168, 126, 185], y: [310, 270, 330], petite: 78 });
    return ecran;
  };
}
