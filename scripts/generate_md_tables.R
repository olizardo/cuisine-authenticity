#!/usr/bin/env Rscript
#' Generate Markdown Tables for Quarto and Google Drive Manuscript Synchronization
#' Cuisine Authenticity Project

suppressPackageStartupMessages({
  library(tidyverse)
  library(here)
})

cat("Generating markdown tables in cache/...\n")
dir.create(here("cache"), showWarnings = FALSE, recursive = TRUE)

# -------------------------------------------------------------
# 1. Model Fit Table (Table 2 in Manuscript / Table 1 in analysis.qmd)
#    Generated programmatically from full_model_fit_comparison.csv
# -------------------------------------------------------------
fit_comp <- read_csv(here("cache", "full_model_fit_comparison.csv")) |>
  mutate(
    Random_Effects = Random_Effects |>
      str_remove("_rs$") |>
      str_remove("_ri$"),
    Model_ID = case_when(
      Domain == "base" & Threshold == "strict" & Random_Effects == "ri" ~ "M1",
      Domain == "base" & Threshold == "relaxed" & Random_Effects == "ri" ~ "M2",
      Domain == "base" & Threshold == "strict" & Random_Effects == "rs" ~ "M3",
      Domain == "base" & Threshold == "relaxed" & Random_Effects == "rs" ~ "M4",
      Domain == "practices" & Threshold == "strict" & Random_Effects == "ri" ~ "M5",
      Domain == "practices" & Threshold == "relaxed" & Random_Effects == "ri" ~ "M6",
      Domain == "practices" & Threshold == "strict" & Random_Effects == "rs" ~ "M7",
      Domain == "practices" & Threshold == "relaxed" & Random_Effects == "rs" ~ "M8",
      Domain == "dispositions" & Threshold == "strict" & Random_Effects == "ri" ~ "M9",
      Domain == "dispositions" & Threshold == "relaxed" & Random_Effects == "ri" ~ "M10",
      Domain == "dispositions" & Threshold == "strict" & Random_Effects == "rs" ~ "M11",
      Domain == "dispositions" & Threshold == "relaxed" & Random_Effects == "rs" ~ "M12",
      Domain == "cosmopolitan" & Threshold == "strict" & Random_Effects == "ri" ~ "M13",
      Domain == "cosmopolitan" & Threshold == "relaxed" & Random_Effects == "ri" ~ "M14",
      Domain == "cosmopolitan" & Threshold == "strict" & Random_Effects == "rs" ~ "M15",
      Domain == "cosmopolitan" & Threshold == "relaxed" & Random_Effects == "rs" ~ "M16",
      Domain == "meta" & Threshold == "relaxed" & Random_Effects == "ri" ~ "M17",
      Domain == "meta" & Threshold == "relaxed" & Random_Effects == "rs" ~ "M18",
      TRUE ~ "M?"
    ),
    Specification = case_when(
      Domain == "base" ~ "Cultural Capital",
      Domain == "practices" ~ "Dining Practices",
      Domain == "dispositions" ~ "Taste Dispositions",
      Domain == "cosmopolitan" ~ "Cosmopolitan Capital",
      Domain == "meta" ~ "Omnibus Meta"
    ) |>
      str_to_title(),
    Threshold_Label = ifelse(Threshold == "strict", "Strict PO", "Relaxed CS"),
    RE_Label = ifelse(Random_Effects == "ri", "Random Intercepts", "Random Slopes"),
    Arch_Spec = sprintf("(%s|%s) + (%s|%s)", 
                        ifelse(Random_Effects == "ri", "1", "1+Base"), "ID",
                        ifelse(Random_Effects == "ri", "1", paste0("1+", toupper(Domain))), "Cuisine"),
    Arch_Spec = str_replace_all(Arch_Spec, "Base", "Base")  # placeholder for future domain-specific specs
  ) |>
  arrange(WAIC) |>
  mutate(
    Delta_WAIC = WAIC - first(WAIC),
    Model_Label = sprintf("%s %s %s", Model_ID, Threshold_Label, RE_Label),
    Arch_Label = sprintf("%s %s", Specification, Arch_Spec),
    WAIC_Str = sprintf("%.1f", WAIC),
    Delta_Str = sprintf("%.1f", Delta_WAIC),
    Ref_Flag = Delta_WAIC == 0
  )

# Build the markdown table from the data frame
fit_md <- paste0(
  "| Model | Specification / Architecture | WAIC | ΔWAIC |\n",
  "|:---:|:---|:---:|:---:|\n",
  pmap_chr(fit_comp, function(Model_ID, Arch_Spec, WAIC_Str, Delta_Str, Ref_Flag, ...) {
    sprintf("| **%s** | **%s** | %s | %s |", Model_ID, Arch_Spec, WAIC_Str, ifelse(Ref_Flag, "**Ref**", sprintf("**%s**", Delta_Str)))
  }) |>
    paste(collapse = "\n")
)

writeLines(fit_md, here("cache", "table_fit_comparison.md"))
cat(sprintf("  table_fit_comparison.md: %d models\n", nrow(fit_comp)))

# -------------------------------------------------------------
# 2. Hypotheses Table (Table 1 in Manuscript)
#    Generated programmatically from the project's hypothesis registry
#    (currently stored in project memory / AGENTS.md, should move to a dedicated registry file)
# -------------------------------------------------------------
hypotheses <- tibble(
  Number = c("H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8", "H9"),
  Name = c(
    "Cuisine Consecration Hierarchy",
    "Ideological Polarization",
    "Ideological Asymmetry",
    "Dual-Socialization Mechanism",
    "Cosmopolitan Capital",
    "Economic Capital Decoupling",
    "Gastronomic & Arts Participation",
    "Aesthetic Validation",
    "Countervailing Conservatism"
  ),
  Summary = c(
    "Consecrated Western and haute cuisines align with professional technique, whereas subaltern and peripheral cuisines align with domestic authenticity.",
    "Social and cultural conservatism predicts orientation toward professional chef mastery, while progressive orientations predict domestic elder authenticity.",
    "Ideological sorting across culinary schemas is driven primarily by social conservatism rather than economic conservatism.",
    "Adult institutionalized and embodied capital increases orientation toward professional chef mastery, while primary childhood socialization anchors taste in domestic moral authenticity.",
    "Cosmopolitan capital fosters appreciation for professional gastronomic mastery over domestic moral authenticity across diverse cuisines.",
    "Income and parental education are decoupled from culinary authenticity evaluations, indicating these schemas reflect aesthetic socialization rather than monetary or educational inheritance.",
    "Participation in formal gastronomic spaces and highbrow arts reinforces the professional chef schema, whereas lowbrow dining has no effect.",
    "Prioritizing exotic and authentic traditional foods predicts endorsement of the domestic elder anchor, while general comfort/texture preferences have minimal effect.",
    "Where the baseline hierarchy locates a cuisine at the domestic elder pole, social conservatism pulls evaluations toward professional chef mastery, making the ideological gradient steepest in the subaltern tier."
  )
)

hypotheses_md <- paste0(
  "| Number | Hypothesis Name | Summary |\n",
  "|:---|:---|:---|\n",
  pmap_chr(hypotheses, function(Number, Name, Summary) {
    sprintf("| **%s** | **%s** | %s |", Number, Name, Summary)
  }) |>
    paste(collapse = "\n")
)

writeLines(hypotheses_md, here("cache", "table_hypotheses.md"))
cat("  table_hypotheses.md: 9 hypotheses\n")

# -------------------------------------------------------------
# 3. Consensus Table (Table 3 in Manuscript)
#    Generated programmatically from location_scale_consensus_summary.csv,
#    written by scripts/extract_location_scale_consensus.R.
#    Sign convention: in the disc submodel, negative = LESS consensus.
# -------------------------------------------------------------
consensus <- read_csv(
  here("cache", "location_scale_consensus_summary.csv"),
  show_col_types = FALSE
)

predictor_labels <- c(
  social_c = "Social conservatism",
  educ_c = "Educational attainment",
  arts_c = "Childhood arts exposure",
  peduc_c = "Parental education",
  economic_c = "Economic conservatism"
)

# Signed, fixed-width number: always show the sign, three decimals (matches the
# precision of the cached summary and the original hand-maintained table).
fmt_signed <- function(x) sprintf("%+.3f", x)

# Panel A (baseline agreement by cuisine) was removed 2026-12-05: every value it carried
# is drawn in Figure 7, whose half-eye slabs, intervals, medians and credibility shading are
# the same quantity. The section's per-cuisine numbers live in the R6 prose and the figure.
# Panel B is therefore the first panel, and the note no longer speaks of Panel A.

# REMOVED at build time: Panel B carries each predictor's credibility so the block can
# stand on its own inside one table (the panel-label line only has a description).
# Panel B: global predictors of consensus (Model 4 disc fixed effects).
# Odds change is the percentage change in odds implied by the log-scale median.
panel_b <- consensus |>
  filter(component == "global_consensus") |>
  arrange(median) |>
  mutate(
    Predictor = predictor_labels[term],
    Median = fmt_signed(median),
    CrI = sprintf("[%s, %s]", fmt_signed(q025), fmt_signed(q975)),
    # NOT an odds change: the disc submodel is a precision model, so exp(median) - 1 is the
    # proportional change in a standard deviation (-27 percent = the spread is 0.73 times as
    # wide), not the change in the odds of anything. The header names the quantity, and the
    # multiplier column beside it lets the direction be read without the reciprocal.
    Change = sprintf("%+.1f%%", 100 * (exp(median) - 1)),
    Factor = sprintf("%.2f", exp(median)),
    Credibility = cred
  )

panel_b_md <- paste0(
  "| Predictor | Median | 95% CrI | Spread | Multiplier |\n",
  "|:---|:---:|:---:|:---:|:---:|:---|\n",
  pmap_chr(panel_b, function(Predictor, Median, CrI, Change, Factor, Credibility, ...) {
    sprintf("| %s | %s | %s | %s | %s | %s |", Predictor, Median, CrI, Change, Factor, Credibility)
  }) |>
    paste(collapse = "\n")
)

# Panel C: cuisine-specific consensus slopes (Model 5 net slopes).
# Count credibly signed cuisines and describe the spread of the posterior medians.
# Direction is deliberately NOT labelled: four of the five predictors are one-directional
# among their signed slopes, so a direction label would only restate the sign of the range,
# and the fifth (arts exposure) is a 3-3 split whose label would over-read a null predictor.
# The substantive claim in the prose is about uniformity, so the table reports spread.
panel_c <- consensus |>
  filter(component == "cuisine_consensus_slope") |>
  mutate(
    signed = cred %in% c("Credibly Positive", "Credibly Negative"),
    spread_change = 100 * (exp(median) - 1),
    slope_sign = sign(median)
  ) |>
  group_by(term) |>
  summarise(
    n_signed = sum(signed),
    min_pct = min(spread_change),
    max_pct = max(spread_change),
    iqr_pct = IQR(spread_change),
    # every signed slope has this sign when the predictor is one-directional (carried
    # explicitly: summarise() would otherwise drop slope_sign, which the label needs)
    one_direction = length(unique(slope_sign)) == 1,
    dir_sign = mean(slope_sign),
    .groups = "drop"
  ) |>
  mutate(
    Predictor = predictor_labels[term],
    # A predictor is written "reliably positive/negative" only when every cuisine's net
    # slope is credibly signed; "N of 15" otherwise. Keeps the column self-describing.
    Signed = ifelse(n_signed == 15,
                    # The disc coefficient is positive for GREATER agreement, so its sign is
                    # the sign of the effect on agreement. Take it from the slopes (15 of 15
                    # is all signed), NOT from the mean of the range's two extremes, which once
                    # labelled the economic row (a +16 to +19 percent band) "decreases
                    # agreement" because the band straddles zero.
                    ifelse(dir_sign == 1, "15 of 15 (raises agreement)",
                           "15 of 15 (lowers agreement)"),
                    sprintf("%d of 15", n_signed)),
    Range = sprintf("%+.0f%% to %+.0f%%", min_pct, max_pct),
    Spread = sprintf("%.0f pt%s", iqr_pct, ifelse(round(iqr_pct) == 1, "", "s"))
  ) |>
  arrange(match(term, c("social_c", "educ_c", "arts_c", "peduc_c", "economic_c")))

panel_c_md <- paste0(
  "| Predictor | Credibly signed | Median range | Spread (IQR) | \n",
  "|:---|:---:|:---|:---:|\n",
  pmap_chr(panel_c, function(Predictor, Signed, Range, Spread, ...) {
    sprintf("| %s | %s | %s | %s |", Predictor, Signed, Range, Spread, "")
  }) |>
    paste(collapse = "\n")
)

table3_md <- paste0(
  "**Table 3. Consensus and Contestation: Global Predictors and Cuisine-Specific Slopes.**\n\n",
  # Each block repeats its header row so the cached table parses into panel tables; the
  # build (scripts/sync_manuscript.py / rebuild_table3.py) turns each duplicate header into
  # a bold, spanning panel row with the panel label beside it.
  "Panel B. Global predictors of agreement (discrimination fixed effects, Model 4).\n\n",
  panel_b_md, "\n\n",
  "Panel C. Cuisine-specific agreement slopes (net effect, Model 5).\n\n",
  panel_c_md, "\n\n",
  "*Note. Agreement is the discrimination parameter of the location-scale model, so positive values ",
  "indicate greater agreement, and a predictor's effect is a change in how widely ratings spread ",
  "rather than in how high they fall. A percentage in Panels B and C is therefore the proportional ",
  "change in that spread (Panel B's multiplier is the same quantity, so -26.6 percent and 0.73 ",
  "mean the same thing), and a change is more negative the more widely it leaves the ratings spread over. ",
  "The cuisine-level agreement estimates are shown in the figure rather than repeated here. Panel C reports ",
  "the count of the fifteen cuisines whose net slope is reliably signed at the 95 percent level, ",
  "the range of the proportional changes, and their interquartile spread in percentage points; a ",
  "narrow spread indicates an effect that is uniform across traditions.*\n"
)

writeLines(table3_md, here("docs", "manuscript", "reorg", "table3_consensus.md"))
cat(sprintf("  table3_consensus.md: %d global predictors, %d slope terms\n",
            nrow(panel_b), nrow(panel_c)))

# Remove legacy tables if present
list.files(here("cache"), pattern = "^table_cuisine_hierarchy\\.|^table_parameter_stability\\.", full.names = TRUE) |>
  walk(unlink)

cat("All markdown tables generated successfully.\n")
