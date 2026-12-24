#!/usr/bin/env python3
"""Open a built page in a headless browser and look at it before the user does.

  python3 test_page.py review.html [--out shots] [--view desktop|phone|phone-dark]

For desktop and phone, light and dark: every tab opens, every slider is moved to both ends, every toggle is pressed.
--view tests one view only: run the three at the same time to finish sooner.
Reports page errors, horizontal overflow and an empty 3D view, and saves screenshots to look at.
Needs `pip install playwright` and a Chrome or Chromium (`playwright install chromium`)."""
import argparse, os, pathlib, shutil, sys
from playwright.sync_api import sync_playwright
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8', errors='replace')    # Windows consoles default to a local code page
ap = argparse.ArgumentParser(); ap.add_argument('page'); ap.add_argument('--out', default='shots'); ap.add_argument('--view', choices=('desktop', 'phone', 'phone-dark')); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
exe = next((p for p in map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser', 'chrome')) if p), None); bad = []
SWEEP = """async()=>{const e=[];for(const i of document.querySelectorAll('.ctl input')){const v=i.value;for(const x of[i.min,i.max,v]){i.value=x;try{i.dispatchEvent(new Event('input'))}catch(q){e.push(String(q))}await new Promise(r=>requestAnimationFrame(r))}}
for(const b of document.querySelectorAll('[data-b]')){b.click();await new Promise(r=>setTimeout(r,120));b.click()}
const seen=new Set();for(const b of document.querySelectorAll('[data-q]')){if(seen.has(b.dataset.q))continue;seen.add(b.dataset.q);b.click();if(b.getAttribute('aria-pressed')!=='true'||!document.getElementById('qe-'+b.dataset.q).textContent)e.push('question '+b.dataset.q+' does not respond')}
if(seen.size&&!document.getElementById('qt').value.includes('\\n'))e.push('the answers text is empty');return e}"""
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=exe, args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    for name, size, theme in (('desktop', (1280, 820), 'light'), ('phone', (390, 844), 'light'), ('phone-dark', (390, 844), 'dark')):
        if a.view and a.view != name: continue
        c = b.new_context(viewport=dict(width=size[0], height=size[1]), color_scheme=theme, is_mobile=size[0] < 600, has_touch=size[0] < 600); g = c.new_page(); err = []
        g.on('pageerror', lambda e: err.append(str(e))); g.on('console', lambda m: err.append(m.text) if m.type == 'error' and 'ERR_' not in m.text else None)
        g.route('**/*', lambda r: r.abort() if 'fonts.g' in r.request.url else r.continue_()); g.goto(pathlib.Path(a.page).resolve().as_uri())
        try: g.wait_for_function('window.__rev&&__rev.ready', timeout=60000)
        except Exception: bad.append(f'{name}: the page did not become ready: {err[:3]}'); c.close(); continue
        for t in g.evaluate('__rev.tabs'):
            g.evaluate('t=>__rev.open(t)', t); g.wait_for_timeout(1300 if name == 'desktop' else 900); g.screenshot(path=f'{a.out}/{name}-{t}.png', timeout=120000)
            if name != 'phone-dark': err += g.evaluate(SWEEP)
            o = g.evaluate('document.documentElement.scrollWidth-innerWidth')
            if o > 0: bad.append(f'{name}/{t}: {o}px wider than the screen')
            k = g.evaluate('__rev.cover()')
            if k < .03: bad.append(f'{name}/{t}: the model covers only {k:.1%} of the 3D view, check cam, focus and joints')
        bad += [f'{name}: {e}' for e in dict.fromkeys(err)]; c.close()
    b.close()
print('\n'.join(['PAGE TEST FAILED']+bad) if bad else 'PAGE TEST OK'); print('screenshots:', a.out); sys.exit(bool(bad))
