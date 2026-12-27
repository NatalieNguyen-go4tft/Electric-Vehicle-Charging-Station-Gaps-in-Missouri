# Jobs by census tract from LEHD LODES8 (WAC). Needs internet access.
# Output: NP_out/lodes_jobs_by_tract_2024.csv
source("R/00_helpers.R")
base <- "https://lehd.ces.census.gov/data/lodes/LODES8/mo/"
wac <- read_csv(paste0(base, "wac/mo_wac_S000_JT00_2024.csv.gz"),
                col_types = cols(w_geocode = col_character()))
xwalk <- read_chr(paste0(base, "mo_xwalk.csv.gz"), col_select = c(tabblk2020, trct))
jobs_tract <- wac |>
  left_join(xwalk, by = c("w_geocode" = "tabblk2020")) |>
  group_by(GEOID = trct) |>
  summarise(JOBS = sum(C000), .groups = "drop")
stopifnot(!anyNA(jobs_tract$GEOID), sum(jobs_tract$JOBS) == sum(wac$C000))
write_csv(jobs_tract, "NP_out/lodes_jobs_by_tract_2024.csv")
