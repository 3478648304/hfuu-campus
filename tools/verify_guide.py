# SPDX-License-Identifier: MIT
"""Check the offline tour's shot list, references and image dimensions.
Uses only the Python standard library. No browser or Blender required.
"""
import ast
import json
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs"


def require(value, message):
    if not value:
        raise ValueError(message)


def source(path):
    return path.read_text(encoding="utf-8-sig")


def calls(path, name):
    items = []
    for n in ast.walk(ast.parse(source(path))):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name:
            items.append(n)
    return sorted(items, key=lambda n: n.lineno)


def camera_ids():
    path = ROOT / "src/shots.py"
    stations = {}
    for offset, word in enumerate(("shot", "camera")):
        for n in calls(path, word):
            key, title = n.args[offset:offset+2]
            if not isinstance(key, ast.Constant):  # local helper calls
                continue
            stations[key.value] = int(title.value.split("｜")[0])
    require(sorted(stations.values()) == list(range(1, 38)), "station numbers")
    return stations


def image_size(path):
    # Blender and the documentation exporter produce baseline or progressive JPEGs.
    with path.open("rb") as f:
        require(f.read(2) == bytes.fromhex("ffd8"), path)
        while True:
            marker = f.read(2)
            require(len(marker) == 2 and marker[0] == 255, path)
            size = struct.unpack(">H", f.read(2))[0]
            require(size >= 2, path)
            if marker[1] in (192, 193, 194):
                _, h, w = struct.unpack(">BHH", f.read(5))
                return w, h
            require(marker[1] != 218, path)
            f.seek(size - 2, 1)


def main():
    raw = source(DOC / "route.js")
    guide = json.loads(raw[raw.index("["):raw.rindex("]")+1])
    route = calls(ROOT / "src/tour.py", "Shot")
    stations = camera_ids()
    require(len(route) == len(guide) == 24, "tour size")
    keys = set()
    first = 1
    film = source(DOC / "film.md")
    for idx, (n, entry) in enumerate(zip(route, guide), 1):
        key, count = (ast.literal_eval(x) for x in n.args[:2])
        require(key not in keys and key == entry["id"], key)
        require(count == entry["count"] and first == entry["start"], f"timing: {key}")
        require(stations[key] == entry["camera"], f"camera: {key}")
        title = entry["title"]
        row = f"| {idx} | {(first-1)/30:.2f} | {title} | {stations[key]:02d} | `{key}` | {count} |"
        require(row in film, f"film.md: {key}")
        keys.add(key)
        first += count
    require(first == 1921, "duration")
    gallery = keys | {"gallery", "corner", "gate", "plan", "southplate", "northstone", "letters"}
    flight = source(DOC / "flight.js")
    stops = json.loads(flight.split("const flightStops = ")[1].split(";")[0])
    require(len(stops) == len(set(x["id"] for x in stops)) == 12, "flight chapters")
    require(len(json.loads(flight.split("const flightPath = ")[1].split(";")[0])) == 201, "map track")
    require(sum(c["count"] for c in stops) == 6000, "flight length")
    gallery.update(stop["id"] for stop in stops)
    for key in gallery:
        path = DOC / "img" / (key + ".jpg")
        w, h = image_size(path)
        require(w*9 == h*16 and w >= 1280, f"{path.name} {w}x{h}")
    pages = [*ROOT.glob("*.md"), *DOC.glob("*.md"), *ROOT.glob("LICENSES/*.md")]
    for page in pages:
        for link in re.findall(r"\]\(([^)]+)\)", source(page)):
            if link.startswith(("https://", "#")):
                continue
            local = (page.parent / link.split("#")[0]).resolve()
            require(local.is_relative_to(ROOT) and local.exists(), f"{page.name}: {link}")
    print(f"{len(guide)} shots, {first-1} frames, {len(stations)} stations, "
          f"{len(stops)} flight chapters, {len(gallery)} renders, {len(pages)} documents. Tour checks passed.")


if __name__ == "__main__":
    main()
