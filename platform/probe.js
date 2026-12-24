/* Runs inside the uploaded simulation, in a sandboxed frame, before its own code. READ, SNAP, CTRL and SET come from scripts/to_parts.py. */
(() => {
  const send = (t, d) => parent.postMessage({ tp: t, ...d }, '*'), sleep = ms => new Promise(r => setTimeout(r, ms)), errs = [];
  window.__scenes = []; const hook = new EventTarget(); hook.addEventListener('observe', e => { if (e.detail && e.detail.isScene) window.__scenes.push(e.detail); }); window.__THREE_DEVTOOLS__ = hook;
  addEventListener('error', e => errs.push(e.message || 'did not load: ' + (e.target && (e.target.src || e.target.href) || '')), true); addEventListener('unhandledrejection', e => errs.push(String(e.reason && e.reason.message || e.reason)));
  for (const k of ['localStorage', 'sessionStorage']) { let ok = false; try { ok = !!window[k]; } catch (e) { } if (!ok) { const m = new Map(); try { Object.defineProperty(window, k, { value: { getItem: a => m.has(a) ? m.get(a) : null, setItem: (a, b) => m.set(a, String(b)), removeItem: a => m.delete(a), clear: () => m.clear(), key: i => [...m.keys()][i] ?? null, get length() { return m.size; } } }); } catch (e) { } } }
  window.alert = window.print = () => { }; window.confirm = () => true; window.prompt = () => null;
  const READ = /*READ*/0, SNAP = /*SNAP*/0, CTRL = /*CTRL*/0, SET = /*SET*/0;
  const span = a => Math.max(...a) - Math.min(...a);
  function moved(snaps, ignore) {
    const D = new Map(), out = new Map(), names = new Set(); for (const s of snaps) for (const r of s) { if (!D.has(r[0])) D.set(r[0], []); D.get(r[0]).push(r.slice(1)); }
    for (const [name, q] of D) {
      if (ignore && ignore.has(name) || q.length < 2) continue; const d = [0, 1, 2].map(i => span(q.map(r => r[i])) * 1000), dot = (r, i) => r[i] * q[0][i] + r[i + 1] * q[0][i + 1] + r[i + 2] * q[0][i + 2];
      const ang = Math.max(...q.map(r => Math.acos(Math.max(-1, Math.min(1, dot(r, 3), dot(r, 6)))) * 180 / Math.PI)), sc = Math.max(...[9, 10, 11].map(i => Math.max(...q.map(r => r[i])) / Math.max(1e-9, Math.min(...q.map(r => r[i]))))), vis = q.some(r => r[12] !== q[0][12]);
      if (Math.max(...d) < 1 && ang < .5 && sc < 1.01 && !vis) continue; names.add(name); const big = Math.max(...d) > 200, k = JSON.stringify([d.map(v => big ? Math.round(v / 10) * 10 : Math.round(v)), Math.round(ang), sc >= 1.01 ? +sc.toFixed(1) : 0, vis]); if (!out.has(k)) out.set(k, []); out.get(k).push(name);
    }
    const L = [...out].map(([k, n]) => [JSON.parse(k), n]).sort((a, b) => Math.max(...b[0][0]) + b[0][1] - Math.max(...a[0][0]) - a[0][1]);
    const T = L.slice(0, 10).map(([[d, a, s, v], n]) => `    travel x ${d[0]}  y ${d[1]}  z ${d[2]} mm, turn ${a} deg${s ? ', stretches x' + s : ''}${v ? ', appears or disappears' : ''}: ${n.slice(0, 4).join(', ')}${n.length > 4 ? ` and ${n.length - 4} more` : ''}`); if (L.length > 10) T.push(`    and ${L.length - 10} smaller motions`); return [T, names];
  }
  async function go() {
    let q = []; for (let i = 0; i < 40; i++) { await sleep(400); if (window.__scenes.length) { q = SNAP(); if (q.length) break; } } await sleep(1500);
    if (!q.length) return send('fail', { errs: errs.slice(0, 4), scenes: window.__scenes.length });
    q = READ(); const vis = q.filter(m => m.v && m.P.length >= 9);
    send('geo', { hidden: q.length - vis.length, errs: errs.slice(0, 4), title: document.title, text: (document.body.innerText || '').trim().slice(0, 12000), parts: vis.map(m => ({ n: m.n, c: m.c, P: new Float32Array(m.P), I: m.I ? new Uint32Array(m.I) : null })) });
    const T = [], t0 = performance.now(), sample = async (ms, first) => { const o = first ? [first] : []; for (let t = 0; t < ms; t += 150) { o.push(SNAP()); await sleep(150); } return o; };
    const [own, idle] = moved(await sample(2500)); T.push('  on its own', ...(own.length ? own : ['    nothing moves'])); const C = CTRL();
    for (const c of C) {
      if (performance.now() - t0 > 40000) { T.push(`  stopped at "${c.t}": it and the controls after it were not tried`); break; } send('drive', { i: c.i + 1, of: C.length, t: c.t });
      try {
        const s0 = SNAP(); let S;
        if (c.k === 'slider') { S = [s0]; for (const v of [c.min, c.max, c.v]) { SET([c.i, v]); S.push(...await sample(450)); } T.push(`  slider "${c.t}" ${c.min}..${c.max}, now ${c.v}`); }
        else if (c.k === 'select') { T.push(`  select "${c.t}", not tried`); continue; }
        else { if (/download|fullscreen|share|print|הורד|שתף|הדפס|מסך מלא/i.test(c.t)) continue; const e = document.querySelector(`[data-tp="${c.i}"]`); if (e) e.click(); S = await sample(1800, s0); T.push(`  button "${c.t}"`); }
        const m = moved(S, idle)[0]; T.push(...(m.length ? m : ['    nothing new moves']));
      } catch (e) { T.push(`  "${c.t}": ${String(e).slice(0, 80)}`); }
    }
    send('done', { drive: T.join('\n') });
  }
  addEventListener('load', () => go().catch(e => send('fail', { errs: [String(e), ...errs].slice(0, 4), scenes: window.__scenes.length })));
})();
