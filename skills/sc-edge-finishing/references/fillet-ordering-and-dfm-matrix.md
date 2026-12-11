# Fillet Ordering, Kernel Diagnostics & Edge-Treatment DFM Reference

## 1. SolidCraft Fillet Failure Diagnosis Table

| Error / Warning | Geometric Root Cause | Proven Fix |
| :--- | :--- | :--- |
| `"A face beside its edge narrows to a point … touches another edge tangentially"` | An edge runs tangentially into an unrounded neighbor, pinching the blend strip to zero width. | Create the **neighboring face's fillet FIRST** (e.g., cavity-end rounds before channel rounds) so the second round has real faces to run onto. |
| `"largest radius that fits is X"` | Radius exceeds an adjacent step, thin floor, rib wall, or earlier blend clearance. | Round **thin floors/ribs before big cavity rounds**; verify $R < \text{strip\_width} - R_{neighbor}$. |
| Runaway fillet rounds edges meant to stay sharp | `tangent_chain` defaulted to `true` and followed tangent arcs around the part. | Set `tangent_chain: false` and pass explicit midpoint picks for only the wanted edges. |
| Pick refused (`nearest edge is X mm away` or ambiguous between two bodies) | Stale coordinate after earlier fillet moved edge, or touching bodies share an edge. | Recompute midpoint at current timeline state; pass explicit `body: "<name>"` when two bodies touch. |
| Bore/recess cuts right through where a post root fillet belongs | Doing the bore first destroys the plate ledge needed to seat the root round. | Roll timeline before the bore (`timeline.roll_to`), apply the post root round onto the intact plate, then let the bore trim through it. |
| Compound 3-edge corner still fails every solid order | Kernel rolling-ball/setback limit on degenerate sliver corner. | Check with user before escalating to `sc-surfacing-and-blends` (delete faces → trim setback → G1/G2 loft/patch → stitch), or document minor kernel-end simplification if non-functional. |

## 2. Example Production Fillet Sequences

- **Multi-cavity drive housing:**
  `Base Outline (sketch fillets)` → `PocketRounds` → `FloorRounds` → `CavityEndRounds` → `ChannelRounds` → `FrontDishRounds` → `OuterChamfer` → `RibBlends`
- **Multi-window mating retainer:**
  `HeelRound` → `HeelBottomRound` → `PocketRounds (tangent chain)` → `WindowRounds` → `SlotTopRound` → `SlotCorners (explicit)` → `FloorEndRound` → `CavityEndRounds` → `ChannelRounds` → `LipChamfer` → `LipRounds` → `InsertChamfers` → `OuterChamfer (explicit, skipping tiny sliver edges)`

## 3. Quantitative Edge-Treatment DFM Matrix

| Feature | FDM 3D Printing | CNC Machining | Injection Molding |
| :--- | :--- | :--- | :--- |
| **Build-plate / bottom outer edge** | **0.4–0.6 mm × 45° chamfer** (defeats elephant's foot & overhang droop) | 45° chamfer (0.25–0.5 mm) or drawing note "Break sharp edges" | Fillet $R_{out} = R_{in} + t_{wall}$ |
| **Top / upward outer edge** | Fillet ($R = 1\text{–}3\text{ mm}$) or 45° chamfer | 45° chamfer (cheaper than 3D ball-nose fillet) | Fillet $R_{out} = R_{in} + t_{wall}$ |
| **Internal vertical corner** | Fillet ($R \ge 1\text{–}2\text{ mm}$) for stress relief & print speed | **Fillet mandatory** ($R > R_{endmill}$, typically $\ge \frac{1}{3}$ depth) | **Fillet mandatory** ($R_{in} \ge 0.5\,t_{wall}$) |
| **Internal floor-to-wall root** | Fillet ($R = 1\text{–}2\text{ mm}$) where mating clearance permits | Leave sharp (square endmill) unless bull-nose radius requested | Fillet ($R_{in} \ge 0.5\,t_{wall}$) |
| **Hole / heat-set entry lead-in** | 0.3–0.5 mm × 45° chamfer (guides insert tip & screws cleanly) | 0.5 mm × 45° chamfer (deburr + thread/bolt lead-in) | 0.3–0.5 mm lead-in chamfer |
| **Hybrid vertical-to-bottom blend (FDM)** | Small 45° bottom chamfer (`0.5–1.0 mm`) transitioning cleanly into a larger vertical corner fillet | N/A | N/A |
