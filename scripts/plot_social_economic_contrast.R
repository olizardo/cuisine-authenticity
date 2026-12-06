#!/usr/bin/env Rscript
#' @title Direct Contrast: Social Conservatism minus Economic Conservatism by Scale Position
#' @description Posterior slabs for the social-minus-economic contrast, formed draw-by-draw, at
#'   each of the six adjacent-category boundaries of the relaxed (category-specific) omnibus
#'   specifications.
#'
#'   Backs the H3 claim in the Results: the ideology asymmetry is not uniform across the scale.
#'   Social conservatism exceeds economic conservatism at the chef end (boundaries 5-6), the two
#'   are indistinguishable in the middle, and the contrast reverses at the elder end (boundary 1).
#'   The proportional-odds estimate is deliberately not plotted: it is a single coefficient
#'   averaged over the scale, and it conceals exactly the asymmetry the figure shows, so it is
#'   reported in the prose instead (about 0.16 against a boundary range of -0.23 to 0.77).
#'
#' @inputs cache/social_economic_contrast_draws.rds (scripts/extract_social_economic_contrast.R)
#' @output Plots/social_economic_contrast_by_boundary.png

suppressPackageStartupMessages({
  library(dplyr)
  library(ggplot2)
  library(ggdist)
  library(here)
})

plot_dir <- here("Plots")
if (!dir.exists(plot_dir)) dir.create(plot_dir, recursive = TRUE)

draws <- readRDS(here("cache", "social_economic_contrast_draws.rds"))

# Keep the category-specific boundaries only. Boundary 0 holds two different quantities (the
# bound-averaged value from the relaxed models and the single coefficient from the strict ones),
# neither of which belongs in this figure.
df <- draws |>
  filter(!is.na(boundary), boundary >= 1L, boundary <= 6L)

boundary_labels <- c(
  "1" = "Categories 1 vs 2\n(elder end)",
  "2" = "Categories 2 vs 3",
  "3" = "Categories 3 vs 4",
  "4" = "Categories 4 vs 5",
  "5" = "Categories 5 vs 6",
  "6" = "Categories 6 vs 7\n(chef end)"
)

df <- df |>
  mutate(row_id = factor(as.character(boundary), levels = c("6", "5", "4", "3", "2", "1"),
                         labels = boundary_labels[c("6", "5", "4", "3", "2", "1")])) |>
  group_by(model_label, boundary) |>
  mutate(
    cred = ifelse(mean(value > 0) >= 0.95, "Higher for social conservatism",
                  ifelse(mean(value < 0) >= 0.95, "Higher for economic conservatism",
                         "Includes zero"))
  ) |>
  ungroup()

cred_levels <- c("Higher for social conservatism",
                 "Higher for economic conservatism",
                 "Includes zero")
cred_colors <- c("Higher for social conservatism"   = "#0072B2",
                 "Higher for economic conservatism" = "#D55E00",
                 "Includes zero"                    = "gray60")

df$cred <- factor(df$cred, levels = cred_levels)

med <- df |>
  group_by(row_id, cred) |>
  summarise(median = median(value), .groups = "drop")

p <- ggplot(df, aes(x = value, y = row_id, fill = cred, colour = cred)) +
  stat_halfeye(.width = c(0.80, 0.95), interval_size_range = c(0.75, 1.9),
               slab_alpha = 0.15, scale = 0.65, point_size = 1.4) +
  geom_vline(xintercept = 0, linetype = "dashed", colour = "gray30", linewidth = 0.4) +
  geom_text(data = med, aes(x = median, y = row_id, label = "+"),
            size = 3.4, colour = "gray20", vjust = 0.72, inherit.aes = FALSE) +
  scale_fill_manual(values = cred_colors, drop = FALSE, name = NULL) +
  scale_colour_manual(values = cred_colors, drop = FALSE, name = NULL) +
  labs(
    title = "Social Conservatism minus Economic Conservatism by Position on the Scale",
    subtitle = paste0("Posterior of the direct contrast within each adjacent-category boundary,",
                      " across the two omnibus specifications with category-specific slopes.\n",
                      "Positive values mean social conservatism moves the rating more than economic ",
                      "conservatism at that boundary."),
    x = "Contrast in log-odds (social minus economic)",
    y = NULL,
    caption = paste0("Half-eyes show the 80 and 95 percent posterior intervals over 4,000 draws per",
                     " specification; each boundary pools both omnibus specifications.\n",
                     "Colour marks whether 95 percent of the posterior mass falls on one side.")
  ) +
  theme_minimal(base_size = 11) +
  theme(
    panel.grid.major.y = element_blank(),
    panel.grid.minor = element_blank(),
    legend.position = "bottom",
    legend.margin = margin(t = 4),
    plot.title = element_text(face = "bold", size = 13),
    plot.subtitle = element_text(size = 9.5, colour = "gray30"),
    plot.caption = element_text(size = 8, colour = "gray40", hjust = 0),
    axis.text.y = element_text(size = 9)
  ) +
  guides(fill = guide_legend(nrow = 1), colour = guide_legend(nrow = 1))

png_path <- file.path(plot_dir, "social_economic_contrast_by_boundary.png")
ggsave(png_path, p, width = 10.5, height = 5.4, dpi = 300, bg = "white")
message("Saved: ", png_path)
