---
name: sc-solid-bodies
description: >-
  Use whenever constructing, editing, or fixing solid 3D bodies and
  primary/secondary features in any SolidCraft `.sc` model (Extrude, Revolve,
  Loft, Sweep, Hole, Rib, Web, Shell, Combine, Split, Mirror, Pattern). Teaches
  B-Rep feature selection, parameter-resilient extents, boolean/shell ordering,
  and single-body hygiene.
---

# SolidCraft Solid Bodies & Feature Construction

Think in **B-Rep feature growth** (clean profiles, sweeps, revolves, holes, mirrors, and patterns driven by design intent)—never as a pile of hardcoded CSG boxes and cylinders mashed together with booleans.

*(Pair with `sc-cad-craft` for overall build order, `sc-edge-finishing` for fillets/chamfers, and `solidcraft-modeling` for command syntax.)*

---

## 1. Choose the Right Feature Geometrically

| Geometry Pattern | Preferred Operation | Avoid |
| :--- | :--- | :--- |
| Prismatic plate, bracket, housing mass | Sketch + `solid.extrude` (symmetric or parametric extent) | Stacking multiple raw `solid.box` joins |
| Axisymmetric shafts, pulleys, Bowden throats, stepped bosses | Half-section sketch + `solid.revolve` | Stacking 4–5 concentric cylinders & cuts |
| Tubes, wire channels, curved ribs, constant-section rails | Profile + path `solid.sweep` (bend radius > profile half-width) | Faceted multi-segment extrudes |
| Transitioning ducts, fan shrouds, tapered transitions | `solid.loft` (with clean rails/centerline) or **Boolean Intersect** of two orthogonal extrudes/lofts | Fragile multi-point 3D spline cages |
| Standard fastener holes, counterbores, countersinks | `solid.hole` (with `clearance` + `head:"ISO 4762"`/`"ISO 7380-1"`) or `solid.cylinder` cut + 3D pattern | Manually sketching and extruding every bolt circle |
| Symmetric halves or repeated features | Model one seed → `solid.mirror` or `solid.pattern.rectangular` / `circular` | Duplicating geometry in 2D sketches |
| Complex internal cavity (e.g., exhaust duct interior) | Build a clean `CavityTool` solid body and `solid.combine` (`cut`) once | Chaining 6 overlapping pocket cuts |

---

## 2. Resilient Extents & Boolean Discipline

1. **Avoid fragile blind distances:** Use `through_all: true` for through-cuts, `direction: "symmetric"` for centered features, and exact parametric expressions (`"wall_t + boss_h"`) for depth stops so wall-thickness changes never leave thin skins or unintended piercings.
2. **All joins BEFORE cuts that must stay open:** A later `join` will silently fill an earlier cut or bore.
3. **Avoid coincident-face boolean retries:**
   - Extend cutting tools ~1 mm past the faces they pierce (`height: "T + 2"`, starting at `-1`).
   - Sink additive joins ~1 mm into the host body when interior geometry allows, or use a **single ring profile** (two concentric circles extruded once) for a standoff/boss + pilot hole instead of join-cylinder + cut-cylinder at the same center.
   - Avoid cutting a `solid.box` / `solid.cylinder` primitive directly into a curved face (can trigger planar-only fallback failure); use a sketch profile + extrude cut instead.
4. **Always inspect `measure` after booleans:** A cut that misses still returns `ok: true` with unchanged volume; a join that didn't touch creates an unintended extra body.

---

## 3. Shelling & Hollowing Order (Exact Threshold Rule)

*(Detailed decision tree in [feature-selection-and-shell-rules.md](./references/feature-selection-and-shell-rules.md).)*

- **Case A — Large structural outer fillets ($R_{out} > t_{wall}$) on analytic faces:** Apply outer fillets **BEFORE** `solid.shell` so the shell offsets inward concentrically ($R_{in} = R_{out} - t_{wall}$, uniform wall thickness).
- **Case B — Small cosmetic/edge-break fillets ($R_{out} \le t_{wall}$):** Apply `solid.shell` **BEFORE** those fillets (shelling inward past $R \le t_{wall}$ collapses the offset).
- **SolidCraft Shell Exceptions (always shell FIRST):**
  1. Edges belonging to a **face removed by the shell** (e.g., the open rim of a box) → round *after* shelling.
  2. Fillets between **two curved faces** (e.g., sphere-to-cylinder) → shell *first*, because SolidCraft's offset kernel requires planes, cylinders, cones, spheres, and tori.
  3. **Lofted or swept bodies** → `solid.shell` refuses non-analytic loft/sweep faces; hollow them with an inner offset `solid.loft` + `operation: "cut"` (or `Thicken` a surface).

---

## 4. Single-Body, Thread & Timeline Hygiene

- **One monolithic body per part:** Verify `measure` reports `1` closed solid body at completion (unless the file intentionally defines a multi-body sub-part like a rail+carriage).
- **No modeled screw threads on printed parts:** Model the proper pilot/tap/clearance/heat-set bore diameter instead. Keep threads cosmetic unless explicitly modeling a large ($\ge\text{M8}$) vertical printed thread or macro render.
- **No zombie features:** Delete obsolete features cleanly (check `timeline.dependents` first) instead of leaving suppressed clutter.
- **Rename patterned/mirrored bodies explicitly:** Read `created_bodies` and use `body.rename` so downstream targets stay stable.

---

## Red Flags

| Thought | Do Instead |
| :--- | :--- |
| "I'll cut the hole first, then join the reinforcing boss around it" | Put **all joins before cuts** that must stay open, or extrude one ring profile. |
| "Let me use `solid.shell` on this lofted fan shroud" | SolidCraft's shell refuses lofted faces; build an inner cavity loft (`CavityTool`) and subtract it. |
| "My printed part ended up as 3 touching bodies—close enough" | Monolithic parts must be **1 closed body**; check join overlap/touching and combine cleanly. |
| "I'll model M3 helical threads inside this printed part" | Never model small threads on printed parts; use an M3 heat-set bore (`Ø4.2–4.24 mm`), captive nut pocket, or ISO clearance hole. |
| "The extrude cut returned ok, moving on" | Verify volume decreased by the analytically expected amount via `measure`. |
