"""Build the static demo page: docs/index.html (served by GitHub Pages)."""
import json
import os
import geopandas as gpd
import pandas as pd
import plotly
import plotly.graph_objects as go
from sensitivity_and_breakeven import P

AUTHOR = "Natalie Nguyen"
GITHUB_URL = "https://github.com/NatalieNguyen-go4tft/Electric-Vehicle-Charging-Station-Gaps-in-Missouri"    # e.g. https://github.com/<user>/<repo>
TABLEAU_URL = "https://public.tableau.com/views/Tableau_17983447683960/MissouriEVChargingGaps"   # Tableau Public view link, after you publish

BLUE, ORANGE, GRAY = "#2a78d6", "#eb6834", "#b8b7b2"
FONT = dict(family="system-ui, sans-serif", color="#1f1f1d", size=13)

tracts = pd.read_csv("NP_out/tract_demand_supply_gap.csv", dtype={"GEOID": str})
units = pd.read_csv("NP_out/county_fair_share_gap.csv")
picks = pd.read_csv("NP_out/priority_counties.csv")
sens = pd.read_csv("NP_out/county_sensitivity_results.csv")
short = pd.read_csv("NP_out/priority_tracts.csv", dtype={"GEOID": str})
stations = pd.read_csv("NP_out/public_ev_stations.csv")

def div(fig, height):
    fig.update_layout(height=height, font=FONT, margin=dict(l=10, r=10, t=10, b=10),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True, "displaylogo": False})

# Map
geo = gpd.read_file("NP_data/census_tract_boundaries_2020.geojson")[["GEOID", "geometry"]]
geo["geometry"] = geo.geometry.simplify(0.001)
m = tracts.dropna(subset=["NEED_IDX"])
fig = go.Figure(go.Choroplethmap(
    geojson=json.loads(geo.to_json()), locations=m["GEOID"], featureidkey="properties.GEOID",
    z=m["NEED_IDX"], colorscale=[[0, "#eaf2fc"], [0.5, "#6da7ec"], [1, "#0d366b"]],
    marker_opacity=0.75, marker_line_width=0.3, colorbar=dict(title="Demand<br>index", thickness=12),
    customdata=m[["County", "Pop", "Ports_L2_DC"]],
    hovertemplate="%{customdata[0]}<br>Tract %{location}<br>Index %{z:.2f}<br>"
                  "Population %{customdata[1]:,}<br>Ports %{customdata[2]}<extra></extra>"))
fig.add_scattermap(lat=stations["Latitude"], lon=stations["Longitude"], mode="markers",
                   marker=dict(size=5, color="#1f1f1d"), name="Public station",
                   text=stations["Station"], hovertemplate="%{text}<extra></extra>")
fig.add_scattermap(lat=geo.set_index("GEOID").loc[short["GEOID"]].geometry.representative_point().y,
                   lon=geo.set_index("GEOID").loc[short["GEOID"]].geometry.representative_point().x,
                   mode="markers", marker=dict(size=13, color=ORANGE), name="Priority tract",
                   text=short["ID"], hovertemplate="Priority tract %{text}<extra></extra>")
fig.update_layout(map=dict(style="carto-positron", center=dict(lat=38.45, lon=-92.4), zoom=5.7),
                  legend=dict(orientation="h", y=0.01, x=0.01, bgcolor="rgba(255,255,255,0.85)"))
map_div = div(fig, 560)

# Fair share
top = units[units["pop"] >= 50_000].nlargest(8, "deficit").iloc[::-1]
fig = go.Figure([
    go.Bar(y=top["Unit"], x=top["ports"], orientation="h", name="Existing ports",
           marker_color=[ORANGE if n in set(picks["Unit"]) else BLUE for n in top["Unit"]]),
    go.Bar(y=top["Unit"], x=top["expected"], orientation="h", name="Fair-share ports", marker_color=GRAY)])
fig.update_layout(barmode="group", xaxis_title="Ports", yaxis_automargin=True, legend=dict(orientation="h"))
fair_div = div(fig, 420)

s = sens.iloc[::-1]
fig = go.Figure(go.Bar(y=s["Unit"], x=s["all_runs"], orientation="h", marker_color=ORANGE,
                       text=[f"{v:.0%}" for v in s["all_runs"]], textposition="outside"))
fig.update_layout(xaxis=dict(range=[0, 1.12], tickformat=".0%"), yaxis_automargin=True)
sens_div = div(fig, 220)

def table(df):
    return '<div class="scroll">' + df.to_html(index=False, border=0) + "</div>"

ORDER = ["Jefferson", "St. Charles", "Boone"]   # priority order used everywhere on the page
picks = picks.set_index("Unit").loc[ORDER].reset_index()
short = short.sort_values("Unit", key=lambda u: u.map(ORDER.index), kind="stable")
county_table = table(pd.DataFrame({
    "County": picks["Unit"], "Existing ports": picks["ports"], "Fair-share ports": picks["expected"].round(1),
    "Shortfall": picks["deficit"].round(1), "Share of fair share": picks["coverage"].map("{:.0%}".format)}))
tract_table = table(pd.DataFrame({
    "ID": short["ID"], "Census tract": short["GEOID"], "Population": short["Pop"].map("{:,.0f}".format),
    "Jobs": short["Jobs"].map("{:,.0f}".format), "Demand index": short["NEED_IDX"].round(2),
    "Fair-share ports": short["Expected"].round(1), "Existing ports": short["Ports_L2_DC"].astype(int)}))

NOTES = {
    "Jefferson": ("Priority 1 &middot; High confidence", "Few households rent, so demand probably comes from commuters and through-traffic. Traffic counts are needed to confirm this."),
    "St. Charles": ("Priority 2 &middot; Medium confidence", "It has the largest shortfall. Most of its ports are already DC fast, so the remaining gap is more likely in Level 2."),
    "Boone": ("Priority 3 &middot; Conditional", "Many residents rent, and all stations are in Columbia. Confirm utility rates and traffic before investing."),
}
freq = sens.set_index("Unit")["all_runs"]
state_hh_per_port = tracts["HH"].sum() / tracts["Ports_L2_DC"].sum()
cards = ""
for county, (rank, note) in NOTES.items():
    d = tracts[tracts["Unit"] == county]
    ratio = d["HH"].sum() / d["Ports_L2_DC"].sum() / state_hh_per_port
    cards += (f'<div class="stat"><span class="muted">{rank}</span><b>{county}</b>'
              f'<ul><li>Selected in {freq[county]:.0%} of 216 tests</li>'
              f'<li>{(d["Ports_L2_DC"] == 0).sum()} of {len(d)} tracts have no public port</li>'
              f'<li>{ratio:.1f}&times; as many households per port as the state average</li>'
              f'<li>{d["Renter_HU"].sum() / d["HH"].sum():.0%} of households rent</li></ul>{note}</div>')

jeff = units.set_index("Unit").loc["Jefferson"]
links = f' &middot; <a href="{GITHUB_URL}">Code on GitHub</a>' if GITHUB_URL else ""
tableau = (f'<h3>Tableau dashboard</h3><iframe title="Tableau dashboard" src="{TABLEAU_URL}?:showVizHome=no&:embed=true"></iframe>'
           if TABLEAU_URL else "")

MAPS = [
    ("arcgis_priority_counties_demand.jpg", "Demand index and stations around the three priority counties"),
    ("arcgis_demand_index_station_density.jpg", "Station kernel density over the demand index"),
]
arcgis = "<h3>ArcGIS Pro maps</h3>" + "".join(
    f'<figure><a href="img/{f}"><img src="img/{f}" alt="{c}" loading="lazy"></a><figcaption class="muted">{c}</figcaption></figure>'
    for f, c in MAPS if os.path.exists("docs/img/" + f))

page = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Missouri EV Charging Gaps</title>
<script src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min@__PLOTLY__/plotly.min.js"></script>
<style>
:root{color-scheme:light}
body{margin:0;background:#fcfcfb;color:#1f1f1d;font:16px/1.55 system-ui,sans-serif}
main{max-width:960px;margin:0 auto;padding:32px 20px 64px}
h1{font-size:2rem;margin:0 0 4px;line-height:1.2} h2{margin-top:44px;font-size:1.25rem}
.muted{color:#66655f}
h3{font-size:1rem;margin:22px 0 4px} .formula{background:#f1f0ec;border-radius:8px;padding:10px 14px;overflow-wrap:anywhere}
.rec{border-left:4px solid #eb6834;background:#fff6f1;padding:12px 18px;margin:18px 0} .rec ul{margin:8px 0;padding-left:20px} .stat ul{padding-left:18px;margin:6px 0 10px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:24px 0}
.stat{border:1px solid #e3e2dd;border-radius:10px;padding:14px} .stat b{display:block;font-size:1.7rem}
.scroll{overflow-x:auto} table{border-collapse:collapse;width:100%;font-size:.92rem}
th,td{padding:6px 10px;border-bottom:1px solid #e3e2dd;text-align:right} th:first-child,td:first-child{text-align:left}
label{display:block;margin:10px 0} input[type=range]{width:100%}
figure{margin:20px 0} figure img{max-width:100%;border:1px solid #e3e2dd}
iframe{width:100%;height:820px;border:0}
</style></head><body><main>
<h1>Where should Missouri's next EV chargers go?</h1>
<p class="muted">A demand and supply study of public charging &middot; __AUTHOR____LINKS__</p>
<p>Public chargers are not spread evenly across Missouri. This study asks where an investor would find many potential users but relatively few chargers. It compares demand in __TRACTS__ census tracts (small neighborhoods) with the __PORTS__ public charging ports open today. A port charges one vehicle at a time.</p>
<div class="rec"><b>Short answer</b><p>Three counties stand out: <b>Jefferson</b>, then <b>St. Charles</b>, then <b>Boone</b>. Together they have about __SHORT__ fewer ports than their share of demand would suggest. The evidence is strongest for Jefferson.</p>
<ul>
<li>Prioritize DC fast charging, since Level 2 charging is often free to drivers.</li>
<li>Start with one or two four-port sites per county and measure actual use before expanding.</li>
<li>Build only where a port can realistically sell about 205 kWh per day, the level needed to recover its cost in 10 years.</li>
</ul></div>

<h2>1. Where does supply fall short of demand?</h2>
<p>Darker areas have higher estimated demand. Black dots are existing public stations, and orange dots mark the neighborhoods recommended for a closer look.</p>
__MAP__
<p>To compare counties, today's ports are redistributed in proportion to demand. The result is each county's <b>fair-share ports</b>. It is a comparison with the state average, not a measure of total need.</p>
__FAIR__
<p class="muted">Orange bars are the three selected counties.</p>

<h2>2. Why these three counties?</h2>
<p>A county had to pass three tests: at least 50,000 residents, at least 50 ports short, and less than half of its fair share. St. Louis has the largest shortfall but already has 80% of its fair share, so it does not qualify.</p>
__COUNTIES__
<div class="stats">__CARDS__</div>

<h2>3. How much confidence can we place in this?</h2>
<p>The selection was repeated 216 times with different weights and thresholds. The chart shows how often each county was selected. Changing the weights alone does not change the three counties; changing the thresholds or the calculation method does affect St. Charles and Boone.</p>
__SENS__

<h2>4. Which neighborhoods should be examined first?</h2>
<p>These are the five tracts with the largest shortfall in each county. J is Jefferson, S is St. Charles and B is Boone. Each is a starting point for a site search, not a confirmed location.</p>
__TARGETS__

<h2>5. Would a new fast charger pay for itself?</h2>
<p>Adjust the price and daily sales for one DC fast port. This is an illustration, not a forecast, and it excludes grid connection work, land and incentives.</p>
<label>Price charged to drivers: $<span id="pv"></span> per kWh<input type="range" id="price" min="0.35" max="0.55" step="0.01" value="__PRICE__"></label>
<label>Energy sold: <span id="kv"></span> kWh per day<input type="range" id="kwh" min="20" max="600" step="5" value="205"></label>
<div class="stats"><div class="stat"><b id="pay"></b>to recover the investment</div><div class="stat"><b id="use"></b>of the day in use (at __KW__ kW)</div></div>
<div class="rec"><b>An important caution</b><p>A shortage of ports does not guarantee higher sales at a new port. If sales rise fully in line with unmet demand, a Jefferson port would pay back in 10 years even if today's average port sold only about 42 kWh per day. If the shortage has no effect, the new port must reach 205 kWh per day on its own. Missouri usage data are not available to settle this, so each site must be checked individually.</p></div>

<h2>How the estimates were made</h2>
<h3>Demand index for each census tract</h3>
<p class="formula">0.25 &times; Population + 0.25 &times; Jobs + 0.20 &times; Median income + 0.15 &times; Homes in buildings with 5+ units + 0.15 &times; Renter households</p>
<p>Population and jobs indicate the number of potential users. Income indicates the ability to buy an EV. Apartments and rentals indicate limited access to home charging. Each measure is put on a 0 to 1 scale, with extreme values capped (at the 2nd and 98th percentiles).</p>
<h3>Fair-share ports</h3>
<p class="formula">Demand mass = sum of (demand index &times; households)<br>Fair-share ports = demand mass &times; __RATE__<br>Shortfall = fair-share ports &minus; existing ports</p>
<p>The figure __RATE__ is the statewide number of ports per unit of demand. For Jefferson: __JMASS__ &times; __RATE__ = __JEXP__ fair-share ports. It has __JPORTS__, so it is __JDEF__ short. The Kansas City counties (Jackson, Clay, Platte) are combined, as are St. Louis city and county.</p>
<h3>The 216 tests</h3>
<p>4 sets of weights &times; 3 population thresholds &times; 3 shortfall thresholds &times; 3 fair-share thresholds, each calculated with and without the number of households.</p>
<h3>Data and tools</h3>
<p>Data come from the U.S. Census (ACS and LEHD) and the Alternative Fuels Data Center. R prepares the data and calculates the shortfall, ArcGIS Pro supports spatial analysis and mapping, Python runs the tests and builds this page, and Tableau provides the dashboard.</p>

<h2>What this study does not cover</h2>
<ul>
<li>Traffic volumes and EV registrations are not included.</li>
<li>A tract without a port may still be close to a station in the next tract.</li>
<li>Costs and revenue are estimates that need to be checked for each site.</li>
</ul>

<h2>Explore further</h2>
__TABLEAU____ARCGIS__
</main><script>
const P=__P__;
function calc(){
 const price=+document.getElementById('price').value, kwh=+document.getElementById('kwh').value;
 const fixed=P.demand_rate*P.billed_kw*12+P.customer*12/P.ports_per_site+P.maintenance;
 const profit=(price*(1-P.fee)-P.energy)*kwh*365-fixed;
 document.getElementById('pv').textContent=price.toFixed(2);
 document.getElementById('kv').textContent=kwh;
 document.getElementById('pay').textContent=profit>0?(P.capex/profit).toFixed(1)+' years':'No payback';
 document.getElementById('use').textContent=(kwh/P.avg_kw/24*100).toFixed(1)+'%';
}
document.querySelectorAll('input').forEach(e=>e.addEventListener('input',calc));calc();
</script></body></html>"""

for key, val in {
    "PLOTLY": plotly.offline.get_plotlyjs_version(), "AUTHOR": AUTHOR, "LINKS": links,
    "TRACTS": f"{len(tracts):,}", "PORTS": f"{int(tracts['Ports_L2_DC'].sum()):,}",
    "SHORT": f"{picks['deficit'].sum():.0f}", "MAP": map_div, "FAIR": fair_div, "COUNTIES": county_table,
    "SENS": sens_div, "TARGETS": tract_table, "PRICE": str(P["price"]), "KW": str(P["avg_kw"]),
    "TABLEAU": tableau, "RATE": f"{units['ports'].sum() / units['mass'].sum():.6f}",
    "JMASS": f"{jeff['mass']:,.0f}", "JEXP": f"{jeff['expected']:.1f}",
    "JPORTS": f"{jeff['ports']:.0f}", "JDEF": f"{jeff['deficit']:.1f}", "CARDS": cards, "ARCGIS": arcgis, "P": json.dumps(P)}.items():
    page = page.replace(f"__{key}__", val)
open("docs/index.html", "w", encoding="utf-8").write(page)
print("docs/index.html", round(len(page)/1e6, 2), "MB")
