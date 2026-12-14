import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import BoundaryNorm, ListedColormap

from common import OUT, load_tif, park, ring, sectors


def ext(tr, arr):
    return [tr.c, tr.c + tr.a * arr.shape[1], tr.f + tr.e * arr.shape[0], tr.f]


def outline(ax, g, **kw):
    for poly in getattr(g, "geoms", [g]):
        ax.plot(*poly.exterior.xy, **kw)


p = park()
stats = json.load(open(OUT / "landcover_stats.json"))

wc, wtr, _ = load_tif("worldcover_2021.tif")
cls = [10, 20, 30, 40, 50, 60, 80, 90]
names = ["Tree cover", "Shrubland", "Grassland", "Cropland", "Built-up", "Bare", "Water", "Wetland"]
cols = ["#006400", "#ffbb22", "#ffff4c", "#f096ff", "#fa0000", "#b4b4b4", "#0064c8", "#0096a0"]
idx = np.zeros_like(wc, dtype=np.int16)
for i, c in enumerate(cls):
    idx[wc == c] = i
fig, ax = plt.subplots(figsize=(8, 10))
ax.imshow(idx[::3, ::3], cmap=ListedColormap(cols), norm=BoundaryNorm(np.arange(-0.5, len(cls)), len(cls)),
          extent=ext(wtr, wc), interpolation="nearest")
outline(ax, p, color="black", lw=1.2)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in cols], labels=names, loc="lower left", fontsize=11)
ax.set_title("Nyungwe NP and surroundings: ESA WorldCover 2021 (10 m)", fontsize=13)
fig.savefig(OUT / "map_landcover.png", dpi=120, bbox_inches="tight")

loss, ltr, _ = load_tif("hansen_lossyear.tif")
lf = loss.astype(float)
lf[lf == 0] = np.nan
fig, ax = plt.subplots(figsize=(8, 10))
ax.set_facecolor("#f2f2f2")
im = ax.imshow(lf + 2000, cmap="plasma", extent=ext(ltr, loss), interpolation="nearest")
outline(ax, p, color="black", lw=1.2)
fig.colorbar(im, ax=ax, shrink=0.6, label="Year of tree cover loss")
ax.set_title("Tree cover loss 2001 to 2024 (Hansen GFC v1.12, 30 m)", fontsize=13)
fig.savefig(OUT / "map_loss.png", dpi=120, bbox_inches="tight")

fig, ax = plt.subplots(figsize=(10, 5))
for zone, label, c in (("loss_park", "Inside park", "#1b7837"), ("loss_ring_5km", "0 to 5 km outside", "#c51b7d")):
    y = stats[zone]["loss_ha_by_year"]
    ax.plot([int(k) for k in y], list(y.values()), marker="o", label=label, color=c)
ax.set_ylabel("Tree cover loss (ha)", fontsize=12)
ax.set_title("Yearly tree cover loss, Nyungwe NP", fontsize=13)
ax.legend(fontsize=11)
ax.grid(alpha=0.3)
fig.savefig(OUT / "chart_loss.png", dpi=120, bbox_inches="tight")

rows = list(csv.DictReader(open(OUT / "edge_sectors_2km.csv")))
top = {r["shape_id"]: float(r["cropland_ha"]) for r in rows}
vmax = max(top.values())
fig, ax = plt.subplots(figsize=(8, 10))
cmap = plt.get_cmap("Reds")
for sid, name, g in sectors():
    if sid in top:
        for poly in getattr(g, "geoms", [g]):
            ax.fill(*poly.exterior.xy, color=cmap(0.15 + 0.85 * top[sid] / vmax), ec="grey", lw=0.5)
        c = g.representative_point()
        ax.annotate(name, (c.x, c.y), fontsize=9, ha="center")
outline(ax, p, color="#006400", lw=2)
outline(ax, ring(2), color="black", lw=0.6, ls="--")
sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, vmax))
fig.colorbar(sm, ax=ax, shrink=0.6, label="Cropland within 2 km of the park edge (ha)")
ax.set_title("Sectors coloured by cropland within 2 km of the park edge", fontsize=13)
ax.set_aspect("equal")
fig.savefig(OUT / "map_edge_sectors.png", dpi=120, bbox_inches="tight")

patches = list(csv.DictReader(open(OUT / "open_patches.csv")))
fig, ax = plt.subplots(figsize=(8, 10))
outline(ax, p, color="#006400", lw=1.5)
for r in patches:
    ax.scatter(float(r["lon"]), float(r["lat"]), s=8 + 4 * float(r["area_ha"]), color="#d95f02", alpha=0.6)
for r in patches[:15]:
    ax.annotate(r["patch_id"], (float(r["lon"]), float(r["lat"])), fontsize=10, xytext=(4, 4), textcoords="offset points")
ax.set_title("Open patches inside the park (non-forest, 2 ha or more)\nnumbers match open_patches.csv", fontsize=13)
ax.set_aspect("equal")
fig.savefig(OUT / "map_open_patches.png", dpi=120, bbox_inches="tight")
print("maps ok")
