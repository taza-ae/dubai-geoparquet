# Dubai Coastline & Reclaimed Islands — GeoParquet 1.1 (`dubai-geoparquet`)

Live catalog & direct HTTPS downloads: **https://taza-ae.github.io/dubai-geoparquet/**
Open Data methodology & portal: **https://taza.ae/open-data/dubai-coastline/**

Cloud-native **GeoParquet 1.1.0** datasets (ISO WKB `geometry`, Zstd compression, WGS 84 / OGC:CRS84, and GeoParquet 1.1 `bbox` covering column for spatial row-group pruning):

| File | Features | Geometry | Size | Direct HTTPS URL |
|---|---:|---|---:|---|
| `dubai_coastline_1984_2026.parquet` | 42 | MultiLineString | 6518.2 KB | `https://taza-ae.github.io/dubai-geoparquet/data/dubai_coastline_1984_2026.parquet` |
| `dubai_coastline_zones.parquet` | 11 | Polygon | 5.1 KB | `https://taza-ae.github.io/dubai-geoparquet/data/dubai_coastline_zones.parquet` |
| `dubai_reclaimed_islands_2026.parquet` | 16 | MultiPolygon | 33.8 KB | `https://taza-ae.github.io/dubai-geoparquet/data/dubai_reclaimed_islands_2026.parquet` |

## Quick Query (DuckDB Spatial)

```sql
INSTALL spatial; LOAD spatial;
SELECT name_en, area_km2, first_year_seen
FROM read_parquet('https://taza-ae.github.io/dubai-geoparquet/data/dubai_reclaimed_islands_2026.parquet')
ORDER BY area_km2 DESC;
```

## Validation

```bash
python3 scripts/verify_geoparquet.py
```

## License & Attribution

CC BY 4.0 — **Taza** (`info@taza.ae`, https://taza.ae/open-data/dubai-coastline/). Derived from public USGS/NASA Landsat 5/7/8/9 and ESA Copernicus Sentinel-2 imagery.
