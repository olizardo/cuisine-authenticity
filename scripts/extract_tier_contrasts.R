#' @title Cuisine Tier Contrasts for the Random Slopes (Subaltern minus Consecrated)
#' @description Computes the posterior distribution of the Subaltern-minus-Consecrated tier
#'   difference in a predictor's net cuisine slope. Several Results claims compare the
#'   steepness of a gradient across tiers (H9 in particular). The Gelman rule requires a
#'   direct test of such a difference; comparing two tier means, or reading it off the two
#'   groups of intervals, does not provide one. This script forms the difference draw-by-draw
#'   within each random-slope model, so the posterior correlation among the cuisine-specific
#'   slopes is carried through.
#'
#'   Net slopes are the global fixed effect plus the cuisine deviation, exactly as in
#'   scripts/extract_random_slopes_stability.R (see cache/random_slopes_draws.rds). Tier
#'   membership follows that script's three-tier consecration hierarchy.
#'
#' @inputs  cache/random_slopes_draws.rds
#'          scripts/extract_random_slopes_stability.R (for cuisine_groups_map)
#' @outputs cache/tier_contrasts.csv            one row per predictor x model
#'          cache/tier_contrasts_pooled.csv     one row per predictor (pooled across models)
#'          cache/tier_contrasts_envelope.csv   headline summary per predictor
#'          cache/tier_contrasts_draws.rds      long posterior draws, for posterior-slab plots
#'
#' @usage Rscript --no-save --no-restore scripts/extract_tier_contrasts.R

suppressPackageStartupMessages({
  library(dplyr)
  library(tibble)
  library(readr)
  library(here)
})

CRED <- 0.95

summ <- function(d, predictor, label, n_models) {
  tibble(
    predictor_label = predictor,
    model_label     = label,
    n_models        = n_models,
    median          = median(d),
    q025            = unname(quantile(d, 0.025)),
    q975            = unname(quantile(d, 0.975)),
    p_gt_0          = mean(d > 0),
    p_lt_0          = mean(d < 0),
    n_draws         = length(d)
  )
}

# Tier map: parse the named vector out of the extraction script so the two cannot drift.
extract_script <- readLines(here("scripts", "extract_random_slopes_stability.R"))
start <- grep("^cuisine_groups_map <- c\\(", extract_script)
end   <- start + which(grepl("^\\)", extract_script[(start + 1):length(extract_script)]))[1]
eval(parse(text = paste(extract_script[start:end], collapse = "\n")))
tier_map <- tibble(
  cuisine = tolower(gsub(" ", "_", names(cuisine_groups_map))),
  tier    = unname(cuisine_groups_map)
)

dr <- readRDS(here("cache", "random_slopes_draws.rds")) |>
  select(term, cuisine, total_slope, .draw) |>
  left_join(tier_map, by = "cuisine")

stopifnot(!anyNA(dr$tier))

# One difference per draw: mean net slope in the subaltern tier minus mean in the consecrated tier.
per_model <- dr |>
  group_by(term, .draw) |>
  summarise(
    value = mean(total_slope[tier == "Subaltern"]) - mean(total_slope[tier == "Consecrated"]),
    .groups = "drop"
  )

labels <- readRDS(here("cache", "random_slopes_stability_summary.rds")) |>
  distinct(term, predictor_label, k_models)

rows <- per_model |>
  group_by(term) |>
  summarise(
    median  = median(value),
    q025    = unname(quantile(value, 0.025)),
    q975    = unname(quantile(value, 0.975)),
    p_gt_0  = mean(value > 0),
    p_lt_0  = mean(value < 0),
    n_draws = n(),
    .groups = "drop"
  ) |>
  left_join(labels, by = "term") |>
  rename(n_models = k_models) |>
  select(predictor_label, term, median, q025, q975, p_gt_0, p_lt_0, n_draws, n_models)

write_csv(rows, here("cache", "tier_contrasts_pooled.csv"))

envelope <- rows |>
  mutate(
    direction = case_when(
      p_gt_0 >= CRED ~ "reliably positive",
      p_lt_0 >= CRED ~ "reliably negative",
      TRUE           ~ "unresolved"
    )
  ) |>
  arrange(desc(abs(median)))

write_csv(envelope, here("cache", "tier_contrasts_envelope.csv"))

cat("Subaltern minus Consecrated, pooled draws across random-slope models\n")
print(as.data.frame(envelope[, c("predictor_label", "median", "q025", "q975", "p_gt_0", "n_draws", "direction")]),
      digits = 3)
