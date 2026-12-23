// Corps 3D animés par des mouvements captés sur de vrais danseurs, puis projetés en silhouettes.
// Tout est calculé ici, sans carte graphique ni bibliothèque. Unités : mètres, y vers le haut, z vers nous.
// Quaternions [x, y, z, w]. Fabrication des données : corps.py et mouvements.py.
const TAU = Math.PI * 2;
const ici = f => new URL(f, import.meta.url);
const lireJson = async f => (await fetch(ici(f))).json();
const lireBinaire = async f => (await fetch(ici(f))).arrayBuffer();

// --- Petite algèbre -------------------------------------------------------------------------
const qmul = (a, b) => [
  a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
const qinv = q => [-q[0], -q[1], -q[2], q[3]];
const qnorm = q => { const l = Math.hypot(...q) || 1; return q.map(v => v / l); };
const tourne = (q, v) => {
  const [x, y, z, w] = q, tx = 2 * (y * v[2] - z * v[1]), ty = 2 * (z * v[0] - x * v[2]), tz = 2 * (x * v[1] - y * v[0]);
  return [v[0] + w * tx + y * tz - z * ty, v[1] + w * ty + z * tx - x * tz, v[2] + w * tz + x * ty - y * tx];
};
const axe = (a, x, y, z) => { const s = Math.sin(a / 2); return [x * s, y * s, z * s, Math.cos(a / 2)]; };
const qlerp = (a, b, u) => { const s = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3] < 0 ? -1 : 1; return qnorm(a.map((v, i) => v * (1 - u) + s * b[i] * u)); };
const plus = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const moins = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const fois = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const mix = (a, b, u) => a.map((v, i) => v + (b[i] - v) * u);
const norme = v => Math.hypot(v[0], v[1], v[2]);
const unite = v => fois(v, 1 / (norme(v) || 1));
const point = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const croix = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const aligne = (a, b) => { a = unite(a); b = unite(b); const c = croix(a, b); return qnorm([...c, 1 + point(a, b)]); }; // plus courte rotation de a vers b
const lacet = q => 2 * Math.atan2(q[1], q[3]); // rotation autour de la verticale
const borne = (v, a, b) => Math.min(b, Math.max(a, v));

// --- Chargement -----------------------------------------------------------------------------
const CORPS = await lireJson('corps/corps.json'), MVT = await lireJson('mouvements/mouvements.json');
const OS = CORPS.os, NB = OS.length, J = Object.fromEntries(OS.map((n, i) => [n, i])), PARENT = CORPS.parents;
// Longueur et ampleur des jupes.
const JUPES = { claire: [0.72, 0.22], odile: [0.76, 0.18], ines: [0.64, 0.24], nadia: [0.74, 0.26] };
const ECHELLE_CAPTURE = 0.84; // la capture est stockée pour un squelette plus grand que nature

function preparerCorps(nom, tampon) {
  const f = CORPS.personnages[nom], n = f.sommets, m = f.faces;
  const brut = new Int16Array(tampon, 0, n * 3), faces = new Uint16Array(tampon.slice(n * 6, n * 6 + m * 6));
  const os = new Uint8Array(tampon, n * 6 + m * 6, n * 3), poids = new Uint8Array(tampon, n * 9 + m * 6, n * 3);
  const repos = Float32Array.from(brut, v => v / 10000);
  // Voisine de chaque face, arête par arête : une arête entre une face vue de face et une face vue
  // de dos appartient au contour.
  const arete = new Map(), voisine = new Int32Array(m * 3).fill(-1);
  for (let i = 0; i < m; i++) for (let k = 0; k < 3; k++) arete.set(faces[i * 3 + k] * 65536 + faces[i * 3 + (k + 1) % 3], i);
  for (let i = 0; i < m; i++) for (let k = 0; k < 3; k++) voisine[i * 3 + k] = arete.get(faces[i * 3 + (k + 1) % 3] * 65536 + faces[i * 3 + k]) ?? -1;
  const T = f.articulations, A = Array.from({ length: NB }, () => [0, 0, 0, 1]);
  // Nos corps ont les bras à demi baissés au repos, la capture les a à l'horizontale.
  for (const [c, s] of [['L', 1], ['R', -1]]) {
    const vise = (o, p, dir, ...autres) => { const q = aligne(moins(T[J[p + c]], T[J[o + c]]), dir); for (const x of [o, ...autres]) A[J[x + c]] = q; };
    vise('bras', 'avantbras', [s, 0, 0]); vise('avantbras', 'main', [s, 0, 0], 'poignet', 'main');
    vise('cuisse', 'tibia', [s * 0.139, -0.38, 0]); vise('tibia', 'pied', [s * 0.139, -0.38, 0]);
  }
  const d = (a, b) => norme(moins(T[J[a]], T[J[b]]));
  const semelles = []; for (let i = 0; i < n; i++) if (repos[i * 3 + 1] < 0.035) semelles.push(i);
  let ceinture = [0, 0, 0]; { // section du corps à la taille, où s'attache la jupe
    const y = T[J.bassin][1] + 0.135, tronc = [J.bassin, J.ventre, J.buste, J.thorax]; let x0 = 0, za = 9, zb = -9;
    for (let i = 0; i < n; i++) if (Math.abs(repos[i * 3 + 1] - y) < 0.02 && tronc.includes(os[i * 3])) { x0 = Math.max(x0, Math.abs(repos[i * 3])); za = Math.min(za, repos[i * 3 + 2]); zb = Math.max(zb, repos[i * 3 + 2]); }
    ceinture = { y, rx: x0 + 0.004, rz: (zb - za) / 2 + 0.004, z: (za + zb) / 2 };
  }
  // Assis, les pieds posent à plat et la chaise est à la bonne hauteur.
  const assise = T[J.tibiaL][1] + 0.03 + T[J.bassin][1] - T[J.cuisseL][1];
  return { assise, nom, n, m, repos, faces, os, poids, voisine, T, A, semelles, ceinture, tenue: f.tenue, jupe: JUPES[nom] ?? [0.7, 0.2], taille: f.taille,
    bras: d('brasL', 'avantbrasL') , avant: d('avantbrasL', 'mainL'), jambe: d('cuisseL', 'tibiaL') + d('tibiaL', 'piedL') };
}
const [listeCorps, listeMvt] = await Promise.all([
  Promise.all(Object.keys(CORPS.personnages).map(async n => [n, preparerCorps(n, await lireBinaire(`corps/${n}.bin`))])),
  Promise.all(Object.entries(MVT.mouvements).map(async ([n, f]) => {
    const b = await lireBinaire(`mouvements/${n}.bin`), k = f.images * NB * 4;
    return [n, { nom: n, images: f.images, departs: f.departs, rot: new Int16Array(b, 0, k), pos: new Int16Array(b, k * 2) }];
  })),
]);
export const LES_CORPS = Object.fromEntries(listeCorps), MOUVEMENTS = Object.fromEntries(listeMvt);

// --- Mouvement ------------------------------------------------------------------------------
const quat = (mv, i, j) => { const k = (i * NB + j) * 4; return [mv.rot[k], mv.rot[k + 1], mv.rot[k + 2], mv.rot[k + 3]]; };
const place = (mv, i, j) => { const k = (i * 3 + j) * 3; return [mv.pos[k] / 8000 * ECHELLE_CAPTURE, mv.pos[k + 1] / 8000 * ECHELLE_CAPTURE, mv.pos[k + 2] / 8000 * ECHELLE_CAPTURE]; };
// Le mouvement va et vient s'il est plus court que le film : jamais de saut à l'image.
function indice(mv, t) {
  const max = mv.images - 1.001; let f = Math.abs(t * MVT.ips) % (2 * max); if (f > max) f = 2 * max - f;
  return [Math.floor(f), f % 1];
}
const rotation = (mv, t, j) => { const [i, u] = indice(mv, t); return qlerp(quat(mv, i, j), quat(mv, i + 1, j), u); };
const position = (mv, t, j) => { const [i, u] = indice(mv, t); return mix(place(mv, i, j), place(mv, i + 1, j), u); };
// Trajet du danseur (ou du couple) dans la salle, très lissé : on l'enlève pour qu'il reste à sa place.
const trajets = new Map();
function trajet(mv, autre, t) {
  const cle = mv.nom + '|' + (autre?.nom ?? '');
  if (!trajets.has(cle)) {
    const n = Math.ceil(mv.images / 10) + 1, p = [];
    for (let i = 0; i < n; i++) { let s = [0, 0, 0], w = 0; for (let k = -12; k <= 12; k++) { const u = borne(i * 10 + k * 5, 0, mv.images - 1), g = Math.exp(-((k / 6) ** 2)); let q = place(mv, u, 0); if (autre) q = mix(q, place(autre, Math.min(u, autre.images - 1), 0), 0.5); s = plus(s, fois(q, g)); w += g; } p.push(fois(s, 1 / w)); }
    trajets.set(cle, p);
  }
  const p = trajets.get(cle), [i, u] = indice(mv, t), f = (i + u) / 10, k = Math.min(p.length - 2, Math.floor(f));
  return mix(p[k], p[k + 1], f - k);
}

// La caméra tourne lentement autour d'un couple pour le garder de profil : on voit les deux danseurs.
const faces = new Map();
function face(mv, autre, t) {
  const [a, b] = mv.nom < autre.nom ? [mv, autre] : [autre, mv], cle = a.nom;
  if (!faces.has(cle)) {
    const n = Math.min(a.images, b.images), brut = []; let av = 0;
    for (let i = 0; i < n; i += 5) { const d = moins(place(b, i, 0), place(a, i, 0)); let g = Math.atan2(d[2], d[0]); if (i) g += Math.PI * Math.round((av - g) / Math.PI); brut.push([g, Math.hypot(d[0], d[2])]); av = g; }
    faces.set(cle, brut.map((_, i) => { let s = 0, w = 0; for (let k = -14; k <= 14; k++) { const [g, d] = brut[borne(i + k, 0, brut.length - 1)], p = Math.exp(-((k / 7) ** 2)) * d * d; s += g * p; w += p; } return s / w; }));
  }
  const p = faces.get(cle), [i, u] = indice(mv, t), f = Math.min(p.length - 1.001, (i + u) / 5), k = Math.floor(f);
  return p[k] + (p[k + 1] - p[k]) * (f - k);
}

// Deux segments (bras) : place le coude pour que la main atteigne sa cible, sans changer le côté du pli.
function atteindre(epaule, coude, cible, a, b) {
  const vers = moins(cible, epaule), d = borne(norme(vers), Math.abs(a - b) + 0.02, (a + b) * 0.995), u = unite(vers);
  let pli = moins(coude, epaule); pli = moins(pli, fois(u, point(pli, u))); pli = unite(pli);
  const x = (a * a - b * b + d * d) / (2 * d), h = Math.sqrt(Math.max(0, a * a - x * x));
  const c2 = plus(epaule, plus(fois(u, x), fois(pli, h))), m2 = plus(epaule, fois(u, d));
  return [c2, m2];
}

// danse : { mouvement, partenaire (nom du mouvement de l'autre), depart, vitesse, tour (radians), assis }
// Renvoie { Q, P } : rotation et position de chaque articulation.
export function squelette(corps, danse, t) {
  const mv = MOUVEMENTS[danse.mouvement], u = danse.depart + t * danse.vitesse, autre = danse.partenaire && MOUVEMENTS[danse.partenaire];
  const vue = axe(danse.tour + (autre ? face(mv, autre, u) : 0), 0, 1, 0), Q = [], P = [];
  const capte = Array.from({ length: NB }, (_, j) => rotation(mv, u, j));
  let racine;
  if (danse.assis) {
    // Danse assise : le haut du corps vient de la capture ; le bassin reste sur la chaise.
    const b = capte[0], droit = axe(-lacet(b), 0, 1, 0), penche = qlerp([0, 0, 0, 1], qmul(droit, b), 0.45);
    const inverse = qinv(b);
    const pas = [0, 1].map(k => borne((tourne(qmul(droit, capte[J[k ? 'cuisseR' : 'cuisseL']]), [0, -1, 0])[2] + 0.02) * 1.6, 0, 0.3));
    for (let j = 0; j < NB; j++) capte[j] = qmul(penche, qmul(inverse, capte[j]));
    ['L', 'R'].forEach((c, k) => {
      const s = c === 'L' ? 1 : -1, repos = unite([s * 0.139, -0.38, 0]);
      capte[J['cuisse' + c]] = aligne(repos, unite([s * 0.20, -0.06 + pas[k] * 0.5, 1]));
      capte[J['tibia' + c]] = aligne(repos, unite([s * 0.03, -1, 0.05 + pas[k] * 0.9]));
      capte[J['pied' + c]] = axe(-pas[k] * 1.2, 1, 0, 0);
    });
    racine = [0, corps.assise, 0];
  } else {
    racine = moins(position(mv, u, 0), fois(trajet(mv, autre, u), 1)); racine[1] = 1;
  }
  const E = corps.jambe / 0.80; // les petits font de plus petits pas
  for (let j = 0; j < NB; j++) {
    Q[j] = qmul(vue, qmul(capte[j], corps.A[j]));
    const p = PARENT[j];
    P[j] = p < 0 ? tourne(vue, [racine[0] * (autre ? 1 : E), racine[1], racine[2] * (autre ? 1 : E)]) : plus(P[p], tourne(Q[p], moins(corps.T[j], corps.T[p])));
  }
  if (!danse.assis) { // le pied le plus bas touche toujours le sol
    let bas = 9; for (const i of corps.semelles) { const j = corps.os[i * 3]; const y = P[j][1] + tourne(Q[j], [corps.repos[i * 3] - corps.T[j][0], corps.repos[i * 3 + 1] - corps.T[j][1], corps.repos[i * 3 + 2] - corps.T[j][2]])[1]; if (y < bas) bas = y; }
    for (const p of P) p[1] -= bas;
  }
  if (autre) { // les mains des partenaires se rejoignent comme dans la capture
    const c = trajet(mv, autre, u), H = corps.T[J.bassin][1];
    for (const [k, cote] of [[1, 'L'], [2, 'R']]) {
      const main = position(mv, u, k); let force = 0;
      for (const l of [1, 2]) force = Math.max(force, borne((0.30 - norme(moins(main, position(autre, u, l)))) / 0.12, 0, 1));
      if (!force) continue;
      const cible = tourne(vue, moins(main, c)), hauteur = main[1] - position(mv, u, 0)[1];
      cible[1] = hauteur + 0.93; // même hauteur pour les deux, quelle que soit leur taille
      const [bras, avant, main_] = [J['bras' + cote], J['avantbras' + cote], J['main' + cote]];
      const [coude, bout] = atteindre(P[bras], P[avant], mix(P[main_], cible, force), corps.bras, corps.avant);
      const r1 = aligne(moins(P[avant], P[bras]), moins(coude, P[bras])), r2 = aligne(moins(P[main_], P[avant]), moins(bout, coude));
      Q[bras] = qmul(r1, Q[bras]); P[avant] = coude;
      for (const n of ['avantbras', 'poignet', 'main']) Q[J[n + cote]] = qmul(r2, Q[J[n + cote]]);
      P[J['poignet' + cote]] = plus(coude, tourne(Q[avant], moins(corps.T[J['poignet' + cote]], corps.T[avant]))); P[main_] = bout;
    }
  }
  return { Q, P };
}

// --- Jupe -----------------------------------------------------------------------------------
// Un vrai petit tissu : des points reliés, tirés par la gravité, freinés par l'air, repoussés par les
// jambes. Simulé une fois depuis le début du film, donc identique d'un rendu à l'autre.
const RANGS = 11, TOURS = 40, PAS = 1 / 30, SOUS = 4;
const tissus = new Map();
export function jupe(corps, danse, t) {
  const cle = [corps.nom, JSON.stringify(danse)].join();
  let s = tissus.get(cle);
  if (!s) tissus.set(cle, s = { images: [], X: null, V: null, t: -1.2 });
  const cible = Math.max(0, t) / PAS, i = Math.floor(cible);
  while (s.images.length < i + 2) avancer(corps, danse, s);
  const a = s.images[i], b = s.images[i + 1], u = cible - i, r = new Float32Array(a.length);
  for (let k = 0; k < r.length; k++) r[k] = a[k] + (b[k] - a[k]) * u;
  return r;
}
function avancer(corps, danse, s) {
  const N = RANGS * TOURS, longueur = corps.jupe[0], ampleur = corps.jupe[1], c = corps.ceinture, B = J.bassin;
  const attache = (S, i, j) => { const a = i / TOURS * TAU; return plus(S.P[B], tourne(S.Q[B], [c.rx * Math.cos(a), c.y - corps.T[B][1] - j * longueur / (RANGS - 1), c.z + c.rz * Math.sin(a) ])); };
  const pas = longueur / (RANGS - 1), rayon = j => { const u = j / (RANGS - 1); return (c.rx + c.rz) / 2 + 0.02 * Math.min(1, u * 5) + ampleur * u; };
  if (!s.X) {
    const S = squelette(corps, danse, s.t); s.X = new Float32Array(N * 3); s.avant = new Float32Array(N * 3); s.S = S;
    for (let j = 0; j < RANGS; j++) for (let i = 0; i < TOURS; i++) { const p = attache(S, i, j), k = (j * TOURS + i) * 3, e = rayon(j) / rayon(0); for (let d = 0; d < 3; d++) s.X[k + d] = d === 1 ? p[1] : S.P[B][d] + (p[d] - S.P[B][d]) * e; }
    s.avant.set(s.X);
  }
  const X = s.X, Y = s.avant, h = PAS / SOUS, S0 = s.S, S1 = squelette(corps, danse, s.t + PAS);
  const lien = (a, b, l, raide, mou) => { // mou : le tissu peut se froisser, pas s'étirer
    const dx = X[b] - X[a], dy = X[b + 1] - X[a + 1], dz = X[b + 2] - X[a + 2], d = Math.hypot(dx, dy, dz) || 1e-6;
    if (d < l && mou) raide *= mou;
    const pa = a < TOURS * 3 ? 0 : 1, pb = b < TOURS * 3 ? 0 : 1; if (!(pa + pb)) return;
    const g = (d - l) / d * raide / (pa + pb); X[a] += dx * g * pa; X[a + 1] += dy * g * pa; X[a + 2] += dz * g * pa; X[b] -= dx * g * pb; X[b + 1] -= dy * g * pb; X[b + 2] -= dz * g * pb;
  };
  for (let q = 1; q <= SOUS; q++) {
    const u = q / SOUS, P = S1.P.map((p, j) => mix(S0.P[j], p, u)), S = { P, Q: { [B]: qlerp(S0.Q[B], S1.Q[B], u) } };
    for (let k = TOURS * 3; k < N * 3; k += 3) for (let d = 0; d < 3; d++) { const x = X[k + d]; X[k + d] += (x - Y[k + d]) * 0.985 - (d === 1 ? 9.8 * h * h : 0); Y[k + d] = x; }
    for (let i = 0; i < TOURS; i++) { const p = attache(S, i, 0); X.set(p, i * 3); Y.set(p, i * 3); }
    const capsules = [['cuisseL', 'tibiaL', 0.098, 0.074], ['cuisseR', 'tibiaR', 0.098, 0.074], ['tibiaL', 'piedL', 0.074, 0.05], ['tibiaR', 'piedR', 0.074, 0.05], ['cuisseL', 'cuisseR', 0.125, 0.125]];
    for (let it = 0; it < 5; it++) {
      for (let j = 0; j < RANGS; j++) {
        const cote = TAU * rayon(j) / TOURS;
        for (let i = 0; i < TOURS; i++) {
          const k = (j * TOURS + i) * 3, e = (j * TOURS + (i + 1) % TOURS) * 3;
          if (j) lien(k, e, cote, 0.9, 0.25);
          if (j + 1 < RANGS) { lien(k, k + TOURS * 3, pas, 1, 0.3); if (j) lien(k, (j * TOURS + (i + 3) % TOURS) * 3, cote * 2.9, 0.5, 0.25); if (j + 2 < RANGS) lien(k, k + TOURS * 6, pas * 2, 0.6, 0.5); lien(k, e + TOURS * 3, Math.hypot(pas, cote), 0.3, 0.2); lien(e, k + TOURS * 3, Math.hypot(pas, cote), 0.3, 0.2); }
        }
      }
      for (const [a, b, ra, rb] of capsules) {
        const A = P[J[a]], D = moins(P[J[b]], A), l2 = point(D, D);
        for (let k = TOURS * 3; k < N * 3; k += 3) {
          const v = [X[k] - A[0], X[k + 1] - A[1], X[k + 2] - A[2]], f = borne(point(v, D) / l2, 0, 1), r = ra + (rb - ra) * f;
          const n = moins(v, fois(D, f)), d = norme(n); if (d < r) { const g = (r - d) / (d || 1); X[k] += n[0] * g; X[k + 1] += n[1] * g; X[k + 2] += n[2] * g; }
        }
      }
    }
  }
  s.S = S1; s.t += PAS;
  if (s.t > -1e-6) s.images.push(Float32Array.from(X)); // les 1,2 s d'avant servent à poser le tissu
}

// --- Silhouette -----------------------------------------------------------------------------
// Renvoie des boucles de points [x0, y0, x1, y1…], toutes tournées dans le même sens : les remplir
// d'un seul chemin (règle « nonzero ») donne l'union exacte du corps, nette à toutes les échelles.
export function silhouette(corps, danse, t) {
  const S = squelette(corps, danse, t), { n, m, repos, os, poids, faces, voisine, T } = corps, boucles = [];
  const M = S.Q.map((q, j) => { const a = tourne(q, [1, 0, 0]), b = tourne(q, [0, 1, 0]), c = tourne(q, [0, 0, 1]), o = moins(S.P[j], tourne(q, T[j])); return [a[0], b[0], c[0], o[0], a[1], b[1], c[1], o[1]]; });
  const X = new Float32Array(n * 2);
  for (let i = 0; i < n; i++) {
    const x = repos[i * 3], y = repos[i * 3 + 1], z = repos[i * 3 + 2]; let a = 0, b = 0;
    for (let k = i * 3; k < i * 3 + 3; k++) { const w = poids[k]; if (!w) break; const q = M[os[k]]; a += w * (q[0] * x + q[1] * y + q[2] * z + q[3]); b += w * (q[4] * x + q[5] * y + q[6] * z + q[7]); }
    X[i * 2] = a / 255; X[i * 2 + 1] = b / 255;
  }
  const devant = new Uint8Array(m);
  for (let i = 0; i < m; i++) { const a = faces[i * 3] * 2, b = faces[i * 3 + 1] * 2, c = faces[i * 3 + 2] * 2; devant[i] = (X[b] - X[a]) * (X[c + 1] - X[a + 1]) - (X[c] - X[a]) * (X[b + 1] - X[a + 1]) > 0 ? 1 : 0; }
  const suite = new Map();
  for (let i = 0; i < m; i++) if (devant[i]) for (let k = 0; k < 3; k++) { const v = voisine[i * 3 + k]; if (v < 0 || !devant[v]) { const a = faces[i * 3 + k], b = faces[i * 3 + (k + 1) % 3], l = suite.get(a); if (l) l.push(b); else suite.set(a, [b]); } }
  for (const [d, l] of suite) while (l.length) { const p = []; let a = d; for (;;) { const s = suite.get(a); if (!s?.length) break; p.push(X[a * 2], X[a * 2 + 1]); a = s.pop(); } if (p.length > 4) boucles.push(p); }
  const triangle = (a, b, c) => { const s = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]); boucles.push(s > 0 ? [...a, ...b, ...c] : [...a, ...c, ...b]); };
  if (corps.tenue === 'robe' && !danse.assis) {
    const V = jupe(corps, danse, t), p = (i, j) => { const k = (j * TOURS + i % TOURS) * 3; return [V[k], V[k + 1]]; };
    for (let j = 0; j + 1 < RANGS; j++) for (let i = 0; i < TOURS; i++) { triangle(p(i, j), p(i + 1, j), p(i, j + 1)); triangle(p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)); }
  }
  return boucles;
}
// Enveloppe convexe d'un nuage de points projetés.
function enveloppe(c) {
  c = [...c].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const demi = l => { const h = []; for (const p of l) { while (h.length > 1 && (h.at(-1)[0] - h.at(-2)[0]) * (p[1] - h.at(-2)[1]) - (h.at(-1)[1] - h.at(-2)[1]) * (p[0] - h.at(-2)[0]) <= 0) h.pop(); h.push(p); } h.pop(); return h; };
  return [...demi(c), ...demi([...c].reverse())].flatMap(p => [p[0], p[1]]);
}
const boule = (p, r) => Array.from({ length: 16 }, (_, i) => [p[0] + r * Math.cos(i / 16 * TAU), p[1] + r * Math.sin(i / 16 * TAU)]);
// Assis, la robe repose sur les cuisses et tombe devant les tibias.
export function robeAssise(corps, danse, t) {
  const { P } = squelette(corps, danse, t), p = n => P[J[n]], bas = c => mix(p('tibia' + c), p('pied' + c), 0.62);
  const hanches = [...boule(p('cuisseL'), 0.115), ...boule(p('cuisseR'), 0.115)], genoux = [...boule(p('tibiaL'), 0.080), ...boule(p('tibiaR'), 0.080)];
  return [enveloppe([...hanches, ...genoux]), enveloppe([...genoux, ...boule(bas('L'), 0.085), ...boule(bas('R'), 0.085)]), enveloppe([...hanches, ...boule(p('ventre'), 0.12)])];
}
// La chaise, en quelques planches, tournée comme la personne assise.
export function chaise(corps, tour) {
  const vue = axe(tour, 0, 1, 0), boucles = [], h = corps.assise - 0.075;
  const planche = (x0, x1, y0, y1, z0, z1) => { const c = []; for (const x of [x0, x1]) for (const y of [y0, y1]) for (const z of [z0, z1]) c.push(tourne(vue, [x, y, z])); boucles.push(enveloppe(c)); };
  planche(-0.23, 0.23, h - 0.035, h, -0.24, 0.22);
  for (const x of [-0.22, 0.19]) { planche(x, x + 0.03, 0, h - 0.02, 0.17, 0.20); planche(x, x + 0.03, 0, h + 0.46, -0.25, -0.22); }
  planche(-0.22, 0.22, h + 0.37, h + 0.47, -0.255, -0.225); planche(-0.22, 0.22, h + 0.20, h + 0.25, -0.25, -0.23);
  return boucles;
}
