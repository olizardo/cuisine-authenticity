#!/usr/bin/env Rscript
#' @title Generate Visualizations for Cuisine Authenticity Consensus Project
#' @description Extracts posterior distributions from fitted hierarchical location-scale Bayesian models
#'   (brms ACAT models with discrimination submodel) and generates publication-grade visualizations.
#' @details Evaluates directional credibility based on >= 95% posterior probability mass on either side of zero.
#'   Generates:
#'   1. Plots/model_fit_comparison.png (WAIC Model Fit Comparison)
#'   2. Plots/cuisine_random_effects.png (Baseline Cuisine Location Intercepts)
#'   3. Plots/cuisine_variance_baseline.png (Baseline Cuisine Discrimination Random Effects)
#'   4. Plots/cuisine_2d_consensus.png (2D Location vs. Consensus Space)
#'   5. Plots/demographic_variance_effects_forest.png (Global Demographic Effects on Discrimination/Consensus)
#'   6. Plots/rs_variance_ideology.png (Cuisine-Specific Slopes on Consensus for Political Ideology)
#'   7. Plots/rs_variance_cultural.png (Cuisine-Specific Slopes on Consensus for Cultural Capital)
#' @author Cuisine Authenticity Consensus Project

suppressPackageStartupMessages({
  library(tidyverse)
  library(brms)
  library(tidybayes)
  library(ggdist)
  library(ggrepel)
  library(here)
})

cat("========================================================================\n")
cat("Generating Visualizations: Cuisine Authenticity Consensus & Contestation\n")
cat("========================================================================\n")

plot_dir <- here("Plots")
if (!dir.exists(plot_dir)) dir.create(plot_dir, recursive = TRUE)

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
      plot.margin = margin(t = 12, r = 16, b = 12, l = 12)
    )
}

color_credibility <- c(
  "Credibly Pro Chef (≥ 95% Mass)"            = "#0072B2",
  "Credibly Domestic Elder (≥ 95% Mass)"      = "#D55E00",
  "Credibly Positive (≥ 95% Mass)"            = "#0072B2",
  "Credibly Negative (≥ 95% Mass)"            = "#D55E00",
  "Credibly Increases Consensus (≥ 95% Mass)" = "#0072B2",
  "Credibly Decreases Consensus (≥ 95% Mass)" = "#D55E00",
  "Spans Zero (< 95% Mass)"                   = "gray60",
  "Not Credible (< 95% Mass)"                 = "gray60"
)

cuisines_list <- c("japanese", "french", "italian", "mexican", "moroccan", 
                   "korean", "peruvian", "native_american", "swedish", 
                   "pakistani", "ethiopian", "vietnamese", "nigerian", 
                   "jamaican", "lebanese")

cuisine_labels <- c(
  "japanese" = "Japanese", "french" = "French", "italian" = "Italian",
  "mexican" = "Mexican", "moroccan" = "Moroccan", "korean" = "Korean",
  "peruvian" = "Peruvian", "native_american" = "Native American",
  "swedish" = "Swedish", "pakistani" = "Pakistani", "ethiopian" = "Ethiopian",
  "vietnamese" = "Vietnamese", "nigerian" = "Nigerian", "jamaican" = "Jamaican",
  "lebanese" = "Lebanese"
)

cat("Loading cached models...\n")
m1 <- readRDS(here("cache", "hier_1_baseline.rds"))
m4 <- readRDS(here("cache", "hier_4_var.rds"))
m5 <- readRDS(here("cache", "hier_5_var_rs.rds"))

draws_m5 <- as_draws_df(m5)

# -------------------------------------------------------------
# 1. Model Fit Comparison Plot (WAIC)
# -------------------------------------------------------------
cat("Generating Figure 1: Model Fit Comparison...\n")
waic_df <- data.frame(
  Model = c("Baseline Strict", "Variance Strict", "Variance + Random Slopes"),
  WAIC = c(55310.59, 53653.40, 53432.63),
  SE = c(241.69, 249.42, 249.41),
  Type = c("Location Only", "Location-Scale", "Location-Scale")
)
waic_df$Delta_WAIC <- waic_df$WAIC - waic_df$WAIC[waic_df$Model == "Baseline Strict"]
waic_df$Model <- factor(waic_df$Model, levels = waic_df$Model[order(waic_df$WAIC, decreasing = TRUE)])

p_waic <- ggplot(waic_df, aes(x = WAIC, y = Model, fill = Type)) +
  geom_col(width = 0.65, alpha = 0.85) +
  geom_errorbar(aes(xmin = WAIC - SE, xmax = WAIC + SE), width = 0.25, linewidth = 0.6, color = "gray20") +
  geom_text(aes(label = sprintf("WAIC = %.1f (Δ = %+.1f)", WAIC, Delta_WAIC)), 
            hjust = 1.05, size = 3.5, fontface = "bold", color = "white") +
  scale_fill_manual(values = c("Location Only" = "#56B4E9", "Location-Scale" = "#0072B2")) +
  scale_x_continuous(expand = expansion(mult = c(0.02, 0.05))) +
  labs(
    title = "Model Fit Comparison: Evaluating Dispersion and Random Slopes",
    subtitle = "Watanabe-Akaike Information Criterion (WAIC ± SE) for Adjacent Category Models",
    x = "Watanabe-Akaike Information Criterion (WAIC; lower is better)",
    y = NULL,
    fill = "Model Architecture",
    caption = "Delta WAIC computed relative to Baseline Strict. Error bars show +/- 1 SE of WAIC estimate."
  ) +
  theme_cuisine(base_size = 12) +
  theme(legend.position = "right")

ggsave(file.path(plot_dir, "model_fit_comparison.png"), p_waic, width = 10, height = 4.5, dpi = 300, bg = "white")
cat("Saved model_fit_comparison.png\n")

# -------------------------------------------------------------
# 2. Baseline Cuisine Location Intercepts
# -------------------------------------------------------------
cat("Generating Figure 2: Cuisine Location Intercepts...\n")
re_draws <- map_dfr(cuisines_list, function(c_name) {
  tibble(
    cuisine = cuisine_labels[c_name],
    loc = draws_m5[[paste0("r_cuisine[", c_name, ",Intercept]")]],
    disc = draws_m5[[paste0("r_cuisine__disc[", c_name, ",Intercept]")]]
  )
})

re_summary <- re_draws |>
  group_by(cuisine) |>
  summarize(
    loc_med = median(loc),
    loc_low = quantile(loc, 0.025),
    loc_high = quantile(loc, 0.975),
    p_loc_pos = mean(loc > 0),
    p_loc_neg = mean(loc < 0),
    disc_med = median(disc),
    disc_low = quantile(disc, 0.025),
    disc_high = quantile(disc, 0.975),
    p_disc_pos = mean(disc > 0),
    p_disc_neg = mean(disc < 0),
    .groups = "drop"
  ) |>
  mutate(
    loc_cred = case_when(
      p_loc_pos >= 0.95 ~ "Credibly Pro Chef (≥ 95% Mass)",
      p_loc_neg >= 0.95 ~ "Credibly Domestic Elder (≥ 95% Mass)",
      TRUE ~ "Spans Zero (< 95% Mass)"
    ),
    disc_cred = case_when(
      p_disc_pos >= 0.95 ~ "Credibly Increases Consensus (≥ 95% Mass)",
      p_disc_neg >= 0.95 ~ "Credibly Decreases Consensus (≥ 95% Mass)",
      TRUE ~ "Spans Zero (< 95% Mass)"
    ),
    loc_label = sprintf("%+.2f [%+.2f, %+.2f] (P=%d%%)", loc_med, loc_low, loc_high, 
                        round(pmax(p_loc_pos, p_loc_neg) * 100)),
    disc_label = sprintf("%+.2f [%+.2f, %+.2f] (P=%d%%)", disc_med, disc_low, disc_high, 
                         round(pmax(p_disc_pos, p_disc_neg) * 100))
  )

cuisine_order <- re_summary |> arrange(loc_med) |> pull(cuisine)
re_draws$cuisine <- factor(re_draws$cuisine, levels = cuisine_order)
re_summary$cuisine <- factor(re_summary$cuisine, levels = cuisine_order)

p_re <- ggplot(re_draws, aes(x = loc, y = cuisine, fill = cuisine)) +
  geom_vline(xintercept = 0, linetype = "dashed", color = "gray40", linewidth = 0.5) +
  stat_halfeye(
    data = re_draws |> left_join(re_summary |> select(cuisine, loc_cred), by = "cuisine"),
    aes(fill = loc_cred),
    point_interval = median_qi,
    .width = c(0.80, 0.95),
    point_size = 2.8,
    interval_size = 1.0,
    slab_alpha = 0.35,
    scale = 0.65
  ) +
  geom_text(
    data = re_summary,
    aes(x = 4.2, y = cuisine, label = loc_label, color = loc_cred),
    hjust = 0,
    size = 3.0,
    fontface = "bold",
    inherit.aes = FALSE
  ) +
  scale_fill_manual(values = color_credibility, name = "Credibility Status") +
  scale_color_manual(values = color_credibility, guide = "none") +
  scale_x_continuous(
    limits = c(-3.5, 6.0),
    breaks = seq(-3.0, 4.0, by = 1.0),
    labels = function(x) sprintf("%+.1f", x)
  ) +
  labs(
    title = "Baseline Cuisine Authenticity Orientation",
    subtitle = "Posterior distributions of cuisine random intercepts (u_0j) from Model 5 (Location-Scale)",
    x = "Posterior Intercept (u_0j) [Negative = Domestic Elder | Positive = Professional Chef]",
    y = "Cuisine Category",
    caption = "Directional credibility standard: ≥ 95% posterior probability mass on either side of zero.\nThick inner bar = 80% CrI; thin outer bar = 95% CrI; point = posterior median."
  ) +
  theme_cuisine(base_size = 11)

ggsave(file.path(plot_dir, "cuisine_random_effects.png"), p_re, width = 11.0, height = 7.0, dpi = 300, bg = "white")
cat("Saved cuisine_random_effects.png\n")

# -------------------------------------------------------------
# 3. 2D Consensus vs. Orientation Joint Space
# -------------------------------------------------------------
cat("Generating Figure 3: 2D Consensus vs. Orientation Space...\n")
quad_colors <- c(
  "Elder Consensus (High Agreement)" = "#009E73",
  "Elder Contested (High Disagreement)" = "#E69F00",
  "Chef Contested (High Disagreement)" = "#D55E00",
  "Chef Consensus (High Agreement)" = "#0072B2"
)

summary_2d <- re_summary |>
  mutate(
    quadrant = case_when(
      loc_med < 0 & disc_med > 0 ~ "Elder Consensus (High Agreement)",
      loc_med < 0 & disc_med <= 0 ~ "Elder Contested (High Disagreement)",
      loc_med >= 0 & disc_med <= 0 ~ "Chef Contested (High Disagreement)",
      TRUE ~ "Chef Consensus (High Agreement)"
    )
  )

p_2d <- ggplot(summary_2d, aes(x = loc_med, y = disc_med, color = quadrant)) +
  geom_vline(xintercept = 0, linetype = "dashed", color = "gray50", linewidth = 0.5) +
  geom_hline(yintercept = 0, linetype = "dashed", color = "gray50", linewidth = 0.5) +
  geom_errorbar(aes(ymin = disc_low, ymax = disc_high), width = 0.04, alpha = 0.5, linewidth = 0.6) +
  geom_errorbarh(aes(xmin = loc_low, xmax = loc_high), height = 0.03, alpha = 0.5, linewidth = 0.6) +
  geom_point(size = 3.5) +
  geom_label_repel(
    aes(label = cuisine),
    fontface = "bold",
    size = 3.3,
    box.padding = 0.4,
    point.padding = 0.3,
    max.overlaps = 20,
    seed = 42,
    show.legend = FALSE
  ) +
  annotate("text", x = -2.2, y = 0.75, label = "Quadrant I: Elder Consensus\n(Strong Agreement on Domestic Origin)", 
           fontface = "bold.italic", size = 3.2, color = "#009E73", hjust = 0) +
  annotate("text", x = -2.2, y = -1.35, label = "Quadrant III: Elder Contested\n(Domestic Lean, Wide Disagreement)", 
           fontface = "bold.italic", size = 3.2, color = "#E69F00", hjust = 0) +
  annotate("text", x = 2.0, y = -1.35, label = "Quadrant IV: Chef Contested\n(High-End Restaurant Lean, Disagreement)", 
           fontface = "bold.italic", size = 3.2, color = "#D55E00", hjust = 0.5) +
  scale_color_manual(values = quad_colors, name = "Culinary Regime") +
  coord_cartesian(xlim = c(-3.3, 4.4), ylim = c(-1.6, 1.05)) +
  labs(
    title = "Two-Dimensional Space of Cuisine Authenticity and Consensus",
    subtitle = "Bivariate posterior medians and 95% CrI for Location (u_0j) vs. Discrimination (u_0j,disc) from Model 5",
    x = "Baseline Location: Domestic Elder Authenticity <---> Professional Chef Mastery",
    y = "Baseline Discrimination: High Disagreement/Contestation <---> Strong Public Consensus",
    caption = "Error bars indicate 95% Bayesian Credible Intervals in both dimensions. Fitted with brms (location-scale acat logit)."
  ) +
  theme_cuisine(base_size = 12) +
  theme(legend.position = "bottom")

ggsave(file.path(plot_dir, "cuisine_2d_consensus.png"), p_2d, width = 11.5, height = 7.5, dpi = 300, bg = "white")
cat("Saved cuisine_2d_consensus.png\n")

# -------------------------------------------------------------
# 4. Global Demographic Effects on Discrimination / Consensus
# -------------------------------------------------------------
cat("Generating Figure 4: Demographic Variance Effects Forest Plot...\n")
draws_disc <- tibble(
  draw = seq_len(nrow(draws_m5)),
  `Social Conservatism` = draws_m5$b_disc_social_c,
  `Economic Conservatism` = draws_m5$b_disc_economic_c,
  `Educational Attainment` = draws_m5$b_disc_educ_c,
  `Parental Education` = draws_m5$b_disc_peduc_c,
  `Childhood Arts Socialization` = draws_m5$b_disc_arts_c
) |>
  pivot_longer(cols = -draw, names_to = "predictor", values_to = "value") |>
  group_by(predictor) |>
  mutate(
    median_val = median(value),
    q025 = quantile(value, 0.025),
    q975 = quantile(value, 0.975),
    p_pos = mean(value > 0),
    p_neg = mean(value < 0),
    credibility = case_when(
      p_pos >= 0.95 ~ "Credibly Increases Consensus (≥ 95% Mass)",
      p_neg >= 0.95 ~ "Credibly Decreases Consensus (≥ 95% Mass)",
      TRUE ~ "Spans Zero (< 95% Mass)"
    ),
    label = sprintf("%+.2f [%+.2f, %+.2f] (P=%d%%)", median_val, q025, q975, 
                    round(pmax(p_pos, p_neg) * 100))
  ) |>
  ungroup()

pred_order_disc <- c(
  "Social Conservatism", "Educational Attainment", "Childhood Arts Socialization",
  "Parental Education", "Economic Conservatism"
)
draws_disc$predictor <- factor(draws_disc$predictor, levels = rev(pred_order_disc))
disc_labels <- draws_disc |> distinct(predictor, label, credibility)

p_disc <- ggplot(draws_disc, aes(x = value, y = predictor, fill = credibility)) +
  geom_vline(xintercept = 0, linetype = "dashed", color = "gray40", linewidth = 0.5) +
  stat_halfeye(
    point_interval = median_qi,
    .width = c(0.80, 0.95),
    point_size = 3.5,
    interval_size = 1.2,
    slab_alpha = 0.35,
    scale = 0.65
  ) +
  geom_text(
    data = disc_labels,
    aes(x = 0.35, y = predictor, label = label, color = credibility),
    hjust = 0,
    size = 3.3,
    fontface = "bold",
    inherit.aes = FALSE
  ) +
  scale_fill_manual(values = color_credibility, name = "Credibility Status") +
  scale_color_manual(values = color_credibility, guide = "none") +
  scale_x_continuous(
    limits = c(-0.55, 0.70),
    breaks = seq(-0.5, 0.5, by = 0.2),
    labels = function(x) sprintf("%+.1f", x)
  ) +
  labs(
    title = "Demographic and Ideological Predictors of Authenticity Consensus",
    subtitle = "Posterior parameter distributions for discrimination submodel (gamma) from Model 5 (Location-Scale)",
    x = "Posterior Discrimination Coefficient (γ) [Positive = Higher Consensus/Agreement | Negative = Higher Contestation]",
    y = "Predictor Variable",
    caption = "Directional credibility standard: ≥ 95% posterior probability mass on either side of zero.\nHigher discrimination values denote reduced residual variance (greater public agreement)."
  ) +
  theme_cuisine(base_size = 12)

ggsave(file.path(plot_dir, "demographic_variance_effects_forest.png"), p_disc, width = 11.5, height = 5.5, dpi = 300, bg = "white")
cat("Saved demographic_variance_effects_forest.png\n")

# -------------------------------------------------------------
# 5. Cuisine-Specific Slopes on Consensus (Ideology)
# -------------------------------------------------------------
cat("Generating Figure 5: Cuisine Variance Slopes (Ideology)...\n")
all_ideo_disc <- map_dfr(c("social_c", "economic_c"), function(v) {
  v_name <- if (v == "social_c") "Social Conservatism" else "Economic Conservatism"
  map_dfr(cuisines_list, function(c_name) {
    glob_param <- paste0("b_disc_", v)
    re_param <- paste0("r_cuisine__disc[", c_name, ",", v, "]")
    tot_slope <- draws_m5[[glob_param]] + draws_m5[[re_param]]
    tibble(
      predictor = v_name,
      cuisine = cuisine_labels[c_name],
      value = tot_slope
    )
  })
}) |>
  group_by(predictor, cuisine) |>
  mutate(
    median_val = median(value),
    q025 = quantile(value, 0.025),
    q975 = quantile(value, 0.975),
    p_pos = mean(value > 0),
    p_neg = mean(value < 0),
    credibility = case_when(
      p_pos >= 0.95 ~ "Credibly Increases Consensus (≥ 95% Mass)",
      p_neg >= 0.95 ~ "Credibly Decreases Consensus (≥ 95% Mass)",
      TRUE ~ "Spans Zero (< 95% Mass)"
    ),
    label = sprintf("%+.2f [%+.2f, %+.2f] (P=%d%%)", median_val, q025, q975, 
                    round(pmax(p_pos, p_neg) * 100))
  ) |>
  ungroup()

order_disc_ideo <- all_ideo_disc |>
  filter(predictor == "Social Conservatism") |>
  distinct(cuisine, median_val) |>
  arrange(median_val) |>
  pull(cuisine)

all_ideo_disc$cuisine <- factor(all_ideo_disc$cuisine, levels = order_disc_ideo)
labels_ideo_disc <- all_ideo_disc |> distinct(predictor, cuisine, label, credibility)

p_rs_var_ideo <- ggplot(all_ideo_disc, aes(x = value, y = cuisine, fill = credibility)) +
  facet_wrap(~predictor, scales = "free_x") +
  geom_vline(xintercept = 0, linetype = "dashed", color = "gray40", linewidth = 0.5) +
  stat_halfeye(
    point_interval = median_qi,
    .width = c(0.80, 0.95),
    point_size = 2.6,
    interval_size = 0.9,
    slab_alpha = 0.35,
    scale = 0.65
  ) +
  geom_text(
    data = labels_ideo_disc,
    aes(x = ifelse(predictor == "Social Conservatism", 0.02, 0.30), y = cuisine, label = label, color = credibility),
    hjust = 0,
    size = 2.6,
    fontface = "bold",
    inherit.aes = FALSE
  ) +
  scale_fill_manual(values = color_credibility, name = "Credibility Status") +
  scale_color_manual(values = color_credibility, guide = "none") +
  scale_x_continuous(
    labels = function(x) sprintf("%+.1f", x)
  ) +
  labs(
    title = "Cuisine-Specific Ideological Effects on Authenticity Consensus",
    subtitle = "Posterior total slopes (Global γ + Cuisine u_disc) for Political Ideology on Discrimination Parameter (Model 5)",
    x = "Posterior Discrimination Slope [Positive = Enhances Consensus | Negative = Increases Contestation]",
    y = "Cuisine Category",
    caption = "Directional credibility standard: ≥ 95% posterior probability mass on either side of zero.\nFitted via Location-Scale Bayesian Adjacent Category Ordinal Regression."
  ) +
  theme_cuisine(base_size = 11) +
  theme(strip.text = element_text(face = "bold", size = 11, color = "gray15"))

ggsave(file.path(plot_dir, "rs_variance_ideology.png"), p_rs_var_ideo, width = 11.5, height = 7.5, dpi = 300, bg = "white")
cat("Saved rs_variance_ideology.png\n")

# -------------------------------------------------------------
# 6. Cuisine-Specific Slopes on Consensus (Cultural Capital)
# -------------------------------------------------------------
cat("Generating Figure 6: Cuisine Variance Slopes (Cultural Capital)...\n")
all_cult_disc <- map_dfr(c("educ_c", "peduc_c", "arts_c"), function(v) {
  v_name <- case_when(
    v == "educ_c" ~ "Educational Attainment",
    v == "peduc_c" ~ "Parental Education",
    v == "arts_c" ~ "Childhood Arts Socialization"
  )
  map_dfr(cuisines_list, function(c_name) {
    glob_param <- paste0("b_disc_", v)
    re_param <- paste0("r_cuisine__disc[", c_name, ",", v, "]")
    tot_slope <- draws_m5[[glob_param]] + draws_m5[[re_param]]
    tibble(
      predictor = v_name,
      cuisine = cuisine_labels[c_name],
      value = tot_slope
    )
  })
}) |>
  group_by(predictor, cuisine) |>
  mutate(
    median_val = median(value),
    q025 = quantile(value, 0.025),
    q975 = quantile(value, 0.975),
    p_pos = mean(value > 0),
    p_neg = mean(value < 0),
    credibility = case_when(
      p_pos >= 0.95 ~ "Credibly Increases Consensus (≥ 95% Mass)",
      p_neg >= 0.95 ~ "Credibly Decreases Consensus (≥ 95% Mass)",
      TRUE ~ "Spans Zero (< 95% Mass)"
    ),
    label = sprintf("%+.2f [%+.2f, %+.2f] (P=%d%%)", median_val, q025, q975, 
                    round(pmax(p_pos, p_neg) * 100))
  ) |>
  ungroup()

all_cult_disc$predictor <- factor(all_cult_disc$predictor, 
                                  levels = c("Educational Attainment", "Parental Education", "Childhood Arts Socialization"))
all_cult_disc$cuisine <- factor(all_cult_disc$cuisine, levels = order_disc_ideo)
labels_cult_disc <- all_cult_disc |> distinct(predictor, cuisine, label, credibility)

p_rs_var_cult <- ggplot(all_cult_disc, aes(x = value, y = cuisine, fill = credibility)) +
  facet_wrap(~predictor, scales = "free_x", ncol = 3) +
  geom_vline(xintercept = 0, linetype = "dashed", color = "gray40", linewidth = 0.5) +
  stat_halfeye(
    point_interval = median_qi,
    .width = c(0.80, 0.95),
    point_size = 2.4,
    interval_size = 0.8,
    slab_alpha = 0.35,
    scale = 0.65
  ) +
  geom_text(
    data = labels_cult_disc,
    aes(x = case_when(
      predictor == "Educational Attainment" ~ 0.10,
      predictor == "Parental Education" ~ 0.28,
      TRUE ~ 0.38
    ), y = cuisine, label = label, color = credibility),
    hjust = 0,
    size = 2.3,
    fontface = "bold",
    inherit.aes = FALSE
  ) +
  scale_fill_manual(values = color_credibility, name = "Credibility Status") +
  scale_color_manual(values = color_credibility, guide = "none") +
  scale_x_continuous(
    labels = function(x) sprintf("%+.1f", x)
  ) +
  labs(
    title = "Cuisine-Specific Cultural Capital Effects on Authenticity Consensus",
    subtitle = "Posterior total slopes (Global γ + Cuisine u_disc) for Cultural Capital on Discrimination Parameter (Model 5)",
    x = "Posterior Discrimination Slope [Positive = Enhances Consensus | Negative = Increases Contestation]",
    y = "Cuisine Category",
    caption = "Directional credibility standard: ≥ 95% posterior probability mass on either side of zero.\nFitted via Location-Scale Bayesian Adjacent Category Ordinal Regression."
  ) +
  theme_cuisine(base_size = 10) +
  theme(strip.text = element_text(face = "bold", size = 10, color = "gray15"))

ggsave(file.path(plot_dir, "rs_variance_cultural.png"), p_rs_var_cult, width = 12.0, height = 7.5, dpi = 300, bg = "white")
cat("Saved rs_variance_cultural.png\n")

cat("========================================================================\n")
cat("All consensus visualizations generated successfully!\n")
cat("========================================================================\n")
