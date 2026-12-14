import csv

import numpy as np

from common import OUT, load_tif, mask, park, pixel_ha, ring, sectors, to_utm

KM = 2
wc, wtr, _ = load_tif("worldcover_2021.tif")
loss, htr, _ = load_tif("hansen_lossyear.tif")
tc, _, _ = load_tif("hansen_treecover2000.tif")
px10 = pixel_ha(wtr)
edge = ring(KM)
wc_edge = mask(edge, wc.shape, wtr)
loss_edge = mask(edge, loss.shape, htr)
p_utm = to_utm(park())

rows = []
for sid, name, g in sectors():
    if not g.intersects(edge):
        continue
    part = g.intersection(edge)
    m = mask(part, wc.shape, wtr) & wc_edge
    lm = mask(part, loss.shape, htr) & loss_edge
    n = m.sum()
    if n == 0:
        continue
    rows.append({
        "sector": name,
        "shape_id": sid,
        "edge_zone_ha": round(n * px10),
        "cropland_ha": round((wc[m] == 40).sum() * px10),
        "cropland_pct": round(100 * (wc[m] == 40).mean(), 1),
        "grass_shrub_ha": round(np.isin(wc[m], (20, 30)).sum() * px10),
        "built_ha": round((wc[m] == 50).sum() * px10),
        "tree_loss_2001_2024_ha": round(float(((loss > 0) & (tc >= 30) & lm).sum() * pixel_ha(htr))),
        "shared_border_km": round(to_utm(g).intersection(p_utm.boundary).length / 1000, 1),
    })

rows.sort(key=lambda r: r["cropland_ha"], reverse=True)
with open(OUT / f"edge_sectors_{KM}km.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r)
