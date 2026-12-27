"""Export the three CSV tables behind the Tableau dashboard to tableau/."""
import os
import geopandas as gpd
import pandas as pd

# ---- data ----
units = pd.read_csv("NP_out/county_fair_share_gap.csv")
picks = set(pd.read_csv("NP_out/priority_counties.csv")["Unit"])
gap = units[units["pop"] >= 50_000].nlargest(8, "deficit")
gap = pd.DataFrame({"County": gap["Unit"], "Deficit": gap["deficit"].round(1), "Existing": gap["ports"],
                    "Selected": gap["Unit"].isin(picks).map({True: "Selected", False: "Not selected"})})
tracts = pd.read_csv("NP_out/tract_demand_supply_gap.csv", dtype={"GEOID": str})
geo = gpd.read_file("NP_data/census_tract_boundaries_2020.geojson")[["GEOID", "geometry"]]
pt = geo.geometry.representative_point()
geo = pd.DataFrame({"GEOID": geo["GEOID"], "Latitude": pt.y, "Longitude": pt.x})
points = tracts.merge(geo, on="GEOID")[["GEOID", "Unit", "Latitude", "Longitude", "NEED_IDX", "Deficit", "Ports_L2_DC"]]
points = points.dropna(subset=["NEED_IDX"]).rename(columns={"Unit": "County", "NEED_IDX": "Demand index", "Ports_L2_DC": "Ports"})
sens = pd.read_csv("NP_out/county_sensitivity_results.csv")[["Unit", "all_runs"]].rename(columns={"Unit": "County", "all_runs": "Share of runs"})
DATA = {"county_port_shortfall": gap, "tract_demand_map_points": points, "county_selection_frequency": sens}
os.makedirs("tableau", exist_ok=True)
for name, df in DATA.items():
    df.to_csv(f"tableau/{name}.csv", index=False)
