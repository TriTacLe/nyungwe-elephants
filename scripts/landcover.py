import json

import numpy as np

from common import OUT, mask, park, pixel_ha, read_window, ring, save_tif, to_utm

WC = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S03E027_Map.tif"
WC_CLASSES = {10: "tree cover", 20: "shrubland", 30: "grassland", 40: "cropland", 50: "built-up",
              60: "bare", 80: "water", 90: "wetland", 95: "mangrove", 100: "moss/lichen"}
# GDAL guesses wrong on storage.googleapis.com without the explicit /vsicurl/ prefix.
HANSEN = "/vsicurl/https://storage.googleapis.com/earthenginepartners-hansen/GFC-2024-v1.12/Hansen_GFC-2024-v1.12_{}_00N_020E.tif"

p, r = park(), ring(5)
zones = {"park": p, "ring_5km": r}
out = {"park_area_km2": round(to_utm(p).area / 1e6), "worldcover_2021_pct": {}}

wc, wtr, wcrs = read_window(WC)
save_tif("worldcover_2021.tif", wc, wtr, wcrs, nodata=0)
for name, g in zones.items():
    vals, counts = np.unique(wc[mask(g, wc.shape, wtr)], return_counts=True)
    out["worldcover_2021_pct"][name] = {WC_CLASSES.get(int(v), str(v)): round(100 * c / counts.sum(), 1)
                                        for v, c in zip(vals, counts)}

loss, htr, hcrs = read_window(HANSEN.format("lossyear"))
tc, _, _ = read_window(HANSEN.format("treecover2000"))
save_tif("hansen_lossyear.tif", loss, htr, hcrs)
save_tif("hansen_treecover2000.tif", tc, htr, hcrs)
ha = pixel_ha(htr)
for name, g in zones.items():
    forest = mask(g, loss.shape, htr) & (tc >= 30)
    yearly = {2000 + y: round(float(((loss == y) & forest).sum() * ha), 1) for y in range(1, int(loss.max()) + 1)}
    out[f"loss_{name}"] = {"forest_2000_ha": round(float(forest.sum() * ha)),
                           "loss_total_ha": round(sum(yearly.values())), "loss_ha_by_year": yearly}

json.dump(out, open(OUT / "landcover_stats.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if "loss" not in k}, indent=1))
for k in ("loss_park", "loss_ring_5km"):
    print(k, out[k]["forest_2000_ha"], out[k]["loss_total_ha"])
