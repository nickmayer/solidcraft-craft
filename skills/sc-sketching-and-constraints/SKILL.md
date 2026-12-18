---
name: sc-sketching-and-constraints
description: >-
  Use whenever creating, editing, constraining, projecting, auditing, or
  debugging 2D/3D sketches, hole layouts, hardcoded dimensions, master/layout
  sketches, or splines in any SolidCraft `.sc` design. Enforces DOF 0,
  constraints-before-dimensions, parameter-change resilience, and origin anchoring.
---

# SolidCraft Sketching & Constraints

Every sketch is a mathematical contract for how a profile behaves when parameters change. A sketch is not finished until `sketch.solve` reports **`dof: 0`** using real geometric constraints and parametric expressions.

*(Pair with `sc-cad-craft` for build ordering and `solidcraft-modeling` for sketch command/ID syntax.)*

---

## 1. Core Sketching Laws

1. **"Describe It" — Geometric Constraints Before Numbers:**
   Encode geometric behavior first (`horizontal`, `vertical`, `coincident`, `collinear`, `concentric`, `parallel`, `perpendicular`, `tangent`, `equal`, `midpoint`, `symmetry`), then add driving parameter dimensions. Use `equal` instead of repeating the same number twice, and `perpendicular` instead of `90 deg`.
2. **Mandatory DOF 0 (Including Construction Geometry):**
   Every sketch—including construction centerlines and reference arcs—must solve to `dof: 0` via `sketch.solve`. An under-constrained sketch can silently flip or deform after a parameter change without raising a rebuild error.
3. **Ban Bulk `fix` Constraints:**
   Never dump `sketch.constraint.fix` onto entities to force DOF 0. Fixed geometry destroys parametric intent and makes the sketch uneditable for humans.
4. **Anchor to Stable Planes & Functional Origin:**
   - Sketch on `XY`, `XZ`, `YZ`, or explicit construction planes driven by parameter expressions (`offset: "expr"`)—avoid attaching sketches to volatile secondary faces that split or vanish when upstream cuts/fillets change.
   - Inside a moved or rotated assembly subcomponent, **always pass `frame: "component"`** on `sketch.create` so the sketch stays in component-local coordinates.
   - Anchor every profile directly to `"origin"` (or an explicit datum) via coincidence, symmetry, or parametric offsets. Never let a fully dimensioned shape float unanchored.
5. **One Profile, One Job ("Simple Sketches, Smart Features"):**
   Keep each sketch focused on a single feature and name both the sketch and its feature descriptively (`BaseOutlineSk` → `BaseBody`, `BeltChannelSk` → `BeltChannel`). Never cram an entire part into one mega-sketch.
6. **Push Repetition to 3D:**
   Avoid heavy 2D sketch patterns and duplicated symmetric halves. Sketch one clean seed feature (or half-profile) and use `solid.pattern.*` or `solid.mirror` in 3D.
7. **Design Every Sketch Position for Parameter Change (Shared Source of Truth):**
   Before dimensioning any hole, slot, or feature location, ask which driving parameters will move it. Never hardcode intermediate positions or spacing jumps (e.g., `105 / 305 / 505 mm` along a resizing post or panel) that depend on an overall span or height; derive them from shared named parameters (`z_bot`, `z_top = span - margin`, `z_mid = (z_bot + z_top) / 2`) and reference those same derived parameters in both the sketch and any mating assembly joints.

---

## 2. Sketch Fillets vs. 3D Model Fillets

- **Default to 3D `solid.fillet` at the end of the timeline** for almost all edge rounds so upstream sketches stay clean and sharp vertices remain intact for constraints.
- **Two explicit exceptions where Sketch Fillets belong:**
  1. **Large primary outer-outline corner radii** on the Stage 2 base silhouette sketch—they are rock-solid in SolidCraft and dramatically reduce downstream 3D fillet complexity.
  2. **Smooth 2D sweep paths or loft cross-sections** where tangency must exist before sweeping/lofting.

---

## 3. Master / Layout Sketches & Projection Hygiene

- **Master/skeleton sketches** belong at the top of the part/assembly anchored to the origin and should contain **only** primary envelopes, shaft/bearing centers, belt centerlines, and mounting interfaces—never minor fillets or bolt-hole details.
- **Strict downhill flow:** Child sketches may project/reference the master sketch, never circularly back upward.
- **Project sparingly:** Project only the exact edges/points required (do not auto-project whole cluttered faces). Prefer projecting from earlier sketches or core faces rather than filleted/chamfered faces.
- **Zero orphan sketches:** Never leave unused or floating sketches at an assembly's top level; every sketch belongs inside the component it drives.

---

## 4. Polygons, Slots, Splines & SolidCraft Traps

*(Detailed constraint & spline rules in [constraint-and-spline-guide.md](./references/constraint-and-spline-guide.md).)*

- **Circumscribed polygons:** Always apply `sketch.constraint.polygon` plus a `horizontal` or `vertical` constraint on one flat side (without `polygon`, corners can alternate in/out at DOF 1). Verify flat-up vs. point-up orientation immediately; redraw with the correct `angle` rather than rotating later.
- **Point references:** Use `"l1.start"`, `"l1.end"`, `"c1.center"`, `"a1.center"`, or `"origin"`. Bare axis names are not valid coincident targets.
- **Zero-distance trap:** For a point that lies on an axis, align it geometrically (horizontal/vertical to `"origin"`) instead of giving it a `0` dimension. Never allow a dimensioned distance to cross `0` over a parameter's allowed range.
- **Splines ("Less is More"):** Prefer **Control Point (CV) splines** over dense Fit Point splines. Start with the minimum viable control points (e.g., Degree 3 with 4 CVs), inspect smoothness with curvature combs, constrain endpoints/tangents/handles explicitly so the spline reaches DOF 0, and avoid splitting splines with `Break Curve` once downstream features depend on them.

---

## Red Flags

| Thought | Do Instead |
| :--- | :--- |
| "It has 2 DOF left, I'll slap `sketch.constraint.fix` on it" | Find the unconstrained entity/endpoint and add the real geometric constraint or parameter dimension. |
| "Let me put the outer wall, ribs, 12 holes, and text all in Sketch1" | Split into small, named single-purpose sketches; use `solid.hole` and 3D patterns for holes. |
| "I'll pattern these 20 vent hexes inside the 2D sketch" | Sketch 1 seed cut, extrude it, and repeat with 3D `solid.pattern.rectangular` / `circular`. |
| "I'll trace this organic curve with 25 spline fit points" | Use a minimal CV spline (4–6 control points), constrain handles/tangency, and verify smooth curvature. |
| "I drew the polygon rotated 30° wrong; I'll rotate it later" | Redraw immediately with the right angle and lock one edge `horizontal` or `vertical` + `polygon` constraint. |
| "I'll dimension these 3 hinge/post holes at `105`, `305`, and `505 mm`" | Derive `z_bot`, `z_mid`, `z_top` from the resizing span parameter and share those exact derived parameters between the sketch and assembly joints. |
