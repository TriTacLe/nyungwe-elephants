import csv

import geopandas as gpd
import rasterio
from shapely.geometry import Point

from common import OUT, park, ring, sectors

GPKG = OUT / "nyungwe.gpkg"
WC_COLORS = {10: (0, 100, 0), 20: (255, 187, 34), 30: (255, 255, 76), 40: (240, 150, 255), 50: (250, 0, 0),
             60: (180, 180, 180), 80: (0, 100, 200), 90: (0, 150, 160)}


def layer(rows, geoms, name):
    gpd.GeoDataFrame(rows, geometry=geoms, crs="EPSG:4326").to_file(GPKG, layer=name, driver="GPKG")


GPKG.unlink(missing_ok=True)
layer([{"name": "Nyungwe National Park"}], [park()], "park")
layer([{"name": "0 to 2 km outside the park"}], [ring(2)], "ring_2km")
layer([{"name": "0 to 5 km outside the park"}], [ring(5)], "ring_5km")

stats = {r["shape_id"]: r for r in csv.DictReader(open(OUT / "edge_sectors_2km.csv"))}
geo = {sid: g for sid, _, g in sectors()}
layer(list(stats.values()), [geo[s] for s in stats], "edge_sectors")

src = "open_patches_wetness.csv" if (OUT / "open_patches_wetness.csv").exists() else "open_patches.csv"
patches = list(csv.DictReader(open(OUT / src)))
layer(patches, [Point(float(p["lon"]), float(p["lat"])) for p in patches], "open_patches")

# An embedded colour table makes QGIS show WorldCover classes in their usual colours on open.
with rasterio.open(OUT / "worldcover_2021.tif", "r+") as dst:
    dst.write_colormap(1, {k: v + (255,) for k, v in WC_COLORS.items()})
print("wrote", GPKG, "layers:", gpd.list_layers(GPKG)["name"].tolist())
