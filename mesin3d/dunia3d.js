// Latar 3D untuk 8 tempat, siang dan malam, ikut 4 gaya. Tokoh dianggap setinggi 150 satuan, berdiri di (0,0,0), menghadap +z.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
const { sin, cos, max, min, PI } = Math, DD = -180; // DD = letak dinding belakang
const INK = '#2b2b29', KREM = '#f6f1e4';
const campur = (a, b, k) => '#' + new THREE.Color().setStyle(a, THREE.LinearSRGBColorSpace).lerp(new THREE.Color().setStyle(b, THREE.LinearSRGBColorSpace), k).getHexString(THREE.LinearSRGBColorSpace);
const tangga = (() => { const t = new THREE.DataTexture(new Uint8Array([176, 215, 245, 255]), 4, 1, THREE.RedFormat); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; })();
const acakan = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

// Perkakas bentuk dan bahan yang ikut gaya. Dipakai latar, barang, dan efek.
export function alat({ gaya = 'mini', malam = false, seed = 7 } = {}) {
  const G = new THREE.Group(), R = acakan(seed), lipat = gaya === 'kertas', coret = gaya === 'coret', simpan = new Map();
  const w = c => malam ? campur(siang(c), '#23224f', .46) : siang(c), siang = c => ({ mini: campur(c, '#ffffff', .12), datar: c, kertas: campur(c, '#ffffff', .05), coret: campur(c, KREM, .62) })[gaya];
  // Latar memakai bahan tanpa pantulan supaya cepat dirender; sedikit cahaya sendiri menggantikan pantulan ruangan
  const matt = p => new THREE.MeshLambertMaterial({ ...p, emissive: p.map ? '#ffffff' : p.color, emissiveMap: p.map || null, emissiveIntensity: malam ? .2 : .36 });
  function bahan(c, o = {}) {
    const k = c + JSON.stringify(o); if (simpan.has(k)) return simpan.get(k); let m; const v = o.asli ? c : w(c);
    if (o.nyala) m = new THREE.MeshBasicMaterial({ color: v, fog: false });
    else if (coret) m = new THREE.MeshToonMaterial({ color: v, gradientMap: tangga });
    else if (o.licin) m = new THREE.MeshStandardMaterial({ color: v, roughness: .3, flatShading: lipat });
    else m = matt({ color: v, flatShading: lipat && !o.halus });
    simpan.set(k, m); return m;
  }
  const garisTepi = new THREE.MeshBasicMaterial({ color: malam ? '#17152e' : INK, side: THREE.BackSide }); garisTepi.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed = position + normalize(normal) * .75;'); };
  function pasang(g, c, x, y, z, o = {}) {
    if (lipat && g.index && !o.halus) { g = g.toNonIndexed(); g.computeVertexNormals(); }
    const m = new THREE.Mesh(g, bahan(c, o.b)); m.position.set(x, y, z); if (o.r) m.rotation.set(...o.r); m.castShadow = o.bayang !== false; m.receiveShadow = true; (o.induk || G).add(m);
    if (coret && o.tepi !== false) m.add(new THREE.Mesh(g, garisTepi)); return m;
  }
  // (x, y, z) = tengah alas; l t d = lebar tinggi dalam
  const kotak = (x, y, z, l, t, d, c, r = 2, o = {}) => { r = min(gaya === 'mini' ? r * 1.6 + .6 : lipat ? 0.01 : r, l / 2.02, t / 2.02, d / 2.02); return pasang(r < .3 ? new THREE.BoxGeometry(l, t, d) : new RoundedBoxGeometry(l, t, d, lipat ? 1 : 4, r), c, x, y + t / 2, z, o); };
  const bola = (x, y, z, a, b, d, c, o = {}) => { const g = new THREE.SphereGeometry(1, lipat ? 9 : o.n || 36, lipat ? 6 : (o.n || 36) * .7 | 0); g.scale(a, b, d); return pasang(g, c, x, y, z, o); };
  const tabung = (x, y, z, r0, r1, t, c, o = {}) => pasang(new THREE.CylinderGeometry(r1, r0, t, lipat ? 9 : o.n || 32), c, x, y + t / 2, z, o);
  const cakram = (x, y, z, r, t, c, o = {}) => pasang(new THREE.CylinderGeometry(r, r, t, lipat ? 14 : 48), c, x, y, z, { r: [PI / 2, 0, 0], ...o });
  const lukis = (l, t, f, ulang) => { const k = document.createElement('canvas'); k.width = l; k.height = t; f(k.getContext('2d'), l, t); const p = new THREE.CanvasTexture(k); p.colorSpace = THREE.SRGBColorSpace; p.anisotropy = 8; if (ulang) { p.wrapS = p.wrapT = THREE.RepeatWrapping; p.repeat.set(...ulang); } return p; };

  return { G, R, w, bahan, pasang, kotak, bola, tabung, cakram, lukis, lipat, coret, matt };
}

// geser = dunia dipanjangkan ke samping untuk adegan berjalan di luar ruangan
export function dunia(tempat = 'tamu', { gaya = 'mini', malam = false, seed = 7, kasur = true, geser = false } = {}) {
  const { G, R, w, bahan, pasang, kotak, bola, tabung, cakram, lukis, lipat, coret, matt } = alat({ gaya, malam, seed }), jauh = new THREE.Group(); G.add(jauh);
  // ---- kerangka ruangan
  function ruang(dinding, lantai, { plin = '#ffffff', jenis = 'kayu', bawah } = {}) {
    const a = w(dinding), b = w(lantai), g1 = campur(b, '#000000', coret ? .3 : .13), g2 = campur(b, '#ffffff', .07);
    const pt = lukis(512, 512, (c, L) => {
      c.fillStyle = b; c.fillRect(0, 0, L, L);
      if (jenis === 'kayu') for (let i = 0; i < 8; i++) { c.fillStyle = [g2, b, campur(b, '#000000', .035)][i % 3]; c.fillRect(i * 64, 0, 64, L); c.fillStyle = g1; c.fillRect(i * 64, 0, 2.5, L); c.fillRect(i * 64, (i * 197) % 512, 64, 2.5); }
      else for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { c.fillStyle = (i + j) % 2 ? g2 : campur(b, '#000000', .06); c.fillRect(i * 128, j * 128, 126, 126); }
    }, jenis === 'kayu' ? [5, 5] : [6, 6]);
    const mf = coret ? new THREE.MeshToonMaterial({ map: pt, gradientMap: tangga }) : matt({ map: pt }), f = new THREE.Mesh(new THREE.PlaneGeometry(1100, 900), mf); f.rotation.x = -PI / 2; f.position.z = DD + 450; f.receiveShadow = true; G.add(f);
    const d = new THREE.Mesh(new THREE.PlaneGeometry(1100, 700), coret ? new THREE.MeshToonMaterial({ color: a, gradientMap: tangga }) : matt({ color: a })); d.position.set(0, 350, DD); d.receiveShadow = true; G.add(d);
    if (bawah) kotak(0, 0, DD + 1, 1100, 92, 3, bawah, 0, { bayang: false }); // lapisan dinding bawah
    kotak(0, 0, DD + 3, 1100, 9, 6, plin, 1, { bayang: false }); if (bawah) kotak(0, 91, DD + 3, 1100, 4, 6, plin, 1, { bayang: false });
  }
  const karpet = (c, c2, x = 0, z = -8, r = 112) => { tabung(x, 0, z, r, r, 1.6, c, { n: 64, bayang: false }).scale.z = .55; tabung(x, 1.2, z, r * .84, r * .84, 1, c2, { n: 64, bayang: false, tepi: false }).scale.z = .55; };
  function jendela(x, y, l, t) {
    const z = DD; kotak(x, y, z + 3, l, t, 8, '#ffffff', 2);
    const pt = lukis(256, 320, (c, L, T) => { const g = c.createLinearGradient(0, 0, 0, T); g.addColorStop(0, malam ? '#1b1a45' : '#6fb1ec'); g.addColorStop(1, malam ? '#4a4387' : '#cfe8fb'); c.fillStyle = g; c.fillRect(0, 0, L, T);
      if (malam) { c.fillStyle = '#fbf0c0'; c.beginPath(); c.arc(L * .7, T * .28, 24, 0, 7); c.fill(); for (let i = 0; i < 22; i++) { c.globalAlpha = .4 + R() * .6; c.fillRect(R() * L, R() * T * .8, 3, 3); } c.globalAlpha = 1; }
      else { c.fillStyle = '#ffffff'; [[.3, .62, 34], [.45, .58, 40], [.6, .63, 30], [.72, .3, 20], [.82, .31, 16]].forEach(q => { c.beginPath(); c.ellipse(q[0] * L, q[1] * T, q[2], q[2] * .62, 0, 0, 7); c.fill(); }); } });
    const k = new THREE.Mesh(new THREE.PlaneGeometry(l - 9, t - 9), new THREE.MeshBasicMaterial({ map: pt })); k.position.set(x, y + t / 2, z + 7.3); G.add(k);
    kotak(x, y + 3, z + 8, 3, t - 6, 3, '#ffffff', .5); kotak(x, y + t / 2 - 1.5, z + 8, l - 6, 3, 3, '#ffffff', .5); kotak(x, y - 4, z + 7, l + 10, 5, 14, '#ffffff', 1.5);
    return { x, y: y + t / 2 };
  }
  function tirai(x, y, l, t, c) { [-1, 1].forEach(s => { for (let i = 0; i < 4; i++) { const m = pasang(new THREE.CylinderGeometry(4, 5, t + 16, lipat ? 6 : 16), c, x + s * (l / 2 + 7 - i * 6.2), y + t / 2 - 2, DD + 14 + (i % 2) * 2); m.scale.z = .8; } }); pasang(new THREE.CylinderGeometry(1.5, 1.5, l + 44, 12), '#854f0b', x, y + t + 7, DD + 15, { r: [0, 0, PI / 2] }); }
  const pigura = (x, y, l, t, c, c2 = '#ffffff') => { kotak(x, y, DD + 3, l, t, 6, '#854f0b', 1.2); kotak(x, y + 4, DD + 5, l - 8, t - 8, 4.5, c, .5, { tepi: false }); bola(x - l * .1, y + t * .38, DD + 7.5, l * .16, t * .12, 1, c2, { tepi: false }); bola(x + l * .08, y + t * .42, DD + 7.5, l * .17, t * .16, 1, c2, { tepi: false }); };
  function pot(x, z, s = 1, c = '#d85a30') {
    tabung(x, 0, z, 11 * s, 15 * s, 27 * s, c); tabung(x, 24 * s, z, 16.5 * s, 16.5 * s, 5 * s, c); tabung(x, 28 * s, z, 14 * s, 14 * s, 1.5, '#4a3222', { tepi: false });
    [[-14, 48, 4, -.45], [14, 50, 2, .45], [-7, 62, -4, -.16], [8, 64, -3, .18], [0, 54, 8, 0], [0, 74, 0, 0]].forEach(([a, b, d, r], i) => bola(x + a * s, b * s, z + d * s, 8.5 * s, 20 * s, 6 * s, i % 2 ? '#639922' : '#3b6d11', { r: [0, 0, -r] }));
  }
  const lampuGantung = (x, y, z, c) => { tabung(x, y, z, .7, .7, 260, '#444444', { n: 8, tepi: false }); pasang(new THREE.CylinderGeometry(6, 18, 15, lipat ? 9 : 36, 1, true), c, x, y, z, { b: { dua: 1 } }).material.side = THREE.DoubleSide; bola(x, y - 5, z, 6, 6, 6, '#fff3c4', { b: { nyala: 1, asli: 1 }, tepi: false, bayang: false }); return [x, y - 12, z]; };
  function rak(x, z, l, baris, dagang, tinggi = 40) {
    const d = 26, T = baris * tinggi + 6; kotak(x, 0, z - d / 2 + 1.5, l, T, 3, '#e8cfa6', .4); [-1, 1].forEach(s => kotak(x + s * (l / 2 - 1.5), 0, z, 3.5, T, d, '#ba7517', 1)); const C = ['#d85a30', '#1d9e75', '#378add', '#7f77dd', '#d4537e', '#ef9f27'];
    for (let b = 0; b <= baris; b++) kotak(x, b * tinggi + (b ? 0 : 1), z, l, 3.2, d, '#ba7517', 1);
    for (let b = 0; b < baris; b++) { let q = x - l / 2 + 7; const y = b * tinggi + 4;
      while (q < x + l / 2 - 13) { const c = C[R() * 6 | 0];
        if (!dagang) { const a = 4.5 + R() * 4, t = tinggi * (.5 + R() * .3); kotak(q + a / 2, y, z + 1, a, t, 17, c, .5, { r: R() < .12 ? [0, 0, .12] : 0 }); q += a + .8 + (R() < .15 ? 7 : 0); }
        else { const j = R() * 3 | 0; if (j === 0) { tabung(q + 5, y, z + 3, 4.6, 4.6, 16, c, { n: 20 }); tabung(q + 5, y + 16, z + 3, 4.2, 1.8, 3, c, { n: 20, tepi: false }); tabung(q + 5, y + 18, z + 3, 1.8, 1.8, 6, '#ffffff', { n: 16 }); tabung(q + 5, y + 5, z + 3, 4.8, 4.8, 6, '#ffffff', { n: 20, tepi: false }); q += 12.5; }
          else if (j === 1) { tabung(q + 6, y, z + 3, 5.6, 5.6, 15, c, { n: 24 }); tabung(q + 6, y + 4.5, z + 3, 5.8, 5.8, 6, '#ffffff', { n: 24, tepi: false }); q += 14; }
          else { kotak(q + 7, y, z + 2, 14, 19, 11, c, .8); cakram(q + 7, y + 10, z + 8, 4.2, 1, '#ffffff', { tepi: false }); q += 16.5; } } } }
  }
  function awan(x, y, z, s) { [[-1, 0, .75], [0, .32, 1.05], [1.05, 0, .8], [.2, -.12, .95]].forEach(q => bola(x + q[0] * 20 * s, y + q[1] * 20 * s, z, 20 * s * q[2], 15 * s * q[2], 13 * s * q[2], '#ffffff', { bayang: false, b: { halus: 1 }, tepi: false, induk: jauh })); }
  function pohon(x, z, s, c) { tabung(x, 0, z, 7 * s, 5 * s, 62 * s, '#854f0b'); [[-20, 74, 0, 25], [20, 76, 2, 25], [0, 100, -2, 31], [0, 74, 14, 24]].forEach(q => bola(x + q[0] * s, q[1] * s, z + q[2] * s, q[3] * s, q[3] * s * .95, q[3] * s * .92, c)); }
  const langit = (a, b) => lukis(16, 512, (c, L, T) => { const g = c.createLinearGradient(0, 0, 0, T); g.addColorStop(0, a); g.addColorStop(.75, b); c.fillStyle = g; c.fillRect(0, 0, L, T); });
  const tanah = (c, z = 0) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(4000, 3000), bahan(c)); m.rotation.x = -PI / 2; m.position.set(0, 0, z); m.receiveShadow = true; jauh.add(m); };
  const bintang = () => { const g = new THREE.SphereGeometry(1.3, 6, 5), m = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ color: '#fff6d8', fog: false }), 90), t = new THREE.Object3D(); for (let i = 0; i < 90; i++) { t.position.set((R() - .5) * 700, 190 + R() * 330, -690); t.scale.setScalar(.5 + R()); t.updateMatrix(); m.setMatrixAt(i, t.matrix); } jauh.add(m); };
  let latar = w('#cfe3f5'), titikLampu = [];

  if (tempat === 'tamu') {
    ruang(gaya === 'mini' ? '#f4c0d1' : '#9fe1cb', '#d9a066'); jendela(-92, 118, 66, 82); tirai(-92, 118, 66, 82, '#ffffff'); pigura(66, 150, 52, 42, '#85b7eb'); pigura(112, 118, 32, 34, '#ef9f27'); karpet('#ced7f0', '#e4eaf8');
    const s = '#7f77dd', s2 = '#534ab7'; kotak(78, 10, DD + 46, 150, 30, 62, s2, 7); kotak(78, 26, DD + 20, 150, 52, 20, s2, 9); [-1, 1].forEach(q => kotak(78 + q * 72, 10, DD + 48, 19, 45, 64, s, 8)); [-1, 1].forEach(q => kotak(78 + q * 32, 36, DD + 50, 62, 15, 52, s, 6)); [-1, 1].forEach(q => kotak(78 + q * 32, 45, DD + 33, 60, 36, 15, s, 7, { r: [-.14, 0, 0] }));
    kotak(46, 50, DD + 50, 27, 27, 11, '#efb04a', 5, { r: [-.2, .1, .12] }); [[-66, 24], [66, 24], [-66, 74], [66, 74]].forEach(q => tabung(78 + q[0], 0, DD + q[1], 2.2, 3, 11, '#854f0b')); pot(-118, DD + 62, 1.1);
    tabung(-62, 0, DD + 30, 11, 11, 2.5, '#444444'); tabung(-62, 2, DD + 30, 1.3, 1.3, 104, '#444444', { n: 12 }); pasang(new THREE.CylinderGeometry(11, 19, 25, lipat ? 9 : 36, 1, true), '#fac775', -62, 112, DD + 30).material.side = THREE.DoubleSide; bola(-62, 106, DD + 30, 6, 6, 6, '#fff3c4', { b: { nyala: 1, asli: 1 }, tepi: false, bayang: false }); titikLampu.push([-62, 100, DD + 44]);
  } else if (tempat === 'kamar') {
    ruang('#cecbf6', '#c39468'); jendela(78, 128, 68, 76); tirai(78, 128, 68, 76, '#f4c0d1'); pigura(-70, 132, 40, 52, '#5dcaa5'); karpet('#f0997b', '#f7c1ab', -20);
    kotak(-118, 0, DD + 26, 46, 44, 38, '#ba7517', 3); kotak(-118, 23, DD + 45, 38, 16, 3, '#d9983f', 1.5); kotak(-118, 5, DD + 45, 38, 15, 3, '#d9983f', 1.5); [31, 12].forEach(y => bola(-118, y, DD + 47.5, 2, 2, 2, '#faeeda', { tepi: false }));
    tabung(-118, 44, DD + 26, 8, 8, 2, '#5e5e5e'); tabung(-118, 45, DD + 26, 1.4, 1.4, 17, '#5e5e5e', { n: 12 }); pasang(new THREE.CylinderGeometry(8, 15, 20, lipat ? 9 : 36, 1, true), '#ef9f27', -118, 70, DD + 26).material.side = THREE.DoubleSide; bola(-118, 66, DD + 26, 5, 5, 5, '#fff3c4', { b: { nyala: 1, asli: 1 }, tepi: false, bayang: false }); titikLampu.push([-116, 62, DD + 42]);
    if (kasur) { const x = 82; kotak(x, 0, DD + 8, 124, 84, 9, '#854f0b', 6); kotak(x, 6, DD + 62, 120, 18, 108, '#a8662a', 3); kotak(x, 22, DD + 62, 114, 18, 104, '#ffffff', 6); [-1, 1].forEach(s => kotak(x + s * 27, 38, DD + 28, 46, 13, 28, '#ffffff', 6, { r: [.25, 0, 0] })); kotak(x, 26, DD + 80, 120, 18, 76, '#378add', 7); kotak(x, 41, DD + 47, 119, 5, 16, '#85b7eb', 2.4); [[-54, 12], [54, 12], [-54, 108], [54, 108]].forEach(q => tabung(x + q[0], 0, DD + q[1], 3, 3, 8, '#633806')); }
    else { kotak(92, 0, DD + 22, 78, 118, 38, '#a8662a', 3); [-1, 1].forEach(s => { kotak(92 + s * 18.5, 6, DD + 41, 34, 106, 3, '#ba7517', 1.5); bola(92 + s * 5, 58, DD + 44, 2, 2, 2, '#faeeda', { tepi: false }); }); }
  } else if (tempat === 'dapur') {
    ruang('#faeeda', '#d9c9b4', { jenis: 'ubin' }); const ub = new RoundedBoxGeometry(19, 15, 2, 2, .8);
    for (let i = -9; i <= 9; i++) for (let j = 0; j < 3; j++) pasang(ub, (i + j) % 2 ? '#9fe1cb' : '#ffffff', i * 20.4, 73 + j * 16.4, DD + 1, { bayang: false, tepi: false });
    [-122, -58, 78].forEach((x, i) => { kotak(x, 148, DD + 18, 60, 56, 34, '#1d9e75', 3); kotak(x, 152, DD + 35.5, 52, 48, 2, '#2bb488', 2, { tepi: false }); kotak(x + 19, 156, DD + 38, 3, 12, 3, '#faeeda', 1); }); 
    kotak(0, 0, DD + 28, 420, 54, 50, '#0f6e56', 1); kotak(0, 54, DD + 29, 424, 7, 56, '#ffffff', 2); [-128, -72, 104].forEach(x => { kotak(x, 6, DD + 54, 50, 42, 2.5, '#1d9e75', 2); kotak(x, 38, DD + 57, 20, 3, 3, '#faeeda', 1); });
    kotak(38, 1, DD + 31, 58, 55, 52, '#8d8d8d', 3); kotak(38, 8, DD + 57.5, 44, 27, 2, '#3a3a3a', 3); kotak(38, 41, DD + 59, 40, 3, 3, '#d3d1c7', 1.2); [24, 34, 44, 54].forEach(x => cakram(x, 50.5, DD + 58.5, 2.4, 3, '#ffffff', { tepi: false })); [26, 50].forEach(x => tabung(x, 61, DD + 28, 9, 9, 1.6, '#3a3a3a'));
    tabung(27, 62, DD + 28, 11.5, 12.5, 17, '#d85a30'); tabung(27, 79, DD + 28, 13, 13, 2, '#993c1d'); bola(27, 82.5, DD + 28, 2.6, 2.2, 2.6, '#444444'); kotak(48, 148, DD + 20, 46, 9, 38, '#b3b3b3', 2); kotak(48, 156, DD + 14, 20, 90, 22, '#c7c7c7', 1);
    tabung(-84, 61, DD + 30, 8, 14, 8, '#ef9f27'); [[-90, 72, 0, '#e24b4a'], [-79, 72, 2, '#97c459'], [-84, 76, -4, '#fac775'], [-84, 71, 7, '#e24b4a']].forEach(q => bola(q[0], q[1], DD + 30 + q[2], 5.6, 5.4, 5.6, q[3])); kotak(94, 61, DD + 22, 8, 24, 8, '#97c459', 2); tabung(108, 61, DD + 24, 5, 5, 18, '#ffffff'); tabung(108, 79, DD + 24, 5.4, 5.4, 3, '#854f0b'); titikLampu.push(lampuGantung(-20, 190, DD + 86, '#ef9f27'));
  } else if (tempat === 'kantor') {
    ruang('#d5e3f2', '#a8b1c2', { jenis: 'ubin' }); jendela(-84, 118, 92, 84); rak(100, DD + 16, 74, 4, false, 42); kotak(16, 142, DD + 3, 44, 56, 5, '#ffffff', 1.5); [0, 1, 2, 3, 4].forEach(i => kotak(14 - (i % 2) * 3, 186 - i * 8.5, DD + 6, 30 - (i % 2) * 6, 3, 1, i ? '#b3b3b3' : '#378add', .4, { tepi: false, bayang: false }));
    const x = 60, z = DD + 72; kotak(x, 50, z, 132, 6, 50, '#ba7517', 2); [-1, 1].forEach(s => kotak(x + s * 58, 0, z, 6, 50, 44, '#854f0b', 1.5)); kotak(x, 14, z - 20, 112, 34, 3, '#a8662a', 1); kotak(x + 4, 66, z - 8, 62, 38, 5, '#444444', 2.5); kotak(x + 4, 69, z - 5, 56, 32, 2, malam ? '#85b7eb' : '#85b7eb', 1, { tepi: false, b: malam ? { nyala: 1 } : {} }); kotak(x + 4, 56, z - 9, 8, 14, 4, '#5e5e5e', 1); kotak(x + 4, 56, z - 6, 24, 2, 15, '#5e5e5e', 1); kotak(x + 2, 56, z + 11, 42, 2, 12, '#ffffff', 1); tabung(x - 42, 56, z + 4, 5, 5.4, 11, '#d85a30'); [0, 1, 2].forEach(i => kotak(x + 47, 56 + i * 3.4, z + 2, 24, 3, 18, ['#1d9e75', '#ef9f27', '#7f77dd'][i], .6, { r: [0, .1 * i, 0] }));
    pot(-122, DD + 60, 1.1, '#ffffff'); titikLampu.push([64, 100, z + 20]);
  } else if (tempat === 'sekolah') {
    ruang('#f7e3b5', '#c99763', { bawah: '#e9b872' }); kotak(-6, 116, DD + 4, 216, 100, 7, '#854f0b', 2); kotak(-6, 121, DD + 6, 204, 90, 5, '#0f6e56', .6, { tepi: false });
    [[-60, 192, 78], [-68, 178, 62], [-63, 164, 72]].forEach(q => kotak(q[0], q[1], DD + 9, q[2], 2.4, .8, '#e1f5ee', .3, { tepi: false, bayang: false })); pasang(new THREE.TorusGeometry(19, 1.5, 8, 40), '#e1f5ee', 48, 166, DD + 9, { tepi: false, bayang: false }); [0, 1, 2].forEach(i => pasang(new THREE.CylinderGeometry(1, 1, 19, 8), '#e1f5ee', 48 + cos(i * 2.094 + .5) * 9.5, 166 + sin(i * 2.094 + .5) * 9.5, DD + 9, { r: [0, 0, i * 2.094 + .5 - PI / 2], tepi: false, bayang: false }));
    kotak(-6, 113, DD + 10, 212, 4, 12, '#a8662a', 1); kotak(-70, 117, DD + 11, 24, 5, 8, '#ffffff', 1); [0, 1, 2].forEach(i => tabung(20 + i * 9, 117, DD + 11, 1.3, 1.3, 7, ['#ffffff', '#ed93b1', '#fac775'][i], { r: [0, 0, PI / 2] }));
    [[-106, DD + 74], [106, DD + 74], [-112, DD + 134], [112, DD + 134]].forEach(([x, z], i) => { kotak(x, 46, z, 62, 5, 38, '#ef9f27', 2); [[-27, -15], [27, -15], [-27, 15], [27, 15]].forEach(q => tabung(x + q[0], 0, z + q[1], 1.7, 1.7, 46, '#5e5e5e', { n: 12 })); if (i < 2) { kotak(x - 8, 51, z, 26, 6, 19, '#d4537e', 1); kotak(x - 6, 57, z, 23, 5, 17, '#378add', 1, { r: [0, .2, 0] }); if (i) bola(x + 18, 57, z + 2, 5.6, 5.6, 5.6, '#e24b4a'); } });
    cakram(118, 226, DD + 5, 17, 6, '#444444'); cakram(118, 226, DD + 8, 14.5, 2, '#ffffff', { tepi: false }); kotak(118, 226, DD + 10, 1.8, 10, 1, '#444444', .3, { tepi: false }); kotak(122, 225, DD + 10, 9, 1.8, 1, '#444444', .3, { tepi: false }); titikLampu.push([0, 240, DD + 90]);
  } else if (tempat === 'toko') {
    ruang('#fbeaf0', '#d8ccc1', { jenis: 'ubin', plin: '#ed93b1' }); rak(-84, DD + 16, 118, 4, true, 41); rak(84, DD + 16, 118, 4, true, 41);
    for (let i = -8; i <= 8; i++) { const c = i % 2 ? '#e24b4a' : '#ffffff', x = i * 26; kotak(x, 214, DD + 26, 26, 5, 58, c, 0, { r: [.42, 0, 0] }); const m = pasang(new THREE.CylinderGeometry(13, 13, 4, lipat ? 12 : 32), c, x, 203, DD + 53, { r: [PI / 2, 0, 0] }); m.scale.z = .75; }
    kotak(-112, 0, DD + 92, 54, 26, 38, '#ba7517', 2); [[-126, 28, 86], [-114, 28, 98], [-101, 28, 88], [-120, 29, 99], [-107, 36, 93], [-119, 36, 90]].forEach((q, i) => bola(q[0], q[1] + 2, DD + q[2], 8, 7.6, 8, ['#e24b4a', '#97c459', '#ef9f27'][i % 3])); titikLampu.push([0, 230, DD + 110]);
  } else if (tempat === 'taman') {
    latar = malam ? langit('#14153a', '#4b4a86') : langit('#6db4ee', w('#d6edfb')); tanah('#8cbf5a'); if (malam) bintang();
    [[-250, -640, 330, 90, '#7fb04c'], [230, -600, 300, 78, '#74a644'], [0, -760, 420, 120, '#94c768']].forEach(q => bola(q[0], -14, q[1], q[2], q[3], 120, q[4], { bayang: false, n: 48, tepi: false, induk: jauh }));
    if (malam) bola(120, 330, -600, 26, 26, 26, '#fbf0c0', { induk: jauh, b: { nyala: 1, asli: 1 }, tepi: false, bayang: false }); else bola(120, 330, -600, 30, 30, 30, '#ffd166', { induk: jauh, b: { nyala: 1, asli: 1 }, tepi: coret, bayang: false });
    awan(-90, 310, -520, 1.5); awan(60, 262, -560, 1.1); pohon(-112, -150, 1.25, '#639922'); pohon(134, -210, 1.35, '#3b6d11'); pohon(-190, -330, 1.3, '#4f8a1c'); pohon(60, -420, 1.2, '#639922');
    const p = tabung(20, 0, 30, 300, 300, .8, '#e9d3a3', { n: 72, bayang: false, tepi: false }); p.scale.set(1.6, 1, .26); const x = 62, z = -96; [0, 1].forEach(i => kotak(x, 27, z + 8 - i * 11, 92, 3.5, 9, '#ba7517', 1.4)); [0, 1].forEach(i => kotak(x, 39 + i * 13, z - 11 - i * 1.5, 92, 9, 3.5, '#ba7517', 1.4, { r: [-.1, 0, 0] })); [-1, 1].forEach(s => { kotak(x + s * 36, 0, z + 9, 4, 27, 4, '#5e5e5e', 1); kotak(x + s * 36, 0, z - 9, 4, 58, 4, '#5e5e5e', 1); });
    for (let i = 0; i < 46; i++) { const a = (R() - .5) * 330, b = i < 20 ? 92 + R() * 60 : -60 - R() * 150; if (Math.abs(a - x) < 60 && b < 0 && b > -130) continue; tabung(a, 0, b, .7, .7, 8, '#3b6d11', { n: 6, tepi: false }); const c = ['#ffffff', '#ed93b1', '#fac775', '#e24b4a'][R() * 4 | 0]; [0, 1, 2, 3, 4].forEach(j => bola(a + cos(j * 1.257) * 2.3, 9 + sin(j * 1.257) * 2.3, b, 1.9, 1.9, 1.1, c, { n: 10, tepi: false })); bola(a, 9, b + .8, 1.6, 1.6, 1.2, '#ef9f27', { n: 10, tepi: false }); }
    [[-60, -118, 17], [-36, -126, 13], [128, -120, 19]].forEach(q => bola(q[0], q[2] * .55, q[1], q[2] * 1.2, q[2], q[2], '#4f8a1c')); if (malam) { tabung(-52, 0, -70, 2.4, 1.8, 128, '#444444', { n: 14 }); bola(-52, 133, -70, 8.5, 9, 8.5, '#fff3c4', { b: { nyala: 1, asli: 1 }, tepi: false, bayang: false }); titikLampu.push([-52, 126, -60]); }
  } else { // jalan
    latar = malam ? langit('#14153a', '#51508e') : langit('#7dbdf0', w('#dceffb')); tanah('#8b8f98'); if (malam) bintang(); awan(-80, 300, -480, 1.4); awan(110, 268, -500, 1.2); if (malam) bola(96, 340, -620, 24, 24, 24, '#fbf0c0', { induk: jauh, b: { nyala: 1, asli: 1 }, tepi: false, bayang: false });
    let x = -300; const D = [[74, 142, '#d85a30'], [62, 108, '#ef9f27'], [70, 160, '#7f77dd'], [84, 122, '#1d9e75'], [66, 150, '#d4537e'], [78, 112, '#378add'], [70, 136, '#ef9f27'], [80, 158, '#d85a30']], jd = new RoundedBoxGeometry(11, 16, 2, 2, .8);
    D.forEach(([l, t, c], i) => { const X = x + l / 2, z = -190; x += l + 2; kotak(X, 0, z - 40, l, t, 80, c, 1.5); kotak(X, t, z - 38, l + 5, 6, 84, campur(c, '#ffffff', .35), 1.5); const n = Math.floor((l - 8) / 17), m = Math.floor((t - 52) / 25);
      for (let a = 0; a < n; a++) for (let b = 0; b < m; b++) { const nyala = malam && R() < .55; pasang(jd, nyala ? '#ffd98a' : '#dcecfa', X + (a - (n - 1) / 2) * 17, 56 + b * 25, z + 1, { bayang: false, tepi: false, b: nyala ? { nyala: 1, asli: 1 } : { licin: 1 } }); }
      if (i % 2) { kotak(X, 2, z + 1, l - 14, 27, 2, malam ? '#ffd98a' : '#cfe6f7', 1, { tepi: false, b: malam ? { nyala: 1, asli: 1 } : { licin: 1 } }); for (let a = 0; a < 6; a++) kotak(X + (a - 2.5) * (l - 6) / 6, 33, z + 9, (l - 6) / 6, 3, 21, a % 2 ? '#ffffff' : '#e24b4a', 0, { r: [.38, 0, 0] }); }
      else { kotak(X, 0, z + 1, 20, 35, 3, '#5b3a1e', 2); bola(X + 6, 17, z + 4, 1.4, 1.4, 1.4, '#fac775', { tepi: false }); } });
    kotak(0, 0, -128, 1400, 5, 124, '#cfcfcf', 1, { tepi: false }); kotak(0, 0, -64, 1400, 5.6, 7, '#eeeeee', 1); for (let i = -12; i < 12; i++) kotak(i * 48 + 24, 4.6, -126, .9, .8, 120, '#b0b0b0', 0, { tepi: false, bayang: false });
    for (let i = -8; i <= 8; i++) kotak(i * 74, 0, 74, 38, .7, 7, '#ffffff', 0, { tepi: false, bayang: false });
    [-222, 100, 330].forEach(q => { tabung(q, 5, -78, 4.5, 3.5, 8, '#444444'); tabung(q, 10, -78, 2, 1.6, 150, '#444444', { n: 14 }); kotak(q - 11, 158, -78, 28, 4, 6, '#444444', 1.5); bola(q - 22, 156, -78, 7, 5, 6, malam ? '#fff3c4' : '#fac775', { b: malam ? { nyala: 1, asli: 1 } : {}, tepi: false, bayang: false }); }); if (malam) titikLampu.push([78, 148, -66]);
    [-96, 214].forEach(q => { kotak(q, 5, -92, 30, 15, 24, '#a8662a', 2); [[-7, 27], [7, 28], [0, 36]].forEach(v => bola(q + v[0], v[1], -92, 11, 11, 11, '#4f8a1c')); }); tabung(-52, 5, -80, 6, 6, 18, '#e24b4a'); bola(-52, 24, -80, 6, 5, 6, '#e24b4a'); [-1, 1].forEach(s => cakram(-52 + s * 7, 16, -80, 2.6, 4, '#ffffff', { r: [0, 0, PI / 2] }));
  }

  if (geser && (tempat === 'taman' || tempat === 'jalan')) { const P = tempat === 'jalan' ? 600 : 520, isi = G.children.filter(m => m !== jauh); [-2, -1, 1, 2].forEach(i => { const K = new THREE.Group(); K.position.x = i * P; isi.forEach(m => K.add(m.clone())); G.add(K); }); }
  // ---- cahaya
  const luar = tempat === 'taman' || tempat === 'jalan', S = new THREE.Group(); G.add(S);
  S.add(new THREE.HemisphereLight(malam ? '#d3d6ff' : '#ffffff', malam ? '#8d84b8' : luar ? '#e8f3dc' : '#fff1e4', malam ? (coret ? 2.1 : 1.5) : coret ? 2.3 : 1.7));
  const d = new THREE.DirectionalLight(malam ? '#cfd6ff' : '#fff6e6', malam ? .95 : coret ? 1.5 : 1.75); d.position.set(-130, 460, 270); d.target.position.set(0, 40, -60); S.add(d.target); d.castShadow = true; d.shadow.mapSize.set(2048, 2048); d.shadow.radius = 6; d.shadow.blurSamples = 14; d.shadow.bias = -.0005; Object.assign(d.shadow.camera, { left: -300, right: 300, top: 300, bottom: -260, near: 50, far: 1100 }); S.add(d);
  if (malam) titikLampu.forEach(q => { const p = new THREE.PointLight('#ffca7a', coret ? 12000 : 21000, 340, 1.7); p.position.set(...q); S.add(p); });
  const isi = new THREE.DirectionalLight('#ffffff', malam ? .75 : .35); isi.position.set(120, 140, 400); S.add(isi); // cahaya muka tokoh
  G.userData = { latar, luar, malam, jauh, matahari: d, cahaya: S, lingkungan: malam ? .3 : .42, kabut: luar ? new THREE.Fog(malam ? '#3f3e78' : w('#d6edfb'), 900, 2300) : null };
  return G;
}
