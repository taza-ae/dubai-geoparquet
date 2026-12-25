#!/usr/bin/env python3
"""Check the GeoParquet files in data/.

    pip install pyarrow shapely
    python3 scripts/verify_geoparquet.py                                  # metadata, geometry, the list in catalog.json
    python3 scripts/verify_geoparquet.py --coastline DIR --islands DIR    # also: equal to the source repositories, vertex for vertex
"""
import argparse, glob, json, os

import pyarrow.parquet as pq
import shapely
from shapely.geometry import shape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPECT = {"dubai_coastline_1984_2026.parquet": (42, {"MultiLineString"}),
          "dubai_coastline_zones.parquet": (11, {"Polygon"}),
          "dubai_reclaimed_islands_2026.parquet": (16, {"MultiPolygon", "Polygon"})}


def read(name):
    pf = pq.ParquetFile(os.path.join(ROOT, "data", name))
    geo = json.loads(pf.schema_arrow.metadata[b"geo"])
    col = geo["columns"][geo["primary_column"]]
    assert geo["version"] == "1.1.0" and geo["primary_column"] == "geometry" and col["encoding"] == "WKB", name
    assert "crs" not in col, name + ": no crs key means OGC:CRS84"
    assert col["covering"]["bbox"]["xmin"] == ["bbox", "xmin"], name
    rg = pf.metadata.row_group(0)
    assert {rg.column(i).compression for i in range(rg.num_columns)} == {"ZSTD"}, name
    rows = pf.read().to_pylist()
    geoms = [shapely.from_wkb(r["geometry"]) for r in rows]
    assert len(rows) == EXPECT[name][0] and {g.geom_type for g in geoms} == EXPECT[name][1] == set(col["geometry_types"]), name
    for r, g in zip(rows, geoms):
        assert not g.is_empty and g.is_valid, (name, r)
        b = g.bounds
        assert (r["bbox"]["xmin"], r["bbox"]["ymin"], r["bbox"]["xmax"], r["bbox"]["ymax"]) == b, (name, "row bbox")
        assert 54.8 < b[0] and b[2] < 55.5 and 24.8 < b[1] and b[3] < 25.5, (name, "outside the Dubai coast")
    assert col["bbox"] == [min(g.bounds[0] for g in geoms), min(g.bounds[1] for g in geoms),
                           max(g.bounds[2] for g in geoms), max(g.bounds[3] for g in geoms)], name
    return rows, geoms


def same(a, b):
    return a.geom_type == b.geom_type and shapely.get_coordinates(a).tolist() == shapely.get_coordinates(b).tolist()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coastline")
    ap.add_argument("--islands")
    a = ap.parse_args()
    assert sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "data", "*.parquet"))) == sorted(EXPECT)
    data = {name: read(name) for name in EXPECT}
    listing = json.load(open(os.path.join(ROOT, "data", "catalog.json"), encoding="utf-8"))
    for f in listing["files"]:
        assert f["rows"] == EXPECT[f["file"]][0] and f["bytes"] == os.path.getsize(os.path.join(ROOT, "data", f["file"])), f["file"]
    years = [r["year"] for r in data["dubai_coastline_1984_2026.parquet"][0]]
    assert years == [y for y in range(1984, 2027) if y != 1985], "one shoreline per year from 1984 to 2026, no 1985"
    note = ""
    if a.coastline:
        rows, geoms = data["dubai_coastline_1984_2026.parquet"]
        for r, g in zip(rows, geoms):
            (f,) = json.load(open(os.path.join(a.coastline, "coastline", "%d.geojson" % r["year"]), encoding="utf-8"))["features"]
            assert same(g, shape(f["geometry"])) and all(r[k] == v for k, v in f["properties"].items()), r["year"]
        rows, geoms = data["dubai_coastline_zones.parquet"]
        feats = json.load(open(os.path.join(a.coastline, "zones.geojson"), encoding="utf-8"))["features"]
        assert len(feats) == len(rows)
        for r, g, f in zip(rows, geoms, feats):
            assert same(g, shape(f["geometry"])) and r["zone"] == f["properties"]["zone"] and r["name"] == f["properties"]["name"]
        note += ", shorelines and zones equal to dubai-coastline"
    if a.islands:
        rows, geoms = data["dubai_reclaimed_islands_2026.parquet"]
        feats = json.load(open(os.path.join(a.islands, "data", "outlines-2026.geojson"), encoding="utf-8"))["features"]
        assert len(feats) == len(rows)
        for r, g, f in zip(rows, geoms, feats):
            assert same(g, shape(f["geometry"])) and all(r[k] == v for k, v in f["properties"].items()), r["id"]
        note += ", island outlines equal to dubai-islands"
    print("OK: " + ", ".join("%s %d rows" % (n, EXPECT[n][0]) for n in EXPECT) + note)


if __name__ == "__main__":
    main()
