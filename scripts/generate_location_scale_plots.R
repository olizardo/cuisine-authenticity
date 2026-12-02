#!/usr/bin/env Rscript
#' @title Regenerate Location-Scale (Consensus/Contestation) Figures
#' @description Rebuilds the five figures used by the archived Quarto report
#'   "consensus analysis/consensus-analysis.qmd" directly from the cached
#'   distributional ACAT fits (cache/hier_4_var.rds, cache/hier_5_var_rs.rds).
#' @details Outputs written to Plots/:
#'   1. cuisine_2d_consensus.png              (baseline location x discrimination, Model 5)
#'   2. cuisine_variance_baseline.png         (cuisine discrimination random intercepts, Model 5)
#'   3. demographic_variance_effects_forest.png (global disc fixed effects, Model 4)
#'   4. rs_variance_ideology.png              (cuisine disc slopes: ideology, Model 5)
#'   5. rs_variance_cultural.png              (cuisine disc slopes: cultural capital, Model 5)
#'   Directional credibility: >= 95% posterior mass on one side of zero.

suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
  library(tibble)
  library(stringr)
  library(ggplot2)
  library(brms)
  library(tidybayes)
  library(ggdist)
  library(ggrepel)
  library(here)
})

plot_dir <- here("Plots")
if (!dir.exists(plot_dir)) dir.create(plot_dir, recursive = TRUE)
pfile <- function(p) file.path(plot_dir, paste0(p, ".png"))

theme_cuisine <- function(base_size = 12) {
  theme_minimal(base_size = base_size) +
    theme(
      plot.title = element_text(face = "bold", size = base_size * 1.15, margin = margin(b = 5)),
      plot.subtitle = element_text(size = base_size * 0.9, color = "gray25", margin = margin(b = 10)),
      plot.caption = element_text(size = base_size * 0.75, color = "gray40", hjust = 0, margin = margin(t = 10)),
      axis.title.x = element_text(face = "bold", size = base_size * 0.95, margin = margin(t = 8)),
      axis.title.y = element_text(face = "bold", size = base_size * 0.95, margin = margin(r = 8)),
      axis.text.y = element_text(face = "bold", size = base_size * 0.9, color = "gray15"),
      axis.text.x = element_text(size = base_size * 0.85),
      panel.grid.minor = element_blank(),
      panel.grid.major.y = element_line(color = "gray92", linewidth = 0.4),
      panel.grid.major.x = element_line(color = "gray92", linewidth = 0.4),
      legend.position = "bottom",
      legend.title = element_text(face = "bold", size = base_size * 0.85),
      legend.text = element_text(size = base_size * 0.8),
      legend.box = "horizontal",
      legend.box.just = "center",
      legend.spacing.x = unit(0.4, "cm"),
      legend.margin = margin(t = 6, b = 2),
      strip.text = element_text(face = "bold", size = base_size * 0.85),
      plot.title.position = "plot"
    )
}

col_pos <- "#0072B2"
col_neg <- "#D55E00"
col_null <- "gray60"

# Credibility labels and colours, used for both slab fill and interval/point colour
cred_labels <- c(
  "Credibly Positive" = "Credibly Positive",
  "Credibly Negative" = "Credibly Negative",
  "Spans Zero"        = "Spans Zero"
)
cred_palette <- c(
  "Credibly Positive" = col_pos,
  "Credibly Negative" = col_neg,
  "Spans Zero"        = col_null
)

cuisine_label <- function(x) {
  x |>
    str_replace_all("_", " ") |>
    str_to_title() |>
    str_replace("Native American", "Native American")
}

predictor_labels <- c(
  educ_c = "Educational Attainment",
  peduc_c = "Parental Education",
  social_c = "Social Conservatism",
  economic_c = "Economic Conservatism",
  arts_c = "Childhood Arts Exposure",
  income_c = "Household Income",
  age_c = "Age"
)

#' Draws of a cuisine-level random effect as a long data frame
re_draws <- function(m, coef) {
  a <- ranef(m, summary = FALSE)$cuisine[, , coef]
  as.data.frame(a) |>
    rowid_to_column(".draw") |>
    pivot_longer(-.draw, names_to = "cuisine", values_to = "value")
}

summarise_posterior <- function(d, group) {
  d |>
    group_by(.data[[group]]) |>
    summarise(
      median = median(value),
      lo = quantile(value, 0.025),
      hi = quantile(value, 0.975),
      p_pos = mean(value > 0),
      .groups = "drop"
    ) |>
    mutate(
      credibility = case_when(
        p_pos >= 0.95 ~ "Credibly Positive",
        p_pos <= 0.05 ~ "Credibly Negative",
        TRUE ~ "Spans Zero"
      ),
      colour = case_when(
        credibility == "Credibly Positive" ~ col_pos,
        credibility == "Credibly Negative" ~ col_neg,
        TRUE ~ col_null
      )
    )
}

cat("Loading cached location-scale fits...\n")
m4 <- readRDS(here("cache", "hier_4_var.rds"))
m5 <- readRDS(here("cache", "hier_5_var_rs.rds"))

## 1. Joint baseline orientation x consensus space -------------------------------
loc <- summarise_posterior(re_draws(m5, "Intercept"), "cuisine") |>
  transmute(cuisine, loc_med = median, loc_lo = lo, loc_hi = hi)
disc_full <- summarise_posterior(re_draws(m5, "disc_Intercept"), "cuisine")
disc <- disc_full |>
  transmute(cuisine, disc_med = median, disc_lo = lo, disc_hi = hi)

joint <- loc |>
  inner_join(disc, by = "cuisine") |>
  mutate(
    cuisine_lab = cuisine_label(cuisine),
    anchor = case_when(
      loc_med < 0 ~ "Elder-anchored",
      TRUE ~ "Chef-anchored"
    )
  ) |>
  arrange(loc_med)

ggplot(joint, aes(x = loc_med, y = disc_med)) +
  geom_hline(yintercept = 0, linetype = "dashed", colour = "gray70") +
  geom_vline(xintercept = 0, linetype = "dashed", colour = "gray70") +
  geom_errorbar(aes(ymin = disc_lo, ymax = disc_hi), width = 0, colour = "gray75") +
  geom_errorbar(aes(xmin = loc_lo, xmax = loc_hi), orientation = "y", width = 0, colour = "gray75") +
  geom_point(aes(colour = anchor), size = 4.8) +
  geom_text_repel(aes(label = cuisine_lab), size = 3.4, colour = "gray15",
                  max.overlaps = 20, seed = 7341) +
  scale_colour_manual(values = c("Elder-anchored" = col_neg, "Chef-anchored" = col_pos)) +
  labs(
    title = "Baseline Authenticity Orientation and Public Consensus by Cuisine",
    subtitle = "Posterior medians and 95% credible intervals, Model 5 (variance + random slopes)",
    x = "Baseline Location (negative = domestic elder anchor)",
    y = "Discrimination (positive = greater consensus)",
    colour = NULL,
    caption = "Points show posterior medians; bars show 95% credible intervals."
  ) +
  theme_cuisine()

ggsave(pfile("cuisine_2d_consensus"), width = 10.0, height = 7.5, dpi = 300, bg = "white")

## Shared half-eye forest: slab fill, interval bars and median point all carry the
## credibility colour, matching the project's Figure 1 conventions.
cred_forest <- function(draws, summ, title, subtitle, xlab, caption, xlim, file,
                        height = 7.5, base_size = 12) {
  lev <- summ |> arrange(median) |> pull(cuisine_lab)
  draws <- draws |>
    left_join(summ |> select(cuisine_lab, credibility), by = "cuisine_lab") |>
    mutate(
      cuisine_lab = factor(cuisine_lab, levels = lev),
      credibility = factor(credibility, levels = names(cred_palette))
    )
  summ <- summ |>
    mutate(
      cuisine_lab = factor(cuisine_lab, levels = lev),
      credibility = factor(credibility, levels = names(cred_palette))
    )

  ggplot(draws, aes(x = value, y = cuisine_lab,
                    fill = credibility, colour = credibility)) +
    geom_vline(xintercept = 0, linetype = "dashed", colour = "gray40", linewidth = 0.75) +
    stat_halfeye(
      point_interval = median_qi,
      .width = c(0.80, 0.95),
      point_size = 3.2,
      interval_size_range = c(0.75, 1.9),
      slab_alpha = 0.15,
      scale = 0.65
    ) +
    scale_fill_manual(values = cred_palette, name = NULL, drop = FALSE) +
    scale_colour_manual(values = cred_palette, name = NULL, drop = FALSE) +
    coord_cartesian(xlim = xlim) +
    labs(title = title, subtitle = subtitle, x = xlab, y = NULL, caption = caption) +
    theme_cuisine(base_size = base_size) +
    guides(fill = guide_legend(nrow = 1), colour = guide_legend(nrow = 1))

  ggsave(pfile(file), width = 9.5, height = height, dpi = 300, bg = "white")
}

## 2. Cuisine discrimination random intercepts ----------------------------------
cred_forest(
  draws = re_draws(m5, "disc_Intercept") |> mutate(cuisine_lab = cuisine_label(cuisine)),
  summ = disc_full |> mutate(cuisine_lab = cuisine_label(cuisine)),
  title = "Baseline Consensus by Cuisine",
  subtitle = "Cuisine random intercepts on the discrimination dimension, Model 5",
  xlab = "Cuisine random intercept shift (positive = greater consensus)",
  caption = "Half-eye density slabs, posterior medians, and 80%/95% credible intervals.\nBlue = credibly positive; vermillion = credibly negative; grey = 95% interval spans zero.",
  xlim = c(-1.5, 1.0),
  file = "cuisine_variance_baseline"
)

## 3. Global demographic effects on consensus -----------------------------------
disc_fe <- m4 |>
  spread_draws(b_disc_educ_c, b_disc_peduc_c, b_disc_social_c, b_disc_economic_c, b_disc_arts_c) |>
  select(-.chain, -.iteration) |>
  pivot_longer(-.draw, names_to = "term", values_to = "value") |>
  mutate(term = str_remove(term, "^b_disc_")) |>
  summarise_posterior("term") |>
  mutate(
    term_lab = predictor_labels[term],
    term_lab = reorder(term_lab, median)
  )

ggplot(disc_fe, aes(x = median, y = term_lab)) +
  geom_vline(xintercept = 0, linetype = "dashed", colour = "gray70") +
  geom_point(aes(colour = colour), size = 4.8) +
  geom_errorbar(aes(xmin = lo, xmax = hi, colour = colour), orientation = "y", width = 0, linewidth = 0.9) +
  scale_colour_identity() +
  labs(
    title = "Global Predictors of Evaluation Consensus",
    subtitle = "Fixed effects on the discrimination parameter, Model 4 (variance strict)",
    x = "Effect on discrimination (positive = greater consensus)",
    y = NULL,
    caption = "Blue = credibly positive, vermillion = credibly negative, grey = 95% interval spans zero."
  ) +
  theme_cuisine()

ggsave(pfile("demographic_variance_effects_forest"), width = 10.0, height = 5.5, dpi = 300, bg = "white")

## 4-5. Cuisine-specific consensus slopes ---------------------------------------
#' Net cuisine slope = population-level disc coefficient + cuisine deviation.
#' Random slopes are deviations from the global effect, so the reported
#' cuisine-specific quantity must add back the fixed component.
net_slope_draws <- function(m, term) {
  d <- as.data.frame(m)
  fixed <- d[[paste0("b_disc_", term)]]
  cuisines <- rownames(ranef(m)$cuisine)
  bind_rows(lapply(cuisines, function(cu) {
    re <- d[[paste0("r_cuisine__disc[", cu, ",", term, "]")]]
    tibble(cuisine = cu, value = fixed + re) |>
      mutate(term = term)
  }))
}

rs_disc <- bind_rows(
  net_slope_draws(m5, "social_c"),
  net_slope_draws(m5, "economic_c"),
  net_slope_draws(m5, "educ_c"),
  net_slope_draws(m5, "peduc_c"),
  net_slope_draws(m5, "arts_c")
)

rs_sum <- rs_disc |>
  group_by(term, cuisine) |>
  summarise(
    median = median(value),
    lo = quantile(value, 0.025),
    hi = quantile(value, 0.975),
    p_pos = mean(value > 0),
    .groups = "drop"
  ) |>
  mutate(
    credibility = case_when(
      p_pos >= 0.95 ~ "Credibly Positive",
      p_pos <= 0.05 ~ "Credibly Negative",
      TRUE ~ "Spans Zero"
    ),
    colour = case_when(
      credibility == "Credibly Positive" ~ col_pos,
      credibility == "Credibly Negative" ~ col_neg,
      TRUE ~ col_null
    ),
    cuisine_lab = cuisine_label(cuisine)
  )

rs_plot <- function(terms, title, subtitle, file, xlim) {
  d <- rs_sum |>
    filter(term %in% terms) |>
    mutate(
      predictor_label = predictor_labels[term],
      predictor_label = factor(predictor_label, levels = unname(predictor_labels[terms])),
      cuisine_lab = reorder(cuisine_lab, median)
    )

  ggplot(d, aes(x = median, y = cuisine_lab)) +
    geom_vline(xintercept = 0, linetype = "dashed", colour = "gray70") +
    geom_point(aes(colour = colour), size = 3.2) +
    geom_errorbar(aes(xmin = lo, xmax = hi, colour = colour), orientation = "y", width = 0, linewidth = 0.7) +
    facet_grid(predictor_label ~ ., scales = "free_y", space = "free_y") +
    scale_colour_identity() +
    scale_x_continuous(limits = xlim) +
    labs(
      title = title,
      subtitle = subtitle,
      x = "Effect on discrimination (positive = greater consensus)",
      y = NULL,
      caption = "Blue = credibly positive, vermillion = credibly negative, grey = 95% interval spans zero."
    ) +
    theme_cuisine(base_size = 11)

  ggsave(pfile(file), width = 9.5, height = 8.0, dpi = 300, bg = "white")
}

rs_plot(
  c("social_c", "economic_c"),
  "Cuisine-Specific Ideological Effects on Consensus",
  "Discrimination random slopes by cuisine, Model 5",
  "rs_variance_ideology",
  c(-0.75, 0.45)
)

rs_plot(
  c("educ_c", "peduc_c", "arts_c"),
  "Cuisine-Specific Cultural Capital Effects on Consensus",
  "Discrimination random slopes by cuisine, Model 5",
  "rs_variance_cultural",
  c(-0.55, 0.45)
)

## 6. Three-model WAIC comparison (location-scale stream only) ------------------
m1 <- readRDS(here("cache", "hier_1_baseline.rds"))

waic_tab <- lapply(
  list(
    list(m = m1, label = "Model 1\nLocation Only (Strict)"),
    list(m = m4, label = "Model 4\nVariance (Strict)"),
    list(m = m5, label = "Model 5\nVariance + Random Slopes")
  ),
  function(z) {
    w <- z$m$criteria$waic$estimates
    tibble(label = z$label, waic = w["waic", 1], se = w["waic", 2])
  }
) |>
  bind_rows() |>
  mutate(
    delta = waic - waic[label == "Model 1\nLocation Only (Strict)"],
    label = factor(label, levels = rev(label))
  )

ggplot(waic_tab, aes(y = label, x = delta)) +
  geom_vline(xintercept = 0, linetype = "dashed", colour = "gray70") +
  geom_segment(aes(x = 0, xend = delta, yend = label, colour = delta < 0), linewidth = 1) +
  geom_point(aes(colour = delta < 0), size = 5) +
  geom_text(aes(label = ifelse(delta == 0, "Reference",
                               sprintf("Delta WAIC = %s", format(round(delta, 1), big.mark = ",")))),
            hjust = 1.25, size = 3.4, colour = "gray15") +
  scale_colour_manual(values = c(`TRUE` = col_pos, `FALSE` = col_null), guide = "none") +
  scale_x_continuous(limits = c(min(waic_tab$delta) * 1.35, 200)) +
  labs(
    title = "Predictive Fit Improvement over the Location-Only Baseline",
    subtitle = "Pseudo-Bayesian model comparison on WAIC (negative = better fit)",
    x = "Delta WAIC relative to Model 1",
    y = NULL,
    caption = sprintf(
      "WAIC: Model 1 = %s (SE %s); Model 4 = %s (SE %s);\nModel 5 = %s (SE %s). Negative Delta WAIC indicates a predictive gain.",
      format(round(waic_tab$waic[waic_tab$label == "Model 1\nLocation Only (Strict)"], 2), big.mark = ","),
      round(waic_tab$se[waic_tab$label == "Model 1\nLocation Only (Strict)"], 2),
      format(round(waic_tab$waic[waic_tab$label == "Model 4\nVariance (Strict)"], 2), big.mark = ","),
      round(waic_tab$se[waic_tab$label == "Model 4\nVariance (Strict)"], 2),
      format(round(waic_tab$waic[waic_tab$label == "Model 5\nVariance + Random Slopes"], 2), big.mark = ","),
      round(waic_tab$se[waic_tab$label == "Model 5\nVariance + Random Slopes"], 2)
    )
  ) +
  theme_cuisine()

ggsave(pfile("location_scale_waic_comparison"), width = 9.5, height = 5.5, dpi = 300, bg = "white")

## 7. Model 5 baseline cuisine hierarchy (location intercepts) -------------------
cred_forest(
  draws = re_draws(m5, "Intercept") |> mutate(cuisine_lab = cuisine_label(cuisine)),
  summ = summarise_posterior(re_draws(m5, "Intercept"), "cuisine") |>
    mutate(cuisine_lab = cuisine_label(cuisine)),
  title = "Baseline Cuisine Authenticity Hierarchy",
  subtitle = "Cuisine random intercepts on the location dimension, Model 5",
  xlab = "Cuisine random intercept shift (positive = pro-chef)",
  caption = "Half-eye density slabs, posterior medians, and 80%/95% credible intervals.\nBlue = credibly positive; vermillion = credibly negative; grey = 95% interval spans zero.",
  xlim = c(-3.4, 4.4),
  file = "location_scale_cuisine_forest"
)

cat("Location-scale figures written to", plot_dir, "\n")