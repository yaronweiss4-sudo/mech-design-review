# Check library

A menu, not a list to complete. Pick what matters for this machine, and add what is special to it. "Trap" is a mistake that verification sheets often miss. Criteria are common starting values for when the project and the relevant standard give none; name the source on the page.

Contents: [System](#system) · [Frames and beams](#frames-and-beams) · [Pins, shafts, bearings](#pins-shafts-bearings) · [Joints](#joints) · [Mechanisms and grippers](#mechanisms-and-grippers) · [Hydraulics and pneumatics](#hydraulics-and-pneumatics) · [Drives and wheels](#drives-and-wheels) · [Lifting](#lifting) · [Vibration and impact](#vibration-and-impact) · [Material handling](#material-handling) · [Electrical, control, software](#electrical-control-software) · [Safety](#safety) · [Making and maintaining](#making-and-maintaining)

## System
| Check | How | Trap |
|---|---|---|
| Does it do the job | Rate, reach, force, cycle time against each requirement | Requirements that were in an early document and are missing in the current revision |
| Load path | Follow each load to the ground; every part on the way gets a check | Parts "between" assemblies: brackets, king pins, adapters. Nobody owns them |
| Mass and centre of gravity | Sum from geometry, compare with the declared mass | Mass grew between revisions, while motors, tyres and cost stayed |
| Stability | `tip_angle`, `tip_margin`, loaded and empty, on a slope, at the worst position | Checked only in the nominal position |
| Power balance | All consumers that run together, with losses | Each motor checked alone, the pump or battery never |
| Load cases | Work, idle, start, stop, transport, overload, jam, maintenance | Only the main case. Machines often fail with no workpiece, or while entering and leaving |
| Space and motion | Turning, access, clearance through the whole stroke | Static clearance at one position |
| Mechanism mobility | Count constraints; check for dead points | A parallelogram on its dead point holds nothing |
| Cost and time | Compare with the target using the current mass and parts | Estimate belongs to an older concept |

## Frames and beams
| Check | How | Usual criterion |
|---|---|---|
| Strength | Hand beam formulas, or `Frame3D` for a frame | Yield / von Mises ≥ 2 static, ≥ 3–4 with shock that is not modelled |
| Stiffness | Deflection where alignment matters | From the function: belt tracking, gear mesh, gap |
| Buckling | `buckling` for struts, legs, rods | ≥ 3 |
| Torsion of open sections | Compare with a closed section | Trap: U and L profiles twist, and the calculation was done in bending |
| Local effects | Hole near the peak moment, tube wall under a pin | Trap: the beam passes and the wall dents |
| Fatigue | Stress range and weld detail when cycles > ~10⁴ | By the standard used for the weld class. A high static factor does not replace it |

Check the model of the frame with a hand estimate of one member and with the sum of reactions.

## Pins, shafts, bearings
- Pin: shear, **bending**, bearing pressure, lug tear-out (`pin_double_shear`, `lug_tearout`). Trap: only shear was checked. In long pins, bending decides.
- Shaft: bending with torsion, notch at shoulders and keyways (`shaft` with `Kf` 1.5–2.5), key pressure.
- Bearing: life (`bearing_life`), and **static** rating against shock: s0 ≥ 1.5–2. Trap: life is fine and the static rating is exceeded in a bump.
- Casters and wheel forks: the offset between the pin and the wheel bends the pin. Check the axle as a beam too.
- Fits, axial retention, seals and lubrication exist on the drawing.

## Joints
- Bolts: slip of preloaded joints, tension with prying, thread length in the material (≥ 1·d steel, ≥ 1.5–2·d aluminium), locking under vibration, access for the tool.
- Welds: throat stress with the moment (`fillet_weld`), weld size on the drawing, a sequence that allows access. If the size is missing: status `n`.
- Adhesive and press fits: temperature, tolerance range, surface.
- Trap: a joint in shear that relies on friction, with paint between the plates.

## Mechanisms and grippers
- Force through the **whole stroke**. Mechanical advantage changes; print the worst position.
- Entry and release: the force to open against the springs, and what pushes the part in.
- Gripping: friction low, mass high, acceleration and direction included. ≥ 2, more over people.
- What happens with the smallest and largest workpiece, off-centre, tilted or missing.
- End stops: energy at the stop, and who absorbs it. Return motion without gravity.
- Sliding guides: jamming (`sleeve_slide`): a carriage with a long lever and a short sleeve locks itself.
- Synchronism between two sides driven separately.

## Hydraulics and pneumatics
- Cylinder force on the side that works (`cylinder`). Trap: the drawing quotes the full bore for a cylinder that **pulls**.
- Rod buckling at full stroke, side load on the rod, stroke with margin at both ends, cushioning.
- Motor: pressure needed against the **continuous** rating, not only the relief setting. Check minimum smooth speed.
- Flow: all functions that run together, line speed (pressure 3–6 m/s, return 1.5–3, suction 0.5–1.2), heat balance and tank.
- Relief valve on every closed volume, load-holding valve on the cylinder and not at the end of a hose, controlled lowering.
- Pneumatics: consumption against the compressor, compressibility (no precise mid-stroke position), exhaust and lockout, what falls when air is lost.

## Drives and wheels
- Need = slope + rolling + acceleration + tool (`drive`). Limits are torque **and** grip on the driven wheels only.
- Holding on a slope needs a brake. A stopped motor or a hydraulic motor is not a parking brake.
- Tyre load at the real speed and for a **driven** wheel; ground pressure on soft soil.
- Motor: continuous torque and thermal duty, peak at start, gearbox rating, radial load on its output shaft.
- Steering: real turning geometry, scrub, lock angle, space at the end of the row or aisle.
- Battery: energy for the shift with losses, peak current, temperature.
- Chain and belt: tension, wrap, service factor, tensioner. Gears: root and flank (`gear_bending` is a first look).

## Lifting
- Stability before strength, at the longest reach and highest position.
- Dynamic factor on the load, rated load marked, overload protection.
- The load stays up on loss of power, hose or a single element. A screw is self-locking only if `lead_screw` says so over the friction range, and vibration lowers friction.
- Lifting **people** follows its own standards with much higher factors. Say so, name the standard for that product, and leave compliance as `n` unless it was really checked.

## Vibration and impact
- Working frequency against natural frequencies of the frame, the tool and the part: keep ±20–30 % away. Include start and stop passing through resonance.
- Contact: does the pressing force exceed the dynamic force through the cycle (`shaker`)? If not, it hammers.
- What happens with no workpiece: often the worst case.
- Impact: energy method. State the stop's stiffness as a range.
- Isolation of the operator and of the electronics.

## Material handling
- Capacity with real bulk density, incline and repose angle (`cleat_conveyor`). Average **and** peak flow.
- Blocking: transitions, corners, wet material, foreign objects, how it is cleared safely.
- Damage to the product: drop height, pressure, speed difference.

## Electrical, control, software
- Every state has a sensor that proves it. What does the machine do when a sensor lies or a cable is cut?
- Restart after power returns, manual mode, order of operations.
- Sensor range, resolution and environment (dust, sun, water). Protection class of enclosures.
- For autonomous machines: detection distance ≥ stopping distance, loss of communication, who is allowed near it.

## Safety
- Emergency stop reaches **all** energy, including springs, raised loads and accumulators.
- Operator leaves the seat or the controls: dangerous motion stops.
- Guards on nip points, belts, shafts; reach distances. Access to clear a jam.
- What a person nearby can touch while it works. Noise, dust, heat, fluid jets.
- Which directive and standards apply. Name them only from a source you opened, and mark compliance `n` unless it was really checked.

## Making and maintaining
- Can each manufactured part be made as drawn: bend radii, tool access, weld access, wall thickness, tolerance chain that closes.
- Assembly order exists, and heavy parts have lifting points.
- Wear parts can be replaced without taking the machine apart. Bolts can be reached.
- Purchased parts: catalogue number exists, and its rating is for this duty.
- Material and coating suit the environment: food, salt, fertiliser, sun.

## Tests to propose
When a decisive input is unknown, the best "fix" is a cheap measurement: what to measure, with what, how many times, and which decision the result changes. Put it first in the fix list if the whole design depends on it.
