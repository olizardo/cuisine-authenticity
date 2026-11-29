# Global & Project Agent Guidelines

**Project:** Cuisine Authenticity Consensus & Contestation (`cuisine-authenticity-consensus`)

---

## 0. Working Manuscript

* **Google Doc (authoritative working draft):** "Authenticity vs. Conventional Highbrow Restaurant Preferences", id `1qU0OoUbKx_jQ6t1BvkSJ2F2mdbqmJbhqfyRs3SNdrNY` (https://docs.google.com/document/d/1qU0OoUbKx_jQ6t1BvkSJ2F2mdbqmJbhqfyRs3SNdrNY/edit).
* Local dated snapshot: `docs/manuscript/manuscript-2026-11-28.docx` (snapshot only — never edit and re-upload it; always `drive_download` fresh before Drive edits, per the `gdrive-doc-authoring` skill).
* Draft state as of 2026-11-28: ~5,900 words, sections Introduction / Background (3 sections + polarization typology table) / Hypotheses (H1 Cuisine Consecration Hierarchy, political ideology), with inline planning notes and placeholder citations still to be written.

---

## 1. Project Architecture & Empirical Framework

### Analytical Focus
This project investigates the structure of **public consensus, agreement, and contestation** surrounding cuisine authenticity evaluations using distributional Bayesian multilevel ordinal location-scale modeling.

* **Dependent Variable:** 7-point ordinal Likert scale evaluating whether the ideal preparation of a given cuisine is grounded in domestic tradition ($1 = \text{"traditional recipe prepared by an elder at home"}$) versus elite professional craftsmanship ($7 = \text{"developed recipe prepared by a professional chef at a high-end restaurant"}$), with $4$ as the neutral midpoint.
* **Data Structure:** Stacked longitudinal panel of $N = 18,180$ ratings across $1,212$ unique respondents evaluating 15 distinct national and regional cuisines.
* **Model Class:** Bayesian Adjacent Category Location-Scale Ordinal Regression (`family = acat("logit")`) with crossed random intercepts and random slopes for respondents and cuisines on both location and discrimination submodels (`formula = bf(rating_ord ~ ..., disc ~ ...)`), estimated using `brms` with `cmdstanr`.

### Primary Models & WAIC Performance
1. **Baseline Strict (Location Only)** (`cache/hier_1_baseline.rds`): $\text{WAIC} = 55,310.59$ (Reference baseline).
2. **Model 4: Variance Strict** (`cache/hier_4_var.rds`): Location-scale model with discrimination submodel (`disc`). $\text{WAIC} = 53,653.40$ ($\Delta = -1,657.19$).
3. **Model 5: Variance + Random Slopes** (`cache/hier_5_var_rs.rds`): Full location-scale model with random slopes on both location and discrimination. **Top-performing model ($\text{WAIC} = 53,432.63$, $\Delta = -1,877.96$)**.

---

## 2. Key Empirical Findings on Consensus

### Consensus vs. Contestation Space (Discrimination Submodel)
* **2D Consensus vs. Orientation Space**:
  - *Elder Consensus (High Agreement)*: Ethiopian ($+0.54$), Pakistani ($+0.50$), Lebanese ($+0.47$), Nigerian ($+0.47$), Peruvian ($+0.38$), Moroccan ($+0.34$), Vietnamese ($+0.31$), Jamaican ($+0.29$).
  - *Elder Contested (High Disagreement)*: Native American ($-0.49$), Mexican ($-0.47$), Italian ($-1.10$), Korean ($-0.10$).
  - *Chef Contested (High Disagreement)*: French ($-0.98$), Japanese ($-0.58$), Swedish ($-0.22$).
* **Demographic Predictors of Consensus**:
  - Social Conservatism ($-0.30$, $P < 0 = 100\%$) and Education ($-0.09$, $P < 0 = 99.6\%$) credibly decrease consensus (increase evaluation contestation).
  - Economic Conservatism ($+0.16$, $P > 0 = 100\%$) credibly increases consensus (concentrates ratings toward center).

---

## 3. Directional Credibility Standard (≥ 95% Posterior Probability Mass)

Bayesian credibility is evaluated based on directional posterior probability mass:
- Credibly Increases Consensus: $P(\gamma > 0 \mid \text{Data}) \ge 0.95$ (`#0072B2` Okabe-Ito Blue)
- Credibly Decreases Consensus: $P(\gamma < 0 \mid \text{Data}) \ge 0.95$ (`#D55E00` Okabe-Ito Vermillion)
- Spans Zero / Uncertain: $0.05 < P(\gamma > 0 \mid \text{Data}) < 0.95$ (`gray60`)

---

## 4. Visualizations & Quarto Pipeline

* Scripts: `scripts/generate_plots.R` exports to `Plots/*.png`.
* Quarto report: `analysis.qmd` rendered via `quarto render analysis.qmd`.
