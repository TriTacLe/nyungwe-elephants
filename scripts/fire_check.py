import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from pystac_client import Client
from rasterio.enums import Resampling
from rasterio.warp import reproject, transform_bounds
from rasterio.windows import from_bounds
from rasterio.transform import from_bounds as tr_from_bounds

from common import OUT, load_tif

# Biggest 2020 Hansen loss cluster inside the park, found in the first pass.
LAT, LON = float(sys.argv[1]) if len(sys.argv) > 1 else -2.42, float(sys.argv[2]) if len(sys.argv) > 2 else 29.29
YEAR = int(sys.argv[3]) if len(sys.argv) > 3 else 2020
D = 0.03
BBOX = (LON - D, LAT - D, LON + D, LAT + D)
W = H = 330  # about 20 m pixels over the 0.06 degree box
GRID = tr_from_bounds(*BBOX, W, H)
BAD_SCL = {0, 1, 3, 8, 9, 10, 11}

stac = Client.open("https://earth-search.aws.element84.com/v1", timeout=60)


def band(item, key):
    href = item.assets[key].href
    with rasterio.open(href) as src:
        b = transform_bounds("EPSG:4326", src.crs, *BBOX)
        win = from_bounds(*b, transform=src.transform)
        arr = src.read(1, window=win, boundless=True, fill_value=0).astype("float32")
        dst = np.zeros((H, W), "float32")
        reproject(arr, dst, src_transform=src.window_transform(win), src_crs=src.crs,
                  dst_transform=GRID, dst_crs="EPSG:4326", resampling=Resampling.nearest)
        return dst


def composite(start, end):
    items = list(stac.search(collections=["sentinel-2-l2a"], bbox=BBOX, datetime=f"{start}/{end}",
                             query={"eo:cloud_cover": {"lt": 60}}).items())
    stack = {k: [] for k in ("red", "green", "blue", "nir", "swir22")}
    used = 0
    for it in sorted(items, key=lambda i: i.properties["eo:cloud_cover"])[:12]:
        try:
            scl = band(it, "scl")
            ok = ~np.isin(scl, list(BAD_SCL))
            if ok.mean() < 0.2:
                continue
            bands = {k: band(it, k) for k in stack}
        except rasterio.errors.RasterioIOError as e:
            print("skip", it.id, e)
            continue
        used += 1
        for k, a in bands.items():
            a[~ok] = np.nan
            stack[k].append(a)
    print(start, end, len(items), "scenes found,", used, "usable")
    return {k: np.nanmedian(np.stack(v), axis=0) for k, v in stack.items()}, used


before, nb = composite(f"{YEAR - 1}-06-01", f"{YEAR - 1}-09-30")
after, na = composite(f"{YEAR + 1}-06-01", f"{YEAR + 1}-09-30")


def nbr(c):
    return (c["nir"] - c["swir22"]) / (c["nir"] + c["swir22"])


dnbr = nbr(before) - nbr(after)

loss, ltr, _ = load_tif("hansen_lossyear.tif")
lost = np.zeros((H, W), "float32")
reproject(loss.astype("float32"), lost, src_transform=ltr, src_crs="EPSG:4326", dst_transform=GRID,
          dst_crs="EPSG:4326", resampling=Resampling.nearest)
lost_y = lost == (YEAR - 2000)
intact = lost == 0
res = {"lat": LAT, "lon": LON, "year": YEAR, "scenes_before": nb, "scenes_after": na,
       "dnbr_median_lost_pixels": round(float(np.nanmedian(dnbr[lost_y])), 3),
       "dnbr_median_other_pixels": round(float(np.nanmedian(dnbr[intact])), 3),
       "lost_pixels": int(lost_y.sum())}
print(json.dumps(res, indent=1))
json.dump(res, open(OUT / f"fire_check_{YEAR}.json", "w"), indent=1)


def rgb(c):
    a = np.dstack([c["red"], c["green"], c["blue"]]) / 1000
    return np.nan_to_num(np.clip(a, 0, 1) ** 0.6)


fig, ax = plt.subplots(1, 3, figsize=(16, 6))
ext = [BBOX[0], BBOX[2], BBOX[1], BBOX[3]]
ax[0].imshow(rgb(before), extent=ext)
ax[0].set_title(f"Sentinel-2, dry season {YEAR - 1}", fontsize=13)
ax[1].imshow(rgb(after), extent=ext)
ax[1].set_title(f"Sentinel-2, dry season {YEAR + 1}", fontsize=13)
im = ax[2].imshow(dnbr, cmap="RdYlGn_r", vmin=-0.2, vmax=0.6, extent=ext)
ax[2].contour(np.flipud(lost_y), levels=[0.5], colors="black", linewidths=0.6, extent=ext)
ax[2].set_title(f"Burn index drop (dNBR)\nblack outline: Hansen {YEAR} loss", fontsize=13)
fig.colorbar(im, ax=ax[2], shrink=0.7)
fig.savefig(OUT / f"fire_check_{YEAR}.png", dpi=110, bbox_inches="tight")
