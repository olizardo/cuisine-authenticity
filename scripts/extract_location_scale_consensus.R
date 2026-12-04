#!/usr/bin/env Rscript
#' @title Extract Consensus (Location-Scale) Summaries for the R6 Results Subsection
#' @description Reads the three cached distributional ACAT fits and writes a single tidy
#'   summary of everything R6 reports: cuisine baseline consensus (discrimination random
#'   intercepts), global demographic effects on consensus (disc discrimination fixed
#'   effects), cuisine-specific consensus slopes (net = population coefficient + cuisine
#'   deviation), and the three-model WAIC comparison. Every number in the R6 prose comes
#'   from this output.
#' @details Point estimate convention: posterior median. Credibility convention (project
#'   standard): credibly positive if P(theta > 0) >= 0.95, credibly negative if
#'   P(theta < 0) >= 0.95, otherwise spans zero. Random slopes in brms are deviations from
#'   the population-level coefficient, so cuisine-specific net slopes add b_disc_<term>
#'   back to r_cuisine__disc[cuisine, <term>].
#' @inputs  cache/hier_1_baseline.rds, cache/hier_4_var.rds, cache/hier_5_var_rs.rds
#' @outputs cache/location_scale_consensus_summary.csv
#'          cache/location_scale_consensus_summary.rds
#' @run     Rscript --no-save --no-restore scripts/extract_location_scale_consensus.R

suppressPackageStartupMessages({
  library(brms)
  library(dplyr)
  library(tidyr)
  library(tibble)
  library(stringr)
  library(readr)
  library(here)
})

cache_dir <- here("cache")

m1 <- readRDS(file.path(cache_dir, "hier_1_baseline.rds"))
m4 <- readRDS(file.path(cache_dir, "hier_4_var.rds"))
m5 <- readRDS(file.path(cache_dir, "hier_5_var_rs.rds"))

cred_status <- function(p_pos) {
  case_when(
    p_pos >= 0.95 ~ "Credibly Positive",
    p_pos <= 0.05 ~ "Credibly Negative",
    TRUE          ~ "Spans Zero"
  )
}

summarise_draws <- function(value) {
  tibble(
    median = median(value),
    q025   = quantile(value, 0.025, names = FALSE),
    q975   = quantile(value, 0.975, names = FALSE),
    p_pos  = mean(value > 0),
    p_neg  = mean(value < 0)
  ) |>
    mutate(cred = cred_status(p_pos))
}

cuisine_label <- function(x) {
  x |> str_replace_all("_", " ") |> str_to_title()
}

## 1. Baseline consensus by cuisine (discrimination random intercepts, Model 5) ----------
d5 <- as_draws_df(m5)
cuisines <- rownames(ranef(m5)$cuisine)

baseline_consensus <- bind_rows(lapply(cuisines, function(cu) {
  v <- d5[[paste0("r_cuisine__disc[", cu, ",Intercept]")]]
  summarise_draws(v) |> mutate(cuisine = cuisine_label(cu), .before = 1)
})) |>
  mutate(component = "baseline_consensus", term = "disc_Intercept", .after = cuisine)

## 2. Global demographic effects on consensus (Model 4 disc fixed effects) ---------------
disc_terms <- c("educ_c", "peduc_c", "social_c", "economic_c", "arts_c")

global_consensus <- bind_rows(lapply(disc_terms, function(tm) {
  v <- as.data.frame(m4)[[paste0("b_disc_", tm)]]
  summarise_draws(v) |> mutate(cuisine = "ALL", term = tm, .before = 1)
})) |>
  mutate(component = "global_consensus", .after = cuisine)

## 3. Cuisine-specific consensus slopes (net = fixed + cuisine deviation, Model 5) -------
net_slope <- function(term) {
  fixed <- d5[[paste0("b_disc_", term)]]
  bind_rows(lapply(cuisines, function(cu) {
    re <- d5[[paste0("r_cuisine__disc[", cu, ",", term, "]")]]
    summarise_draws(fixed + re) |> mutate(cuisine = cuisine_label(cu), term = term, .before = 1)
  }))
}

cuisine_consensus_slopes <- bind_rows(lapply(disc_terms, net_slope)) |>
  mutate(component = "cuisine_consensus_slope", .after = cuisine)

## 4. Three-model WAIC comparison (location-scale stream) --------------------------------
waic_of <- function(m) m$criteria$waic$estimates["waic", 1]
waic_ref <- waic_of(m1)
waic_comparison <- tibble(
  model  = c("Model 1 (location only, strict)",
             "Model 4 (variance strict)",
             "Model 5 (variance + random slopes)"),
  file   = c("hier_1_baseline.rds", "hier_4_var.rds", "hier_5_var_rs.rds"),
  waic   = c(waic_ref, waic_of(m4), waic_of(m5))
) |>
  mutate(delta_waic = waic - waic_ref)

## 5. Combine and write -----------------------------------------------------------------
summary_tbl <- bind_rows(
  baseline_consensus, global_consensus, cuisine_consensus_slopes
) |>
  mutate(across(c(median, q025, q975, p_pos, p_neg), ~ round(.x, 4))) |>
  arrange(component, term, median)

write_csv(summary_tbl, file.path(cache_dir, "location_scale_consensus_summary.csv"))
saveRDS(list(summary = summary_tbl, waic = waic_comparison),
        file.path(cache_dir, "location_scale_consensus_summary.rds"))

cat("Wrote cache/location_scale_consensus_summary.csv\n")
cat("  rows:", nrow(summary_tbl), "| components:",
    paste(unique(summary_tbl$component), collapse = ", "), "\n\n")
cat("WAIC comparison (Model 5 best):\n")
print(as.data.frame(waic_comparison), row.names = FALSE)
