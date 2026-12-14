# nyungwe-elephants

Satellite maps of Nyungwe National Park in Rwanda. The point is to help with research on bringing elephants back to the park (the last one was killed in 1999). It only uses free data, and the field side of things belongs to Daniel Niyonsaba, whose work this builds on.

## What we found so far

- The park itself is in good shape: 94% tree cover, and only 1.7% of the 2000 forest lost by 2024.
- The 5 km around it lost about 16%. Looking at the map, most of that is on the east side where farms run up to the forest (eyeballed, not measured).
- Ruheru, Buruhukiro, Gatare, Nkomane and Kitabi have the most cropland within 2 km of the edge. Ruheru and Gatare weren't in the 2023 survey.
- There are about 300 open patches inside the park (grass, shrub, swamp). The biggest is around 414 ha in the west.
- About 100 ha of forest in the north was lost in 2020 and looks burned. The burn index dropped 0.17 there and stayed flat in the forest around it. Part of it is now a 58 ha open patch.

## What it can't tell you

Global land cover finds almost no swamp in the park, but Daniel's 2020 Rufford field plots found about 11%. Sentinel-2 moisture and water indices didn't pick the swamps out either (`water.py`), so that probably needs radar. To map his habitat types properly we need his plot locations to train on. Hansen also counts fire and plantation harvest as forest loss, and the 5 km ring crosses into Burundi in the south. None of it sees animals.

## Files

Results are in `out/`: maps (`map_*.png`), tables (`edge_sectors_2km.csv`, `open_patches.csv`), the fire check, a GeoPackage for QGIS (`nyungwe.gpkg`) and a short PDF brief. The rasters are too big for git, so they're attached to the release.

## Running it

You need [uv](https://docs.astral.sh/uv/). The rasters are read straight from the open buckets, so a slow connection makes this slow.

```bash
scripts/fetch.sh
export GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR GDAL_HTTP_TIMEOUT=60
for s in landcover edge_sectors open_patches maps fire_check water patch_wetness export_gpkg brief; do
  uv run python scripts/$s.py
done
```

## Data

OpenStreetMap (park boundary), geoBoundaries (sectors), ESA WorldCover 2021, Hansen Global Forest Change v1.12, Sentinel-2 L2A from Earth Search.

Niyonsaba, D., & Ndokoye, P. (2023). Analysis of human-driven extinction of elephants in Nyungwe national park, Rwanda. *Journal of Wildlife and Biodiversity, 7*(4), 183-198. https://doi.org/10.5281/zenodo.7957408
