#' @title Consensus (agreement) dimension: contrasts among the disc submodel predictors
#' @description R6 describes economic conservatism as running "the other way" from social
#'   conservatism and calls social conservatism "the strongest source of dispersion". Both
#'   are comparisons between coefficients, and the project's Gelman rule requires a direct
#'   contrast before either is stated. This script forms the social-minus-economic contrast
#'   on the agreement dimension draw-by-draw, from every fitted model that carries a `disc`
#'   submodel, and summarizes it the same way as the location contrasts.
#'
#'   There is no relaxed/threshold dimension here: the `disc` submodel is
#'   `disc ~ educ + peduc + social + economic + arts (+ cuisine random slopes)`, a single
#'   population coefficient per predictor, so the parameterization is always strict.
#'
#'   Sign convention follows the location contrasts: social minus economic. A positive value
#'   means social conservatism raises agreement more (or lowers it less) than economic
#'   conservatism.
#'
#'   NOTE ON THE SUBMODEL SIGN (and a stale memory entry). The memory file records that a
#'   negative `disc` coefficient means MORE dispersion. Reading the posterior file is a
#'   fail-safe: `b_disc_educ_c` is negative and education is reported as LOWERING agreement,
#'   while `b_intercept_disc` is positive and other cuisines are described as settled, so a
#'   negative `disc` coefficient means LESS agreement (a genuine precision submodel). The
#'   social conservative coefficient (-0.30) therefore widens the spread and the economic
#'   one (+0.16) narrows it, which is the reading the caches support.
#'
#' @inputs  cache/hier_4_var.rds, cache/hier_5_var_rs.rds
#' @outputs cache/consensus_social_economic_contrast.csv        one row per model
#'          cache/consensus_social_economic_contrast_draws.rds  posterior draws
#'          cache/consensus_social_economic_contrast_marginals.csv  each coefficient alone,
#'            so the contrast can be read beside the per-model medians it was built from
#'
#' @usage Rscript --no-save --no-restore scripts/extract_consensus_contrast.R

suppressPackageStartupMessages({
  library(posterior)
  library(dplyr)
  library(tibble)
  library(readr)
  library(here)
})

CRED <- 0.95

MODELS <- tibble::tribble(
  ~file,                  ~label,                                ~re,
  "hier_4_var.rds",       "Agreement model (random intercepts)",  "ri",
  "hier_5_var_rs.rds",    "Agreement model (random slopes)",      "rs"
)

TERMS <- c(social_c = "Social conservatism", economic_c = "Economic conservatism")

summ <- function(d) {
  tibble(
    median = median(d),
    q025 = unname(quantile(d, 0.025)),
    q975 = unname(quantile(d, 0.975)),
    p_gt_0 = mean(d > 0),
    p_lt_0 = mean(d < 0),
    n_draws = length(d)
  )
}

contrast_rows <- list()
marginal_rows <- list()

for (i in seq_len(nrow(MODELS))) {
  m <- readRDS(here("cache", MODELS$file[i]))
  dr <- as.data.frame(posterior::as_draws_df(m))
  need <- paste0("b_disc_", names(TERMS))
  if (!all(need %in% names(dr))) {
    message("missing: ", MODELS$file[i])
    next
  }
  message(MODELS$label[i])

  d_soc <- dr[[need[1]]]
  d_eco <- dr[[need[2]]]
  d_con <- d_soc - d_eco

  contrast_rows[[i]] <- bind_cols(
    tibble(model_file = MODELS$file[i], model_label = MODELS$label[i], re = MODELS$re[i]),
    summ(d_con),
    # the two coefficients behind the contrast, so the writer can state the size of each
    # side without re-reading the model (the contrast alone cannot say which side is larger)
    tibble(b_social = median(d_soc), b_economic = median(d_eco),
           p_social_gt_0 = mean(d_soc > 0), p_economic_gt_0 = mean(d_eco > 0))
  )

  marginal_rows[[i]] <- bind_rows(lapply(names(TERMS), function(tm) {
    v <- dr[[paste0("b_disc_", tm)]]
    bind_cols(
      tibble(model_file = MODELS$file[i], model_label = MODELS$label[i], re = MODELS$re[i],
             term = tm, term_label = unname(TERMS[[tm]])),
      summ(v)
    )
  }))
}

contrast <- bind_rows(contrast_rows) |>
  mutate(reliable = p_gt_0 >= CRED | p_lt_0 >= CRED)
marginals <- bind_rows(marginal_rows)

write_csv(contrast, here("cache", "consensus_social_economic_contrast.csv"))
write_csv(marginals, here("cache", "consensus_social_economic_contrast_marginals.csv"))
saveRDS(
  lapply(seq_len(nrow(MODELS)), function(i) {
    dr <- as.data.frame(posterior::as_draws_df(readRDS(here("cache", MODELS$file[i]))))
    tibble(model_label = MODELS$label[i],
           value = dr$b_disc_social_c - dr$b_disc_economic_c)
  }) |> bind_rows(),
  here("cache", "consensus_social_economic_contrast_draws.rds")
)

message("--- contrast (social minus economic, agreement model) ---")
print(as.data.frame(contrast[, c("model_label", "median", "q025", "q975", "p_gt_0", "p_lt_0",
                                 "reliable")]), digits = 3)
message("--- marginals ---")
print(as.data.frame(marginals[, c("model_label", "term_label", "median", "q025", "q975",
                                  "p_gt_0", "p_lt_0")]), digits = 3)
