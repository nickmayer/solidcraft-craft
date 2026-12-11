# Solid Feature Selection, Patterns & Shelling Rules Reference

## 1. Complete Molded / Shelled Enclosure Feature Sequence

When building hollow enclosures, duct housings, or plastic shells:

```text
1. Construction Datums & Pure Input/Derived Parameters
2. Core Solid Mass (base silhouette + primary loft/extrude)
3. Draft Angles (if injection-molded / cast: 1°–2° smooth, 3°–5° textured; omit for CNC/FDM)
4. Large Structural Outer Fillets (ONLY where R_out > wall_t AND adjacent faces are analytic)
5. Shell (solid.shell, removing open face(s) — OR inner CavityTool cut for lofted/swept bodies)
6. Internal Additive Features (ribs, webs at 40–60% wall_t, bosses/standoffs, mounting pads)
7. Subtractive Features & Holes (pockets, windows, fastener bores, heat-set bores, bridge layers)
8. 3D Feature Patterns & Mirrors (solid.pattern.rectangular / circular, solid.mirror)
9. Quarantined Edge Polishing (open-rim rounds, small cosmetic fillets R <= wall_t, 45° chamfers)
```

## 2. Shell vs. Fillet Threshold Math

| Condition | Order | Why |
| :--- | :--- | :--- |
| $R_{out} > t_{wall}$ (analytic faces only) | **Fillet → Shell** | Shell offsets inward by $t_{wall}$, producing concentric $R_{in} = R_{out} - t_{wall}$ and perfectly uniform wall thickness. |
| $R_{out} \le t_{wall}$ | **Shell → Fillet** | Offsetting inward by $t_{wall} \ge R_{out}$ collapses the inner arc to zero/negative radius and fails or creates sharp slivers. |
| Edge lies on a face removed by Shell (box rim) | **Shell → Fillet** | Rounding the rim before shelling breaks the open-face boundary offset. |
| Fillet joins two curved faces (sphere + cylinder) | **Shell → Fillet** | SolidCraft offset kernel rejects non-analytic blend surfaces (`only bodies with planes, cylinders, cones, spheres and tori`). |
| Body contains Loft or Sweep faces | **CavityTool Cut** (no `solid.shell`) | Build an inner offset loft/sweep body and boolean-subtract once. |

## 3. Boolean Robustness Rules in SolidCraft

- **Coincident faces:** A `Boolean retry: temporary coincident-face separation` warning means the kernel nudged coplanar faces. Check `measure` volume; eliminate the warning cleanly by:
  - Overshooting cutters `~1 mm` beyond entry/exit faces.
  - Sinking additive bosses/ribs `~1 mm` into host walls (when not piercing the far side).
  - Extruding a boss + bore together as one concentric **ring profile** rather than joining a cylinder and cutting a coaxial hole at the same position.
- **Primitive cutters on curved faces:** `solid.box` / `solid.cylinder` cutting into curved faces can fail with `the exact fallback ... takes planar faces only`. Replace with a 2D sketch profile + `solid.extrude` (`operation: "cut"`).
- **Non-uniform hole spacing:** Use `solid.pattern.rectangular` with `count_list` / `spacing_list` expressions rather than manually placing separate holes.
- **Chained mirrors/patterns:** A pattern or mirror feature cannot be listed in `features` of another pattern/mirror—either pattern the seed in 2D (`count1`/`count2`) or mirror the finished `bodies` at the end.

## 4. Compound Curved Enclosures Without Fragile 3D Splines

Instead of wrestling a complex 3D wireframe loft:
1. Extrude the **plan (top) silhouette** as Body A.
2. Extrude (or loft) the **side/front profile** as Body B.
3. Combine with `operation: "intersect"` (or trim with a clean side-profile cut).
This produces compound-curved housings whose top and side profiles remain 100% independently editable in plain 2D sketches at `dof: 0`.
