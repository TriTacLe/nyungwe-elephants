import csv

import numpy as np
from scipy import ndimage

from common import OUT, load_tif, mask, park, pixel_ha

MIN_HA = 2
wc, tr, _ = load_tif("worldcover_2021.tif")
px = pixel_ha(tr)
inside = mask(park(), wc.shape, tr)
# Non-tree land cover inside a closed forest park: clearings, swamps, grassland, burn scars.
opening = inside & np.isin(wc, (20, 30, 60, 90))
lab, n = ndimage.label(opening, structure=np.ones((3, 3)))
sizes = ndimage.sum(opening, lab, range(1, n + 1))

rows = []
for i in np.where(sizes * px >= MIN_HA)[0]:
    sel = lab == i + 1
    r, c = ndimage.center_of_mass(sel)
    x, y = tr * (c, r)
    vals, counts = np.unique(wc[sel], return_counts=True)
    names = {20: "shrub", 30: "grass", 60: "bare", 90: "wetland"}
    rows.append({"patch_id": len(rows) + 1, "area_ha": round(sizes[i] * px, 1), "lat": round(y, 5), "lon": round(x, 5),
                 "mix": " ".join(f"{names[int(v)]} {round(100 * k / counts.sum())}%" for v, k in zip(vals, counts))})

rows.sort(key=lambda r: r["area_ha"], reverse=True)
for i, r in enumerate(rows, 1):
    r["patch_id"] = i
with open(OUT / "open_patches.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
print(len(rows), "patches >=", MIN_HA, "ha, total", round(sum(r["area_ha"] for r in rows)), "ha")
for r in rows[:15]:
    print(r)
