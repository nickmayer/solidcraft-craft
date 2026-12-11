# Metrology, Mesh-to-CAD & Visual Diff Verification Reference

## 1. Physical Metrology Formulas

| Measurement Needed | Accurate Caliper Technique | Formula |
| :--- | :--- | :--- |
| **Hole center-to-center distance** | Measure inside-to-inside jaw span ($D_{in}$) or outside-to-outside ($D_{out}$) plus each hole diameter ($d_1, d_2$) | $C = D_{in} + \frac{d_1 + d_2}{2} = D_{out} - \frac{d_1 + d_2}{2}$ |
| **Edge-to-hole-center distance** | Measure part datum edge to near hole wall ($E_{near}$) + half hole diameter | $X_c = E_{near} + \frac{d}{2}$ |
| **Fillet radius** | Match physical radius gauge (never eyeball); cross-check by measuring flat-to-flat vs overall span | $R = \frac{W_{overall} - W_{flat}}{2}$ |
| **Metric thread size** | Measure major OD (typically $0.1\text{–}0.2\text{ mm}$ below nominal) + match pitch gauge | E.g., `Ø4.85 mm` + `0.8 mm` pitch = **M5×0.8** |

### Nominal Recovery Rule
Always map raw metrology onto standard engineering series before writing parameters:
- **Fasteners:** ISO metric coarse (M2, M2.5, M3, M4, M5, M6, M8, M10)
- **Bearings:** Standard metric series (e.g., `625`, `F695`, `608`, `6001`)
- **Extrusions & Linear Motion:** Standard nominal profiles (`2020`, `3030`, `MGN9H`/`MGN12H`)
- **Preferred radii & wall thicknesses:** Round clean values (`0.4`, `0.5`, `1.0`, `1.5`, `2.0`, `3.0`, `5.0 mm`) unless mating geometry forces an exact derived value (e.g., $R_{outer} = R_{inner} + \text{gap}$).

## 2. Mesh-to-CAD Decision Tree (When No STEP Exists)

1. **Always align mesh to world origin planes first** (primary flat face on `Z = 0`, symmetry plane on `XZ` or `YZ`, main bore on origin).
2. **Choose reconstruction path:**
   - **Clean CAD-exported prismatic STL:** Segment analytical regions (planes/cylinders/cones) → extract exact axis/plane parameters → rebuild cleanly parametrically.
   - **Noisy 3D scan or organic mesh:** Slice multiple orthographic section planes → fit analytical lines, arcs, circles, and minimal-CV splines → constrain to nominal values → rebuild via Extrude/Revolve/Loft.
3. **Never ship a faceted converted mesh as a parametric part**—faceted B-Reps have thousands of tiny triangular faces that break fillets, joints, and human edits.

## 3. Bundled Verification & Decomposition Scripts (`./scripts/`)

Run all three bundled scripts directly via `uv run --no-project` (replace `$SKILL` with the path to `sc-reverse-engineering`):

### A. Decompose a Reference STEP Before Modeling
```powershell
uv run --no-project --with build123d --with scipy python "$SKILL/scripts/step_decompose.py" `
  --step ref.step [--solid 0] [--rot-z 0] [--min-area 5.0]
```
Outputs overall size, volume, X/Y/Z symmetry planes, major axis-aligned wall/flange planes, angled bevels, cylindrical holes/bosses, fillet radii, and cones.

### B. Surface Distance + Unmatched Analytical B-Rep Face Audit
Single-part mode (directly compares a `.sc` file or exported STEP against a reference STEP/STL):
```powershell
uv run --no-project --with build123d --with scipy --with matplotlib python "$SKILL/scripts/step_audit.py" `
  --sc part.sc --ref ref.step --auto-orient --faces --clusters --render out_audit
```
*(Pass `--config <row>` for a specific configuration row, `--actual ours.step` instead of `--sc` if already exported, or `--manifest manifest.json [--only p1,p2]` for multi-part batches.)*

### C. 4-View Exact Volume Diff Report (Red = Missing, Green = Added)
Single-part mode:
```powershell
uv run --no-project --with build123d --with scipy --with trimesh --with manifold3d --with pyvista python "$SKILL/scripts/diff_report.py" `
  --sc part.sc --ref ref.step --auto-orient --out out_diff
```
*(Also supports `--actual ours.step`, `--config <row>`, or `--manifest manifest.json [--only p1,p2]`.)*

Inspect `<out>/<part>.png` (ISO / FRONT / TOP / LEFT) and `<out>/results.json` to confirm zero unexplained missing (red) or extra (green) regions.

### D. Complementary Checks
- **In-app quick comparison (dry run):** `component.insert_design {path, translate}` + `inspect.compare {a: "<rebuilt>", b: "<source>", tolerance: 0.05}`. Check **inertia cross-term signs (`Ixy`, `Ixz`, `Iyz`)** when verifying opposite-hand mirrored configurations.
- **Exact STEP XOR check (`solidcraft-checking`):** `compare_step.py actual.step reference.step` for tight $\le 10^{-3}\text{ mm}^3$ exact ports.
- **1:1 printout check (physical brackets/plates):** Export a 1:1 orthographic DXF/PDF (no fit-to-page scaling) and lay the physical part directly on top to confirm hole alignment before cutting or printing.
