"""B-Rep engineering feature decomposer for reference STEP solids.

Reads a STEP file (single solid or specific solid index), shifts it to its
bounding-box origin (0..W, 0..D, 0..H), and reports its engineering design
intent:
  - Overall dimensions, volume, face breakdown, and X/Y/Z mirror symmetry
  - Major planar faces grouped by normal & offset (wall thicknesses, shelves, flanges)
  - Cylindrical faces grouped by axis & radius (holes, counterbores, bosses, fillets)
  - Conical / chamfered / angled planar faces (45-deg print chamfers, bevels)
  - Toroidal / B-spline blend faces

Usage:
  uv run --no-project --with build123d --with scipy python scripts/step_decompose.py \
      --step <file.step> [--solid 0] [--rot-z 0] [--min-area 5.0]
"""
from __future__ import annotations

import argparse
import math
from collections import defaultdict

import numpy as np
from build123d import Axis, Vector, import_step


def fmt_vec(v: Vector) -> str:
    return f"({v.X:+.2f},{v.Y:+.2f},{v.Z:+.2f})"


def axis_label(v: Vector) -> str:
    ax, ay, az = abs(v.X), abs(v.Y), abs(v.Z)
    if ax > 0.995:
        return "+X" if v.X > 0 else "-X"
    if ay > 0.995:
        return "+Y" if v.Y > 0 else "-Y"
    if az > 0.995:
        return "+Z" if v.Z > 0 else "-Z"
    return fmt_vec(v)


def check_symmetry(s0, se: tuple[float, float, float]) -> list[str]:
    verts, _ = s0.tessellate(0.25)
    pts = np.array([[p.X, p.Y, p.Z] for p in verts], dtype=np.float64)
    from scipy.spatial import cKDTree
    tree = cKDTree(pts)
    syms = []
    for idx, name in [(0, "X"), (1, "Y"), (2, "Z")]:
        mir = pts.copy()
        mir[:, idx] = se[idx] - mir[:, idx]
        d, _ = tree.query(mir)
        if float(np.percentile(d, 95)) < 0.3:
            syms.append(f"{name}={se[idx]/2:.2f}")
    return syms


def decompose_solid(solid, rot_z: float = 0.0, min_area: float = 5.0) -> None:
    if rot_z:
        solid = solid.rotate(Axis.Z, rot_z)
    bb = solid.bounding_box()
    se = (bb.max.X - bb.min.X, bb.max.Y - bb.min.Y, bb.max.Z - bb.min.Z)
    s0 = solid.translate(Vector(-bb.min.X, -bb.min.Y, -bb.min.Z))
    faces = list(s0.faces())
    syms = check_symmetry(s0, se)

    print(f"Size: X={se[0]:.2f}  Y={se[1]:.2f}  Z={se[2]:.2f} mm | Vol={s0.volume:.1f} mm^3 | Faces={len(faces)}")
    print(f"Symmetry planes: {', '.join(syms) if syms else 'none'}")

    type_counts: dict[str, int] = defaultdict(int)
    type_areas: dict[str, float] = defaultdict(float)
    planes_by_axis: dict[str, dict[float, list]] = defaultdict(lambda: defaultdict(list))
    angled_planes = []
    cyls = []
    cones = []
    fillet_radii: dict[float, tuple[int, float]] = defaultdict(lambda: (0, 0.0))

    for f in faces:
        gt = str(f.geom_type).replace("GeomType.", "")
        area = float(f.area)
        type_counts[gt] += 1
        type_areas[gt] += area
        fbb = f.bounding_box()

        if gt == "PLANE":
            n = f.normal_at()
            lbl = axis_label(n)
            if lbl in ("+X", "-X", "+Y", "-Y", "+Z", "-Z"):
                ax_idx = {"X": 0, "Y": 1, "Z": 2}[lbl[1]]
                coord = round([fbb.min.X, fbb.min.Y, fbb.min.Z][ax_idx], 2)
                planes_by_axis[lbl][coord].append((area, fbb))
            elif area >= min_area:
                angled_planes.append((area, n, fbb))

        elif gt == "CYLINDER":
            r = round(float(f.radius), 3)
            c = f.center()
            circ_edges = [e for e in f.edges() if "CIRCLE" in str(e.geom_type)]
            if circ_edges:
                e0 = max(circ_edges, key=lambda e: e.length)
                ac = e0.arc_center
                max_ang = max(e.length / max(r, 1e-6) for e in circ_edges) * 180.0 / math.pi
            else:
                ac = c
                max_ang = 90.0

            if circ_edges:
                e0 = max(circ_edges, key=lambda e: e.length)
                try:
                    p0 = e0.position_at(0.0) - ac
                    p1 = e0.position_at(0.5) - ac
                    ax_v = p0.cross(p1)
                    if ax_v.length > 1e-6:
                        ax_v = ax_v.normalized()
                        ax_s = axis_label(ax_v)[1:] if axis_label(ax_v)[0] in "+-" else axis_label(ax_v)
                    else:
                        ax_s = "?"
                except Exception:
                    ax_s = "?"
            else:
                ax_s = "?"

            if max_ang >= 175.0 or (r >= 2.0 and area >= min_area):
                cyls.append((r, max_ang, ax_s, ac, fbb, area))
            else:
                cnt, tot = fillet_radii[round(r, 2)]
                fillet_radii[round(r, 2)] = (cnt + 1, tot + area)

        elif gt == "CONE":
            cones.append((area, fbb))
        elif gt == "TORUS":
            cnt, tot = fillet_radii[-1.0]
            fillet_radii[-1.0] = (cnt + 1, tot + area)

    print("\n--- Face Type Summary ---")
    for gt, cnt in sorted(type_counts.items(), key=lambda kv: -type_areas[kv[0]]):
        print(f"  {gt:10s}: {cnt:4d} faces, area={type_areas[gt]:8.1f} mm^2")

    print("\n--- Major Axis-Aligned Planes (walls, flanges, steps) ---")
    for ax in ("+X", "-X", "+Y", "-Y", "+Z", "-Z"):
        coords = planes_by_axis.get(ax, {})
        items = []
        for coord, flist in sorted(coords.items()):
            tot = sum(a for a, _ in flist)
            if tot >= min_area:
                items.append((coord, tot, len(flist)))
        if items:
            s_items = ", ".join(f"{c:.2f}({a:.0f})" for c, a, _ in items)
            print(f"  {ax}: {s_items}")

    if angled_planes:
        print(f"\n--- Angled / Chamfer Planes (area >= {min_area} mm^2) ---")
        for area, n, fbb in sorted(angled_planes, key=lambda x: -x[0])[:12]:
            print(
                f"  area={area:6.1f}  n={fmt_vec(n)}  "
                f"X=[{fbb.min.X:.2f},{fbb.max.X:.2f}] Y=[{fbb.min.Y:.2f},{fbb.max.Y:.2f}] Z=[{fbb.min.Z:.2f},{fbb.max.Z:.2f}]"
            )

    if cyls:
        print("\n--- Cylindrical Features (holes, bosses, major arcs) ---")
        holes = [c for c in cyls if c[1] >= 175.0]
        arcs = [c for c in cyls if c[1] < 175.0]
        if holes:
            print("  Full/Half Cylinders (holes & bosses):")
            for r, ang, ax_s, ac, fbb, area in sorted(holes, key=lambda x: (x[2], -x[0], x[3].X, x[3].Z))[:30]:
                print(
                    f"    axis={ax_s:2s} D={2*r:5.2f} (R={r:5.2f}) ang={ang:5.0f}deg "
                    f"C=({ac.X:6.2f},{ac.Y:6.2f},{ac.Z:6.2f}) "
                    f"X=[{fbb.min.X:.1f},{fbb.max.X:.1f}] Y=[{fbb.min.Y:.1f},{fbb.max.Y:.1f}] Z=[{fbb.min.Z:.1f},{fbb.max.Z:.1f}]"
                )
        if arcs:
            by_r = defaultdict(lambda: [0, 0.0])
            for r, ang, ax_s, ac, fbb, area in arcs:
                by_r[(ax_s, round(r, 2))][0] += 1
                by_r[(ax_s, round(r, 2))][1] += area
            print("  Major Curved Walls / Large Fillets (grouped by axis & R):")
            for (ax_s, r), (cnt, tot) in sorted(by_r.items(), key=lambda kv: -kv[1][1])[:15]:
                print(f"    axis={ax_s:2s} R={r:5.2f}: {cnt:3d} faces, area={tot:7.1f} mm^2")

    if fillet_radii:
        print("\n--- Small Edge Fillets / Blends ---")
        for r, (cnt, tot) in sorted(fillet_radii.items(), key=lambda kv: -kv[1][1])[:10]:
            lbl = "TORUS(corner)" if r < 0 else f"R={r:.2f}"
            print(f"  {lbl:14s}: {cnt:4d} faces, area={tot:7.1f} mm^2")

    if cones:
        print(f"\n--- Conical Faces (chamfers/countersinks): {len(cones)} faces, area={sum(a for a,_ in cones):.1f} mm^2 ---")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--step", required=True)
    ap.add_argument("--solid", type=int, default=0)
    ap.add_argument("--rot-z", type=float, default=0.0)
    ap.add_argument("--min-area", type=float, default=5.0)
    args = ap.parse_args()
    solids = import_step(args.step).solids()
    if args.solid >= len(solids):
        raise SystemExit(f"Solid index {args.solid} out of range (found {len(solids)})")
    decompose_solid(solids[args.solid], rot_z=args.rot_z, min_area=args.min_area)


if __name__ == "__main__":
    main()
