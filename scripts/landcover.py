import json

import numpy as np

from common import OUT, mask, park, pixel_ha, read_window, ring, save_tif, to_utm

WORLDCOVER = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_S03E027_Map.tif"
# gdal guesses wrong on google storage urls without /vsicurl/
HANSEN = "/vsicurl/https://storage.googleapis.com/earthenginepartners-hansen/GFC-2024-v1.12/Hansen_GFC-2024-v1.12_{}_00N_020E.tif"
NAMES = {10: "tree cover", 20: "shrubland", 30: "grassland", 40: "cropland", 50: "built-up",
         60: "bare", 80: "water", 90: "wetland", 95: "mangrove", 100: "moss/lichen"}

zones = {"park": park(), "ring_5km": ring(5)}
stats = {"park_area_km2": round(to_utm(zones["park"]).area / 1e6), "worldcover_2021_pct": {}}

wc, tr, crs = read_window(WORLDCOVER)
save_tif("worldcover_2021.tif", wc, tr, crs, nodata=0)
for zone, geom in zones.items():
    vals, counts = np.unique(wc[mask(geom, wc.shape, tr)], return_counts=True)
    stats["worldcover_2021_pct"][zone] = {NAMES.get(int(v), str(v)): round(100 * c / counts.sum(), 1)
                                          for v, c in zip(vals, counts)}

loss, tr, crs = read_window(HANSEN.format("lossyear"))
cover, _, _ = read_window(HANSEN.format("treecover2000"))
save_tif("hansen_lossyear.tif", loss, tr, crs)
save_tif("hansen_treecover2000.tif", cover, tr, crs)
ha = pixel_ha(tr)
for zone, geom in zones.items():
    forest = mask(geom, loss.shape, tr) & (cover >= 30)
    yearly = {2000 + y: round(float(((loss == y) & forest).sum() * ha), 1) for y in range(1, int(loss.max()) + 1)}
    stats[f"loss_{zone}"] = {
        "forest_2000_ha": round(float(forest.sum() * ha)),
        "loss_total_ha": round(sum(yearly.values())),
        "loss_ha_by_year": yearly,
    }

json.dump(stats, open(OUT / "landcover_stats.json", "w"), indent=1)
print("park", stats["park_area_km2"], "km2")
for zone in zones:
    s = stats[f"loss_{zone}"]
    print(zone, "lost", s["loss_total_ha"], "of", s["forest_2000_ha"], "ha forest")
