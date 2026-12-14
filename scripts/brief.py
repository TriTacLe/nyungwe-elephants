import csv
import json
from html import escape

from weasyprint import HTML

from common import OUT

lc = json.load(open(OUT / "landcover_stats.json"))
fire = json.load(open(OUT / "fire_check_2020.json"))
sectors = list(csv.DictReader(open(OUT / "edge_sectors_2km.csv")))
wet_file = OUT / "open_patches_wetness.csv"
patches = list(csv.DictReader(open(wet_file if wet_file.exists() else OUT / "open_patches.csv")))
SURVEYED = {"Bweyeye", "Nyakabuye", "Ruharambuga", "Karambi", "Rangiro", "Nkomane", "Buruhukiro", "Kitabi",
            "Twumba", "Muganza", "Nyabimata"}

park, ring = lc["loss_park"], lc["loss_ring_5km"]
top = sectors[:5]
unsurveyed = [s["sector"] for s in top if s["sector"] not in SURVEYED]
names = " and ".join([", ".join(unsurveyed[:-1]), unsurveyed[-1]] if len(unsurveyed) > 1 else unsurveyed)
p1 = patches[0]
fire_patch = next(p for p in patches if abs(float(p["lat"]) - fire["lat"]) < 0.01 and abs(float(p["lon"]) - fire["lon"]) < 0.02)

rows = "".join(f"<tr><td>{escape(s['sector'])}</td><td>{s['cropland_ha']}</td><td>{s['cropland_pct']}%</td>"
               f"<td>{'yes' if s['sector'] in SURVEYED else 'no'}</td></tr>" for s in top)

wet_html = ""
if wet_file.exists():
    scored = sorted((p for p in patches if p.get("ndmi_minus_forest")), key=lambda p: -float(p["ndmi_minus_forest"]))
    wet_rows = "".join(f"<tr><td>{p['patch_id']}</td><td>{p['area_ha']}</td><td>{p['lat']}, {p['lon']}</td>"
                       f"<td>{p['ndmi_minus_forest']}</td></tr>" for p in scored[:5])
    wet_html = f"""<h2>4. Which open patches look wettest</h2>
<p>A dry-season 2021 moisture index (NDMI) from Sentinel-2, compared with intact forest. Higher means wetter
than the forest around it. These are the best swamp candidates among the open patches, but only a field visit can confirm them.</p>
<table><tr><th>Patch</th><th>ha</th><th>Location</th><th>Moisture vs forest</th></tr>{wet_rows}</table>"""

html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 14mm; }}
body {{ font-family: sans-serif; font-size: 10.5pt; color: #1a1a1a; line-height: 1.4; }}
h1 {{ font-size: 17pt; margin: 0 0 4px; }} h2 {{ font-size: 12.5pt; margin: 14px 0 4px; }}
.sub {{ color: #444; margin-bottom: 10px; }}
table {{ border-collapse: collapse; margin: 6px 0; }} td, th {{ border: 1px solid #bbb; padding: 3px 8px; text-align: left; }}
.maps {{ display: flex; gap: 8px; }} .maps img {{ width: 49%; }}
.small {{ font-size: 9.5pt; color: #333; }}
</style></head><body>
<h1>Nyungwe National Park from space: a first look</h1>
<div class="sub">Satellite maps to support the work on bringing elephants back to Nyungwe. Free data only. Code and files:
github.com/TriTacLe/nyungwe-elephants</div>

<h2>1. The park itself is stable, the pressure is at the edge</h2>
<p>The park is {lc['park_area_km2']} km2 and {lc['worldcover_2021_pct']['park']['tree cover']}% tree cover (ESA WorldCover 2021).
From 2001 to 2024 it lost about {park['loss_total_ha']:,} ha of tree cover, {100 * park['loss_total_ha'] / park['forest_2000_ha']:.1f}% of its 2000 forest.
The 5 km band around it lost about {ring['loss_total_ha']:,} ha, {100 * ring['loss_total_ha'] / ring['forest_2000_ha']:.0f}% of its 2000 tree cover
(Hansen Global Forest Change; this counts plantation harvest and fire too).</p>

<h2>2. Where farms meet the forest</h2>
<p>Cropland within 2 km of the park edge, by sector. {names + (' are' if len(unsurveyed) > 1 else ' is') + ' not among the sectors in the 2023 paper, and may be worth adding to a conflict study.' if unsurveyed else ''}</p>
<table><tr><th>Sector</th><th>Cropland ha</th><th>Share of edge zone</th><th>In 2023 survey</th></tr>{rows}</table>

<div class="maps"><img src="map_edge_sectors.png"><img src="map_loss.png"></div>

<h2>3. A likely fire in 2020</h2>
<p>The largest 2020 loss inside the park, near {fire['lat']}, {fire['lon']}, is now about {float(fire_patch['area_ha']):.0f} ha of shrub and grass.
Its burn index (NBR) dropped by {fire['dnbr_median_lost_pixels']} between the 2019 and 2021 dry seasons, against
{fire['dnbr_median_intact_forest']} in intact forest. That fits a fire. Do you know what happened there?</p>
<img src="fire_check_2020.png" style="width:100%">

{wet_html}

<h2>{'5' if wet_html else '4'}. What I could do with your field data</h2>
<p>Global maps cannot see your habitat classes. They find under 0.1% wetland where your 2020 plots found about 11% swamp.
With the GPS points of your 2020 plots and the class you recorded at each, I could train a model on Sentinel-2 images
to map tall and short forest, open and closed canopy, clearings and swamp across the whole park, and then a first
conflict-zone map. The largest open patch (patch 1, about {float(p1['area_ha']):.0f} ha near {p1['lat']}, {p1['lon']}): is that Kamiranzovu?</p>
<p class="small">Limits: none of this sees animals, snares or the understorey. Maps support field work, they do not replace it.
Sources: ESA WorldCover 2021, Hansen et al. Global Forest Change v1.12, Sentinel-2 L2A, OpenStreetMap, geoBoundaries.</p>
</body></html>"""

(OUT / "brief.html").write_text(html)
HTML(filename=str(OUT / "brief.html"), base_url=str(OUT)).write_pdf(OUT / "brief.pdf")
print("wrote brief.pdf")
