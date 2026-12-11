# Build Order, Geometric Thinking & Progressive Routing Reference

## 1. Why the RMS 6-Group Order Prevents Cascading Failures

History-based B-Rep kernels assign internal IDs to faces and edges whenever features recompute. When an upstream edit splits, merges, or removes a face, any downstream feature attached to that volatile face or edge breaks (the Topological Naming Problem).

The **Resilient Modeling Strategy (RMS)** combined with **Explicit Reference Modeling** minimizes cascading failures by defaulting to macro-to-micro ordering and shallow dependency graphs (deviate only when geometry specifically requires it, and document the reason):

1. **Reference & Construction (Datums + Parameters):** Global origin planes (`XY`, `XZ`, `YZ`), explicit construction planes offset by parametric expressions, and functional axes. *Volatility: Zero.*
2. **Core Mass:** Primary volume (~80% of the solid) built from clean, simple sketches anchored to Reference planes. *Volatility: Very Low.*
3. **Details (Cavities, Bosses, Ribs, Holes):** Reference Core planes or global Datums—never chain Detail B onto Detail A's side face if both really locate from the primary datum. *Volatility: Low.*
4. **Modify (Drafts, Shells, Patterns, Mirrors):** Operate on stable Core + Detail geometry. *Volatility: Medium.*
5. **Quarantine (Solid Fillets & Chamfers):** Edge-consuming operations placed at the bottom of the timeline by default so edge-ID churn cannot break anything downstream. *Volatility: High.*

## 2. Geometric Thinking Checklist (Pre-Flight Before Tool Calls)

Write down a brief 5-point engineering plan before calling `batch`:

1. **Functional Origin (3-2-1):**
   - Primary Datum `[A]` (3 DOF): main mating or bed-contact plane (e.g., `Z = 0`).
   - Secondary Datum `[B]` (2 DOF): main shaft/bearing axis, split plane, or guide rail datum.
   - Tertiary Datum `[C]` (1 DOF): symmetry plane or end stop.
2. **Symmetry & Repetition:**
   - Mirror across `XY`/`XZ`/`YZ` rather than drawing symmetric halves twice.
   - Use 3D `solid.pattern.rectangular` / `solid.pattern.circular` instead of 2D sketch patterns.
   - If left/right or opposite-hand variants are exact mirrors, build one `.sc` with a mirror configuration instead of duplicating files.
3. **Operation Decomposition:**
   - Silhouette + large outline corners → 1 base sketch + `solid.extrude`.
   - Rotational profiles (pulleys, stepped bosses, nozzles) → `solid.revolve`.
   - Ducts / sloped hoods / compound shrouds → `solid.loft` or orthogonal `Intersect` / tool body cut.
   - Fastener holes → `solid.hole` (or `solid.cylinder` cut + pattern) + print bridge aid immediately after when needed.
4. **Analytic Numbers:**
   - Expected bounding box `[xmin..xmax, ymin..ymax, zmin..zmax]`.
   - Expected volume (or reference STEP volume & face count if reverse-engineering).
5. **Flex Ranges:**
   - Which 2–4 driving parameters will you mutate at the end (`dry_run` or `solidcraft-cli eval --param`) to prove the model truly scales?

## 3. Fusion 360 → SolidCraft Mental Model Translation

| Fusion 360 Concept | SolidCraft Equivalent / Adaptation |
| :--- | :--- |
| Rule #1 (Component first) | Separate linked `.sc` part files organized cleanly by category (e.g., custom/fabricated vs. purchased/COTS parts); logical subsystem components in the assembly tree. |
| User Parameters + Favorites | `parameters.add` (with range comments) + `parameters.favorite` for top-level driving inputs. |
| Ternary expressions `a ? b : c` | **Not supported in SolidCraft.** Express branch logic with `floor`, `mod`, `min`, `max`, `sign`, or discrete `config.row` tables. |
| Sketch solver (Black / Red lock) | `sketch.solve` must report `dof: 0` on every sketch. |
| "To Object" / "Through All" extents | `through_all: true`, `direction: "symmetric"`, or exact parametric expression heights (`"base_t + boss_h"`). |
| Rule Fillet / Edge selection | Explicit midpoint picks (`[x, y, z]` plain numbers) + `tangent_chain: false` when sharp transitions must be preserved; stored picks track edges through parameter changes. |
| As-Built / Standard Joints & Face Mates | `joint.as_built`, `joint.create` face relations (`2× parallel` + `3× point_on_plane` = 0 DOF), coaxial `circle` origins, `joint.gear`, `joint.rack_pinion`, `joint.screw`, `joint.cam`. |
| Timeline Rollback & Reorder | `timeline.roll_to`, `timeline.reorder`, `timeline.reorder_many`, `timeline.edit`, `edit.checkpoint`, `timeline.group`. |
| Standard Library / Insert Hardware | Built-in `parts.fastener` & `parts.insert` grouped cleanly via `timeline.group`. |
| Visual / Interference Verification | `measure`, `body_topology`, `inspect.compare`, `inspect.interference`, `motion.interference`, `solidcraft-cli snapshot`, `solidcraft-cli eval --param`. |

## 4. Full Skill Map

- **Always start here:** `sc-cad-craft`
- **Parameters & Variants:** `sc-parameters-and-configs`
- **2D/3D Sketching:** `sc-sketching-and-constraints`
- **Solid Features & Shelling:** `sc-solid-bodies`
- **Fillets & Chamfers:** `sc-edge-finishing`
- **Hybrid Surfacing:** `sc-surfacing-and-blends`
- **Assemblies, Joints & Motion:** `sc-assemblies-and-joints`
- **Reverse Engineering (STEP/Mesh/Calipers):** `sc-reverse-engineering`
- **DFM (FDM, CNC, Sheet Metal) & Fasteners:** `sc-dfm-and-hardware`
