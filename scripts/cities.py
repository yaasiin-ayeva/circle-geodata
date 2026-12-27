"""The cities the game holds, and the metric frame each one is built in.

Accra came first, and its frame (UTM zone 30 North, metres from Danquah Circle) was written into every script. A city
abroad has its own origin and the UTM zone it lies in: Lome (1.2 E) and Cotonou (2.4 E) are in zone 31, where zone 30
would stretch them by 0.2 to 0.4 % and turn them by half a degree. The zone follows from the origin's longitude, so an
area keeps one frame even where it runs past its zone's edge (Accra's Tema corridor crosses 0 E in zone 30), and every
area built from an Accra origin gets the zone it always had.

    from cities import crs_of
    to_utm = Transformer.from_crs("EPSG:4326", crs_of(lat, lon), always_xy=True)

CITIES lists each city's home area (build_district.py AREAS), its streamed areas, its slice (aoi/slices.geojson), and
the files of its own under aoi/: OpenStreetMap's lane counts and the shore laid into the relief. circle-game's
scripts/build-town.sh reads it (python3 scripts/cities.py lome) to build a city beyond Accra; Accra itself is built by
its scripts/build-city.sh, as before.
"""
import json
import math
import sys

CITIES = {
    "lome": {"name": "Lomé", "country": "Togo", "home": "lome", "areas": ["lome-centre"], "slice": "lome",
             "lanes": "aoi/osm-lanes-lome.geojson", "shore": "aoi/lome-shore.geojson",
             "pbf": "togo", "pbf_url": "https://download.openstreetmap.fr/extracts/africa/togo.osm.pbf"},
}


def crs_of(lat, lon):
    """The EPSG code of the UTM zone a WGS84 point lies in: "EPSG:32630" for Accra, "EPSG:32631" for Lome."""
    return f"EPSG:{326 if lat >= 0 else 327}{math.floor((lon + 180) / 6) + 1:02d}"


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in CITIES:
        sys.exit(f"usage: cities.py <{'|'.join(CITIES)}>")
    print(json.dumps(CITIES[sys.argv[1]], ensure_ascii=False))


if __name__ == "__main__":
    main()
