"""Sensitivity grid, tract shortlist and break-even model. Run from the repo root."""
from itertools import product
import pandas as pd

COMPONENTS = ["Pop", "MedHHInc", "Jobs", "MultiUnit_HU", "Renter_HU"]
WEIGHTS = {
    "base":    [0.25, 0.20, 0.25, 0.15, 0.15],
    "housing": [0.15, 0.15, 0.20, 0.25, 0.25],
    "jobs":    [0.20, 0.15, 0.40, 0.125, 0.125],
    "equal":   [0.2] * 5,
}

def screen(tracts, weights, min_pop, min_def, max_cov, use_households=True):
    need = tracts[[f"N_{c}" for c in COMPONENTS]].to_numpy() @ weights  # NaN if any input missing
    mass = need * (tracts["HH"] if use_households else 1)
    u = tracts.assign(mass=mass).groupby("Unit")[["mass", "Ports_L2_DC", "Pop"]].sum()
    expected = u["mass"] * u["Ports_L2_DC"].sum() / u["mass"].sum()
    keep = ((u["Pop"] >= min_pop) & (expected - u["Ports_L2_DC"] >= min_def)
            & (u["Ports_L2_DC"] / expected < max_cov))
    return list(u.index[keep])

def sensitivity(tracts):
    rows = []
    grid = product(WEIGHTS, [25_000, 50_000, 100_000], [30, 50, 75], [0.4, 0.5, 0.6], [True, False])
    for name, pop, deficit, cov, hh in grid:
        for unit in screen(tracts, WEIGHTS[name], pop, deficit, cov, hh):
            rows.append((unit, hh))
    picked = pd.DataFrame(rows, columns=["Unit", "households"])
    n = picked.groupby(["Unit", "households"]).size().unstack(fill_value=0) / 108
    n = n.rename(columns={True: "with_households", False: "without_households"})
    n["all_runs"] = n.mean(axis=1)
    return n.sort_values("all_runs", ascending=False).reset_index()

# Break-even per 150 kW DC fast port (report, Section 7 and Table A2)
P = dict(capex=154_200, price=0.45, energy=0.102, fee=0.10, demand_rate=(7.43*4 + 2.76*8)/12,
         billed_kw=75, customer=120.23, ports_per_site=4, maintenance=3_000, avg_kw=65)

def fixed_cost(p):
    return p["demand_rate"]*p["billed_kw"]*12 + p["customer"]*12/p["ports_per_site"] + p["maintenance"]

def margin(p):
    return p["price"]*(1 - p["fee"]) - p["energy"]

def breakeven_kwh(years=None, **change):
    """kWh per port per day. years=None covers operating cost only."""
    p = {**P, **change}
    return (fixed_cost(p) + (p["capex"]/years if years else 0)) / margin(p) / 365

def payback_years(price, kwh_day):
    p = {**P, "price": price}
    profit = margin(p)*kwh_day*365 - fixed_cost(p)
    return p["capex"]/profit if profit > 0 else None

def main():
    tracts = pd.read_csv("NP_out/tract_demand_supply_gap.csv", dtype={"GEOID": str})
    sens = sensitivity(tracts)
    sens.to_csv("NP_out/county_sensitivity_results.csv", index=False)

    picks = pd.read_csv("NP_out/priority_counties.csv")["Unit"]
    short = (tracts[tracts["Unit"].isin(picks)].sort_values("Deficit", ascending=False)
             .groupby("Unit").head(5).sort_values(["Unit", "Deficit"], ascending=[True, False]).copy())
    prefix = {"Jefferson": "J", "St. Charles": "S", "Boone": "B"}
    short.insert(0, "ID", short["Unit"].map(prefix).fillna("T") + (short.groupby("Unit").cumcount()+1).astype(str))
    short.to_csv("NP_out/priority_tracts.csv", index=False)

    pd.DataFrame([(label, round(breakeven_kwh(y))) for label, y in
                  [("Operating costs", None), ("10-year payback", 10), ("7-year payback", 7), ("5-year payback", 5)]],
                 columns=["target", "kwh_per_port_day"]).to_csv("NP_out/dcfc_breakeven_thresholds.csv", index=False)
    print(sens.round(2).to_string(index=False))
    print(short[["ID", "GEOID", "Expected", "Ports_L2_DC"]].round(1).to_string(index=False))
    print(pd.read_csv("NP_out/dcfc_breakeven_thresholds.csv").to_string(index=False))

if __name__ == "__main__":
    main()
