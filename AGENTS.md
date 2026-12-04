# Project Memory: Cuisine Authenticity, Consensus, and Taste

**Project:** `cuisine-authenticity` — cuisine authenticity ratings, consensus/contestation, and taste.
Location-scale (discrimination submodel) work was merged in from a companion repo on 2026-11-28.

Session narratives for the 2026-12-02 results reorganization and manuscript edits live in
`logs/2026-12-02_results_reorg.md`; the 2026-12-03 manuscript-editing session (BACKGROUND rewrite,
significance language, heading/italic repair) is logged in `logs/2026-12-02_citation_audit.md`,
which also carries the 2026-12-03 **reporting-register pass** (skill update → manuscript re-edit;
see §10 and §16) and the **interpretation sweep** (Results reworked to report-only; see §11 and §17);
the 2026-12-03 **voice-drift diagnosis and rewrite** is §18, and the **outline-based Results rewrite
+ skill voice-over-rhythm rule** is §19 (evidence: `logs/2026-12-03_results_rewrite.md`); evidence
memos live in `docs/manuscript/reorg/`. This file holds standing rules and current state
only. A pre-trim snapshot of this file is archived at
`docs/manuscript/reorg/archive/AGENTS_full_2026-12-02.md`.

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

The conventions are encoded in the plot scripts (no shared helper), so copy from an existing figure
rather than from memory. In brief: half-eye posterior slabs (`ggdist::stat_halfeye`) at
`.width = c(0.80, 0.95)`, `interval_size_range = c(0.75, 1.9)`, `slab_alpha = 0.15`, `scale = 0.65`
(0.45 when crowded), `+` tick marks for individual-model medians; credibility mapped to both `fill`
and `colour` (blue `#0072B2` / vermillion `#D55E00` / `gray60`, solid `shape = 16`); single centered
legend row; predictors ordered by effect size, most negative at the bottom; random-slope plots facet
into `Consecrated` / `Intermediate` / `Subaltern` strips. Figure files live in `Plots/` — list the
directory, don't trust a hardcoded registry here.

## 5. Location-Scale (Consensus/Contestation) Stream

Three models, separate from and not part of the manuscript's Table 2: `cache/hier_1_baseline.rds` (location only, WAIC 55,310.59, reference), `cache/hier_4_var.rds` (adds `disc`, 53,653.40), `cache/hier_5_var_rs.rds` (random slopes on both submodels, 53,432.63, best). Estimated by `scripts/hier_1_baseline.R`, `scripts/hier_4_var.R`, `scripts/hier_5_var_rs.R`.

Substantive read: higher `disc` means more consensus. Elder-consensus cuisines include Ethiopian, Pakistani, Lebanese, Nigerian; elder-contested include Native American, Mexican, Italian; chef-contested include French, Japanese, Swedish. On demographics, social conservatism and education credibly *decrease* consensus; economic conservatism increases it.

**Numbers come from `cache/location_scale_consensus_summary.csv`** (written by `scripts/extract_location_scale_consensus.R`, 95 rows across `baseline_consensus`, `global_consensus`, `cuisine_consensus_slope`). Every R6 number and Table 3 read off that file — never from memory (a recalled "24%–50%" cuisine-slope range was wrong; the pooled values are 22%–39%).

Gotchas:

* **`brms` random slopes are deviations from the population-level coefficient.** Slope figures must plot net effects (`b_disc_<term> + r_cuisine__disc[cuisine, <term>]`); raw deviations give spurious nulls everywhere.
* **`disc` submodel sign convention: negative = *less* consensus (dispersion).** Social conservatism at −0.309 is a dispersion-*increasing* effect despite the negative sign.
* The `PDF` device drops the `Δ` glyph — figure text uses ASCII `Delta`.
* Both cuisine forests share one `cred_forest()` helper mapping credibility to both `fill` and `colour`.

## 6. Quarto Report

`consensus analysis/consensus-analysis.qmd` renders self-contained (`embed-resources: true`) to `consensus analysis/consensus-analysis.html`. Image paths inside are `../Plots/...` because the report sits one level down. Use Quarto's bundled CLI at `/usr/share/positron/resources/app/quarto/bin`.

§4 embeds `location_scale_waic_comparison.png` and §5 embeds `location_scale_cuisine_forest.png`. Do **not** substitute the 18-model `model_fit_comparison.png` or `cuisine_random_effects.png` — different scale, and the report's Table 1 and §5 prose describe only the three location-scale models.

## 7. Manuscript & Google Drive

* **Doc of record:** Google Doc "Authenticity vs. Conventional Highbrow Restaurant Preferences", id `1qU0OoUbKx_jQ6t1BvkSJ2F2mdbqmJbhqfyRs3SNdrNY`. **As of 2026-12-04 it carries the reconciled R1–R6 Results** (installed from `docs/manuscript/reorg/rewrite/_assembled_results.md` by `scripts/install_results_prose.py`; `modifiedTime` 2026-12-04T15:13:14.785Z), plus the rewritten BACKGROUND and the front matter (front matter + BACKGROUND + H9 + the R1–R6 funnel + Table 3 + Discussion; **187 paragraphs / 48 styled headings / 6 tables / 16 drawings / 32 references**). The former working doc "Results Draft (revised 2026-12-02)" (`1QXsXAkhq0MMYlqkvuaRvHUW5ar6MUjz5`) is retired — edit the manuscript, not the working doc. A pre-replacement copy is at `docs/manuscript/pre-replace-backup-2026-12-02/manuscript-before-results-draft-replace.docx` (gitignored).
* **Installing Results prose into the doc (2026-12-04):** `scripts/install_results_prose.py LIVE.docx OUT.docx` replaces the 29 Results prose paragraphs positionally (the live doc and the rewrite draft have the same 29 Results slots, one per section intro + subsection body) and renames the 5 R3 headings; it writes text via the `w:t` element and normalizes quotes to curly on load. Run it from the repo root, then `format_figures_tables.py` and `bold_captions.py`. The paragraph indices it relies on are `RESULTS_START_H1 = 46` (H1 "Results") and `DISCUSSION_H1 = 140` (H1 "DISCUSSION"); if the front matter grows, update those constants. **Citation guard:** before installing, set-difference the in-text cites of the live Results region against the rewrite; a cite present in the live Results but absent from the rewrite must be re-anchored (Lizardo 2018 was, into the H4 paragraph) or confirmed non-orphaned elsewhere in the doc.
* **Always `drive_download` fresh before every edit.** Omar edits on Drive between uploads, and `drive_update` replaces the whole document, so a stale local copy silently reverts his changes. Read `modifiedTime` via `drive_get(as_id(...))$drive_resource[[1]]$modifiedTime` and compare against the last upload; if newer, derive the edit against the fresh copy only. Never chain uploads off one download.
* **Verify by structure, never bytes — and always count HEADINGS.** Google re-serializes the docx on save, so byte size and SHA always differ. Check paragraph count, heading list, table/drawing/media counts (currently 6 tables / 16 drawings), **and the styled-heading count (48)** on the re-download. **Lesson (2026-12-03):** all Heading 1–4 styles were silently stripped to `normal` on Drive's side between an upload and the next download — paragraph/table/media counts were unchanged, so only the heading count caught it. The structural reference point for a restore is a known-good upload (`bg`-style snapshot); rebuilding from one and replaying later edits is the repair. Run-level formatting (stray `italic=True` on `runs[0]`) was lost/corrupted in the same window — an italic BACKGROUND paragraph and five hypothesis statements had to be romanized back. **These two faults co-occurred after the same upload**, so when one appears, audit both.
* Local snapshots under `docs/manuscript/` are gitignored snapshots only — never edit and re-upload one. Use the `gdrive-doc-authoring` skill for any Drive authoring.
* **Co-authored with Clayton Childress.** The manuscript uses the first-person plural ("we argue", "we estimate") throughout, never "I". The `omar-writing-style` skill's sole-authored posture and its "`we` exceeds `I`" warning do not apply here; its other constraints (banned words, no prose colons, sentence-length spread, lexicon) still do.
* `scripts/sync_manuscript.R` drives `scripts/sync_manuscript.py`, which must preserve the live document's prose, headings, and citations verbatim; only tables and figure blocks are injected at their anchors. Typography and OpenXML details live in the script and the `gdrive-doc-authoring` skill, not here.
* **New in-text citations** — Bourdieu 1984; Bourdieu 1986 (*The Forms of Capital*, the canonical source for the institutionalized/embodied/domestic distinction, added to ¶40 and used for H4); Lizardo 2005 (*Poetics*, `lizardo2005can-0dd`, cited for the global-citizenship item and for H5); Lizardo 2018; Baumann 2022; Desoucey 2016; Chan 2019; Rawlings 2023; Hahl 2017; Newman 2016; Cappeliez & Johnston 2013; Johnston & Baumann 2010; plus the method cites Sobel 1997, Jones & Sobel 2000, Fullerton 2009, Raudenbush 1993. **All of these are in the project's `references.bib`.** The manuscript carries a **References section** (ASA style, **32 entries**) generated programmatically by `scripts/generate_references.py`; regenerate there, never hand-type entries.
* **Added 2026-12-03 (BACKGROUND rewrite):** **DiMaggio, Evans & Bryson 1996** (*AJS* 102(3):690-755, `dimaggioHaveAmericansSocial1996`) for the culture-wars literature; **Gualtieri 2022** (*Poetics* 95:101705, `gualtieriCuisineArtConsidering2022`) for the technique mode; **Wilson & Meiser 2026** (*Cultural Sociology* 20(4):1104-27, `wilsonWhatsAuthenticMe2026`) for relational authenticity. All three added to Zotero, `references.bib`, and the generator. `generate_references.py` now runs every entry through a `curly_quotes()` normalizer, so the source list stays ASCII and the docx output is curly-typography by construction — add new entries with straight quotes.
* **Surgical docx edits via `python-docx`:** the doc fuses each heading and its subsection markers into one paragraph, so target the opening span (write into `runs[0]`, drop the rest) and leave tables/drawings untouched. Insert a figure with `d.part.get_or_add_image(path)` (returns `(rId, Image)`), deep-copy an image+caption paragraph pair, re-point the `<a:blip>` at the new rId, reset `wp:extent`/`a:ext` to the target width at the PNG aspect ratio, update `wp:docPr` id/name, then `heading_el.addprevious(img_el)` and `img_el.addnext(cap_el)`.
* **Table 1 now includes H9.** The doc's Table 1 previously stopped at H8 with the H9 sentence orphaned as prose below the table; fixed 2026-12-02 (H9 row appended, matching `cache/table_hypotheses.md`, orphan paragraph deleted). The hypotheses table is `d.tables[1]` in body order — `d.tables[0]` is the polarization-types table near the top.

### Doc formatting scripts (2026-12-02)

Three idempotent scripts format the live doc; all operate in place on a downloaded copy and are runnable with `python3`:

* `scripts/format_figures_tables.py PATH.docx` — normalizes every table to full text-block width (9360 twips = 6.5" at Letter/1", fixed layout, proportional `tblGrid`/`tcW`) and every figure/caption paragraph to no-first-line-indent (image paragraphs centered).
* `scripts/bold_captions.py PATH.docx` — bolds every table and figure caption.
* `scripts/generate_references.py [--docx PATH]` — renders/appends the ASA References section.
* **Standing doc-formatting rules** (also in the `gdrive-doc-authoring` skill): tables span the full page text-block width; figure image paragraphs are centered with no indent; **table captions are bold and sit above the table, figure captions are bold and sit below the figure**; all quotation marks and apostrophes are **curly** (U+201C/U+201D, U+2018/U+2019) — never straight. Amended the `gdrive-doc-authoring` skill this session to add the full-width-table, no-indent-figure, bold-caption, and curly-quote rules (the single-quote direction rule: U+2018 is opening-only, U+2019 is closing/apostrophe).

## 8. Cluster

Hoffman2 is migrating to the OARC Rocky 9 / Slurm cluster (`login.hoffman2.OARC.ucla.edu`); job scripts move from `qsub` to `sbatch`. See global memory for the migration timeline. Existing submission scripts are `scripts/submit_hoffman_*.sh`.

## 9. Results Structure (plan of record)

The manuscript's results are a six-subsection funnel (R1–R6), rebuilt 2026-12-02:

* **R1 Analytic strategy and model selection** — the 4×2×2 taxonomy, WAIC comparison, pooled cross-specification envelope as the instrument. Anchor: `model_fit_comparison.png`, Table 2.
* **R2 Baseline geography of authenticity (H1)** — cuisine location intercepts pooled across all 18 models → three consecration tiers. `cuisine_random_effects.png`, `cache/cuisine_stability_summary.csv`.
* **R3 Core mechanisms, by hypothesis (H2–H8)** — pooled envelope; `fixed_effects_stability_forest.png`, `cache/fixed_effects_stability_summary.csv`.
* **R4 Where on the scale the mechanisms operate** — midpoint contrasts vs. Category 4 from `cache/midpoint_contrast_draws.rds`; five `{domain}_cs_midpoint_effects.png`.
* **R5 Heterogeneity across the consecration hierarchy (incl. H9)** — net cuisine slopes from `cache/random_slopes_stability_summary.rds`; five `rs_cuisine_slopes_*.png`. Net = population coefficient + cuisine deviation (§5 caveat).
* **R6 Consensus and contestation** — the `disc` submodel, a companion section. Numbers from `cache/location_scale_consensus_summary.csv`; figures `cuisine_variance_baseline.png`, `cuisine_2d_consensus.png`, `consensus_slopes_strip.png`.

Figure numbering: 1 model fit, 2 cuisine geography, 3 pooled envelope, 4 midpoint contrasts (panels a–e), 5 cuisine slopes (panels a–e), 6 consensus by cuisine, 7 consensus-slope strip, 8 joint orientation×consensus space. Tables: 1 hypotheses, 2 model fit, 3 consensus. (The 2026-12-02 renumbering put the strip plot at Figure 7 and the joint space at Figure 8.)

**H9 — Countervailing Conservatism Hypothesis:** where the baseline hierarchy puts a cuisine at the elder pole, social conservatism pulls toward the chef, so the ideological gradient is steepest in the subaltern tier. Formalized 2026-12-02 (HYPOTHESES section, Table 1). The tier claim rests on a **direct contrast** from `cache/random_slopes_draws.rds`: Subaltern − Consecrated = +0.130 [+0.111, +0.149], P>0 = 1.000 (Gelman rule satisfied). The manuscript never states a hypothesis count — "fourteen substantive mechanisms" counts predictors, not hypotheses.

**Superseded values (do not reinstate):** the old draft's social-conservatism Category-7 midpoint contrast (+57%, median +0.45) is wrong; the pooled value is **+155% (+0.94)**. The archived snapshot `docs/manuscript/v2_2026-11-28/manuscript_v2b_orig-front-matter.md` was corrected to match. Network-diversity (cosmo-domain) results use the **pooled** envelope (R5 NA slope +10.1%, Italian +8.8%, R4 Cat-7 +25.7%), not the cosmo-only values (+15.9% / +13.4% / +35.3%) — the pooled figure is the stated instrument and is conservative.

**Local reorg drafts were retired** to `docs/manuscript/reorg/archive/`; they had diverged from the manuscript. **Kept live in `reorg/`:** `results_source_mapping.md` (registry of record), `table3_consensus.md` (regenerable), `H9_reconciliation.md`, `R4_R5_reconciliation.md`.

## 10. Wording & Terminology Standards (in force)

**Significance language: reliability, NOT p-equivalents (adopted 2026-12-03, supersedes the p-equivalent scheme — which itself superseded the posterior-mass phrasing).**

The manuscript reports an estimate's **direction** with "reliably positive/negative/…" and its **magnitude** with flat adjectives ("substantial," "modest"). No p-values, no "equivalent of p < X," no posterior-mass percentages in running prose. The reliability standard is defined **once in ¶52** (Analytic Strategy): "We treat a direction as reliable when at least 95 percent of the posterior mass falls on one side, the same standard that governs the credibility shading in the figures and the reliability counts in Table 3; this is a Bayesian quantity, not a sampling p-value." Table 3's note names the same standard ("reliably signed at the 95 percent level"); `generate_md_tables.R`'s fuller note uses the credibility standard (no p-equivalents). **Retired phrasings (do not reinstate):** the whole p-equivalent apparatus ("equivalent of p < 0.10/0.02/0.01", "its significance ranges from about p < 0.14…"), plus the earlier "N percent of the evidence on the positive/negative side", "the evidence almost entirely on one side", "short of the 0.95 standard we use throughout the paper", "edge of the standard".

**Why the p-equivalents were dropped (2026-12-03):** the `omar-writing-style` skill gained `references/reporting-register.md`, whose convention is to write "statistically significant" in full with the statistic parenthesized inline and to keep *substantial* (magnitude) distinct from *significant* (reliability). That frequentist form does not map onto this Bayesian fit, so the user chose the flat-vocabulary route — direction by "reliably", magnitude by flat adjectives — and dropped the p-equivalents entirely rather than substituting another statistical notation.

**Reporting-register compliance (the register is the authority for methods/results/discussion prose).** Read `references/reporting-register.md` before drafting or revising any results paragraph. Its distinctive pulls, now in force in the manuscript: hypothesis verdicts are framed as **consistency, not adjudication** ("consistent with the hypothesis/expectations", never "the hypothesis holds/validates/is confirmed", never "the data prove", "reject the null"); effect claims are **relational** ("associated with", "related to", "increases", "lower"), never "drives/causes/boosts"; **percentages are spelled out** (no `%`), approximated ("about/roughly"), and compared as ratios/multiples, not differences; **no untested magnitude comparisons** (Gelman rule — an asymmetry claim needs a direct contrast, e.g. ¶22 "The difference between the two coefficients is reliably positive, so the two axes are distinguishable", ¶30 non-distinguishability, ¶71 H9 tier contrast). **Already compliant, do not re-flag:** no `%` signs, no bare "significant", no "confirmed".
**Retired 2026-12-03 (do not reinstate): "We do not test them against one another" and all "we do not test / cannot compare X against Y" disclaimers** (user's explicit instruction: "no need to say things you didn't do"). `test X against Y` and `(we) do not test` are 0/1k in the corpus — the Gelman-rule point is served by *stating the tested contrast*, never by disclaiming its absence. Three clauses removed from the results draft (¶18 setup sentence, ¶26, ¶75); the tested contrasts (¶22, ¶30, ¶71) remain. New `style_check.py` metric *disclaimer of an analysis not performed*.

**Plain-language scheme for the results sections** (translated 2026-12-02):

| Technical | Plain replacement |
|---|---|
| posterior mass above/below zero of at least N% | *(defined once in ¶52 as the reliability standard; not repeated in prose)* |
| essentially full/all posterior mass | *(folded into the ¶52 standard; no in-text percentage)* |
| credibly positive/negative/signed/raising/… | reliably positive/negative/signed/… |
| spans zero / span zero / spanning zero | the interval includes zero (first use) / cannot be distinguished from no effect |
| credible contrast | reliable contrast |
| in discrimination terms; discrimination intercepts | in agreement terms; intercepts |

* **Kept technical by design:** Table 3's "Credibility" header and its 14 cell values (Credibly Positive / Credibly Negative / Spans Zero), and the panel labels. Table furniture, not running prose.
* **Caveat for a reviewer pass:** "reliably" is softer than "credibly," which was doing precise work against the 0.95 standard (now defined in ¶52 and named in the Table 3 note). Consider restoring "credibly" where the standard is invoked.
* **Category vs. step standard:** a *position* on the 7-point scale is a **category** ("at each category", "Category 4"); a *move* between adjacent positions is a **step** ("a step toward the chef", "the six steps"). Retired synonyms: **rung, ladder, transition**. Kept distinct: "midpoint," "pole," "boundary," "anchor," "adjacent category model."
* **No appendix, by decision.** The manuscript's forward reference to "the appendix" was removed; the design is carried by the prose taxonomy and Table 2. If an appendix is ever added, apply the terminology standard to it.
* **Describe each variable as close to its measure as possible (2026-12-03, user's standing principle).** The prose must match what the survey item actually asked, not a loose label. The childhood-arts variable is the worked case: the item is *"During your childhood how frequently did your parents or guardians engage you with the arts?"* (1 = Not At All to 7 = All The Time; `child_arts` → `arts`), so the accurate constructions are **"Respondents whose parents or guardians engaged them with the arts more frequently during childhood"** (first, full mention) and **"childhood arts engagement"** (subsequent short label). **Retired (do not reinstate):** "Respondents who spent childhood in arts activities" (says they were *in* activities, not that parents engaged them, and drops frequency) and **"childhood arts participation"** (implies the respondent participated, not the parents). Check each new variable description against `docs/codebook.qmd` before drafting. The adult-practice variables are frequency-of-activity items and their current wording is accurate: `fancy_restaurant` "Go to a fancy restaurant", `fast_food` "Eat fast food", highbrow arts = museum/gallery/symphony/opera/theater attendance (codebook lines 235–244).
* **Gradient predictors carry their natural direction, in the people (2026-12-03, user's principle).** For a variable with a natural low→high point (income, age, education, SES, status), the direction belongs to the **people**, named with *higher/lower/more/less* — **"People in higher-income households…"**, **"respondents with more education…"** — never a bare abstract noun as the clause subject. **Retired:** "Household income has no effect on the odds of…" (drops the direction and makes the variable the actor) → "People in higher-income households are no more likely to choose categories near the chef pole than the elder pole." The `the effect of income` construction is fine (noun is the object of *of*). Corpus: *people/respondents/those with higher/lower/more/less* 0.056/1k; *the more X … the more likely Y* 0.019/1k; bare gradient noun + has/no 0.00/1k. New `style_check.py` metric *gradient predictor named abstractly* (income/age/education/SES/status as subject of a has/is/no-effect verb). Applied to ¶26 (income + parental education null).
* **Adjacent category model framing:** it is **one of the two standard parameterizations of the ordered-response framework, alongside the cumulative model** — not a "variation on" it. It estimates a separate logit for each of the **six boundaries** between the seven categories (the cumulative model treats those boundaries as arbitrary). This is what makes the strict-vs-relaxed contrast expressible. ¶45 (Modeling Strategy) is written **without an equation**: it states the cumulative/ACAT contrast in words ("estimates the odds that a rating falls above a given threshold" vs. "the odds that a respondent places a cuisine one step higher rather than in the category immediately below"), notes that the model suits a bipolar scale whose midpoint names a genuine stance, and closes with the three variations (category-specific / cuisine-specific / both). The v2 equation-and-τ_k version is preserved in `docs/manuscript/v2_2026-11-28/manuscript_v2.md` (with the retired "a variation on" wording) if a reviewer wants the formal quantity. Method cites: `sobel1997modeling-4ff` (Sobel 1997, primary), `jones2000modeling-21a` (Jones & Sobel 2000), `fullerton2009conceptual-bed` (Fullerton 2009, general reference).

## 11. Prose Auditing (standing method)

* **"Empty prose" is the recurring complaint** — sentences that announce a section's status instead of asserting something falsifiable. Canonical example cut: *"The first question is descriptive, and it settles the terrain on which every later mechanism operates."*
* **Anti-drift audits (2026-12-03).** Deslop/style checks are one-sided and ratchet prose toward a flat mean; run `voice_drift_check.py` (rhythm) and `voice_feature_audit.py` (voice features) after every revision pass. Thresholds are corpus p10; a flag is a prompt to look, not a verdict. **Full rules in the global user memory ("Anti-drift tooling") and the skill's `SKILL.md`.** See §18 for the diagnosis of this manuscript and the five-section rewrite attempt. **Voice outranks rhythm (2026-12-03, §19):** when a rhythm metric and a voice feature conflict, follow the voice audit and let the rhythm metric sit below its floor — never add content the argument does not need to move a number. A clean rhythm report is not a completion criterion; the voice audit is.
* **No variable-as-agent sentences in Results (2026-12-03, user's explicit rule).** A variable must not be the grammatical subject of an action, and neither the person- nor property-subject form takes an action verb. Write either **the effect of** the variable ("The effect of education has the same shape as that of social conservatism") or the **people** who hold the property. Also banned: "is the empirical content of" (never his phrasing). This is a distinct species from the framing layer below and applies to every results sentence.
  * **Person subject takes a STATE verb, not an action verb (2026-12-03).** "Social conservatives raise the odds" is wrong even though the subject is people, because *raise* is an action. Correct: "social conservatives **have** higher odds of selecting categories closer to the chef pole." The corpus idiom is **"are more / less likely to …"** (more likely 1.1/1k, less likely 0.3/1k).
  * **Property/coefficient subject: "has a positive/negative effect on the odds of …"**, or the change frame "as X increases, the odds … increase."
  * **Never "raise/lower the odds" or "…the rating/agreement."** Measured: "raise/lower the odds" **0.005/1k** (1 hit in 205k), "…the rating/agreement" 0.00/1k — not his phrasing. **"raise/lower the probability/likelihood/chances" is fine** (0.09/1k, legitimate). Now a `style_check.py` metric, *effect-verb (raise/lower the odds)*.
  * **Locative veto (2026-12-03).** Do not use *sit / fall / lie / occupy* to place a variable, its effect, or an estimate at a level or in a region ("the credential falls in the professional region"; "the median sits close to the bar"). Use *is* / *is located at* / *higher* / *lower*. **Scope:** *fall* is fine when a **person or case lands in a class** ("respondents fall into the tolerant group"; "genres fall on the highbrow clusters") and in the idioms "falls short of" / "falls on one side" — the ban is only on locating a variable/effect/estimate. Measured: locative *sits* 0.00/1k, *lies* 0.005/1k, *occupies* 0.01/1k. `style_check.py` metric: *locative placement (sit/fall/lie/occupy)*.
  * **Sign-stability jargon (2026-12-03).** "keeps its sign across the specifications" is coefficient language he does not use ("keep(s) its sign" 0.00/1k; "sign" 0.024/1k, incidental). His stability vocabulary: **"consistent"** (0.72/1k), **"across all models"** (0.16/1k), **"in the same way"** (0.18/1k). `style_check.py`: *sign-stability jargon*.
  * **Dependency idioms (2026-12-03).** "turns on / hinges on / rests on / pivots on / boils down to / carries the weight" are all ≈0/1k. State what a hypothesis **expects / predicts / concerns / is about**. `style_check.py`: *dependency idiom (turns/hinges/rests on)*.
  * **No methodological meta-commentary (2026-12-03).** Do not narrate the method of a test or defend an estimate with an abstraction ("is itself a tested quantity"; "a property of the data rather than a reading off two separate intervals"; "is a matter of"). State the comparison plainly, then the verdict ("the coefficients are not statistically distinguishable"). A short genuine caveat ("we do not test them against one another") is fine. `style_check.py`: *methodological meta-commentary*.
  * **No relation-word summaries of a pair of effects (2026-12-03).** Name each effect; do not summarize with "runs opposite / the opposite shape / have similar effects / the same shape as" (all ≈0/1k). His form is **"while X …, Y …"** (1.3/1k) with each effect stated. `style_check.py`: *relation-word summary*.
  * **No hedged significance (2026-12-03).** "clears the bar / threshold", "close to the bar", "suggestive rather than established", "is unrelated to", "indistinguishable from no effect" are ≈0/1k. State it plainly: **"the effect is reliable in some specifications and not in others."** `style_check.py`: *hedged significance*.
  * **Always name the outcome of "odds" (2026-12-03).** Never a bare "have lower odds" — always "lower odds **of selecting categories closer to the chef pole**" (or "odds of the same"). `style_check.py`: *bare odds (no outcome named)*.
  * **Null results: state the null, no size (2026-12-03).** "has no effect on the odds of choosing categories near the chef pole compared to the elder pole" — do **not** attach a magnitude to a non-result ("indistinguishable from no effect at about three percent lower"). **"parental education"**, never "education of one's parents" / "parent's education". `style_check.py`: *null with a size*.
  * **A construct does not travel a route or carry a signal (2026-12-03).** A variable is a *measure of a construct*, and the construct's effect shows up in one measure rather than another. Retired: **"Cosmopolitanism enters through the network rather than through the identity"** (construct-as-actor; *enters through* 0/1k), "the measure carries the association", "only gestures toward" (*carries the effect/association* 0.000/1k, *gestures toward* 0/1k). Write "Both measures of cosmopolitanism point in the same direction" (*points toward/in* 0.294/1k is attested) and then state each measure's estimate. An effect also does not "carry a contrast" or "register a movement" — "the effect has no chef-pole contrast". `style_check.py`: *construct as a route/conveyance*.
  * **Control variables are "characteristics," never "anchors"; effects do not "land" (2026-12-03).** His term for the sociodemographic controls is **characteristics / variables / predictors / composition** (*anchor* for a variable 0/1k — corpus uses it only metaphorically), and they are anchored to the **people**: **"respondents' sociodemographic characteristics"**, not "the sociodemographic characteristics". Retired: **"the sociodemographic anchors"** → "respondents' sociodemographic characteristics"; **"the sociodemographic anchors land where the scale's construction would lead one to expect"** → "respondents' sociodemographic characteristics relate to the authenticity judgment in the expected directions"; **"we report them as characteristics rather than as findings"** (a false dichotomy — a characteristic estimate is still a finding; the real content is that no hypothesis attaches, so the models include them as controls). *Land* joins sit/fall/lie/occupy in the locative veto (a variable/effect *lands* 0/1k); a **person/case landing in a class is fine** ("respondents land in the highbrow cluster"). `style_check.py`: *anchor as a variable label*, plus *land* added to *locative placement*.
  * **Do not make the standardized unit the subject (2026-12-03).** "Each standard deviation of age is associated with about five percent lower odds" puts the unit, not the people or the direction, in subject position; *per/each standard deviation* is 0/1k in the corpus. Age is framed as **"older/younger respondents"** (0.005/0.009/1k). Correct: "older respondents have lower odds of the same, by about five percent per standard deviation of age" (unit trails as the effect size). `style_check.py`: *standardized unit as subject*.
* **What reads as AI here is the framing layer (2026-12-03, §19).** On the R1–R2 rewrite the user judged the *results reporting* close to voice but flagged the connective/framing sentences ("a contest that one model wins", "the better reading of the scale") — sentences that announce a comparison or instruct how to read. Draft the reporting; treat the per-subsection framing sentences as the highest-risk species and the ones to hand back for the user's redraft.
* **Method:** read paragraph by paragraph, apply the **deletion test** (does the sentence assert something falsifiable?), cut the ones that only announce; then run `deslop_scan.py` / `run_deslop_then_style.sh` to catch surface forms (C11–C15). The C-C-C scheme (context–content–conclusion) *licenses* a bare topic sentence, so it will not catch these — use the deletion test, not C-C-C alone.
* **Judged legitimate (do not cut):** the pooling-method statement, the "average can hide where the push lands" bridge, "This is the test that most of the hypotheses require," genuine transitions to the next question.
* **Audit the live Drive doc's wording** — it diverges from local drafts because the user edits between uploads.
* **Interpretation does not belong in Results (2026-12-03).** R2 ¶57 was cut first (three interpretive sentences, e.g. "These traditions' excellence is already institutionalized in formal technique…"), then **the whole of Results was swept** — 16 more cuts across 14 paragraphs in R3–R5 (¶62, 64×2, 66, 68, 70, 72, 78, 82, 84, 86, 100×2, 104, 106). Results now reports estimates plus the stability/specification claims only; the interpretation lives in the Discussion. Test per sentence: does it *report where an estimate lands* (keep) or *read a meaning out of it / explain why* (cut). **Kept as borderline/methodological:** ¶80 "The institutional credential shows its effect at the chef boundary…"; ¶100 "The gradient is therefore an estimated quantity, not an artifact of two groups of intervals" (Gelman-rule transparency). **Cite relocations:** Hahl 2017 + Newman 2016 → Discussion ¶141; Cappeliez & Johnston 2013 (was cited only in the two cut ¶70/¶86 sentences) → ¶142. No orphans; all reference-list entries live. Evidence: `logs/2026-12-02_citation_audit.md`. **Watch for the same species in any future results revision** — sentences that read a *meaning* out of an estimate rather than stating the estimate.
* **R6 was swept too (2026-12-03).** Consensus and Contestation (¶117–139) got the same report-vs-interpret test: cut the ¶120 restatement, ¶122 joint-space interpretation, ¶124's untested cross-model comparison (**Gelman rule**: "even sharper than on location") + "contested consensus" gloss, ¶126's "spread matters for interpretation" + orientation/consensus synthesis, and rebuilt ¶137 ("Reading the Two Dimensions Together") as reporting-only. Kept the ¶118 construct set-up. Desoucey 2016 / Chan 2019 / Rawlings 2023 re-anchored locally in ¶118/¶137.
* **Results subsection headings are flat topic labels, not finding-names (2026-12-03).** R4's five H3s were flattened to the uniform set "Domain across the Category Contrasts (Hx)" (¶77, 79, 81, 83, 85 — replacing "Escalation and Compression", "Institutional Climb and an Inherited Muting", "A Two-Sided Push", "The Continuum Validated from the Elder Side", "A Lean Without an Escalation"; tags added to match R3: H2/H3, H4/H6, H7, H8, H5). R5's were flattened to "<topic> across Cuisines" (¶99 "Social Conservatism across Cuisines (H9)", ¶101 "Education across Cuisines", ¶103 "Practices and Dispositions across Cuisines", ¶105 "Cosmopolitan Capital across Cuisines"). R6's four topic H3s (¶119, 121, 123, 125) plus "Reading the Two Dimensions Together" (¶136) are descriptive and stand. **R3's six H3s flattened 2026-12-03 (rewrite):** "Political Ideology: Differentiation and Asymmetry" → **"Ideology (H2, H3)"**, "Cultural Capital: The Dual Mechanism and Its Limits" → **"Cultural Capital (H4, H6)"**, "Behavioral Dining Practices and Active Cultural Consumption" → **"Dining Practices and Cultural Consumption (H7)"**, "Bourdieu Taste Dispositions and the Authenticity Continuum" → **"Taste Dispositions (H8)"**, "Cosmopolitan Capital and Bridging Social Networks" → **"Cosmopolitan Capital (H5)"**; "Respondents' Sociodemographic Characteristics" was already a flat label. The vocabulary now aligns across R3/R4/R5 (Ideology, Cultural Capital, Dining Practices, Taste Dispositions, Cosmopolitan Capital). The two H2s stay descriptive. **Keep new Results headings topic-shaped** — no finding, verdict, or metaphor in a heading.

## 12. Figure & Table Generation

**Every figure and table has a dedicated, accurate script.** Registry of record:
`docs/manuscript/reorg/results_source_mapping.md` — it maps each Results subsection to its figure
file(s), cached summary, and generating script, and lists the unused artifacts. Read it before
asserting which script produces which artifact; do not maintain a parallel list here. The plot
scripts (`generate_plots.R` sourcing `extract_fixed_effects_stability.R`,
`extract_random_slopes_stability.R`, `generate_novel_midpoint_contrasts.R`; and
`generate_location_scale_plots.R`; plus `plot_consensus_slopes_strip.R`) are the source for both the
figure list and the §4 style conventions.

**Tables are fully programmatic.** `scripts/generate_md_tables.R` writes all three: Table 2 from `cache/full_model_fit_comparison.csv` (derive M1–M18 labels, WAIC, ΔWAIC via `case_when` on Domain × Threshold × Random_Effects — the column is `Random_Effects`, **not** `RE`); Table 1 as a `tibble()` of hypothesis number/name/summary; Table 3 (section 3) from `cache/location_scale_consensus_summary.csv`, writing `docs/manuscript/reorg/table3_consensus.md`. Table 3 deliberately shows Panel A/B at the CSV's native 3-decimal precision and uses a **Spread (IQR)** column in place of a Direction column (four of five predictors are one-directional, so a direction label only restated the sign). Standing global rule: **every table must be generated programmatically from model outputs or data — hardcoded markdown is not allowed.**

**Figure 7 strip plot notes:** `plot_consensus_slopes_strip.R` plots the 15 cuisine-specific net slopes per predictor from the same CSV as Table 3 Panel C, so they cannot drift. It uses a **beeswarm** (`ggdist::geom_dots(layout = "swarm")`), not jitter (economic conservatism spans ~1 point, social ~4 — jitter stacks illegibly). `dotsize` must be set explicitly (0.9 filled / 0.72 hollow) or dense rows shrink to specks. No grey IQR band (the swarm's spread is the visual; the IQR stays as right-edge annotation).

## 13. Still To Do Before Submission

* **BACKGROUND rewritten 2026-12-03** (was placeholder scaffolding) — now six paragraphs: section intro; culture-wars → DiMaggio, Evans & Bryson 1996; the what-people-like literature (Bourdieu, Bryson, Peterson & Kern, Chan); the what→how shift; the two modes (Gualtieri 2022, Leschziner 2015, Wilson & Meiser 2026); political segmentation. The scaffolding markers ("Section #1/2/3:"), notes-to-self, and the bare citation URL are gone.
* **INTRODUCTION ¶2 still carries a `(Framing general theory)` note-to-self** and is the last scaffolding remnant in the front matter; needs a clean pass against the new BACKGROUND.
* **¶16 (the H9 hypothesis paragraph in HYPOTHESES) still carries a stray trailing `## Forms of Capital` marker** — an artifact, remove it.
* **Italic Discussion notes and the NOTES block are still placeholder scaffolding** (NOTES heading romanized 2026-12-03 to match the other H1s; note bodies remain italic, per §7).
* Open decision: whether the per-panel captions ("Figure 4a. …", "Figure 5a. …") should be consolidated into single figure captions per target-journal style. Also open: the figure/panel caption labels (¶88–131) are currently **italic-bold**; if the target journal sets captions bold-only, strip the italic.
* **¶137 structural question — RESOLVED 2026-12-04.** "Reading the Two Dimensions Together" is now a short reporting-only paragraph ("Taken together, the two dimensions separate the cuisines along lines that the location hierarchy alone would not predict …", 37 words) that closes on the Figure 8 pointer; it stands as written. (Was: three sentences under an H3 that promised more synthesis.)
* "reliably" is softer than "credibly" — consider restoring "credibly" where the 0.95 standard is invoked (the standard is now carried by the ¶52 reliability definition; see §10).
* Clayton Childress is to be notified of the results-draft promotion separately by the user.
* Decided 2026-12-02: the ¶37 cuisine-authenticity DV scale construction was left uncited by choice (audit recommendation was medium-priority; not actioned). The ¶41 (H4 cultural capital) and ¶45 (taste dispositions) measurement cites were added — see §7.

## 14. Session Log (2026-12-02, manuscript editing)

Chronological record of the 2026-12-02 Drive-editing session:

* Added **Lizardo 2005** (`lizardo2005can-0dd`, *Poetics*) in two places: as a measurement precedent for the global-citizenship item (¶46 Cosmopolitan Capital) and as theory support for H5 (¶25).
* Built the manuscript's **References section** (ASA style, 27 entries at the time) via `scripts/generate_references.py`; appended to the doc as a Heading 1 "References" with hanging-indent entries.
* Audited measurement paragraphs for under-citation (`logs/2026-12-02_citation_audit.md`); added **Bourdieu 1986** to ¶40 (the institutionalized/embodied distinction) and **Johnston & Baumann 2010** to ¶44 (the exotic/authentic–conventional/familiar axis). Added Bourdieu 1986 to the References (28 entries total).
* Formatted figures/tables: all 6 tables to full text-block width; all figure paragraphs centered/no-indent; all 19 captions bolded (tables above, figures below).
* Appended the **H9 row** to Table 1 and deleted the orphaned H9 prose paragraph.
* Prose pass: replaced "schematized toward" with "classified as belonging to" in ¶19 (H1); fixed a set of wordy locutions (¶23, 69, 105, 107, 125, 144, 148) including the "chief"→"chef" typo.
* Normalized all straight quotation marks/apostrophes in the References to curly; fixed an unbalanced double quote in ¶166 (Bürkner 2018). Doc now has 0 straight marks, 45/45 balanced doubles.
* Amended the `gdrive-doc-authoring` skill: full-width tables, no-first-line-indent inline figures, bold-caption placement, curly quotes.

## 15. Session Log (2026-12-03, manuscript editing)

Chronological record of the 2026-12-03 Drive-editing session (evidence: `logs/2026-12-02_citation_audit.md`, appended through the session):

* **Leschziner 2015** (`leschziner2015chefs-771`) added in-text at ¶11 (technique mode) and ¶65 (H1 hierarchy); added to the generator (References now 29). Patched `generate_references.py` with a `curly_quotes()` output normalizer so the source list stays ASCII and the docx is always curly-typography.
* **¶65 (H1 three-tier paragraph)** rewritten: cut the self-referential opener ("is the empirical content of…") and the meta-clause ("lets us ask whether that dependence is real"); added the composite-average point (a pooled estimate averages over cuisines the baseline places at opposite ends — motivates R5) and the midpoint-block interpretation (the six unresolved cuisines are genuinely contested).
* **¶64** rewritten for symmetric pole interpretation (elder pole got an interpretation matching the chef pole's); fixed a subaltern evidence figure (Pakistani min 0.95975 < 0.96, so "at least 95 percent"); all odds ratios verified against `cache/cuisine_stability_summary.csv`.
* **Prose-colon fixes** (¶73, ¶87, ¶148) after a style-check pass; the two remaining colon FAILs were the BACKGROUND scaffolding markers.
* **BACKGROUND rewritten** (scaffolding → six finished paragraphs); **DiMaggio, Evans & Bryson 1996, Gualtieri 2022, Wilson & Meiser 2026** added (Zotero + `references.bib` + generator; References now 32).
* **¶45 (adjacent-category)** tightened without equations; added the midpoint-suitability sentence.
* **Heading-style loss and restore:** all Heading 1–4 styles stripped to `normal` on Drive's side (see §7); restored from the last known-good upload (`bg`-style), then replaying the ACAT/midpoint edits. Post-upload re-download confirmed 48 headings persisted.
* **Stray italics cleared** on the BACKGROUND paragraph and five hypothesis statements (¶5, ¶12, ¶14, ¶15, ¶16, ¶22) and the NOTES heading, all from explicit `italic=True` on `runs[0]`.
* **Significance language migrated to p-value equivalents** (see §10): posterior-mass phrasing → one-sided posterior probability → two-sided p-equivalent, defined once in ¶52 with a Bayesian-not-sampling caveat; 12 paragraphs converted; Table 3 note updated in `generate_md_tables.R` and regenerated. *(Superseded the same day by the reporting-register pass, §16.)*

## 16. Session Log (2026-12-03, reporting-register pass)

The `omar-writing-style` skill gained `references/reporting-register.md` (methods/results/discussion reporting conventions, measured on ~159k words of the empirical sub-corpora). The user asked for a register style-check and manuscript update. **The register is now the authority for results-drafting prose** — read it before any results revision (see §10 for the compliance summary).

Chronological record (evidence: `logs/2026-12-02_citation_audit.md`, appended through the session):

* **Audit of the live Drive doc** against the register's do/don't table. Already compliant: no `%` signs, no bare "significant", no "confirmed"/"proven"/"reject the null", relational effect verbs, approximated percentages compared as ratios, direct tests for the H3 and H9 contrasts. Flagged: 5 verdict-framing adjudications, 2 flat-adjective slips, 12 p-equivalent clauses.
* **Decision (user, via AskUser):** full reporting-register pass; **switch off the p-equivalent scheme** — direction carried by "reliably", magnitude by flat adjectives including "substantial". (Register's frequentist "statistically significant (t = …)" form was read as not applicable to a Bayesian fit.)
* **20 replacements across 14 paragraphs.** ¶52 definition rewritten to the 95 percent posterior-mass reliability standard; all 12 body `equivalent of p < X` clauses removed. Verdict reframes: ¶62 "Both ideology hypotheses hold" → "consistent with both hypotheses"; ¶64 "as H4 predicts, though the adult component carries less weight than the childhood component" → "consistent with H4; estimates of similar order, and we do not test them against one another" (Gelman rule); ¶64 "rather than confirming it as a difference" → "rather than treating it as a tested difference"; ¶66 "H7 predicts this difference." → folded into "consistent with … (H7)"; ¶68 "validate the authenticity continuum"/"validates the schema" → "consistent with the authenticity continuum"/"the schema". Adjective fixes: ¶126 "strikingly similar" → "similar"; ¶80 "about 35%/42%" → "roughly 35%/roughly 42%".
* **python-docx gotcha (new):** setting `run.text` on a long single-run paragraph can silently no-op. Edit via the underlying `w:t` element instead — remove existing `w:t` children, append a fresh one with `xml:space="preserve"`, so run properties are preserved. Verify with a `difflib` diff of old vs. new paragraph text before uploading.
* **Verification (structural, §7):** re-downloaded from Drive — 187 paragraphs, 48 headings (8 H1 / 13 H2 / 26 H3 / 1 H4), 6 tables, 16 drawings, curly quotes 43/43 balanced, 0 remaining `equivalent of p` / `p <`. Deslop scan 0 hard hits (1 soft C9 em-dash cluster, pre-existing); style check metrics in range, sole FAIL a section-heading colon (permitted).
* **Deliberately not changed:** Table 3's live note already read "reliably signed at the 95 percent level" (consistent with the new vocabulary); `generate_md_tables.R`'s fuller note uses the credibility standard, not p-equivalents; ¶45 (ACAT) and all measurement prose untouched. **Open tension for a reviewer pass:** the register's "statistically significant (t = …)" prescription has no clean Bayesian analogue, so no numeric significance figure appears in prose at all.

## 17. Session Log (2026-12-03, interpretation sweep)

After the reporting-register pass, four follow-on passes moved interpretation out of Results and flattened headings. Standing rules in §11; evidence in `logs/2026-12-02_citation_audit.md` (appended per pass).

* **R2 ¶57 (user-flagged).** Cut three interpretive sentences (chef-pole "excellence is already institutionalized in formal technique…", the matching subaltern "claim to authenticity that no professional credential can supply", one intermediate clause); kept the reporting-only "The estimates place the traditions most distant from Western haute cuisine closest to that pole". **Relocated Hahl 2017 + Newman 2016** (unique to ¶57) into Discussion ¶141 (the two-schema sentence). ¶57: 1,485 → 1,035 chars.
* **R3–R5 sweep (16 cuts, 14 paragraphs).** ¶62 fiscal-axis reading; ¶64 H6 "schema" clause + parental-education gloss; ¶66 empty closing restatement; ¶68 "constructing authenticity from provenance"; ¶70 magnitude appraisal + cosmopolitan claim; ¶72 outside-literature gender/age aside; ¶78 shape interpretation; ¶82 shape synthesis; ¶84 disposition interpretation; ¶86 "tilts the whole scale gently" block; ¶100 hierarchy-interpretation + "Reading alongside H1" block; ¶104 periphery-disposition gloss; ¶106 "mechanisms that reorganize the hierarchy". Kept (borderline/methods): ¶80 "institutional credential shows its effect at the chef boundary"; ¶100 "an estimated quantity, not an artifact of two groups of intervals". **Relocated Cappeliez & Johnston 2013** (cited only in the cut ¶70/¶86) → Discussion ¶142.
* **R4/R5 heading flattening.** R4 → uniform "Domain across the Category Contrasts (Hx)"; R5 → "<topic> across Cuisines"; R6 H3s and the two H2s stand. See §11 for the full before/after.
* **R6 sweep (¶117–139).** Cut ¶120 restatement, ¶122 joint-space interpretation, ¶124 untested cross-model comparison + "contested consensus", ¶126 "spread matters" + orientation/consensus synthesis; rebuilt ¶137 as reporting-only. Desoucey 2016 / Chan 2019 / Rawlings 2023 re-anchored in ¶118/¶137.
* **R4 hypothesis tags added** (¶77 H2/H3, ¶79 H4/H6, ¶81 H7, ¶83 H8, ¶85 H5) to match R3's convention.
* **Net effect:** Results prose 6,474 → 5,730 words. Each pass verified structurally on re-download (187 paras / 48 headings / 6 tables / 16 drawings; deslop 0 hard hits; style metrics in range; sole FAIL the permitted section-heading colon). **Open structural question:** ¶137 is now only three sentences under an H3 ("Reading the Two Dimensions Together") that promises more synthesis than it delivers — fold into ¶122 or keep as a short closing pointer to Figure 8.

## 18. Session Log (2026-12-03, voice-drift diagnosis and rewrite attempt)

The user reported that the manuscript, faithful to his voice at the start of the results rewrite, had drifted toward robotic/AI-sounding prose across the revision passes. Diagnosis, tooling, and a partial rewrite attempt. **Full tooling documentation lives in the global user memory (`~/.posit/assistant/AGENTS.md`, "Anti-drift tooling"); the skill's `SKILL.md` carries the operating rules.** Evidence: `~/projects/omar-writing-style/logs/2026-12-02_anti-drift-tooling.md`.

**Diagnosis (measured).** Scored the Nov-28 draft against the Dec-2 assembled results: sentence SD 29.6 → 17.2 (−42%), parens/1k 41.7 → 8.6 (−74%), passives/1k 8.6 → 3.5 (−59%). Drift was monotonic across passes (R3 sd 16.8, R5 13.8, R6 14.7). **Cause: `deslop_scan.py` and `style_check.py` are one-sided** (flag too-high only), so "fix every FAIL" ratchets prose toward the mean. This is the mechanical explanation of the user's complaint, and it is now a standing rule (§11 should be read alongside it).

**Manuscript-wide audit (live Drive doc, 2026-12-03T04:34Z download).** The prose body is flat and voice-thin throughout: **36 of 39 scored sections** fall below the sentence-SD floor, and nearly every scored section is THIN on the positive voice features. Worst: all five R4 "Category Contrasts" H3s (parens 0.0, passives 0.0); BACKGROUND (parens 9.1 vs. floor 16.3, concessive 0.0); Modeling Strategy (concessive 0.0). **Key finding: the manuscript's low parenthetical density is genuine drift, not a genre effect** — the corpus uses parentheses at 26.0/1k (theory), 26.7/1k (quant-methods), 20.6/1k (empirical-results), so results prose is *not* parens-thin in his own writing.

**Rewrite attempt (five sections: 05, 07, 20, 24, 31).** Only the rhythm was improved, by merges (section 20 sd 3.8 → 21.6; 24 sd 6.1 → 16.4; 31 sd 5.0 → 12.8). Sections 05 and 07 had no lever and were left at original. **The voice gap was NOT closed** — after calibration the five still fail the voice audit on parens (0–2 vs. floor 16.3) and passives. **Conclusion the user accepted: sentence-scale voice generation is unreliable for an assistant**; micro-edits that move metrics produce surface-feature inflation (dashes, semicolons) without voice. The recommended division of labor is that the user drafts/redrafts and the assistant audits. **The five working files are in the scratch dir and were never uploaded to Drive — the live doc is unchanged by this session.** A one-paragraph BACKGROUND ¶5 voice-rewrite was shown for the user's verdict; no response recorded before the session moved to tooling.

**New standing facts for §11 (prose auditing).** (a) A clean `run_deslop_then_style.sh` report is not sufficient; run the rhythm and voice audits too. (b) All thresholds are corpus p10, not round numbers — validated on 24 published papers (the initial round-number floors flagged a third of his own work). (c) A flag is a prompt to look, not a verdict (~10% base rate per feature). (d) Do not split a flat section's only long sentence — that lowers variance. (e) Parenthetical asides are register-independent in his corpus, so their absence anywhere is drift.

**Still to do (carried forward, unchanged):** the open items in §13, plus the ¶137 structural question in §17, plus the unreviewed BACKGROUND ¶5 rewrite.

## 19. Session Log (2026-12-03, Results rewrite from outline + skill voice-over-rhythm rule)

The user concluded the current manuscript had drifted too far into AI voice to fix by editing, and directed a **full Results rewrite from scratch** off an extracted outline, using the updated `omar-writing-style` skill. Plan: `.posit/assistant/plans/2026-12-03-0741-plan.md`. Evidence log: `logs/2026-12-03_results_rewrite.md`.

* **Outline frozen — `docs/manuscript/reorg/results_outline_2026-12-03.md`.** The claim-level contract for R1–R6 (headings, claims, numbers, figure/table anchors). Read from the live Drive doc (`1qU0OoUbKx_jQ6t1BvkSJ2F2mdbqmJbhqfyRs3SNdrNY`, `modifiedTime` 2026-12-03T04:34:08Z; **187 paras / 48 headings (8 H1 / 13 H2 / 26 H3 / 1 H4) / 6 tables / 16 drawings** — matches the §7 structural reference). **Every number reconciled against the caches**: WAIC (M18 53,934.59 vs M1 55,310.59 = 1,376.0; +376.8), `cuisine_stability_summary.csv`, `fixed_effects_stability_summary.csv`, `midpoint_contrast_draws.rds`, `random_slopes_stability_summary.csv`, `location_scale_consensus_summary.csv`. Two live discrepancies flagged: (1) R4 category labels — the draws file stores **6 contrasts (C1–C6)** vs Category 4, so the prose's "Category 6/7" = C5/C6; (2) superseded strings to keep out ("24–50%", old social Cat-7 "+57%/+0.45", p-equivalents).
* **Voice baseline measured (Results only).** Nov-28 baseline → live: sentence SD **27.7 → 15.7 (−43%)**, parens/1k **33.1 → 10.8 (−67%)**, dashes 0.0 → 2.06, passives 1.65 → 2.57, commas 62.5 → 56.3. Voice-feature audit: **36 of 39 scoreable live sections THIN** (parens floor breach in most); Nov-28 was THIN in 3 of 18, mostly methods enumerations. Confirms the drift is real and quantified; the live Results has lost the parenthetical aside and mid-sentence concession.
* **R1–R2 drafted — `docs/manuscript/reorg/rewrite/R1_R2.md`** (~750 words). Five calibration passes: SD 13.7 → 15.7 (now at floor), parens 10.8 → 13.3, dashes 0 → 2.7, passives 1.4 → 4.0; gate clean (0 deslop hits, 0 style violations). **Parens remain ~3/1k below floor and the sections still audit THIN.** Reproduces the §18 finding: the assistant can move rhythm but not close the voice gap; grinding further would mean inserting asides the claims do not need.
* **User verdict on R1–R2 (the key result).** "Pretty close overall, especially when it comes to discussing results," but flagged the **framing/connective sentences** as the off-voice species — specifically "a contest that one model wins" and "the better reading of the scale." Both rewritten (→ "We evaluate predictive fit across the eighteen specifications…"; → "The relaxed threshold is the better fit…"). **The diagnosis: the user's *results reporting* is close; what reads as AI is the framing layer — sentences that manage the reader (announce a comparison, instruct how to read).** Working division of labor under consideration: assistant drafts the reporting, user vetoes/redrafts the framing, assistant audits. Scope decided: **Results only** (front-matter/Discussion scaffolding deferred); staging in `docs/manuscript/reorg/rewrite/` then Drive. **Open at session end:** whether to proceed assistant-drafts-framing-flagged (option C) or hand the user the outline+skeleton for R3 onward (option B); and whether "defensible estimate" (same framing species) comes out. R3–R6 not yet drafted.
* **Skill updated: voice now outranks rhythm (user's explicit instruction).** Edited `~/.posit/assistant/skills/omar-writing-style/SKILL.md` in four coordinated places: a new **"Priority when rhythm and voice conflict — VOICE WINS"** block at the head of the drift workflow; Guard 1 reframed as a *floor alarm, not a target*; Guard 2 ("voice is the one to fix first"); Guard 4 + the drafting-workflow priority list ("if reaching a rhythm floor needs content the argument does not need, stop and leave the metric below its floor"); and de-slop step 6 (run both audits, voice first). Substance: **a clean rhythm report is no longer a completion criterion; the voice audit is**, and a rhythm floor breach with clean voice features is now the *smaller* defect. No `references/` file stated a conflicting rule. This codifies the R1–R2 lesson — the chunk clears voice structure while landing THIN on parens, and under the new rule it is finished as written, not ground further.

**R3–R6 drafted 2026-12-03 (option C; appended Step 4 in `logs/2026-12-03_results_rewrite.md`).**
User chose (C) — assistant drafts calibrated, flags framing, hands back only sections still THIN after
two passes — and folded ¶137's reporting into ¶122, keeping the H3 as a short Figure 8 pointer.
Working files: `docs/manuscript/reorg/rewrite/{R3,R4,R5,R6}.md`; assembled `_assembled_results.md`.
Section audit (3,430 words): sentence SD 18.6, parens 16.3 (at floor), dashes 1.17, commas 60.6 —
all at/above floor; **passives 3.79 below the 4.8 floor** (the one results-register feature; agentless
passive is where his own results prose generalizes). Gate clean: 0 deslop hits, 0 style violations.
Claim-check framing cuts applied to R1–R6 (cut "Two patterns stand out", the R2 roadmap closer, the
R3 "more consequential" opener, and the R4/R5/R6 trailing synthesis sentences). **Sections still THIN
after calibration** (handed back per C): R3 intro, R4 Ideology H3, R5 Social Conservatism H3.
**Still to do (updated 2026-12-03, after §20):** user's redraft pass on the framing layer / THIN
sections; install the accepted Results into the Drive doc (plan Step 5); the open items in §13; the
unreviewed BACKGROUND ¶5 rewrite.

## 20. Session Log (2026-12-03, voice-driven revision of R1–R6 + skill rule-building)

Continuation of §19. The user reviewed the assembled draft (`docs/manuscript/reorg/rewrite/_assembled_results.md`)
and drove a round of voice corrections, each of which was then **built into the `omar-writing-style`
skill** as a measured, checked rule. Evidence: `~/projects/omar-writing-style/logs/2026-12-03_variable-as-agent-rule.md`.

**The corrections the user made (all now skill rules — see §11 for the full set):**
1. **Variable-as-agent veto.** "Education acts where social conservatism does", "The sociodemographic
   controls sit where…", "is the empirical content of" — rejected.
2. **Person subject needs a state verb, not an action verb.** "Social conservatives raise the odds"
   rejected; correct form "social conservatives **have** higher odds of selecting categories closer
   to the chef pole," or the corpus idiom "**are more likely to** …".
3. **"sit" entirely vetoed** ("I'd never say it"), and **"fall" scoped** — fine for a person/case
   landing in a class, banned for locating a variable/effect/estimate.
4. **"raise/lower the odds" vetoed** (0.005/1k in his corpus); use "effect on the odds of …" or
   "more/less likely to …". "raise/lower the probability/likelihood/chances" is fine (0.09/1k).
5. **"keeps its sign" vetoed** — coefficient jargon; use "consistent across all models".
6. **"turns on" vetoed** — a hypothesis "expects/predicts/concerns" its axis.
7. **Meta-commentary and relation-word summaries vetoed** — "is itself a tested quantity" and
   "runs opposite / the same shape as" (name each effect instead).
8. **Hedged significance vetoed** — "clears the bar / suggestive rather than established" →
   "reliable in some specifications and not in others".
9. **Bare odds vetoed** — always "odds of selecting categories closer to the chef pole".
10. **Nulls stated plainly, no size** — "has no effect on the odds of …", never a magnitude for a
    non-result; "parental education", not "education of one's parents".
11. **Voice and content over rhythm** (standing instruction): rhythm metrics are a *diagnostic/floor
    alarm*, not a goal; a clean rhythm report is never a completion criterion.

**Skill artifacts built (all in `~/.posit/assistant/skills/omar-writing-style/`):**
- `scripts/style_check.py` — **ten new WARN metrics**, each scoped so legitimate forms are not
  flagged and each corpus-validated (≈0/1k across quant_methods / pre2018_empirical / methods):
  *variable-as-agent load* · *locative placement (sit/fall/lie/occupy)* · *effect-verb (raise/lower
  the odds)* · *sign-stability jargon* · *dependency idiom (turns/hinges/rests on)* · *methodological
  meta-commentary* · *relation-word summary* · *hedged significance* · *bare odds (no outcome named)* ·
  *null with a size*. Helpers `_var_agent_hits` / `_locative_hits` / `_effect_verb_hits`; pattern
  constants `SIGN_JARGON` / `DEP_IDIOM` / `META_COMMENTARY` / `REL_SUMMARY` / `SIG_HEDGE` /
  `BARE_ODDS` / `NULL_WITH_SIZE`. Backups `style_check.py.bak-2026-12-03{a–h}`.
- `references/reporting-register.md` — new sections **§3b** (naming the variable), **§3c** (reporting
  an effect), **§3d** (stability across models), **§3e** (report the comparison, not commentary),
  **§3f** (state each effect), **§3g** (no hedged significance), **§3h** (name the outcome of "odds"),
  **§3i** (nulls stated plainly).
- `references/lexicon.md` **§9b** — the substitution table for all the vetoed forms.
- `SKILL.md` — two new non-negotiable bullets (variable-as-agent; effect-verb) and the priority block
  retitled **"Priority order — VOICE AND CONTENT FIRST, rhythm last"** (reframed from a tie-breaker to
  a stated hierarchy, reinforced in five places).

**Draft edits (six rounds):** R2 intercept ("roughly doubles the odds" → "has a positive effect on the
odds of … of roughly a hundred percent"); R3 all person subjects → "have higher/lower odds of selecting
categories closer to the chef pole"; locative, effect-verb, sign, dependency, meta-commentary,
relation-word, hedged-significance, bare-odds, and null-with-size forms all rebuilt across R1–R6; the
H6 null sentence recast to "Household income has no effect on the odds of choosing categories near the
chef pole compared to the elder pole, and parental education has none either." Final audit
(`_assembled_results.md`, 3,445 words): **0 deslop hits, 0 style violations**; all ten voice metrics
under ceiling (variable-as-agent 1.2 the only non-zero); SD ~21. **Nothing uploaded to Drive** —
`_assembled_results.md` and the `{R1_R2,R3,R4,R5,R6}.md` chunks are working files only. *(Superseded
2026-12-04: the accepted Results was installed into the live doc — see §21 and §7.)*

**Standing lesson:** the user's voice corrections here were all *lexical-construction* rules, not
rhythm, and each is now machine-checkable. The pattern to reuse — when the user rejects a sentence,
measure the construction against the empirical subcorpora, and if it is near-absent, add it as a
`style_check.py` rule (WARN, corpus-validated for a low false-positive rate) rather than fixing the
instance only. Evidence log: `~/projects/omar-writing-style/logs/2026-12-03_variable-as-agent-rule.md`
(six refinements recorded there).

## 21. Session Log (2026-12-03/04, Results install + five new voice rules)

Continuation of §20. The user reviewed the assembled draft, drove a further round of voice
corrections (each built into `omar-writing-style` as a corpus-checked `style_check.py` WARN), then
directed the Results be installed into the Drive doc. **The live doc now carries the reconciled
R1–R6 Results** (`modifiedTime` 2026-12-04T15:13:14.785Z; see §7 for the structural reference and
`scripts/install_results_prose.py`). Evidence: `logs/2026-12-03_results_rewrite.md` (§ "2026-12-04 —
Install").

**Five corrections the user made (all now rules — full text in §11 and the skill):**

1. **Null stated as a sample comparison.** "Economic conservatives are no different from the sample
   as a whole" → state the null plainly ("Economic conservatism has no reliable effect on the odds of
   selecting categories closer to the chef pole"). Corpus: *no different from* 0.009/1k (both
   rhetorical), *the sample as a whole* 0/1k. Rule: *null as a sample comparison*.
2. **Hypothesis as an actor.** "The differentiation hypothesis (H2) expects the fiscal axis … to be
   the one that matters" → **"According to the differentiation hypothesis (H2), the fiscal axis …
   should be the one that matters; instead the effect is on the symbolic axis."** Corpus: hypothesis
   + cognitive verb 0/1k; the H-label form does not occur at all. Rule: *hypothesis as an actor*.
3. **Standardized unit as subject.** "Each standard deviation of age is associated with about five
   percent lower odds" → **"older respondents have lower odds of the same, by about five percent per
   standard deviation of age"** (unit trails as effect size). Rule: *standardized unit as subject*.
4. **"Anchor" / "land" for variables.** "The sociodemographic anchors land where the scale's
   construction would lead one to expect" → **"Respondents' sociodemographic characteristics relate
   to the authenticity judgment in the expected directions."** *anchor* for a variable 0/1k; *land*
   joins sit/fall/lie/occupy in the locative veto. Rules: *anchor as a variable label*; *land* added
   to *locative placement*.
5. **Construct as a route/conveyance.** "Cosmopolitanism enters through the network rather than
   through the identity" / "the bridging measure carries the association … only gestures toward" →
   **"Both measures of cosmopolitanism point in the same direction"** + each measure's estimate.
   Rule: *construct as a route/conveyance*.

**Other changes this session.** (a) **"We do not test them against one another" retired entirely**
(user: "no need to say things you didn't do") — the Gelman-rule point is served by *stating the
tested contrast*, never by disclaiming its absence; three clauses removed (¶18 setup, ¶26, ¶75). Rule:
*disclaimer of an analysis not performed*. (b) **False dichotomy cut**: "we report them as
characteristics rather than as findings" → "No hypothesis concerns these variables; the models
include them as controls." (c) **Childhood-arts variable named to its measure** (§10): the item is
parental engagement frequency, so "childhood arts participation" / "spent childhood in arts
activities" → **"childhood arts engagement"** / "Respondents whose parents or guardians engaged them
with the arts more frequently during childhood". (d) **R3 headings flattened** (§11) to match R4–R6.
(e) **Consistency pass** fixed ¶22 (a restated null), missing blank lines before headings, and
reconciled the chunks (`{R1_R2,R3,R4,R5,R6}.md` regenerated from the assembled draft; round-trip
verified identical).

**Install (plan Step 5).** Fresh `drive_download`; `modifiedTime` matched the last known value (no
user edits to preserve; re-checked 2026-12-04, still unchanged). `scripts/install_results_prose.py`
replaced the 29 Results prose paragraphs positionally + renamed the 5 R3 headings (text via `w:t`;
curly quotes on load); then `format_figures_tables.py` and `bold_captions.py`. **Citation guard
caught one drop** — Lizardo 2018 from the H4 paragraph — re-anchored there. Structural verification
on re-download: 187 paras / 48 headings (8/13/26/1) / 6 tables / 16 drawings / 0 straight quotes /
curly 43-43 / all 29 prose paras byte-match the rewrite. Uploaded; `modifiedTime`
2026-12-04T15:13:14.785Z.

**Still open (carried forward, unchanged):** the §13 items (INTRODUCTION ¶2 note-to-self; ¶16 stray
`## Forms of Capital` marker; italic Discussion notes / NOTES block; per-panel caption consolidation;
"reliably" vs "credibly"); the ¶137 H3 structural question (now three sentences under an H3 that
promises more — fold into ¶122 or keep as a Figure 8 pointer); and the unreviewed BACKGROUND ¶5
rewrite.

**Standing lesson (reinforced).** Every user voice correction this session was again a
*lexical-construction* rule, corpus-validated as ≈0/1k before being added as a WARN. Two tooling
notes: (1) an ungrouped regex alternation (`A|B|C`) binds only the first alternative to a shared
prefix — group it (`(?:A|B|C)`) or the rest match standalone; (2) the `read` tool can return a
**stale editor buffer** rather than disk content when the file is open in the editor — verify against
disk (e.g. `grep`/`md5sum` via bash) before concluding a write failed.
