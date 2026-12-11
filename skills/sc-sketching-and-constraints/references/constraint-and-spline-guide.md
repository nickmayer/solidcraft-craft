# Sketch Constraints, Master Sketches & Spline Continuity Reference

## 1. Geometric Constraint Priority Hierarchy

Apply constraints in this order before typing dimensions:

1. **Datum Anchoring:** `coincident` to `"origin"`, or `horizontal`/`vertical` alignment to origin axes.
2. **Global Symmetry:** Construction centerline through `"origin"` + `symmetry` constraint on mirrored pairs (eliminates half your dimensions automatically).
3. **Structural Alignment:** `horizontal`, `vertical`, `collinear`, `concentric`, `midpoint`, `parallel`, `perpendicular`.
4. **Design-Intent Coupling:** `equal` (shared wall thicknesses, identical hole diameters, symmetric tab widths), `tangent` (arc-to-line smooth blends), `curvature` (G2 where Class-A smoothness is needed).
5. **Driving Dimensions:** Parametric expressions referencing named User Parameters (never duplicate numbers).

## 2. Common Causes of Leftover DOF (`dof > 0`)

| Symptom | Typical Culprit | Fix |
| :--- | :--- | :--- |
| `dof: 2` on a fully dimensioned rectangle/circle | Shape floats unanchored to `"origin"` | Anchor center or corner to `"origin"` (coincident or H+V dimensions). |
| `dof: 1` or `2` with all solid lines constrained | **Construction line endpoints** left free | Constrain construction line endpoints (`coincident` to edges or explicit length). |
| `dof: 1` on a hexagon / regular polygon | Missing regularity constraint | Add `sketch.constraint.polygon` + one `horizontal`/`vertical` edge. |
| `dof: 1` on a slot (`slot.overall` / `center_to_center`) | Slot angle or second arc center free | Dimension `a1.center` H+V to origin, and align `a2.center` H or V to `a1.center` (avoid over-constraining along slot axis). |
| `dof > 0` on a spline | Unconstrained tangent handles / CV polygon legs | Constrain endpoint positions, tangent directions (`tangent` / angle), and handle lengths (or CV polygon leg dimensions/angles). |

## 3. Master / Skeleton Sketch Checklist

Use a root master sketch when multiple features or mated components share spatial interfaces (e.g., drive routing, bearing stack, bolt-hole layout):
1. Define all global User Parameters up front.
2. Build the master sketch on an origin plane containing **only** envelopes, axes, centerlines, and mating interface lines (all `dof: 0`).
3. Keep minor details (chamfers, ribs, decorative cutouts, individual fastener counterbores) OUT of the master sketch.
4. Reference master geometry strictly downhill into feature/component sketches.
5. Note on SolidCraft assemblies: sketch holes (such as bolt-hole layout sketches on structural frame members) can drive resilient joint origins without hardcoded offsets—keep them cleanly named and constrained to the driving parameters.

## 4. Spline Craft (CV vs. Fit Point & Continuity)

- **Control Point (CV) Splines (Preferred):** Control polygon directly exposes inflection points.
  - **Degree 3 (4 CVs minimum):** Tight local control, clean single-span curves.
  - **Degree 5 (6 CVs minimum):** Smoother curvature distribution for G2 aesthetic blends.
- **Fit Point Splines:** Use only when a curve *must* pass through exact measured sample coordinates; still keep point count minimal to avoid waves/oscillations.
- **Continuity Levels:**
  - **G0 (Position):** Endpoints meet (`coincident`) — sharp corner.
  - **G1 (Tangent):** First derivatives match (`tangent`) — smooth visually, slight highlight break.
  - **G2 (Curvature):** Second derivatives match (`curvature`) — seamless reflection & airflow transition.
- **Curvature Comb Diagnostics:** Look for a smooth, monotonic comb envelope. Sudden jumps = G1-only discontinuity; zero-crossings / wild spikes = unintended S-inflection or too many points. Reduce CVs rather than fighting ripples.
