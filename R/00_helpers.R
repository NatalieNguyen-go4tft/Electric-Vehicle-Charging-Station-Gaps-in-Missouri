suppressPackageStartupMessages({library(readr); library(dplyr); library(stringr); library(tidyr)})
dir.create("NP_out", showWarnings = FALSE)
read_chr <- function(path, ...) read_csv(path, col_types = cols(.default = col_character()), ...)
geoid_from <- function(x) str_sub(x, -11)   # "1400000US29001950100" -> "29001950100"
