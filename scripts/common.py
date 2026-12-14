import json
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from shapely import transform
from shapely.geometry import LineString, shape
from shapely.ops import polygonize, unary_union

OUT = Path(__file__).resolve().parent.parent / "out"

_fwd = Transformer.from_crs(4326, 32735, always_xy=True)
_back = Transformer.from_crs(32735, 4326, always_xy=True)


def to_utm(geom):
    return transform(geom, lambda xy: np.column_stack(_fwd.transform(xy[:, 0], xy[:, 1])))


def to_ll(geom):
    return transform(geom, lambda xy: np.column_stack(_back.transform(xy[:, 0], xy[:, 1])))


def park():
    rel = json.load(open(OUT / "nyungwe_osm.json"))["elements"][0]
    lines = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
             for m in rel["members"] if m["type"] == "way" and m.get("role") in ("outer", "")]
    p = unary_union(list(polygonize(unary_union(lines))))
    # overpass sometimes gives back half the ways, catch that here
    km2 = to_utm(p).area / 1e6
    if not 900 < km2 < 1200:
        raise ValueError(f"park polygon looks off: {km2:.0f} km2")
    return p


def ring(km):
    p = to_utm(park())
    return to_ll(p.buffer(km * 1000).difference(p))


def bounds(km=5.2):
    return to_ll(to_utm(park()).buffer(km * 1000)).bounds


def read_window(url, box=None):
    with rasterio.open(url) as src:
        win = from_bounds(*(box or bounds()), transform=src.transform)
        return src.read(1, window=win), src.window_transform(win), src.crs


def mask(geom, shape_, tr):
    return ~geometry_mask([geom], shape_, tr)


def save_tif(name, arr, tr, crs, nodata=None):
    with rasterio.open(OUT / name, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1], count=1,
                       dtype=arr.dtype, crs=crs, transform=tr, compress="deflate", nodata=nodata) as dst:
        dst.write(arr, 1)


def load_tif(name):
    with rasterio.open(OUT / name) as src:
        return src.read(1), src.transform, src.crs


def sectors():
    # names repeat across districts so use shapeID as the key
    data = json.load(open(OUT / "rwa_sectors.geojson"))
    return [(f["properties"]["shapeID"], f["properties"]["shapeName"], shape(f["geometry"]))
            for f in data["features"]]


def pixel_ha(tr, lat=-2.55):
    # pixels are in degrees, so this only holds near the park
    return abs(tr.a * 111320 * np.cos(np.radians(lat)) * tr.e * 110574) / 1e4
