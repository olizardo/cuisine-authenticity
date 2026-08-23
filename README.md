# Cultural Consensus and Contestation in Cuisine Authenticity Evaluations

This repository analyzes public consensus, agreement, and contestation in culinary authenticity evaluations across 15 national and regional cuisines using Bayesian multilevel location-scale ordinal regression (`brms` / `cmdstanr`).

## Key Models
- **Model 1 (Baseline Strict)**: Standard ACAT ordinal model (Location only).
- **Model 4 (Variance Strict)**: Distributional location-scale ACAT model estimating demographic effects on consensus (`disc`).
- **Model 5 (Variance + Random Slopes)**: Full location-scale model with crossed random slopes on both location and discrimination.

## Structure
- `data/`: Processed datasets and recoding scripts.
- `scripts/`: Model estimation and visualization generation scripts.
- `cache/`: Serialized Bayesian model posterior fits (`.rds`).
- `Plots/`: High-resolution figures following Childress & Lizardo visual standards.
- `analysis.qmd`: Full Quarto analysis report.
