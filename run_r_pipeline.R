# Run from the repository root. 01_download_lodes_jobs.R is optional (downloads fresh LODES data).
for (f in c("R/02_clean_housing_vehicles.R", "R/03_build_demand_index.R", "R/04_compute_charging_gap.R")) source(f)
