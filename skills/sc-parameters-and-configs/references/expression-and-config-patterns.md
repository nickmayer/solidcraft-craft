# SolidCraft Expression & Configuration Patterns

## 1. Supported Expression Functions & Operators

- **Operators:** `+`, `-`, `*`, `/`, `^`, `%`
- **Constants:** `pi`
- **Math functions:** `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2`, `sinh`, `cosh`, `tanh`, `asinh`, `acosh`, `atanh`, `sqrt`, `abs`, `min`, `max`, `floor`, `ceil`, `round`, `mod`, `trunc`, `exp`, `ln`, `log` (base 10), `log10`, `pow`, `sign` (`sign(0) == 1`), `hypot`
- **Units:** Length defaults to `mm`; explicit units accepted (`"1 in"`, `"30 deg"`). Unitless parameters require `unit: ""`.
- **Not supported:** `if(...)`, ternary `? :`, boolean comparisons (`<`, `>`, `==`).

### Useful Closed-Form Idioms (Without `if`)
- **Clamp to range `[lo, hi]`:** `min(hi, max(lo, x))`
- **Round up to stock increment (e.g., 50 mm stock length):** `ceil(req_len / 50 mm) * 50 mm`
- **Whole-number pattern count safely ≥ 1:** `max(1, floor((span - 2*margin) / pitch) + 1)`
- **Centered pattern pitch using exact integer count:** Define `n = max(1, floor(...))` first, then compute start offset with `(n - 1) * pitch / 2` so the pattern stays centered without fractional rounding drift.

## 2. Spec-Sheet Parameter Naming Convention

Group parameters in creation order so SolidCraft's Parameters table reads top-to-bottom:

| Group | Example Names | Notes |
| :--- | :--- | :--- |
| **1. Driving Inputs (Favorited)** | `body_w`, `body_l`, `body_h`, `wall_t`, `base_span`, `extra_height` | Mark favorite; document allowed range in comment. |
| **2. Interface / Functional Datums** | `brg_od`, `brg_w`, `shaft_d`, `belt_w`, `rail_pitch` | Anchor mating hardware & clearances. |
| **3. Fasteners & Print Aids** | `bolt_clr_d`, `cb_d`, `cb_depth`, `insert_d`, `bridge_t` | Standard ISO 273 / manufacturing values. |
| **4. Edge Treatment** | `r_outline`, `r_pocket`, `r_root`, `c_bed`, `c_outer` | Keep radii/chamfers parameterized so flex tests adjust cleanly. |
| **5. Pure Derived** | `cav_y0`, `slot_len`, `hole_n`, `slope_ang` | Expressions only—zero hardcoded numbers. |

## 3. Re-Linking Rebuilt Configured Parts in Assemblies

Rebuilding a standalone `.sc` part from scratch creates new internal configuration row IDs. Whenever a configured part file is replaced:
1. Run `component.relink {component, path, configuration: "<row>"}` on each affected linked component in the assembly.
2. Run `component.update_links {}`.
3. Inspect warnings for any stale joint face references and re-verify occurrence bounding boxes.

## 4. Flex-Test Diagnostic Workflow

1. **Quick multi-parameter check:** Run a `dry_run: true` batch with `coalesce_parameters: true`, mutating 3–4 driving parameters together, then inspecting errors and `measure`.
2. **Isolating a failing parameter:** Run headless CLI one parameter at a time:
   ```powershell
   solidcraft-cli eval part.sc --param "body_w=120 mm"
   ```
   Exits non-zero and prints the exact failing feature and error message.
3. **Zero-distance walk check:** Walk each driving parameter to `min` → `max` → `default`, measuring both volume and bounding box/COM at each stop to catch silent sketch mirroring.
