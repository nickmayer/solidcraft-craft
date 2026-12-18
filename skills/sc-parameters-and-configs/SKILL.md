---
name: sc-parameters-and-configs
description: >-
  Use whenever creating, editing, starring (`parameters.favorite`), or auditing
  parameter tables, mathematical expressions, hardcoded values, opposite-hand
  mirror parts, or multi-variant/multi-size configurations in any SolidCraft
  `.sc` part or assembly. Ensures clean input/derived separation, valid
  expressions, and multi-parameter flex verification.
---

# SolidCraft Parameters & Configurations

A parameter table should read like an engineering specification sheet: changing a single driving dimension updates every dependent feature, sketch, hole, and pattern cleanly without magic numbers left behind.

*(Pair with `sc-cad-craft` for overall build order and `solidcraft-checking` for range-walk scripts.)*

---

## 1. Strict Input vs. Derived Separation

1. **Pure INPUTS:** Every independent physical/functional number lives in a named input parameter—never duplicated as raw literals inside sketches or features.
2. **Pure DERIVED:** Every computed value is an expression referencing inputs (e.g., `pocket_y0 = brg_y2 + brg_w/2 + web`, `step_y = y_front + r_step`). Never hard-code a number that follows from other parameters.
3. **Shared expressions become named parameters:** If two sketches or features use the same formula, promote it to a derived parameter once.
4. **Group like a spec sheet:** Create parameters in logical blocks—e.g. `envelope`, `interfaces`, `fasteners`, `edge_treatment`, `derived`—with descriptive `snake_case` names (`floor_t`, `bolt_pitch`, `r_edge`, not `a`, `b`, `x1`).
5. **Mark driving inputs favorite (and only verified ones):** Call `parameters.favorite` on every top-level user-changeable input so humans immediately see which knobs are meant to be turned—but **never star unused, decorative, or half-wired parameters** (such as unlinked pattern counts) until they actually drive geometry cleanly under a flex test.
6. **Comment allowed ranges & flex limits:** SolidCraft does not enforce parameter bounds during edits. State the physically valid range and constraint in every parameter comment (e.g., `"whole number, 4 or more"`, `"must stay < L - front"`).
7. **Design for future extension:** When a dimension may be extended later, split cleanly into base + modifier (e.g., `nominal_height` + `extra_height = 0 mm`) and round sourced stock lengths cleanly to vendor increments using `ceil`.
8. **Delete unused parameters:** Before saving, prune dead/leftover parameters so the table stays clean.

---

## 2. SolidCraft Expression Rules & Traps

*(Full function list and branch patterns in [expression-and-config-patterns.md](./references/expression-and-config-patterns.md).)*

- **No `if` or comparison operators:** Build step/clamped logic using `floor`, `ceil`, `mod`, `min`, `max`, and `sign` (`sign(0) == 1`). For discrete mode switches (left/right hand, size tiers, mounting variants), use **Configuration Rows** (`config.row`), not fragile expression hacks.
- **Units & angles:** Always include unit suffixes (`"16 mm"`, `"30 deg"`); unitless counts use `unit: ""`. Trig inverses (`asin`, `acos`, `atan`, `atan2`) return angles and cannot be stored in a unitless parameter.
- **Counts in patterns & positions:** Solid patterns require counts `>= 1` (0 fails rebuild) and silently round fractional counts (`6.5 -> 7`), whereas position expressions use the unrounded value—causing drift. Always wrap count expressions in `round(...)` or `floor(...)` when also used for positioning.
- **Zero-distance sign-flip guard:** Choose origins and parameter ranges so no horizontal/vertical sketch distance expression ever reaches `0` (reaching `0` loses side orientation on the *subsequent* edit).
- **Fixed-value conversion:** When making an existing part parametric, add the named user parameter first (`parameters.add`), then update every feature/sketch input (`parameters.change`) to an expression referencing it.

---

## 3. Consolidating Variants (Opposite-Hand & Multi-Variant Parts)

### Opposite-Hand / Mirrored Parts
Never maintain two separate `.sc` files for exact mirror-image parts. SolidCraft placements cannot mirror (`scale -1` is refused), so put the mirror inside one `.sc` file:
1. Verify exact mirror identity first (dry-run `solid.mirror` + `inspect.compare` against the opposite-hand reference if rebuilding).
2. At the **very end of the timeline** (after edge finishing), add:
   - `HandMirror`: `solid.mirror` of the finished body across the split plane into a mirrored body
   - `HandRemoveOrig`: `solid.remove` of the original body
3. Add configuration columns (`config.column`) for both hand features:
   - Default hand row (e.g., `Left` / `Standard`): both suppressed (`true`)
   - Mirrored hand row (e.g., `Right` / `Mirrored`): both active (`false`)
4. Activate the default row before saving. In assemblies, insert with `component.insert_design {configuration: "<row>"}` and `reuse: true` for identical copies.

### Multi-Size / Variant Linked Parts
When a linked part must switch between discrete sizes or variants driven by the parent assembly (and cannot directly read parent parameters):
- Give the part its own size/variant parameters and explicit `config.row` entries for each supported variant.
- In the parent assembly, place one link per variant inside a dedicated slot component (rigid-jointed to the slot datum) and control visibility via `suppress:` columns on the assembly's matching configuration rows.
- **Avoid `config.rule` (`drive_suppression`)** for link suppression—it has been unreliable and can suppress every link on edit; use explicit config rows instead.

---

## 4. Mandatory Flex Test

Never trust a model or assembly that only builds at its default values:
1. Flex **every category of user-facing/starred parameter** to both physically valid extremes **and back to default** in a `dry_run` batch (`coalesce_parameters: true`) or via `solidcraft-cli eval part.sc --param "NAME=VALUE mm"`:
   - Overall envelope (`L / W / H`)
   - Subsystem/chamber heights, margins, and hole spacings
   - Wall, panel, sheet, and gasket thicknesses (frequently expose brittle chamfer/fillet picks and hardcoded fastener offsets)
   - Pose/motion angles (doors, sliders, linkages)
2. Confirm `inspect_design` reports `errors: []`, zero sketches exceed `dof: 0`, fillets/chamfers still track their edges, `joint.solve` has zero conflicts, `joint.inspect` reports `resolves: true` on every joint, and part positions (not just volume!) move by the analytically expected amounts.

---

## Red Flags

| Thought | Do Instead |
| :--- | :--- |
| "I'll type `42.5` in the sketch; it's just `W/2 - wall`" | Write `"W/2 - wall"` or promote it to a derived parameter. Plain numbers never follow edits. |
| "I'll copy `bracket_left.sc` to `bracket_right.sc` and flip it" | Consolidate into one `bracket.sc` with `HandMirror` + `HandRemoveOrig` and configuration rows. |
| "Let me use `if(size > 300, 10, 6)` in an expression" | SolidCraft has no `if`. Use `min`/`max`/`floor` or discrete `config.row` entries. |
| "I'll use `config.rule` `drive_suppression` for variant swaps" | Use explicit `suppress:` columns on `config.row` rows. |
| "It built cleanly at default values, so it's parametric" | Run a flex test across valid extremes and back to catch DOF flips and broken picks. |
| "I'll star every input parameter in the table so the user can change them" | Only favorite parameters that are genuinely wired end-to-end and verified in a flex test; unwired favorites mislead users and hide broken rebuilds. |
