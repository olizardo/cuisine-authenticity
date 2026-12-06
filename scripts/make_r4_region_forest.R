#!/usr/bin/env Rscript
#' @title R4 Three-Band Movement: Forest Plot of Relative Change per Standard Deviation
#' @description Forest (dot-and-interval) rendering of the region-relative change estimates
#'   produced by scripts/make_r4_region_relative.R. This is the R4 figure of record; the
#'   earlier bar version was retired 2026-12-04 because the bars buried the intervals.
#'   Laid out so every interval is legible:
#'   one panel per region, predictors down the y-axis, a dot at each median, a 95 percent
#'   interval, and a zero reference line. Colour marks credibility.
#'
#'   The interval is an ACROSS-SPECIFICATION RANGE: for each predictor x region it is the
#'   min-to-max range of the ten per-model medians, not a posterior CrI conditional on one
#'   model and not a stacked-draws pooled interval. The caption says so.
#'
#' @inputs  cache/region_relative_summary.csv (written by make_r4_region_relative.R)
#' @outputs Plots/r4_region_forest.png
#' @usage   Rscript --no-save --no-restore scripts/make_r4_region_forest.R

suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
  library(readr)
  library(ggplot2)
  library(here)
})

summ <- read_csv(here("cache", "region_relative_summary.csv"), show_col_types = FALSE)

region_levels <- c("Elder categories (1-2)",
                   "Middle categories (3-5)",
                   "Chef categories (6-7)")

pal <- c("Elder categories (1-2)" = "#D55E00",
         "Middle categories (3-5)" = "gray35",
         "Chef categories (6-7)" = "#0072B2")

cred_levels <- c("Positive", "Negative", "Spans zero")

# Order predictors within each panel by the chef-region median so panels share a reading
# direction; ties fall back to the elder median. The same order is reused in all facets.
ord <- summ |>
  filter(region == "Chef categories (6-7)") |>
  arrange(rel) |>
  pull(label)

d <- summ |>
  mutate(
    region = factor(region, levels = region_levels),
    label  = factor(label, levels = ord),
    cred   = factor(cred, levels = cred_levels)
  )

cred_pal <- c("Positive" = "#0072B2", "Negative" = "#D55E00", "Spans zero" = "gray60")

p <- ggplot(d, aes(x = rel, y = label)) +
  geom_vline(xintercept = 0, colour = "gray45", linetype = "dashed", linewidth = 0.45) +
  geom_errorbar(aes(xmin = lo, xmax = hi, colour = cred), orientation = "y",
                width = 0, linewidth = 0.7) +
  geom_point(aes(colour = cred), size = 2.4, shape = 16) +
  facet_wrap(~ region, nrow = 1) +
  scale_colour_manual(values = cred_pal, name = NULL,
                      breaks = cred_levels, drop = FALSE) +
  scale_x_continuous(labels = function(x) sprintf("%+.0f%%", 100 * x)) +
  labs(
    x = "Relative change in the region's share, per standard deviation of the characteristic",
    y = NULL,
    title = "How one standard deviation shifts ratings across the three regions",
    subtitle = "Reference respondent at covariate means with random effects at zero",
    caption = paste(
      "Point = median of the per-specification medians; segment = their full min-to-max range",
      "(an across-specification range, not a posterior interval). Ten relaxed specifications",
      "carry the ideology, cultural capital, and income measures and four carry the practices and",
      "dispositions. Grey = the range includes zero (no shared sign across specifications).",
      sep = "\n")
  ) +
  theme_bw(base_size = 10.5) +
  theme(
    panel.grid.minor = element_blank(),
    panel.grid.major.y = element_blank(),
    strip.background = element_rect(fill = "gray95", colour = NA),
    strip.text = element_text(face = "bold", size = 9.5),
    legend.position = "bottom",
    legend.text = element_text(size = 9),
    plot.title = element_text(face = "bold"),
    plot.subtitle = element_text(size = 9),
    plot.caption = element_text(hjust = 0, size = 7.5)
  ) +
  guides(colour = guide_legend(nrow = 1))

ggsave(here("Plots", "r4_region_forest.png"), p, width = 11.0, height = 6.0, dpi = 300)

cat("Wrote Plots/r4_region_forest.png\n")
