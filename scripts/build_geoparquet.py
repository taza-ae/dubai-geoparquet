#!/usr/bin/env python3
"""Write the three GeoParquet files from clones of taza-ae/dubai-coastline and taza-ae/dubai-islands.

    pip install pyarrow shapely
    python3 scripts/build_geoparquet.py --coastline ../dubai-coastline --islands ../dubai-islands

Nothing is measured or changed here: every geometry is the source's own, vertex for vertex, written as WKB.
The files follow GeoParquet 1.1.0: WKB geometry, OGC:CRS84 (the default when no crs is given), Zstandard
compression and a `bbox` column declared as the covering of the geometry.
"""
import argparse, csv, glob, json, os

import pyarrow as pa
import pyarrow.parquet as pq
import shapely
from shapely.geometry import shape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BBOX = pa.struct([(k, pa.float64()) for k in ("xmin", "ymin", "xmax", "ymax")])
ISLAND_COLUMNS = [("kind", str), ("status", str), ("first_year_seen", int), ("mostly_there_year", int),
                  ("area_landsat_km2", float), ("footprint_km2", float), ("parts_2026", int), ("taza_page", str)]


def write(name, fields, rows, geoms):
    boxes = [g.bounds for g in geoms]
    total = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]
    geo = {"version": "1.1.0", "primary_column": "geometry", "columns": {"geometry": {
        "encoding": "WKB", "geometry_types": sorted({g.geom_type for g in geoms}), "edges": "planar", "bbox": total,
        "covering": {"bbox": {k: ["bbox", k] for k in ("xmin", "ymin", "xmax", "ymax")}}}}}
    schema = pa.schema(fields + [("bbox", BBOX), ("geometry", pa.binary())], metadata={"geo": json.dumps(geo)})
    cols = {f[0]: [r[f[0]] for r in rows] for f in fields}
    cols["bbox"] = [dict(zip(("xmin", "ymin", "xmax", "ymax"), b)) for b in boxes]
    cols["geometry"] = [shapely.to_wkb(g, byte_order=1, output_dimension=2) for g in geoms]
    path = os.path.join(ROOT, "data", name)
    pq.write_table(pa.table(cols, schema=schema), path, compression="zstd", compression_level=19)
    return {"file": name, "rows": len(rows), "bytes": os.path.getsize(path), "geometry_types": geo["columns"]["geometry"]["geometry_types"],
            "bbox": total, "columns": [f[0] for f in fields] + ["bbox", "geometry"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coastline", required=True)
    ap.add_argument("--islands", required=True)
    a = ap.parse_args()
    out = []

    rows, geoms = [], []
    for path in sorted(glob.glob(os.path.join(a.coastline, "coastline", "*.geojson"))):
        (f,) = json.load(open(path, encoding="utf-8"))["features"]
        rows.append(f["properties"])
        geoms.append(shape(f["geometry"]))
    out.append(dict(write("dubai_coastline_1984_2026.parquet",
                          [("year", pa.int32()), ("source", pa.string()), ("scenes", pa.int32()), ("resolution_m", pa.int32()),
                           ("method", pa.string()), ("credit", pa.string())], rows, geoms),
                    source="https://github.com/taza-ae/dubai-coastline/tree/main/coastline", what="one shoreline per year"))

    feats = json.load(open(os.path.join(a.coastline, "zones.geojson"), encoding="utf-8"))["features"]
    out.append(dict(write("dubai_coastline_zones.parquet", [("zone", pa.string()), ("name", pa.string())],
                          [f["properties"] for f in feats], [shape(f["geometry"]) for f in feats]),
                    source="https://github.com/taza-ae/dubai-coastline/blob/main/zones.geojson",
                    what="the measurement zones of land_added.csv: hand-drawn frames around each project, not outlines of land"))

    table = {r["id"]: r for r in csv.DictReader(open(os.path.join(a.islands, "data", "islands.csv"), encoding="utf-8"))}
    feats = json.load(open(os.path.join(a.islands, "data", "outlines-2026.geojson"), encoding="utf-8"))["features"]
    rows = []
    for f in feats:
        r = dict(f["properties"])
        for col, kind in ISLAND_COLUMNS:
            v = table[r["id"]][col]
            r[col] = kind(v) if v != "" else None
        rows.append(r)
    fields = [("id", pa.string()), ("name_en", pa.string()), ("name_ar", pa.string()), ("year", pa.int32()), ("area_km2", pa.float64()),
              ("area_error_km2", pa.float64()), ("what", pa.string()), ("resolution_m", pa.int32()), ("kind", pa.string()),
              ("status", pa.string()), ("first_year_seen", pa.int32()), ("mostly_there_year", pa.int32()),
              ("area_landsat_km2", pa.float64()), ("footprint_km2", pa.float64()), ("parts_2026", pa.int32()),
              ("taza_page", pa.string()), ("credit", pa.string())]
    out.append(dict(write("dubai_reclaimed_islands_2026.parquet", fields, rows, [shape(f["geometry"]) for f in feats]),
                    source="https://github.com/taza-ae/dubai-islands/tree/main/data",
                    what="the outline of each island or reclaimed shore in 2026, with columns of islands.csv"))

    listing = {"about": "A plain list of the GeoParquet files of taza-ae/dubai-geoparquet. It is not a STAC catalogue.",
               "format": "GeoParquet 1.1.0, WKB geometry, OGC:CRS84 (WGS 84, longitude then latitude), Zstandard compression",
               "base_url": "https://taza-ae.github.io/dubai-geoparquet/data/",
               "credit": "Source: Taza (https://taza.ae), dubai-geoparquet. Landsat imagery courtesy of the U.S. Geological Survey. "
                         "Contains modified Copernicus Sentinel data (2017-2026).",
               "licence": "CC BY 4.0", "files": out}
    with open(os.path.join(ROOT, "data", "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(listing, f, indent=2, ensure_ascii=False)
        f.write("\n")
    for o in out:
        print(o["file"], o["rows"], "rows", o["bytes"], "bytes")


if __name__ == "__main__":
    main()
