# nyungwe-elephants

Satellite maps of Nyungwe National Park, Rwanda, made to support field research on whether elephants could return to the park. Elephants were lost from Nyungwe in 1999. This repo builds the remote sensing side only. The field data, the plant plots and the interviews belong to the researcher.

Everything here uses free, open data, and every result can be rebuilt from the scripts.

## What it produces

| Output | What it shows |
|---|---|
| `out/landcover_stats.json` | Land cover share and yearly tree cover loss, inside the park and in a 5 km ring around it |
| `out/map_landcover.png`, `out/map_loss.png`, `out/chart_loss.png` | The same as maps and a yearly chart |
| `out/edge_sectors_2km.csv`, `out/map_edge_sectors.png` | Cropland, grass and shrub, built-up land and tree loss within 2 km of the park edge, per administrative sector, ranked by cropland |
| `out/open_patches.csv`, `out/map_open_patches.png` | Non-forest patches of 2 ha or more inside the park: candidate swamps, clearings and burn scars |
| `out/fire_check_2020.json`, `out/fire_check_2020.png` | Sentinel-2 burn index change over the largest 2020 loss cluster inside the park |
| `out/worldcover_2021.tif`, `out/hansen_lossyear.tif`, `out/hansen_treecover2000.tif` | The raster layers clipped to the study area (not committed; attached to the GitHub release) |
| `out/nyungwe.gpkg` | All vector layers in one GeoPackage for QGIS: park, 2 and 5 km rings, edge sectors with their stats, open patches |
| `out/brief.pdf` | A short plain-language brief of the findings, built from the outputs above |

## Open it in QGIS

Download `nyungwe.gpkg` and the GeoTIFFs from the latest release, then drag them into QGIS. The WorldCover raster carries its own colour table, so the classes show in their usual colours.

## First results

- The park is 1,029 km2 and 94% tree cover (WorldCover 2021). About 1,756 ha of tree cover was lost inside it from 2001 to 2024, 1.7% of the 2000 forest.
- The 5 km ring lost about 11,665 ha over the same period, 16% of its 2000 tree cover. On the loss map it clusters along the eastern edge, where cropland meets the forest (a visual read, not a computed split).
- Within 2 km of the edge, Ruheru (487 ha), Buruhukiro, Gatare, Nkomane and Kitabi have the most cropland. Ruheru and Gatare are not among the sectors surveyed in Niyonsaba and Ndokoye (2023).
- 305 open patches of 2 ha or more cover about 3,859 ha inside the park. The largest (patch 1) is about 414 ha of grass with some wetland in the west, near -2.476, 29.144.
- Open patch 12, about 58 ha of shrub and grass near -2.417, 29.301, sits on the largest 2020 Hansen loss cluster inside the park (picked by hand from a cluster count; `fire_check.py` defaults to -2.42, 29.29). Its burn index (NBR) dropped by a median 0.17 to 0.19 between the 2019 and 2021 dry seasons (the value shifts with which cloud-free scenes load), against 0.00 in the forest around it, and the patches have sharp burn-like edges. That fits a fire in 2020. It is not confirmed on the ground.

## Limits

- WorldCover puts wetland at under 0.1% of the park (`landcover_stats.json`), while the 2020 Rufford field plots found about 11% swamp in the former elephant areas. Global land cover does not separate the habitat classes used in the field (tall or short, open or closed forest, clearings, swamp). A local classifier trained on field plots is the fix.
- Hansen counts any canopy removal as loss, including fire and plantation harvest, so loss outside the park is not all natural forest.
- The southern part of the 5 km ring crosses into Burundi (Kibira National Park). The sector table covers Rwanda only.
- Sector boundaries are geoBoundaries ADM3 (2012). Names repeat across districts, so rows are keyed by `shape_id`.
- None of this sees animals, snares or the understorey. It supports field work, it does not replace it.

## Run it

Needs [uv](https://docs.astral.sh/uv/) and an internet connection. Rasters are read in windows straight from the open buckets, so nothing large is downloaded in full.

```bash
scripts/fetch.sh
cd scripts
export GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR GDAL_HTTP_TIMEOUT=60 GDAL_HTTP_MAX_RETRY=4
uv run --no-project --with rasterio --with shapely --with pyproj --with numpy --with scipy python landcover.py
uv run --no-project --with rasterio --with shapely --with pyproj --with numpy python edge_sectors.py
uv run --no-project --with rasterio --with shapely --with pyproj --with numpy --with scipy python open_patches.py
uv run --no-project --with rasterio --with shapely --with pyproj --with numpy --with matplotlib python maps.py
uv run --no-project --with rasterio --with shapely --with pyproj --with numpy --with matplotlib --with pystac-client python fire_check.py
```

Then the QGIS package and the brief:

```bash
uv run --no-project --with geopandas --with pyogrio --with rasterio --with shapely --with pyproj --with numpy python export_gpkg.py
uv run --no-project --with weasyprint --with rasterio --with shapely --with pyproj --with numpy python brief.py
```

`fire_check.py` takes optional `lat lon year` arguments to check any other loss cluster.

## Data sources

- Park boundary: OpenStreetMap relation 1707121, via the Overpass API.
- Sectors: geoBoundaries, Rwanda ADM3.
- Land cover: ESA WorldCover 10 m 2021 v200.
- Tree cover loss: Hansen et al., Global Forest Change 2000 to 2024, v1.12.
- Imagery: Sentinel-2 L2A from the Element 84 Earth Search STAC catalogue.

## References

Niyonsaba, D., & Ndokoye, P. (2023). Analysis of human-driven extinction of elephants in Nyungwe national park, Rwanda. *Journal of Wildlife and Biodiversity, 7*(4), 183-198. https://doi.org/10.5281/zenodo.7957408

Niyonsaba, D. (2020). *Assessment of habitat quality in areas formerly occupied by elephants in Nyungwe National Park, Rwanda* (Final evaluation report, grant 29575-2). The Rufford Foundation.
