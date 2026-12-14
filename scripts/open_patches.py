import csv

import numpy as np
from scipy import ndimage

from common import OUT, load_tif, mask, park, pixel_ha

NAMES = {20: "shrub", 30: "grass", 60: "bare", 90: "wetland"}

wc, tr, _ = load_tif("worldcover_2021.tif")
ha = pixel_ha(tr)
# anything not forest inside the park: swamps, clearings, old burns
open_land = mask(park(), wc.shape, tr) & np.isin(wc, list(NAMES))
labels, n = ndimage.label(open_land, structure=np.ones((3, 3)))
sizes = ndimage.sum(open_land, labels, range(1, n + 1)) * ha

rows = []
for i in np.where(sizes >= 2)[0]:
    blob = labels == i + 1
    r, c = ndimage.center_of_mass(blob)
    lon, lat = tr * (c, r)
    vals, counts = np.unique(wc[blob], return_counts=True)
    mix = " ".join(f"{NAMES[int(v)]} {round(100 * k / counts.sum())}%" for v, k in zip(vals, counts))
    rows.append({"area_ha": round(sizes[i], 1), "lat": round(lat, 5), "lon": round(lon, 5), "mix": mix})

rows.sort(key=lambda r: -r["area_ha"])
rows = [{"patch_id": i, **r} for i, r in enumerate(rows, 1)]
with open(OUT / "open_patches.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
print(len(rows), "patches,", round(sum(r["area_ha"] for r in rows)), "ha")
