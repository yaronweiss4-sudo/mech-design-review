#!/usr/bin/env python3
"""Turn existing 3D geometry into parts.js for the review page. The source files are only read.

  python3 to_parts.py model.step -o PROJECT/parts.js            STEP, GLB, OBJ, 3MF, or a folder of STL files
  python3 to_parts.py simulation.html -o PROJECT/parts.js       a three.js simulation, opened in a headless browser
Options: --scale 1000 (source unit to mm; simulations are usually in metres), --wait 4 (seconds to let a simulation build),
         --max-tri 400000 (total triangles kept), --no-drive (do not press the simulation's own controls),
         --max-size 9000, --skip REGEX, --only REGEX (leave out ground, buildings, trees and other scenery by size in mm or by name).
Prints every part with its size, centre and volume: check two known dimensions before using the model.
For a simulation it also writes PROJECT/simulation.txt: the text on the page, its controls, and what each control moves and how far.
Needs: pip install trimesh cascadio numpy fast-simplification; for HTML also playwright and Chrome."""
import argparse, base64, glob, json, os, re, shutil, sys, time
import numpy as np
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8', errors='replace')    # Windows consoles default to a local code page
def from_mesh(path):
    import trimesh
    out = []; files = sorted(glob.glob(path+'/*.[sS][tT][lL]')) if os.path.isdir(path) else [path]
    if not files: sys.exit('no STL files in the folder')
    for f in files:
        sc = trimesh.load(f); base = os.path.splitext(os.path.basename(f))[0]
        if isinstance(sc, trimesh.Trimesh): out.append((base, None, sc.vertices, sc.faces)); continue
        for node in sc.graph.nodes_geometry:
            T, gname = sc.graph[node]; m = sc.geometry[gname]; v = trimesh.transform_points(m.vertices, T)
            try: c = '#%02x%02x%02x' % tuple(int(x) for x in m.visual.main_color[:3]) if hasattr(m.visual, 'main_color') else '#%02x%02x%02x' % tuple(int(x) for x in m.visual.material.main_color[:3])
            except Exception: c = None
            out.append((gname if len(gname) > 1 else str(node), c, v, m.faces))
    return out
NM = r'''const nm=(o,s)=>{const q=[];for(let p=o;p&&p!==s;p=p.parent)q.unshift(p.name||(p.parent?p.parent.children.indexOf(p):0));return q.join('/')+(o.name?'':' '+(o.geometry.type||'mesh').replace('BufferGeometry','Mesh').replace('Geometry',''))};'''
JS = '()=>{'+NM+r'''const out=[];for(const s of window.__scenes||[]){s.updateMatrixWorld(true);s.traverse(o=>{if(!o.isMesh||!o.geometry||!o.geometry.attributes||!o.geometry.attributes.position)return;let v=true;for(let p=o;p;p=p.parent)if(!p.visible)v=false;
const g=o.geometry,a=g.attributes.position,n=o.isInstancedMesh?o.count:1,mat=[].concat(o.material)[0]||{},col=mat.color?'#'+mat.color.getHexString():null;
for(let k=0;k<n;k++){let M=o.matrixWorld.elements;if(o.isInstancedMesh){const I=o.instanceMatrix.array.subarray(k*16,k*16+16),R=new Float64Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++){let t=0;for(let i=0;i<4;i++)t+=M[i*4+r]*I[c*4+i];R[c*4+r]=t}M=R}
const P=new Array(a.count*3);for(let i=0;i<a.count;i++){const x=a.getX(i),y=a.getY(i),z=a.getZ(i);P[i*3]=M[0]*x+M[4]*y+M[8]*z+M[12];P[i*3+1]=M[1]*x+M[5]*y+M[9]*z+M[13];P[i*3+2]=M[2]*x+M[6]*y+M[10]*z+M[14]}
out.push({n:nm(o,s),c:col,v,P,I:g.index?Array.from(g.index.array):null})}})}return out}'''
SNAP = '()=>{'+NM+r'''const o=[];for(const s of window.__scenes||[]){s.updateMatrixWorld(true);s.traverse(m=>{if(!m.isMesh||!m.geometry||!m.geometry.attributes||!m.geometry.attributes.position)return;if(!m.geometry.boundingSphere)m.geometry.computeBoundingSphere();const c=m.geometry.boundingSphere.center,e=m.matrixWorld.elements,l=[0,4,8].map(i=>Math.hypot(e[i],e[i+1],e[i+2])||1);
let v=true;for(let p=m;p;p=p.parent)if(!p.visible)v=false;o.push([nm(m,s),e[0]*c.x+e[4]*c.y+e[8]*c.z+e[12],e[1]*c.x+e[5]*c.y+e[9]*c.z+e[13],e[2]*c.x+e[6]*c.y+e[10]*c.z+e[14],e[0]/l[0],e[1]/l[0],e[2]/l[0],e[4]/l[1],e[5]/l[1],e[6]/l[1],l[0],l[1],l[2],v?1:0])})}return o}'''
CTRL = r'''()=>{const t=e=>{const l=e.labels&&e.labels[0]||e.closest('label')||e.previousElementSibling||e.parentElement;return (e.getAttribute('aria-label')||e.innerText||l&&l.innerText||e.id||'').replace(/\s+/g,' ').trim().slice(0,70)};return [...document.querySelectorAll('button,[role=button],input[type=range],input[type=checkbox],select')].filter(e=>!e.disabled&&e.getClientRects().length).map((e,i)=>{e.dataset.tp=i;return {i,k:e.matches('input[type=range]')?'slider':e.matches('select')?'select':'button',t:t(e),min:e.min,max:e.max,v:e.value}})}'''
SET = '([i,v])=>{const e=document.querySelector(`[data-tp="${i}"]`);if(!e)return;e.value=v;e.dispatchEvent(new Event("input",{bubbles:true}));e.dispatchEvent(new Event("change",{bubbles:true}))}'
def moved(snaps, k, ignore=()):
    """what moved over a list of snapshots, parts with the same motion grouped -> lines, names"""
    D = {}
    for q in snaps:
        for row in q: D.setdefault(row[0], []).append(row[1:])
    out = {}
    for name, q in D.items():
        if name in ignore or len(q) < 2: continue
        q = np.array(q, float); d = (q[:, :3].max(0)-q[:, :3].min(0))*k; ang = np.degrees(np.arccos(np.clip(np.minimum(q[:, 3:6]@q[0, 3:6], q[:, 6:9]@q[0, 6:9]), -1, 1))).max(); sc = (q[:, 9:12].max(0)/np.maximum(q[:, 9:12].min(0), 1e-9)).max(); vis = q[:, 12].min() != q[:, 12].max()
        if d.max() < 1 and ang < .5 and sc < 1.01 and not vis: continue
        out.setdefault((tuple(np.round(d, -1 if d.max() > 200 else 0)), round(ang), round(sc, 1) if sc >= 1.01 else 0, vis), []).append(name)
    L = []
    for (d, a, sc, vis), u in sorted(out.items(), key=lambda q: -max(q[0][0])-q[0][1])[:10]: L.append('    travel x %g  y %g  z %g mm, turn %g deg%s%s: %s' % (*d, a, ', stretches x%g' % sc if sc else '', ', appears or disappears' if vis else '', ', '.join(u[:4])+(' and %d more' % (len(u)-4) if len(u) > 4 else '')))
    if len(out) > 10: L.append('    and %d smaller motions' % (len(out)-10))
    return L, {n for u in out.values() for n in u}
def from_html(path, wait, k=1000, drive=True, budget=90):
    """Finds the scenes through three.js's own devtools hook, so it works with script tags and with modules."""
    global SIMTEXT
    from playwright.sync_api import sync_playwright
    import subprocess, tarfile, tempfile, http.server, threading, functools, urllib.parse
    root = os.path.dirname(os.path.abspath(path)); H = functools.partial(type('Q', (http.server.SimpleHTTPRequestHandler,), dict(log_message=lambda *a: None)), directory=root)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    def local(url):                                                            # three.js from npm when the CDN is not reachable
        m = re.search(r'three@(?:v)?([\d.]+)/(.+?)(?:\?.*)?$', url) or re.search(r'three\.js/(?:r|0\.)(\d+)(?:\.\d+)?/(.+?)(?:\?.*)?$', url)
        if not m: return None
        v, f = m.groups(); v = v if v.count('.') == 2 else '0.%s.0' % v.split('.')[-1]; f = 'build/'+f if '/' not in f else f; d = os.path.join(tempfile.gettempdir(), 'three-src-'+v)
        if not os.path.isdir(d+'/package'):
            os.makedirs(d, exist_ok=True); r = subprocess.run([shutil.which('npm') or 'npm', 'pack', 'three@'+v, '--silent'], cwd=d, capture_output=True, text=True, timeout=180)
            if r.returncode: return None
            with tarfile.open(glob.glob(d+'/*.tgz')[0]) as t: t.extractall(d, filter='data')
        p = os.path.realpath(os.path.join(d, 'package', f)); return p if p.startswith(os.path.realpath(d)) and os.path.isfile(p) else None
    def route(r):
        u = r.request.url
        if u.startswith('http://127.0.0.1') or u.startswith(('data:', 'blob:')): return r.continue_()
        try: p = local(u) if 'three' in u else None
        except Exception as e: p = None; print('warning: three.js from npm failed (%s), trying the network' % str(e)[:80])
        if p: return r.fulfill(path=p, content_type='text/javascript', headers={'Access-Control-Allow-Origin': '*'})
        try: r.continue_()
        except Exception: r.abort()
    exe = next((p for p in map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser', 'chrome')) if p), None)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=exe, args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); g = b.new_page(); g.route('**/*', route)
        g.add_init_script("window.__scenes=[];const h=new EventTarget();h.addEventListener('observe',e=>{if(e.detail&&e.detail.isScene)window.__scenes.push(e.detail)});window.__THREE_DEVTOOLS__=h;")
        errs = []; g.on('pageerror', lambda e: errs.append(str(e))); g.goto('http://127.0.0.1:%d/%s' % (srv.server_port, urllib.parse.quote(os.path.basename(path)))); g.wait_for_timeout(int(wait*1000)); q = g.evaluate(JS); T = ['TEXT ON THE PAGE', g.evaluate("document.body.innerText").strip()[:12000], '', 'CONTROLS AND WHAT THEY MOVE (distances of part centres, from a slowed-down browser: use for strokes, not for speeds)']
        def sample(sec, first=None):
            out = [first] if first else []
            for _ in range(max(2, int(sec/.15))): out.append(g.evaluate(SNAP)); g.wait_for_timeout(150)
            return out
        if q and drive:
            t0 = time.time(); own, idle = moved(sample(4), k); T += ['  on its own, 4 s'] + (own or ['    nothing moves']); C = g.evaluate(CTRL); T.append('  %d controls. What already moves on its own is left out below.' % len(C))
            for c in C:
                if time.time()-t0 > budget: T.append('  stopped after %d s: "%s" and the controls after it were not tried' % (budget, c['t'])); break
                try:
                    s0 = g.evaluate(SNAP)
                    if c['k'] == 'slider':
                        S = [s0]
                        for v in (c['min'], c['max'], c['v']): g.evaluate(SET, [c['i'], v]); S += sample(.45)
                        T.append('  slider "%s" %s..%s, now %s' % (c['t'], c['min'], c['max'], c['v']))
                    elif c['k'] == 'select': T.append('  select "%s", not tried' % c['t']); continue
                    else:
                        if re.search('download|fullscreen|share|print|הורד|שתף|הדפס|מסך מלא', c['t'], re.I): continue
                        g.evaluate('i=>{const e=document.querySelector(`[data-tp="${i}"]`);if(e)e.click()}', c['i']); S = sample(2, s0); T.append('  button "%s"' % c['t'])
                    T += moved(S, k, idle)[0] or ['    nothing new moves']
                except Exception as e: T.append('  "%s": %s' % (c['t'], str(e)[:80]))
        SIMTEXT = '\n'.join(T); b.close(); srv.shutdown()
    if not q: sys.exit('no three.js scene was found. Page errors: %s' % errs[:3])
    hid = sum(not m['v'] for m in q); 
    if hid: print(f'{hid} hidden meshes were left out')
    return [(m['n'], m['c'], np.array(m['P'], float).reshape(-1, 3), (np.array(m['I']) if m['I'] else np.arange(len(m['P'])//3)).reshape(-1, 3)) for m in q if m['v'] and len(m['P']) >= 9]
SIMTEXT = ''
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('src'); ap.add_argument('-o', default='parts.js'); ap.add_argument('--scale', type=float); ap.add_argument('--wait', type=float, default=4); ap.add_argument('--max-tri', type=int, default=400000); ap.add_argument('--no-drive', action='store_true'); ap.add_argument('--skip'); ap.add_argument('--only'); ap.add_argument('--max-size', type=float); a = ap.parse_args()
    html = a.src.lower().endswith(('.html', '.htm')); L = from_html(a.src, a.wait, a.scale or 1000, not a.no_drive) if html else from_mesh(a.src)
    k = a.scale if a.scale else 1000 if html or a.src.lower().endswith(('.step', '.stp', '.glb', '.gltf')) else 1    # these formats arrive in metres
    print('%-46s %8s x %8s x %8s   at %8s %8s %8s   %9s' % ('part (mm)', 'x', 'y', 'z', 'x', 'y', 'z', 'dm3')); seen = {}; out = []; tot = sum(len(f) for *_, f in L); red = min(1, a.max_tri/max(1, tot))
    big = 0
    for n, c, v, f in L:
        v = np.asarray(v, float)*k; f = np.asarray(f)
        if a.skip and re.search(a.skip, n) or a.only and not re.search(a.only, n) or a.max_size and np.ptp(v, axis=0).max() > a.max_size: big += 1; continue
        if red < 1 and len(f) > 300:
            try:
                import fast_simplification; v, f = fast_simplification.simplify(v.astype('float32'), f.astype('int32'), target_reduction=1-red); v = np.asarray(v, float)
            except ImportError: print('warning: pip install fast-simplification to reduce the model')
        if len(f) == 0: continue
        used, f = np.unique(f, return_inverse=True); v = v[used]; f = f.reshape(-1)
        seen[n] = seen.get(n, 0)+1; name = n if seen[n] == 1 else f'{n} #{seen[n]}'; lo = v.min(0); sp = np.maximum(v.max(0)-lo, 1e-6); q = np.round((v-lo)/sp*65535).astype('<u2'); w = 4 if len(v) > 65535 else 2
        out.append(dict(n=name, c=c or 'steel', lo=[round(float(x), 3) for x in lo], sp=[round(float(x), 3) for x in sp], p=base64.b64encode(q.tobytes()).decode(), i=base64.b64encode(f.astype('<u4' if w == 4 else '<u2').tobytes()).decode(), w=w))
        t = v[f.reshape(-1, 3)]-v.mean(0); vol = abs(np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum())/6e6
        print('%-46s %8.1f x %8.1f x %8.1f   at %8.1f %8.1f %8.1f   %9.3f' % (name[:46], *sp, *(lo+sp/2), vol))
    if not out: sys.exit('no geometry found')
    
    if big: print(big, 'parts left out by the filters')
    A = np.array([q['lo'] for q in out]); B = A+np.array([q['sp'] for q in out]); print(f'{len(out)} parts, {tot} triangles, overall size {np.round(B.max(0)-A.min(0), 1)} mm. Check this size: if it is wrong, use --scale.')
    os.makedirs(os.path.dirname(os.path.abspath(a.o)), exist_ok=True); open(a.o, 'w').write('window.PARTS='+json.dumps(out, separators=(',', ':'))+';\n'); print(f'wrote {a.o} ({os.path.getsize(a.o)/1e6:.2f} MB)')
    if html: p = os.path.join(os.path.dirname(os.path.abspath(a.o)), 'simulation.txt'); open(p, 'w', encoding='utf8').write(SIMTEXT); print('wrote', p)
if __name__ == '__main__': main()
