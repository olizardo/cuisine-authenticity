# Project Memory: Cuisine Authenticity, Consensus, and Taste

**Project:** `cuisine-authenticity` — cuisine authenticity ratings, consensus/contestation, and taste.
Location-scale (discrimination submodel) work was merged in from a companion repo on 2026-11-28.

This file holds standing rules and current state only. Detailed session narratives
(§§14–33, indexed at the end) and evidence memos live in `logs/` and
`docs/manuscript/reorg/`; full pre-trim snapshots are archived at
`docs/manuscript/reorg/archive/AGENTS_full_2026-12-05.md` (before this trim),
`AGENTS_full_2026-12-04.md`, and `AGENTS_full_2026-12-02.md` (pre-trim).

**Verification standard (2026-12-04).** Every number in a results paragraph must be re-derived
from its cache in the same sitting it is written; never carried over from an earlier draft. An
adjacent-category `bcs_v[k]` is the logit for a move from *k* to *k+1*, so its sign reads as
likelihood of moving **up**, not as "the effect at Category *k*". The live ¶64/¶68/¶70 had this
wrong and were repaired 2026-12-05 (§30, §31). The same lesson sits in the `omar-writing-style`
skill: "Before editing results prose: verify the estimate, not just the wording".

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
* **`disc` submodel sign convention: negative = *less* consensus (dispersion).** Social conservatism at −0.309 is a dispersion-*increasing* effect despite the negative sign. **Corrected 2026-12-05:** an earlier version of this note had it backwards; the posterior confirms the genuine-precision reading above (social −0.30 lowers agreement; economic +0.16 raises it).
* The `PDF` device drops the `Δ` glyph — figure text uses ASCII `Delta`.
* Both cuisine forests share one `cred_forest()` helper mapping credibility to both `fill` and `colour`.

## 6. Quarto Report

`consensus analysis/consensus-analysis.qmd` renders self-contained (`embed-resources: true`) to `consensus analysis/consensus-analysis.html`. Image paths inside are `../Plots/...` because the report sits one level down. Use Quarto's bundled CLI at `/usr/share/positron/resources/app/quarto/bin`.

§4 embeds `location_scale_waic_comparison.png` and §5 embeds `location_scale_cuisine_forest.png`. Do **not** substitute the 18-model `model_fit_comparison.png` or `cuisine_random_effects.png` — different scale, and the report's Table 1 and §5 prose describe only the three location-scale models.

## 7. Manuscript & Google Drive

* **Doc of record:** Google Doc "Authenticity vs. Conventional Highbrow Restaurant Preferences", **NEW id `1HXIyF8JxGSkXWqsApVxQezJSzV2I1zGP` (2026-12-05, §37 pipeline rebuild; the old doc `1qU0OoUbKx_jQ6t1BvkSJ2F2mdbqmJbhqfyRs3SNdrNY` was corrupted by Google re-serialization and is archived on Drive as "… (archive 2026-12-05)"). The live doc id is in `docs/manuscript/doc_id.txt` and `.sync_timestamp` carries the last upload's modifiedTime. **As of 2026-12-05 (21:19Z)** it carries the R3/R4 split, R6 merge, figure renumbering (§33), the Discussion summary, **Table 3 retired** (its Panel B/C content is now Figures 8/9) with the agreement forest as Figure 8, all installed by `scripts/mspipeline` (§37), plus **Omar's own merger of the two R4 instrument paragraphs into one** (21:14Z edit; it now opens "In the adjacent category model, the pooled estimate") and the corrected reliability tail (§38). Note the bullet once carried duplicated stale state after repeated edits — keep this sentence describing the LATEST state only. **Structural reference (post-R3-merge): 42 styled headings (8 H1 / 15 H2 / 19 H3 / 0 H4) / 3 tables / 14 drawings / 0 straight quotes; verifier counts derive from `figure_registry.json` and the style census from `heading_registry.json` (rebuilt from the doc 2026-12-05 — the old registry titles had drifted).** The prose paragraph count is not a usable check (Google splits paragraphs on import, so `document.xml` shows ~455 vs python-docx's 188); use `scripts/verify_manuscript.py`, which checks the styles, not the counts. **Figure numbering as of 2026-12-05 (§37): 1 model fit, 2 cuisine geography, 3 stability envelope, 4 R4 region forest, 5 R4 boundary contrast, 6a–6e cuisine slopes, 7 consensus by cuisine, 8 agreement forest (new; Table 3 retired), 9 consensus slopes, 10 joint space. Source of record: `figure_registry.json`.** The 2026-12-04 midpoint panels are gone. The HYPOTHESES rewrite (2026-12-04) replaced ¶11–¶22 and restructured the section from three H2s into four domain blocks; see §24. The active rewrite working files are `docs/manuscript/reorg/rewrite/{R1_R2,R3,R4,R5,R6}.md` and `_assembled_results.md`; the prose-slot anchor list is `scripts/verify_manuscript.py :: SLOT_ANCHORS`. The former working doc "Results Draft (revised 2026-12-02)" (`1QXsXAkhq0MMYlqkvuaRvHUW5ar6MUjz5`) is retired — edit the manuscript, not the working doc. A pre-replacement copy is at `docs/manuscript/pre-replace-backup-2026-12-02/manuscript-before-results-draft-replace.docx` (gitignored).
* **Installing Results prose into the doc (2026-12-04, content-anchored):** `scripts/install_results_prose.py LIVE.docx OUT.docx` replaces the 29 Results prose paragraphs and applies the H5/H7 verb fixes and the R5 heading rename. **Slots are located by their opening words**, not by index: the script finds the H1 "Results" and "DISCUSSION" by text, then resolves each slot from `ANCHORS` (mirrored in `scripts/verify_manuscript.py :: SLOT_ANCHORS`) and refuses to run if an anchor is missing, ambiguous, or out of order. A paragraph inserted anywhere in the document no longer shifts an edit (verified 2026-12-04 by inserting a paragraph before HYPOTHESES). If a slot's opening words are rewritten, update the anchor in both files. Run from the repo root, in this order: `install_results_prose.py` → `fix_manuscript_issues.py` (chief typo, Discussion verbs, curly quotes) → `rebuild_table3.py` (reads `docs/manuscript/reorg/table3_consensus.md`) → `format_figures_tables.py` → `bold_captions.py` → `refresh_figures.py`, then upload and run **`scripts/verify_manuscript.py RE-DOWNLOADED.docx --expect-headings 48`**, which must print ALL CHECKS PASS. **Citation guard:** before installing, set-difference the in-text cites of the live Results region against the rewrite; a cite present in the live Results but absent from the rewrite must be re-anchored (Lizardo 2018 was, into the H4 paragraph) or confirmed non-orphaned elsewhere in the doc.
* **Always `drive_download` fresh before every edit.** Omar edits on Drive between uploads, and `drive_update` replaces the whole document, so a stale local copy silently reverts his changes. Read `modifiedTime` via `drive_get(as_id(...))$drive_resource[[1]]$modifiedTime` and compare against the last upload; if newer, derive the edit against the fresh copy only. Never chain uploads off one download.
* **The gate: `scripts/gate_manuscript.sh CANDIDATE.docx --expect-headings 48` (2026-12-05).** Runs the
  three checks in order and exits nonzero if any fails — (1) the grammar checker
  (`omar-writing-style` skill's `style_grammar.R`, on prose extracted by `scripts/extract_prose.py`
  with `scripts/measures.txt`, diffed against `docs/manuscript/grammar_baseline.tsv` so a NEW
  variable-as-agent construction fails while known ones stay visible); (2) `check_manuscript_claims.py`;
  (3) `verify_manuscript.py`. Run it on the candidate before upload and on the re-download after.
  `docs/manuscript/grammar_baseline.tsv` is **empty as of 2026-12-05** (the eight findings it held
  were fixed by `scripts/fix_grammar_findings.py`, which is now the source of record for ¶15/¶21/¶24/
  ¶123 — no install script held those paragraphs, they had been edited on Drive). Adding a line to the
  baseline is a deliberate act, to be explained in `logs/`.
  Two notes on the checker: it needs the `udpipe` model at `~/.cache/udpipe`, and the script now
  re-adds the user library itself, because this project's renv narrows `.libPaths()` and hides it.
**Verify with `scripts/verify_manuscript.py`, never bytes.** Google re-serializes the docx on save, so byte size and SHA always differ. `python3 scripts/verify_manuscript.py RE-DOWNLOADED.docx --expect-headings N` runs ten checks (heading count and style breakdown — **both now derived from `heading_registry.json`, which must be rebuilt from the doc whenever headings change**, tables, drawings, straight quotes, a stale-string list, the Results slot anchors — **now 25**, and the Table 3 row/grid checks) and exits nonzero on any failure. The live doc is now **4 tables** and **48 headings** (the R6 merge dropped one H3, §33). Google appends a **1-twip junk grid column** to every table on every save; the verifier ignores columns under 100 twips and the `normalize_tables.py` path must not try to "fix" it. **Lesson (2026-12-03):** all Heading 1–4 styles were silently stripped to `normal` on Drive's side between an upload and the next download — paragraph/table/media counts were unchanged, so only the heading count caught it. The structural reference point for a restore is a known-good upload (`bg`-style snapshot); rebuilding from one and replaying later edits is the repair. Run-level formatting (stray `italic=True` on `runs[0]`) was lost/corrupted in the same window — an italic BACKGROUND paragraph and five hypothesis statements had to be romanized back. **These two faults co-occurred after the same upload**, so when one appears, audit both.
* **Post-upload gate:** every upload that changes prose, tables, or figures ends with a fresh `drive_download` and `verify_manuscript.py`. Two uploads in one session are acceptable only when the second fixes a verifier failure; batch everything else into one. (2026-12-04 took two uploads: the Table 3 note style and Google's junk grid column surfaced only on the re-download.)
* Local snapshots under `docs/manuscript/` are gitignored snapshots only — never edit and re-upload one. Use the `gdrive-doc-authoring` skill for any Drive authoring.
* **Co-authored with Clayton Childress.** The manuscript uses the first-person plural ("we argue", "we estimate") throughout, never "I". The `omar-writing-style` skill's sole-authored posture and its "`we` exceeds `I`" warning do not apply here; its other constraints (banned words, no prose colons, sentence-length spread, lexicon) still do.
* **The sync pipeline is `scripts/mspipeline/` (§37; the only sanctioned path).** `sync.py check|build|download|upload|verify|archive-rename` + `steps.py` (seven guarded, idempotent, content-anchored steps) + `docxkit.py` (unit-tested: 18 tests in `test_docxkit.py`) + the two registries `heading_registry.json` / `figure_registry.json`. **Lightweight prose-edit path (2026-12-05):** `scripts/prose_edit.sh ORIGINAL EDITED` runs `sync.py prose-check` (asserts tables/figures/numeric-token multiset unchanged; reports changed paragraphs) → `gate_manuscript.sh --skip-claims` → upload (timestamp guard kept) → re-download verify. Use it only when the edit touches no numbers, tables, or figures; if prose-check fails, fall back to the full gate. Evidence: `logs/2026-12-05_prose_edit_path.md`; converter-quirk evidence: `logs/2026-12-05_converter_roundtrip_test.md`. `sync_manuscript.py/.R`, `rebuild_table3*.py`, `install_*.py`, `place_figures_beside_citation.py`, `move_r6_joint_space.py`, `fix_nova_mono_font.py`, `fix_grammar_findings.py` are all archived under `scripts/archive/` — do not run them; several are destructive on the current document (sync_manuscript.py deleted all drawings and flattened unlisted headings).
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
* **R3 Core mechanisms, by hypothesis (H2–H8)** — pooled magnitude only after the §33 split (the boundary narration moved to R4); `fixed_effects_stability_forest.png`, `cache/fixed_effects_stability_summary.csv`. **Restructured 2026-12-05 (evening): the six H3 headers (Ideology … Sociodemographic Characteristics) are gone; the five mechanism paragraphs merged into ONE paragraph (opener "Across all eighteen specifications", ~430 words, sentences merged verbatim — no connective prose added, so the seams read as parallel reports; Omar may want transitions), and the sociodemographic-controls paragraph stands headerless.** Hypothesis tags now live only in HYPOTHESES and Table 1.
* **R4 Category-Specific Effects (renamed from "Where on the Scale the Mechanisms Operate", Omar's choice, 2026-12-05)** — region-relative change (elder {1,2} / middle {3,4,5} / chef {6,7}) per SD, from `cache/region_relative_summary.csv` (written by `make_r4_region_relative.R`); figure `r4_region_forest.png` (faceted forest, `make_r4_region_forest.R`). **INSTALLED 2026-12-05** by `scripts/install_r4_region.py` (§31). A cell is reliable when every specification's median shares a sign, and the number of specifications differs by domain (10 or 4 — read `n_models` off the CSV; see §29). After the §33 split R4 also carries the boundary-level instrument (the six adjacent-category estimates; Figure 5), with the region view leading and the boundary detail one sentence per domain. Prose source of record is `docs/manuscript/reorg/rewrite/r4_region_prose.md` plus `scripts/install_r3_r4_split.py`. The old midpoint-vs-Category-4 apparatus is retired (§28, §29) — do not reintroduce it.
* **R5 Heterogeneity across the consecration hierarchy (incl. H9)** — net cuisine slopes from `cache/random_slopes_stability_summary.rds`; five `rs_cuisine_slopes_*.png`. Net = population coefficient + cuisine deviation (§5 caveat).
* **R6 Consensus and contestation** — the `disc` submodel, a companion section. Numbers from `cache/location_scale_consensus_summary.csv`; figures `cuisine_variance_baseline.png`, `cuisine_2d_consensus.png`, `consensus_slopes_strip.png`.

Figure numbering (as of 2026-12-05, §37): **1** model fit, **2** cuisine geography, **3** pooled envelope, **4** R4 region forest, **5** R4 boundary contrast, **6a–e** cuisine slopes, **7** consensus by cuisine, **8** agreement forest (Model 4 disc submodel; new — Table 3 retired), **9** consensus-slope strip, **10** joint orientation×consensus space. Tables: 1 hypotheses, 2 model fit. Table 3 no longer exists. Image/prose placement is owned by `scripts/mspipeline` steps.

**H9 — Countervailing Conservatism Hypothesis:** where the baseline hierarchy puts a cuisine at the elder pole, social conservatism pulls toward the chef, so the ideological gradient is steepest in the subaltern tier. Formalized 2026-12-02 (HYPOTHESES section, Table 1). The tier claim rests on a **direct contrast** from `cache/random_slopes_draws.rds`: Subaltern − Consecrated = +0.130 [+0.111, +0.149], P>0 = 1.000 (Gelman rule satisfied). The manuscript never states a hypothesis count — "fourteen substantive mechanisms" counts predictors, not hypotheses.

**Instrument rule (network diversity).** The cosmopolitan measures are reported from the **pooled**
envelope (R5 NA slope +10.1%, Italian +8.8%), not from the cosmo-domain-only fit (+15.9% / +13.4%) —
the pooled figure is the stated instrument and is the conservative one.

**Local reorg drafts were retired** to `docs/manuscript/reorg/archive/`; they had diverged from the manuscript. **Kept live in `reorg/`:** `results_source_mapping.md` (registry of record), `table3_consensus.md` (regenerable), `H9_reconciliation.md`, `R4_R5_reconciliation.md`.

## 10. Wording & Terminology Standards (in force)

**Significance language: reliability, NOT p-equivalents (adopted 2026-12-03, supersedes the p-equivalent scheme — which itself superseded the posterior-mass phrasing).**

The manuscript reports an estimate's **direction** with "reliably positive/negative/…" and its **magnitude** with flat adjectives ("substantial," "modest"). No p-values, no "equivalent of p < X," no posterior-mass percentages in running prose. The reliability standard is defined **once in ¶52** (Analytic Strategy): "We treat a direction as reliable when at least 95 percent of the posterior mass falls on one side, the same standard that governs the credibility shading in the figures and the reliability counts in Table 3; this is a Bayesian quantity, not a sampling p-value." Table 3's note names the same standard ("reliably signed at the 95 percent level"); `generate_md_tables.R`'s fuller note uses the credibility standard (no p-equivalents). **Retired phrasings (do not reinstate):** the whole p-equivalent apparatus ("equivalent of p < 0.10/0.02/0.01", "its significance ranges from about p < 0.14…"), plus the earlier "N percent of the evidence on the positive/negative side", "the evidence almost entirely on one side", "short of the 0.95 standard we use throughout the paper", "edge of the standard".

**Why the p-equivalents were dropped (2026-12-03):** the `omar-writing-style` skill gained `references/reporting-register.md`, whose convention is to write "statistically significant" in full with the statistic parenthesized inline and to keep *substantial* (magnitude) distinct from *significant* (reliability). That frequentist form does not map onto this Bayesian fit, so the user chose the flat-vocabulary route — direction by "reliably", magnitude by flat adjectives — and dropped the p-equivalents entirely rather than substituting another statistical notation.

**Reporting-register compliance (the register is the authority for methods/results/discussion prose).** Read `references/reporting-register.md` before drafting or revising any results paragraph. Its distinctive pulls, now in force in the manuscript: hypothesis verdicts are framed as **consistency, not adjudication** ("consistent with the hypothesis/expectations", never "the hypothesis holds/validates/is confirmed", never "the data prove", "reject the null"); effect claims are **relational** ("associated with", "related to", "increases", "lower"), never "drives/causes/boosts"; **percentages are spelled out** (no `%`), approximated ("about/roughly"), and compared as ratios/multiples, not differences; **no untested magnitude comparisons** (Gelman rule — an asymmetry claim needs a direct contrast, e.g. ¶22 "The difference between the two coefficients is reliably positive, so the two axes are distinguishable", ¶30 non-distinguishability, ¶71 H9 tier contrast). **Already compliant, do not re-flag:** no `%` signs, no bare "significant", no "confirmed". **"Consistent with Hx" attaches to a reported result (2026-12-05, Omar's explicit instruction) — an estimate with a direction and reliability — never to an interpretive gloss ("the scale is socially saturated"). The verdict sentence's subject must be the estimate just reported; the hypothesis's content may follow the colon, but the interpretation does not (that belongs in Discussion).**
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
* **"carriers" is not his word (2026-12-05, Omar's correction).** Do not use *carrier(s)* for mechanisms, predictors, or transmission routes in manuscript prose; the corpus term is *mechanism(s)*.
* **Methods verbiage and figure-construction detail do not go in the main text (2026-12-05, Omar's rule).** Estimator mechanics, figure-construction recipes (averaging draws, interval construction, package/version detail, sampler settings), and the like belong in footnotes or figure/table notes; the main text carries the substantive estimates and the reasoning a reader needs to interpret them. Precedent: the R4 instrument paragraph was split 2026-12-05 — regions, base shares, and reliable-cell counts stay in text; the six-steps estimator, the SD-above-mean construction, the median-of-medians point estimate, the ten-vs-four specification counts, and the range-as-interval reading moved to a note under Figure 4. The claim checker's specification-counts check reads that note (needle "In the adjacent category model, the pooled estimate"); the reliable-counts and base-shares checks read the main-text paragraph (needle "We group the seven response categories"). ¶45/¶47/¶54 got the same treatment the same evening, but as **italic `[Footnote: …]` markers** (Omar converts them to real Word footnotes manually in Docs): ¶45 keeps the estimator + scale-treatment + random-effects sentences with the packages/slabs sentence marked; ¶47 keeps the taxonomy + priors sentence with the versions/draws/convergence sentence marked; ¶54 keeps the reliability standard with the range-construction sentence marked. The marker convention: italic, bracketed, search string "Footnote:" — delete the marker brackets when converting.¶
* **Category vs. step standard:** a *position* on the 7-point scale is a **category** ("at each category", "Category 4"); a *move* between adjacent positions is a **step** ("a step toward the chef", "the six steps"). Retired synonyms: **rung, ladder, transition**. Kept distinct: "midpoint," "pole," "boundary," "anchor," "adjacent category model."
* **No appendix, by decision.** The manuscript's forward reference to "the appendix" was removed; the design is carried by the prose taxonomy and Table 2. If an appendix is ever added, apply the terminology standard to it.
* **Describe each variable as close to its measure as possible (2026-12-03, user's standing principle).** The prose must match what the survey item actually asked, not a loose label. The childhood-arts variable is the worked case: the item is *"During your childhood how frequently did your parents or guardians engage you with the arts?"* (1 = Not At All to 7 = All The Time; `child_arts` → `arts`), so the accurate constructions are **"Respondents whose parents or guardians engaged them with the arts more frequently during childhood"** (first, full mention) and **"childhood arts engagement"** (subsequent short label). **Retired (do not reinstate):** "Respondents who spent childhood in arts activities" (says they were *in* activities, not that parents engaged them, and drops frequency) and **"childhood arts participation"** (implies the respondent participated, not the parents). Check each new variable description against `docs/codebook.qmd` before drafting. The adult-practice variables are frequency-of-activity items and their current wording is accurate: `fancy_restaurant` "Go to a fancy restaurant", `fast_food` "Eat fast food", highbrow arts = museum/gallery/symphony/opera/theater attendance (codebook lines 235–244).
* **Gradient predictors carry their natural direction, in the people (2026-12-03, user's principle).** For a variable with a natural low→high point (income, age, education, SES, status), the direction belongs to the **people**, named with *higher/lower/more/less* — **"People in higher-income households…"**, **"respondents with more education…"** — never a bare abstract noun as the clause subject. **Retired:** "Household income has no effect on the odds of…" (drops the direction and makes the variable the actor) → "People in higher-income households are no more likely to choose categories near the chef pole than the elder pole." The `the effect of income` construction is fine (noun is the object of *of*). Corpus: *people/respondents/those with higher/lower/more/less* 0.056/1k; *the more X … the more likely Y* 0.019/1k; bare gradient noun + has/no 0.00/1k. New `style_check.py` metric *gradient predictor named abstractly* (income/age/education/SES/status as subject of a has/is/no-effect verb). Applied to ¶26 (income + parental education null).
* **Adjacent category model framing:** it is **one of the two standard parameterizations of the ordered-response framework, alongside the cumulative model** — not a "variation on" it. It estimates a separate logit for each of the **six boundaries** between the seven categories (the cumulative model treats those boundaries as arbitrary). This is what makes the strict-vs-relaxed contrast expressible. ¶45 (Modeling Strategy) is written **without an equation**: it states the cumulative/ACAT contrast in words ("estimates the odds that a rating falls above a given threshold" vs. "the odds that a respondent places a cuisine one step higher rather than in the category immediately below"), notes that the model suits a bipolar scale whose midpoint names a genuine stance, and closes with the three variations (category-specific / cuisine-specific / both). The v2 equation-and-τ_k version is preserved in `docs/manuscript/v2_2026-11-28/manuscript_v2.md` (with the retired "a variation on" wording) if a reviewer wants the formal quantity. Method cites: `sobel1997modeling-4ff` (Sobel 1997, primary), `jones2000modeling-21a` (Jones & Sobel 2000), `fullerton2009conceptual-bed` (Fullerton 2009, general reference).

## 11. Prose Auditing (standing method)

* **"Empty prose" is the recurring complaint** — sentences that announce a section's status instead of asserting something falsifiable. Canonical example cut: *"The first question is descriptive, and it settles the terrain on which every later mechanism operates."*
* **Suite 3.0 — metrics removed (2026-12-04, user's explicit instruction).** The user reported that the assistant kept reporting rate metrics (sentence SD, parens/1k, corpus floors, THIN flags) even after the exemplar-first redesign, because the skill still *described* them. **The metric tooling is now physically out of the skill**: `voice_drift_check.py`, `voice_feature_audit.py`, `corpus_lookup.py`, and `run_deslop_then_style.sh` were moved to `~/.posit/assistant/skills/omar-writing-style/legacy/`; `SKILL.md` (145 lines) opens with "Do not run rate-based metrics on prose" and has no floor/band/quota section. `deslop_scan.py` stays (AI tics are lexical, not rates). `style_check.py` is demoted to a lookup tool for specific constructions, explicitly not a checklist. **Evaluating prose is now "read it and say what you see"** — report quoted sentences and plain reasons. This project's standing practice:
  * **No rate metrics in any manuscript audit reply.** Do not report sentence SD, parens/1k, dashes/1k, corpus floors, or THIN counts. Read the section against the anchors and report observations about named sentences.
  * **Sections are reviewed whole, not per script.** The `voice_*` scripts are retired and should not be run going forward; the §18 diagnosis and the §19–§22 tooling history stay as record only.
* **Three of the voice rules are checked by a parser, not a regex (2026-12-05).** Two are
  grammatical — a variable must not be the agent of an agentive verb, and a measure with a direction verb
  should give way to the people form when one exists — and the third is word-order:
  **locative inversion** ("At the professional-chef pole are the consecrated haute cuisines") is now a
  hard rule in the `omar-writing-style` skill's `scripts/style_grammar.R`. Zero instances in the
  sole-authored corpus; the detector is word-order + POS, not dependency, because the tagger parses the
  construction two ways (copula → fronted PP as `nsubj` of the root noun; posture verb → delayed subject
  as `obj`). It catches the two live manuscript sentences ("At the professional-chef pole stand…",
  "At the opposite end sit…"). Implementation lessons: order tokens by integer `token_id` only AFTER
  converting (character sort puts "10" before "2"), and check PP contiguity on content tokens so a
  hyphen inside a compound does not break it. Both rules are checked exactly by
  the `omar-writing-style` skill's `scripts/style_grammar.R` (udpipe + the English EWT model at
  `~/.cache/udpipe`), run through `scripts/gate_manuscript.sh` with `scripts/measures.txt`.
  **`--measures` is required**, because the parse cannot tell a study's measure from a topic noun:
  measured on the 24-file sole-authored corpus, the whole list gives 88 findings, the core list 12, and
  the manuscript with its own measures 7 (all genuine). Two limits are recorded in the skill and the
  script header: the checker is a floor, not a guarantee (the tagger reads a plural-form verb after a
  noun phrase as a noun, so *"Economic conservatism increases agreement"* was invisible to it), and
  errors run both ways (a rewrite that put *rate* after *foods* produced a finding that was not there).
* **Do not chase rate metrics (superseded tooling, rule stands).** Deslop/style checks are one-sided:
they flag the high side and never the low, so "fix every FAIL" ratchets prose toward a flat mean — the
mechanical cause of the 2026-12-03 drift diagnosis (§18). The `voice_*` audit scripts are retired
(§23); never add content the argument does not need in order to move a number. **Voice outranks
rhythm:** a clean rhythm report is not a completion criterion; the voice read is.
* **Name what respondents are choosing, not an internal coordinate (2026-12-04, §30).** The seven categories are one anchor statement plus *lean* and *lean somewhat* toward each pole, so adjacent categories are the same stance at different strength, never two different dishes. Never paraphrase a category as its own preparation, and never write "the boundary between the two elder categories" or "Category 6" without saying what the respondent is endorsing. Prefer "respondents who endorse a traditional family recipe cooked by an elder at home" and "the step into the chef preparation". **Check `docs/codebook.qmd` before paraphrasing any category.**
* **Report effects on people, not on abstract quantities (2026-12-04, user's explicit preference).** This is the register the user approved for R4 and wants in Results generally. The subject is **the people who hold the property** ("People who attend highbrow arts events more often are about 32 percent less likely to rate a cuisine as a traditional, elder-made dish"), and the size is stated **in the same sentence as the direction**. The abstract alternative — making a quantity the subject and moving it — is wrong even when it is technically accurate: "social conservatism gains its mass at the chef region," "social conservatism adds at the chef region," "education adds about 36 percent to the chef region's expected mass," "one standard deviation higher holds more expected mass at the elder region." Retired constructions: *gains its mass*, *adds at the region*, *carries the expected mass*, *one standard deviation higher holds*, *register(s) a gain*. The figure's underlying quantity (a relative change in a region's share) is still what gets reported; the sentence recasts it as a change in how likely the people are to rate a cuisine a particular way. **The method and reliability paragraphs stay abstract by design** — they describe the estimator, not a variable's behavior — but every paragraph that reports an estimate uses the people form.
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
* **Method:** read paragraph by paragraph, apply the **deletion test** (does the sentence assert something falsifiable?), cut the ones that only announce; then run `deslop_scan.py` to catch surface forms (C11–C15). The C-C-C scheme (context–content–conclusion) *licenses* a bare topic sentence, so it will not catch these — use the deletion test, not C-C-C alone.
* **Judged legitimate (do not cut):** the pooling-method statement, the "average can hide where the push lands" bridge, "This is the test that most of the hypotheses require," genuine transitions to the next question.
* **Audit the live Drive doc's wording** — it diverges from local drafts because the user edits between uploads.
* **Interpretation does not belong in Results (2026-12-03).** R2 ¶57 was cut first (three interpretive sentences, e.g. "These traditions' excellence is already institutionalized in formal technique…"), then **the whole of Results was swept** — 16 more cuts across 14 paragraphs in R3–R5 (¶62, 64×2, 66, 68, 70, 72, 78, 82, 84, 86, 100×2, 104, 106). Results now reports estimates plus the stability/specification claims only; the interpretation lives in the Discussion. Test per sentence: does it *report where an estimate lands* (keep) or *read a meaning out of it / explain why* (cut). **Kept as borderline/methodological:** ¶80 "The institutional credential shows its effect at the chef boundary…"; ¶100 "The gradient is therefore an estimated quantity, not an artifact of two groups of intervals" (Gelman-rule transparency). **Cite relocations:** Hahl 2017 + Newman 2016 → Discussion ¶141; Cappeliez & Johnston 2013 (was cited only in the two cut ¶70/¶86 sentences) → ¶142. No orphans; all reference-list entries live. Evidence: `logs/2026-12-02_citation_audit.md`. **Watch for the same species in any future results revision** — sentences that read a *meaning* out of an estimate rather than stating the estimate.
* **R6 was swept too (2026-12-03).** Consensus and Contestation (¶117–139) got the same report-vs-interpret test: cut the ¶120 restatement, ¶122 joint-space interpretation, ¶124's untested cross-model comparison (**Gelman rule**: "even sharper than on location") + "contested consensus" gloss, ¶126's "spread matters for interpretation" + orientation/consensus synthesis, and rebuilt ¶137 ("Reading the Two Dimensions Together") as reporting-only. Kept the ¶118 construct set-up. Desoucey 2016 / Chan 2019 / Rawlings 2023 re-anchored locally in ¶118/¶137.
* **Results subsection headings are flat topic labels, not finding-names (2026-12-03).** The
vocabulary aligns across R3/R4/R5: Ideology, Cultural Capital, Dining Practices, Taste Dispositions,
Cosmopolitan Capital, each tagged with its hypothesis numbers ("Ideology (H2, H3)"). R6's topic H3s
are descriptive. **Keep new Results headings topic-shaped** — no finding, verdict, or metaphor.

## 12. Figure & Table Generation

**Every figure and table has a dedicated, accurate script.** Registry of record:
`docs/manuscript/reorg/results_source_mapping.md` — it maps each Results subsection to its figure
file(s), cached summary, and generating script, and lists the unused artifacts. Read it before
asserting which script produces which artifact; do not maintain a parallel list here. The plot
scripts (`generate_plots.R` sourcing `extract_fixed_effects_stability.R`,
`extract_random_slopes_stability.R`; `generate_location_scale_plots.R`; `plot_consensus_slopes_strip.R`,
`plot_social_economic_contrast.R`; and the R4 pair `make_r4_region_relative.R` → CSV,
`make_r4_region_forest.R` → `r4_region_forest.png`) are the source for both the
figure list and the §4 style conventions. `generate_novel_midpoint_contrasts.R` is archived (§28) and
is not live.

**The two figure registries move together (2026-12-05).** `docs/manuscript/figure_index.md` is the
reader-facing companion to `results_source_mapping.md`: one block per numbered figure giving its
`Plots/` file, the analysis behind it, its script and cache, the hypothesis it answers, and its
position in the doc. **When a figure changes — a script, a cache, a number, or its place in
the section — update both files in the same pass**, and add a row to neither without the other. A
figure added or retired renumbers everything after it, per the §33 numbering (1 model fit, 2 cuisine
geography, 3 stability envelope, 4 R4 region forest, 5 R4 boundary contrast, 6a–6e cuisine slopes,
7 consensus by cuisine, 8 consensus slopes, 9 joint space). The figure-to-file mapping was read off
the live doc's captions and image order, not from a filename convention (6c is the practices panel).

**Contrast sign convention, and one script per contrast (2026-12-05).** Contrasts in this project are
**social minus economic**, so a negative value means social conservatives are less likely to take the
step. `scripts/extract_social_economic_contrast.R` is the single source of record: `run_contrast()`
forms any coefficient pair draw-by-draw and writes `<slug>.csv` / `_pooled.csv` / `_draws.rds` /
`_envelope.csv` (slugs: `social_economic_contrast`, `arts_finedining_contrast`).
`check_manuscript_claims.py` asserts the direction, so a flip fails the suite rather than silently
inverting a sentence. **`scripts/dump_contrast_draws.R` and its `pipe_*` caches were retired
2026-12-05**: they re-derived the social-economic contrast from `hier_meta_relaxed_*.rds` by a second
path, that path had drifted to the opposite sign, and `pipe_individual.csv` had no reader. Archived
copy: `logs/archive/dump_contrast_draws.R.retired-2026-12-05`. The lesson generalizes: when a general
contrast function exists, retire the ad-hoc extractor instead of leaving both, because two
computations of one quantity drift and the prose quotes only magnitudes.

**The agreement-scale contrast is its own family (2026-12-05).** `scripts/extract_consensus_contrast.R`
computes social minus economic on the `disc` submodel of `hier_4_var.rds` and `hier_5_var_rs.rds` and writes
`cache/consensus_social_economic_contrast.csv` / `_marginals.csv` / `_draws.rds`; it also caches `b_social` /
`b_economic`, because the contrast alone cannot say which side is larger. R6's sentence is installed by
`scripts/install_consensus_contrast.py`, which formats the numbers from the cache. `check_manuscript_claims.py`
asserts the direction (p_lt_0 ≥ 0.95 in both models), the opposite signs of the two coefficients, and the
**1.6-times** size ratio. **The `disc` submodel is genuine precision, negative = less agreement** — this
reverses the §5 caveat, which had it backwards (provenance: `b_disc_educ_c` is negative and education is
reported as lowering agreement). The trap: a negative `disc` coefficient and its reciprocal describe the same
move, so a −0.46 contrast reads as "both about 0.6" unless the two are written on the same side. "About 1.6
times the size" is true only when both are expressed as dispersion.

**Table 3 has a generated note (2026-12-05).** `rebuild_table3.py` rebuilds rows but never touched the note, which is how the old "Consensus is the discrimination parameter… positive values indicate greater agreement" wording survived four rebuilds. `scripts/replace_table3_note.py LIVE OUT docs/manuscript/reorg/table3_consensus.md` now writes the note from the table build (curly apostrophes included); run it after every `rebuild_table3.py` + `format_figures_tables.py`. **Panel C's direction label is taken from the slope medians, never the mean of the range endpoints** — the old code averaged min and max and labelled the economic row (+16 to +19) "decreases agreement". Panel B columns are **Spread / Multiplier**, not "Odds change": on a precision submodel the value is a proportional change in a standard deviation.
**`verify_manuscript.py` heading census is case-insensitive (2026-12-05).** Google re-serializes style ids as `heading1`/`Heading3` from save to save; the exact-match key made H1/H3 vanish and "heading styles intact" fail on a sound document. It now keys case-insensitively and asserts 8/15/25/0 explicitly.

**Tables are fully programmatic.** `scripts/generate_md_tables.R` writes all three: Table 2 from `cache/full_model_fit_comparison.csv` (derive M1–M18 labels, WAIC, ΔWAIC via `case_when` on Domain × Threshold × Random_Effects — the column is `Random_Effects`, **not** `RE`); Table 1 as a `tibble()` of hypothesis number/name/summary; Table 3 (section 3) from `cache/location_scale_consensus_summary.csv`, writing `docs/manuscript/reorg/table3_consensus.md`. Table 3 deliberately shows Panel A/B at the CSV's native 3-decimal precision and uses a **Spread (IQR)** column in place of a Direction column (four of five predictors are one-directional, so a direction label only restated the sign). Standing global rule: **every table must be generated programmatically from model outputs or data — hardcoded markdown is not allowed.**

**Install scripts (§31, §33).** All follow the content-anchored pattern (`ANCHORS` = opening words)
and verify by re-reading before returning; each must be followed by `verify_manuscript.py`, and each
requires the mirrored `SLOT_ANCHORS` in `verify_manuscript.py` to be updated in the same commit — the
list fails loudly when anchors drift. Current: `scripts/install_r3_r4_split.py` (the live R3/R4
split: 8 prose slots, R6 H3+paragraph deletion, figure moves and renumbering, quote pass);
`scripts/install_r4_region.py` and `scripts/install_r3_r5_recast.py` (the 2026-12-05 R4 and R3/R5
installs they supersede); `scripts/install_results_prose.py` (the 29 Results slots);
`scripts/install_hypotheses.py` and `scripts/install_core_mechanisms.py` (HYPOTHESES and R3/R5
revision). `scripts/fix_nova_mono_font.py` is the docx-side font attempt (see §13).

**Direct contrasts (added 2026-12-04, §25).** `scripts/extract_social_economic_contrast.R` computes
parsimonious coefficient contrasts draw-by-draw and writes `<slug>.csv`, `<slug>_pooled.csv`,
`<slug>_draws.rds`, and `<slug>_envelope.csv`. Two slugs exist: `social_economic_contrast` (H3) and
`arts_finedining_contrast` (H7). `scripts/plot_social_economic_contrast.R` renders the H3 boundary
figure from `social_economic_contrast_draws.rds`. **Any new "X differs from Y" claim in the
manuscript should route through `run_contrast()` rather than through a comparison of two separate
intervals** — that script's header carries the parameterization rules (strict `b_*`, relaxed
`bcs_*[k]`) and the model-skip logic.

**Figure 7 strip plot notes:** `plot_consensus_slopes_strip.R` plots the 15 cuisine-specific net slopes per predictor from the same CSV as Table 3 Panel C, so they cannot drift. It uses a **beeswarm** (`ggdist::geom_dots(layout = "swarm")`), not jitter (economic conservatism spans ~1 point, social ~4 — jitter stacks illegibly). `dotsize` must be set explicitly (0.9 filled / 0.72 hollow) or dense rows shrink to specks. No grey IQR band (the swarm's spread is the visual; the IQR stays as right-edge annotation).

**Figure legend rule (2026-12-04, §26).** A colour mapped to both `fill` and `colour` draws **two legend keys** unless the second is suppressed; every half-eye figure in this project now sets `guide = "none"` on its colour scale and keeps a single fill legend. A long legend title was being truncated ("Maximum is not the max") because ggplot shortens a wrapping key, so the title sits above the keys (`title.position = "top"`) and the `nrow` limit applies only to the keys. Applies to `extract_fixed_effects_stability.R`, `extract_random_slopes_stability.R`, and `generate_novel_midpoint_contrasts.R`.

### Check scripts: assert on caches, report on prose (2026-12-05)

**The rule.** A verification script may make a hard assertion only about something a machine can read
exactly: a cache value, a reliability status, a count of fits, the presence of a number token in a
paragraph. Anything that depends on parsing English — the *sign* of a change, which predictor a
clause is about, whether a sentence reports a finding or a size — is **reported, never asserted**.
Print the sentence beside the cache value and let the reader judge it. `check_manuscript_claims.py`
follows this: the numeric and status checks are assertions, and the three cells whose sentences defeat
the number matcher sit in `MANUAL_NUMBERS` and print as MANUAL.

**Why.** On 2026-12-05 the R4 claim checker ran long (two dozen edit-and-rerun cycles) because it tried
to infer the sign of a region change from phrasing ("more likely" vs "giving up" vs "the largest
elder-pole move"). Each failure looked one edit away, so there was no natural stopping point. The one
real defect it found — the taste paragraph saying "both about 2 percent" for light/fresh and rich/hearty
at the chef pole, when the cache holds +1.8 and +1.0 — was caught by a **number** comparison, not by
any direction parse. Extraction and judgment are different jobs; keep the judgment in the prose read.

**Working habits that follow.**

* **Budget two attempts per subproblem.** After two failed repairs on the same check, stop and report
  the state with the option to continue. Write the degrade path (report instead of assert) as the
  second attempt, not the tenth.
* **Unit-test the reader before wiring it in.** A small labelled case file — (sentence, expected
  number, expected sign) — run in one pass, exposes the failure modes. Editing a production script and
  re-running the whole suite to move one case is the slowest possible loop and tests the manuscript
  rather than the tool.
* **Assert cache-internal consistency instead.** A value agrees with the summary it came from, a status
  agrees with the per-model medians, a count agrees with the rows present. That work is exact and needs
  no English.
* **Name the limitation in the script header** when a check cannot be made exact, as
  `check_manuscript_claims.py` and `install_r4_instrument.py` both now do.
* **Streaming `print` debug into a production script is the tell** that the design, not the code, is
  wrong.

**Inputs for those checks.** `scripts/export_region_draws.R` writes `cache/region_relative_draws.csv`
(per-model medians from `pole_region_draws.rds`), which is what lets the checker compute a region value
independently of the summary CSV rather than validating one cache against itself. The H3 and H7 blocks
read `cache/social_economic_contrast.csv` and `cache/arts_finedining_contrast.csv` (both written by
`run_contrast()` in `extract_social_economic_contrast.R`): the H3 block asserts −22 percent at boundary
1 and +120 percent at boundary 6 with their posterior mass, the H7 block asserts that the pooled
practices contrast spans zero and that boundaries 2 and 4 are reliably positive while 5 and 6 are
reliably negative. **A needle must be unique to its paragraph** — `find_paragraph` takes the first
match, so a phrase that appears in two paragraphs silently reads the wrong one (the H5 rewrite made
"diverse discussion networks" appear twice and the R3 network-diversity check began reading the
HYPOTHESES paragraph).
**A phrase list can encode an error (2026-12-05).** The R4 cell-count check required the
prose to contain "five of the six" — a wrong number — so the suite passed all day while the
manuscript carried the error. When correcting prose, audit every `phrases=` entry attached to
that paragraph: a required phrase is an assertion about the text, and it keeps asserting after
the text changes. The checker's needles now point at Omar's merged instrument paragraph
("In the adjacent category model, the pooled estimate").

## 13. Open Items Before Submission

* **DISCUSSION is the largest remaining gap.** Two drafted paragraphs plus three italic notes-to-self ("Detachment of cultural and economic capital…", "Why? Could be core personality differences…", "Putting different modes on the same scale…"), and — as of 2026-12-05 17:50Z — a three-paragraph, deliberately number-free summary of the results (¶135–¶137) that **does** now carry the R6 consensus/contestation material and the decoupling result. It still never returns to DiMaggio et al. (the foil set up in BACKGROUND), does not invoke the tested Subaltern−Consecrated contrast (the H9 verdict sentence was cut as duplicative of ¶134), and **reports neither boundary reversal** — the H3 reversal (economic conservatism reliably negative at the chef end) or the H7 trade-off. Both are the paper's most striking unreported results. The H2/H3 consensus-versus-location tension belongs here too, not in HYPOTHESES; the new ¶137 states the location/agreement contrast in words ("the fiscal axis matters for agreement even though it does not matter for location") without the numbers.
* **INTRODUCTION ¶2 note-to-self removed (2026-12-05, first live run of `scripts/prose_edit.sh`; evidence `logs/2026-12-05_prose_edit_path.md`).** The `(Framing general theory)` scaffolding is gone. The unparseable sentence ("adult children are as likely as, or more likely than, their parents to have the same politics…") was replaced the same evening by a claim the models can check — whether taste tracks politics through shared acquisition in childhood households or through shared contemporaneous networks, which the models estimate (H4 vs H6) on the same judgment. The paragraph still needs a clean pass against the BACKGROUND.
* **BACKGROUND paragraph openings are all the same shape.** Four of five paragraphs open by naming a literature ("Research on cultural polarization is at best mixed", "Research on culture has historically focused", "More recent work has shifted", "Recent research has identified"). ¶4 and ¶5 arrive at the same junction twice. "Recent" does triple duty. The relational-authenticity definition (Wilson & Meiser) sits in a subordinate clause and is never picked up.
* **Italic Discussion notes and the NOTES block are still placeholder scaffolding** (NOTES heading romanized 2026-12-03; note bodies remain italic, per §7). The NOTES block also carries the three-trends outline in sentence case — clean it or cut it entirely before submission.
* **Nova Mono — CLOSED (2026-12-05, §37).** The fresh-document route removed it: `steps.py` strips the run font before upload and the round trip has 0 Nova Mono runs.
* **R4 dining boundary magnitudes — CLOSED (2026-12-05).** The Dining Practices paragraph quotes
  *individual* per-boundary effects ("about 55 percent more likely to move from leaning toward the
  traditional preparation to leaning toward the middle", "about 58 percent ... from the midpoint",
  "about 13 and 16 percent less likely", "about 17 to 32 percent ... from the midpoint onward", fast
  food "about 17 to 19 percent"). These are now cached by `run_boundary_profile()` in
  `scripts/extract_social_economic_contrast.R`, which writes `cache/boundary_profiles.csv` (one row per
  predictor × model × boundary, with `pct` = exp(median) − 1 and the reliability fields). Under the
  project's median-of-per-model-medians convention the cache reproduces every quoted number: arts b2
  +54.7, b4 +56.4, b5 −11.3, b6 −13.7; fine dining b4 +17.2 to b5 +30.4; fast food b6 +15.9. **One
  description remains wrong:** b2 is the step from *lean more* toward the traditional preparation to
  *lean somewhat* toward it, so the prose's gloss ("to leaning toward the middle") mislabels it.
* **Repo figure-number scripts stale — CLOSED (2026-12-05, §37).** `refresh_figures.py` now reads the figure registry; the other scripts are archived.
* **R3/R4 cosmopolitanism near-duplicate (§33).** The house-style audit flags ¶74 (R3 pooled) vs ¶93 (R4 region) at Jaccard 0.37 — expected now that both sections discuss the construct; review if it reads as repetition.
* **R3 residual check.** ¶68/¶70 boundary values were verified against `hier_practices_relaxed_ri.rds` and `hier_dispositions_relaxed_ri.rds` only, not the `_rs` or omnibus counterparts. Re-check against all four practice specifications if those paragraphs are touched.
* **Captions open decision.** Whether the per-panel captions ("Figure 6a. …") should be consolidated into single figure captions per target-journal style. The panel labels are currently **italic-bold**; strip the italic if the target journal sets captions bold-only. The per-panel captions are also bare topic labels, and **Figure 4's caption still says "80% and 95% posterior intervals"** — the manuscript's only `%` sign outside table cells.
* **"reliably" is softer than "credibly"** — consider restoring "credibly" where the 0.95 standard is invoked (the standard is carried by the ¶52 reliability definition; see §10).
* **Clayton Childress** is to be notified of the results-draft promotion separately by the user.
* Decided 2026-12-02: the ¶37 cuisine-authenticity DV scale construction was left uncited by choice (the audit recommendation was medium-priority). The ¶41 (H4 cultural capital) and ¶45 (taste dispositions) measurement cites were added — see §7.

## 14. Session History (index)

The chronological narratives below were condensed on 2026-12-05; the full text of each is in
`docs/manuscript/reorg/archive/AGENTS_full_2026-12-05.md` and the per-session evidence logs in
`logs/`. Section numbers are preserved because §§1–13 reference them.

* **§14 (2026-12-02)** Manuscript editing: References section built (ASA, 27→28 entries), Lizardo 2005 / Bourdieu 1986 / Johnston & Baumann 2010 added; figures and tables formatted; H9 row appended to Table 1; curly-quote pass.
* **§15 (2026-12-03)** Manuscript editing: Leschziner 2015 and the BACKGROUND rewrite (DiMaggio et al. 1996, Gualtieri 2022, Wilson & Meiser 2026; References → 32); ¶64/¶65 rewritten; heading-style loss and restore; stray italics cleared. End-of-session p-equivalent scheme (superseded by §16).
* **§16 (2026-12-03)** Reporting-register pass: significance language switched to "reliably" + flat adjectives; 20 replacements across 14 paragraphs; the 95 percent posterior-mass standard defined once in ¶52.
* **§17 (2026-12-03)** Interpretation sweep: 16 interpretive cuts across 14 paragraphs in R3–R5 plus the R6 sweep; R4/R5 headings flattened; citations relocated to the Discussion.
* **§18 (2026-12-03)** Voice-drift diagnosis: measured SD/parens/passives collapse across revision passes; cause identified as one-sided linting; a five-section rewrite attempt improved rhythm but not voice. Superseded by §22–§23.
* **§19 (2026-12-03)** Outline-based Results rewrite (R1–R6) plus the skill rule "voice outranks rhythm". User verdict: results reporting is close; the framing layer is what reads as AI.
* **§20 (2026-12-03)** Voice-driven revision of R1–R6: eleven lexical-construction corrections built into `style_check.py` as corpus-validated WARN metrics.
* **§21 (2026-12-03/04)** Results install into the Drive doc plus five more voice rules (null as a sample comparison, hypothesis as an actor, standardized unit as subject, "anchor"/"land", construct as a route).
* **§22 (2026-12-04)** Exemplar-first skill redesign (`voice-card.md`, `anchors_empirical.md`) and the Results rewrite in that voice. Slot indices retired in favour of content anchors.
* **§23 (2026-12-04)** Metrics removed from the skill: `voice_*` scripts moved to `legacy/`; auditing is now "read it and say what you see".
* **§24 (2026-12-04)** HYPOTHESES rewrite + install: nine hypotheses as claims with objects, three H2s → four domain blocks, H2/H3 disambiguated.
* **§25 (2026-12-04)** Global-identity item wording fixed; two hard bans added (an estimate does not "sit" or "carry"); the H3 and H7 contrasts actually computed draw-by-draw; the H3 boundary figure (Figure 4) added and the figures renumbered.
* **§26 (2026-12-04)** Style-check repair and script refactor: `install_results_prose.py` made content-anchored, `rebuild_table3.py`, `fix_manuscript_issues.py`, `refresh_figures.py`, `verify_manuscript.py`; Table 3 rebuilt as one table (6 → 4 tables).
* **§27 (2026-12-04)** Core Mechanisms revision + tier contrasts (`extract_tier_contrasts.R`); the numeric corrections that must not be reverted. Note the §28 caveat on its R4 percentages.
* **§28 (2026-12-04)** R4 midpoint audit: the midpoint cache holds raw category logits, not a contrast, so every derived R4 percentage is uninterpretable; Sobel and Brant clarified.
* **§29 (2026-12-04/05)** R4 redesign: the midpoint apparatus retired entirely; the region-relative estimate and faceted forest; the two-level pooling fix for intervals; the per-predictor spread basis (10 or 4 specifications).
* **§30 (2026-12-04)** R4 prose in the people form; R3/R4 consistency check; DV category semantics (categories are one stance at different strength, not different dishes); the live R3 sign inversion identified; two skill changes.
* **§31 (2026-12-05)** R4 install and R3/R5 recast install: `install_r3_r5_recast.py`, `install_r4_region.py`; one-into-two paragraph split, quote normalization inside install, `SLOT_ANCHORS` maintenance; 13 drawings.
* **§32 (2026-12-05)** R6 figure-order move (`move_r6_joint_space.py`); R6 now cites figures in document order.
* **§33 (2026-12-05)** R3/R4 split (R3 pooled-only, R4 owns location), R6 merge (49 → 48 headings), figure renumbering (panels 6a–6e, R6 figures 7/8/9). The Nova Mono font and stale figure-number scripts remain open (§13).
* **§34 (2026-12-05)** R4 redraft and the verification apparatus. Diagnosed the two instrument
  paragraphs (base shares written as a decline; a specification count that omitted the cosmopolitan
  measures; four region claims narrated against the stated reliability rule), rewrote them and the five
  mechanism blocks, and installed via `scripts/install_r4_instrument.py`; split the H2/H3 verdict
  sentence; corrected the light/rich chef-pole phrase. Rebuilt `check_manuscript_claims.py` around the
  "assert on caches, report on prose" rule, added H7 contrast checks, and added
  `run_boundary_profile()`. Made the contrast caches consistent (social minus economic) and retired the
  duplicate `dump_contrast_draws.R`. Wrote `docs/manuscript/figure_index.md`. Added the grammar rules
  to the `omar-writing-style` skill, installed udpipe, built `scripts/gate_manuscript.sh`, and fixed the
  eight findings the gate reported. Detail in `logs/2026-12-05_r4_instrument.md`.
* **§35 (2026-12-05)** Manuscript sync pipeline hardening. **sync_manuscript.R**: added pre-upload gate check, post-upload verification (re-download and verify), and concurrent-edit protection via timestamp check (`docs/manuscript/.sync_timestamp`). **sync_manuscript.py**: added `remove_content_controls()` to strip Google Docs-incompatible content controls, and `run_replace_table3_note()` to update the Table 3 note. **Known limitation**: Google Docs strips heading styles (H1-H3) on import, converting them to "normal" with direct formatting. This requires manual `Format → Clear formatting` after each sync. The `verify_manuscript.py` gate detects this and fails, preventing corrupted uploads. The plan document `.posit/assistant/plans/2026-12-05-1051-plan.md` details the full fix implementation.
* **§36 (2026-12-05)** Created `google-drive-manuscript-sync` skill at `~/.posit/assistant/skills/google-drive-manuscript-sync/`. This skill packages the learned lessons from the sync pipeline for reuse across projects. Includes: `SKILL.md` documentation, and copies of `sync_manuscript.R`, `sync_manuscript.py`, `gate_manuscript.sh`, `extract_prose.py`, `verify_manuscript.py`, `check_manuscript_claims.py`, `replace_table3_note.py`, and `measures.txt`. **Global memory updated**: added skill reference in Google Drive section (§75-80) of `~/.posit/assistant/AGENTS.md`. **Project memory updated**: added §36 reference. The skill provides a template for Google Drive manuscript synchronization with verification gates, concurrent edit protection, and post-upload validation.
* **§37 (2026-12-05)** Full audit and rebuild of the sync pipeline (plan `.posit/assistant/plans/2026-12-05-1223-plan.md`; evidence `logs/2026-12-05_pipeline_rebuild.md`). Audit found `sync_manuscript.py` destructive on the current doc (deletes drawings, flattens unlisted headings, overwrote its own output via `replace_table3_note(in_doc, out_doc)`) and `sync_manuscript.R` a stub. Built `scripts/mspipeline/` (docxkit + steps + sync.py + 18 unit tests) around two registries (`heading_registry.json`, `figure_registry.json`). Installed the R6 change as seven guarded steps: retracted dispersion tail stripped, figures renumbered 8/9→9/10, agreement forest inserted as Figure 8, Table 3 dropped, headings restored, ¶52 Table 3 pointer removed, Nova Mono stripped. Fresh doc of record `1HXIyF8JxGSkXWqsApVxQezJSzV2I1zGP`; old doc archived by rename. Round-trip gate: verify ALL CHECKS PASS, claims 76/76, grammar 0 findings. Two root-cause lessons recorded in docxkit: assigning python-docx `run.text` on a drawing run deletes the image (renumber must work on `w:t` nodes), and one-shot non-idempotent install scripts are why the pipeline drifted — every step now carries a guard that skips when the change is present and refuses on partial application.
* **§38 (2026-12-05, evening)** R4 reliability-tail correction and skill v2. Omar edited Drive twice mid-install (domain-name trim at 21:12Z, then a merge of the two R4 instrument paragraphs into one at 21:14Z, which the upload guard caught and aborted). Cache audit found the live text said "five of the six" unreliable cells sit in the middle region; `region_relative_summary.csv` has four (the other two: network diversity at the elder end, rich-taste at the chef pole). New guarded step 8 in `steps.py` locates the paragraph carrying "We take the median of the specification medians" wherever it sits and rewrites only the tail (four-of-six + named exceptions + the four-vs-ten cost). Checker needles moved to the merged paragraph; phrase lists updated (see the phrases-encode-errors lesson). Uploaded 21:19Z; round trip ALL CHECKS PASS, 76/76, grammar 0 findings. `google-drive-manuscript-sync` skill updated to v2.0 (old script bundle replaced by docxkit + sync template + anti-pattern list).
* **§39 (2026-12-05, night)** Locative-inversion rule added to `style_grammar.R` (zero corpus hits; catches both R2 tier sentences) and the sentences repaired in the live doc via `scripts/fix_locative_inversion.py`; SLOT_ANCHORS now 28 (Omar's 23:06Z edit merged the R4 instrument and reliability-tail paragraphs into one). Pipeline fixes: `sync.py download` stamps `.sync_timestamp` (a fresh-download-derived edit could never pass the upload guard before), and the gate's structure step now calls registry-derived `sync.py verify` (the raw verifier's `--expect-tables 4` default is stale since Table 3's retirement). Uploaded 23:17Z; round trip ALL CHECKS PASS, 28/28 anchors, 76/76 claims, grammar 0 findings. Evidence: `logs/2026-12-05_locative_inversion_rule.md`.
* **§40 (2026-12-05, late night)** Bare-quantifier rule and the H1 rewrite. New hard rule **bare quantifier subject** in `style_grammar.R` ("All six are reliably negative" — a bare number word asserting an estimate's direction; zero corpus instances with an estimate predicate, so sentence-level like the inversion rule because the tagger makes the predicate adjective the root with `be` as `cop`; an "of" complement is exempt). Live sentence repaired to "All six estimates are reliably negative" via `scripts/fix_bare_quantifier.py`. **H1 paragraph rewritten** by `scripts/fix_h1_paragraph.py` per Omar's instruction that "consistent with a hypothesis" attach to a reported result, never a gloss: reports the tier-extent asymmetry (French +0.69 vs Japanese +0.29, 2.4×; subaltern band −0.14 to −0.27; middle six split ±0.08, from `cuisine_stability_summary.csv`), then ties the ordering to H1 with one citation (Bourdieu 1984; Leschziner 2015 and Johnston & Baumann 2010 dropped from the paragraph — re-tie only with a specific claim). A per-cuisine arts sentence was cut: it duplicated R5 and interpreted in Results. **Omar's R2 rework on Drive merged the umbrella and estimates paragraphs** ("Held at their sample means …" now carries everything; the "As Figure 2 shows" anchor was removed — 27 anchors — and the R2 claims phrases updated to his "cuisine(s)" wording). **Revision 3:** Omar caught two locative verbs the rewrite itself introduced ("French cuisine sits", "the middle six cuisines sit") — the checker was silent because locative placement is scoped to measure subjects; fixed to "is about 0.7 logits toward" and "are split across the midpoint"; the scope-generalization question is open in the log. Final state: uploaded 23:30Z, round trip ALL CHECKS PASS, 76/76, grammar 0 findings.
