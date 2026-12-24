#!/usr/bin/env python3
"""Build platform/index.html, the upload page, from the skill's own files, so that the two never drift apart.
  python3 platform/build.py      (needs numpy and node)"""
import json, os, re, subprocess, sys
P = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(P, '..', 'skills', 'mech-design-review'); sys.path.insert(0, os.path.join(K, 'scripts')); sys.dont_write_bytecode = True
import build_page, to_parts, mechcalc as m
rd = lambda *a: open(os.path.join(*a), encoding='utf8').read()
def once(s, a, b): assert s.count(a) == 1, (a[:60], s.count(a)); return s.replace(a, b)
def sec(s, a, b): i = s.index(a); return s[i:s.index(b, i)].strip()
probe = rd(P, 'probe.js')
for k, v in (('READ', to_parts.JS), ('SNAP', to_parts.SNAP), ('CTRL', to_parts.CTRL), ('SET', to_parts.SET)): probe = once(probe, '/*%s*/0' % k, v)
c = build_page.CHECK; c = c[c.index('const A=P.assemblies'):c.index('console.log(JSON.stringify({E,W,I,name')]
c = re.sub(r"const cases=fs\.existsSync.*?:\[\];", '', c); assert 'fs.' not in c and 'process.' not in c
validate = 'function validate(P,parts,cases){const E=[],W=[],I=[];' + c + 'return {E,W,I}}'
skill = rd(K, 'SKILL.md'); fmt = rd(K, 'references', 'page-format.md'); sim = rd(K, 'references', 'from-simulation.md'); mc = rd(P, 'mechcalc.js')
kit = dict(probe=probe, validate=validate, mc=mc, page=rd(K, 'assets', 'page', 'index.html'), engine=rd(K, 'assets', 'page', 'engine.js'), example=rd(P, 'example-sim.html'),
  rules=sec(skill, '## Rules that make', '## Workflow'), writing=sec(skill, '## Writing on the page', '## If something is missing'), ask=sec(skill, '### 6. Ask what', '### 7.'),
  sim=sec(sim, '## 2. Assume', '## 4. Ask'), lib=sec(rd(K, 'references', 'check-library.md'), '## System', '## Tests to propose'), shapes=sec(fmt, '**Shapes:**', '## A simulation'), sims=sec(fmt, '## A simulation', '## cases.json'))
# the JavaScript formulas must agree with the tested Python ones
s, S = m.rhs(80, 60, 4), 'MC.rhs(80,60,4)'
T = [(s['W'], S+'.W'), (s['J'], S+'.J'), (m.tube(50, 40)['Wt'], 'MC.tube(50,40).Wt'), (m.plate(100, 10)['J'], 'MC.plate(100,10).J'), (m.cantilever(900, 700, s)[1], f'MC.cantilever(900,700,{S})[1]'), (m.simple_beam(900, 2000, s, 600)[1], f'MC.simple_beam(900,2000,{S},600)[1]'),
  (m.shaft(1e6, 5e5, 40, 355, 1.5)[1], 'MC.shaft(1e6,5e5,40,355,1.5)[1]'), (m.pin_double_shear(9e3, 20, 40, 8)[1], 'MC.pin_double_shear(9e3,20,40,8)[1]'), (m.fillet_weld(1e4, 100, 5, 1e6, 80), 'MC.fillet_weld(1e4,100,5,1e6,80)'), (m.bolt(12)[2], 'MC.bolt(12)[2]'),
  (m.buckling(2000, m.tube(20), 355)[0], 'MC.buckling(2000,MC.tube(20),355)[0]'), (m.buckling(100, m.tube(40), 355)[0], 'MC.buckling(100,MC.tube(40),355)[0]'), (m.bearing_life(35, 7, 900, True), 'MC.bearing_life(35,7,900,true)'), (m.spring(16, 140, 16, F=2000)[1], 'MC.spring(16,140,16,81500,2000)[1]'),
  (m.gear_force(1e5, 100)[1], 'MC.gear_force(1e5,100)[1]'), (m.gear_bending(2000, 20, 2, 25), 'MC.gear_bending(2000,20,2,25)'), (m.lead_screw(1e4, 22, 5)[1], 'MC.lead_screw(1e4,22,5)[1]'), (m.key(1e5, 30, 8, 7, 40)[1], 'MC.key(1e5,30,8,7,40)[1]'), (m.cylinder(40, 25, 140)[1], 'MC.cylinder(40,25,140)[1]'),
  (m.rod_buckling(22, 900), 'MC.rod_buckling(22,900)'), (m.drive(1000, 500, .2, .1)['max_slope'], 'MC.drive(1000,500,.2,.1).max_slope'), (m.sleeve_slide(5e3, 800, 240, .1)[1], 'MC.sleeve_slide(5e3,800,240,.1)[1]'), (m.tip_margin([(100, 0), (50, 1500)], 1000), 'MC.tip_margin([[100,0],[50,1500]],1000)'), (m.natural_freq(2), 'MC.natural_freq(2)'), (m.tip_angle(900, 500, 50), 'MC.tip_angle(900,500,50)')]
js = mc + '\nconst J=(a,b,c)=>MC.judge(({F,k})=>F*k,{F:3,k:1},{F:a,k:b},c);console.log(JSON.stringify({v:[' + ','.join(q for _, q in T) + '],j:[J([2,5],[.9,1.1],4),J([1,3],[.9,1.1],4),J([3,4],[.9,1.1],2)]}))'
r = json.loads(subprocess.run(['node', '-'], input=js, capture_output=True, encoding='utf8', check=True).stdout)
for (want, q), got in zip(T, r['v']): assert abs(got-want) <= 1e-9*max(1, abs(want)), (q, got, want)
for q, (a, b, l) in zip(r['j'], (((2, 5), (.9, 1.1), 4), ((1, 3), (.9, 1.1), 4), ((3, 4), (.9, 1.1), 2))):
    w = m.judge(lambda F, k: F*k, dict(F=3, k=1), dict(F=a, k=b), l, strict=True); assert q['status'] == w['status'] and q['driver'] == w['driver'] and abs(q['low']-w['low']) < 1e-9, (q, w)
out = once(rd(P, 'src.html'), '/*KIT*/', json.dumps(kit, ensure_ascii=False).replace('<', '\\u003c')); open(os.path.join(P, 'index.html'), 'w', encoding='utf8', newline='\n').write(out)
print('formulas agree with Python: %d. wrote platform/index.html (%.0f KB)' % (len(T)+3, len(out.encode())/1024))
