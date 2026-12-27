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
                   mode="markers", marker=dict(size=13, color=ORANGE), name="Target tract",
                   text=short["ID"], hovertemplate="Target %{text}<extra></extra>")
fig.update_layout(map=dict(style="carto-positron", center=dict(lat=38.45, lon=-92.4), zoom=5.7),
                  legend=dict(orientation="h", y=0.01, x=0.01, bgcolor="rgba(255,255,255,0.85)"))
map_div = div(fig, 560)

# Fair share
top = units[units["pop"] >= 50_000].nlargest(8, "deficit").iloc[::-1]
fig = go.Figure([
    go.Bar(y=top["Unit"], x=top["ports"], orientation="h", name="Existing",
           marker_color=[ORANGE if n in set(picks["Unit"]) else BLUE for n in top["Unit"]]),
    go.Bar(y=top["Unit"], x=top["expected"], orientation="h", name="Fair share", marker_color=GRAY)])
fig.update_layout(barmode="group", xaxis_title="Ports", yaxis_automargin=True, legend=dict(orientation="h"))
fair_div = div(fig, 420)

s = sens.iloc[::-1]
fig = go.Figure(go.Bar(y=s["Unit"], x=s["all_runs"], orientation="h", marker_color=ORANGE,
                       text=[f"{v:.0%}" for v in s["all_runs"]], textposition="outside"))
fig.update_layout(xaxis=dict(range=[0, 1.12], tickformat=".0%"), yaxis_automargin=True)
sens_div = div(fig, 220)

def table(df):
    return '<div class="scroll">' + df.to_html(index=False, border=0) + "</div>"

county_table = table(picks.assign(**{
    "Ports": picks["ports"], "Fair share": picks["expected"].round(1), "Deficit": picks["deficit"].round(1),
    "Coverage": picks["coverage"].map("{:.0%}".format)}).rename(columns={"Unit": "County"})
    [["County", "Ports", "Fair share", "Deficit", "Coverage"]])
tract_table = table(pd.DataFrame({
    "ID": short["ID"], "Tract GEOID": short["GEOID"], "Population": short["Pop"].map("{:,.0f}".format),
    "Jobs": short["Jobs"].map("{:,.0f}".format), "Index": short["NEED_IDX"].round(2),
    "Fair share": short["Expected"].round(1), "Ports": short["Ports_L2_DC"].astype(int)}))

NOTES = {
    "Jefferson": ("1. Start here", "Most robust result. Low renter share, so demand is likely from commuters and through-traffic (needs traffic counts)."),
    "St. Charles": ("2. Next", "Largest shortfall. Already mostly DC fast, so the remaining gap is more likely Level 2."),
    "Boone": ("3. Second wave", "Renter-heavy. All stations are in Columbia. Check utility tariff and traffic first."),
}
state_hh_per_port = tracts["HH"].sum() / tracts["Ports_L2_DC"].sum()
cards = ""
for county, (rank, note) in NOTES.items():
    d = tracts[tracts["Unit"] == county]
    ratio = d["HH"].sum() / d["Ports_L2_DC"].sum() / state_hh_per_port
    cards += (f'<div class="stat"><span class="muted">{rank}</span><b>{county}</b>'
              f'<ul><li>{(d["Ports_L2_DC"] == 0).sum()} of {len(d)} tracts have no public port</li>'
              f'<li>{ratio:.1f}&times; the state\'s households per port</li>'
              f'<li>{d["Renter_HU"].sum() / d["HH"].sum():.0%} renter households</li></ul>{note}</div>')

jeff = units.set_index("Unit").loc["Jefferson"]
links = f' &middot; <a href="{GITHUB_URL}">Code on GitHub</a>' if GITHUB_URL else ""
tableau = (f'<h2>Explore in Tableau</h2><iframe title="Tableau dashboard" src="{TABLEAU_URL}?:showVizHome=no&:embed=true"></iframe>'
           if TABLEAU_URL else "")

MAPS = [
    ("arcgis_priority_counties_demand.jpg", "Demand index and stations around the three priority counties"),
    ("arcgis_demand_index_station_density.jpg", "Station kernel density over the demand index"),
]
arcgis = "<h2>ArcGIS Pro maps</h2>" + "".join(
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
<p class="muted">A census-tract demand and supply gap screen &middot; __AUTHOR____LINKS__</p>
<p><b>Answer:</b> Jefferson County is the most robust opportunity. St. Charles and Boone are credible but depend on the assumptions.</p>
<div class="rec"><b>Recommendation for an investor</b><ul>
<li>Prioritize DC fast charging: most listed Level 2 prices are free to drivers.</li>
<li>Start with one or two four-port sites per county, then measure real use.</li>
<li>Sequence: Jefferson (tracts J1&ndash;J5), then St. Charles, then Boone.</li>
<li>Go ahead at a site only if it can plausibly reach about 205 kWh per port per day (about 13% of the day in use) for a 10-year payback.</li>
</ul></div>
<div class="stats">
<div class="stat"><b>__TRACTS__</b>census tracts scored</div>
<div class="stat"><b>__PORTS__</b>public Level 2 + DC fast ports</div>
<div class="stat"><b>__SHORT__</b>ports below fair share in 3 counties</div>
<div class="stat"><b>216</b>sensitivity runs</div>
</div>
<h2>The three priority counties</h2><div class="stats">__CARDS__</div>
<h2>Demand and existing stations</h2>__MAP__
<h2>Existing ports against fair share</h2>
<p>Fair share distributes today's statewide ports in proportion to demand index &times; households. It is a relative measure, not an absolute need.</p>
__FAIR____COUNTIES__
<h2>How robust is the choice?</h2><p>Share of runs selecting each county across weights, cut-offs and with or without the household multiplier.</p>__SENS__
<h2>Target tracts</h2>__TARGETS__
<h2>Break-even calculator, one DC fast port</h2>
<p class="muted">Illustrative screen, not a forecast. Excludes make-ready, land and incentives.</p>
<label>Retail price: $<span id="pv"></span>/kWh<input type="range" id="price" min="0.35" max="0.55" step="0.01" value="__PRICE__"></label>
<label>Energy sold: <span id="kv"></span> kWh per day<input type="range" id="kwh" min="20" max="600" step="5" value="205"></label>
<div class="stats"><div class="stat"><b id="pay"></b>simple payback</div><div class="stat"><b id="use"></b>of the day in use (at __KW__ kW)</div></div>
<div class="rec"><b>Read this before using the numbers</b><p>A county being short of ports does not prove that a new port there will sell more energy. If sales rose fully in line with unmet demand, a Jefferson port would repay in 10 years even if the average existing port sold only about 42 kWh per day. With no such effect, it must reach 205 kWh per day on its own. No Missouri utilization data exist to tell which is right, so the gap model ranks where to look and each site must be tested.</p></div>
__ARCGIS____TABLEAU__
<h2>How it works</h2>
<h3>1. Demand index for each census tract</h3>
<p class="formula">0.25 &times; Population + 0.25 &times; Jobs + 0.20 &times; Median income + 0.15 &times; Multi-unit homes (5+) + 0.15 &times; Renter homes</p>
<p>Each input is capped at its 2nd and 98th percentiles, then rescaled from 0 to 1. Population and jobs measure the customer base, income the ability to buy an EV, and multi-unit and renter homes the lack of home charging.</p>
<h3>2. Fair-share ports</h3>
<p class="formula">Demand mass = &Sigma; (demand index &times; households)<br>Fair-share ports = demand mass &times; __RATE__<br>Shortfall = fair-share ports &minus; existing ports</p>
<p>__RATE__ is the statewide number of ports per unit of demand mass. <b>Jefferson:</b> __JMASS__ &times; __RATE__ = __JEXP__ expected ports, __JPORTS__ existing, so __JDEF__ short.</p>
<p>Jackson, Clay and Platte are merged as the Kansas City metro, and St. Louis city with St. Louis County.</p>
<h3>3. Selection screen</h3>
<p>A county is selected only if it has at least 50,000 residents, is at least 50 ports short and has less than 50% of its fair share.</p>
<h3>4. Sensitivity test</h3>
<p>The screen is re-run 216 times: 4 weight sets &times; 3 population cut-offs &times; 3 shortfall cut-offs &times; 3 coverage cut-offs, each with and without the household multiplier.</p>
<h3>Tools</h3>
<p>R cleans and joins ACS, LEHD LODES and AFDC data, assigns stations to tracts and computes the gap. ArcGIS Pro provides the spatial analysis and maps, Python the sensitivity test, break-even model and this page, and Tableau the dashboard.</p>
<h2>Limits</h2>
<p>No traffic or EV-registration data is used, tracts ignore neighbouring stations, and the economics need site-by-site checks.</p>
</main><script>
const P=__P__;
function calc(){
 const price=+document.getElementById('price').value, kwh=+document.getElementById('kwh').value;
 const fixed=P.demand_rate*P.billed_kw*12+P.customer*12/P.ports_per_site+P.maintenance;
 const profit=(price*(1-P.fee)-P.energy)*kwh*365-fixed;
 document.getElementById('pv').textContent=price.toFixed(2);
 document.getElementById('kv').textContent=kwh;
 document.getElementById('pay').textContent=profit>0?(P.capex/profit).toFixed(1)+' years':'Never';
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
