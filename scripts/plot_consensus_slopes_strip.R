#!/usr/bin/env Rscript
#' @title Dot-Strip Plot of Cuisine-Specific Consensus Slopes
#' @description Plots the fifteen cuisine-specific net slopes on the discrimination
#'   (consensus) submodel for each of the five predictors, so that the uniformity of
#'   each predictor's effect across traditions is visible directly rather than summarized.
#'   Backs the "strikingly even" / "a narrow band" / "the one predictor whose dispersion
#'   effect is uneven" claims in the R6 "Consensus Slopes across Cuisines" prose.
#' @details Reads cache/location_scale_consensus_summary.csv (written by
#'   scripts/extract_location_scale_consensus.R), component == "cuisine_consensus_slope".
#'   Net slope = population-level coefficient + cuisine deviation (the brms random-slope
#'   caveat: raw deviations would give spurious nulls). Sign convention: in the disc
#'   submodel, negative = LESS consensus (dispersion).
#'   Output: Plots/consensus_slopes_strip.png (+ .pdf).

suppressPackageStartupMessages({
  library(dplyr)
  library(tidyr)
  library(stringr)
  library(ggplot2)
  library(ggdist)
  library(here)
})

plot_dir <- here("Plots")
if (!dir.exists(plot_dir)) dir.create(plot_dir, recursive = TRUE)

# -------------------------------------------------------------
# Data
# -------------------------------------------------------------
consensus <- read.csv(here("cache", "location_scale_consensus_summary.csv"),
                      stringsAsFactors = FALSE)

predictor_labels <- c(
  social_c     = "Social conservatism",
  educ_c       = "Educational attainment",
  arts_c       = "Childhood arts exposure",
  peduc_c      = "Parental education",
  economic_c   = "Economic conservatism"
)
predictor_order <- names(predictor_labels)

# Credibility palette (Okabe-Ito), matching the project's plot conventions.
col_pos  <- "#0072B2"
col_neg  <- "#D55E00"
col_null <- "gray60"

slopes <- consensus |>
  filter(component == "cuisine_consensus_slope") |>
  mutate(
    # Levels ordered so the first predictor sits at the TOP of the plot.
    predictor = factor(predictor_labels[term], levels = rev(unname(predictor_labels))),
    pct = 100 * (exp(median) - 1),          # odds-percent change, interpretable
    colour = case_when(
      cred == "Credibly Positive" ~ col_pos,
      cred == "Credibly Negative" ~ col_neg,
      TRUE ~ col_null
    ),
    # Shape also encodes credibility so the figure reads in grayscale.
    shape = case_when(
      cred == "Credibly Positive" ~ 16L,
      cred == "Credibly Negative" ~ 16L,
      TRUE ~ 1L
    ),
    cred_label = factor(cred,
      levels = c("Credibly Positive", "Credibly Negative", "Spans Zero"))
  )

# Summaries for the reference markers and the per-predictor spread annotation.
summ <- slopes |>
  group_by(predictor) |>
  summarise(
    median = median(pct),
    q1 = quantile(pct, 0.25),
    q3 = quantile(pct, 0.75),
    iqr = q3 - q1,
    n_signed = sum(cred %in% c("Credibly Positive", "Credibly Negative")),
    .groups = "drop"
  )

# -------------------------------------------------------------
# Plot
# -------------------------------------------------------------
theme_cuisine <- function(base_size = 12) {
  theme_minimal(base_size = base_size) +
    theme(
      plot.title = element_text(face = "bold", size = base_size * 1.15, margin = margin(b = 5)),
      plot.subtitle = element_text(size = base_size * 0.9, color = "gray25", margin = margin(b = 10)),
      plot.caption = element_text(size = base_size * 0.75, color = "gray40", hjust = 0, margin = margin(t = 10)),
      axis.title.x = element_text(face = "bold", size = base_size * 0.95, margin = margin(t = 8)),
      axis.text.y = element_text(face = "bold", size = base_size * 0.9, color = "gray15"),
      axis.text.x = element_text(size = base_size * 0.85),
      panel.grid.minor = element_blank(),
      panel.grid.major.y = element_line(color = "gray92", linewidth = 0.4),
      panel.grid.major.x = element_line(color = "gray92", linewidth = 0.4),
      strip.text = element_text(face = "bold", size = base_size * 0.9),
      plot.title.position = "plot"
    )
}

# Jitter is deterministic so the figure is reproducible.
set.seed(20261202)

# A single legend row keyed to the credibility categories. Built as an invisible
# layer so the mapped aesthetics still drive the real points.
legend_key <- data.frame(
  pct = NA_real_, predictor = factor(unname(predictor_labels[1]), levels = unname(predictor_labels)),
  colour = c(col_pos, col_neg, col_null),
  shape = c(16L, 16L, 1L),
  cred_label = factor(c("Credibly Positive", "Credibly Negative", "Spans Zero"),
                      levels = c("Credibly Positive", "Credibly Negative", "Spans Zero"))
)

p <- (
  ggplot(slopes, aes(x = pct, y = predictor))
  + geom_vline(xintercept = 0, linetype = "dashed", colour = "gray70")
  # Points are swarmed vertically (beeswarm layout) so that cuisines with nearly identical
  # slopes -- economic conservatism spans about one point -- remain individually visible.
  # `dotsize` fixes the point diameter so dense rows are not shrunk to specks; `maxwidth`
  # is left generous so the swarm can grow to accommodate a tight cluster at full size.
  # Two layers: credible slopes filled, spans-zero slopes hollow (grayscale-safe).
  # Hollow markers render larger than filled at the same dotsize, so the hollow layer
  # uses a slightly smaller dotsize to make the two read at the same weight.
  + geom_dots(
      data = function(d) d[d$cred_label != "Spans Zero", ],
      aes(x = pct, y = predictor, colour = colour),
      side = "both", layout = "swarm", dotsize = 0.9, maxwidth = 1.4,
      shape = 16, alpha = 0.9, show.legend = FALSE
    )
  + geom_dots(
      data = function(d) d[d$cred_label == "Spans Zero", ],
      aes(x = pct, y = predictor, colour = colour),
      side = "both", layout = "swarm", dotsize = 0.72, maxwidth = 1.4,
      shape = 1, stroke = 0.7, alpha = 0.9, show.legend = FALSE
    )
  # Median marker per predictor, on the row centre line.
  + geom_point(
      data = summ, aes(x = median, y = predictor),
      inherit.aes = FALSE, shape = 124, size = 5, colour = "black"
    )
  # Spread annotation at the right edge.
  + geom_text(
      data = summ,
      aes(x = Inf, y = predictor,
          label = sprintf("IQR %.0f pt%s\n%d of 15 signed",
                          iqr, ifelse(round(iqr) == 1, "", "s"), n_signed)),
      inherit.aes = FALSE, hjust = 1.05, vjust = 0.5, size = 3.0, colour = "gray30", lineheight = 0.95
    )
  # Invisible key layer to generate a legend for colour/shape.
  + geom_point(data = legend_key, aes(colour = colour, shape = shape, fill = cred_label),
               size = 3, stroke = 0.9, show.legend = TRUE)
  + scale_colour_identity()
  + scale_shape_identity()
  + scale_fill_manual(
      name = NULL,
      values = c("Credibly Positive" = col_pos, "Credibly Negative" = col_neg, "Spans Zero" = NA),
      breaks = c("Credibly Positive", "Credibly Negative", "Spans Zero"),
      guide = guide_legend(override.aes = list(
        colour = c(col_pos, col_neg, col_null),
        fill = c(col_pos, col_neg, NA),
        shape = c(16, 16, 1),
        stroke = 0.9,
        alpha = 1
      ))
    )
  + scale_y_discrete(drop = FALSE)
  + scale_x_continuous(limits = c(-50, 30), breaks = seq(-40, 20, 20),
                       labels = function(x) sprintf("%+d%%", x))
  + labs(
      title = "Cuisine-Specific Consensus Slopes, by Predictor",
      subtitle = "Net effect per standard deviation across the fifteen cuisines (Model 5); points swarmed so overlapping cuisines remain visible",
      x = "Effect on consensus (percent change in odds; negative = more dispersion)",
      y = NULL,
      caption = "Black tick = posterior median."
    )
  + theme_cuisine(base_size = 11)
  + theme(
      plot.margin = margin(10, 90, 10, 10),
      legend.position = "bottom",
      legend.box.just = "left",
      legend.margin = margin(t = 2, b = 0)
    )
)

ggsave(file.path(plot_dir, "consensus_slopes_strip.png"), p,
       width = 9.0, height = 5.2, dpi = 300, bg = "white")
ggsave(file.path(plot_dir, "consensus_slopes_strip.pdf"), p,
       width = 9.0, height = 5.2, device = cairo_pdf, bg = "white")

cat("Wrote Plots/consensus_slopes_strip.png and .pdf\n")
print(summ, n = Inf)
