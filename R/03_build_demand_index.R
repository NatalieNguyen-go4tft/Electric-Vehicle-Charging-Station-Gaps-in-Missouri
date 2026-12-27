# Demand index (0-1) for every tract. Output: NP_out/tract_demand_index.csv
source("R/00_helpers.R")
population <- read_chr("NP_data/acs_population_by_tract_2025.csv") |>
  transmute(GEOID = geoid_from(GEO_ID), Pop = as.numeric(POPULATION))   # source GEOID has only 9 chars
median_income <- read_chr("NP_data/acs_median_household_income_by_tract_2024.csv", skip = 2,
                          col_names = c("GEO_ID", "TRACT", "COUNTY", "STATE", "INC")) |>
  transmute(GEOID = geoid_from(GEO_ID),
            MedHHInc = as.numeric(str_remove_all(na_if(INC, "-"), "[,+]")))
house_tenure <- read_chr("NP_out/tract_housing_tenure.csv") |>
  transmute(GEOID, County, HH = replace_na(as.numeric(Occ_HU), 0),
            Renter_HU = as.numeric(Renter_HU), MultiUnit_HU = as.numeric(MultiUnit_HU))

# Prefer the file made by 01_download_lodes_jobs.R; fall back to the Excel copy
jobs <- if (file.exists("NP_out/lodes_jobs_by_tract_2024.csv")) {
  read_chr("NP_out/lodes_jobs_by_tract_2024.csv")
} else {
  readxl::read_excel("NP_data/lodes_jobs_by_tract_2024.xls", col_types = "text")
}
jobs <- jobs |> transmute(GEOID = str_pad(str_trim(GEOID), 11, pad = "0"), Jobs = as.numeric(JOBS))
stopifnot(!anyDuplicated(jobs$GEOID))

norm01 <- function(x, lo_p = 0.02, hi_p = 0.98) {
  b <- quantile(x, c(lo_p, hi_p), na.rm = TRUE)
  if (b[2] <= b[1]) return(ifelse(is.na(x), NA_real_, 0))
  (pmin(pmax(x, b[1]), b[2]) - b[1]) / (b[2] - b[1])
}
w_base <- c(Pop = 0.25, MedHHInc = 0.20, Jobs = 0.25, MultiUnit_HU = 0.15, Renter_HU = 0.15)

demand_index <- house_tenure |>
  left_join(population, by = "GEOID") |>
  left_join(median_income, by = "GEOID") |>
  left_join(jobs, by = "GEOID") |>
  mutate(Jobs = replace_na(Jobs, 0),
         across(all_of(names(w_base)), norm01, .names = "N_{.col}"))
demand_index$NEED_IDX <- as.vector(as.matrix(demand_index[paste0("N_", names(w_base))]) %*% w_base)
stopifnot(!anyDuplicated(demand_index$GEOID))
write_csv(demand_index, "NP_out/tract_demand_index.csv", na = "")
