/* Browser port of scripts/mechcalc.py: the same formulas and names. Units: mm, N, MPa, N*mm, kg. platform/build.py compares it with the Python. */
const MC = (() => {
  const { PI: pi, sqrt, tan, atan, cos, sin, max, min, abs } = Math, g = 9.81, ES = 210000, rad = d => d * pi / 180;
  const rhs = (h, b, t, corners = true) => { const k = corners ? .96 : 1, I = (b * h ** 3 - (b - 2 * t) * (h - 2 * t) ** 3) / 12 * k, Iw = (h * b ** 3 - (h - 2 * t) * (b - 2 * t) ** 3) / 12 * k, Am = (h - t) * (b - t); return { A: (h * b - (h - 2 * t) * (b - 2 * t)) * (corners ? .97 : 1), I, Iw, W: I / (h / 2), Ww: Iw / (b / 2), J: 4 * Am ** 2 * t / (2 * (h - t + b - t)), Wt: 2 * Am * t, h, b }; };
  const tube = (D, d = 0) => { const I = pi * (D ** 4 - d ** 4) / 64; return { A: pi * (D * D - d * d) / 4, I, Iw: I, W: 2 * I / D, Ww: 2 * I / D, J: 2 * I, Wt: 4 * I / D, h: D, b: D }; };
  const plate = (h, b) => { const a = max(h, b), c = min(h, b), J = a * c ** 3 * (1 / 3 - .21 * c / a * (1 - (c / a) ** 4 / 12)); return { A: h * b, I: b * h ** 3 / 12, Iw: h * b ** 3 / 12, W: b * h * h / 6, Ww: h * b * b / 6, J, Wt: J / c, h, b }; };
  const von_mises = (s, t) => sqrt(s ** 2 + 3 * t ** 2);
  const cantilever = (F, L, s, E = ES) => [F * L / s.W, F * L ** 3 / (3 * E * s.I)];
  const simple_beam = (F, L, s, a = L / 2, E = ES) => { const b = L - a; return [F * a * b / L / s.W, F * a * a * b * b / (3 * E * s.I * L)]; };
  const shaft = (M, T, d, fy, Kf = 1) => { const s = von_mises(32 * M * Kf / (pi * d ** 3), 16 * T / (pi * d ** 3)); return [s, fy / s]; };
  const pin_double_shear = (F, d, tm, ts, gap = 0) => [F / (2 * pi * d * d / 4), F * (tm / 8 + ts / 4 + gap / 2) * 32 / (pi * d ** 3), max(F / (d * tm), F / (2 * d * ts))];
  const lug_tearout = (F, t, d, e) => F / (2 * t * (e - d / 2));
  const fillet_weld = (F, L, a, M = 0, h = 0) => sqrt((F / (2 * a * L)) ** 2 + (h ? M / h / (a * L) : 0) ** 2);
  const AS = { 5: 14.2, 6: 20.1, 8: 36.6, 10: 58, 12: 84.3, 14: 115, 16: 157, 20: 245, 24: 353, 30: 561 };
  const bolt = (size, grade = 8.8) => { const q = Math.floor(grade), fy = q * 100 * (grade - q), A = AS[size]; return [A, A * fy, .7 * A * fy * .9]; };
  const buckling = (L, s, fy, K = 1, E = ES) => { const r = sqrt(min(s.I, s.Iw) / s.A), l = K * L / r, lc = pi * sqrt(2 * E / fy); return [l > lc ? pi ** 2 * E * s.A / l ** 2 : s.A * fy * (1 - (l / lc) ** 2 / 2), l]; };
  const natural_freq = d => sqrt(g * 1000 / d) / (2 * pi);
  const bearing_life = (C, P, rpm, roller = false) => (C / P) ** (roller ? 10 / 3 : 3) * 1e6 / (60 * rpm);
  const spring = (d, D, n, G = 81500, F = 0) => { const C = D / d, K = (4 * C - 1) / (4 * C - 4) + .615 / C; return [G * d ** 4 / (8 * D ** 3 * n), F ? K * 8 * F * D / (pi * d ** 3) : null, d * (n + 2)]; };
  const gear_force = (T, d, alpha = 20) => [2 * T / d, 2 * T / d * tan(rad(alpha))];
  const gear_bending = (Ft, b, m, z, K = 1.5) => K * Ft / (b * m * (.484 - 2.87 / z));
  const lead_screw = (F, d2, lead, mu = .12, flank = 15) => { const m = mu / cos(rad(flank)), f = lead / (pi * d2), up = F * d2 / 2 * (f + m) / (1 - m * f); return [up, F * d2 / 2 * (m - f) / (1 + m * f), F * lead / (2 * pi * up)]; };
  const key = (T, d, b, h, L) => [2 * T / d / (b * L), 2 * T / d / (h / 2 * L)];
  const cylinder = (bore, rod, bar) => [bar / 10 * pi * bore ** 2 / 4, bar / 10 * pi * (bore ** 2 - rod ** 2) / 4];
  const rod_buckling = (rod, L, fy = 355, K = 1) => buckling(L, tube(rod), fy, K)[0];
  const drive = (mass, T, r, slope = 0, roll = .05, mu = .5, driven = 1) => { const W = mass * g, c = cos(atan(slope)), need = W * (sin(atan(slope)) + roll * c), Ft = T / r, grip = mu * W * driven * c; return { need, torque_force: Ft, grip, ok: min(Ft, grip) >= need, max_slope: min(Ft, mu * W * driven) / W - roll, hold: W * sin(atan(slope)) }; };
  const sleeve_slide = (W, lever, length, mu) => { const N = W * lever / length; return [W + 2 * mu * N, W - 2 * mu * N, length / (2 * lever)]; };
  const tip_angle = (h, half, off = 0) => atan((half - abs(off)) / h) * 180 / pi;
  const tip_margin = (masses, edge) => { let s = 0, o = 0; for (const [m, x] of masses) x < edge ? s += m * (edge - x) : o += m * (x - edge); return o ? s / o : 99; };
  /* the input is only a simulation, so 'f' needs the whole range to fail (strict=True in Python) */
  const judge = (f, nominal, ranges, limit, sense = 'min') => {
    const ok = v => sense === 'min' ? v >= limit : v <= limit, names = Object.keys(ranges), v0 = f({ ...nominal }), vals = [v0]; let good = 0; const n = 2 ** names.length;
    for (let i = 0; i < n; i++) { const q = { ...nominal }; names.forEach((k, j) => q[k] = ranges[k][i >> j & 1]); const v = f(q); vals.push(v); good += ok(v); }
    const swing = k => abs(f({ ...nominal, [k]: ranges[k][0] }) - f({ ...nominal, [k]: ranges[k][1] })), driver = names.length ? names.reduce((a, b) => swing(b) > swing(a) ? b : a) : null;
    return { value: v0, low: min(...vals), high: max(...vals), limit, status: ok(v0) && good === n ? 'p' : !ok(v0) && !good ? 'f' : 'u', driver };
  };
  return { g, rhs, tube, plate, von_mises, cantilever, simple_beam, shaft, pin_double_shear, lug_tearout, fillet_weld, bolt, buckling, natural_freq, bearing_life, spring, gear_force, gear_bending, lead_screw, key, cylinder, rod_buckling, drive, sleeve_slide, tip_angle, tip_margin, judge };
})();
