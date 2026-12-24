#!/usr/bin/env python3
"""Validate a review project and bundle it into one self-contained HTML page.

  python3 build_page.py PROJECT_DIR -o review.html [--cdn] [--force]

PROJECT_DIR holds project.js, and optionally parts.js (from to_parts.py) and cases.json (from calc.py).
--cdn links three.js instead of embedding it (smaller file, needs internet). --force builds despite errors.
"""
import argparse, json, os, re, shutil, subprocess, sys, tarfile, tempfile, glob
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8', errors='replace')    # Windows consoles default to a local code page
HERE = os.path.dirname(os.path.abspath(__file__)); PAGE = os.path.join(HERE, '..', 'assets', 'page'); V = '0.128.0'
CDN = ['https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js', f'https://cdn.jsdelivr.net/npm/three@{V}/examples/js/controls/OrbitControls.js']
CHECK = r'''
const fs=require('fs'),vm=require('vm'),dir=process.argv[2],E=[],W=[],I=[];
const w={};w.window=w;w.Math=Math;w.console=console;w.fmt=(v,d=1,u='')=>{if(!isFinite(v))throw new Error('fmt got '+v);return '[['+v.toFixed(d)+u+']]'};w.grade=(v,g,o)=>v>=g?'p':o!==undefined&&v>=o?'u':'f';
vm.createContext(w);vm.runInContext(fs.readFileSync(dir+'/project.js','utf8'),w);let parts=[];if(fs.existsSync(dir+'/parts.js')){vm.runInContext(fs.readFileSync(dir+'/parts.js','utf8'),w);parts=w.PARTS}
const P=w.PROJECT;if(!P){console.log(JSON.stringify({E:['project.js does not set window.PROJECT']}));process.exit()}
const A=P.assemblies||{},ids=Object.keys(A),ov=ids[0],S=['f','u','p','n'],he=(P.lang||'he')==='he';
for(const k of['name','title','intro','rev'])if(!P[k])E.push('missing '+k);
const keys=new Set(),seen=new Set();const use=(n,a,k)=>{if(a&&!A[a])E.push(`part "${n}": unknown assembly "${a}"`);if(a)seen.add(a);if(k)keys.add(k)};
for(const q of P.parts||[]){const r=(P.assign||[]).find(r=>r.match.test(q.n))||{};use(q.n,q.asm||r.asm,q.key||r.key)}let loose=0;for(const q of parts){const r=(P.assign||[]).find(r=>r.match.test(q.n));if(!r)loose++;else if(!r.skip)use(q.n,r.asm,r.key)}
if(!(P.parts||[]).length&&!parts.length)E.push('no geometry: project.js parts is empty and there is no parts.js');if(loose)W.push(`${loose} of ${parts.length} imported parts match no assign rule and show under "${A[ov]}"`);
for(const a of ids){if(!P.checks.some(c=>c.a===a))E.push(`assembly "${a}" has no check: add checks, or one with status n`);if(a!==ov&&!seen.has(a))W.push(`assembly "${a}" has no parts in the model`)}
P.checks.forEach((c,i)=>{const n=`check ${i+1} "${c.t}"`;if(!A[c.a])E.push(n+': unknown assembly '+c.a);if(!S.includes(c.st))E.push(n+': status must be f, u, p or n');for(const k of['t','crit','res'])if(!c[k])E.push(n+': missing '+k);if(c.st!=='n'&&!c.how)E.push(n+': missing how (the reader cannot trust a result without its method)');if('fu'.includes(c.st)&&!c.fix)E.push(n+': a failed or uncertain check needs fix (a change, or what would settle it)');if('up'.includes(c.st)&&!c.lim)E.push(n+': missing lim (what the estimate leaves out)');if(he&&/^[\[\sA-Za-z0-9]/.test(c.t))W.push(n+': a Hebrew title should start with a Hebrew word')});
const bad=new Set(P.checks.filter(c=>c.st==='f').map(c=>c.a)),fx=new Set((P.fixes||[]).map(f=>f.a));for(const a of bad)if(!fx.has(a))E.push(`assembly "${a}" has a failed check but nothing in fixes`);for(const f of P.fixes||[])if(!A[f.a])E.push('fix with unknown assembly: '+f.t);
const Q=P.questions||[],open=P.checks.filter(c=>'un'.includes(c.st)).length;if(open&&!Q.length)E.push(`${open} checks are uncertain or not checked, but questions is empty: ask for what would settle them`);if(Q.length>7)E.push(`${Q.length} questions: keep the 7 that change the most`);
Q.forEach((q,i)=>{const n=`question ${i+1}`;for(const k of['q','why','find'])if(!q[k])E.push(n+': missing '+k);if(q.a&&!A[q.a])E.push(n+': unknown assembly '+q.a);if(q.options&&(q.options.length<2||q.options.some(o=>!Array.isArray(o)||!o[0]||!o[1])))E.push(n+': options needs at least 2 pairs of [answer, what it changes]');if(he&&/^[\[\sA-Za-z0-9]/.test(q.q||''))W.push(n+': should start with a Hebrew word')});
if(!(P.notes||[]).length)E.push('notes is empty: state that results are estimates and need a qualified engineer');
if(!P.checks.some(c=>c.st==='n'))W.push('no check has status n: a review that left nothing unchecked is rare, list what was not covered');
let txt='';JSON.stringify([P.title,P.intro,P.checks,P.fixes,P.notes,P.questions],(k,v)=>{if(typeof v==='string')txt+=v+' ';return v});if((txt.match(/\[\[/g)||[]).length!==(txt.match(/\]\]/g)||[]).length)E.push('unbalanced [[ ]]');
const M=new Proxy({},{get:(_,k)=>k==='bend'?(key,o)=>{if(!keys.has(key))throw new Error('bend: no parts with key '+key);return()=>[0,0,0]}:(key)=>{if(['rot','move','scale','show','aim','tint'].includes(k)&&!keys.has(key))throw new Error(k+': no parts with key '+key)}});
const cases=fs.existsSync(dir+'/cases.json')?JSON.parse(fs.readFileSync(dir+'/cases.json')):[];
for(const[id,s]of Object.entries(P.sims||{})){if(!A[id]){E.push('sim for unknown assembly '+id);continue}
 const d={};for(const c of s.controls){d[c.id]=c.value;if(c.value<c.min||c.value>c.max)E.push(`sim ${id}: default of ${c.id} is outside its range`)}
 const togs=[{}].concat((s.toggles||[]).map(t=>({[t.id]:true}))),sets=[d];for(const c of s.controls)sets.push({...d,[c.id]:c.min},{...d,[c.id]:c.max});sets.push(Object.fromEntries(s.controls.map(c=>[c.id,c.min])),Object.fromEntries(s.controls.map(c=>[c.id,c.max])));
 for(const t of togs)for(const v of sets){try{const r=s.calc({...v},t),q=s.verdict(r,v,t);if(!q||!S.includes(q[0]))throw new Error('verdict must return [status, text]');for(const o of s.readouts(r,v,t))if(o[2]&&!S.includes(o[2]))throw new Error('bad readout status '+o[2]);const ch=s.chart&&s.chart(v,t,r);if(ch)for(const y of ch.series)if(y.y.length!==ch.x.length||y.y.some(z=>!isFinite(z)))throw new Error('chart series "'+y.name+'" has a bad value or length');if(s.pose)s.pose(M,r,v,t,0)}catch(e){E.push(`sim ${id} at ${JSON.stringify(v)} ${JSON.stringify(t)}: ${e.message}`);break}}
 if(!cases.some(c=>c.sim===id))W.push(`sim ${id} has no case in cases.json: its JavaScript was not compared with the calculation`)}
let ok=0;for(const c of cases){const s=(P.sims||{})[c.sim];if(!s){E.push('case for unknown sim '+c.sim);continue}const v={};s.controls.forEach(k=>v[k.id]=k.value);Object.assign(v,c.set);const r=s.calc(v,c.toggles||{});for(const[k,x]of Object.entries(c.expect)){const y=r[k];if(!(Math.abs(y-x)<=(c.tol||.02)*Math.max(1e-6,Math.abs(x))))E.push(`page and calculation disagree: ${c.sim} ${JSON.stringify(c.set)} ${k} is ${y} on the page, ${x} in calc`);else ok++}}
const n={};P.checks.forEach(c=>n[c.st]=(n[c.st]||0)+1);I.push(`checks: ${P.checks.length} (f ${n.f||0}, u ${n.u||0}, p ${n.p||0}, n ${n.n||0}), sims: ${Object.keys(P.sims||{}).length}, questions: ${Q.length}, values matched with calc: ${ok}, imported parts: ${parts.length}`);
console.log(JSON.stringify({E,W,I,name:P.name,lang:P.lang||'he'}));
'''
def three():
    """three.js files from the npm package, cached. None when npm is not reachable."""
    d = os.path.join(tempfile.gettempdir(), 'three-'+V)
    want = [os.path.join(d, 'package', p) for p in ('build/three.min.js', 'examples/js/controls/OrbitControls.js')]
    if not all(map(os.path.exists, want)):
        os.makedirs(d, exist_ok=True)
        try:
            subprocess.run([shutil.which('npm') or 'npm', 'pack', 'three@'+V, '--silent'], cwd=d, check=True, capture_output=True, timeout=120)
            with tarfile.open(glob.glob(d+'/three-*.tgz')[0]) as t:
                for m in t.getmembers():
                    if m.isfile() and m.name in ('package/build/three.min.js', 'package/examples/js/controls/OrbitControls.js'):
                        p = os.path.join(d, m.name); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(t.extractfile(m).read())
        except Exception: return None
    return want if all(map(os.path.exists, want)) else None
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('-o', default='review.html'); ap.add_argument('--cdn', action='store_true'); ap.add_argument('--force', action='store_true'); a = ap.parse_args()
    with tempfile.NamedTemporaryFile('w', suffix='.cjs', delete=False, encoding='utf8') as f: f.write(CHECK)
    try: r = subprocess.run(['node', f.name, os.path.abspath(a.dir)], capture_output=True, encoding='utf8')
    except FileNotFoundError: sys.exit('node is required to validate the project')
    finally: os.unlink(f.name)
    if r.returncode or not r.stdout.strip(): sys.exit('project.js does not run:\n'+r.stderr[-1500:])
    q = json.loads(r.stdout.strip().splitlines()[-1])
    for k, t in (('E', 'ERROR'), ('W', 'warning'), ('I', 'info')):
        for m in q.get(k, []): print(f'{t}: {m}')
    if q['E'] and not a.force: sys.exit(1)
    rd = lambda p: open(p, encoding='utf8').read(); tag = lambda s: '<script>\n'+re.sub(r'</(script)', r'<\\/\1', s, flags=re.I)+'\n</script>\n'
    lib = None if a.cdn else three()
    if lib is None and not a.cdn: print('warning: could not fetch three.js, linking to the CDN: the page needs internet')
    h = ''.join(tag(rd(p)) for p in lib) if lib else ''.join(f'<script src="{u}"></script>\n' for u in CDN)
    h += tag(rd(os.path.join(a.dir, 'project.js')))
    if os.path.exists(os.path.join(a.dir, 'parts.js')): h += tag(rd(os.path.join(a.dir, 'parts.js')))
    h += tag(rd(os.path.join(PAGE, 'engine.js'))); t = rd(os.path.join(PAGE, 'index.html')).replace('<!--SCRIPTS-->', h)
    t = re.sub(r'<title>.*?</title>', lambda _: '<title>'+q['name'].replace('<', '')+'</title>', t, count=1)
    if q['lang'] != 'he': t = t.replace('<html lang="he" dir="rtl">', '<html lang="%s" dir="ltr">' % q['lang'], 1)
    open(a.o, 'w', encoding='utf8').write(t); print(f'wrote {a.o} ({os.path.getsize(a.o)/1e6:.1f} MB)')
if __name__ == '__main__': main()
