import csv

import numpy as np

from common import OUT, load_tif, mask, park, pixel_ha, ring, sectors, to_utm

wc, wtr, _ = load_tif("worldcover_2021.tif")
loss, htr, _ = load_tif("hansen_lossyear.tif")
cover, _, _ = load_tif("hansen_treecover2000.tif")
ha = pixel_ha(wtr)
loss_ha = pixel_ha(htr)
edge = ring(2)
border = to_utm(park()).boundary

rows = []
for sid, name, shape in sectors():
    part = shape.intersection(edge)
    if part.is_empty:
        continue
    m = mask(part, wc.shape, wtr)
    if not m.any():
        continue
    cls = wc[m]
    lost = mask(part, loss.shape, htr) & (loss > 0) & (cover >= 30)
    rows.append({
        "sector": name,
        "shape_id": sid,
        "edge_zone_ha": round(m.sum() * ha),
        "cropland_ha": round((cls == 40).sum() * ha),
        "cropland_pct": round(100 * (cls == 40).mean(), 1),
        "grass_shrub_ha": round(np.isin(cls, (20, 30)).sum() * ha),
        "built_ha": round((cls == 50).sum() * ha),
        "tree_loss_2001_2024_ha": round(float(lost.sum() * loss_ha)),
        "shared_border_km": round(to_utm(shape).intersection(border).length / 1000, 1),
    })

rows.sort(key=lambda r: -r["cropland_ha"])
with open(OUT / "edge_sectors_2km.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
for r in rows[:5]:
    print(r["sector"], r["cropland_ha"], "ha cropland")
