"""Write the world the game streams: areas built by build_district.py that join along their edges, in one frame.

    python3 scripts/export_world.py --name osu data/work/web/osu-scene.json data/work/web/ring-road-scene.json \
        --out data/work/web/osu-world.json

The first scene is home: the game loads its district (and its dressed block) before the first drive, as it loads a
single district. The others are streamed by distance from the car, tile by tile when their scene lists tiles
(export_scene.py --tiles), else as one GLB. Their scene data (street lights, roads, solid outlines, parked cars,
laps) is small and is merged at load. Each area carries its offset from home's origin in glTF x and z metres (x
east, z south), from the scenes' WGS84 origins in home's UTM zone, so areas built from different origins still line up;
the Ring Road shares Osu's origin, so its offset is zero.

It also names the world file in home's scene (files.world), which is how the game knows to ask for it: a scene that
names no world (Jamestown, or Osu's scene exported again without this step) loads alone, and the game never asks for a
file that is not there. Run it after export_scene.py.
"""
import argparse
import json
import os

from pyproj import Transformer

from cities import crs_of


def name_world(scene_path, world_file):
    """Writes "world": world_file into the scene's files, leaving the rest of the file as export_scene.py wrote it (the
    long road and solid lists stay on their single lines)."""
    text = open(scene_path).read()
    if '"files": {' not in text:
        # Written compact (relight_scene.py): set the key and keep it compact.
        scene = json.loads(text)
        scene["files"]["world"] = world_file
        with open(scene_path, "w") as f:
            json.dump(scene, f, separators=(",", ":"))
        return
    if '"world":' in text[:text.find('"streetLights"')]:
        start = text.index('"world":')
        end = text.index("\n", start)
        text = text[:start] + f'"world": {json.dumps(world_file)}' + ("," if text[end - 1] == "," else "") + text[end:]
    else:
        at = text.index('"files": {') + len('"files": {')
        text = text[:at] + f'\n  "world": {json.dumps(world_file)},' + text[at:]
    json.loads(text)
    with open(scene_path, "w") as f:
        f.write(text)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenes", nargs="+", help="scene JSON files from export_scene.py, home first")
    ap.add_argument("--name", required=True, help="the world's name: the district the game starts on")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    areas, home, to_utm = [], None, None
    for path in args.scenes:
        s = json.load(open(path))
        o = s["origin_wgs84"]
        if to_utm is None:   # one frame for the world: home's UTM zone (cities.py)
            to_utm = Transformer.from_crs("EPSG:4326", crs_of(o["lat"], o["lon"]), always_xy=True)
        e, n = to_utm.transform(o["lon"], o["lat"])
        if home is None:
            home = (e, n)
        name = s.get("name") or os.path.splitext(os.path.basename(s["files"]["district"]))[0]
        tiles = s["files"].get("tiles")
        folder = os.path.dirname(path)
        files = [t["file"] for t in tiles] if tiles else [s["files"]["district"]] + ([s["files"]["block"]] if s["files"].get("block") else [])
        packed = [os.path.join(folder, os.path.splitext(f)[0] + ".pack.glb") for f in files]
        area = {"name": name, "scene": os.path.basename(path),
                # glTF axes: x east, z south.
                "offset": [round(e - home[0], 2) + 0.0, round(home[1] - n, 2) + 0.0],
                "bounds_m": s["bounds_m"], "lap_m": round(s["lap"]["length_m"], 1), "lap_via": s["lap"].get("via"),
                "tiles": len(tiles) if tiles else 0,
                "scene_bytes": os.path.getsize(path),
                # Its heavy lists come with its tiles (export_scene.py --chunk), not with the scene.
                **({"chunked": True, "data_bytes": sum(os.path.getsize(os.path.join(folder, t["data"])) for t in tiles
                                                       if os.path.exists(os.path.join(folder, t["data"])))}
                   if s.get("chunked") else {}),
                "packed_bytes": sum(os.path.getsize(p) for p in packed if os.path.exists(p))}
        missing = [p for p in packed if not os.path.exists(p)]
        if missing:
            print(f"{name}: {len(missing)} packed GLB missing next to the scene (first: {missing[0]})")
        areas.append(area)
    world = {"name": args.name,
             "axes": "glTF: x east, y up, z south, metres from the home area's origin",
             "origin_wgs84": json.load(open(args.scenes[0]))["origin_wgs84"],
             "home": areas[0]["name"],
             "areas": areas}
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(world, f, indent=1)
        f.write("\n")
    name_world(args.scenes[0], os.path.basename(args.out))
    for a in areas:
        print(f"{a['name']}: offset {a['offset']}, lap {a['lap_m']:.0f} m, "
              f"{a['tiles'] or 'one'} {'tiles' if a['tiles'] else 'file'}, {a['packed_bytes'] / 1048576:.2f} MB packed, "
              f"scene {a['scene_bytes'] / 1024:.0f} KB")


if __name__ == "__main__":
    main()
