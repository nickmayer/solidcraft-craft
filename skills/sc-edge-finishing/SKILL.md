---
name: sc-edge-finishing
description: >-
  Use whenever adding, ordering, troubleshooting, or fixing solid fillets and
  chamfers in any SolidCraft `.sc` model—including edge treatments that break
  after parameter, wall-thickness, or gasket edits. Encodes fillet ordering,
  kernel error diagnosis, tangent-chain control, and DFM selection.
---

# SolidCraft Edge Finishing (Fillets & Chamfers)

Solid fillets are the most order-sensitive and fragile operation in B-Rep kernels (especially SolidCraft). Treat edge polishing as a deliberate engineering phase—never as an afterthought or a brute-force guessing loop.

*(Pair with `sc-cad-craft` for build order, `sc-solid-bodies` for shell-vs-fillet rules, and `solidcraft-editing` for timeline rollback/reordering.)*

---

## 1. The Default Timeline Rule

- **Place solid fillets and chamfers LAST in the timeline by default**, after every extrude, cavity, join, hole, and pattern. If an existing model has early solid fillets causing downstream instability, move them to the end with `timeline.reorder` / `timeline.reorder_many`.
- **Group by engineering function with descriptive names** (`PocketRounds`, `ChannelRounds`, `PostRootRounds`, `BedChamfer`, `OuterChamfer`)—never dump 40 unrelated edges into one brittle mega-fillet.
- **Parameterize every radius and chamfer** (`r_pocket`, `r_root`, `c_bed`, `c_outer`) so flex tests and edits adjust cleanly.
- **Valid intentional exceptions** (deviate deliberately and note why):
  1. Large outer-outline vertical corners → put in the Stage 2 base silhouette as **sketch fillets**.
  2. Large structural outer fillets ($R_{out} > t_{wall}$) on analytic faces before `solid.shell`.
  3. A **bore/recess that trims straight through a post root** (e.g., a large pilot bore cutting within ~2 mm of an adjacent post root) → place that root round immediately before the bore cuts through it so the round forms cleanly on the intact ledge.

---

## 2. Fillet Ordering Rules (Why Order Solves Failures)

When a SolidCraft fillet fails, **the fix is almost always ordering between fillets, not blindly splitting one fillet into 10 tiny calls**:

1. **Read the exact error message:**
   - `"A face beside its edge narrows to a point … touches another edge tangentially"` → a **neighboring fillet must be created FIRST** so the second round has real faces to run onto (e.g., cavity-end rounds before channel rounds).
   - `"largest radius that fits is …"` → a thin floor, rib, or narrow overhang strip is pinching the radius. Round **thin floors/ribs BEFORE big cavity rounds**, or check whether $R$ genuinely exceeds the available ledge width.
2. **Standard Precedence Order:**
   1. **Full-round fillets** (adaptive 3-face blends—survive wall-thickness changes automatically).
   2. **Face-tidying & thin-wall rounds first** (cavity ends, thin floors/ribs, recessed pocket interiors that give later rounds clean run-on faces).
   3. **Large radii before small radii** (so small blends wrap smoothly around large corners instead of fragmenting faces).
   4. **Concave (internal) before convex (external)** on intersecting features.
   5. **Vertical / corner edges before horizontal / perimeter edges** (lets perimeter loops run cleanly around rounded corners).
   6. **Chamfers last** (bed-face chamfers, outer edge breaks, hole lead-ins).

---

## 3. Controlling `tangent_chain` & Edge Picks

- **`tangent_chain` is `true` by default** in SolidCraft: one pick follows smooth tangent edges around an entire loop. Great for closed rims—dangerous when it spills onto edges meant to stay sharp.
- **Stop runaway chains cleanly:** Set `tangent_chain: false` and pick each intended segment explicitly by its exact midpoint `[x, y, z]`.
- **Audit the tangent warning count:** When `tangent_chain: false` leaves smooth continuations sharp, SolidCraft logs a warning naming how many tangent edges stayed sharp. Verify that exact count matches the edges intentionally left sharp (never ignore it blindly).
- **Re-check picks after reordering:** An earlier fillet can shift edge midpoints; always compute midpoints against the geometry state at that timeline position (picks must be plain numbers, and once resolved they track their edge across parameter edits).
- **Flex-test picks against wall/panel/gasket thicknesses:** Chamfers and fillets adjacent to variable-thickness panels, walls, or gaskets often fail when thickness changes (especially when referencing brittle face-pair indices), and a failed edge treatment can cascade into broken downstream assembly joints. Always flex thickness/gasket parameters in `dry_run` right after adding chamfers/fillets, and never anchor downstream joints onto chamfered/filleted faces when an unchamfered datum face exists.
- **Diagnostic workflow (no brute-force scripts):**
  1. `edit.checkpoint {name: "pre_fillet"}`
  2. `timeline.roll_to` just before the failing fillet.
  3. Inspect the adjacent faces visually (`solidcraft-cli snapshot`) and with `body_topology`.
  4. Reason which neighboring blend creates the run-on face, test the order in `dry_run: true`, and apply only the clean order.

---

## 4. Chamfer vs. Fillet DFM Decision Matrix

*(Full quantitative table in [fillet-ordering-and-dfm-matrix.md](./references/fillet-ordering-and-dfm-matrix.md).)*

| Manufacturing Process | Where to Use **Chamfers (45°)** | Where to Use **Fillets (Radii)** |
| :--- | :--- | :--- |
| **FDM 3D Printing** | **ALL build-plate / downward-facing outer edges** (`0.4–0.5 mm` at 45° — zero overhang + hides elephant's foot); fastener lead-ins; heat-set entry chamfers (`0.3–0.5 mm`). | **Upward-facing edges** and **internal vertical/root corners** (dramatically lowers stress concentration $K_t$ and reduces corner warping). |
| **CNC Machining** | **External edge breaks & assembly lead-ins** (fast linear chamfer-mill pass; avoid tiny cosmetic deburr chamfers unless functional). | **ALL internal vertical pocket corners** (must exceed end-mill radius, typically $\ge \frac{1}{3}$ pocket depth; sharp 90° internal corners cannot be milled). |
| **Injection Molding** | Only where functional lead-ins/parting features require crisp bevels. | **All internal & external corners** ($R_{in} \ge 0.5\,t_{wall}$, $R_{out} = R_{in} + t_{wall}$) to prevent stress risers and uneven cooling. |

---

## Red Flags

| Thought | Do Instead |
| :--- | :--- |
| "This fillet failed, so I'll leave it out" | Diagnose the exact kernel message; roll back and test neighboring-fillet ordering in `dry_run`. |
| "I'll write a brute-force script to test 50 random edge combinations" | Look at the part, find which adjacent face narrows to a point, and order the neighbor fillet first. |
| "I'll put a 2 mm fillet on the bottom face of this 3D-printed part" | Use a **45° chamfer** (`0.4–1.0 mm`) on build-plate/downward edges; downward fillets droop and catch elephant's foot. |
| "I'll pick all 8 edges of this rounded rectangular rim" | With `tangent_chain: true`, 1 midpoint pick rounds the whole closed tangent loop. |
| "I'll ignore the `3 edges still sharp` warning" | Confirm each of those 3 edges is *meant* to stay sharp; otherwise include them or adjust order. |
| "The chamfer rebuilt cleanly at the default panel/gasket thickness, done" | Flex wall, panel, and gasket thicknesses in `dry_run` to confirm edge picks survive and don't cascade into broken downstream joints. |
