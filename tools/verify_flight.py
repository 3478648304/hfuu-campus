# SPDX-License-Identifier: MIT
"""Verify the flight curve and optionally its clearance over the exported set."""
from pathlib import Path
import argparse
import json
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from flight import sample, pose, DURATION, FPS, FRAMES, KEYS


def clearance(folder, track):
    with np.load(folder / "scene.npz", allow_pickle=False) as data:
        ids, offsets = data["ids"], data["offset"]
        m, bb, moving = data['world'], data['bounds'], data['dyn']
    corners = np.einsum('ijk,imk->imj', m[:, :3, :3], bb) + m[:, None, :3, 3]
    lo = corners.min(axis=1)
    hi = corners.max(axis=1)
    # Moving parts have a separate set of poses. Include every sampled pose.
    for update in np.load(folder / "motion.npy", allow_pickle=False, mmap_mode="r"):
        b = np.einsum('ijk,imk->imj', update[:, :3, :3], bb[moving]) + update[:, None, :3, 3]
        hi[moving] = np.maximum(hi[moving], b.max(axis=1))
        lo[moving] = np.minimum(lo[moving], b.min(axis=1))
    # A city block, lake or road may span many unrelated structures in a
    # single mesh. Refine loose bounds into triangle boxes for such objects.
    split = (hi[:, 2] > 9.) & (np.linalg.norm(hi[:, :2]-lo[:, :2], axis=1) > 85.)
    split[moving] = False
    raw = np.memmap(folder/"model.bin", mode="r", dtype="u1").reshape(-1, 20)
    floors, ceilings = [lo[~split]], [hi[~split]]
    for j in np.flatnonzero(split):
        start, count = offsets[ids[j], :2]
        v = raw[start:start+count, :12].copy().view('f4') @ m[j, :3, :3].T + m[j, :3, 3]
        triangles = v.reshape(-1, 3, 3)
        floors.append(triangles.min(axis=1))
        ceilings.append(triangles.max(axis=1))
    lo, hi = np.vstack(floors), np.vstack(ceilings)
    # A global lower bound keeps the broad-phase search small.
    limit = 10.
    use = hi[:, 2] > limit
    lo, hi = lo[use], hi[use]
    # Conservative boxes in the model, using a two-metre footprint around the lens.
    under = []
    for block in np.array_split(track, (len(track)+31)//32):
        near = ((lo[:, :2] < block[:, :2].max(axis=0)+2).all(axis=1) &
                (hi[:, :2] > block[:, :2].min(axis=0)-2).all(axis=1))
        lower, upper = lo[near], hi[near]
        inside = (np.all(block[:, None, :2] > lower[None, :, :2]-2, axis=2) &
                  np.all(block[:, None, :2] < upper[None, :, :2]+2, axis=2))
        under.extend(np.where(inside, upper[None, :, 2], limit).max(axis=1, initial=limit))
    gap = track[:, 2] - under
    print("Conservative vertical clearance %.2f m at %.2f s" % (gap.min(), gap.argmin()/FPS))
    if gap.min() < 2.:
        raise ValueError("Check the camera against the nearest geometry.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", type=Path)
    args = ap.parse_args()
    times = np.arange(FRAMES+1)/FPS
    track = np.asarray([sample(t) for t in times])
    if not np.isfinite(track).all() or not np.allclose(track[(KEYS[:, 0]*FPS).astype(int)], KEYS[:, 1:]):
        raise ValueError("Invalid spline")
    vel = np.diff(track, axis=0)*FPS
    speed = np.linalg.norm(vel[:, :3], axis=1)
    if speed.min() < .01 or speed.max() > 65 or abs(vel[:, 3:5]).max() > 20:
        raise ValueError("Unexpected motion or stationary frames")
    for t in times[::10]:
        _, rot, mm = pose(t)
        if not np.allclose(rot @ rot.T, np.eye(3)) or not 18 < mm < 45:
            raise ValueError(f"Invalid optical axis at {t}")
    print(f"{DURATION:.1f} s, {FRAMES} frame intervals at {FPS} fps")
    print("Height %.2f to %.2f m, max speed %.2f m/s, peak yaw %.2f deg/s" %
          (track[:, 2].min(), track[:, 2].max(), speed.max(), abs(vel[:, 3]).max()))
    js = (Path(__file__).resolve().parents[1]/"docs/flight.js").read_text(encoding="utf-8-sig")
    path = np.array(json.loads(js.split("const flightPath = ")[1].split(";")[0]))
    stops = json.loads(js.split("const flightStops = ")[1].split(";")[0])
    if not np.allclose(path, track[::FPS//2, :4], atol=.00051, rtol=0):
        raise ValueError("Update flightPath after editing the camera.")
    t = 0
    for item in stops:
        if item["start"] != t+1 or not t <= item["still"] < t+item["count"]:
            raise ValueError(f"Bad chapter timing at {item['id']}")
        t += item["count"]
    if t != FRAMES:
        raise ValueError("Incomplete route in docs/flight.js")
    if args.cache:
        clearance(args.cache, track)
    print("Flight checks passed.")


if __name__ == "__main__":
    main()
