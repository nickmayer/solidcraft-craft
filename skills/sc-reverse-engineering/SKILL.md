---
name: sc-reverse-engineering
description: >-
  Use whenever reverse-engineering, auditing, or parametrically rebuilding
  existing parts from STEP/B-Rep files, STL/3MF meshes, physical caliper
  measurements, or reference photos into clean SolidCraft `.sc` models.
  Enforces exact B-Rep decomposition, nominal design-intent recovery, and
  4-view visual + flex verification using bundled analysis scripts.
---

# SolidCraft Reverse Engineering & Parametric Rebuilds

The goal of reverse engineering is **never** a mechanical sketch-trace or a mesh-matching pile of arbitrary cuts. The goal is to recover the original engineer's **functional design intent** and rebuild a clean, nominal, human-editable parametric `.sc` file.

*(Pair with `sc-cad-craft` for build ordering, `sc-parameters-and-configs` for variants, and `solidcraft-checking` for `compare_step.py` / range walks.)*

### Bundled Helper Scripts
- [step_decompose.py](./scripts/step_decompose.py) — extracts exact B-Rep bounding box, volume, X/Y/Z symmetry planes, axis-aligned walls/flanges, angled bevels, cylindrical holes/bosses, fillet radii, and cones from any reference STEP file.
- [step_audit.py](./scripts/step_audit.py) — aligns a `.sc` or exported STEP against a reference STEP/STL, reports bidirectional surface distance (`<0.5 mm`, `p95`, `max`), lists unmatched analytical B-Rep faces (`--faces`), and renders 2×2 error heatmaps (`--render`).
- [diff_report.py](./scripts/diff_report.py) — computes exact `manifold3d` boolean volume differences (`red` = missing in rebuild, `green` = extra in rebuild) and renders 4-view ISO/FRONT/TOP/LEFT visual diff PNGs + HTML/JSON region tables.

---

## 1. Source Priority: Exact B-Rep / STEP First

- **Never fall back to meshes (STL/OBJ) when a STEP or B-Rep assembly exists.** STEP preserves exact analytical cylinders, planes, cones, radii, and principal moments of inertia.
- **Check for identical or mirrored duplicates before modeling:** Compare reference STEP solids directly (exact B-Rep volume, surface area, and principal moments) to confirm whether two parts are identical, exact mirror hands (consolidate into one `.sc`), or genuinely unique.

---

## 2. Decompose Before Sketching (Think Like the Original Designer)

1. **Measure reference baselines first:** Open/insert the reference STEP and record exact `volume`, `bounding_box`, `COM`, and `face_count`.
2. **Extract exact B-Rep topology:** Run [step_decompose.py](./scripts/step_decompose.py) (or dump faces with `body_topology`) to extract symmetry planes, wall/flange planes, beveled planes, cylindrical bores/bosses/fillets, and conical chamfers. **Every dimension and radius comes from the B-Rep or real metrology—never visual guesses.**
3. **Translate raw geometry into engineering intent:**
   - Ask *why* each feature exists: bearing seat, drive path, fastener clearance hole + counterbore, heat-set insert bore, uniform mating clearance gap, bed chamfer, or sacrificial print bridge.
   - **Recover nominal standards, not measurement noise:** A caliper reading of `9.82 mm` OD with `1.5 mm` pitch is an `M10×1.5` nominal thread; `6.08 mm` with `0.08 mm` print shrink is a `6.0 mm` nominal bore; symmetric holes spaced `19.96 mm` on a `2020` extrusion are `20.0 mm` centered. Enforce symmetry, concentricity, and perpendicularity rather than cloning wear or scan warp.
   - **Identify relationships:** Repeated spacings → 3D patterns; symmetric halves → `solid.mirror`; shared wall thicknesses and aligned axes → named parameters and derived expressions.

---

## 3. Physical Metrology, Canvases & Mesh Inputs

*(Detailed formulas, mesh decision tree, and full script invocations in [metrology-and-verification-gate.md](./references/metrology-and-verification-gate.md).)*

- **Caliper hole center-to-center math:** Never eyeball centers—measure inside-edge to inside-edge $+ (r_1 + r_2)$, or outside-edge to outside-edge $- (r_1 + r_2)$. Use radius gauges for fillets and thread pitch gauges for fasteners.
- **Distortion-free reference imagery (canvases):**
  - Flat plates/brackets/gaskets → **flatbed document scanner** (true 1:1, zero perspective distortion).
  - 3D parts → perpendicular shot from far back with a **50–85 mm+ telephoto lens** (never close-up wide-angle phone shots).
  - Calibrate across the **longest known physical datum**, lock selectability, verify scale with a driven dimension, and treat the canvas strictly as a visual guide while driving all dimensions parametrically.
- **Mesh files (STL / OBJ / 3MF) when no STEP exists:**
  - Orient and align mesh datums to world X/Y/Z origin planes **first**.
  - Treat noisy 3D scans purely as reference geometry—slice orthographic cross-sections, fit analytical lines/arcs/circles/minimal CV splines, snap to nominal engineering values, and rebuild a clean parametric timeline.

---

## 4. Mandatory Fidelity & Flex Verification Gate

**Never trust aggregate volume `%` alone**—volume within 0.5% easily hides missing fillets, shifted bolt patterns, faceted curves, or missing notches!

1. **Per-stage sanity checks:** `measure` after each major stage against hand-computed volume & bbox.
2. **Exact geometry diff against reference STEP:**
   - In-app dry run: `component.insert_design {path, translate}` + `inspect.compare {a, b, tolerance: 0.05}`.
   - Per-face analytical residual audit: run [step_audit.py](./scripts/step_audit.py) with `--faces`.
   - **4-view visual volume diff** (ISO, Front, Top, Left — translucent source outline, **red = missing**, **green = extra**): run [diff_report.py](./scripts/diff_report.py) and visually read the rendered PNG to confirm **zero unexplained missing fillets, notches, bevels, or shifted features**!
   - **Acceptance targets:** volume within ~1% (≤0.01% for simple machined/functional parts), $\ge 95\%$ surface within `0.5 mm`, `p95 < 0.5 mm`, zero unexplained red/green feature regions, and every intentional simplification (e.g., removing printed screw threads) explicitly documented.
3. **Parameter flex test:** Mutate 3–4 driving dimensions in `dry_run` or via `solidcraft-cli eval part.sc --param "NAME=VALUE mm"` across physically valid ranges and verify clean rebuilds with zero broken fillet picks.

---

## Red Flags

| Thought | Do Instead |
| :--- | :--- |
| "I'll convert the STL mesh to measure this part" | Check if a STEP / B-Rep reference exists first—run [step_decompose.py](./scripts/step_decompose.py) on the STEP. |
| "Volume is within 0.4%, so the rebuild matches!" | Run [step_audit.py](./scripts/step_audit.py) `--faces` and [diff_report.py](./scripts/diff_report.py); aggregate % hides missing fillets and notches. |
| "I measured 4.94 mm on the caliper, so I'll put `4.94` in the sketch" | Identify the nominal standard (`5.0 mm` shaft / M5 clearance) and apply intentional engineering clearance separately. |
| "Let me mechanically trace every raw STEP edge into one giant sketch" | Decompose functional intent first (core mass → cavities → holes → patterns → fillets last) so a human can edit it. |
| "I found minor missing fillets in the diff—probably close enough" | Add the missing fillets via proper ordering (`sc-edge-finishing`); only omit documented kernel limits or unprintable threads. |
