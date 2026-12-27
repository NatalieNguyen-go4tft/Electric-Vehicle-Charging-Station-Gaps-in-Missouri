# Where should Missouri's next EV chargers go?

A census-tract demand and supply gap screen for public EV charging in Missouri (1,654 tracts, 1,345 public stations).

**[Live demo](https://natalienguyen-go4tft.github.io/Electric-Vehicle-Charging-Station-Gaps-in-Missouri/)** · **[Tableau dashboard](https://public.tableau.com/app/profile/natalie.nguyen6922/viz/Tableau_17983447683960/MissouriEVChargingGaps)**

**Result:** Jefferson County is the most robust opportunity; St. Charles and Boone depend on the assumptions.

![Fair-share gap](docs/img/county_port_shortfall.png)

| Tool | Role | Where |
|---|---|---|
| R | Data import, cleaning, demand index, fair-share gap | `R/` |
| Python | Sensitivity (216 runs), break-even model, charts, web demo | `python/` |
| ArcGIS Pro | Spatial analysis and map layouts | `docs/img/` |
| Tableau | Interactive dashboard | `tableau/` |

## Run

Needs R (dplyr, readr, stringr, tidyr, readxl, sf) and Python 3.10+. From the repository root:

```bash
Rscript run_r_pipeline.R
pip install -r requirements.txt
python python/sensitivity_and_breakeven.py
python python/make_readme_charts.py
python python/build_demo_page.py
python python/export_tableau_data.py
```

`Rscript R/01_download_lodes_jobs.R` is optional and downloads fresh job data.

## Maps

![Priority counties](docs/img/arcgis_priority_counties_demand.jpg)

## Data

- U.S. Census ACS: population, median household income, table S2504
- LEHD LODES8 workplace area characteristics, 2024
- DOE Alternative Fuels Data Center station export
- Tract boundaries: Census cartographic boundaries (1:500k, 2020), from `uscensusbureau/citysdk`

Stations are kept if status is `E` and access is public. Fair share is relative to today's statewide total, not an absolute need.
