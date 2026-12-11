---
name: sc-dfm-and-hardware
description: >-
  Use when designing greenfield functional parts for FDM 3D printing, CNC
  machining, sheet metal, or bolted mechanical assemblies in SolidCraft.
  Provides quantitative clearances, support-free sacrificial counterbore
  bridges, heat-set insert specs, ISO 273 metric fastener charts, and Design
  for Assembly (DFA) rules.
---

# SolidCraft DFM, Functional 3D Printing & Standard Hardware

Design geometry so the manufacturing process succeeds natively—without relying on slicer supports, manual filing, or unmachinable toolpaths.

*(Pair with `sc-cad-craft` for datum/build order, `sc-edge-finishing` for edge DFM, and `solidcraft-sheetmetal` for sheet-metal bend commands.)*

---

## 1. Functional FDM 3D Printing Rules (0.4 mm Nozzle, 0.2 mm Layer)

*(Complete quantitative lookup tables in [fdm-and-fastener-tables.md](./references/fdm-and-fastener-tables.md).)*

### High-Value Pattern: Support-Free Counterbores (1-Layer Sacrificial Bridges)
Whenever a printed part has a **downward-opening counterbore** (printing with the larger counterbore underneath a smaller concentric through-hole), a plain step creates an unsupported circular ring printed in mid-air. **Always solve this in CAD with a 1-layer sacrificial bridge:**
- Insert a solid **`bridge_t` (`1 × layer_height`, typically `0.2 mm`) membrane** directly above the counterbore ceiling, separating the counterbore from the smaller through-hole above it.
- In SolidCraft, model this right after the hole feature: cut the counterbore from the bottom up to `cb_depth`, and start the smaller through-bore at `cb_depth + bridge_t` (so one clean solid layer bridges straight across the counterbore).
- Post-print, a single twist of a drill bit or pushing the bolt through punches out the `0.2 mm` membrane cleanly—**zero slicer supports, crisp flat bolt seat, and clean tolerances**.
- For non-circular transitions (e.g., circular hole stepping into a larger square/hex nut pocket), stack two `1 × layer_height` stepped rectangular bridges perpendicular to each other to turn the overhang into pure straight-line bridges.

### Core FDM Geometry & Orientation Rules
1. **Print-Orientation & Layer-Line Physics:**
   - Orient parts so primary bending and tensile loads run **parallel to X-Y extruded strands**, never peeling Z layer lines apart.
   - Cantilever **snap-fit arms** MUST print flat in the X-Y plane with generous root fillets ($L \ge 6t$, $t \approx 1.5\text{–}2.0\text{ mm}$, latch clearance `0.3 mm`).
2. **Walls & Structural Mass:**
   - Size thin walls as **integer multiples of extrusion line width** (`1.2`, `1.6`, `2.0`, `2.4 mm` for `0.4 mm` width) so walls print as solid continuous perimeters with zero gap-fill voids.
   - Structural engineering prints (ABS/ASA): 4 perimeters (`1.6 mm` min wall), 5 top/bottom layers (`1.0 mm`), $\ge 40\%$ infill. Avoid PLA/PETG for high-temp clamped joints prone to creep.
3. **Other Zero-Support Geometry Rules:**
   - **Overhangs:** Keep unsupported overhangs $\le 45^\circ$ from vertical.
   - **Bridges:** Keep unsupported flat spans $\le 10\text{ mm}$ straight between two solid walls.
   - **Build-plate edges:** Always add a **`0.4–0.5 mm × 45°` bottom chamfer** (never a downward fillet) to eliminate overhang curl and first-layer elephant's foot.
   - **Horizontal holes:** Add a **45° teardrop apex** (or flat-topped hex/diamond profile) to horizontal bolt holes so the top never sags.
4. **Clearances & Press Fits (Per Side, 0.4 mm Nozzle Baseline):**
   - **Press fit:** `0.05–0.10 mm` — prefer **crush ribs** (`~0.2 mm` proud) or **relief slots** over solid cylindrical press-fits so hoop stress doesn't split Z layers.
   - **Snug / locating fit:** `0.10–0.20 mm`
   - **Sliding / moving fit:** `0.20–0.30 mm`
   - **Loose / print-in-place hinge:** `0.40–0.50 mm`
   - Oversize small vertical cylindrical holes by `~0.2 mm` (or use ISO Normal/Loose clearance) to offset perimeter inward pull.
5. **Fasteners in Printed Parts:**
   - **Never model screw threads on printed parts** below `M8` (and even $\ge\text{M8}$ only vertically with `0.2–0.4 mm` clearance).
   - **Heat-set inserts:** Standard M3×5×4 uses a **`Ø4.0–4.24 mm`** CAD pilot hole (check insert datasheet), blind depth **+0.5–1.0 mm** deeper than insert length (melt reservoir), minimum **`1.5–2.0 mm`** solid boss wall (4 perimeters), and a `0.3–0.5 mm` entry chamfer.
   - **Captive nut pockets:** Win pure pull-out strength when load pulls the nut *into* solid plastic; size nut slot with `+0.15–0.20 mm` clearance across flats.

---

## 2. Standard Metric Hardware (`solid.hole` & ISO 273)

- Use `solid.hole` with `clearance: "M3"` (etc.) and `head: "ISO 4762"` (SHCS) or `"ISO 7380-1"` (BHCS) whenever standard counterbores fit, or pull exact nominal values from [fdm-and-fastener-tables.md](./references/fdm-and-fastener-tables.md).
- Default bolted clearance fit: **ISO 273 Normal (Medium / H13)** (e.g., M3 → `3.4 mm`, M4 → `4.5 mm`, M5 → `5.5 mm`, M6 → `6.6 mm`).
- **Tap-drill rule of thumb:** $\text{Tap Drill} \approx D_{nominal} - \text{Pitch}$ (M3×0.5 → `2.50 mm`, M5×0.8 → `4.20 mm`).

---

## 3. CNC Machining & Sheet Metal Quick Rules

- **CNC Milling:**
  - All internal vertical pocket corners MUST have fillets larger than standard end-mill radius ($\ge \frac{1}{3}$ pocket depth).
  - External edges: prefer **45° chamfers** over 3D contoured fillets.
  - Model **tap-drill (minor) diameter** for threaded holes (never helical threads); cap thread depth $\le 3\times D$.
  - Metal walls $\ge 0.8\text{ mm}$; default tolerance $\pm 0.13\text{ mm}$ (ISO 2768-m).
- **Sheet Metal (pair with `solidcraft-sheetmetal`):**
  - Keep inside bend radius uniform across the part at $R \ge 1T$ ($T$ = sheet thickness); never invent shop K-factors (typical `0.33–0.42` tight, `0.5` large).
  - Include bend relief cuts and internal corner radii ($\ge 0.5T$) at tabs/cutouts; keep holes $\ge 2T + R$ from bend lines.
- **Ribs & Bosses (Structural Plastic):**
  - Keep rib/gusset thickness at **40%–60% of nominal wall thickness** (60–80% acceptable in FDM); isolate bosses from outer walls with triangular gussets and base fillets.

---

## 4. Design for Assembly (DFA) & Serviceability

Before calling any mechanical part complete, mentally walk through assembling it with real tools:
- **Tool access:** Leave straight clearance for hex keys / ball-end drivers / socket wrenches (plus head-pass-through access holes if a bolt sits behind a wall).
- **Captive retention:** Retain nuts/inserts against spin-out and fall-out when assembling blind joints.
- **3-2-1 Datum Alignment:** Anchor tolerances and mating faces to the functional assembly datums (`[A]` plane, `[B]` bore/edge, `[C]` stop) to prevent tolerance stack-up.

---

## Red Flags

| Thought | Do Instead |
| :--- | :--- |
| "I'll leave this floating counterbore open—the slicer can add supports" | **Insert a 1-layer (`0.2 mm`) sacrificial bridge** between the counterbore floor and through-hole so it prints cleanly support-free. |
| "I'll model M3 threads directly into this printed bracket" | Use an M3 heat-set bore (`Ø4.0–4.24 mm`), captive hex nut pocket, or ISO clearance hole (`3.4 mm`). |
| "I'll cut a `3.0 mm` hole for an M3 bolt to pass through" | `3.0 mm` is zero clearance; use ISO 273 Normal **`3.4 mm`** (or `3.2 mm` close / `3.6 mm` loose). |
| "This snap-fit latch looks cleaner sticking straight up in Z" | Re-orient or split so the flexing cantilever prints **flat in X-Y**; vertical snap-fits shear off along layer lines. |
| "Let's make the wall `1.45 mm` thick" | Round to an integer multiple of extrusion width (`1.6 mm` = 4 × 0.4 mm perimeters) for clean solid walls. |
