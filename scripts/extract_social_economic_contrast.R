#' @title Social Conservatism vs. Economic Conservatism: Direct Contrast (H3)
#' @description Computes the posterior distribution of b_social_c - b_economic_c, the direct test
#'   the Gelman rule requires before any claim that the two ideological axes differ. The contrast
#'   is formed draw-by-draw within each model, so it carries the posterior correlation between the
#'   two coefficients (forming it from separate intervals would not).
#'
#'   Two parameterizations are handled:
#'     - strict / proportional-odds models: single coefficients b_social_c, b_economic_c
#'     - relaxed / category-specific models: bcs_social_c[k], bcs_economic_c[k] for k = 1..6,
#'       the six adjacent-category boundaries. The contrast is formed at each boundary and then
#'       also averaged across the six boundaries to give a single pooled per-model value.
#'
#' @inputs  cache/hier_*.rds (via scripts/model_registry.R)
#'   run_boundary_profile() does the same job for a SINGLE predictor: it reads every relaxed
#'   model that carries the term, caches the coefficient at each of the six boundaries, and
#'   expresses it as a percent change in the odds of taking that step. The Results prose
#'   quotes these individual per-boundary effects for the dining practices ("about 55
#'   percent more likely to move from leaning toward the traditional preparation to leaning
#'   toward the middle"), which had no cache behind them before 2026-12-05.
#'
#' @outputs cache/social_economic_contrast.csv          one row per model x boundary
#'          cache/social_economic_contrast_pooled.csv   one row per model (strict: single
#'                                                      coefficient; relaxed: mean of boundaries)
#'          cache/social_economic_contrast_envelope.csv headline pooled-across-models summary
#'          cache/social_economic_contrast_draws.rds    long posterior draws of the contrast, for
#'                                                      posterior-slab plots
#'          cache/boundary_profiles.csv                 one row per predictor x model x boundary:
#'                                                      the individual effect at that step
#'
#' @usage Rscript --no-save --no-restore scripts/extract_social_economic_contrast.R

suppressPackageStartupMessages({
  library(brms)
  library(posterior)
  library(dplyr)
  library(tibble)
  library(readr)
  library(here)
})

source(here("scripts", "model_registry.R"))

CRED <- 0.95

# A contrast need not exist in the strict models (the base domain does not carry every term).
safe_min <- function(x) if (length(x) == 0) NA_real_ else min(x)
safe_max <- function(x) if (length(x) == 0) NA_real_ else max(x)

#' Summarize a vector of posterior draws of a contrast.
summ <- function(d, label, boundary = NA_integer_) {
  tibble(
    model_label = label,
    boundary = boundary,
    median = median(d),
    mean = mean(d),
    q025 = unname(quantile(d, 0.025)),
    q975 = unname(quantile(d, 0.975)),
    p_gt_0 = mean(d > 0),
    p_lt_0 = mean(d < 0),
    n_draws = length(d)
  )
}

#' Extract a first-minus-second coefficient contrast from one model, in whichever
#' parameterization it uses. `v1` and `v2` are the term stems (e.g. "social_c").
contrast_from_model <- function(path, label, v1, v2) {
  m <- readRDS(path)
  vars <- posterior::variables(m)
  dr <- posterior::as_draws_df(m)

  has_b <- all(c(paste0("b_", v1), paste0("b_", v2)) %in% vars)
  cs_soc <- sort(grep(paste0("^bcs_", v1, "\\["), vars, value = TRUE))
  cs_eco <- sort(grep(paste0("^bcs_", v2, "\\["), vars, value = TRUE))

  if (has_b) {
    d <- dr[[paste0("b_", v1)]] - dr[[paste0("b_", v2)]]
    return(list(
      per_boundary = summ(d, label, boundary = NA_integer_),
      pooled = summ(d, label, boundary = NA_integer_),
      draws = tibble(model_label = label, boundary = NA_integer_, value = as.numeric(d))
    ))
  }

  if (length(cs_soc) == length(cs_eco) && length(cs_soc) > 0) {
    per_b <- lapply(seq_along(cs_soc), function(k) {
      summ(dr[[cs_soc[k]]] - dr[[cs_eco[k]]], label, boundary = k)
    }) |> bind_rows()
    # pooled: average the contrast across the six boundaries within each draw
    mat_soc <- as.matrix(dr[, cs_soc])
    mat_eco <- as.matrix(dr[, cs_eco])
    d_pooled <- rowMeans(mat_soc - mat_eco)
    # long draws: one row per draw x boundary, plus the bound-averaged value (boundary = 0)
    b_draws <- lapply(seq_along(cs_soc), function(k) {
      tibble(model_label = label, boundary = k,
             value = as.numeric(dr[[cs_soc[k]]] - dr[[cs_eco[k]]]))
    }) |> bind_rows()
    pooled_draws <- tibble(model_label = label, boundary = 0L, value = as.numeric(d_pooled))
    return(list(
      per_boundary = per_b,
      pooled = summ(d_pooled, label, boundary = NA_integer_),
      draws = bind_rows(b_draws, pooled_draws)
    ))
  }

  stop(sprintf("No %s / %s coefficients found in %s", v1, v2, basename(path)))
}

# ---------------------------------------------------------------------------
# Models: the two omnibus specifications plus the four strict domain models that
# carry single coefficients. Random slopes are irrelevant to a fixed-effect
# contrast (the population coefficient is the same quantity), so this covers the
# strict and relaxed parameterizations without refitting anything.
# ---------------------------------------------------------------------------
targets <- tribble(
  ~file,                              ~label,                            ~threshold,
  "hier_meta_relaxed_ri.rds",         "Omnibus relaxed (random intercepts)", "relaxed",
  "hier_meta_relaxed_rs.rds",         "Omnibus relaxed (random slopes)",     "relaxed",
  "hier_base_strict_ri.rds",          "Strict proportional odds",            "strict",
  "hier_base_strict_rs.rds",          "Strict proportional odds (slopes)",   "strict"
)

#' Run one contrast across the model targets and write its output files.
run_contrast <- function(v1, v2, slug, description) {
  message("\n=== ", description, " (", v1, " minus ", v2, ") ===")
  results <- lapply(seq_len(nrow(targets)), function(i) {
    path <- here("cache", targets$file[i])
    if (!file.exists(path)) {
      message("missing: ", targets$file[i])
      return(NULL)
    }
    vars <- posterior::variables(readRDS(path))
    needed <- c(paste0("b_", v1), paste0("b_", v2))
    cs_needed <- any(grepl(paste0("^bcs_", v1, "\\["), vars)) &&
                 any(grepl(paste0("^bcs_", v2, "\\["), vars))
    if (!all(needed %in% vars) && !cs_needed) {
      message("  ", targets$label[i], " -- terms absent, skipped")
      return(NULL)
    }
    message("  ", targets$label[i])
    out <- contrast_from_model(path, targets$label[i], v1, v2)
    out$per_boundary$model_file <- targets$file[i]
    out$per_boundary$threshold <- targets$threshold[i]
    out$per_boundary$contrast <- slug
    out$pooled$model_file <- targets$file[i]
    out$pooled$threshold <- targets$threshold[i]
    out$pooled$contrast <- slug
    out
  })

  results <- Filter(Negate(is.null), results)
  per_boundary <- bind_rows(lapply(results, `[[`, "per_boundary"))
  pooled <- bind_rows(lapply(results, `[[`, "pooled"))
  draws <- bind_rows(lapply(results, `[[`, "draws"))

  write_csv(per_boundary, here("cache", paste0(slug, ".csv")))
  write_csv(pooled, here("cache", paste0(slug, "_pooled.csv")))
  saveRDS(draws, here("cache", paste0(slug, "_draws.rds")))

  relaxed_b <- per_boundary |> filter(threshold == "relaxed")
  envelope <- tibble(
    contrast = slug,
    specification = c("relaxed omnibus (6 boundaries x 2 RE specifications)",
                      "strict proportional odds (single coefficient)"),
    n_estimates = c(nrow(relaxed_b), sum(pooled$threshold == "strict")),
    min_median = c(min(relaxed_b$median), safe_min(pooled$median[pooled$threshold == "strict"])),
    max_median = c(max(relaxed_b$median), safe_max(pooled$median[pooled$threshold == "strict"])),
    n_reliably_positive = c(sum(relaxed_b$p_gt_0 >= CRED),
                            sum(pooled$p_gt_0[pooled$threshold == "strict"] >= CRED)),
    n_reliably_negative = c(sum(relaxed_b$p_lt_0 >= CRED),
                            sum(pooled$p_lt_0[pooled$threshold == "strict"] >= CRED)),
    min_p_gt_0 = c(min(relaxed_b$p_gt_0), safe_min(pooled$p_gt_0[pooled$threshold == "strict"]))
  )
  write_csv(envelope, here("cache", paste0(slug, "_envelope.csv")))

  message("--- pooled per model ---")
  print(as.data.frame(pooled[, c("model_label", "median", "q025", "q975", "p_gt_0")]), digits = 3)
  message("--- envelope ---")
  print(as.data.frame(envelope), digits = 3)
  invisible(list(per_boundary = per_boundary, pooled = pooled, envelope = envelope))
}

# ---------------------------------------------------------------------------
# Individual per-boundary effects, for the Results prose that quotes a single
# predictor's effect at a named step rather than a contrast between two.
# ---------------------------------------------------------------------------
PROFILE_STEMS <- c(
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

#' Profile one predictor's effect at each of the six adjacent-category boundaries, across
#' every relaxed model that carries the term. Reads each model once and pulls every stem in
#' `stems` from it, so the cost is one pass over the relaxed fits.
#'
#' The point estimate is the median of that model's draws; `pct` is the same quantity as a
#' percent change in the odds of moving up one category (exp(median) - 1). `reliable` is the
#' project's 0.95 standard within a model, and `direction` its sign.
run_boundary_profile <- function(stems, slug = "boundary_profiles") {
  relaxed <- MODEL_REGISTRY |> filter(threshold == "relaxed")
  rows <- list()
  for (i in seq_len(nrow(relaxed))) {
    path <- here("cache", relaxed$systematic_file[i])
    if (!file.exists(path)) {
      message("missing: ", relaxed$systematic_file[i])
      next
    }
    m <- readRDS(path)
    vars <- posterior::variables(m)
    dr <- posterior::as_draws_df(m)
    found <- 0L
    for (stem in names(stems)) {
      cs <- sort(grep(paste0("^bcs_", stem, "\\["), vars, value = TRUE))
      if (length(cs) == 0) next
      found <- found + 1L
      for (k in seq_along(cs)) {
        d <- as.numeric(dr[[cs[k]]])
        rows[[length(rows) + 1L]] <- tibble(
          predictor = stem,
          predictor_label = unname(stems[[stem]]),
          domain = relaxed$domain[i],
          model_file = relaxed$systematic_file[i],
          model_label = relaxed$domain_label[i],
          re = relaxed$re[i],
          boundary = k,
          median = median(d),
          pct = (exp(median(d)) - 1) * 100,
          q025 = unname(quantile(d, 0.025)),
          q975 = unname(quantile(d, 0.975)),
          p_gt_0 = mean(d > 0),
          p_lt_0 = mean(d < 0),
          n_draws = length(d)
        )
      }
    }
    message(sprintf("  %-28s %2d stems", relaxed$systematic_file[i], found))
  }
  out <- bind_rows(rows) |>
    mutate(
      reliable = p_gt_0 >= CRED | p_lt_0 >= CRED,
      direction = ifelse(!reliable, "unresolved", ifelse(median > 0, "positive", "negative"))
    ) |>
    select(predictor, predictor_label, domain, model_file, model_label, re, boundary,
           median, pct, q025, q975, p_gt_0, p_lt_0, n_draws, reliable, direction)
  write_csv(out, here("cache", paste0(slug, ".csv")))
  message(sprintf("--- %s: %d rows, %d predictors x %d models ---", slug, nrow(out),
                  length(unique(out$predictor)), length(unique(out$model_file))))
  invisible(out)
}

run_boundary_profile(PROFILE_STEMS)

# H3: social conservatism vs economic conservatism (Results, Figure 4)
run_contrast("social_c", "economic_c", "social_economic_contrast",
             "Social conservatism minus economic conservatism")

# H7: adult arts attendance vs fine dining frequency. The manuscript's "arts attendance" is
# highbrow_arts_c (attendance at museums, galleries, symphony, opera, theater); arts_c is
# childhood engagement with the arts and is a different variable.
run_contrast("highbrow_arts_c", "fancy_rest_c", "arts_finedining_contrast",
             "Arts attendance minus fine dining")
