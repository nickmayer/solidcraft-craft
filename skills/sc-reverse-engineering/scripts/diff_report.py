"""Visual 4-view volume-difference report: SolidCraft rebuilds vs reference STEP parts.

For each part, exports the rebuilt model to STEP (or takes an exported STEP),
aligns it to the reference solid, computes exact manifold3d boolean volume
differences (filtering out <0.1 mm tessellation skins via morphological opening):

  red   = volume in the reference part that our rebuild is missing (ref - ours)
  green = volume our rebuild adds that the reference lacks         (ours - ref)

and renders ISO / FRONT / TOP / LEFT views over a translucent reference outline.
Writes <out>/<part>.png, <out>/results.json, and <out>/index.html.

Single-part usage:
  uv run --no-project --with build123d --with scipy --with trimesh --with manifold3d --with pyvista \
      python scripts/diff_report.py --sc <part.sc> --ref <ref.step> --out <dir> \
      [--config <row>] [--auto-orient] [--force]

  uv run --no-project --with build123d --with scipy --with trimesh --with manifold3d --with pyvista \
      python scripts/diff_report.py --actual <ours.step> --ref <ref.step> --out <dir> [--auto-orient]

Batch manifest usage:
  uv run --no-project --with build123d --with scipy --with trimesh --with manifold3d --with pyvista \
      python scripts/diff_report.py --manifest <manifest.json> --out <dir> \
      [--only a,b] [--cache-dir <dir>] [--force]
"""
from __future__ import annotations

import argparse
import html
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import step_audit as sa  # noqa: E402
from build123d import Vector, import_step, import_stl  # noqa: E402

# Differences thinner than DELTA (skins from tessellation and tiny offsets) are
# removed by a morphological opening; pieces smaller than MIN_VOL are dropped.
DELTA = 0.1        # mm
MIN_VOL = 0.5      # mm^3


def align(e: dict):
    """Return (ref_solid, our_solid, rotation) aligned the way step_audit scores them."""
    act = import_step(str(e["_actual_step"])).solids()[e.get("actual_solid_idx", 0)]
    ref_path = str(e["ref_step"])
    ref = import_stl(ref_path) if ref_path.lower().endswith(".stl") else \
        import_step(ref_path).solids()[e.get("ref_solid_idx", 0)]
    if e.get("ref_rot_xyz"):
        ref = sa._apply_rot(ref, *e["ref_rot_xyz"])
    br = ref.bounding_box()
    se = (br.max.X - br.min.X, br.max.Y - br.min.Y, br.max.Z - br.min.Z)
    r0 = ref.translate(Vector(-br.min.X, -br.min.Y, -br.min.Z))
    vr, tr = sa.tessellate_arrays(r0)
    pts_r = sa.sample_surface(vr, tr)
    if e.get("rot_xyz"):
        rots = [tuple(r) for r in e["rot_xyz"]]
    elif e.get("auto_orient", False):
        rots = sa._cube_rotations()
    else:
        rots = [(0, 0, rz) for rz in e.get("rot_z", [0, 90, 180, 270])]
    cands = []
    for rot in rots:
        s = sa._apply_rot(act, *rot)
        ba = s.bounding_box()
        sz = (ba.max.X - ba.min.X, ba.max.Y - ba.min.Y, ba.max.Z - ba.min.Z)
        cands.append((max(abs(sz[i] - se[i]) for i in range(3)), rot, s, ba))
    lim = max(6.0, min(c[0] for c in cands) + 2.5)
    best = None
    for bd, rot, s, ba in cands:
        if bd > lim:
            continue
        ca = Vector((ba.min.X + ba.max.X) / 2, (ba.min.Y + ba.max.Y) / 2, (ba.min.Z + ba.max.Z) / 2)
        a0 = s.translate(Vector(se[0] / 2, se[1] / 2, se[2] / 2) - ca)
        va, ta = sa.tessellate_arrays(a0)
        score = 0.5 * (float(sa.MeshDistance(vr, tr).query(sa.sample_surface(va, ta)).mean())
                       + float(sa.MeshDistance(va, ta).query(pts_r).mean()))
        if best is None or score < best[0]:
            best = (score, rot, a0)
    if best is None:
        raise RuntimeError(f"{e['name']}: no orientation matches the reference box {se}")
    return r0, best[2], best[1]


def _sew(shape):
    """Sew the faces of a B-rep so shared edges are meshed once (closes seam gaps)."""
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Sewing
    from build123d import Shape
    sw = BRepBuilderAPI_Sewing(1e-3)
    sw.Add(shape.wrapped)
    sw.Perform()
    return Shape.cast(sw.SewedShape())


def fix_cracks(tm, eps=2e-3, rounds=8):
    """Close T-junction cracks: split each open edge at the open-boundary vertices lying on it."""
    import trimesh
    V = np.asarray(tm.vertices)
    F = np.asarray(tm.faces).copy()
    for _ in range(rounds):
        e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
        u, inv, cnt = np.unique(e, axis=0, return_inverse=True, return_counts=True)
        open_e = np.where(cnt[inv] == 1)[0]
        if not len(open_e):
            break
        bv = np.unique(e[open_e])
        new, drop = [], set()
        for k in open_e:
            fi, side = k % len(F), k // len(F)
            if fi in drop:
                continue
            i0, i1 = F[fi][side], F[fi][(side + 1) % 3]
            i2 = F[fi][(side + 2) % 3]
            a, b = V[i0], V[i1]
            ab = b - a
            L2 = ab @ ab
            if L2 == 0:
                continue
            P = V[bv]
            tpar = ((P - a) @ ab) / L2
            dist = np.linalg.norm(P - (a + tpar[:, None] * ab), axis=1)
            ok = (tpar > 1e-6) & (tpar < 1 - 1e-6) & (dist < eps) & (bv != i0) & (bv != i1)
            if not ok.any():
                continue
            j = bv[ok][np.argmin(tpar[ok])]
            drop.add(fi)
            new += [[i0, j, i2], [j, i1, i2]]
        if not new:
            break
        F = np.vstack([np.delete(F, list(drop), axis=0), np.array(new)])
    return trimesh.Trimesh(V, F, process=False)


def split_pinches(tm, bad_edges):
    """Make edge-touching geometry manifold by giving each touching sheet its own vertex copy."""
    import trimesh
    V = [*np.asarray(tm.vertices)]
    F = np.asarray(tm.faces).copy()
    badset = {tuple(e) for e in np.sort(bad_edges, axis=1)}
    for v in sorted({int(x) for e in bad_edges for x in e}):
        fs = np.where((F == v).any(axis=1))[0]
        parent = {f: f for f in fs}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        by_edge = {}
        for f in fs:
            tri = list(F[f])
            i = tri.index(v)
            for a_, b_ in ((tri[i], tri[(i + 1) % 3]), (tri[(i - 1) % 3], tri[i])):
                by_edge.setdefault(tuple(sorted((a_, b_))), []).append((f, (a_, b_)))
        for key, uses in by_edge.items():
            if key in badset:
                fwd = [f for f, d in uses if d == key]
                rev = [f for f, d in uses if d != key]
                pairs = list(zip(fwd, rev))
            else:
                pairs = [(uses[0][0], uses[1][0])] if len(uses) == 2 else []
            for x, y in pairs:
                parent[find(x)] = find(y)
        groups = {}
        for f in fs:
            groups.setdefault(find(f), []).append(f)
        for g in list(groups.values())[1:]:
            V.append(V[v].copy())
            nv = len(V) - 1
            for f in g:
                F[f][F[f] == v] = nv
    return trimesh.Trimesh(np.array(V), F, process=False)


def to_manifold(shape, tol=0.02):
    """Tessellate a solid (or take a (verts, faces) mesh) into a closed manifold, repairing seams if needed."""
    import manifold3d as m3
    import trimesh
    tries = []
    if hasattr(shape, "tessellate"):
        tries.append(sa.tessellate_arrays(shape, tol))
        try:
            tries.append(sa.tessellate_arrays(_sew(shape), tol))
        except Exception:
            pass
    else:
        tries.append(shape)
    last = None
    for v, t in tries:
        for digits in (6, 5, 4, 3):
            tm = trimesh.Trimesh(v, t, process=True)
            tm.merge_vertices(digits_vertex=digits)
            tm.update_faces(tm.nondegenerate_faces())
            tm.update_faces(tm.unique_faces())
            split = False
            e = np.sort(tm.edges, axis=1)
            u, inv, cnt = np.unique(e, axis=0, return_inverse=True, return_counts=True)
            if (cnt > 2).any():
                tm = split_pinches(tm, u[cnt > 2])
                split = True
            if not tm.is_watertight:
                tm = fix_cracks(tm)
                tm.merge_vertices(digits_vertex=digits)
                tm.update_faces(tm.nondegenerate_faces())
            if not tm.is_watertight:
                trimesh.repair.fill_holes(tm)
            trimesh.repair.fix_winding(tm)
            trimesh.repair.fix_inversion(tm)
            mesh = m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                           tri_verts=np.asarray(tm.faces, np.uint32))
            if not split:
                mesh.merge()
            try:
                mf = m3.Manifold(mesh)
            except Exception as ex:
                last = ex
                continue
            if mf.status() == m3.Error.NoError and mf.volume() > 0:
                return mf, tm
            last = mf.status()
    raise RuntimeError(f"could not make a closed mesh ({last})")


def refine_translation(ref_tm, our_tm, iters=30):
    """Fine-fit the translation (rotation stays exact) with a trimmed nearest-surface fit."""
    pts = our_tm.sample(6000, seed=3) if "seed" in our_tm.sample.__code__.co_varnames else our_tm.sample(6000)
    t = np.zeros(3)
    for _ in range(iters):
        q, _, _ = ref_tm.nearest.on_surface(pts + t)
        d = q - (pts + t)
        n = np.linalg.norm(d, axis=1)
        k = n <= np.quantile(n, 0.7)
        step = d[k].mean(0)
        t += step
        if np.linalg.norm(step) < 1e-5:
            break
    return t


_DIRS = [np.array(v, float) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))] + \
        [np.array((x, y, z), float) / np.sqrt(3) for x in (1, -1) for y in (1, -1) for z in (1, -1)]


def grow(mf, d):
    """Approximate a d-dilation: the union of copies shifted d in 14 directions."""
    import manifold3d as m3
    return m3.Manifold.batch_boolean([mf] + [mf.translate(tuple(v * d)) for v in _DIRS], m3.OpType.Add)


def opened_diff(a, b, d=DELTA):
    """a - b without the parts thinner than d (morphological opening of the difference)."""
    raw = a - b
    core = a - grow(b, d)
    return raw ^ grow(core, d), raw.volume()


def pieces(mf):
    """Split a manifold into connected pieces, dropping crumbs."""
    import trimesh
    keep, noise = [], 0.0
    for p in mf.decompose():
        vol = p.volume()
        if vol < MIN_VOL:
            noise += vol
            continue
        m = p.to_mesh()
        tm = trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)
        keep.append((vol, tm))
    keep.sort(key=lambda k: -k[0])
    return keep, noise


def render(name: str, ref_tm, miss, add, out_png: Path, title: str):
    import pyvista as pv
    pv.OFF_SCREEN = True

    def pvm(tm):
        f = np.hstack([np.full((len(tm.faces), 1), 3), tm.faces]).astype(np.int64).ravel()
        return pv.PolyData(np.asarray(tm.vertices, float), f)

    ref = pvm(ref_tm)
    edges = ref.extract_feature_edges(feature_angle=35, boundary_edges=False, non_manifold_edges=False,
                                      manifold_edges=False)
    views = [("ISO", "iso"), ("FRONT", "xz"), ("TOP", "xy"), ("LEFT", "yz")]
    p = pv.Plotter(off_screen=True, shape=(2, 2), window_size=(1600, 1200), border=True, border_color="#cccccc")
    for i, (label, cam) in enumerate(views):
        p.subplot(i // 2, i % 2)
        p.set_background("white")
        p.add_mesh(ref, color="#9aa4b1", opacity=0.13, smooth_shading=False, show_scalar_bar=False)
        p.add_mesh(edges, color="#3b4250", line_width=1.2)
        for col, edge, lst in (("#e0262b", "#7a0d10", miss), ("#1fa64a", "#0b5223", add)):
            for _, tm in lst:
                m = pvm(tm)
                p.add_mesh(m, color=col, opacity=1.0)
                p.add_mesh(m.extract_feature_edges(feature_angle=40, boundary_edges=False,
                                                   non_manifold_edges=False, manifold_edges=False),
                           color=edge, line_width=1.5)
        if cam == "iso":
            p.view_isometric()
        elif cam == "xz":
            p.view_xz()
        elif cam == "xy":
            p.view_xy()
        else:
            p.view_yz(negative=True)
        if cam != "iso":
            p.enable_parallel_projection()
        p.reset_camera()
        if cam == "iso":
            p.camera.zoom(1.3)
        else:
            ext = np.ptp(np.asarray(ref.points), axis=0)
            w, h = {"xz": (ext[0], ext[2]), "xy": (ext[0], ext[1]), "yz": (ext[1], ext[2])}[cam]
            p.camera.parallel_scale = 1.08 * max(h / 2, w / 2 / (4 / 3))
        p.add_text(label, position="upper_left", font_size=12, color="#222222")
    p.subplot(0, 0)
    p.add_text("red = missing in rebuild   green = added by rebuild", position="upper_right", font_size=9, color="#444444")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    p.screenshot(str(out_png))
    p.close()


def region_text(tm_list):
    rows = []
    for vol, tm in tm_list[:8]:
        lo, hi = tm.bounds
        c = (lo + hi) / 2
        rows.append(dict(vol=round(vol, 1), centre=[round(x, 1) for x in c], size=[round(x, 1) for x in hi - lo]))
    return rows


def run_part(e: dict, out: Path) -> dict:
    r0, a0, rot = align(e)
    ref_mf, ref_tm = to_manifold(r0)
    our_mf, our_tm = to_manifold(a0)
    t = refine_translation(ref_tm, our_tm)
    our_mf = our_mf.translate(tuple(t))
    m_open, m_raw = opened_diff(ref_mf, our_mf)
    a_open, a_raw = opened_diff(our_mf, ref_mf)
    miss, _ = pieces(m_open)
    add, _ = pieces(a_open)
    vm, va = sum(v for v, _ in miss), sum(v for v, _ in add)
    miss_noise, add_noise = m_raw - vm, a_raw - va
    title = (f"{e['name']}: red = missing {vm:.1f} mm³, green = added {va:.1f} mm³ "
             f"(ref {ref_mf.volume():.1f}, ours {our_mf.volume():.1f})")
    render(e["name"], ref_tm, miss, add, out / f"{e['name']}.png", title)
    return dict(name=e["name"], subsystem=e.get("subsystem", ""), rot=list(rot), shift=[round(x, 3) for x in t],
                ref_vol=round(ref_mf.volume(), 1), our_vol=round(our_mf.volume(), 1),
                missing=round(vm, 1), added=round(va, 1), noise=round(miss_noise + add_noise, 1),
                missing_regions=region_text(miss), added_regions=region_text(add))


def write_html(results: list[dict], out: Path):
    rows = []
    for r in results:
        if "error" in r:
            rows.append(f"<section><h2>{html.escape(r['name'])}</h2><p class=err>{html.escape(r['error'])}</p></section>")
            continue
        pct = lambda v: 100 * v / r["ref_vol"] if r["ref_vol"] else 0  # noqa: E731
        regs = "".join(
            f"<tr><td class={'m' if k == 'missing_regions' else 'a'}>{'missing' if k == 'missing_regions' else 'added'}</td>"
            f"<td>{g['vol']}</td><td>{g['centre']}</td><td>{g['size']}</td></tr>"
            for k in ("missing_regions", "added_regions") for g in r[k])
        rows.append(f"""<section><h2>{html.escape(r['name'])} <small>{html.escape(r['subsystem'])}</small></h2>
<p>Ref {r['ref_vol']} mm³ · ours {r['our_vol']} mm³ ·
<span class=m>missing {r['missing']} mm³ ({pct(r['missing']):.2f}%)</span> ·
<span class=a>added {r['added']} mm³ ({pct(r['added']):.2f}%)</span> ·
thinner than {DELTA} mm (not drawn) {r['noise']} mm³</p>
<img src="{html.escape(r['name'])}.png" alt="{html.escape(r['name'])} difference views">
<details><summary>Largest regions (mm, centre measured from the reference part's bounding-box corner)</summary>
<table><tr><th></th><th>mm³</th><th>centre</th><th>size</th></tr>{regs}</table></details></section>""")
    (out / "index.html").write_text(f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Rebuild vs reference: volume differences</title>
<style>body{{font:14px system-ui,sans-serif;margin:24px auto;max-width:1240px;color:#222}}img{{width:100%;border:1px solid #ddd}}
.m{{color:#c81e23;font-weight:600}}.a{{color:#178a3c;font-weight:600}}section{{margin-bottom:40px}}small{{color:#888;font-weight:400}}
table{{border-collapse:collapse}}td,th{{padding:2px 10px;border-bottom:1px solid #eee;text-align:left}}.err{{color:#c81e23}}</style></head><body>
<h1>Rebuilt parts vs reference STEP: volume differences</h1>
<p>Translucent grey with dark edges: the reference part. <span class=m>Red</span>: volume the reference part has and our rebuild lacks.
<span class=a>Green</span>: volume our rebuild adds. Differences thinner than {DELTA} mm (tessellation skins and sub-0.1 mm offsets) and pieces under {MIN_VOL} mm³ are left out; their total is listed as noise.</p>
{''.join(rows)}</body></html>""", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", default="", help="JSON manifest for batch visual diff")
    ap.add_argument("--sc", default="", help="single-part SolidCraft .sc file")
    ap.add_argument("--actual", default="", help="single-part exported STEP file")
    ap.add_argument("--ref", default="", help="single-part reference STEP/STL file")
    ap.add_argument("--name", default="", help="optional part label in single-part mode")
    ap.add_argument("--config", default="", help="optional configuration row name for --sc")
    ap.add_argument("--auto-orient", action="store_true", help="search all 24 90-deg cube orientations")
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--cache-dir", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    if a.manifest:
        manifest = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
        only = {s for s in a.only.split(",") if s}
        entries = [e for e in manifest["parts"] if not only or e["name"] in only]
        cache_dir = Path(a.cache_dir or manifest.get("cache_dir", "_audit_cache"))
    elif (a.sc or a.actual) and a.ref:
        manifest, entries = sa.build_single_entry(a)
        cache_dir = Path(a.cache_dir) if a.cache_dir else Path(tempfile.gettempdir()) / "sc_diff_report_cache"
    else:
        raise SystemExit("Provide either --manifest <file.json> OR (--sc <part.sc> | --actual <ours.step>) --ref <ref.step>")

    sa.export_if_needed(manifest, entries, cache_dir, a.force)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    results = []
    for e in entries:
        try:
            if e.get("_fatal_error"):
                raise RuntimeError(f"export failed: {e['_fatal_error']}")
            r = run_part(e, out)
            print(f"{r['name']}: missing {r['missing']} mm³, added {r['added']} mm³", flush=True)
        except Exception as ex:
            r = dict(name=e["name"], error=str(ex))
            print(f"{e['name']}: ERROR {ex}", flush=True)
        results.append(r)
        (out / "results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
        write_html(results, out)


if __name__ == "__main__":
    main()
