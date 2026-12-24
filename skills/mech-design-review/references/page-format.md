# Page format

A working folder holds `project.js` (required), `parts.js` (from `to_parts.py`, optional) and `cases.json` (from `calc.py`). `build_page.py` checks them and writes one HTML file. `assets/example/` is a complete, working project: start from it.

All coordinates and sizes are **mm** in the model's own axes. Text fields are plain text: write `[[14.5 kN]]` around every number with a unit or Latin expression, no HTML.

## window.PROJECT
| Field | Content |
|---|---|
| `lang` | `'he'` (default) or `'en'` |
| `name`, `rev`, `date` | Project name, the revision that was reviewed, review date |
| `title`, `intro` | Main finding as a sentence; 2–3 sentences on what holds and what does not |
| `up` | `'y'` (three.js) or `'z'` (most CAD) |
| `assemblies` | `{ system: 'המערכת כולה', boom: 'זרוע', … }`. The **first** one is the overview |
| `parts` | Simple shapes, below. Can be combined with `parts.js` |
| `assign` | For `parts.js`: `[{ match: /^310-/, asm: 'caster', key: 'pin', c: 'steel' }, { match: /guard/, skip: true }]`. First match wins |
| `joints` | `{ boom: { at: [x,y,z], parent: 'mast' } }`: pivot point of a moving key. Needed for `rot`, `scale`, `aim` |
| `checks` | `{ a: assembly, t: title, st: 'f|u|p|n', crit, res, how, lim, fix }`. `how` is optional only for `n`; `fix` is required for `f` and `u`; `lim` for `u` and `p` |
| `fixes` | `{ t, why, a }` in order of importance. Every assembly with a failed check appears here |
| `questions` | Up to 7, most decisive first: `{ q, why, a, options: [[answer, what it changes], …], find }`. `find` says how to find out. Without `options` the page shows a text field. Required when any check is `u` or `n`. The page adds "לא יודע" and a button that copies the answers |
| `notes`, `sources` | Notes must say that these are estimates and need a qualified engineer. Sources: `{ t, url }` |
| `sims` | `{ assembly: sim }`, one per tab, below |
| `ground`, `eye` | `ground: false` for bench parts; `eye: [1,.62,1.25]` default viewing direction |

**Shapes:** `{ n: 'Mast', asm: 'mast', key: 'mast', shape, c, … }`
- `box`: `size: [x,y,z], at: [x,y,z], rot: [deg,deg,deg]`
- `cyl`: `d, di` (inner, optional)`, h, axis: 'x|y|z', at`; `sphere`: `d, at`
- `bar`: `from, to` and `d` (round) or `size: [h,b]`: good for braces, cylinders, hooks

**Colours `c`:** `steel dark alu bolt rubber plastic brass wood glass load cyl chrome`, or `'#hex'`.
**`key`** names a group that a simulation moves or colours. Parts without a key are merged and stay still.

## A simulation
```js
sims: { boom: {
  head: 'העמסת הזרוע עד כניעה', text: 'מה רואים ומה להזיז.',
  focus: ['boom', 'cyl'],                       // assemblies drawn solid, the rest is ghosted
  cam: [[x,y,z],[x,y,z]],                       // optional: eye and target in mm. Left out = framed automatically
  pad: 1.2,                                     // optional: more room around the automatic frame when parts move outward
  controls: [{ id: 'load', label: 'עומס', min: 0, max: 1500, step: 10, value: 500, unit: 'kg' }],
  toggles: [{ id: 'fix', label: 'התיקון המוצע' }],
  play: { control: 'load', from: 0, to: 1500, seconds: 6 },     // optional run button; stops when calc returns stop: true
  animate: false,                               // true: pose runs every frame, for vibration
  calc: (v, tog) => ({ sf: …, stop: … }),       // pure function. v = slider values
  verdict: (s, v, tog) => ['f', 'הזרוע עברה כניעה'],
  readouts: (s, v, tog) => [['מקדם לכניעה', fmt(s.sf, 2), grade(s.sf, 2)]],     // 2–5 of them
  chart: (v, tog) => ({ x: […], series: [{ y: […], name, color: 'ink|act|n|f|u|p', dash: 1 }], xLabel, yLabel, mark: v.load, max: 6 }),
  pose(m, s, v, tog, time) { … },
} }
```
`fmt(value, decimals, unit)` formats a number for either direction. `grade(value, good, ok)` gives `p` at or above `good`, `u` at or above `ok`, otherwise `f`.

**`pose` tools** (everything is reset before each call):
- `m.rot(key, 'z', rad)`, `m.move(key, [dx,dy,dz])`, `m.scale(key, [sx,sy,sz])`, `m.show(key, false)`
- `m.aim(key, to, was)`: turns a part that pivots at its joint so the point `was` points at `to` (hydraulic cylinders)
- `m.bend(key, { along: 'x', from, to, by: [0,-80,0], shape: 'cantilever|beam|buckle' })`: exaggerated deflection. Returns `x => [dx,dy,dz]` for things that hang on it
- `m.tilt('z', rad, about)`: the whole machine
- `m.tint(key, 'f|u|p')`: colour by result
- `m.arrow(id, at, dir, size, 'act')`: force arrow with its tip at `at`; size about 0–1.5

Rules that keep it honest:
- The verdict and the check card must agree at the default slider values.
- Say in `text` when a motion is exaggerated ("מוגדל פי 10").
- After failure, show what happens (tips, folds, stops), not only a red number.
- `f` means below the criterion, the same as on the cards. Do not use amber for "failed, but not broken yet".

## cases.json
`[{ "sim": "boom", "set": { "load": 500, "reach": 1500 }, "toggles": {}, "expect": { "sf": 1.30 }, "tol": 0.02 }]`
`calc.py` writes it, with 2–3 cases per simulation, including an extreme one. The build fails if the page and the calculation disagree.

## Publishing
The file is self-contained (about 0.7 MB plus geometry). As an artifact, publish it as the page itself. Over about 10 MB, reduce the geometry with `--max-tri`.
