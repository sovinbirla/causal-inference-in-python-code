# Revised IHDP report: clearer causal narrative and explicit CATE evaluation

[Read the revised 31-page PDF](final_project_report_plain_language.pdf).

The main report follows the causal question through EDA, identification, two primary estimators, comparison with the known effects, CATE recovery, and robustness. Supporting methods and full numerical tables are in appendices. The original model fits and numerical estimates are retained.

## What changed

- ATT and CATE are explicitly defined, with the relationship `ATT = E[tau(X) | T=1]` under the working assumptions. All CATE metrics evaluate the recipient distribution.
- The 25 CSV variables are verified against the public NPCI baseline records, so the report can use actual names rather than guess at anonymous column labels.
- The expanded visual EDA section now covers cohort sizes and site composition, all six numerical baseline distributions, a correlation heatmap, baseline-outcome scatterplots with descriptive bin means, and distributions across four illustrative outcome settings. Every figure has a plain-language interpretation and a connection to the causal comparison.
- A working DAG is connected to the actual adjustment set. A separate selection graph shows the treatment/race collider induced by benchmark inclusion. Baseline candidates, the outcome, oracle fields, and absent post-treatment mediators are distinguished. Race is used to audit selection, not silently added to the original fitting set.
- Frozen CATE predictions are compared with `mu1-mu0` both individually and in exploratory birth-weight, prematurity, and maternal-age groups. Group thresholds are recipient medians; no oracle-optimized cut points or new model tuning are used.
- Regression and ATT weighting receive the main estimator discussion; the combined estimator, interaction regression, and X-learner implementation details are in appendices.

## Reproduce

From the original project directory, with the environment in its README:

```bash
python -m pip install -r requirements-lock.txt
python -m pip install -r plain_language/revised/requirements.txt
python download_data.py
cd plain_language/revised
python expand_evaluation.py
python build_report.py
```

The existing primary-result CSVs must be present. The original `analysis.py` regenerates them if desired, but is not required for the new descriptive evaluation. The build creates this folder's PDF. In the local course workspace it also updates the reader-report copies in `final_project/`, `plain_language/`, and `output/pdf/`. The source works with Georgia on macOS and standard Times elsewhere; reflow can vary, and the builder checks the expected section/page mapping.

`expand_evaluation.py` needs pyreadr to inspect the supplied public RData file. `build_report.py` uses only the original numerical/PDF dependencies. The saved supplementary results allow report rebuilding without reading the RData again. Plotting still uses the original CEVAE CSVs; `download_data.py` retrieves them at the original pinned revision.

## Verification of covariate names

The public source is:

`https://raw.githubusercontent.com/vdorie/npci/ba08244f35575831d81990c505e70f4fc2e69d80/examples/ihdp_sim/data/ihdp.RData`

The source loader selects the 25 variables in the order recorded in `results/variable_dictionary.csv` and removes treated observations with non-white mothers. Applying that rule yields 747 rows in exactly the same treatment and baseline row order as the CEVAE files. For each of the ten replications:

1. Treatment matches exactly.
2. The first six columns match source values after centering and dividing by the selected cohort sample standard deviation (`ddof=1`). The largest discrepancy is below `1e-12`.
3. All remaining source codes match exactly before the original first-born recode from 1/2 to 0/1.

The bundled RData is the public covariate-only source (985 records, 29 columns); no clinical outcome is imported for fitting. The source checksum, immutable URL, counts, and mapping discrepancies are recorded. Maternal race is excluded from the primary fitting interface and is used here only to explain selection. Binary indicator direction is not inferred from observed prevalence.

## Files

| File | Purpose |
| --- | --- |
| `content.py` | Editable main narrative and appendices. |
| `assets.py` | Figures and tables from original results and new descriptive summaries. |
| `eda_expansion.py` | Five additional EDA figure sets and reproducible descriptive summary tables; called automatically by the report builder. |
| `build_report.py` | PDF generation, bookmarks, contents, and page/text checks. |
| `expand_evaluation.py` | Source matching, original-unit EDA, and frozen-prediction subgroup evaluation. |
| `source/ihdp.RData` | Public source baseline records for reproducible verification. |
| `results/variable_dictionary.csv` | Source names, meanings, types, and x-column mapping. |
| `results/column_verification.csv` | All 250 column-by-replication checks. |
| `results/named_baseline_covariates.csv` | Selected source baseline records, including selection audit fields. |
| `results/eda_named.csv` | Baseline group means and standard deviations in original units. |
| `results/cate_moderator_groups.csv` | Group cut points, sizes, known effects, and frozen predictions from three methods. |
| `results/cate_moderator_contrasts.csv` | Higher-minus-lower group comparisons for every version. |
| `results/outcome_stress_summary.csv` | Known effect ranges and factual outcome ranges across versions. |
| `results/revision_metadata.json` | Source checksums, selection counts, correlations, and original-result integrity hashes. |
| `results/eda_expanded_baseline_summary.csv` | Numerical-variable counts, means, SDs, quartiles, medians, and ranges by treatment group. |
| `results/eda_site_composition.csv` | Eight-site counts and within-group percentages, including the valid all-zero reference category. |
| `results/eda_baseline_correlations.csv` | Pooled six-variable Pearson correlation matrix. |
| `results/eda_baseline_outcome_bins.csv` | Descriptive within-arm outcome means in baseline-defined quartile bins. |
| `results/eda_outcome_versions.csv` | Factual-outcome summaries by treatment arm in all ten versions. |
| `results/eda_expansion_checks.json` | Cohort, site, and replication-alignment checks for the EDA expansion. |

The report was rendered and visually checked. No original outcome-estimation result is overwritten. The new subgroup analyses are exploratory descriptions of marginal recipient groups, not estimates of the effect of changing a baseline variable, not confirmatory effect-modification tests, and not a clinical allocation policy. Ten versions share a cohort; no independent-study inference is made from their rows.
