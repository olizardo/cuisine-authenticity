# Converts adjacent-category log-odds estimates reported in the manuscript
# into odds multipliers and percent changes in the odds of a one-step move
# toward the professional chef pole (per 1 SD for standardized predictors,
# versus the reference category for dummies, and as an intercept shift for
# cuisines). Inputs are the reported grand means / medians in the Results text;
# no model objects are read here, so the output only restates reported values.
#
# Input : values hard-coded below, copied from the Results section (2026-11-28)
# Output: cache/manuscript_odds_conversions.csv
# Run   : Rscript --no-save --no-restore scripts/manuscript_odds_conversions.R

est <- data.frame(
  term = c(
    "social_conservatism", "economic_conservatism", "education",
    "childhood_arts", "household_income", "parental_education",
    "arts_attendance", "fine_dining", "fast_food",
    "exotic_authentic", "familiar", "light", "rich",
    "friend_diversity", "global_citizen",
    "woman_vs_man", "age", "mixed_white",
    "cuisine_French", "cuisine_Japanese", "cuisine_Swedish",
    "cuisine_Jamaican", "cuisine_Nigerian", "cuisine_NativeAmerican",
    "contrast_social_cat7_vs4", "contrast_fine_dining_cat7_vs4",
    "contrast_arts_cat1_vs4", "contrast_exotic_cat1_vs4",
    "contrast_arts_cat5_vs4", "contrast_exotic_cat7_vs4",
    "contrast_cosmo_cat2_vs4", "contrast_cosmo_cat5_vs4", "contrast_cosmo_cat7_vs4",
    "slope_social_0.30", "slope_social_0.18", "slope_educ_0.19", "slope_educ_0.15",
    "slope_educ_0.14", "slope_dining_0.20", "slope_dining_0.18", "slope_dining_0.16",
    "slope_exotic_m0.13", "slope_exotic_m0.10", "slope_cosmo_0.15", "slope_cosmo_0.13",
    "slope_cosmo_0.08", "slope_cosmo_0.06", "slope_cosmo_m0.02"
  ),
  logodds = c(
    0.148, -0.022, 0.094,
    -0.053, 0.020, -0.030,
    0.117, 0.111, 0.038,
    -0.100, 0.028, -0.031, -0.029,
    0.045, 0.034,
    -0.175, -0.048, -0.257,
    0.691, 0.290, 0.199,
    -0.223, -0.246, -0.271,
    0.45, 0.69,
    -0.42, 0.39,
    0.47, -0.15,
    -0.17, 0.21, 0.31,
    0.30, 0.18, 0.19, 0.15,
    0.14, 0.20, 0.18, 0.16,
    -0.13, -0.10, 0.15, 0.13,
    0.08, 0.06, -0.02
  )
)
est$odds_multiplier <- round(exp(est$logodds), 3)
est$pct_change_in_odds <- round(100 * (exp(est$logodds) - 1), 1)

dir.create("cache", showWarnings = FALSE)
write.csv(est, "cache/manuscript_odds_conversions.csv", row.names = FALSE)
print(est, row.names = FALSE)
