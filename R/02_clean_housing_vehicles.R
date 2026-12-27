# ACS table S2504: tenure, units in structure and vehicles, by census tract.
source("R/00_helpers.R")
raw_file <- "NP_data/acs_s2504_housing_tenure_vehicles.csv"
cols_raw <- names(read_chr(raw_file, n_max = 0))
house_tenure <- read_chr(raw_file, skip = 2, col_names = cols_raw) |>
  transmute(GEO_ID, GEOID = geoid_from(GEO_ID), tract_name = `CENSUS TRACT`, state = str_trim(STATE), County = str_trim(COUNTY),
            Occ_HU = as.numeric(S2504_C01_001E), Owner_HU = as.numeric(S2504_C03_001E),
            Renter_HU = as.numeric(S2504_C05_001E),
            U_2 = as.numeric(S2504_C01_004E), U_3_4 = as.numeric(S2504_C01_005E),
            U_5_9 = as.numeric(S2504_C01_006E), U_10p = as.numeric(S2504_C01_007E),
            Veh_0 = as.numeric(S2504_C01_027E), Veh_1 = as.numeric(S2504_C01_028E),
            Veh_2 = as.numeric(S2504_C01_029E), Veh_3p = as.numeric(S2504_C01_030E)) |>
  mutate(across(where(is.numeric), ~ if_else(. < 0, NA_real_, .)),
         MultiUnit_HU = U_5_9 + U_10p,
         HH_total = Occ_HU,
         Occ_HU = na_if(Occ_HU, 0),
         PctRenter = Renter_HU / Occ_HU,
         PctMultiUnit = MultiUnit_HU / Occ_HU,
         PctMU_2plus = (U_2 + U_3_4 + U_5_9 + U_10p) / Occ_HU,
         PctNoVeh = Veh_0 / Occ_HU,
         Est_Veh = Veh_1 + 2 * Veh_2 + 3.3 * Veh_3p)   # 3+ vehicles counted as 3.3
stopifnot(all(nchar(house_tenure$GEOID) == 11), !anyDuplicated(house_tenure$GEOID))
house_tenure |>
  select(GEO_ID, GEOID, County, Occ_HU, Owner_HU, Renter_HU, MultiUnit_HU, U_5_9, U_10p,
         PctRenter, PctMultiUnit, PctMU_2plus, PctNoVeh, Est_Veh) |>
  write_csv("NP_out/tract_housing_tenure.csv", na = "")
# layer for ArcGIS
house_tenure |>
  transmute(GEO_ID, `CENSUS TRACT` = tract_name,
            COUNTY = County, STATE = state,
            `Number of all households - total` = HH_total,
            `Estimated number of vehicles - all households (3 or more counted as 3.3)` = Est_Veh) |>
  write_csv("NP_out/tract_households_vehicles.csv", na = "")
