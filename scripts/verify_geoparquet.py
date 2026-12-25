#!/usr/bin/env python3
"""Verify GeoParquet 1.1.0 metadata and WKB geometries across data/*.parquet."""

import glob
import json
import pyarrow.parquet as pq
import shapely

for path in sorted(glob.glob("data/*.parquet")):
    pf = pq.ParquetFile(path)
    raw = pf.schema_arrow.metadata.get(b"geo")
    assert raw, f"Missing geo metadata: {path}"
    geo = json.loads(raw.decode("utf-8"))
    assert geo["version"] == "1.1.0", f"Expected 1.1.0 in {path}"
    tbl = pq.read_table(path)
    for b in tbl["geometry"].to_pylist():
        g = shapely.from_wkb(b)
        assert not g.is_empty
    print(f"PASS {path}: rows={tbl.num_rows}, types={geo['columns']['geometry']['geometry_types']}, bbox={geo['columns']['geometry']['bbox']}")
