# Hybrid Surfacing & Blend Rescue Playbook

## 1. Choosing the Right Surface Construction Tool

| Task | Tool | Critical Rule |
| :--- | :--- | :--- |
| Smooth directional bridge between 2+ sections | **Surface Loft** | Guide rails must cleanly intersect every profile plane; keep matching segment counts across profiles to prevent twist. |
| Constant cross-section along curved 3D spine | **Surface Sweep** | Maintain path radius of curvature > profile half-width; choose `Perpendicular` vs `Parallel` orientation deliberately. |
| Parting-line runoffs, draft extensions, tangent helpers | **Ruled Surface** | Pull `Tangent` or `Normal` helper strips off existing edges to feed G1/G2 constraints into adjacent Lofts. |
| Capping a 3-sided or 5+ sided opening | **Patch** | Prefer 4-sided `Loft` when flow direction matters; reserve `Patch` for multi-sided domes with G1/G2 perimeter continuity. |
| Sculpting one face of an existing prismatic solid | **Replace Face** (or Split Body) | Target surface must fully span beyond the solid face's outer boundary before replacing/splitting. |
| Extracting a watertight volume from intersecting sheets | **Boundary Fill** | Every bounding sheet/plane must overlap with zero microscopic gaps so cells seal cleanly. |

## 2. Continuity Diagnostic Guide

| Grade | Meaning | Curvature Comb | Zebra Stripes | Engineering Use |
| :---: | :--- | :--- | :--- | :--- |
| **G0** | Position only | Disconnected | Broken / misaligned across seam | Sharp functional creases, gasket steps, parting lines |
| **G1** | Tangent (matching 1st derivative) | Connected endpoints, height jump | Continuous across seam, sharp V-kink | Standard mechanical blends, internal ducts, ribs |
| **G2** | Curvature (matching 2nd derivative) | Smooth continuous comb height | Smooth flowing stripes with no kink | External consumer housings, visible shrouds, smooth airflow |

## 3. Step-by-Step Solid-to-Surface Fillet Rescue

Use only after verifying that reordering solid fillets (`sc-edge-finishing`) cannot solve a pinched 3-edge corner:
1. Take `edit.checkpoint {name: "pre_surface_rescue"}`.
2. Delete the failing blend/corner faces to open a clean boundary in the solid.
3. Trim back surrounding faces cleanly to create a symmetric 4-sided setback boundary (avoid acute < 30° corner angles).
4. Create a **Surface Loft** across opposing trimmed edges with G1/G2 continuity on all four boundaries.
5. **Stitch** all faces into a single closed solid body.
6. Verify with `measure` (`closed: true`, expected volume, zero open surface bodies left behind) and inspect a `solidcraft-cli snapshot` from 2+ angles.

## 4. SolidCraft Hollowing Workaround for Lofted Ducts

Because SolidCraft's `solid.shell` rejects lofted/swept surfaces (`offset: only bodies with planes, cylinders, cones, spheres and tori`):
1. Build the **outer loft solid** from parametric outer cross-section sketches.
2. Build an **inner `CavityTool` loft solid** whose cross-section sketches are inset by `wall_t` and whose open inlet/outlet ends overshoot the outer body by `~1–2 mm`.
3. Subtract `CavityTool` in one `solid.combine` (`operation: "cut"`) feature.
4. Verify wall thickness via `solidcraft-cli snapshot --section ...` and `measure`.
