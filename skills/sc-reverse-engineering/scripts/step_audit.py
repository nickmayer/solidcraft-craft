"""Reusable STEP-vs-SolidCraft geometric fidelity audit tool.

Exports standalone .sc files and/or native assembly bodies to STEP (or takes
two STEP/STL files directly), aligns each against its reference solid, and
computes bidirectional surface distances (<0.5 mm, <1.0 mm, p95, max), volume
delta, unmatched analytical B-Rep faces, spatial discrepancy clusters, and
optional 2x2 error heatmap PNGs.

Single-part usage:
  uv run --no-project --with build123d --with scipy --with matplotlib \
      python scripts/step_audit.py --sc <part.sc> --ref <ref.step> \
      [--config <row>] [--auto-orient] [--faces] [--clusters] [--render <dir>]

  uv run --no-project --with build123d --with scipy --with matplotlib \
      python scripts/step_audit.py --actual <ours.step> --ref <ref.step> \
      [--auto-orient] [--faces] [--render <dir>]

Batch manifest usage:
  uv run --no-project --with build123d --with scipy --with matplotlib \
      python scripts/step_audit.py --manifest <manifest.json> \
      [--only name1,name2] [--force] [--faces] [--render <dir>] [--md report.md]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from build123d import Axis, Vector, import_step, import_stl
from scipy.spatial import cKDTree


def tessellate_arrays(solid, tol: float = 0.08):
    verts, tris = solid.tessellate(tol)
    v = np.array([[p.X, p.Y, p.Z] for p in verts], dtype=np.float64)
    t = np.array(tris, dtype=np.int32)
    return v, t


def sample_surface(v: np.ndarray, t: np.ndarray, density: float = 0.8, max_pts: int = 25000) -> np.ndarray:
    p0, p1, p2 = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    areas = 0.5 * np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
    total = float(areas.sum())
    n = min(max_pts, max(6000, int(total * density)))
    rng = np.random.default_rng(42)
    idx = rng.choice(len(t), size=n, p=areas / total)
    r1 = np.sqrt(rng.random(n))[:, None]
    r2 = rng.random(n)[:, None]
    return (1.0 - r1) * p0[idx] + r1 * (1.0 - r2) * p1[idx] + r1 * r2 * p2[idx]


def _point_to_triangles_dist(pts: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Vectorized exact Euclidean distance from pts (N,1,3) to triangles (N,K,3)."""
    ab = b - a
    ac = c - a
    ap = pts - a

    d1 = np.einsum("nki,nki->nk", ab, ap)
    d2 = np.einsum("nki,nki->nk", ac, ap)

    bp = pts - b
    d3 = np.einsum("nki,nki->nk", ab, bp)
    d4 = np.einsum("nki,nki->nk", ac, bp)

    cp = pts - c
    d5 = np.einsum("nki,nki->nk", ab, cp)
    d6 = np.einsum("nki,nki->nk", ac, cp)

    vc = d1 * d4 - d3 * d2
    vb = d5 * d2 - d1 * d6
    va = d3 * d6 - d5 * d4

    denom = np.where((va + vb + vc) != 0.0, va + vb + vc, 1.0)
    v_w = vb / denom
    w_w = vc / denom
    closest = a + ab * v_w[..., None] + ac * w_w[..., None]

    m_bc = (va <= 0.0) & ((d4 - d3) >= 0.0) & ((d5 - d6) >= 0.0)
    w_bc = np.clip((d4 - d3) / np.where(((d4 - d3) + (d5 - d6)) != 0.0, (d4 - d3) + (d5 - d6), 1.0), 0.0, 1.0)
    closest = np.where(m_bc[..., None], b + (c - b) * w_bc[..., None], closest)

    m_ac = (vb <= 0.0) & (d2 >= 0.0) & (d6 <= 0.0)
    w_ac = np.clip(d2 / np.where((d2 - d6) != 0.0, d2 - d6, 1.0), 0.0, 1.0)
    closest = np.where(m_ac[..., None], a + ac * w_ac[..., None], closest)

    m_ab = (vc <= 0.0) & (d1 >= 0.0) & (d3 <= 0.0)
    v_ab = np.clip(d1 / np.where((d1 - d3) != 0.0, d1 - d3, 1.0), 0.0, 1.0)
    closest = np.where(m_ab[..., None], a + ab * v_ab[..., None], closest)

    closest = np.where(((d6 >= 0.0) & (d5 <= d6))[..., None], c, closest)
    closest = np.where(((d3 >= 0.0) & (d4 <= d3))[..., None], b, closest)
    closest = np.where(((d1 <= 0.0) & (d2 <= 0.0))[..., None], a, closest)

    diff = pts - closest
    return np.sqrt(np.einsum("nki,nki->nk", diff, diff)).min(axis=1)


class MeshDistance:
    """Zero-noise-floor exact point-to-mesh distance using subdivided triangle KD-tree."""

    def __init__(self, v: np.ndarray, t: np.ndarray, max_edge: float = 4.0):
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        for _ in range(6):
            e0 = np.linalg.norm(b - a, axis=1)
            e1 = np.linalg.norm(c - b, axis=1)
            e2 = np.linalg.norm(a - c, axis=1)
            big = np.maximum(np.maximum(e0, e1), e2) > max_edge
            if not np.any(big):
                break
            sa, sb, sc = a[~big], b[~big], c[~big]
            ba, bb, bc = a[big], b[big], c[big]
            m01 = 0.5 * (ba + bb)
            m12 = 0.5 * (bb + bc)
            m20 = 0.5 * (bc + ba)
            a = np.vstack([sa, ba, m01, m20, m01])
            b = np.vstack([sb, m01, bb, m12, m12])
            c = np.vstack([sc, m20, m12, bc, m20])
        self.a, self.b, self.c = a, b, c
        cent = (a + b + c) / 3.0
        self.tree = cKDTree(cent)

    def query(self, pts: np.ndarray, k: int = 16) -> np.ndarray:
        k_use = min(k, len(self.a))
        _, idxs = self.tree.query(pts, k=k_use)
        if k_use == 1:
            idxs = idxs[:, None]
        return _point_to_triangles_dist(pts[:, None, :], self.a[idxs], self.b[idxs], self.c[idxs])


def top_clusters(pts: np.ndarray, dists: np.ndarray, thresh: float = 1.5, cell: float = 12.0, k: int = 3):
    mask = dists > thresh
    if mask.sum() < 20:
        return []
    bpts, bd = pts[mask], dists[mask]
    keys = np.floor(bpts / cell).astype(np.int32)
    buckets: dict[tuple[int, int, int], list[int]] = {}
    for i, key in enumerate(map(tuple, keys)):
        buckets.setdefault(key, []).append(i)
    ranked = sorted(buckets.values(), key=lambda idxs: (-len(idxs), -float(bd[idxs].max())))
    out = []
    for idxs in ranked[:k]:
        cpts, cd = bpts[idxs], bd[idxs]
        mn, mx = cpts.min(axis=0), cpts.max(axis=0)
        out.append({
            "pct": round(len(idxs) / len(pts) * 100.0, 2),
            "max_mm": round(float(cd.max()), 2),
            "min": [round(float(x), 1) for x in mn],
            "max": [round(float(x), 1) for x in mx],
        })
    return out


def export_if_needed(manifest: dict, entries: list[dict], cache_dir: Path, force: bool) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    native_cmds = []
    asm_path = Path(manifest.get("assembly", ""))

    for e in entries:
        if e.get("kind") == "step":
            e["_actual_step"] = Path(e["actual_step"])
            continue
        out_step = cache_dir / f"{e['name']}.step"
        e["_actual_step"] = out_step
        if e["kind"] == "standalone":
            src = Path(e["sc"])
            if force or not out_step.exists() or out_step.stat().st_mtime < src.stat().st_mtime:
                if e.get("config"):
                    sp = cache_dir / f"_config_{e['name']}.json"
                    sp.write_text(json.dumps({"commands": [
                        {"command": "config.activate", "params": {"row": e["config"]}}]}))
                    cmd = ["solidcraft-cli", "run", str(sp), "--in", str(src), "--out", str(out_step)]
                else:
                    cmd = ["solidcraft-cli", "run", str(src), "--out", str(out_step)]
                r = subprocess.run(cmd, capture_output=True, text=True)
                if r.returncode != 0:
                    e["_export_error"] = r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "export failed"
                    r2 = subprocess.run(cmd + ["--allow-errors"], capture_output=True, text=True)
                    if r2.returncode != 0 or not out_step.exists():
                        e["_fatal_error"] = e["_export_error"]
        elif e["kind"] == "native":
            if force or not out_step.exists() or out_step.stat().st_mtime < asm_path.stat().st_mtime:
                native_cmds.append({
                    "command": "file.export",
                    "params": {"path": str(out_step), "bodies": [e["body"]]},
                })

    if native_cmds:
        sp = cache_dir / "_export_native.json"
        sp.write_text(json.dumps({"commands": native_cmds}, indent=2))
        r = subprocess.run(["solidcraft-cli", "run", str(sp), "--in", str(asm_path)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"Failed exporting native bodies: {r.stderr[-400:]}")


def unmatched_ref_faces(r0, mesh_a: MeshDistance, thresh: float = 0.25, min_area: float = 4.0, top_k: int = 12):
    """Identify reference STEP faces that are not closely matched by our model."""
    misses = []
    for idx, f in enumerate(r0.faces()):
        area = float(f.area)
        if area < min_area:
            continue
        verts, tris = f.tessellate(0.15)
        if not tris:
            continue
        v = np.array([[p.X, p.Y, p.Z] for p in verts], dtype=np.float64)
        t = np.array(tris, dtype=np.int32)
        cpts = (v[t[:, 0]] + v[t[:, 1]] + v[t[:, 2]]) / 3.0
        pts = np.vstack([v, cpts])
        d = mesh_a.query(pts)
        miss_frac = float((d > thresh).mean())
        miss_area = area * miss_frac
        if miss_area < min_area:
            continue
        gt = str(f.geom_type).replace("GeomType.", "")
        fbb = f.bounding_box()
        detail = gt
        if gt == "CYLINDER":
            detail = f"CYL R={f.radius:.2f}"
        elif gt == "PLANE":
            n = f.normal_at()
            detail = f"PLANE n=({n.X:+.1f},{n.Y:+.1f},{n.Z:+.1f})"
        misses.append({
            "face": idx,
            "kind": detail,
            "area": round(area, 1),
            "miss_pct": round(miss_frac * 100.0, 0),
            "miss_area": round(miss_area, 1),
            "p95_mm": round(float(np.percentile(d, 95)), 2),
            "bb": [
                round(fbb.min.X, 1), round(fbb.min.Y, 1), round(fbb.min.Z, 1),
                round(fbb.max.X, 1), round(fbb.max.Y, 1), round(fbb.max.Z, 1),
            ],
        })
    misses.sort(key=lambda m: -m["miss_area"])
    return misses[:top_k]


def render_diff_png(name: str, vr, tr, va, ta, d_a2r: tuple, d_r2a: tuple, out_png: Path) -> None:
    """Render 2x2 visual diff PNG: REF (blue) vs OURS (gray) + Red/Orange error heatmaps (Front & Iso)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    def make_tri_colors(v, t, err_pts, err_vals, base_rgb):
        cent = (v[t[:, 0]] + v[t[:, 1]] + v[t[:, 2]]) / 3.0
        _, idx = cKDTree(err_pts).query(cent)
        e = err_vals[idx]
        cols = np.zeros((len(t), 4), dtype=np.float64)
        cols[:, :3] = base_rgb
        cols[:, 3] = 1.0
        m1 = (e > 0.5) & (e <= 1.5)
        m2 = e > 1.5
        cols[m1, :3] = [1.0, 0.55, 0.0]
        cols[m2, :3] = [0.95, 0.08, 0.08]
        return cols

    def cap_tris(v, t, cols=None, limit=12000):
        if len(t) <= limit:
            return v[t], cols
        rng = np.random.default_rng(7)
        pick = rng.choice(len(t), size=limit, replace=False)
        return v[t[pick]], (cols[pick] if cols is not None else None)

    fig = plt.figure(figsize=(14, 9), dpi=130)
    fig.suptitle(f"Visual CMM Diff: {name}  (Orange >0.5mm, Red >1.5mm)", fontsize=13, fontweight="bold")

    all_v = np.vstack([vr, va])
    mn, mx = all_v.min(axis=0), all_v.max(axis=0)
    ctr = 0.5 * (mn + mx)
    span = float(max(mx - mn)) * 0.55

    pts_a, d_a = d_a2r
    pts_r, d_r = d_r2a
    cols_a = make_tri_colors(va, ta, pts_a, d_a, [0.58, 0.62, 0.68])
    cols_r = make_tri_colors(vr, tr, pts_r, d_r, [0.32, 0.55, 0.85])

    panels = [
        (1, "REF (Missing in Red/Orange) - Front", vr, tr, cols_r, 10, -90),
        (2, "OURS (Extra in Red/Orange) - Front",  va, ta, cols_a, 10, -90),
        (3, "REF (Missing in Red/Orange) - Iso",   vr, tr, cols_r, 25, -55),
        (4, "OURS (Extra in Red/Orange) - Iso",    va, ta, cols_a, 25, -55),
    ]
    for p_idx, title, v, t, cols, elev, azim in panels:
        ax = fig.add_subplot(2, 2, p_idx, projection="3d")
        polys, pcols = cap_tris(v, t, cols)
        coll = Poly3DCollection(polys, facecolors=pcols, edgecolors="none", linewidths=0)
        ax.add_collection3d(coll)
        ax.set_xlim(ctr[0] - span, ctr[0] + span)
        ax.set_ylim(ctr[1] - span, ctr[1] + span)
        ax.set_zlim(ctr[2] - span, ctr[2] + span)
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("X"); ax.set_ylabel("Y"); ax.set_zlabel("Z")

    plt.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(out_png), bbox_inches="tight")
    plt.close(fig)


def _cube_rotations() -> list[tuple[int, int, int]]:
    """All 24 right-handed 90-degree 3D orientations as (rx, ry, rz) degrees."""
    rots = []
    bases = [(0, 0), (180, 0), (90, 0), (-90, 0), (0, 90), (0, -90)]
    for rx, ry in bases:
        for rz in (0, 90, 180, 270):
            rots.append((rx, ry, rz))
    return rots


def _apply_rot(shape, rx: float, ry: float, rz: float):
    s = shape
    if rx:
        s = s.rotate(Axis.X, rx)
    if ry:
        s = s.rotate(Axis.Y, ry)
    if rz:
        s = s.rotate(Axis.Z, rz)
    return s


def audit_entry(e: dict, check_faces: bool = False, render_dir: Path | None = None) -> dict:
    act = import_step(str(e["_actual_step"])).solids()[e.get("actual_solid_idx", 0)]
    ref_path = str(e["ref_step"])
    is_stl = ref_path.lower().endswith(".stl")
    if is_stl:
        ref = import_stl(ref_path)
    else:
        ref = import_step(ref_path).solids()[e.get("ref_solid_idx", 0)]

    if e.get("ref_rot_xyz"):
        rrx, rry, rrz = e["ref_rot_xyz"]
        ref = _apply_rot(ref, rrx, rry, rrz)

    br = ref.bounding_box()
    se = (br.max.X - br.min.X, br.max.Y - br.min.Y, br.max.Z - br.min.Z)
    r0 = ref.translate(Vector(-br.min.X, -br.min.Y, -br.min.Z))
    vr, tr = tessellate_arrays(r0)
    pts_r = sample_surface(vr, tr)
    mesh_r = MeshDistance(vr, tr)

    if e.get("rot_xyz"):
        rots = [tuple(r) for r in e["rot_xyz"]]
    elif e.get("auto_orient", False):
        rots = _cube_rotations()
    else:
        rots = [(0, 0, rz) for rz in e.get("rot_z", [0, 90, 180, 270])]

    candidates = []
    for rx, ry, rz in rots:
        s = _apply_rot(act, rx, ry, rz)
        ba = s.bounding_box()
        sa = (ba.max.X - ba.min.X, ba.max.Y - ba.min.Y, ba.max.Z - ba.min.Z)
        bdiff = max(abs(sa[i] - se[i]) for i in range(3))
        candidates.append((bdiff, (rx, ry, rz), s, ba))
    min_bdiff = min(c[0] for c in candidates)
    thresh_bdiff = max(6.0, min_bdiff + 2.5)
    filtered = [c for c in candidates if c[0] <= thresh_bdiff]

    best = None
    for bdiff, rot, s, ba in filtered:
        ca = Vector((ba.min.X + ba.max.X) / 2, (ba.min.Y + ba.max.Y) / 2, (ba.min.Z + ba.max.Z) / 2)
        cr = Vector(se[0] / 2, se[1] / 2, se[2] / 2)
        a0 = s.translate(cr - ca)
        va, ta = tessellate_arrays(a0)
        pts_a = sample_surface(va, ta)
        mesh_a = MeshDistance(va, ta)
        d_a2r = mesh_r.query(pts_a)
        d_r2a = mesh_a.query(pts_r)
        score = 0.5 * (float(d_a2r.mean()) + float(d_r2a.mean()))
        if best is None or score < best[0]:
            best = (score, rot, a0, va, ta, pts_a, mesh_a, d_a2r, d_r2a)

    if best is None:
        raise RuntimeError(f"{e['name']}: no valid rotation matched ref bbox {se}")

    _, rot, a0, va, ta, pts_a, mesh_a, d_a2r, d_r2a = best
    rz = rot[2] if rot[:2] == (0, 0) else list(rot)
    if render_dir is not None:
        render_diff_png(e["name"], vr, tr, va, ta, (pts_a, d_a2r), (pts_r, d_r2a), render_dir / f"{e['name']}_diff.png")
    w05 = 0.5 * (float((d_a2r < 0.5).mean()) + float((d_r2a < 0.5).mean())) * 100.0
    w10 = 0.5 * (float((d_a2r < 1.0).mean()) + float((d_r2a < 1.0).mean())) * 100.0
    p95_a, p95_r = float(np.percentile(d_a2r, 95)), float(np.percentile(d_r2a, 95))
    max_a, max_r = float(d_a2r.max()), float(d_r2a.max())
    ref_vol = r0.volume if not is_stl else abs(float(np.sum(np.einsum('ij,ij->i', vr[tr[:,0]], np.cross(vr[tr[:,1]], vr[tr[:,2]]))) / 6.0))
    vol_pct = (a0.volume - ref_vol) / ref_vol * 100.0 if ref_vol > 1e-6 else 0.0

    return {
        "name": e["name"],
        "kind": e["kind"],
        "subsystem": e.get("subsystem", ""),
        "rot_z": rz,
        "ref_vol": round(ref_vol, 1),
        "act_vol": round(a0.volume, 1),
        "vol_pct": round(vol_pct, 1),
        "within_05mm": round(w05, 1),
        "within_10mm": round(w10, 1),
        "p95_extra": round(p95_a, 2),
        "p95_miss": round(p95_r, 2),
        "max_extra": round(max_a, 2),
        "max_miss": round(max_r, 2),
        "extra_clusters": top_clusters(pts_a, d_a2r),
        "miss_clusters": top_clusters(pts_r, d_r2a),
        "miss_faces": (unmatched_ref_faces(r0, mesh_a) if (check_faces and not is_stl) else []),
    }


def format_markdown(results: list[dict]) -> str:
    lines = [
        "| Part | Kind | Ref Vol (mm³) | Vol Δ | < 0.5 mm | < 1.0 mm | p95 Extra / Miss (mm) | Max Extra / Miss (mm) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in results:
        lines.append(
            f"| `{r['name']}` | {r['kind']} | {r['ref_vol']:.1f} | {r['vol_pct']:+.1f}% | "
            f"{r['within_05mm']:.1f}% | {r['within_10mm']:.1f}% | "
            f"{r['p95_extra']:.2f} / {r['p95_miss']:.2f} | {r['max_extra']:.1f} / {r['max_miss']:.1f} |"
        )
    return "\n".join(lines)


def build_single_entry(args) -> tuple[dict, list[dict]]:
    if args.sc:
        src = Path(args.sc)
        entry = {
            "name": args.name or src.stem,
            "kind": "standalone",
            "sc": str(src),
            "ref_step": str(Path(args.ref)),
            "auto_orient": args.auto_orient,
        }
        if args.config:
            entry["config"] = args.config
    else:
        act = Path(args.actual)
        entry = {
            "name": args.name or act.stem,
            "kind": "step",
            "actual_step": str(act),
            "ref_step": str(Path(args.ref)),
            "auto_orient": args.auto_orient,
        }
    return {"parts": [entry]}, [entry]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", default="", help="JSON manifest for batch audit")
    ap.add_argument("--sc", default="", help="single-part SolidCraft .sc file to export & audit")
    ap.add_argument("--actual", default="", help="single-part exported STEP file to audit")
    ap.add_argument("--ref", default="", help="single-part reference STEP/STL file")
    ap.add_argument("--name", default="", help="optional part label in single-part mode")
    ap.add_argument("--config", default="", help="optional configuration row name for --sc")
    ap.add_argument("--auto-orient", action="store_true", help="search all 24 90-deg cube orientations")
    ap.add_argument("--only", default="", help="comma-separated part names to audit (manifest mode)")
    ap.add_argument("--force", action="store_true", help="force re-export all STEP files")
    ap.add_argument("--cache-dir", default="")
    ap.add_argument("--md", default="", help="optional path to write markdown table")
    ap.add_argument("--json", default="", help="optional path to write full JSON results")
    ap.add_argument("--clusters", action="store_true", help="print top >1.5mm spatial clusters")
    ap.add_argument("--faces", action="store_true", help="print unmatched reference STEP faces (>0.25mm)")
    ap.add_argument("--render", default="", help="optional directory to save visual side-by-side error heatmap PNGs")
    args = ap.parse_args()

    if args.manifest:
        manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
        entries = manifest["parts"]
        if args.only:
            want = {x.strip() for x in args.only.split(",") if x.strip()}
            entries = [e for e in entries if e["name"] in want]
        cache_dir = Path(args.cache_dir) if args.cache_dir else Path(manifest.get("cache_dir", "_audit_cache"))
    elif (args.sc or args.actual) and args.ref:
        manifest, entries = build_single_entry(args)
        cache_dir = Path(args.cache_dir) if args.cache_dir else Path(tempfile.gettempdir()) / "sc_step_audit_cache"
    else:
        raise SystemExit("Provide either --manifest <file.json> OR (--sc <part.sc> | --actual <ours.step>) --ref <ref.step>")

    export_if_needed(manifest, entries, cache_dir, args.force)

    render_dir = Path(args.render) if args.render else None
    results = []
    for e in entries:
        if e.get("_fatal_error"):
            r = {"name": e["name"], "kind": e["kind"], "subsystem": e.get("subsystem", ""),
                 "error": e["_fatal_error"], "ref_vol": 0.0, "act_vol": 0.0, "vol_pct": 0.0,
                 "within_05mm": 0.0, "within_10mm": 0.0, "p95_extra": 0.0, "p95_miss": 0.0,
                 "max_extra": 0.0, "max_miss": 0.0}
            results.append(r)
            print(f"{e['name']:28s} | EXPORT_ERROR: {e['_fatal_error']}")
            continue
        try:
            r = audit_entry(e, check_faces=args.faces, render_dir=render_dir)
            if e.get("_export_error"):
                r["export_error"] = e["_export_error"]
        except Exception as exc:
            r = {"name": e["name"], "kind": e["kind"], "subsystem": e.get("subsystem", ""),
                 "error": str(exc), "ref_vol": 0.0, "act_vol": 0.0, "vol_pct": 0.0,
                 "within_05mm": 0.0, "within_10mm": 0.0, "p95_extra": 0.0, "p95_miss": 0.0,
                 "max_extra": 0.0, "max_miss": 0.0}
            results.append(r)
            print(f"{e['name']:28s} | AUDIT_ERROR: {exc}")
            continue
        results.append(r)
        tag = " [REBUILD_ERR]" if r.get("export_error") else ""
        print(
            f"{r['name']:28s} | vol={r['vol_pct']:+5.1f}% | <0.5mm:{r['within_05mm']:5.1f}% "
            f"<1.0mm:{r['within_10mm']:5.1f}% | p95={r['p95_extra']:4.2f}/{r['p95_miss']:4.2f}mm "
            f"| max={r['max_extra']:4.1f}/{r['max_miss']:4.1f}mm{tag}"
        )
        if args.clusters:
            for c in r["extra_clusters"]:
                print(f"    +EXTRA {c['pct']:4.1f}% max={c['max_mm']:4.1f}mm  {c['min']}..{c['max']}")
            for c in r["miss_clusters"]:
                print(f"    -MISS  {c['pct']:4.1f}% max={c['max_mm']:4.1f}mm  {c['min']}..{c['max']}")
        if args.faces:
            for mf in r["miss_faces"]:
                b = mf["bb"]
                print(
                    f"    FACE#{mf['face']:3d} {mf['kind']:22s} miss={mf['miss_area']:6.1f}/{mf['area']:6.1f}mm² "
                    f"({mf['miss_pct']:3.0f}%) p95={mf['p95_mm']:4.2f}mm  "
                    f"[{b[0]},{b[1]},{b[2]}]..[{b[3]},{b[4]},{b[5]}]"
                )

    if args.md:
        Path(args.md).write_text(format_markdown(results) + "\n", encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
