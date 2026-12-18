# Assembly Joint Patterns, Closed-Loop Solvers & Motion Math Reference

## 1. The 7 Joint Types & Degrees of Freedom

| Joint Type | Released DOF | Use For |
| :--- | :--- | :--- |
| **Rigid** | `0` | ~99% of bolted/press-fit/fixed connections (**avoid `joint.rigid_group` on parameter-driven/resizing geometry** — it freezes static coordinates and floats parts when parameters change; reserve only for fixed-geometry clusters whose internal distances never vary). |
| **Revolute** | `1R` (about Z) | Hinges, pulleys, idlers, shafts, bearings, doors. |
| **Slider** | `1T` (along Z) | Linear rails/carriages, tensioner slides, actuator rods. |
| **Cylindrical** | `1R + 1T` (coaxial Z) | Leadscrew nuts, sliding pins, **closed-loop axial release valve**. |
| **Pin-Slot** | `1R + 1T` (orthogonal) | Slotted linkages, cam-slot guides. |
| **Planar** | `2T + 1R` (in XY plane) | Flat sliding pads, **closed-loop out-of-plane release valve**. |
| **Ball** | `3R` | Spherical bearings, gimbal joints, universal link ends. |

## 2. The 5-Face-Relation Joint Recipe (Zero Offsets, 0 DOF)

Use `joint.create` with `{"occurrence": id, "face": [world_point]}` origins to lock two parts by real touching/flush geometry:

1. **Primary Mating Face (opposing normals — e.g., part top under frame bottom):**
   - `parallel` (`flip: false`) + `point_on_plane` → removes 2 rotations + 1 translation.
2. **Secondary Flush Side Face (agreeing normals — e.g., outer sides flush):**
   - `parallel` (`flip: true`) + `point_on_plane` → removes final rotation + 2nd translation.
3. **Tertiary Locating Face (front/back flush or stop):**
   - `point_on_plane` → removes final translation (**0 DOF total**).

*Tip:* Inspect `frame_a` and `frame_b` in `joint.list` immediately to verify the picked world point landed on the exact intended face and normal.

## 2b. Parameter-Resilient Fastener & Panel Attachment

When panels, extrusions, or sheet/gasket thicknesses are parametric, never freeze fasteners in a `Rigid Group`:
1. **Through-panel bolts/washers:** `rigid` joint from fastener `circle` origin (under head / washer face) to the panel hole's **outer-face `circle`**, or to the bracket/hinge bore `circle` with a parametric offset expression (`"panel_t"`, `"panel_t + gasket_t"`).
2. **Backing T-nuts / nuts:** `rigid` joint from nut `circle` origin to the panel hole's **inner-face `circle`** (or to the extrusion slot plane + hole axis), with parametric thickness offset if seated behind a layer.
3. **Door/hinge/latch hardware:** Joint each leaf's screws, inserts, and magnets to its own hinge/latch occurrence (not to the door panel or frame), so opening the door or changing door height carries every fastener cleanly.
4. **Post-flex audit:** After flexing height, width, and thickness parameters in `dry_run`, run `joint.solve` and `joint.inspect` to verify every joint has `resolves: true` and zero floating hardware.

## 3. Exact Kinematic Motion-Link Formulas

| Mechanism | SolidCraft Command / Ratio | Sign & Direction Rule |
| :--- | :--- | :--- |
| **External Spur Gears** | `joint.gear {a, b, ra, rb}` (or `ratio = -z1/z2`) | Opposite rotation for external meshing gears (`internal: true` for same direction). Center distance = $m(z_1 + z_2)/2$. |
| **Open Belt & Pulleys** | `joint.gear {a, b, ra: r1, rb: r2, internal: true}` | Same direction (`z1 / z2`); crossed belt reverses direction. |
| **Rack & Pinion** | `joint.rack_pinion {a: pinion, b: rack, radius: r}` | $360^\circ$ rotation advances $2\pi r = \pi \cdot m \cdot z$ mm. |
| **Leadscrew & Nut** | `joint.screw {joint: cyl, pitch: lead}` | $360^\circ$ rotation advances $\text{Lead} = \text{pitch} \times \text{starts}$ mm (`reverse: true` for left-hand thread). |
| **Mirrored / Synchronized Pair** | `joint.motion_link {a, b, ratio: -1, offset: 0}` | Mirror limits on `b` as well (`[-max, -min]`); drive only `a` (chain head). |

## 4. Resolving Over-Constrained Closed Kinematic Loops

In 4-bar linkages, actuators on hinged panels, or dual-rail gantries, parallel joint chains often lock the same axial/tilt DOF twice (`conflicts` non-empty):
1. Confirm **only one** base component is grounded.
2. Use `joint.as_built` when parts are already modeled in-place so numeric tolerances don't fight the loop.
3. Replace one redundant `revolute` (locks 5 DOF) with a `cylindrical` (4 DOF locked) or `ball`/`planar` joint so axial tolerance doesn't over-constrain the loop.
4. Close each loop in its own single call and immediately inspect `conflicts` and `dof`.
5. For multi-stage motion studies, key **only the driving joint(s)**—linked joints and closed loops follow automatically.

## 5. Live-Window & Linked-Assembly Hygiene

- Never run `solidcraft-cli --save` onto an `.sc` file currently open in SolidCraft GUI (`doc.open` won't reload an open tab, so saving in the GUI later silently overwrites CLI edits). Drive open assemblies through the MCP server directly.
- After rebuilding a standalone configured part file from scratch, run `component.relink {component, path, configuration: "<row>"}` before `component.update_links {}`.
- Return driven joints to their default pose (`step 0` / home pose) before saving.
