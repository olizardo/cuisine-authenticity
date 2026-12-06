#!/usr/bin/env Rscript
#' @title Export the R4 region draws for manuscript claim checking
#' @description Computes the per-model, per-region median relative change directly from
#'   cache/pole_region_draws.rds and writes a flat CSV that scripts/check_manuscript_claims.py
#'   reads line by line. The CSV in cache/ stores only the summary (median, range, status);
#'   this file carries the per-model medians behind it so the check can state the value the
#'   prose should quote and verify the cache summary against the draws.
#'
#'   Region definitions follow make_r4_region_relative.R: elder = {1,2}, middle = {3,4,5},
#'   chef = {6,7}, relative change = P_region(x + 1 SD) / P_region(x) - 1, one median per model,
#'   the point estimate is the median of those medians, and a region is reliable when every
#'   model median shares a sign.
#'
#' @inputs  cache/pole_region_draws.rds
#' @outputs cache/region_relative_draws.csv (var, region, model_file, median_rel)
#' @usage Rscript --no-save --no-restore scripts/export_region_draws.R

suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
  library(readr)
  library(here)
})

draws <- readRDS(here("cache", "pole_region_draws.rds"))

out <- draws %>%
  pivot_longer(cols = c(rel_elder, rel_middle, rel_chef),
               names_to = "region", values_to = "rel") %>%
  group_by(var, region, model_file) %>%
  summarise(median_rel = median(rel), .groups = "drop") %>%
  arrange(var, region, model_file)

write_csv(out, here("cache", "region_relative_draws.csv"))
cat(sprintf("wrote %d rows across %d predictors\n",
            nrow(out), n_distinct(out$var)))
