# Join public stations to tracts, then compute the fair-share gap.
# Outputs: NP_out/public_ev_stations.csv, tract_demand_supply_gap.csv, county_fair_share_gap.csv, priority_counties.csv
source("R/00_helpers.R")
suppressPackageStartupMessages(library(sf))

stations <- read_chr("NP_data/afdc_ev_charging_stations_2025.csv") |>
  filter(`Status Code` == "E", str_starts(`Groups With Access Code`, "Public")) |>
  transmute(ID, Station = `Station Name`, City, Network = `EV Network`,
            L2 = replace_na(as.numeric(`EV Level2 EVSE Num`), 0),
            DCFC = replace_na(as.numeric(`EV DC Fast Count`), 0),
            Ports = L2 + DCFC, OpenDate = `Open Date`,
            Latitude = as.numeric(Latitude), Longitude = as.numeric(Longitude))

tracts <- st_read("NP_data/census_tract_boundaries_2020.geojson", quiet = TRUE) |>
  st_transform(5070) |> select(GEOID)
pts <- st_as_sf(stations, coords = c("Longitude", "Latitude"), crs = 4326, remove = FALSE) |>
  st_transform(5070)
hit <- st_nearest_feature(pts, tracts)      # nearest also catches points just outside a boundary
stations$GEOID <- tracts$GEOID[hit]
write_csv(stations, "NP_out/public_ev_stations.csv", na = "")

supply <- stations |> group_by(GEOID) |> summarise(Ports_L2_DC = sum(Ports), .groups = "drop")
d <- read_csv("NP_out/tract_demand_index.csv", col_types = cols(GEOID = "c")) |>
  left_join(supply, by = "GEOID") |>
  mutate(Ports_L2_DC = replace_na(Ports_L2_DC, 0),
         cn = County |> str_remove(",\\s*Missouri$") |> str_remove("(?i)\\s+county$") |> str_squish(),
         Unit = case_when(
           cn %in% c("Jackson", "Clay", "Platte") ~ "KC metro",
           str_to_lower(cn) %in% c("st. louis", "st. louis city") ~ "St. Louis city + county",
           TRUE ~ cn))
stopifnot(sum(d$Ports_L2_DC) == sum(stations$Ports))

rate <- sum(stations$Ports) / sum(d$NEED_IDX * d$HH, na.rm = TRUE)
d <- d |> mutate(Expected = NEED_IDX * HH * rate, Deficit = Expected - Ports_L2_DC)
units <- d |>
  group_by(Unit) |>
  summarise(mass = sum(NEED_IDX * HH, na.rm = TRUE), ports = sum(Ports_L2_DC),
            pop = sum(Pop, na.rm = TRUE), households = sum(HH), .groups = "drop") |>
  mutate(expected = mass * rate, deficit = expected - ports, coverage = ports / expected)
picks <- units |> filter(pop >= 50000, deficit >= 50, coverage < 0.5) |> arrange(desc(deficit))

write_csv(d, "NP_out/tract_demand_supply_gap.csv", na = "")
write_csv(units, "NP_out/county_fair_share_gap.csv")
write_csv(picks, "NP_out/priority_counties.csv")
cat("Stations:", nrow(stations), " Ports:", sum(stations$Ports), " Units:", nrow(units),
    " Mass:", round(sum(units$mass)), " Spearman:", round(cor(units$mass, units$ports, method = "spearman"), 2), "\n")
print(as.data.frame(picks))
