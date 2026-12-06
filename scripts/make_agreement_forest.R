#!/usr/bin/env Rscript
#' @title Figure 8: Global predictors of agreement (half-eye forest)
#' @description Draws the discrimination (agreement) fixed effects of Model 4 as a
#'   half-eye forest, replacing the removed Table 3. Source: cache/hier_4_var.rds
#'   (the random-intercept agreement model, Model 4). The values are the same ones
#'   cache/location_scale_consensus_summary.csv records under
#'   component == "global_consensus", which Table 3 and the R6 prose both read;
#'   this script reads the fit directly so the figure cannot drift from the cache.
#' @details Conventions follow the project's other forests: half-eye slabs at
#'   80% and 95%, one centred legend row, credibility mapped to fill and colour
#'   (blue #0072B2 positive, vermillion #D55E00 negative, grey spans zero),
#'   predictors ordered most negative at the bottom.
#' @output Plots/agreement_fixed_effects_forest.png
#' @caption (carried as a manuscript paragraph, not in the image)
#'   "Global predictors of agreement. Posterior medians and 80% and 95% intervals from
#'   Model 4 (random intercepts); positive values indicate greater agreement about a
#'   cuisine. Blue = credibly positive; vermillion = credibly negative; grey = 95%
#'   interval spans zero."
#' @usage Rscript --no-save --no-restore scripts/make_agreement_forest.R

suppressPackageStartupMessages({
  library(brms)
  library(dplyr)
  library(ggplot2)
  library(ggdist)
  library(here)
  library(posterior)
  library(stringr)
  library(tibble)
  library(tidyr)
  library(tidybayes)
})

plot_dir <- here("Plots")
if (!dir.exists(plot_dir)) dir.create(plot_dir, recursive = TRUE)

col_pos  <- "#0072B2"
col_neg  <- "#D55E00"
col_null <- "gray60"

cred_palette <- c(
  "Credibly positive" = col_pos,
  "Credibly negative" = col_neg,
  "Spans zero"        = col_null
)

label_map <- c(
  social_c   = "Social conservatism",
  economic_c = "Economic conservatism",
  educ_c     = "Educational attainment",
  peduc_c    = "Parental education",
  arts_c     = "Childhood arts engagement"
)

m4 <- readRDS(here("cache", "hier_4_var.rds"))
terms <- paste0("b_disc_", names(label_map))
stopifnot(all(terms %in% variables(m4)))

draws <- m4 |>
  gather_draws(!!!rlang::syms(terms), ndraws = 4000) |>
  ungroup() |>
  transmute(
    term = str_remove(.variable, "^b_disc_"),
    value = .value
  )

# Credibility is a property of the predictor, so shade the slab by its level, and use
# the project's palette (blue positive, vermillion negative, grey spans zero).
summ <- draws |>
  group_by(term) |>
  median_qi(.width = c(0.80, 0.95)) |>
  mutate(
    # Credibility on the 95% interval, the project's standard
    credibility = case_when(
      .width == 0.95 & .lower > 0 ~ "Credibly positive",
      .width == 0.95 & .upper < 0 ~ "Credibly negative",
      .width == 0.95                   ~ "Spans zero",
      TRUE                             ~ NA_character_
    )
  ) |>
  filter(.width == 0.95, !is.na(credibility)) |>
  ungroup() |>
  mutate(
    lab = factor(label_map[term],
                 levels = label_map[term][order(value)]),
    # Percentage change in the spread of a rating, the quantity the prose reports
    spread_pct = 100 * (exp(value) - 1)
  )

level_colours <- setNames(
  unname(cred_palette[c("Credibly positive", "Credibly negative", "Spans zero")
                      [match(summ$credibility, names(cred_palette))]]),
  summ$lab
)
level_colours <- level_colours[levels(summ$lab)]

p <- (
  ggplot(draws |> mutate(lab = factor(label_map[term], levels = levels(summ$lab))),
         aes(x = value, y = lab, fill = lab, colour = lab))
  + geom_vline(xintercept = 0, linetype = "dashed", colour = "gray40", linewidth = 0.75)
  + stat_halfeye(
      .width = c(0.80, 0.95),
      interval_size_range = c(0.75, 1.9),
      slab_alpha = 0.30,
      scale = 0.75,
      point_size = 2.6,
      stroke = 0.9
    )
  + scale_fill_manual(values = level_colours, guide = "none")
  + scale_colour_manual(values = level_colours, guide = "none")
  + scale_x_continuous(breaks = seq(-0.4, 0.4, by = 0.2))
  + coord_cartesian(xlim = c(-0.42, 0.28))
  + labs(
    x = "Effect on agreement (discrimination parameter)",
    y = NULL,
    caption = NULL
  )
  + theme_minimal(base_size = 12)
  + theme(
    panel.grid.minor  = element_blank(),
    panel.grid.major.y = element_blank(),
    panel.grid.major.x = element_line(colour = "gray90", linewidth = 0.4),
    axis.text.y       = element_text(face = "bold", size = 10.5),
    axis.title.x      = element_text(face = "bold", size = 10.5, margin = margin(t = 8)),
    legend.position   = "none"
  )
)

ggsave(file.path(plot_dir, "agreement_fixed_effects_forest.png"),
       p, width = 7.0, height = 3.4, dpi = 300, bg = "white")

# Print the cache-equivalent values so a regeneration can be checked against
# cache/location_scale_consensus_summary.csv (component == "global_consensus").
summ |>
  transmute(term, median = round(value, 3), q025 = round(.lower, 3),
            q975 = round(.upper, 3), credibility, spread_pct = round(spread_pct, 1)) |>
  arrange(median) |>
  print(n = 10)
