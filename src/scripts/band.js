/* The drawings on top of the pages: one per page, all made of dots, slow, and laid out for the width they get.
   A drawing is a function (stage) => (time) => void that calls dot() and hide() every frame.
   dot(x, y, z, radius, colour, opacity): px on the page, larger z is nearer. hide(): a white disc that covers what is behind it. */
const TAU = Math.PI * 2, { sin, cos, sqrt, abs, min, max, hypot, atan2, floor, exp, PI } = Math;
const K = 0, PINK = 1, BLUE = 2, ORG = 3, TEAL = 4;
const cl = (x) => (x < 0 ? 0 : x > 1 ? 1 : x), step = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x); }, mix = (a, b, w) => a + (b - a) * w;
const random = (s) => () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

// ---------- drawing dots
const canvas = document.querySelector('canvas[data-band]'), gl = canvas && canvas.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'low-power' });
let buf = new Float32Array(7 * 4096), n = 0, hid = new Float32Array(7 * 512), m = 0;
const push = (a, i, x, y, z, r, c, o) => { i *= 7; if (i + 7 > a.length) { const b = new Float32Array(a.length * 2); b.set(a); a = b; } a[i] = x; a[i + 1] = y; a[i + 2] = z; a[i + 3] = r; a[i + 4] = c; a[i + 5] = o; return a; };
const dot = (x, y, z, r, c = K, o = 1) => { if (o > 0.02 && r > 0.1) buf = push(buf, n++, x, y, z, r, c, o); };
const hide = (x, y, z, r) => { hid = push(hid, m++, x, y, z, r, 5, 1); };

// a ball of dots, lit from the upper left
const ball = (s, x, y, z, r, c, { gap = 4, turn = 0, size = 1, o = 1, tilt = 0.4 } = {}) => {
  hide(x, y, z, r); const k = max(12, floor((4 * PI * r * r) / (gap * gap)));
  for (let i = 0; i < k; i++) {
    const v = 1 - (2 * i + 1) / k, w = sqrt(1 - v * v), a = i * 2.39996 + turn, X = w * cos(a), Z0 = w * sin(a), Y = v * cos(tilt) - Z0 * sin(tilt), Z = v * sin(tilt) + Z0 * cos(tilt);
    if (Z < 0.02) continue; const dark = cl(0.52 - 0.5 * (-0.5 * X - 0.62 * Y + 0.6 * Z)), rim = step(0.45, 0.05, Z);
    dot(x + X * r, y + Y * r, z + Z * r + 1, size * (0.62 + 0.75 * dark + 0.3 * rim), c, o * (0.5 + 0.5 * max(dark, rim)));
  }
};

const art = {
  // an energy landscape: the reaction leaves one valley, crosses the pass and settles in the other
  research({ W, H, small, clear }) {
    const G = [[-0.62, 0.06, 0.3, -1.0], [0.62, -0.1, 0.34, -1.25], [0.05, 0.78, 0.27, 1.3], [0.04, -0.7, 0.26, 0.5], [-0.9, 0.86, 0.27, 0.95], [1.0, 0.82, 0.29, 1.05], [-1.15, -0.5, 0.3, 0.55], [1.25, -0.6, 0.3, 0.5], [0, 0, 0.25, 0.5], [-1.7, 0.2, 0.4, 0.5], [1.8, 0.1, 0.4, 0.5], [-1.6, 1, 0.4, 0.7], [1.75, 1.05, 0.4, 0.7], [-0.45, 1.25, 0.35, 0.6], [0.6, 1.3, 0.35, 0.7]];
    const F = (u, v) => G.reduce((s, [a, b, w, h]) => s + h * exp(-((u - a) ** 2 + (v - b) ** 2) / (2 * w * w)), 0);
    const nu = 240, nv = 120, grid = new Float32Array(nu * nv); for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) grid[j * nu + i] = F(-3.6 + (i / (nu - 1)) * 7.2, -1.8 + (j / (nv - 1)) * 3.8);
    const f = (u, v) => { u = min(max(((u + 3.6) / 7.2) * (nu - 1), 0), nu - 1.001); v = min(max(((v + 1.8) / 3.8) * (nv - 1), 0), nv - 1.001); const i = floor(u), j = floor(v), a = u - i, b = v - j, k = j * nu + i; return mix(mix(grid[k], grid[k + 1], a), mix(grid[k + nu], grid[k + nu + 1], a), b); };
    const path = []; for (let i = 0; i <= 120; i++) { const u = mix(-0.62, 0.62, i / 120), p = sin((i / 120) * PI); path.push([u, mix(0.06, -0.1, i / 120) - 0.05 * p]); }
    const cx = small ? W * 0.5 : W * 0.66, wide = small ? W * 0.5 : min(W * 0.31, 460), hi = small ? 62 : H * 0.27, top = small ? H * 0.47 : H * 0.37, bottom = H + (small ? 6 : 14), rows = small ? 44 : 52, D = 2.6;
    return (t) => {
      const q = 0.16 * sin(t * 0.13), C = cos(q), S = sin(q), hor = new Float32Array(ceil(W / 4) + 2).fill(H + 40), next = new Float32Array(hor.length);
      const at = (X, Z) => { const k = D / (D + Z + 1); return [cx + X * wide * k * 1.25, k]; }, y0 = (k) => mix(top, bottom, (k - D / (D + 2.3)) / (1 - D / (D + 2.3)));
      const go = (t / 14) % 1, s = go < 0.42 ? step(0, 0.42, go) : go < 0.5 ? 1 : go < 0.92 ? 1 - step(0.5, 0.92, go) : 0;
      const pts = path.map(([u, v], i) => { const X = u * C + v * S, Z = -u * S + v * C, [x, k] = at(X, Z); return { x, y: y0(k) - f(u, v) * hi * k, Z, i }; }).sort((a, b) => a.Z - b.Z);
      let j = 0;
      for (let r = 0; r <= rows; r++) {
        const Z = -1 + (r / rows) ** 1.12 * 2.3, [, k] = at(0, Z), yy = y0(k), gap = 4.6 * k + 1.2, side = W / (wide * k * 1.25);
        while (j < pts.length && pts[j].Z < Z) { const p = pts[j++]; if (p.y < hor[floor(p.x / 4)] + 3 && p.i % 3 === 0) dot(p.x, p.y, 1, small ? 1.9 : 2.5, ORG, 1); }
        next.fill(1e4); const a = -cx / (wide * k * 1.25), num = ceil((side * wide * k * 1.25) / gap);
        for (let i = 0; i <= num; i++) {
          const X = a + (i / num) * side, x = cx + X * wide * k * 1.25, u = X * C - Z * S, v = X * S + Z * C, h = f(u, v), y = yy - h * hi * k, c = floor(x / 4); if (c < 0 || c >= hor.length) continue;
          next[c] = min(next[c], y); if (y > hor[c] - 0.6) continue;
          const low = step(-0.15, -0.95, h); dot(x, y, 0, (0.62 + 0.5 * k * k) * (1 + 0.35 * low), low > 0.12 ? BLUE : K, clear(x, y) * step(1.32, 0.85, Z) * (low > 0.12 ? 0.55 + 0.45 * low : 0.34 + 0.3 * step(0, 1.1, h)));
        }
        let last = 1e4; for (let c = 0; c < hor.length; c++) { if (next[c] > 9e3) next[c] = last; last = next[c]; hor[c] = min(hor[c], next[c]); }
      }
      const e = s * 120, i = min(119, floor(e)), A = path[i], B = path[i + 1], u = mix(A[0], B[0], e - i), v = mix(A[1], B[1], e - i), [x, k] = at(u * C + v * S, -u * S + v * C), R = small ? 7 : 11;
      ball(0, x, y0(k) - f(u, v) * hi * k - R * 0.8, 40, R, PINK, { gap: small ? 2.4 : 2.9, turn: s * 9, size: 1.15 });
    };
  },
  // DNA, with the wide and the narrow groove of the real one
  papers({ W, H, small, clear }) {
    const R = small ? 60 : min(H * 0.29, 88), pitch = R * 3.45, bp = pitch / 10.5, tilt = small ? -0.1 : -0.07, cx = small ? W / 2 : W * 0.66, cy = small ? H * 0.655 : H * 0.51, len = (small ? W * 0.62 : W * 0.46) + R, half = pitch * 0.085, rnd = random(5), seq = Array.from({ length: 200 }, () => floor(rnd() * 4)), T = cos(tilt), U = sin(tilt);
    const put = (s, y, z, r, c, o) => { const x = cx + s * T - y * U; dot(x, cy + s * U + y * T, z, r, c, o * (small ? 1 : step(W * 0.2, W * 0.3, x)) * clear(x, cy + y)); }, cover = (s, y, z, r) => hide(cx + s * T - y * U, cy + s * U + y * T, z, r);
    return (t) => {
      const turn = t * 0.22, ds = 3.7 / hypot(1, (TAU * R) / pitch);
      for (const off of [0, 2.35]) for (let s = -len, i = 0; s < len; s += ds, i++) {
        const a = (s / pitch) * TAU + off + turn, y = R * cos(a), z = R * sin(a), dz = z / R, near = 0.5 + 0.5 * dz;
        if (i % 3 === 0) cover(s, y, z - 3, half * 0.92);
        for (let j = -4; j <= 4; j++) {
          const e = abs(j) / 4, li = 0.5 + 0.5 * sin(a - 0.7) * (dz > 0 ? 1 : -1); if (e < 1 && (i + j) & 1) continue;
          put(s + (j / 4) * half, y, z, mix(0.62, 1.05, near) * (e === 1 ? 1.12 : 0.72 + 0.5 * (1 - li)), BLUE, mix(0.3, 1, near) * (e === 1 ? 1 : 0.62 + 0.38 * (1 - li)));
        }
      }
      for (let k = ceil(-len / bp); k * bp < len; k++) {
        const s = k * bp, a = (s / pitch) * TAU + turn, y1 = R * cos(a), z1 = R * sin(a), y2 = R * cos(a + 2.35), z2 = R * sin(a + 2.35), L = hypot(y1 - y2, z1 - z2), q = seq[(k + 200) % 200], num = floor(L / 3.9);
        for (let i = 2; i < num - 1; i++) {
          const w = i / num, y = mix(y1, y2, w), z = mix(z1, z2, w), near = 0.5 + (0.5 * z) / R, first = w < 0.5; if (abs(w - 0.5) < 0.6 / num) continue;
          for (const d of [-1, 1]) put(s + d * 1.9, y, z, mix(0.7, 1.3, near), first === q < 2 ? (q % 2 ? ORG : TEAL) : q % 2 ? TEAL : ORG, mix(0.28, 0.95, near));
        }
        cover(s, mix(y1, y2, 0.5), mix(z1, z2, 0.5) - 4, 2.5);
      }
    };
  },
  // a tissue: one cell for each of us. Blue nuclei are members, open ones alumni, the pink one is the professor
  people({ W, H, small, clear, now, all }) {
    const rnd = random(11), N = small ? now : all, x0 = small ? 0 : W * 0.31, x1 = small ? W : W + 30, y0_ = small ? 101 : -6, y1 = small ? H - 4 : H + 6, w = x1 - x0, h = y1 - y0_, R = sqrt((w * h) / N / PI) * 1.16;
    const P = Array.from({ length: N }, () => [x0 + rnd() * w, y0_ + rnd() * h]);
    for (let k = 0; k < 90; k++) { const s = P.map(() => [0, 0, 0]); for (let i = 0; i < 1400; i++) { const x = x0 + ((i * 0.754877) % 1) * w, y = y0_ + ((i * 0.56984) % 1) * h; let b = 0, d = 1e9; P.forEach((p, j) => { const e = (p[0] - x) ** 2 + (p[1] - y) ** 2; if (e < d) { d = e; b = j; } }); s[b][0] += x; s[b][1] += y; s[b][2]++; } P.forEach((p, j) => { if (s[j][2]) { p[0] = mix(p[0], s[j][0] / s[j][2], 0.8); p[1] = mix(p[1], s[j][1] / s[j][2], 0.8); } }); }
    const mx = small ? W * 0.52 : x0 + w * 0.42, my = small ? (y0_ + y1) / 2 : H * 0.5, order = P.map((p, i) => [hypot(p[0] - mx, (p[1] - my) * 1.5), i]).sort((a, b) => a[0] - b[0]).map((o) => o[1]);
    const cells = P.map((p, i) => ({ p, rank: order.indexOf(i), a: rnd() * TAU, b: rnd() * TAU, na: rnd() * TAU, bits: Array.from({ length: 3 }, () => [rnd() * TAU, 0.6 + rnd() * 0.12, rnd() * PI]), dust: Array.from({ length: 46 }, () => [rnd() * TAU, sqrt(rnd())]) }));
    const M = 96, ray = new Float32Array(M);
    return (t) => {
      const Q = cells.map((c) => [c.p[0] + R * 0.09 * sin(t * 0.31 + c.a), c.p[1] + R * 0.09 * cos(t * 0.27 + c.b)]);
      cells.forEach((c, i) => {
        const [x, y] = Q[i], nb = []; Q.forEach((q, j) => { const d = hypot(q[0] - x, q[1] - y); if (j !== i && d < R * 3) nb.push([(q[0] - x) / d, (q[1] - y) / d, d / 2]); });
        for (let a = 0; a < M; a++) { const X = cos((a / M) * TAU), Y = sin((a / M) * TAU); let s = (1 / (R * 1.02)) ** 9; for (const [u, v, d] of nb) { const k = X * u + Y * v; if (k > 0.05) s += (k / max(d - 2.6, 1)) ** 9; } ray[a] = s ** (-1 / 9); }
        const r = (a) => { a = ((a / TAU) * M) % M; if (a < 0) a += M; const k = floor(a); return mix(ray[k % M], ray[(k + 1) % M], a - k); }, lead = c.rank === 0, own = c.rank < now, dim = own ? 1 : 0.55;
        let len = 0; for (let a = 0; a < M; a++) len += (ray[a] * TAU) / M; const num = floor(len / 3.9);
        for (let k = 0; k < num; k++) { const a = (k / num) * TAU, q = r(a), X = x + cos(a) * q, Y = y + sin(a) * q; dot(X, Y, 0, own ? 1.25 : 1, K, 0.95 * dim * clear(X, Y)); if (k % 2) dot(x + cos(a) * (q - 3.8), y + sin(a) * (q - 3.8), 0, 0.75, K, 0.55 * dim * clear(X, Y)); }
        const nr = R * 0.31, nx = x + R * 0.13 * cos(c.na + t * 0.05), ny = y + R * 0.13 * sin(c.na + t * 0.05), col = lead ? PINK : own ? BLUE : K, see = clear(nx, ny);
        for (const [a, q] of c.dust) { const d = r(a) * q * 0.86, X = x + cos(a) * d, Y = y + sin(a) * d; if (hypot(X - nx, Y - ny) > nr + 4) dot(X, Y, 0, 0.7, K, 0.42 * dim * clear(X, Y)); }
        const nn = floor((TAU * nr) / 3.7); for (let k = 0; k < nn; k++) { const a = (k / nn) * TAU; dot(nx + nr * cos(a), ny + nr * sin(a), 0, own ? 1.3 : 0.9, col, see * (own ? 1 : 0.6)); }
        if (own) { const f = floor((nr * nr * PI) / 17); for (let k = 0; k < f; k++) { const q = nr * 0.9 * sqrt((k + 0.5) / f), a = k * 2.39996; dot(nx + q * cos(a), ny + q * sin(a), 0, 0.72 + 0.55 * step(-0.6, 0.9, (q / nr) * cos(a - 0.8)), col, see * 0.85); } }
        if (own && R > 26) c.bits.forEach(([a, q, b], k) => { const d = r(a) * q, X = x + cos(a) * d, Y = y + sin(a) * d; if (hypot(X - nx, Y - ny) < nr + R * 0.17) return; const l = R * 0.13, g = R * 0.065, e = floor((TAU * (l + g)) / 2 / 3.1); for (let j = 0; j < e; j++) { const o = (j / e) * TAU, u = l * cos(o), v = g * sin(o); dot(X + u * cos(b) - v * sin(b), Y + u * sin(b) + v * cos(b), 0, 0.95, k === 2 ? TEAL : ORG, 0.95 * clear(X, Y)); } });
      });
    };
  },
  // kinesin walks along a microtubule and carries a vesicle
  news({ W, H, small, clear }) {
    const R = small ? 15 : 21, y0 = H - R - (small ? 16 : 24), ld = R * 0.66, S = small ? 0.72 : 1, start = small ? -20 : W * 0.3, speed = ld * 2 / 2.6;
    const load = (small ? [[0.36, 52, 0, 0], [0.9, 30, 0.45, 1]] : [[0.5, 74, 0, 0], [0.77, 52, 0.4, 1], [0.985, 62, 0.75, 2]]).map(([x, r, p, k]) => ({ x: x * W, r, p, k }));
    return (t) => {
      // the track: 13 rows of dimers, slightly wound
      const off = (t * speed) % (ld * 2), N = 13;
      for (let x = start - ((start + t * speed) % (ld * 2)) - ld * 2; x < W + 20; x += ld) {
        const id = Math.round((x + t * speed) / ld);
        for (let k = 0; k < N; k++) { const a = (k / N) * TAU + 0.2, Z = sin(a), y = y0 + R * cos(a), X = x + (k / N) * ld * 1.5; if (Z < 0) continue; const al = id & 1; for (const [u, v] of [[-0.22, 0], [0.05, -0.16], [0.05, 0.16], [0.3, 0]]) dot(X + u * ld, y + v * ld * Z, Z * R, (0.75 + 0.5 * cl(0.5 + 0.5 * cos(a - 0.3))) * S * 1.15, al ? TEAL : K, (al ? 0.95 : 0.6) * (0.55 + 0.45 * Z) * clear(X, y) * step(start, start + (small ? 1 : 90), X)); }
      }
      hide(-99, 0, 0, 1);
      for (const c of load) {
        const g = t / 2.6 + c.p, ph = g % 1, odd = floor(g) & 1, st = ld * 2, s = step(0.1, 0.72, ph), bob = sin(t * 0.7 + c.p * 9);
        // the two heads: one holds on and drifts back with the track, the other swings past it
        const back = -ph * st + st * 0.5, stay = c.x + back, swing = c.x + back - st + s * st * 2, lift = sin(s * PI) * R * 0.75, top = y0 - R - 5 * S, hip = [c.x + st * 0.12 * sin(ph * TAU), top - 27 * S];
        const heads = odd ? [[swing, top - 4 * S - lift, 30], [stay, top - 4 * S, 44]] : [[stay, top - 4 * S, 44], [swing, top - 4 * S - lift, 30]];
        const vy = hip[1] - c.r - (small ? 13 : 26) * 1 + bob * 2, vx = c.x - c.r * 0.12 + bob * 3, tie = [vx + c.r * 0.12, vy + c.r - 2];
        heads.forEach(([x, y, z], i) => { const L = hypot(x - hip[0], y - hip[1]), k = floor(L / 3); for (let j = 0; j <= k; j++) dot(mix(hip[0], x, j / k), mix(hip[1], y, j / k), z - 6, 1.05 * S, BLUE, 0.9); ball(0, x, y, z, 9.5 * S, BLUE, { gap: 2.9, size: 1.05, turn: i }); });
        const L = hypot(tie[0] - hip[0], tie[1] - hip[1]), k = max(4, floor(L / 2.6)); for (let j = 0; j <= k; j++) { const w = j / k, x = mix(hip[0], tie[0], w), y = mix(hip[1], tie[1], w), a = w * L * 0.28 + t; dot(x + 2.6 * S * sin(a), y, 20, 1.05 * S, BLUE, 1); dot(x - 2.6 * S * sin(a), y, 18, 1.05 * S, BLUE, 0.8); }
        // the vesicle, cut open: two layers and what it carries
        const o = clear(vx, vy); hide(vx, vy, 60, c.r);
        for (const [q, z, al] of [[c.r, 1.25, 1], [c.r - 6.5, 0.95, 0.75]]) { const e = floor((TAU * q) / 4); for (let j = 0; j < e; j++) { const a = (j / e) * TAU + t * 0.03; dot(vx + q * cos(a), vy + q * sin(a), 62, z, K, al * o); } }
        const e = floor((TAU * c.r) / 9); for (let j = 0; j < e; j++) { const a = (j / e) * TAU + t * 0.03; dot(vx + (c.r - 3.2) * cos(a), vy + (c.r - 3.2) * sin(a), 62, 0.6, K, 0.5 * o); }
        const G = c.r - 13, f = floor((G * G) / (c.k ? 26 : 26)); for (let j = 0; j < f; j++) { const q = G * sqrt((j + 0.5) / f), a = j * 2.39996 + t * 0.04, w = sin(j * 12.9898) * 43758.5453, u = w - floor(w); dot(vx + q * cos(a) + 2.4 * sin(t * 0.8 + j * 1.7), vy + q * sin(a) + 2.4 * cos(t * 0.7 + j * 2.3), 64, 1.25 + 1.1 * u, c.k === 1 ? ORG : c.k === 2 ? BLUE : PINK, 0.95 * o); }
      }
    };
  },
  // a nerve cell passes a signal on
  press({ W, H, small, clear }) {
    const rnd = random(small ? 21 : 8), lines = [], sx = small ? W * 0.27 : W * 0.44, sy = small ? H * 0.63 : H * 0.5, R = small ? 24 : 36;
    // a branch is a list of [x, y, width]; it wanders, thins out and splits
    const grow = (x, y, a, len, w, depth, from, end = 0.35, wob = 0.05) => {
      const p = [[x, y, w]]; let turn = 0; const k = floor(len / 4); for (let i = 1; i <= k; i++) { turn = turn * 0.93 + (rnd() - 0.5) * wob; a += turn; x += 4 * cos(a); y += 4 * sin(a); p.push([x, y, mix(w, w * 0.5 + end, i / k)]); }
      const L = { p, from, d0: 0 }; lines.push(L); if (depth) { const s = from && from.main ? 0.2 : 0.3 + rnd() * 0.22, q = p[k][2], z = from && from.main ? 0.2 : 0.55 - s * 0.2; grow(x, y, a + s, len * (0.62 + rnd() * 0.25), q, depth - 1, L, end, wob); grow(x, y, a - z, len * (0.62 + rnd() * 0.25), q, depth - 1, L, end, wob); } return L;
    };
    const u = small ? 0.62 : 1; for (const a of small ? [-2.5, 2.75, 2.0, 1.25, -1.7] : [-2.65, 2.75, 1.95, -1.9, -1.05, 1.1]) grow(sx + R * 0.8 * cos(a), sy + R * 0.8 * sin(a), a, (small ? 27 : 60) + rnd() * (small ? 9 : 16), 9 * u, 2, null);
    const dend = lines.length, ax = [], ex = small ? W * 0.76 : W * 0.8; for (let x = sx + R * 0.7; x <= ex; x += 4) { const q = (x - sx) / (ex - sx); ax.push([x, sy + (small ? 10 : 20) * sin(q * 5.2) * q ** 0.5, mix(9, 5.5, min(1, q * 5)) * u]); }
    const axon = { p: ax, from: null, main: 1 }; lines.push(axon); const E = ax[ax.length - 1]; for (const a of [-0.95, -0.32, 0.32, 0.95]) grow(E[0], E[1], a, (small ? 30 : 72) + rnd() * (small ? 8 : 18), 5 * u, 1, axon, 0.8, 0.012);
    lines.forEach((L) => { L.d0 = L.from ? L.from.d0 + L.from.p.length * 4 : 0; }); const total = max(...lines.slice(dend).map((L) => L.d0 + L.p.length * 4)), node = small ? 44 : 74;
    return (t) => {
      const wave = ((t * 78) % (total + 170)) - 60, body = R * (1 + 0.012 * sin(t * 0.8));
      ball(0, sx, sy, 30, body, K, { gap: 4.2, size: 0.95, o: 0.85, turn: t * 0.03 }); const nr = R * 0.45, k = floor((TAU * nr) / 3.4); hide(sx, sy, 66, nr); for (let j = 0; j < k; j++) dot(sx + nr * cos((j / k) * TAU), sy + nr * sin((j / k) * TAU), 68, 1.2, BLUE); const f = floor(nr * nr / 6); for (let j = 0; j < f; j++) { const q = nr * 0.86 * sqrt((j + 0.5) / f), a = j * 2.39996; dot(sx + q * cos(a), sy + q * sin(a), 68, 0.95, BLUE, 0.85); }
      lines.forEach((L, li) => {
        const out = li >= dend, P = L.p;
        for (let i = 0; i < P.length; i++) {
          const [x0, y0, w] = P[i], [xa, ya] = P[max(0, i - 1)], [xb, yb] = P[min(P.length - 1, i + 1)], l = hypot(xb - xa, yb - ya) || 1, nx = -(yb - ya) / l, ny = (xb - xa) / l, d = L.d0 + i * 4, sw = small ? 1 : 1.8, y = y0 + sw * sin(t * 0.35 + x0 * 0.012), x = x0, o = clear(x, y);
          let myelin = 0; if (L.main) { const q = (i * 4) % node, a = q / node; myelin = i > 6 && i < P.length - 5 ? step(0.02, 0.13, a) * step(0.98, 0.87, a) : 0; }
          const on = out ? exp(-(((d - wave) / 17) ** 2)) : 0, wd = w + myelin * (small ? 5 : 8.5), rows = max(1, floor((wd * 2) / 3.7)); hide(x, y, L.main ? 12 : 2, wd * 0.9);
          for (let r = 0; r <= rows; r++) { const e = rows ? (r / rows) * 2 - 1 : 0, edge = r === 0 || r === rows; if (!edge && (i + r) & 1) continue; const size = edge ? 1.12 : 0.62 + 0.5 * cl(0.4 + 0.6 * e); dot(x + nx * e * wd, y + ny * e * wd, L.main ? 14 : 4, size * (1 + 0.5 * on), on > 0.25 ? PINK : myelin > 0.4 ? ORG : K, o * (edge ? 0.95 : 0.7)); }
        }
        if (out && !L.main && !lines.some((q) => q.from === L)) { const [x, y0] = P[P.length - 1], y = y0 + (small ? 1 : 1.8) * sin(t * 0.35 + x * 0.012), d = L.d0 + P.length * 4, on = exp(-(((d - wave) / 26) ** 2)), r = small ? 5 : 7.5; ball(0, x, y, 20, r, on > 0.3 ? PINK : TEAL, { gap: 2.7, size: 1.05 });
          const go = (wave - d) / 60; if (go > 0 && go < 2.2) for (let j = 0; j < 12; j++) { const a = j * 2.4 + d, q = r + 4 + go * (8 + (j % 4) * 5); dot(x + q * cos(a * 0.35 - 1.1), y + q * sin(a * 0.35 - 1.1), 20, 1.3, PINK, cl(2.2 - go)); } }
      });
    };
  },
  // two atoms share their electrons and become a molecule
  join({ W, H, small, clear }) {
    const cx = small ? W / 2 : W * 0.66, cy = small ? H * 0.635 : H * 0.5, a0 = small ? 23 : min(H * 0.125, 40), M = small ? 6 : 7;
    const levels = Array.from({ length: M }, (_, i) => exp(-0.55 - i * 0.62));
    return (t) => {
      const g = (t / 16) % 1, c = g < 0.4 ? step(0, 0.4, g) : g < 0.72 ? 1 : 1 - step(0.72, 1, g), d = mix(small ? 4.1 : 5.6, 1.15, c) * a0 + 2 * sin(t * 1.3) * c, sh = c * c;
      const den = (x, y) => { const p = exp(-hypot(x + d, y) / a0 / 1.15), q = exp(-hypot(x - d, y) / a0 / 1.15); return p + q; };
      levels.forEach((lv, k) => {
        const base = -Math.log(lv) * a0 * 1.15, w = k / (M - 1), gap = small ? 4 : 4.4, put = (x, y) => { for (const s of [-1, 1]) for (const v of [-1, 1]) { const X = cx + s * x, Y = cy + v * y; dot(X, Y, 0, mix(1.55, 0.95, w) * (1 + (0.16 * v * y) / base), k < M - 3 ? BLUE : K, mix(1, 0.5, w) * clear(X, Y)); } };
        const line = []; let L = 0;
        for (let i = 0; i <= 150; i++) {
          const a = (i / 150) * PI, X = cos(a), Y = sin(a), wall = X < 0 ? d / -X : 1e9; let lo = 0, hi = min(base * 2.6, wall); const open = den(d + X * hi, Y * hi) > lv;
          if (open) lo = hi; else for (let q = 0; q < 15; q++) { const m = (lo + hi) / 2; if (den(d + X * m, Y * m) > lv) lo = m; else hi = m; }
          let x = d + X * lo, y = Y * lo; if (open) { let p = 0, q = y + base * 2; for (let k = 0; k < 16; k++) { const m = (p + q) / 2; if (den(0, m) > lv) p = m; else q = m; } x = 0; y = p; } // both halves meet here
          if (i) L += hypot(x - line[i - 1][0], y - line[i - 1][1]); line.push([x, y, L]); if (open) break;
        }
        // half a step at both ends, so the mirrored halves join without a gap
        const n = max(1, Math.round(L / gap)); for (let j = 0, i = 1; j < n; j++) { const u = ((j + 0.5) * L) / n; while (i < line.length - 1 && line[i][2] < u) i++; const [ax, ay, al] = line[i - 1], [bx, by, bl] = line[i], q = (u - al) / (bl - al || 1); put(mix(ax, bx, q), mix(ay, by, q)); }
      });
      for (const s of [-1, 1]) {
        ball(0, cx + s * d, cy, 30, small ? 6 : 9, s < 0 ? PINK : ORG, { gap: small ? 2.3 : 2.8, size: 1.15, turn: t * 0.2 });
      }
      // the shared electrons gather between the two
      const f = 90; for (let i = 0; i < f; i++) { const w = i * 2.39996, q = sqrt((i + 0.5) / f), x = q * cos(w) * d * 0.62, y = q * sin(w) * a0 * 0.62; dot(cx + x + 1.6 * sin(t + i), cy + y + 1.6 * cos(t * 0.9 + i * 2), 1, 1.15, PINK, sh * (1 - 0.45 * q)); }
    };
  },
};
const { ceil } = Math;

// ---------- running it
if (gl) {
  const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, '#version 300 es\nprecision highp float;' + s); gl.compileShader(o); gl.attachShader(prog, o); }, prog = gl.createProgram();
  sh(gl.VERTEX_SHADER, 'in vec2 q;in vec4 a;in vec2 b;uniform vec2 R;uniform float d;out vec2 p;flat out float c,al,r;void main(){r=a.w*d;p=q*(r+1.);c=b.x;al=b.y;vec2 s=(a.xy*d+p)/R*2.-1.;gl_Position=vec4(s.x,-s.y,-a.z*.002,1);}');
  sh(gl.FRAGMENT_SHADER, 'in vec2 p;flat in float c,al,r;out vec4 o;void main(){float e=clamp(r-length(p)+.5,0.,1.);int k=int(c+.5);if(k==5){if(e<.5)discard;o=vec4(1);return;}if(e<.01)discard;o=vec4(k==1?vec3(.90,.07,.42):k==2?vec3(.07,.27,.86):k==3?vec3(.96,.48,.0):k==4?vec3(.0,.56,.47):vec3(0),e*al);}');
  ['q', 'a', 'b'].forEach((k, i) => gl.bindAttribLocation(prog, i, k)); gl.linkProgram(prog); gl.useProgram(prog);
  const uR = gl.getUniformLocation(prog, 'R'), ud = gl.getUniformLocation(prog, 'd'), quad = gl.createBuffer(), data = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, data); for (const [i, s, o] of [[1, 4, 0], [2, 2, 16]]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, s, gl.FLOAT, false, 28, o); gl.vertexAttribDivisor(i, 1); }
  gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.clearColor(1, 1, 1, 1);
  const calm = matchMedia('(prefers-reduced-motion:reduce)').matches, h1 = canvas.parentNode.querySelector('h1'), button = canvas.parentNode.querySelector('button'), START = +canvas.dataset.t || 0;
  let draw, d = 1, time = START, last = 0, on = !calm, see = true, busy = 0, width = 0;
  const frame = (now) => {
    busy = 0; if (now - last < 30 && last) return ask(); if (last) time += min(0.1, (now - last) / 1000); last = now; n = m = 0; draw(time);
    gl.depthMask(true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.bufferData(gl.ARRAY_BUFFER, hid.subarray(0, m * 7), gl.STREAM_DRAW); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, m);
    gl.depthMask(false); gl.bufferData(gl.ARRAY_BUFFER, buf.subarray(0, n * 7), gl.STREAM_DRAW); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n); if (on && see) ask(); else last = 0;
  }, ask = () => { if (!busy) busy = requestAnimationFrame(frame); };
  const lay = () => {
    const W = canvas.clientWidth, H = canvas.clientHeight; if (!W || (W === width && canvas.height === Math.round(H * d))) return; width = W; d = min(devicePixelRatio || 1, 2.5); canvas.width = Math.round(W * d); canvas.height = Math.round(H * d);
    gl.viewport(0, 0, canvas.width, canvas.height); gl.uniform2f(uR, canvas.width, canvas.height); gl.uniform1f(ud, d);
    // nothing is drawn over the title
    const o = canvas.getBoundingClientRect(), b = h1.getBoundingClientRect(), x = b.left - o.left + b.width / 2, y = b.top - o.top + b.height / 2, hw = b.width / 2 + 12, hh = b.height / 2, clear = (u, v) => { const p = max(0, abs(u - x) - hw), q = max(0, abs(v - y) - hh); return step(2, W < 761 ? 16 : 70, hypot(p, q)); };
    draw = art[canvas.dataset.band]({ W, H, small: W < 761, clear, now: +canvas.dataset.now, all: +canvas.dataset.all }); last = 0; ask();
  };
  new ResizeObserver(lay).observe(canvas); document.fonts?.ready.then(() => { width = 0; lay(); });
  new IntersectionObserver((e) => { see = e[0].isIntersecting; if (see) ask(); }).observe(canvas);
  if (button) button.onclick = () => { on = !on; button.textContent = on ? 'Pause' : 'Play'; if (on) ask(); };
  canvas.addEventListener('webglcontextlost', (e) => e.preventDefault()); canvas.addEventListener('webglcontextrestored', () => location.reload());
  window.band = { at: (t) => { on = false; time = t; last = 0; ask(); }, count: () => [n, m] };
}
