// Style « Jeu vidéo rétro » : gros pixels, palette réduite et boîte de dialogue.
import { mulberry, clamp, TAU } from '../moteurs/lib-decoupe.js';
import { L, H, TEMPS, police, toile } from '../commun.js';
import { plan, instant, habiller, colore, danser, ecrire, effacer } from '../base2d.js';

const P = 6, l = L / P, h = H / P; // un gros pixel = 6 pixels d'écran
const TEINTES = habiller({ claire: '#c45be0', marc: '#3aa0f0', odile: '#f0484c' }, { jambe: '#34406e', chaussure: '#2a1c3a', chaise: '#b0702c' });
for (const n of ['claire', 'odile']) TEINTES[n].jambe = TEINTES[n].peau;
const CIELS = [['#5bc8f5', '#8adcf8', '#c4f0fa'], ['#f78f5a', '#fbb96a', '#fde09a'], ['#2b2466', '#4b3a92', '#7f58b8']];

export async function creer(textes) {
  await police('Pixelify Sans', 'PixelifySans.ttf');
  const ecran = toile(), ctx = ecran.getContext('2d'), petit = toile(l, h), x = petit.getContext('2d'), a = toile(l, h); ctx.imageSmoothingEnabled = false;
  const rgb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)), palette = [...new Set(Object.values(TEINTES).flatMap(t => Object.values(t)))].map(rgb);
  // Ramène chaque pixel à une couleur franche de la palette, puis cerne la silhouette.
  function pixeliser(d, t) {
    const A = effacer(a); danser(A, d, t, colore(A, TEINTES), 8);
    const im = A.getImageData(0, 0, l, h), q = im.data, plein = new Uint8Array(l * h);
    for (let i = 0; i < plein.length; i++) { const j = i * 4; if (q[j + 3] < 110) { q[j + 3] = 0; continue; } plein[i] = 1; let m = 1e9, c; for (const p of palette) { const e = (p[0] - q[j]) ** 2 + (p[1] - q[j + 1]) ** 2 + (p[2] - q[j + 2]) ** 2; if (e < m) { m = e; c = p; } } [q[j], q[j + 1], q[j + 2]] = c; q[j + 3] = 255; }
    for (let i = l; i < plein.length - l; i++) if (!plein[i] && (plein[i - 1] || plein[i + 1] || plein[i - l] || plein[i + l])) { q[i * 4] = 32; q[i * 4 + 1] = 20; q[i * 4 + 2] = 48; q[i * 4 + 3] = 255; }
    A.putImageData(im, 0, 0); x.drawImage(a, 0, 0);
  }
  const bloc = (c, X, Y, L2, H2) => { x.fillStyle = c; x.fillRect(Math.round(X), Math.round(Y), L2, H2); };
  const nuage = (X, Y) => { bloc('#ffffff', X, Y + 5, 34, 8); bloc('#ffffff', X + 6, Y, 14, 6); bloc('#ffffff', X + 18, Y + 2, 10, 4); bloc('#d3e6f5', X, Y + 11, 34, 2); };
  const coeur = (X, Y, c) => { ['.##.##.', '#######', '#######', '.#####.', '..###..', '...#...'].forEach((r, j) => [...r].forEach((v, i) => v === '#' && bloc(c, X + i, Y + j, 1, 1))); bloc('#fff', X + 1, Y + 1, 1, 1); };
  return function dessine(t) {
    const { n, u } = plan(t), temps = Math.floor(t / TEMPS), ciel = CIELS[n], solY = 272;
    ciel.forEach((c, i) => bloc(c, 0, i * 85, l, 120)); for (let i = 0; i < 2; i++) for (let k = 0; k < l; k += 2) bloc(ciel[i], k, 85 * (i + 1), 1, 1), bloc(ciel[i], k + 1, 85 * (i + 1) + 2, 1, 1);
    if (n === 2) { const r = mulberry(5); for (let i = 0; i < 40; i++) bloc((temps + i) % 4 ? '#c9b8f5' : '#fff', r() * l, 100 + r() * 130, 1, 1); } else [[10, 130], [120, 112], [70, 150]].forEach(([X, Y], i) => nuage((X + t * (2 + i)) % (l + 40) - 40, Y));
    // Collines en escalier, maisons, sol à carreaux.
    for (let i = 0; i < l; i += 4) { const y = 214 - 5 * Math.round(5 * Math.sin((i + t * 3) / 26)); bloc(n === 2 ? '#2f4a8a' : '#58b868', i, y, 4, 80); bloc(n === 2 ? '#4668b0' : '#8ada78', i, y, 4, 3); }
    for (let j = 0; j < 8; j++) for (let i = 0; i < 23; i++) { const actif = (i + j + temps) % 4 === 0; bloc(n === 2 ? (actif ? '#ff7ac0' : (i + j) % 2 ? '#51309a' : '#3d2380') : j ? ((i + j) % 2 ? '#c98a4a' : '#b87638') : '#4aa04c', i * 8, solY + j * 8, 8, 8); }
    bloc('#201430', 0, solY, l, 1);
    const qui = n === 0 ? [['claire', 90, 284, 80]] : [['claire', 38, 286, 52], ['odile', 90, 292, 52], ['marc', 142, 286, 52]];
    qui.forEach((d, i) => { if (n === 1 && u < i * 0.4) return; bloc(n === 2 ? '#2a1660' : '#7d4c22', d[1] - d[3] * 0.35, d[2] - 1, Math.round(d[3] * 0.7), 3); pixeliser(d, t); });
    for (let i = 0; i < 6; i++) { const v = (t * 0.5 + i / 6) % 1; coeur(14 + (i * 53) % 150 + 4 * Math.sin(t * 3 + i), 250 - v * 120, ['#ff5c7a', '#ffd23e', '#6ff0b0'][i % 3]); }
    if (n === 1) for (let i = 0; i < 3; i++) coeur(8 + i * 10, 118, i < 1 + Math.floor(u / 1.2) ? '#ff3b52' : '#7c6a80');
    // Boîte de dialogue.
    const y0 = 28, bh = [62, 68, 72][n]; bloc('#201430', 9, y0, l - 18, bh); bloc('#ffffff', 11, y0 + 2, l - 22, bh - 4); bloc('#2c3a9c', 13, y0 + 4, l - 26, bh - 8);
    ctx.drawImage(petit, 0, 0, L, H);
    ecrire(ctx, t, textes, { titre: s => `600 ${s}px "Pixelify Sans"`, petit: s => `500 ${s}px "Pixelify Sans"`, couleur: ['#ffffff', '#ffffff', '#ffe04a'], mode: 'machine', aligne: 'left', x: 115, largeur: 850, y: [340, 290, 335], max: [128, 98, 132], petite: 66, interligne: 1.12, ligne: (c, tx, X, Y, s, { genre }) => { if (genre === 'petit') c.fillStyle = '#fff'; c.fillText(tx, X, Y); } });
    if (Math.floor(t * 3) % 2) { ctx.fillStyle = '#fff'; const by = (y0 + bh) * P - 40; ctx.fillRect(930, by, 30, 6); ctx.fillRect(936, by + 6, 18, 6); ctx.fillRect(942, by + 12, 6, 6); }
    return ecran;
  };
}
