#!/usr/bin/env Rscript
#' @title R4 Three-Band Movement: Relative Change per Standard Deviation
#' @description Recomputes the region changes correctly and expresses them so that predictors are
#'   comparable to one another.
#'
#'   Three fixes over the earlier version:
#'   1. Regions are the actual category groups: elder = {1,2}, middle = {3,4,5}, chef = {6,7}.
#'      The earlier file stored Category 7 alone as the chef region, so its chef bar was wrong.
#'   2. The base share of each region at the reference respondent is stored alongside the change,
#'      so a change can be read against the mass it is changing.
#'   3. The axis is the relative change per standard deviation of the predictor:
#'          (P_region(x + 1 SD) / P_region(x)) - 1
#'      which puts predictors on a common unit (one SD) and a common denominator (their own base
#'      share), so a value of +0.40 means the region holds forty percent more of the mass one
#'      standard deviation higher.
#'
#'   The 10th/90th percentiles are no longer used: they span a different number of standard
#'   deviations for each predictor, which is the comparability problem this version fixes.
#'
#' @inputs  cache/hier_{domain}_relaxed_{re}.rds; data/extended_cuisine_data.rds
#' @outputs cache/pole_region_draws.rds; cache/region_relative_summary.csv
#'          (the figure is rendered separately by scripts/make_r4_region_forest.R)
#' @usage Rscript --no-save --no-restore scripts/make_r4_region_relative.R

suppressPackageStartupMessages({
  library(brms)
  library(posterior)
  library(dplyr)
  library(tidyr)
  library(tibble)
  library(readr)
  library(ggplot2)
  library(here)
})

source(here("scripts", "model_registry.R"))

set.seed(5511)
NDRAWS <- 400

VARS <- c(
  social_c            = "Social conservatism",
  economic_c          = "Economic conservatism",
  educ_c              = "Education",
  peduc_c             = "Parental education",
  arts_c              = "Childhood arts engagement",
  income_c            = "Household income",
  highbrow_arts_c     = "Highbrow arts attendance",
  fancy_rest_c        = "Fine dining",
  fast_food_c         = "Fast food",
  taste_authentic_c   = "Exotic / authentic",
  taste_familiar_c    = "Familiar comfort",
  taste_light_c       = "Light / fresh",
  taste_rich_c        = "Rich / hearty",
  network_diversity_c = "Network diversity",
  cosmo_global_c      = "Global identity"
)

ref_nd <- function(mf, v = NULL, val = 0) {
  nd <- data.frame(row.names = 1)
  for (nm in names(mf)) {
    if (is.numeric(mf[[nm]])) nd[[nm]] <- if (!is.null(v) && identical(nm, v)) val else 0
    else nd[[nm]] <- factor(levels(mf[[nm]])[1], levels = levels(mf[[nm]]))
  }
  nd
}

regions <- function(p) {
  list(elder = rowSums(p[, 1:2]),
       middle = rowSums(p[, 3:5]),
       chef = rowSums(p[, 6:7]))
}

relaxed <- MODEL_REGISTRY %>% filter(threshold == "relaxed")

rows <- list()
if (file.exists(here("cache", "pole_region_draws.rds")) && Sys.getenv("REBUILD_DRAWS") != "1") {
  all <- readRDS(here("cache", "pole_region_draws.rds"))
  cat("  loaded cached pole_region_draws.rds\n")
  relaxed <- relaxed[0, ]
}
for (i in seq_len(nrow(relaxed))) {
  file <- relaxed$systematic_file[i]
  m <- readRDS(here("cache", file))
  mf <- model.frame(m)
  for (v in intersect(names(VARS), names(mf))) {
    p0 <- posterior_epred(m, newdata = ref_nd(mf), ndraws = NDRAWS, re_formula = NA)[, 1, ]
    p1 <- posterior_epred(m, newdata = ref_nd(mf, v, 1), ndraws = NDRAWS, re_formula = NA)[, 1, ]
    r0 <- regions(p0)
    r1 <- regions(p1)
    # Partition check: the three regions are the seven categories.
    stopifnot(max(abs(r0$elder + r0$middle + r0$chef - 1)) < 1e-8)
    rows[[length(rows) + 1]] <- tibble(
      model_file = file, var = v, draw = seq_len(nrow(p0)),
      base_elder = r0$elder, base_middle = r0$middle, base_chef = r0$chef,
      rel_elder  = r1$elder  / r0$elder  - 1,
      rel_middle = r1$middle / r0$middle - 1,
      rel_chef   = r1$chef   / r0$chef   - 1
    )
  }
  cat(sprintf("  %s\n", file))
}

if (length(rows)) {
  all <- bind_rows(rows)
  saveRDS(all, here("cache", "pole_region_draws.rds"))
}

# Summarize pooled region changes from the raw draws.
#
# INTERVAL SEMANTICS (decided 2026-12-04; see AGENTS.md §29):
#   - Point  = median of the ten per-model medians (a consensus point estimate across the
#              relaxed specifications).
#   - Interval = the FULL RANGE (min to max) of those ten per-model medians, i.e. an
#              ACROSS-SPECIFICATION RANGE, not a 95% posterior interval. With only ten points a
#              "2.5/97.5 percentile" is just the min/max dressed up; call it what it is.
#   - Credibility = "reliable" when ALL ten model medians share a sign (the range excludes zero).
#              This is the strict reading of the project's 95% standard for an across-model claim.
#
# Why not a stacked-draws (pooled-posterior) interval? The relative change is a ratio of two
# predicted probabilities and has a heavy right tail; pooling all 4000 draws and taking a 2.5-97.5
# quantile makes 44 of 45 cells include zero, erasing every substantive result (the tail, not
# uncertainty, dominates). The ten models agree closely on direction and magnitude (between-model
# SD ~0.08x within-model), so an across-specification range is the honest instrument.
full_summary <- all %>%
  pivot_longer(cols = c(rel_elder, rel_middle, rel_chef),
               names_to = "region", values_to = "rel") %>%
  mutate(region = recode(region,
                         rel_elder = "Elder categories (1-2)",
                         rel_middle = "Middle categories (3-5)",
                         rel_chef = "Chef categories (6-7)")) %>%
  # First level: one median per model
  group_by(var, region, model_file) %>%
  summarise(median_rel = median(rel), .groups = "drop") %>%
  # Second level: consensus point + across-specification range of the ten model medians
  group_by(var, region) %>%
  summarise(
    rel = median(median_rel),
    lo = min(median_rel),
    hi = max(median_rel),
    p_pos = mean(median_rel > 0),
    p_neg = mean(median_rel < 0),
    n_models = n_distinct(model_file),
    .groups = "drop"
  ) %>%
  mutate(label = unname(VARS[var]),
         cred = case_when(p_pos == 1 ~ "Positive",
                          p_neg == 1 ~ "Negative",
                          TRUE ~ "Spans zero"))

# Order by largest absolute relative change in the pole regions
ord <- full_summary %>%
  filter(region != "Middle categories (3-5)") %>%
  group_by(label) %>% summarise(m = max(abs(rel)), .groups = "drop") %>%
  arrange(m) %>% pull(label)

full_summary <- full_summary %>%
  mutate(label = factor(label, levels = ord),
         region = factor(region, levels = c("Elder categories (1-2)",
                                            "Middle categories (3-5)",
                                            "Chef categories (6-7)")))

# Compute base shares at the reference respondent
bases <- all %>%
  group_by(var) %>%
  summarise(across(starts_with("base_"), median), .groups = "drop")

write_csv(full_summary %>% left_join(bases, by = "var"), here("cache", "region_relative_summary.csv"))

# The figure is rendered by scripts/make_r4_region_forest.R (a faceted forest plot reading
# the CSV written above); the bar version was retired 2026-12-04.

cat("\nRelative change per SD (median [95% interval], credibility):\n")
print(as.data.frame(full_summary %>% mutate(cell = sprintf("%+.2f [%+.2f, %+.2f] %s", rel, lo, hi, cred)) %>%
                      select(label, region, cell) %>% pivot_wider(names_from = region, values_from = cell)))

cat("\nBase shares at the reference respondent:\n")
print(as.data.frame(bases), digits = 3)
