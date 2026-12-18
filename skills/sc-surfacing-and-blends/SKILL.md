---
name: sc-surfacing-and-blends
description: >-
  Use whenever solid modeling tools fall short on compound organic curves,
  lofted ducts/shrouds, sculpted enclosure faces, or failed multi-edge solid
  fillets in any SolidCraft `.sc` design. Teaches over-build-and-trim surfacing,
  G1/G2 continuity, and clean solidification back to B-Rep solids.
---

# SolidCraft Hybrid Surfacing & Complex Blends

Stay in pure solid modeling whenever possible—solids are faster, simpler, and much easier for humans to edit. Escalate deliberately to **hybrid surfacing** only when compound curvature, multi-patch transitions, or failed solid fillets genuinely require surface-level control.

*(Pair with `sc-sketching-and-constraints` for CV spline discipline and `sc-solid-bodies` for solidification and hollowing.)*

---

## 1. When to Escalate (Ask the User First)

- **Confirm with the user before introducing surfacing when intent is ambiguous:** If the user did not explicitly ask for surface modeling or sculpted/organic geometry, **pause and check whether escalating from solids to hybrid surfacing is acceptable**—surface quilts add timeline complexity and reduce editability compared to prismatic solids.
- **Try a Solid Alternative First:**
  - Compound-curved enclosure? Try **Boolean Intersect** of two clean orthogonal 2D extrudes/lofts before building a 3D surface cage.
  - Hollow lofted duct? Build an outer solid loft + an inner `CavityTool` loft and boolean-subtract once (avoiding `solid.shell` on lofted faces).
  - Failing solid fillet? First try reordering neighboring fillets (see `sc-edge-finishing`).
- **Escalate to Hybrid Surfacing When (with user alignment):**
  - A smooth sculpted face must replace a planar face on a solid (`Replace Face` / split-and-stitch).
  - A duct, shroud, or ergonomic housing transitions across curved boundaries requiring G1/G2 continuity.
  - A 3-edge rolling-ball solid fillet pinches out or fails across every order and needs a clean manual setback blend.

---

## 2. Core Surfacing Principles ("Over-Build & Trim")

*(Detailed workflows in [hybrid-surfacing-playbook.md](./references/hybrid-surfacing-playbook.md).)*

1. **Over-Build and Trim — Never Pinch Corners:**
   Build primary surfaces slightly larger than their final boundaries as clean **4-sided quad patches**, intersect them, and **Trim** away excess. Never force a single loft into a degenerate 3-sided triangular pinch point—degenerate poles break downstream fillets and offsets.
2. **Primary → Secondary → Blend Hierarchy:**
   - Construct large, low-degree **primary surfaces** first from minimal-CV sketches (Degree 3, 4–6 CVs).
   - Add **secondary transition surfaces** (`Loft` with clean rails that pierce every profile, or `Sweep` with guide rail/surface).
   - Build **blend patches** last across trimmed setback openings.
3. **Helper / Ruled Surfaces for Continuity:**
   Pull clean tangent or drafted helper surfaces off complex 3D edges so subsequent `Loft` or `Patch` features have real surface edges to anchor **G1 (Tangent)** or **G2 (Curvature)** continuity (bare 2D sketch lines cannot carry G1/G2 surface continuity).
4. **Continuity Selection:**
   - **G0 (Position):** Crisp mechanical creases / parting lines.
   - **G1 (Tangent):** Standard mechanical transitions & internal ducts.
   - **G2 (Curvature):** Seamless aesthetic housings & airflow shrouds where highlight/slope kinks matter.

---

## 3. Rescuing Failed Solid Fillets & Solidifying Cleanly

- **Manual Blend Rescue Workflow:**
  1. Open the solid by removing the pinched corner faces (converting locally to a surface quilt).
  2. Trim clean, symmetric setback curves on the surrounding faces.
  3. Bridge the 4-sided opening with a **Surface Loft** (preferred over multi-sided Patch when directional flow matters) with G1/G2 edge continuity.
  4. **Stitch** the surface quilt back into a watertight closed solid body and verify `closed: true` via `measure`.
- **Three Ways Back to a Solid Body:**
  1. **Stitch:** Sew a closed watertight surface shell into a solid (`closed: true`, zero free edges).
  2. **Thicken:** Offset an open or stitched surface quilt by `wall_t` directly into a uniform-wall solid (often succeeds where solid `Shell` fails on organic forms).
  3. **Boundary Fill / Split + Combine:** Intersect overlapping surface sheets and construction planes into a sealed cell cage and extract the enclosed volume as a solid.
- **Lock Freeform Early, Attach Mechanical Features Downstream:**
  Keep sculpted/organic surfaces early in the Core stage so all functional engineering features (mounting bosses, ribs, holes, threaded inserts) attach cleanly downstream to stable B-Rep datums.

---

## Red Flags

| Thought | Do Instead |
| :--- | :--- |
| "This solid fillet failed, so I'll silently switch the whole part to surface patchwork" | Check with the user first if surfacing wasn't requested; try fillet reordering or orthogonal solid `Intersect` first. |
| "I'll build a 3D spline cage for this compound shroud" | Check if two orthogonal 2D extrudes/lofts combined via `Intersect` produce the exact shape cleanly. |
| "My loft pinched to a point on one corner; I'll fillet over it" | Over-build a 4-sided quad patch and **Trim** to eliminate the degenerate triangular pole. |
| "I'll apply G2 continuity directly from a bare 2D sketch line" | Loft/extrude a tangent helper surface first so G1/G2 continuity binds to a real surface edge. |
| "Stitch left a tiny open gap; I'll export STL anyway" | Never leave an unclosed surface body for a solid part—inspect free edges, tighten trims, and confirm `closed: true` in `measure`. |
