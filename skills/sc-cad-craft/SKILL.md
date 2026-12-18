---
name: sc-cad-craft
description: >-
  MANDATORY first skill to load before ANY SolidCraft CAD task — creating,
  editing, fixing, auditing, parameterizing, or assembling any `.sc` part or
  assembly (via SolidCraft MCP tools like `call_command`/`batch`/`inspect_design`
  or `solidcraft-cli`). Always pair with built-in `solidcraft-*` tool skills.
  Teaches geometric thinking, parameter-change resilience, build ordering,
  human-editable invariants, and routes to specialist `sc-*` skills.
---

# SolidCraft CAD Craft (Top-Level Guide)

Model every part and assembly the way a mechanical engineer would build it—so any human or agent can open the `.sc` file, navigate a cleanly organized component tree, read the parameter table like a spec sheet, understand every feature on the timeline, change a driving dimension, and get a clean rebuild.

> **Relationship to built-in `solidcraft-*` skills:** The built-in `solidcraft-modeling`, `solidcraft-editing`, `solidcraft-mechanisms`, `solidcraft-checking`, and `solidcraft-sheetmetal` skills cover MCP JSON syntax, batching, and kernel traps. This `sc-*` suite covers **geometric thinking, design intent, build ordering, and engineering craft**. Load both layers together as needed.

---

## 1. Think Geometrically — Never Brute-Force

Before sending a single geometry-creating command, stop and reason through the part in 3D:

1. **Understand the function, not just the silhouette.** Ask *why* each feature exists: bearing seat, drive path, mating flange, threaded-insert boss, fastener clearance, or print aid. A part built from functional intent is both accurate and naturally editable; a brute-force pile of arbitrary cuts and magic numbers is neither.
2. **Choose the right geometric operation.** Do not approximate everything as stacked XY extrusions or CSG box/cylinder mashups:
   - Axisymmetric geometry → **Revolve**
   - Constant cross-section along a curve → **Sweep**
   - Transitioning ducts/shrouds/enclosures → **Loft** (or **Intersect** of two clean orthogonal profiles)
   - Symmetric halves or repeated features → model one seed, then **3D Mirror** or **3D Pattern**
   - Standard fasteners, bearings, washers, shims → **SolidCraft's built-in Parts/Fasteners library**, never hand-modeled approximations
3. **Establish a functional 3-2-1 datum origin first.** Place `(0, 0, 0)` on the primary functional feature—a bearing/shaft axis, mating split plane, mounting face, or symmetry center—aligned with the part's main axes so downstream features land on clean expressions instead of offsets.
4. **Edit in place; never brute-force regenerate.** The `.sc` file is the source of truth. Never run multi-minute trial-and-error script loops to "guess" geometry or fillets. Inspect the actual part, reason about the exact geometric cause, test hypotheses cleanly in `dry_run: true`, and edit in place using `parameters.change`, `timeline.roll_to`, `timeline.edit`, and `timeline.reorder`.
5. **Work it out as numbers first, then verify.** Compute expected bounding box, volume, and center-of-mass shifts analytically before building. Treat `ok: true` as unverified until measured geometry and visual checks confirm it.
6. **Think dynamically before every placement ("How does this move when parameters change?").** Before placing any sketch entity, feature, part, fastener, or joint, identify which driving parameters can change (envelope, subsystem/chamber heights, wall/panel/gasket thicknesses, motion poses) and anchor the geometry to real datums, derived expressions, or mating B-Rep faces/`circle` bores so it tracks every parameter edit automatically—never static coordinates or `Rigid Group` snapshots.

---

## 2. The Engineer's Build Order (Recommended Default)

Follow this recommended macro-to-micro sequence on every part so parent-child dependencies stay shallow and downstream edits rarely cascade into rebuild failures. Deviate intentionally when geometry genuinely requires it (for example, a bore trimming cleanly through a post root, or a large outer blend before shelling) and document why (see [build-order-and-routing.md](./references/build-order-and-routing.md)):

| Stage | Group | What Belongs Here | SolidCraft Rule |
| :---: | :--- | :--- | :--- |
| **1** | **Datums & Parameters** | Functional origin, construction planes/axes, grouped **pure INPUT** and **pure DERIVED** parameters | Define up front with functional names & range comments; zero magic numbers in sketches/features. |
| **2** | **Core Mass** | Primary silhouette sketch + base Extrude/Revolve/Loft (~80% of part volume) | Put large outer-outline corner radii in the base sketch as **sketch fillets**; keep solid fillet count low. |
| **3** | **Primary Cavities & Drafts** | Main pockets, channels, bearing bores, internal reliefs, mold drafts (if applicable) | Reference origin/datum planes or core planes—never chain secondary features off each other. |
| **4** | **Shell (if hollow)** | `solid.shell` for enclosures/housings | Apply *after* large structural outer fillets ($R_{out} > t_{wall}$) ONLY when faces are analytic; otherwise shell first (see `sc-solid-bodies`). |
| **5** | **Secondary Features** | Additive ribs, webs, bosses, pads, floors, dishes, recesses | **All joins before cuts** that must stay open; sink joins ~1 mm into host walls when safe. |
| **6** | **Holes, Patterns & Print Aids** | `solid.hole` / cylinders, counterbores, insert bores, 3D patterns/mirrors, 1-layer sacrificial bridges | Prefer 3D feature patterns/mirrors over 2D sketch patterns. Never model screw threads on printed parts. |
| **7** | **Edge Treatment (Quarantined Last)** | Solid fillets and chamfers, grouped by function (`PocketRounds`, `ChannelRounds`, `OuterChamfer`) | Default to **after** every cut, join, hole, and pattern; order neighboring fillets thoughtfully. |
| **8** | **Variants & Configs** | Opposite-hand mirrors (`HandMirror` + `HandRemoveOrig`) + discrete variant/size configuration rows | One `.sc` file for mirrored pairs; activate the default configuration row before saving. |
| **9** | **Verification Gate** | `measure`, `inspect_design` (0 errors, 0 unexplained warnings), parameter flex test, visual/STEP diff | Every sketch at DOF 0; flex-test ALL categories of starred/user-facing parameters (envelope, subsystem heights, thicknesses/gaskets, poses) and verify 0 feature errors, 0 joint conflicts, and every joint resolves. |

---

## 3. Non-Negotiable Human-Editability Invariants

- **Every placement must flex with parameters:** Zero hardcoded coordinates, offsets, or intermediate spacings in sketches or joints; zero `Rigid Group` snapshots on parts or fasteners attached to resizing/parameter-driven geometry.
- **Single monolithic body per manufactured part** (multi-body only when intentionally modeling a multi-piece sub-part or a temporary boolean tool body that is consumed).
- **Clean tree-view & browser organization:** Group components into logical subsystems matching physical construction so anyone browsing the tree can locate, inspect, hide, or isolate sub-assemblies effortlessly—without empty/unnecessary wrapper layers.
- **Explicit, readable naming everywhere:** Name every sketch, feature, body, component, and joint after its engineering function. Zero `Untitled`, `Sketch1`, `Extrude4`, or `Body2`. Use lowercase `snake_case` for component names.
- **Clean, grouped timelines:** Group related timeline features—such as a fastener's generated features, a mounting interface, or a repeating detail cluster—into named `timeline.group` folders. Delete obsolete features cleanly (no suppressed "zombie" features) and leave zero orphan sketches at the assembly top level.
- **Zero unexplained warnings:** Every timeline `error` must be `null`. Read every `warning`; fix construction flaws instead of ignoring them, and document any unavoidable kernel limitation explicitly.
- **Tooling hygiene:** Use the SolidCraft MCP server and `solidcraft-cli` (`snapshot`, `eval`)—never screen-capture/computer-use, never save via CLI over a file open in the GUI, and work directly in place on relative paths (no temp copies).

---

## 4. Progressive Skill Router

Load the matching granular skill(s) before working in that domain:

| When Your Task Involves… | Load Craft Skill | Pair With Built-In Tool Skill |
| :--- | :--- | :--- |
| Parameter tables, expressions, mirrored/variant configs | [sc-parameters-and-configs](../sc-parameters-and-configs/SKILL.md) | `solidcraft-checking` |
| 2D/3D sketches, constraints, DOF 0, master sketches, splines | [sc-sketching-and-constraints](../sc-sketching-and-constraints/SKILL.md) | `solidcraft-modeling` |
| Extrude, Revolve, Loft, Sweep, Hole, Rib/Web, Shell, Mirror/Pattern | [sc-solid-bodies](../sc-solid-bodies/SKILL.md) | `solidcraft-modeling` |
| Solid fillets, chamfers, fillet ordering, fixing fillet failures | [sc-edge-finishing](../sc-edge-finishing/SKILL.md) | `solidcraft-editing` |
| Compound curves, lofted ducts/shrouds, rescuing failed solid blends | [sc-surfacing-and-blends](../sc-surfacing-and-blends/SKILL.md) | `solidcraft-modeling` |
| Assemblies, linked files, joints, motion links/cams, shared materials | [sc-assemblies-and-joints](../sc-assemblies-and-joints/SKILL.md) | `solidcraft-mechanisms` |
| Rebuilding from STEP/B-Rep, STL/3MF meshes, calipers, or canvases | [sc-reverse-engineering](../sc-reverse-engineering/SKILL.md) | `solidcraft-checking` |
| FDM 3D printing DfAM, heat-sets, clearances, ISO 273 fasteners, CNC/sheet metal | [sc-dfm-and-hardware](../sc-dfm-and-hardware/SKILL.md) | `solidcraft-sheetmetal` |

---

## Red Flags

| Thought | Do Instead |
| :--- | :--- |
| "Let me write a script to brute-force trial rebuilds until it fits" | Stop. Inspect the B-Rep/geometry, reason about the feature intent, and edit in place via timeline tools. |
| "I'll throw fillets on right after the base extrude while the edge is easy to see" | Default to deferring solid fillets/chamfers to Stage 7 (end of timeline). Put large outline corners in the base sketch instead. |
| "I'll just stack boxes and cylinders with hardcoded coordinates" | Define functional parameters and origin datums first; use proper B-Rep features, mirrors, and 3D patterns. |
| "The MCP call returned `ok: true`, so I'm done" | Check `measure`, `inspect_design` warnings, visual snapshot/diff, and a parameter flex test. |
| "It's faster to regenerate the whole `.sc` from scratch" | Edit the existing `.sc` in place with `parameters.change`, `timeline.roll_to`, and `timeline.reorder`. |
| "It lines up at the current size, so this hardcoded offset / Rigid Group is fine" | Ask which parameters can change; anchor via shared derived parameters, mating faces, or hole `circle` origins and verify with a flex test. |
