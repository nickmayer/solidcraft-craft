# FDM DFM & ISO 273 Metric Hardware Reference Tables

## 1. ISO 273 Metric Fastener Clearance, Tap Drill & Head Reference (mm)

| Thread (Coarse Pitch) | Tap Drill ($D - P$) | Clearance Close (H12) | Clearance Normal (H13) | Clearance Loose (H14) | ISO 4762 SHCS Head Ø × H | Suggested SHCS Counterbore Ø × Depth |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **M2 × 0.40** | 1.60 | 2.2 | **2.4** | 2.6 | 3.8 × 2.0 | 4.4 × 2.2 |
| **M2.5 × 0.45** | 2.05 | 2.7 | **2.9** | 3.1 | 4.5 × 2.5 | 5.2 × 2.8 |
| **M3 × 0.50** | 2.50 | 3.2 | **3.4** | 3.6 | 5.5 × 3.0 | 6.0 × 3.2 *(tight print: 5.8–6.0 × 3.2)* |
| **M4 × 0.70** | 3.30 | 4.3 | **4.5** | 4.8 | 7.0 × 4.0 | 7.8 × 4.4 |
| **M5 × 0.80** | 4.20 | 5.3 | **5.5** | 5.8 | 8.5 × 5.0 | 9.3 × 5.4 |
| **M6 × 1.00** | 5.00 | 6.4 | **6.6** | 7.0 | 10.0 × 6.0 | 11.0 × 6.5 |
| **M8 × 1.25** | 6.80 | 8.4 | **9.0** | 10.0 | 13.0 × 8.0 | 14.2 × 8.6 |
| **M10 × 1.50** | 8.50 | 10.5 | **11.0** | 12.0 | 16.0 × 10.0 | 17.5 × 10.6 |
| **M12 × 1.75** | 10.20 | 13.0 | **13.5** | 14.5 | 18.0 × 12.0 | 19.5 × 12.6 |

## 2. Heat-Set Threaded Insert CAD Pilot Holes (CNC Kitchen / Standard Knurled Inserts)

| Thread | Common Insert Spec (OD × L) | CAD Pilot Hole Ø (mm) | Min Boss Wall (mm) | Blind Depth Rule | Entry Chamfer |
| :--- | :--- | :---: | :---: | :--- | :---: |
| **M2** | M2 × 3.5 × 3–4 | `3.2` | `1.2–1.5` | `insert_L + 1.0 mm` | `0.3 mm × 45°` |
| **M3** | M3 × 4.6–5.0 × 4.0–5.7 | `4.0–4.24` *(check datasheet; straight-bore variants may use `4.7`)* | `1.5–2.0` *(4 perimeters)* | `insert_L + 0.5–1.0 mm` | `0.3–0.5 mm × 45°` |
| **M4** | M4 × 6.3 × 4–8 | `5.6–5.7` | `1.6–2.0` | `insert_L + 1.0 mm` | `0.4 mm × 45°` |
| **M5** | M5 × 7.0 × 5–10 | `6.4–6.5` | `2.0–2.5` | `insert_L + 1.0 mm` | `0.5 mm × 45°` |
| **M6** | M6 × 8.0 × 6–12 | `8.0` | `2.5–3.0` | `insert_L + 1.0 mm` | `0.5 mm × 45°` |

## 3. FDM Clearances & Feature Minimums (0.4 mm Nozzle / 0.2 mm Layer)

| Fit / Feature | Recommended Value | Notes |
| :--- | :--- | :--- |
| **Sacrificial Counterbore Bridge** | `1 × layer_height` (`0.2 mm` typical) | Solid membrane between downward-opening counterbore and smaller through-hole; eliminates supports completely. |
| **Press Fit** | `0.05–0.10 mm` / side | Prefer 3–4 internal **crush ribs (`~0.2 mm` proud)** or slotted boss relief to avoid layer splitting. |
| **Snug / Alignment Pin** | `0.10–0.20 mm` / side | Good for split-part alignment keys and bearing seats (validate with a small test coupon). |
| **Sliding Fit** | `0.20–0.30 mm` / side | Tensioners, sliding doors, removable covers. |
| **Loose / Print-in-Place Hinge** | `0.40–0.50 mm` / side | Free-swinging articulated joints. |
| **Minimum Functional Wall** | `1.2 mm` (light) / `1.6 mm` (structural) | Integer multiples of `0.4 mm` extrusion width (`1.2 / 1.6 / 2.0 / 2.4 mm`). |
| **Unsupported Overhang Limit** | `≤ 45°` from vertical | Universal support-free rule across ABS/ASA/PETG/PLA. |
| **Unsupported Bridge Span** | `≤ 10 mm` | Straight path between two solid supports. |
| **Bottom Edge Treatment** | `0.4–0.5 mm × 45°` chamfer | Defeats elephant's foot & prevents bottom-fillet droop. |
| **Cantilever Snap-Fit** | Width `4–6 mm`, thickness `1.5–2.0 mm`, $L \ge 6t$ | **MUST print flat in X-Y plane** with root fillets and `0.3 mm` latch clearance; use ABS/ASA/PETG (avoid brittle PLA). |
| **Captive Metric Hex Nut Pockets** | Across-flats $+ 0.15\text{–}0.20\text{ mm}$ | M3 nut AF = `5.5 mm` → pocket `5.65–5.70 mm`; M5 nut AF = `8.0 mm` → pocket `8.20–8.40 mm`. |

## 4. Common Mechanical / Motion Hardware Envelopes (mm)

| Component | Nominal Spec | Key Mating Dimensions |
| :--- | :--- | :--- |
| **2020 Aluminum Extrusion** | 20 × 20 mm, 6 mm T-slot | Center bore M5 tap (`Ø4.2` / `Ø5.0` core), slot mouth `6.0 mm` |
| **625-2RS Bearing** | ID 5 × OD 16 × W 5 | Standard 5 mm shaft bearing |
| **F695-2RS Flanged Bearing** | ID 5 × OD 13 × W 4 (flange Ø15 × 1) | Stacked pairs with `1.0 mm` M5 shims (`Ø10 × Ø5.3 × 1`) for belt idlers |
| **608-2RS Bearing** | ID 8 × OD 22 × W 7 | Spool rollers / 8 mm shaft bearings |
| **NEMA 17 Stepper** | 42.3 × 42.3 mm face, Ø22.0 mm pilot boss | 4× M3 mounting holes on `31.0 × 31.0 mm` square; Ø5.0 mm D-shaft |
| **MGN9H Carriage** | W 20 × H 10 × L 40 (rail gap 2 mm) | 4× M3 mounting holes on `15 × 16 mm` pitch |
| **MGN12H Carriage** | W 27 × H 13 × L 45.4 (rail gap 3 mm) | 4× M3 mounting holes on `20 × 20 mm` pitch |
| **GT2 Belt** | 2 mm pitch | 6 mm or 9 mm width; ~1.38 mm belt thickness |
