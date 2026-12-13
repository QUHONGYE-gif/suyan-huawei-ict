// ===================================================================
// Mol: WebGL rendering of the real Top7 structure (RCSB 1QYS).
// Draws into a 2D context as a square sprite: Mol.cartoon / backbone / ...
// ===================================================================
const Mol = (() => {
  const T = window.TOP7, RES = T.residues, NRES = RES.length;
  const GL = 1100;
  const canvas = document.createElement('canvas'); canvas.width = GL; canvas.height = GL;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true, premultipliedAlpha: false });
  renderer.setPixelRatio(1); renderer.setSize(GL, GL, false);
  renderer.outputEncoding = THREE.sRGBEncoding;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = .9;
  renderer.setClearColor(0x000000, 0); renderer.autoClear = false;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(26, 1, 1, 2000);
  scene.add(new THREE.HemisphereLight(0xd6deff, 0x1a1238, 0.35));
  const key = new THREE.DirectionalLight(0xffffff, 1.05); key.position.set(-40, 70, 90); scene.add(key);
  const rimC = new THREE.DirectionalLight(0x45e0ff, 1.1); rimC.position.set(80, 20, -70); scene.add(rimC);
  const rimV = new THREE.DirectionalLight(0xa070ff, .9); rimV.position.set(-80, -40, -60); scene.add(rimV);
  const fill = new THREE.DirectionalLight(0x8fa8ff, .3); fill.position.set(60, -60, 60); scene.add(fill);
  const group = new THREE.Group(); scene.add(group);

  const V3 = a => new THREE.Vector3(a[0], a[1], a[2]);
  const CA = RES.map(r => V3(r.CA)), GUIDE = RES.map(r => V3(r.O).sub(V3(r.CA))), SS = RES.map(r => r.ss);
  const STOPS = ['#4f7dff', '#7c6cff', '#b06bff', '#ff7ac8', '#47d8ff'].map(c => new THREE.Color(c));
  function chainColor(u) {
    const x = Math.min(.9999, Math.max(0, u)) * (STOPS.length - 1), i = Math.floor(x);
    return STOPS[i].clone().lerp(STOPS[i + 1], x - i).convertSRGBToLinear();
  }
  const ss = t => t * t * (3 - 2 * t);

  // ---------- cartoon ribbon swept along a Catmull-Rom spline ----------
  const PROFILE = { H: { hw: 1.5, ht: .3, p: 2 }, E: { hw: 1.15, ht: .34, p: 5 }, L: { hw: .38, ht: .38, p: 2 } };
  function buildCartoon(ca, guide, opt = {}) {
    const S = 10, M = 18, n = ca.length, widthScale = opt.widthScale || (() => 1);
    const P = ca.map((p, i) => (SS[i] === 'E' && i > 0 && i < n - 1 && SS[i - 1] === 'E' && SS[i + 1] === 'E')
      ? p.clone().multiplyScalar(.5).add(ca[i - 1].clone().add(ca[i + 1]).multiplyScalar(.25)) : p.clone());
    const G = []; guide.forEach((g, i) => { const v = g.clone(); if (i && v.dot(G[i - 1]) < 0) v.negate(); G.push(v); });
    const pos = [], gd = [], hw = [], ht = [], pw = [], uu = [];
    const at = i => P[Math.max(0, Math.min(n - 1, i))];
    for (let i = 0; i < n - 1; i++) for (let k = 0; k < S; k++) {
      const t = k / S, p0 = at(i - 1), p1 = at(i), p2 = at(i + 1), p3 = at(i + 2), t2 = t * t, t3 = t2 * t;
      const p = new THREE.Vector3(
        .5 * (2 * p1.x + (-p0.x + p2.x) * t + (2 * p0.x - 5 * p1.x + 4 * p2.x - p3.x) * t2 + (-p0.x + 3 * p1.x - 3 * p2.x + p3.x) * t3),
        .5 * (2 * p1.y + (-p0.y + p2.y) * t + (2 * p0.y - 5 * p1.y + 4 * p2.y - p3.y) * t2 + (-p0.y + 3 * p1.y - 3 * p2.y + p3.y) * t3),
        .5 * (2 * p1.z + (-p0.z + p2.z) * t + (2 * p0.z - 5 * p1.z + 4 * p2.z - p3.z) * t2 + (-p0.z + 3 * p1.z - 3 * p2.z + p3.z) * t3));
      pos.push(p); gd.push(G[i].clone().lerp(G[i + 1], t));
      const a = PROFILE[SS[i]], b = PROFILE[SS[i + 1]], ws = widthScale(i + t);
      if (SS[i] === 'E' && SS[i + 1] !== 'E') { hw.push(lerp(1.85, .38, t) * ws); ht.push(lerp(.34, .38, t)); pw.push(lerp(5, 2, t)); }
      else { const s = ss(t); hw.push(lerp(a.hw, b.hw, s) * ws); ht.push(lerp(a.ht, b.ht, s)); pw.push(lerp(a.p, b.p, s)); }
      uu.push((i + t) / (n - 1));
    }
    pos.push(P[n - 1].clone()); gd.push(G[n - 1].clone()); hw.push(.38); ht.push(.38); pw.push(2); uu.push(1);
    const NS = pos.length, verts = new Float32Array(NS * M * 3), cols = new Float32Array(NS * M * 3);
    const Tn = new THREE.Vector3(), Wd = new THREE.Vector3(), Bn = new THREE.Vector3();
    for (let j = 0; j < NS; j++) {
      Tn.copy(pos[Math.min(NS - 1, j + 1)]).sub(pos[Math.max(0, j - 1)]).normalize();
      Wd.copy(gd[j]).addScaledVector(Tn, -gd[j].dot(Tn)).normalize();
      Bn.crossVectors(Tn, Wd);
      const col = chainColor(uu[j]), ex = 2 / pw[j];
      for (let m = 0; m < M; m++) {
        const th = m / M * Math.PI * 2, c = Math.cos(th), s = Math.sin(th);
        const x = hw[j] * Math.sign(c) * Math.pow(Math.abs(c), ex), y = ht[j] * Math.sign(s) * Math.pow(Math.abs(s), ex);
        const o = (j * M + m) * 3;
        verts[o] = pos[j].x + Wd.x * x + Bn.x * y; verts[o + 1] = pos[j].y + Wd.y * x + Bn.y * y; verts[o + 2] = pos[j].z + Wd.z * x + Bn.z * y;
        cols[o] = col.r; cols[o + 1] = col.g; cols[o + 2] = col.b;
      }
    }
    const idx = [];
    for (let j = 0; j < NS - 1; j++) for (let m = 0; m < M; m++) {
      const a = j * M + m, b = j * M + (m + 1) % M, c = (j + 1) * M + m, d = (j + 1) * M + (m + 1) % M;
      idx.push(a, c, b, b, c, d);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(verts, 3));
    geo.setAttribute('color', new THREE.BufferAttribute(cols, 3));
    geo.setIndex(idx); geo.computeVertexNormals();
    geo.userData = { segments: NS - 1, perSegment: M * 6, samples: pos };
    return geo;
  }

  const cartoonMat = new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: .34, metalness: .04, clearcoat: .75, clearcoatRoughness: .28,
    sheen: .35, sheenColor: new THREE.Color(0x9fb6ff), emissive: new THREE.Color(0x0e1442), emissiveIntensity: .5, side: THREE.DoubleSide });
  const cartoonMesh = new THREE.Mesh(buildCartoon(CA, GUIDE), cartoonMat);
  const morphMesh = new THREE.Mesh(new THREE.BufferGeometry(), cartoonMat);
  group.add(cartoonMesh, morphMesh);

  // ---------- atoms ----------
  const ELEMENT = { N: 0x4f78ff, C: 0x9f9bd8, O: 0xff4f6e, S: 0xffc94d };
  const sphereGeo = new THREE.SphereGeometry(1, 20, 14), cylGeo = new THREE.CylinderGeometry(1, 1, 1, 12, 1);
  const up = new THREE.Vector3(0, 1, 0), tmpM = new THREE.Matrix4(), tmpQ = new THREE.Quaternion(), tmpS = new THREE.Vector3(), tmpP = new THREE.Vector3(), tmpD = new THREE.Vector3();
  function placeSphere(mesh, i, p, r) { tmpS.set(r, r, r); tmpM.compose(p, tmpQ.identity(), tmpS); mesh.setMatrixAt(i, tmpM); }
  function placeBond(mesh, i, a, b, r) {
    tmpD.copy(b).sub(a); const len = tmpD.length(); tmpP.copy(a).addScaledVector(tmpD, .5);
    tmpQ.setFromUnitVectors(up, tmpD.normalize()); tmpS.set(r, len, r); tmpM.compose(tmpP, tmpQ, tmpS); mesh.setMatrixAt(i, tmpM);
  }
  function atomMaterial() { return new THREE.MeshPhysicalMaterial({ roughness: .3, metalness: .05, clearcoat: .8, clearcoatRoughness: .2, emissive: new THREE.Color(0x0c1236), emissiveIntensity: .4, transparent: true }); }

  // backbone ball-and-stick (N, CA, C, O)
  const BB_ATOMS = [], BB_BONDS = [];
  RES.forEach((r, i) => {
    const base = BB_ATOMS.length;
    [['N', 'N', .52], ['CA', 'C', .58], ['C', 'C', .5], ['O', 'O', .52]].forEach(([k, el, rad]) => BB_ATOMS.push({ p: V3(r[k]), el: k === 'CA' ? 'CA' : el, r: rad }));
    BB_BONDS.push([base, base + 1], [base + 1, base + 2], [base + 2, base + 3]);
    if (i < NRES - 1) BB_BONDS.push([base + 2, base + 4]);
  });
  const bbAtoms = new THREE.InstancedMesh(sphereGeo, atomMaterial(), BB_ATOMS.length);
  const bbBonds = new THREE.InstancedMesh(cylGeo, atomMaterial(), BB_BONDS.length);
  BB_ATOMS.forEach((a, i) => bbAtoms.setColorAt(i, new THREE.Color(a.el === 'CA' ? 0xd9e0ff : ELEMENT[a.el]).convertSRGBToLinear()));
  BB_BONDS.forEach((_, i) => bbBonds.setColorAt(i, new THREE.Color(0x8fa2ff).convertSRGBToLinear()));
  const NOISE = BB_ATOMS.map((_, i) => { const r = rng(i * 7 + 1); const g = () => { let s = 0; for (let k = 0; k < 4; k++) s += r(); return (s - 2) * 1.7; }; return new THREE.Vector3(g(), g(), g()); });
  const bbPos = BB_ATOMS.map(a => a.p.clone());
  function setBackbone(sigma, bondFade) {
    BB_ATOMS.forEach((a, i) => { bbPos[i].copy(a.p).addScaledVector(NOISE[i], sigma); placeSphere(bbAtoms, i, bbPos[i], a.r * (1 + Math.min(1, sigma / 8) * .4)); });
    BB_BONDS.forEach(([a, b], i) => placeBond(bbBonds, i, bbPos[a], bbPos[b], .17 * bondFade + 1e-4));
    bbAtoms.instanceMatrix.needsUpdate = true; bbBonds.instanceMatrix.needsUpdate = true;
  }
  setBackbone(0, 1);
  group.add(bbAtoms, bbBonds);

  // side chains as thin sticks
  const SC_ATOMS = [], SC_BONDS = [];
  RES.forEach(r => {
    const ca = V3(r.CA), list = r.side.map(a => ({ p: new THREE.Vector3(a[1], a[2], a[3]), el: a[4], name: a[0] }));
    const base = SC_ATOMS.length; list.forEach(a => SC_ATOMS.push(a));
    const cb = list.findIndex(a => a.name === 'CB'); if (cb >= 0) SC_BONDS.push([ca, base + cb]);
    for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++) if (list[i].p.distanceTo(list[j].p) < 1.9) SC_BONDS.push([base + i, base + j]);
  });
  const scAtoms = new THREE.InstancedMesh(sphereGeo, atomMaterial(), SC_ATOMS.length);
  const scBonds = new THREE.InstancedMesh(cylGeo, atomMaterial(), SC_BONDS.length);
  SC_ATOMS.forEach((a, i) => { placeSphere(scAtoms, i, a.p, .26); scAtoms.setColorAt(i, new THREE.Color(ELEMENT[a.el] || 0xb9b6e6).convertSRGBToLinear()); });
  SC_BONDS.forEach(([a, b], i) => { const pa = a.isVector3 ? a : SC_ATOMS[a].p; placeBond(scBonds, i, pa, SC_ATOMS[b].p, .13); scBonds.setColorAt(i, new THREE.Color(0xa9a3e0).convertSRGBToLinear()); });
  group.add(scAtoms, scBonds);

  // ---------- rendering ----------
  const FIT = T.radius + 4;
  function show(parts) {
    cartoonMesh.visible = !!parts.cartoon; morphMesh.visible = !!parts.morph;
    bbAtoms.visible = bbBonds.visible = !!parts.backbone; scAtoms.visible = scBonds.visible = !!parts.side;
  }
  function frame(o) {
    group.quaternion.setFromEuler(new THREE.Euler(o.pitch || 0, o.yaw || 0, o.roll || 0, 'XYZ'));
    group.updateMatrixWorld(true);
    const dist = FIT * (o.fit || 1) / Math.sin(THREE.MathUtils.degToRad(13));
    camera.position.set(0, 0, dist); camera.lookAt(0, 0, 0);
    camera.near = dist * .4; camera.far = dist * 2; camera.updateProjectionMatrix();
  }
  function blit(target, cx, cy, size) {
    const s = Math.max(8, Math.min(GL, Math.round(size)));
    renderer.setViewport(0, 0, s, s); renderer.setScissor(0, 0, s, s); renderer.setScissorTest(true);
    renderer.clear(); renderer.render(scene, camera);
    target.drawImage(canvas, 0, GL - s, s, s, cx - size / 2, cy - size / 2, size, size);
  }
  function projector(cx, cy, size) {
    return p => { const v = p.clone().applyMatrix4(group.matrixWorld).project(camera); return [cx + v.x * size / 2, cy - v.y * size / 2]; };
  }

  // public views ------------------------------------------------------
  function cartoon(o) {
    if ((o.alpha ?? 1) <= 0) return null;
    show({ cartoon: true, side: (o.side || 0) > 0 });
    const g = cartoonMesh.geometry, segs = g.userData.segments, p = Math.max(.002, Math.min(1, o.progress ?? 1));
    g.setDrawRange(0, Math.floor(segs * p) * g.userData.perSegment);
    scAtoms.material.opacity = scBonds.material.opacity = o.side || 0;
    frame(o);
    ctx.save(); ctx.globalAlpha *= o.alpha ?? 1; blit(ctx, o.cx, o.cy, o.size); ctx.restore();
    const project = projector(o.cx, o.cy, o.size);
    if (p < 1) { const tip = project(g.userData.samples[Math.floor(segs * p)]); glow(tip[0], tip[1], 90, '#9fc0ff', .9 * (o.alpha ?? 1)); glow(tip[0], tip[1], 24, '#ffffff', o.alpha ?? 1); }
    return project;
  }
  function backbone(o) {
    show({ backbone: true });
    setBackbone(o.sigma || 0, o.bonds ?? 1);
    bbAtoms.material.opacity = 1; bbBonds.material.opacity = 1;
    frame(o);
    ctx.save(); ctx.globalAlpha *= o.alpha ?? 1; blit(ctx, o.cx, o.cy, o.size); ctx.restore();
    return projector(o.cx, o.cy, o.size);
  }
  // Extended chain → folded Top7, folding wave running N→C.
  const EXT = RES.map((_, i) => new THREE.Vector3(lerp(-34, 34, i / (NRES - 1)), 2.2 * Math.sin(i * .9), 0));
  function morph(o) {
    show({ morph: true });
    const m = o.morph ?? 1;
    const ca = CA.map((p, i) => { const e = E.inOut(clamp(m * 1.7 - i / (NRES - 1) * .7)); return EXT[i].clone().lerp(p, e); });
    const guide = GUIDE.map((g, i) => { const e = E.inOut(clamp(m * 1.7 - i / (NRES - 1) * .7)); return new THREE.Vector3(0, 0, 1).lerp(g, e); });
    const scale = t => { const i = Math.min(NRES - 1, Math.floor(t)); return lerp(.35, 1, E.inOut(clamp(m * 1.7 - i / (NRES - 1) * .7))); };
    morphMesh.geometry.dispose(); morphMesh.geometry = buildCartoon(ca, guide, { widthScale: scale });
    frame(o);
    ctx.save(); ctx.globalAlpha *= o.alpha ?? 1; blit(ctx, o.cx, o.cy, o.size); ctx.restore();
  }

  // thumbnails: pre-rendered turntables for small artifact badges
  const THUMB = 168, FRAMES = 120, COLS = 12;
  const sheets = {};
  function bakeThumbs() {
    const ctxSave = ctx;
    ['structure', 'backbone'].forEach(kind => {
      const sheet = document.createElement('canvas'); sheet.width = THUMB * COLS; sheet.height = THUMB * Math.ceil(FRAMES / COLS);
      ctx = sheet.getContext('2d');
      for (let f = 0; f < FRAMES; f++) {
        const o = { cx: (f % COLS + .5) * THUMB, cy: (Math.floor(f / COLS) + .5) * THUMB, size: THUMB, yaw: f / FRAMES * Math.PI * 2, pitch: -.35, fit: kind === 'backbone' ? 1.0 : 1.05 };
        if (kind === 'structure') cartoon(o); else backbone(o);
      }
      sheets[kind] = sheet;
    });
    ctx = ctxSave;
  }
  function thumb(kind, x, y, size, phase) {
    const f = Math.floor((((phase % 1) + 1) % 1) * FRAMES), sx = (f % COLS) * THUMB, sy = Math.floor(f / COLS) * THUMB;
    ctx.drawImage(sheets[kind], sx, sy, THUMB, THUMB, x - size / 2, y - size / 2, size, size);
  }
  // residue letters at CA positions (for the sequence-design station)
  const residueCA = CA;
  return { cartoon, backbone, morph, bakeThumbs, thumb, residues: RES, residueCA, count: NRES };
})();
