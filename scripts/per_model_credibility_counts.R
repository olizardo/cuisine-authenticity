#!/usr/bin/env Rscript
#' @title Per-model credibility counts for every pooled predictor
#' @description Counts, for each predictor, how many of the model specifications that estimate it
#'   meet the manuscript's reliability standard (95 percent of posterior mass on one side), and
#'   writes one row per predictor with n_pos, n_neg, n_span and the match percentage.
#'
#'   This replaces the cache's `consensus_direction` label, which fires on a 70 percent majority.
#'   The manuscript states the raw counts so a reader can judge the spread rather than inherit a
#'   label.
#'
#'   `param_type` MUST be filtered to scalar and cs_average. The relaxed models store one
#'   `bcs_*[k]` row per boundary, so an unfiltered count double- or sextuple-counts every
#'   predictor and inflates n.
#'
#' @inputs  cache/fixed_effects_all_models.csv
#' @outputs cache/per_model_credibility_counts.csv
#' @usage   Rscript --no-save --no-restore scripts/per_model_credibility_counts.R

suppressPackageStartupMessages({
  library(dplyr)
  library(readr)
  library(here)
})

a <- read_csv(here("cache", "fixed_effects_all_models.csv"), show_col_types = FALSE) |>
  filter(param_type %in% c("scalar", "cs_average")) |>
  mutate(cred = case_when(
    p_gt_0 >= 0.95 ~ "POS",
    p_lt_0 >= 0.95 ~ "NEG",
    TRUE           ~ "SPAN"
  )) |>
  # one row per predictor per model
  distinct(label, model_file, .keep_all = TRUE)

out <- a |>
  group_by(label) |>
  summarise(
    n_specs  = n(),
    n_pos    = sum(cred == "POS"),
    n_neg    = sum(cred == "NEG"),
    n_span   = sum(cred == "SPAN"),
    pct_meet = round(100 * max(n_pos, n_neg) / n()),
    .groups  = "drop"
  ) |>
  arrange(desc(pct_meet), label)

write_csv(out, here("cache", "per_model_credibility_counts.csv"))
print(out, n = Inf)
