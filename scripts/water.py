import csv
import sys

import numpy as np
import rasterio
from pystac_client import Client
from pystac_client.exceptions import APIError
from rasterio.enums import Resampling
from rasterio.transform import from_bounds as grid_from_bounds
from rasterio.warp import reproject, transform_bounds
from rasterio.windows import Window, from_bounds

from common import OUT, bounds, load_tif, mask, park, save_tif

# 2021 dry season, last clear one before the 2022 S2 offset change
START, END = "2021-06-01", "2021-08-31"
RES = 0.0004  # ~44 m, read from the overviews so it doesn't pull full tiles
box = bounds(1)
w, h = int((box[2] - box[0]) / RES), int((box[3] - box[1]) / RES)
grid = grid_from_bounds(*box, w, h)
clouds = [0, 1, 2, 3, 8, 9, 10, 11]
stac = Client.open("https://earth-search.aws.element84.com/v1", timeout=60)


def band(item, key):
    with rasterio.open(item.assets[key].href) as src:
        win = from_bounds(*transform_bounds("EPSG:4326", src.crs, *box), transform=src.transform)
        win = win.intersection(Window(0, 0, src.width, src.height))
        step = RES * 111000 / src.res[0]
        shape = (max(1, int(win.height / step)), max(1, int(win.width / step)))
        arr = src.read(1, window=win, out_shape=shape, resampling=Resampling.nearest).astype("float32")
        tr = src.window_transform(win) * rasterio.Affine.scale(win.width / shape[1], win.height / shape[0])
        out = np.full((h, w), np.nan, "float32")
        reproject(arr, out, src_transform=tr, src_crs=src.crs, src_nodata=0, dst_transform=grid,
                  dst_crs="EPSG:4326", dst_nodata=np.nan, resampling=Resampling.nearest)
        return out


for _ in range(4):
    try:
        items = list(stac.search(collections=["sentinel-2-l2a"], bbox=box, datetime=f"{START}/{END}",
                                 query={"eo:cloud_cover": {"lt": 50}}).items())
        break
    except APIError as e:
        print("search failed, retrying:", e)
else:
    sys.exit("earth search keeps timing out")

keys = ["green", "nir", "swir16"]
stack = {k: [] for k in keys}
for item in sorted(items, key=lambda i: i.properties["eo:cloud_cover"])[:30]:
    try:
        scl = band(item, "scl")
        bands = {k: band(item, k) for k in keys}
    except rasterio.errors.RasterioIOError as e:
        print("skip", item.id, e)
        continue
    bad = np.isnan(scl) | np.isin(scl, clouds)
    for k in keys:
        bands[k][bad] = np.nan
        stack[k].append(bands[k])
print(len(items), "scenes,", len(stack["nir"]), "used")
if not stack["nir"]:
    sys.exit("no usable scenes")

c = {k: np.nanmedian(v, axis=0) for k, v in stack.items()}
ndmi = (c["nir"] - c["swir16"]) / (c["nir"] + c["swir16"])  # wet vegetation
mndwi = (c["green"] - c["swir16"]) / (c["green"] + c["swir16"])  # open water
save_tif("s2_ndmi_2021dry.tif", ndmi.astype("float32"), grid, "EPSG:4326", nodata=np.nan)
save_tif("s2_mndwi_2021dry.tif", mndwi.astype("float32"), grid, "EPSG:4326", nodata=np.nan)
inside = mask(park(), ndmi.shape, grid)
print("cloud free inside park:", round(float(np.isfinite(ndmi[inside]).mean()), 2))

# compare each patch with closed forest so the numbers mean something
wc, wtr, _ = load_tif("worldcover_2021.tif")
trees = np.zeros((h, w), "float32")
reproject((wc == 10).astype("float32"), trees, src_transform=wtr, src_crs="EPSG:4326", dst_transform=grid,
          dst_crs="EPSG:4326", resampling=Resampling.average)
forest_ndmi = np.nanmedian(ndmi[inside & (trees > 0.9)])


def around(arr, row, col):
    cells = arr[max(row - 2, 0):row + 3, max(col - 2, 0):col + 3]
    return round(float(np.nanmedian(cells)), 3) if np.isfinite(cells).any() else ""


patches = list(csv.DictReader(open(OUT / "open_patches.csv")))
for p in patches:
    col, row = (int(v) for v in ~grid * (float(p["lon"]), float(p["lat"])))
    p["ndmi_2021dry"] = around(ndmi, row, col)
    p["mndwi_2021dry"] = around(mndwi, row, col)
    p["ndmi_minus_forest"] = round(p["ndmi_2021dry"] - forest_ndmi, 3) if p["ndmi_2021dry"] != "" else ""

with open(OUT / "open_patches_wetness.csv", "w", newline="") as f:
    out = csv.DictWriter(f, fieldnames=patches[0].keys())
    out.writeheader()
    out.writerows(patches)

print("forest NDMI", round(float(forest_ndmi), 3))
scored = [p for p in patches if p["ndmi_minus_forest"] != ""]
for p in sorted(scored, key=lambda p: -p["ndmi_minus_forest"])[:10]:
    print(p["patch_id"], p["area_ha"], "ha", p["lat"], p["lon"], p["mix"], "ndmi vs forest", p["ndmi_minus_forest"])
