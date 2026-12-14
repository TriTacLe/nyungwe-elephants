import csv

import numpy as np
from rasterio.enums import Resampling
from rasterio.warp import reproject

from common import OUT, load_tif, mask, park

ndmi, grid, _ = load_tif("s2_ndmi_2021dry.tif")
mndwi, _, _ = load_tif("s2_mndwi_2021dry.tif")
ids, tr, _ = load_tif("open_patches.tif")
wc, _, _ = load_tif("worldcover_2021.tif")


def to_grid(arr, how):
    out = np.zeros(ndmi.shape, "float32")
    reproject(arr, out, src_transform=tr, src_crs="EPSG:4326", dst_transform=grid,
              dst_crs="EPSG:4326", resampling=how)
    return out


# a cell counts for a patch if the patch covers most of it
patch = to_grid(ids, Resampling.mode).astype(int)
trees = to_grid((wc == 10).astype("float32"), Resampling.average)
inside = mask(park(), ndmi.shape, grid)
forest_ndmi = float(np.nanmedian(ndmi[inside & (trees > 0.9)]))

rows = list(csv.DictReader(open(OUT / "open_patches.csv")))
for r in rows:
    cells = patch == int(r["patch_id"])
    n = np.isfinite(ndmi[cells]).sum()
    r["cells"] = int(cells.sum())
    r["ndmi_2021dry"] = round(float(np.nanmedian(ndmi[cells])), 3) if n else ""
    r["mndwi_2021dry"] = round(float(np.nanmedian(mndwi[cells])), 3) if n else ""
    r["ndmi_minus_forest"] = round(r["ndmi_2021dry"] - forest_ndmi, 3) if n else ""

with open(OUT / "open_patches_wetness.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

scored = [r for r in rows if r["ndmi_2021dry"] != ""]
print("forest NDMI", round(forest_ndmi, 3), "|", len(scored), "of", len(rows), "patches scored")
print("max MNDWI", max(r["mndwi_2021dry"] for r in scored))
for r in sorted(scored, key=lambda r: -r["ndmi_minus_forest"])[:8]:
    print(r["patch_id"], r["area_ha"], "ha", r["mix"], "ndmi vs forest", r["ndmi_minus_forest"])
