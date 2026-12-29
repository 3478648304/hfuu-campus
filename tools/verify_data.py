# SPDX-License-Identifier: MIT
"""Offline checks for the campus mesh tables. Requires Python 3 and NumPy.

From the repository root use "python tools/verify_data.py". You can also run
this file in a fresh Blender background process to use its bundled NumPy.
"""
import csv
from collections import Counter
import json
from pathlib import Path
import re
import numpy as np


DATA = Path(__file__).resolve().parents[1] / "data"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def points(v, key):
    require(v.ndim == 2 and v.shape[1] == 3 and len(v) > 0, key + " vertices")
    require(np.isfinite(v).all(), key + " non-finite vertex")


def indices(idx, upper, key):
    require(idx.dtype.kind in "ui" and idx.size > 0, key + " index type or count")
    require(idx.min() >= 0 and idx.max() < upper, key + " index out of bounds")


def buildings():
    rows = json.loads((DATA / "layout.json").read_text(encoding="utf-8"))
    districts = Counter(r["district"] for r in rows)
    require(set(districts) == {"west", "east", "context", "life"}, "districts")
    require(len({r["id"] for r in rows}) == len(rows), "duplicate mesh id")
    faces = triangles = 0
    for district in sorted(districts):
        expected = set()
        with np.load(DATA / (district + ".npz"), allow_pickle=False) as arrays:
            for row in rows:
                if row["district"] != district:
                    continue
                k = row["id"]
                require(re.fullmatch(r"a\d+", k), k + " ID")
                names = [k + "_" + a for a in "vinms"]
                expected.update(names)
                v, i, n, m, smooth = (arrays[x] for x in names)
                points(v, k)
                require(i.ndim == n.ndim == m.ndim == smooth.ndim == 1, k + " rank")
                require(n.dtype.kind in "ui" and n.min() >= 3, k + " polygon size")
                require(n.sum() == i.size, k + " polygon index count")
                require(len(n) == len(m) == len(smooth) == row["faces"], k + " face count")
                require(smooth.dtype == bool, k + " smoothing")
                indices(i, len(v), k + " vertex")
                indices(m, len(row["materials"]), k + " material")
                for name, rgb, roughness, metal in row["materials"]:
                    require(isinstance(name, str) and len(rgb) == 3, k + " swatch")
                    require(np.isfinite([*rgb, roughness, metal]).all(), k + " finish")
                bounds = np.array([v.min(axis=0), v.max(axis=0)]) + row["origin"]
                require(np.allclose(bounds, row["extent"], atol=.002, rtol=0), k + " extent")
                faces += len(n)
                triangles += int(i.size - 2 * len(n))
            require(expected == set(arrays.files), district + " mismatched arrays")
    print(f"Layout: {len(rows)} groups, {faces:,} polygons, {triangles:,} triangles")
    print("Regions:", dict(districts))


def inscriptions():
    with np.load(DATA / "inscriptions.npz", allow_pickle=False) as table:
        keys = {k[:-2] for k in table.files}
        require({"wall1", "wall2", "wall3", "roof", "atrium", "road", "number",
                 "south", "north", "side", "art", "canopy"} <= keys,
                "incomplete hall inscriptions")
        for k in keys:
            v, f = table[k + "_v"], table[k + "_f"]
            points(v, k)
            require(f.ndim == 2 and f.shape[1] == 3, k + " triangles")
            indices(f, len(v), k)
            if k in {"south", "north", "side", "art", "canopy"}:
                # A mounting has its own spacing. Substituting evenly spaced type
                # can keep the same outside dimensions while losing the original relief.
                width, height, thickness, volume = {
                    "south": (.966491, 5.49310, 1., .737866),
                    "north": (10.82968, 1.31896, 1., 1.460470),
                    "art": (2.241272, 9.912051, 1., 3.031393),
                    "side": (.589203, 2.893693, 1., .285901),
                    "canopy": (6.56900, 1.02400, 1., 1.144538),
                }[k]
                require(np.allclose(np.ptp(v, axis=0), (width, height, thickness),
                                    atol=1e-5), k + " relief proportions")
                faces = v.astype(float)[f]
                norm = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
                measured = np.einsum("ij,ij->", faces[:, 0], norm) / 6.
                require(abs(measured - volume) < .0001, k + " relief volume")
                edges = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
                pairs = set(map(tuple, edges.tolist()))
                require(len(pairs) == len(edges) and all((b, a) in pairs for a, b in pairs),
                        k + " relief has an open or flipped edge")
        print(f"Lettering: {len(keys)} meshes")


def students():
    cfg = json.loads((DATA / "students.json").read_text(encoding="utf-8"))
    casts = cfg["looks"]
    actors = cfg["actors"]
    with np.load(DATA / "walks.npz", allow_pickle=False) as data:
        for look, parts in casts.items():
            require(len(set(parts)) == len(parts), "duplicate part on " + look)
            for j, _ in enumerate(parts):
                k = f"{look}_{j:02d}"
                v, f, p, m = (data[k + end] for end in "vfpm")
                points(v, k)
                indices(f, len(v), k + " vertex")
                require(p.ndim == 2 and p.shape[1] == 3 and p.dtype == np.uint8, k + " palette")
                indices(m, len(p), k + " swatch")
                require(f.ndim == m.ndim == 1 and len(f) == len(m)*3, k + " face count")
        for person in actors:
            k = person["pose"]
            block = data[k]
            require(block.shape == (len(casts[person["look"]]), 121, 7), k + " poses")
            require(np.isfinite(block).all(), k + " non-finite keys")
            length = np.linalg.norm(block[:, :, 3:], axis=2)
            require(np.max(np.abs(length-1)) < .001, k + " rotation")
            root = [*person["center"], person["yaw"], person["speed"]]
            require(len(root) == 5 and np.isfinite(root).all(), k + " path")
    print(f"Motion: {len(casts)} looks, {len(actors)} paths in JSON")


def plants():
    for filename, fields, positive in (
        ("groves.csv", "type,x,y,z,crown_x,crown_y,height,angle_rad", (4, 5, 6)),
        ("flowers.csv", "x,y,height,palette", (2,)),
    ):
        with (DATA / filename).open(encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            header = next(reader)
            require(header == fields.split(","), filename + " header")
            a = np.asarray(list(reader), dtype=float)
        require(a.ndim == 2 and a.shape[1] == len(header), filename + " columns")
        require(np.isfinite(a).all() and (a[:, positive] > 0).all(), filename + " values")
        print(f"{filename}: {len(a):,} plantings")


if __name__ == "__main__":
    buildings()
    inscriptions()
    students()
    plants()
    print("Data checks passed.")
