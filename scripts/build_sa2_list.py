"""Build src/nz_rental_mcp/wellington_sa2.csv: the 2018 SA2 areas in the Wellington region.

Run once with `uv run python scripts/build_sa2_list.py`. The rent data uses the 2018 SA2
boundaries, which never change, so the result is kept in the repo.
An SA2 belongs to the region when its centroid lies inside the region's boundary.
"""

import csv
import json
import urllib.parse
import urllib.request
from pathlib import Path

ARCGIS = "https://services2.arcgis.com/vKb0s8tBIA3bdocZ/arcgis/rest/services"
WELLINGTON_REGION_CODE = "09"
OUTPUT = Path(__file__).resolve().parents[1] / "src" / "nz_rental_mcp" / "wellington_sa2.csv"


def query(layer, **params):
    params = {"f": "json", "outSR": "4326", **params}
    url = f"{ARCGIS}/{layer}/FeatureServer/0/query"
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=120) as response:
        return json.load(response)


def inside(point, rings):
    # Even-odd ray casting over every ring, so holes and islands are handled.
    x, y = point
    result = False
    for ring in rings:
        for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                result = not result
    return result


def main():
    region = query(
        "Regional_Council_2018",
        where=f"REGC2018_V1_00='{WELLINGTON_REGION_CODE}'",
        returnGeometry="true",
        maxAllowableOffset="0.0005",
    )["features"][0]["geometry"]["rings"]
    xs = [x for ring in region for x, _ in ring]
    ys = [y for ring in region for _, y in ring]
    areas = query(
        "Statistical_Area_2_2018",
        where="1=1",
        outFields="SA22018_V1_00,SA22018_V1_NAME",
        geometry=f"{min(xs)},{min(ys)},{max(xs)},{max(ys)}",
        geometryType="esriGeometryEnvelope",
        inSR="4326",
        spatialRel="esriSpatialRelIntersects",
        returnGeometry="false",
        returnCentroid="true",
    )["features"]

    rows = sorted(
        (area["attributes"]["SA22018_V1_00"], area["attributes"]["SA22018_V1_NAME"])
        for area in areas
        if inside((area["centroid"]["x"], area["centroid"]["y"]), region)
        # Sea and harbour areas have no homes.
        and not area["attributes"]["SA22018_V1_NAME"].startswith(("Oceanic", "Inlet"))
    )
    with OUTPUT.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["code", "name"])
        writer.writerows(rows)
    print(f"{len(rows)} SA2 areas written to {OUTPUT}")


if __name__ == "__main__":
    main()
