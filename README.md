# Cuisine Authenticity, Consensus, and Ideological Polarization

This repository analyzes how political ideology, cultural capital, Bourdieu taste dispositions, dining practices, and cosmopolitan social networks shape evaluations of cuisine authenticity across 15 national and regional cuisines, and how much public consensus or contestation each cuisine elicits.

## Statistical Framework
- **Model Class**: Bayesian Multilevel Adjacent Category Ordinal Regression (`family = acat("logit")`, estimated via `brms` and `cmdstanr`), including distributional location-scale (`disc`) specifications.
- **Data Structure**: Stacked panel of $N = 18,180$ ratings from $1,212$ respondents across 15 cuisines.

## Key Models
1. **Model 1 (Baseline Strict)**: Proportional odds ACAT model with crossed random intercepts.
2. **Model 2 (Relaxed CS)**: Category-specific threshold transition slopes (`cs()`).
3. **Model 3 (Random Slopes Strict)**: Cuisine-specific random slopes on location.
4. **Model 4 (Relaxed CS + Random Slopes)**: Category-specific threshold transitions with crossed random slopes.
5. **Extension Models**:
   - `EXT-Practices`: Fine dining, fast food, and highbrow arts participation.
   - `EXT-Dispositions`: Bourdieu food taste dispositions (authentic/exotic, familiar, light, rich).
   - `EXT-Cosmopolitan`: Global citizen identity and inter-ethnic friendship network diversity.
6. **Meta Models (M17--M18)**: Omnibus specifications estimating all fourteen substantive mechanisms jointly.
7. **Variance / Location-Scale Models**: `scripts/hier_4_var.R` and `scripts/hier_5_var_rs.R` estimate demographic effects on consensus (the discrimination submodel).

## Structure
- `data/`: Datasets, recoding scripts, and metadata.
- `scripts/`: Model fitting and publication-grade visualization scripts.
- `cache/`: Serialized Bayesian posterior model fits (`.rds`).
- `Plots/`: High-resolution figures exported at 300 DPI.
- `docs/manuscript/`: Dated local snapshots of the Google Doc working draft (not committed).
- `consensus analysis/consensus-analysis.qmd`: Archived Quarto report for the location-scale (consensus/contestation) models.
