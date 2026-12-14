import csv

import geopandas as gpd
import rasterio
from shapely.geometry import Point

from common import OUT, park, ring, sectors

GPKG = OUT / "nyungwe.gpkg"
COLORS = {10: (0, 100, 0), 20: (255, 187, 34), 30: (255, 255, 76), 40: (240, 150, 255), 50: (250, 0, 0),
          60: (180, 180, 180), 80: (0, 100, 200), 90: (0, 150, 160)}


def add(name, rows, geoms):
    gpd.GeoDataFrame(rows, geometry=geoms, crs="EPSG:4326").to_file(GPKG, layer=name, driver="GPKG")


GPKG.unlink(missing_ok=True)
add("park", [{"name": "Nyungwe National Park"}], [park()])
add("ring_2km", [{"name": "0 to 2 km outside the park"}], [ring(2)])
add("ring_5km", [{"name": "0 to 5 km outside the park"}], [ring(5)])

stats = {r["shape_id"]: r for r in csv.DictReader(open(OUT / "edge_sectors_2km.csv"))}
# cut sectors to the 2 km band so the shapes match the numbers
edge = ring(2)
shapes = {sid: geom for sid, _, geom in sectors()}
add("edge_sectors", list(stats.values()), [shapes[s].intersection(edge) for s in stats])

wet = OUT / "open_patches_wetness.csv"
patches = list(csv.DictReader(open(wet if wet.exists() else OUT / "open_patches.csv")))
add("open_patches", patches, [Point(float(p["lon"]), float(p["lat"])) for p in patches])

# so QGIS shows the land cover in the normal colours straight away
with rasterio.open(OUT / "worldcover_2021.tif", "r+") as dst:
    dst.write_colormap(1, {k: v + (255,) for k, v in COLORS.items()})
print("wrote", GPKG.name, gpd.list_layers(GPKG)["name"].tolist())
