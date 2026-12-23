// La pub : un homme reste assis du début à la fin, et tout le quartier vient danser autour de lui.
import { TAU, borne, doux, elastique, mele, ombre, plein, sortie } from "./dessin.js";
import { DUREE, TEMPS, coup, foule, pose } from "./danse.js";
import { personnage, squelette, TENUES } from "./personnage.js";
import { VOISINS, boule, ciel, confettis, faisceaux, guirlandes, immeubles, lueur, piste, tours } from "./ville.js";

const L = 1080, H = 1920, CLAP = 8 * TEMPS, AMIS = 16 * TEMPS, FETE = 24 * TEMPS, CREME = "#fff6e3";
export const LOGO = FETE + 0.55;
export const TEXTES = {
  accroche: [["Qui a dit", -0.9, 176], ["qu'il fallait", 0.4, 160], ["se lever ?", 1.42, 196]],
  message: ["On danse assis,", "avec les bras", "et le sourire."],
  fin: ["Danse Assise", "Contactez Christelle", "dansesante.fr"],
};
const RUBANS = [["g", "#ff2f92"], ["d", "#19e6d2"]];

function camera(t) {
  // Un seul mouvement : face à l'homme, on s'approche pour ses bras, puis on recule jusqu'à voir tout le quartier.
  const cles = [[0, 0.74, 1690], [CLAP - 0.1, 0.79, 1690], [CLAP + 1.6, 0.95, 1560], [AMIS - 0.6, 0.93, 1560], [AMIS + 1.9, 0.68, 1655], [FETE, 0.66, 1655], [DUREE, 0.62, 1655]];
  let i = 0; while (i < cles.length - 2 && t > cles[i + 1][0]) i++;
  const [a, b] = [cles[i], cles[i + 1]], u = doux((t - a[0]) / (b[0] - a[0]));
  const z = mele(a[1], b[1], u) * (1 + 0.006 * coup(t)), y = mele(a[2], b[2], u), D = 1000 / z, horizon = y - 560 * z;
  const k = (d) => 1000 / (D + d);
  return { D, z, horizon, k, p: (x, yy, d) => [540 + x * k(d), horizon + (yy + 130) * k(d)] };
}

function poser(c, cam, tenue, P, x, d, lum, taille = 1) {
  const k = cam.k(d) * taille, [px, py] = cam.p(x, 430, d);
  c.save(); c.translate(px, py); c.scale(k, k);
  ombre(c, null, lum ? "#12063f" : "#b01552", 0, 6, P.debout ? 230 : 330, 46, 0.9);
  c.translate(0, -430); personnage(c, tenue, P, lum); c.restore();
}

/** Les mains laissent derrière elles un ruban de lumière. */
function rubans(c, cam, t) {
  const a = borne((t - CLAP - 0.15) * 3) * borne((FETE - t) * 2 + 1.2); if (a <= 0) return;
  RUBANS.forEach(([, coul], m) => {
    const pts = [];
    for (let i = 0; i <= 60; i++) { const q = t - i * 0.017; if (q < CLAP + 0.05) break; const b = squelette(pose(q)).bras[m], r = 1 - i / 60; pts.push([...cam.p(b.d[0] + Math.cos(b.a) * 44, b.d[1] + Math.sin(b.a) * 44 + i * i * 0.05, 0), r]); }
    if (pts.length < 4) return;
    for (let n = 0; n < 14; n++) for (let i = 1; i < pts.length - 1; i++) for (const j of [0, 1]) pts[i][j] = (pts[i - 1][j] + 2 * pts[i][j] + pts[i + 1][j]) / 4; // virages arrondis
    // Plus la main va vite, plus le ruban est large : il s'affine tout seul quand elle s'arrête.
    const large = pts.map((p, i) => { const q = pts[Math.min(pts.length - 1, i + 2)], o = pts[Math.max(0, i - 2)]; return borne(Math.hypot(q[0] - o[0], q[1] - o[1]) / (70 * cam.z)) * p[2] ** 0.7; });
    for (let n = 0; n < 8; n++) for (let i = 1; i < large.length - 1; i++) large[i] = (large[i - 1] + 2 * large[i] + large[i + 1]) / 4;
    const trace = (l, co, al) => {
      const f = new Path2D();
      for (let i = 0; i < pts.length - 1; i++) for (let j = 0; j < 24; j++) { const u = j / 24, r = l * cam.z * mele(large[i], large[i + 1], u) / 2, x = mele(pts[i][0], pts[i + 1][0], u), y = mele(pts[i][1], pts[i + 1][1], u); f.moveTo(x + r, y); f.arc(x, y, r, 0, TAU); }
      c.globalAlpha = al * a; plein(c, f, co); c.globalAlpha = 1;
    };
    for (let i = 0; i < pts.length; i += 5) lueur(c, coul, pts[i][0], pts[i][1], 150 * cam.z * (0.4 + pts[i][2]), 0.3 * a * large[i]);
    trace(74, coul, 0.95); trace(36, m ? "#b8fff4" : "#ffc4e0", 0.9); trace(9, "#ffffff", 0.95);
  });
}

const police = (n) => `700 ${n}px Quicksand`;
function ligne(c, s, y, taille, t, debut, couleur = CREME, saut = 0) {
  // Chaque lettre rebondit en arrivant.
  c.font = police(taille); c.textAlign = "left"; c.textBaseline = "alphabetic";
  let x = 540 - c.measureText(s).width / 2;
  [...s].forEach((l, i) => {
    const e = c.measureText(s.slice(0, i + 1)).width - c.measureText(s.slice(0, i)).width, u = elastique((t - debut - i * 0.028) / 0.6);
    if (u > 0.01) { c.save(); c.translate(x + e / 2, y + 70 * (1 - u) - saut * Math.max(0, Math.sin(borne((t - debut - 0.75 - i * 0.045) / 0.38) * Math.PI))); c.scale(u, u); c.fillStyle = couleur; c.fillText(l, -e / 2, 0); c.restore(); }
    x += e;
  });
}

let tampon, petit, grain;
export function dessiner(c, t, logo) {
  const cam = camera(t), P = pose(t), nuit = t >= CLAP, b = t / TEMPS;
  c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1;
  // Acte 1 : un aplat rose vif, une chaise, une question.
  const mains = cam.p(0, -330, 0), iris = nuit ? 2300 * doux((t - CLAP) / 0.62) : 0;
  if (iris < 2100) {
    c.fillStyle = "#ff4274"; c.fillRect(0, 0, L, H);
    ombre(c, null, "#ff8a4a", 540, 1200, 1050, 950, 0.75); 
    const sol = cam.p(0, 430, 420)[1]; c.fillStyle = "#e8265f"; c.fillRect(0, sol, L, H - sol); ombre(c, null, "#ff6a78", 540, sol + 190, 760, 230, 0.8);
    for (let i = 0; i < 9; i++) { // une onde au sol à chaque battement de pied
      const u = (b - i) * TEMPS / 0.9; if (u <= 0 || u >= 1 || t > CLAP) continue;
      const [x, y] = cam.p(i % 2 ? 250 : -250, 430, 0), r = 330 * sortie(u); c.strokeStyle = i % 2 ? "#d9ff2e" : "#fff6e3"; c.globalAlpha = (1 - u) ** 1.2; c.lineWidth = 13 * (1 - u) + 1; c.beginPath(); c.ellipse(x, y, r, r * 0.26, 0, 0, TAU); c.stroke(); c.globalAlpha = 1;
    }
    TEXTES.accroche.forEach(([s, d, n], i) => ligne(c, s, 290 + i * 178, n, t, d, i === 2 ? "#d9ff2e" : CREME, i === 2 ? 70 : 0));
  }
  // Acte 2 et suite : il tape dans ses mains, la nuit s'ouvre et le quartier pousse autour de lui.
  const lum = { gauche: "#ff7fd0", droite: "#4df5ff", force: borne((t - CLAP) / 0.3) };
  if (nuit) {
    c.save();
    if (iris < 2100) {
      c.fillStyle = "#d9ff2e"; c.beginPath(); c.arc(...mains, iris + 60 * borne(iris / 200), 0, TAU); c.fill(); c.fillStyle = "#19e6d2"; c.beginPath(); c.arc(...mains, iris + 26 * borne(iris / 200), 0, TAU); c.fill();
      c.beginPath(); c.arc(...mains, Math.max(0, iris), 0, TAU); c.clip();
    }
    ciel(c, cam, t); faisceaux(c, cam, t, borne((t - CLAP - 0.5) * 1.5)); tours(c, cam, t, CLAP + 0.1);
    const h = cam.p(0, 430, 3000); lueur(c, "#ff7a4a", 540, h[1], 700, 0.75);
    immeubles(c, cam, t, CLAP + 0.15, AMIS - 1.6); guirlandes(c, cam, t, CLAP + 0.2); piste(c, cam, t, TEMPS, CLAP + 0.05); boule(c, cam, t, CLAP + 0.1);
    // Les voisins debout arrivent derrière, un par temps.
    [[-930, 470, 0], [930, 480, 1], [-330, 520, 2], [330, 540, 3], [-650, 380, 4], [650, 390, 5]].forEach(([x, d, i]) => {
      const u = elastique((t - AMIS - 0.55 - i * TEMPS / 2) / 0.8); if (u <= 0) return;
      poser(c, cam, VOISINS[i], foule(t, i), x, d, lum, u);
    });
    c.restore();
    rubans(c, cam, t);
    [[-600, TENUES.odette, 0], [600, TENUES.marcel, 1]].forEach(([x, T, i]) => {
      const u = elastique((t - AMIS + 0.25 - i * TEMPS) / 0.8); if (u <= 0) return;
      poser(c, cam, T, { ...pose(t, 0.05 + i * 0.03), yeux: i }, x, 170, lum, u);
    });
  }
  poser(c, cam, TENUES.andre, P, 0, 0, nuit ? lum : null);
  if (nuit) confettis(c, t, FETE - 0.05);
  eclat(c, nuit ? borne((t - CLAP) / 0.5) : 0, Math.round(t * 30));
  // Messages, au-dessus de tout.
  if (t > AMIS + 0.2 && t < FETE - 0.05) {
    voile(c, borne((t - AMIS - 0.2) * 3) * borne((FETE - 0.05 - t) * 5));
    c.save(); c.globalAlpha = borne((FETE - 0.05 - t) * 6); TEXTES.message.forEach((s, i) => ligne(c, s, 262 + i * 128, 122, t, AMIS + 0.35 + i * 0.5, i === 2 ? "#d9ff2e" : CREME)); c.restore();
  }
  if (t > FETE) {
    voile(c, borne((t - FETE) * 3)); 
    ligne(c, TEXTES.fin[0], 262, 142, t, FETE + 0.02, "#d9ff2e"); ligne(c, TEXTES.fin[1], 376, 84, t, FETE + 0.95); ligne(c, TEXTES.fin[2], 474, 84, t, FETE + 1.25);
    const u = elastique((t - LOGO) / 0.7);
    if (u > 0.01 && logo) { const l = 210, h = l * logo.height / logo.width; c.save(); c.translate(540, 632); c.scale(u, u); c.fillStyle = "#fff"; c.beginPath(); c.roundRect(-l / 2 - 24, -h / 2 - 20, l + 48, h + 40, 46); c.fill(); c.drawImage(logo, -l / 2, -h / 2, l, h); c.restore(); }
  }
}

function voile(c, a) { const g = c.createLinearGradient(0, 0, 0, 860); g.addColorStop(0, `rgba(19,8,74,${0.86 * a})`); g.addColorStop(0.55, `rgba(28,10,96,${0.66 * a})`); g.addColorStop(1, "rgba(30,10,100,0)"); c.fillStyle = g; c.fillRect(0, 0, L, 860); }

/** Les lumières débordent un peu, et un grain de papier unifie l'image. */
function eclat(c, force, i) {
  if (!grain) {
    grain = new OffscreenCanvas(512, 512); const x = grain.getContext("2d"), im = x.createImageData(512, 512);
    let s = 9; for (let k = 0; k < im.data.length; k += 4) { s = (s * 16807) % 2147483647; const v = 128 + ((s % 1000) / 1000 - 0.5) * 120; im.data[k] = im.data[k + 1] = im.data[k + 2] = v; im.data[k + 3] = 255; }
    x.putImageData(im, 0, 0); petit = new OffscreenCanvas(270, 480); tampon = petit.getContext("2d");
  }
  if (force > 0) { tampon.filter = "blur(9px) brightness(0.8) contrast(1.5)"; tampon.drawImage(c.canvas, 0, 0, 270, 480); c.save(); c.globalCompositeOperation = "screen"; c.globalAlpha = 0.3 * force; c.imageSmoothingQuality = "high"; c.drawImage(petit, 0, 0, L, H); c.restore(); }
  c.save(); c.globalCompositeOperation = "soft-light"; c.globalAlpha = 0.17; c.fillStyle = c.createPattern(grain, "repeat"); c.translate((i * 197) % 512 - 512, (i * 311) % 512 - 512); c.fillRect(0, 0, L + 512, H + 512); c.restore();
}
