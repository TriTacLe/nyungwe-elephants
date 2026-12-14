import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from pystac_client import Client
from pystac_client.exceptions import APIError
from rasterio.enums import Resampling
from rasterio.transform import from_bounds as grid_from_bounds
from rasterio.warp import reproject, transform_bounds
from rasterio.windows import from_bounds

from common import OUT, load_tif

# default is the big 2020 loss spot in the north of the park
args = sys.argv[1:] + [None] * 3
lat = float(args[0] or -2.42)
lon = float(args[1] or 29.29)
year = int(args[2] or 2020)

# from 2022 on, S2 has a reflectance offset we don't remove yet
if year + 1 >= 2022:
    sys.exit("only works for 2020 and earlier for now")

box = (lon - 0.03, lat - 0.03, lon + 0.03, lat + 0.03)
size = 330  # roughly 20 m pixels
grid = grid_from_bounds(*box, size, size)
clouds = [0, 1, 2, 3, 8, 9, 10, 11]  # SCL classes we throw away
stac = Client.open("https://earth-search.aws.element84.com/v1", timeout=60)


def warp(arr, transform, crs):
    out = np.zeros((size, size), "float32")
    reproject(arr.astype("float32"), out, src_transform=transform, src_crs=crs,
              dst_transform=grid, dst_crs="EPSG:4326", resampling=Resampling.nearest)
    return out


def band(item, key):
    with rasterio.open(item.assets[key].href) as src:
        win = from_bounds(*transform_bounds("EPSG:4326", src.crs, *box), transform=src.transform)
        arr = src.read(1, window=win, boundless=True, fill_value=0)
        return warp(arr, src.window_transform(win), src.crs)


def search(start, end):
    for _ in range(4):
        try:
            return list(stac.search(collections=["sentinel-2-l2a"], bbox=box, datetime=f"{start}/{end}",
                                    query={"eo:cloud_cover": {"lt": 60}}).items())
        except APIError as e:
            print("search failed, retrying:", e)
    sys.exit("earth search keeps timing out")


def composite(start, end):
    items = search(start, end)
    items.sort(key=lambda i: i.properties["eo:cloud_cover"])
    keys = ["red", "green", "blue", "nir", "swir22"]
    stack = {k: [] for k in keys}
    for item in items[:12]:
        try:
            ok = ~np.isin(band(item, "scl"), clouds)
            if ok.mean() < 0.2:
                continue
            bands = {k: band(item, k) for k in keys}
        except rasterio.errors.RasterioIOError as e:
            print("skip", item.id, e)
            continue
        for k in keys:
            bands[k][~ok] = np.nan
            stack[k].append(bands[k])
    n = len(stack["red"])
    print(start, end, len(items), "scenes,", n, "used")
    if n == 0:
        sys.exit(f"nothing usable between {start} and {end}")
    return {k: np.nanmedian(v, axis=0) for k, v in stack.items()}, n


def nbr(c):
    return (c["nir"] - c["swir22"]) / (c["nir"] + c["swir22"])


before, n1 = composite(f"{year - 1}-06-01", f"{year - 1}-09-30")
after, n2 = composite(f"{year + 1}-06-01", f"{year + 1}-09-30")
dnbr = nbr(before) - nbr(after)

loss, tr, crs = load_tif("hansen_lossyear.tif")
cover, _, _ = load_tif("hansen_treecover2000.tif")
loss = warp(loss, tr, crs)
forest = warp(cover, tr, crs) >= 30
burned = forest & (loss == year - 2000)
intact = forest & (loss == 0)
if not burned.any():
    sys.exit("no Hansen loss that year here (rasters only cover the park plus 5 km)")

result = {
    "lat": lat, "lon": lon, "year": year,
    "scenes_before": n1, "scenes_after": n2,
    "dnbr_median_lost_pixels": round(float(np.nanmedian(dnbr[burned])), 3),
    "dnbr_median_intact_forest": round(float(np.nanmedian(dnbr[intact])), 3),
    "lost_pixels": int(burned.sum()),
}
print(json.dumps(result, indent=1))
json.dump(result, open(OUT / f"fire_check_{year}.json", "w"), indent=1)


def rgb(c):
    img = np.dstack([c["red"], c["green"], c["blue"]]) / 1000
    return np.nan_to_num(np.clip(img, 0, 1) ** 0.6)


extent = [box[0], box[2], box[1], box[3]]
fig, ax = plt.subplots(1, 3, figsize=(16, 6))
ax[0].imshow(rgb(before), extent=extent)
ax[0].set_title(f"Sentinel-2, dry season {year - 1}", fontsize=13)
ax[1].imshow(rgb(after), extent=extent)
ax[1].set_title(f"Sentinel-2, dry season {year + 1}", fontsize=13)
im = ax[2].imshow(dnbr, cmap="RdYlGn_r", vmin=-0.2, vmax=0.6, extent=extent)
# contour draws row 0 at the bottom, imshow at the top
ax[2].contour(np.flipud(burned), levels=[0.5], colors="black", linewidths=0.6, extent=extent)
ax[2].set_title(f"Burn index drop (dNBR)\nblack outline: Hansen {year} loss", fontsize=13)
fig.colorbar(im, ax=ax[2], shrink=0.7)
fig.savefig(OUT / f"fire_check_{year}.png", dpi=110, bbox_inches="tight")
