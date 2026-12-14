import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import BoundaryNorm, ListedColormap

from common import OUT, load_tif, park, ring, sectors

CLASSES = [
    (10, "Tree cover", "#006400"), (20, "Shrubland", "#ffbb22"), (30, "Grassland", "#ffff4c"),
    (40, "Cropland", "#f096ff"), (50, "Built-up", "#fa0000"), (60, "Bare", "#b4b4b4"),
    (80, "Water", "#0064c8"), (90, "Wetland", "#0096a0"),
]


def extent(tr, arr):
    return [tr.c, tr.c + tr.a * arr.shape[1], tr.f + tr.e * arr.shape[0], tr.f]


def outline(ax, geom, **kw):
    for poly in getattr(geom, "geoms", [geom]):
        ax.plot(*poly.exterior.xy, **kw)


def save(fig, name):
    fig.savefig(OUT / name, dpi=120, bbox_inches="tight")
    plt.close(fig)


p = park()

wc, tr, _ = load_tif("worldcover_2021.tif")
idx = np.zeros(wc.shape, "int16")
for i, (code, _, _) in enumerate(CLASSES):
    idx[wc == code] = i
colors = [c for _, _, c in CLASSES]
fig, ax = plt.subplots(figsize=(8, 10))
ax.imshow(idx[::3, ::3], cmap=ListedColormap(colors), norm=BoundaryNorm(np.arange(-0.5, len(colors)), len(colors)),
          extent=extent(tr, wc), interpolation="nearest")
outline(ax, p, color="black", lw=1.2)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in colors], labels=[n for _, n, _ in CLASSES],
          loc="lower left", fontsize=11)
ax.set_title("Nyungwe NP and surroundings: ESA WorldCover 2021 (10 m)", fontsize=13)
save(fig, "map_landcover.png")

loss, tr, _ = load_tif("hansen_lossyear.tif")
years = np.where(loss > 0, loss + 2000.0, np.nan)
fig, ax = plt.subplots(figsize=(8, 10))
ax.set_facecolor("#f2f2f2")
im = ax.imshow(years, cmap="plasma", extent=extent(tr, loss), interpolation="nearest")
outline(ax, p, color="black", lw=1.2)
fig.colorbar(im, ax=ax, shrink=0.6, label="Year of tree cover loss")
ax.set_title("Tree cover loss 2001 to 2024 (Hansen GFC v1.12, 30 m)", fontsize=13)
save(fig, "map_loss.png")

stats = json.load(open(OUT / "landcover_stats.json"))
fig, ax = plt.subplots(figsize=(10, 5))
for key, label, color in (("loss_park", "Inside park", "#1b7837"), ("loss_ring_5km", "0 to 5 km outside", "#c51b7d")):
    by_year = stats[key]["loss_ha_by_year"]
    ax.plot([int(y) for y in by_year], list(by_year.values()), marker="o", label=label, color=color)
ax.set_ylabel("Tree cover loss (ha)", fontsize=12)
ax.set_title("Yearly tree cover loss, Nyungwe NP", fontsize=13)
ax.legend(fontsize=11)
ax.grid(alpha=0.3)
save(fig, "chart_loss.png")

crop = {r["shape_id"]: float(r["cropland_ha"]) for r in csv.DictReader(open(OUT / "edge_sectors_2km.csv"))}
top = max(crop.values())
reds = plt.get_cmap("Reds")
fig, ax = plt.subplots(figsize=(8, 10))
for sid, name, geom in sectors():
    if sid not in crop:
        continue
    for poly in getattr(geom, "geoms", [geom]):
        ax.fill(*poly.exterior.xy, color=reds(0.15 + 0.85 * crop[sid] / top), ec="grey", lw=0.5)
    pt = geom.representative_point()
    ax.annotate(name, (pt.x, pt.y), fontsize=9, ha="center")
outline(ax, p, color="#006400", lw=2)
outline(ax, ring(2), color="black", lw=0.6, ls="--")
fig.colorbar(plt.cm.ScalarMappable(cmap=reds, norm=plt.Normalize(0, top)), ax=ax, shrink=0.6,
             label="Cropland within 2 km of the park edge (ha)")
ax.set_title("Sectors coloured by cropland within 2 km of the park edge", fontsize=13)
ax.set_aspect("equal")
save(fig, "map_edge_sectors.png")

patches = list(csv.DictReader(open(OUT / "open_patches.csv")))
fig, ax = plt.subplots(figsize=(8, 10))
outline(ax, p, color="#006400", lw=1.5)
for r in patches:
    ax.scatter(float(r["lon"]), float(r["lat"]), s=8 + 4 * float(r["area_ha"]), color="#d95f02", alpha=0.6)
for r in patches[:15]:
    ax.annotate(r["patch_id"], (float(r["lon"]), float(r["lat"])), fontsize=10, xytext=(4, 4), textcoords="offset points")
ax.set_title("Open patches inside the park (non-forest, 2 ha or more)\nnumbers match open_patches.csv", fontsize=13)
ax.set_aspect("equal")
save(fig, "map_open_patches.png")
print("maps done")
