# solidcraft-craft

A progressive-discovery suite of **9 granular parametric 3D CAD engineering craft skills** for [SolidCraft](https://solidcraft.io), consumable natively by **Antigravity (`agy`)**, **Claude Code**, **OpenCode**, and any Agent Skills (`skills.sh`) compatible client.

These skills complement SolidCraft's built-in tool-mechanics skills (`solidcraft-modeling`, `solidcraft-editing`, `solidcraft-mechanisms`, `solidcraft-checking`, `solidcraft-sheetmetal`): while the built-in skills teach MCP command syntax and kernel traps, **`solidcraft-craft`** teaches **geometric thinking, design intent, build ordering, human-editable feature trees, physical assembly joints, reverse engineering, and DFM**.

---

## Included Skills

| Skill | Scope | References & Scripts |
| :--- | :--- | :--- |
| **`sc-cad-craft`** *(Top-Level)* | Load FIRST: geometric thinking (never brute-forcing), recommended RMS build order, tree/timeline hygiene, progressive skill router | `references/build-order-and-routing.md` |
| **`sc-parameters-and-configs`** | Pure INPUT vs. pure DERIVED parameter tables, SolidCraft expression rules, mirrored/opposite-hand & multi-variant configs, flex tests | `references/expression-and-config-patterns.md` |
| **`sc-sketching-and-constraints`** | Constraints-before-numbers, mandatory DOF 0, banning bulk `fix`, `frame: "component"`, master sketches, CV splines | `references/constraint-and-spline-guide.md` |
| **`sc-solid-bodies`** | B-Rep feature selection, resilient extents, joins-before-cuts, shell vs. fillet threshold ($R_{out} > t_{wall}$), single-body hygiene | `references/feature-selection-and-shell-rules.md` |
| **`sc-edge-finishing`** | Fillet ordering & SolidCraft error diagnosis, `tangent_chain` control, chamfer-vs-fillet DFM matrix | `references/fillet-ordering-and-dfm-matrix.md` |
| **`sc-surfacing-and-blends`** | User-escalation check, over-build & trim quads, G0/G1/G2 continuity, manual fillet rescue, hollowing lofted ducts | `references/hybrid-surfacing-playbook.md` |
| **`sc-assemblies-and-joints`** | Linked part architecture, tree-view hygiene, built-in fasteners, 5-face-relation joints, grounding, motion hierarchy, shared materials | `references/joint-patterns-and-motion-math.md` |
| **`sc-reverse-engineering`** | B-Rep/STEP decomposition, nominal design-intent recovery, physical metrology, canvases, meshes, 4-view visual diff gate | `references/metrology-and-verification-gate.md` + `scripts/{step_decompose,step_audit,diff_report}.py` |
| **`sc-dfm-and-hardware`** | FDM 3D printing (support-free 1-layer sacrificial counterbore bridges, teardrops, snap-fits, heat-sets), ISO 273 fasteners, CNC/sheet metal, DFA | `references/fdm-and-fastener-tables.md` |

---

## Installation

### Universal (`npx skills add` — AGY, Claude Code, OpenCode, etc.)
```bash
npx skills add nickmayer/solidcraft-craft        # project-local
npx skills add nickmayer/solidcraft-craft -g     # global
```

### Antigravity (`agy`) — as a Plugin
```bash
agy plugin install https://github.com/nickmayer/solidcraft-craft
```
*(Or clone into `~/.gemini/config/plugins/solidcraft-craft` for global use or `<project>/.agents/plugins/solidcraft-craft` for a single workspace.)*

### Claude Code — as a Plugin Marketplace
Inside Claude Code:
```text
/plugin marketplace add nickmayer/solidcraft-craft
/plugin install solidcraft-craft@solidcraft-craft
```

### OpenCode
Install via `npx skills add nickmayer/solidcraft-craft` (OpenCode automatically discovers `.opencode/skills/`, `.agents/skills/`, and `.claude/skills/`), **or** point `opencode.json` at a local clone:
```json
{
  "skills": {
    "paths": ["~/src/solidcraft-craft/skills"]
  }
}
```
*(Check your OpenCode version's `opencode.json` schema — older versions accept `"skills": ["..."]` directly.)*

---

## Bundled Reverse-Engineering Scripts

Located under `skills/sc-reverse-engineering/scripts/` and runnable on demand with `uv run --no-project`:
- **`step_decompose.py`** — Extracts symmetry planes, axis-aligned walls/flanges, angled bevels, cylindrical holes/bosses, fillet radii, and cones from any reference STEP solid.
- **`step_audit.py`** — Compares a `.sc` or exported STEP against a reference STEP/STL (single-part `--sc`/`--actual` + `--ref` or batch `--manifest`), reporting surface distances, unmatched analytical B-Rep faces (`--faces`), and 2×2 error heatmaps (`--render`).
- **`diff_report.py`** — Computes exact `manifold3d` boolean volume differences (red = missing, green = extra) and renders 4-view ISO/FRONT/TOP/LEFT visual diff PNGs + HTML/JSON region reports.
