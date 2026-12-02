# Project Memory: Cuisine Authenticity, Consensus, and Taste

**Project:** `cuisine-authenticity` — cuisine authenticity ratings, consensus/contestation, and taste.
Location-scale (discrimination submodel) work was merged in from a companion repo on 2026-11-28.

## 1. Design & Model Class

* **Dependent variable:** 7-point ordinal scale, $1$ = "traditional recipe prepared by an elder at home", $7$ = "developed recipe prepared by a professional chef at a high-end restaurant", $4$ = neutral midpoint.
* **Data:** stacked longitudinal panel, $N = 18{,}180$ ratings, $1{,}212$ respondents, 15 cuisines.
* **Model class:** Bayesian adjacent-category ordinal regression (`family = acat("logit")`) with crossed random intercepts and cuisine random slopes (`(1 | respondent_id) + (1 + ... | cuisine)`), `brms` + `cmdstanr`. Location-scale variants add `bf(rating_ord ~ ..., disc ~ ...)`.

## 2. Model Taxonomy

Naming is deterministic: `hier_{domain}_{threshold}_{re}.rds`, where `{domain}` is `base` | `practices` | `dispositions` | `cosmopolitan` | `meta`, `{threshold}` is `strict` (proportional odds) or `relaxed` (category-specific `cs()`), and `{re}` is `ri` (random intercepts) or `rs` (cuisine random slopes). The 16 factorial cells plus two omnibus meta models (M17, M18) are the manuscript taxonomy.

* **The registry of record is code, not this file:** `scripts/model_registry.R` for the taxonomy and `cache/full_model_fit_comparison.csv` / `.rds` for WAIC. `cache/` also holds 12 `hier_ext_*` extension models plus `hier_1`–`hier_6`, which sit outside the M1–M18 table. Read the registry before asserting which models exist.
* **WAIC protocol:** compute cluster-side via `scripts/submit_hoffman_waic.sh` and `scripts/compute_taxonomy_waic.R` (sequential, 1 core, 16 GB). Write the model to disk immediately after MCMC, before WAIC extraction. Clear `m$file <- NULL` before `add_criterion()` or it tries to write to a UCLA path.

## 3. Credibility Standard

Directional posterior mass, threshold $\ge 0.95$: credibly positive $P(\theta > 0 \mid \text{Data}) \ge 0.95$ (`#0072B2`, Okabe-Ito blue); credibly negative $P(\theta < 0 \mid \text{Data}) \ge 0.95$ (`#D55E00`, vermillion); otherwise spans zero (`gray60`).

## 4. Plot Conventions

* Half-eye posterior slabs (`stat_halfeye`) with posterior medians, 80% and 95% intervals, and `+` tick marks for individual-model medians.
* Always `.width = c(0.80, 0.95)` with `interval_size_range = c(0.75, 1.9)` — never a single scalar `interval_size`.
* Credible shifts: solid `shape = 16`, blue/vermillion by sign. Non-credible: `gray60`, solid. `point_size = 4.8` (3.2 on dense facets); `slab_alpha = 0.15`, `scale = 0.65` (0.45 when crowded).
* Legends: single row (`nrow = 1`), centered box.
* Ordering is by effect size, not alphabetically: most negative at the bottom, most positive at the top. Random-slope plots partition the y-axis into `Consecrated` / `Intermediate` / `Subaltern` facet strips via `facet_grid(cuisine_group ~ predictor_label, scales = "free", space = "free_y")`.
* Figure files live in `Plots/` — list the directory rather than trusting a hardcoded registry here.

## 5. Location-Scale (Consensus/Contestation) Stream

Three models, separate from and not part of the manuscript's Table 2: `cache/hier_1_baseline.rds` (location only, WAIC 55,310.59, reference), `cache/hier_4_var.rds` (adds `disc`, 53,653.40), `cache/hier_5_var_rs.rds` (random slopes on both submodels, 53,432.63, best). Estimated by `scripts/hier_1_baseline.R`, `scripts/hier_4_var.R`, `scripts/hier_5_var_rs.R`.

Substantive read: higher `disc` means more consensus. Elder-consensus cuisines include Ethiopian, Pakistani, Lebanese, Nigerian; elder-contested include Native American, Mexican, Italian; chef-contested include French, Japanese, Swedish. On demographics, social conservatism and education credibly *decrease* consensus; economic conservatism increases it.

Gotchas:

* **`brms` random slopes are deviations from the population-level coefficient.** Slope figures must plot net effects (`b_disc_<term> + r_cuisine__disc[cuisine, <term>]`); raw deviations give spurious nulls everywhere.
* The `PDF` device drops the `Δ` glyph — figure text uses ASCII `Delta`.
* Both cuisine forests share one `cred_forest()` helper mapping credibility to both `fill` and `colour`.

## 6. Quarto Report

`consensus analysis/consensus-analysis.qmd` renders self-contained (`embed-resources: true`) to `consensus analysis/consensus-analysis.html`. Image paths inside are `../Plots/...` because the report sits one level down. Use Quarto's bundled CLI at `/usr/share/positron/resources/app/quarto/bin`.

§4 embeds `location_scale_waic_comparison.png` and §5 embeds `location_scale_cuisine_forest.png`. Do **not** substitute the 18-model `model_fit_comparison.png` or `cuisine_random_effects.png` — different scale, and the report's Table 1 and §5 prose describe only the three location-scale models.

## 7. Manuscript & Google Drive

* **Authoritative draft:** Google Doc "Authenticity vs. Conventional Highbrow Restaurant Preferences", id `1qU0OoUbKx_jQ6t1BvkSJ2F2mdbqmJbhqfyRs3SNdrNY`.
* Local snapshots under `docs/manuscript/` are gitignored snapshots only. Never edit and re-upload one — `drive_download` fresh before any Drive edit, per the `gdrive-doc-authoring` skill.
* **Co-authored with Clayton Childress.** The manuscript therefore uses the first-person plural ("we argue", "we estimate") throughout, never "I". The `omar-writing-style` skill's sole-authored posture and its "`we` exceeds `I`" warning do not apply here; its other constraints (banned words, no prose colons, sentence-length spread, lexicon) still do.
* **Style pass of 2026-11-28:** the whole finished prose (Introduction, Hypotheses, Data and Methods, Modeling Strategy, Results, Discussion opening) was rewritten into Omar's register and uploaded. Credible intervals were removed from running prose (point estimates only, per the reporting rule), and malformed `P > 0 ≥` notation was replaced by "posterior mass above/below zero exceeding N percent". BACKGROUND, the italic Discussion notes, and the NOTES block remain placeholder scaffolding and were left untouched.
* `scripts/sync_manuscript.R` drives `scripts/sync_manuscript.py`, which must preserve the live document's prose, headings, and citations verbatim; only tables and figure blocks are injected at their anchors. Typography and OpenXML details live in the script and the `gdrive-doc-authoring` skill, not here.

## 8. Cluster

Hoffman2 is migrating to the OARC Rocky 9 / Slurm cluster (`login.hoffman2.OARC.ucla.edu`); job scripts move from `qsub` to `sbatch`. See global memory for the migration timeline. Existing submission scripts are `scripts/submit_hoffman_*.sh`.