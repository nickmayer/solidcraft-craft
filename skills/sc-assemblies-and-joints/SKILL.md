---
name: sc-assemblies-and-joints
description: >-
  Use whenever building, editing, fixing, or auditing multi-part SolidCraft
  `.sc` assemblies, linking external parts, placing or repairing joints/face
  relations, replacing frozen Rigid Groups, placing fasteners/hardware so they
  follow parameter changes, driving motion links/cams/studies, or assigning
  collective assembly materials.
---

# SolidCraft Assemblies, Joints & Motion

Build every assembly the way a human physically puts the machine together. Reusable parts live in clean relative-linked files, organize cleanly in the component tree, attach to the parts they actually bolt to via real mating faces and bores, stay resilient across size/parameter changes, and leave zero unexplained DOFs or warnings.

*(Pair with `sc-cad-craft` for top-level discipline and `solidcraft-mechanisms` for SolidCraft joint/motion command syntax and coordinate math.)*

---

## 1. Assembly Structure, Tree View & Naming Hygiene (Rule #1 & Rule #2)

1. **Separate relative-linked files for reusable physical parts:**
   - Keep individual physical parts in their own `.sc` files organized cleanly into logical project folders (e.g., custom/fabricated parts vs. purchased/COTS hardware, or by subsystem) rather than modeling reusable parts inline inside the top-level assembly.
   - Never leave orphan sketches at the assembly top level.
   - Work directly in place so links remain **relative paths** (never copy assemblies through temp folders).
2. **Clean component-tree organization & naming:**
   - Group components into logical subsystems matching physical assembly stages (e.g., `frame`, `drive`, `enclosure`, `electronics`, `fasteners`) without unnecessary empty wrapper layers.
   - Use **lowercase `snake_case`** for all component names.
   - Always pass an explicit `name` on `component.insert_design` (with clear variant suffixes where helpful) so linked components never land as `"Untitled"`.
3. **Use SolidCraft's built-in Parts & Fasteners library:**
   - Insert standard screws, nuts, washers, shims, bearings, and hardware with `parts.fastener` / `parts.insert`—never hand-model standard screws.
   - Collect hardware under a dedicated `fasteners` component (so all bolts can be hidden in one click) and wrap related generated features (such as a fastener's 4–5 auto-generated features) into named `timeline.group` folders.
4. **Collective materials:**
   - Keep custom part files at `Default` material with **zero appearance overrides** when their color is controlled at the assembly level.
   - Assign shared named materials in the assembly (e.g., primary/accent housing colors, fasteners, structural frame, transparent panels, brass inserts, green PCBs) so changing one material updates every matching component collectively.

---

## 2. Joint Placement Law ("How a Human Physically Builds It")

*(Exact face-relation recipes and kinematic formulas in [joint-patterns-and-motion-math.md](./references/joint-patterns-and-motion-math.md).)*

1. **Ban magic offsets, constant coordinates, and arbitrary fixed rotations:**
   - Never position parts with `occurrence.move` expressions (they can't be cleanly stripped once jointed—delete and re-insert instead).
   - Never anchor parts with hardcoded offset constants or arbitrary angle tweaks that break when overall sizes, structural profiles, or part parameters change.
   - **Ban `joint.rigid_group` on parameter-driven or resizing geometry:** `Rigid Group` snapshots static frame-relative coordinates (`origin: [x, y, z]`) to one anchor occurrence. Whenever a frame lengthens, a panel resizes, or a sheet/gasket thickness changes, every rigid-grouped bolt, washer, T-nut, magnet, or bracket freezes in mid-air at its old coordinates. Reserve `Rigid Group` strictly for fixed-size, non-resizing sub-bundles whose internal distances can never change (and even then prefer real physical joints).
2. **Attach parts to the parts they actually bolt to:**
   - Hold a mating retainer to its housing, cross-members to their corner brackets, and doors to their hinges—NOT every part independently to the world origin or main frame.
   - Attach door/panel hardware (screws, washers, heat-sets, magnets) to the specific hinge, latch, or hole face that actually holds them—never rigid-grouped to the door panel or main frame.
3. **Prefer real physical attachment geometry:**
   - **Coaxial fasteners / shafts / bores:** `circle` origins on pilot bores, bearing seats, shaft axes, outer chamfer circles, or layout-sketch holes.
   - **5-Face-Relation Pattern (0 DOF, zero offsets, parameter-resilient):**
     - Mated touching faces (normals oppose): `parallel` (`flip: false`) + `point_on_plane`
     - Flush coplanar side faces (normals agree): `parallel` (`flip: true`) + `point_on_plane`
     - Third locating face (front/back): `point_on_plane`
     - Total = 2 `parallel` (locks 3 rotations) + 3 `point_on_plane` (locks 3 translations) → **0 DOF**.
     - Always pick points well inside stable faces that won't split or vanish, and verify `frame_a` / `frame_b` normals in `joint.list`.
4. **Verify orientation & `flip: true` geometrically:**
   - Never blindly toggle `flip: true` to "fix" a sideways part—check normals and confirm inertia cross-terms (`Ixy`, `Ixz`, `Iyz`) or visual snapshots match the intended hand/facing.
5. **Parameter-resilient fasteners & multi-layer stacks:**
   - Before placing any part or fastener, ask: *"Which parameters can change (envelope, chamber height, panel/gasket thickness, pose) and how will this part move?"*
   - Attach bolts, washers, heat-sets, and T-nuts via `circle` origins on the actual hole face (outer face for bolt/washer, inner face for T-nut/nut) or directly to the mating bracket/hinge/latch bore.
   - Whenever a joint requires a thickness/stack offset (e.g., through a panel or gasket), **always write it as a parameter expression** (`"panel_t"`, `"2 * panel_t + gasket_t"`), never a raw numeric literal.
   - Share derived locating parameters (e.g., `hinge_z_bot`, `hinge_z_mid`, `hinge_z_top`) between panel hole-layout sketches and assembly joints so resizing updates both in lockstep.

---

## 3. Grounding, DOF Hygiene & Motion Hierarchy

- **Ground ONLY the single immovable base component** (e.g., primary chassis/frame anchored to root origin). Never scatter extra `grounded: true` flags across subsystems as a shortcut for missing joints.
- **Eliminate meaningless DOFs:** Lock non-moving adjustment parts (like tensioners once set) so the assembly has **zero floating chains** and only intended motion axes stay free—or drive axes cleanly from named pose parameters so the entire assembly stays fully constrained.
- **Add realistic joint limits** (`limits: [[min, max]]`) on every moving axis (rails, carriages, doors, sliders) so parts stop at real physical travel bounds (`joint.find_limits` / `joint.sweep`).
- **Deterministic Motion Hierarchy (Fastest/Most Stable First):**
  1. **Algebraic Motion Links:** `joint.gear` (`ra`/`rb` or tooth ratio), `joint.rack_pinion`, `joint.screw` (`pitch`), `joint.motion_link` (ratios & offsets). Never use contact sets for gears, belts, or leadscrews!
  2. **Continuous Cams:** `joint.cam` (with `knife`/`roller`/`flat` follower).
  3. **Scoped Contact Sets (`contact.create`):** Reserve strictly for intermittent non-constant collisions (Geneva drives, latches, physical end-stops) with modeled clearance so parts don't start jammed.
- **Closed Kinematic Loops:** Close loops one joint at a time and check `conflicts`. If parallel paths over-constrain a planar/axial DOF, swap one redundant `revolute` for a `cylindrical`, `planar`, or `ball` release-valve joint.

---

## 4. Mandatory Assembly Verification Gate

Before saving an assembly milestone:
1. `joint.solve {"dof_free_only": true}` → zero `conflicts`, zero unintended floating/unconstrained parts.
2. **Position stability check:** Compare `occurrence.properties` bounding boxes & COM before and after adding/editing joints—parts must not jump or flip.
3. **Config & multi-category parameter flex test:** Switch every supported size/variant configuration and flex **every category of user-facing/starred parameter** in a dry run (overall envelope, subsystem/chamber heights, sheet/panel/gasket thicknesses, and pose/door angles, plus `component.set_link_parameters`); confirm `inspect_design` (`errors: []`), `joint.solve` (`conflicts: []`), `joint.inspect` (`resolves: true` on all joints), zero floating hardware, and clean visual snapshots.
4. **Interference & motion audit:** Run `inspect.interference` / `motion.interference` across operating motion studies and check internal clearances with sectioned `solidcraft-cli snapshot --section ...`.
5. **Timeline & tree hygiene:** Audit `document.inspect {"timeline": "summary"}` for zero `Untitled` entries and cleanly grouped features.

---

## Red Flags

| Thought | Do Instead |
| :--- | :--- |
| "I'll add a `+12.5 mm` offset and `90 deg` rotation on this joint to make it line up" | Align via real mating/flush faces (`parallel` + `point_on_plane`), coaxial bores, or sketch holes so it survives resizes. |
| "This part drifts when dragged, I'll just ground it" | Ground ONLY the base frame; constrain every other part via real physical joints to its parent hardware. |
| "I'll model these 20 M5 bolts with `solid.cylinder` joins" | Use `parts.fastener`, place them under `fasteners`, and group their features with `timeline.group`. |
| "I'll enable contact sets on these meshing pulleys/gears" | Use `joint.gear` / `joint.motion_link` with exact tooth/pitch ratios; contact sets jam and tank performance. |
| "The default config looks great, let's commit" | Switch through every supported size/variant configuration to catch floating pins, missing parts, or broken links. |
| "I'll put these panel bolts, washers, and magnets in a Rigid Group to the frame or door" | `Rigid Group` freezes static coordinates and detaches hardware whenever dimensions change; constrain each fastener to its hole `circle` or bracket bore with parametric offsets. |
| "I'll type `3.175 mm` or `105 mm` as the joint offset — that matches the current panel/hinge" | Use the named parameter or shared derived expression (`"panel_t"`, `"hinge_z_bot"`) so the joint moves automatically on parameter edits. |
