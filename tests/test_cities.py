"""The cities beyond Accra (scripts/cities.py): each one's zone, areas, files and lap, and Accra's frame unmoved.

    python3 tests/test_cities.py
"""
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_district as bd  # noqa: E402
from cities import CITIES, crs_of  # noqa: E402

fails = 0


def check(name, ok, detail=""):
    global fails
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f" ({detail})" if detail else ""))
    fails += 0 if ok else 1


check("Accra stays in zone 30", crs_of(5.5669, -0.1809) == "EPSG:32630", crs_of(5.5669, -0.1809))
check("Lomé and Cotonou are in zone 31", crs_of(6.13, 1.22) == crs_of(6.37, 2.43) == "EPSG:32631")
slices = {f["properties"]["name"]: f["properties"] for f in
          json.load(open(os.path.join(ROOT, "aoi", "slices.geojson"), encoding="utf-8"))["features"]}
for name, c in CITIES.items():
    s = slices.get(c["slice"])
    check(f"{name}: its slice is in aoi/slices.geojson", s is not None)
    for a in [c["home"], *c["areas"]]:
        area = bd.AREAS.get(a)
        check(f"{name}: {a} is an area of build_district.py", area is not None)
        check(f"{name}: {a} is built in the city's zone", crs_of(*area["origin"]) == crs_of(*bd.AREAS[c["home"]]["origin"])
              if isinstance(area, dict) and "origin" in area else True)
    for k in ("lanes", "shore"):
        path = os.path.join(ROOT, c[k])
        check(f"{name}: {c[k]} is committed", os.path.exists(path))
        feats = json.load(open(path, encoding="utf-8"))["features"]
        # A way is kept whole when it touches the slice, so each one has a point on it, not every point.
        on = 0
        for f in feats:
            co, t = f["geometry"]["coordinates"], f["geometry"]["type"]
            pts = [co] if t == "Point" else co if t == "LineString" else co[0]
            on += any(s["west"] - .06 <= x <= s["east"] + .06 and s["south"] - .06 <= y <= s["north"] + .06 for x, y in pts)
        check(f"{name}: {c[k]} lies on the city", on == len(feats) > 0, f"{on} of {len(feats)}")

sys.exit(1 if fails else 0)
