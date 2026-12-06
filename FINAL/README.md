# IHDP final project: ATT with OLS and IPW

This standalone submission answers all seven report sections and quotes every rubric bullet verbatim in both the PDF and executed notebook. It fits **two estimators only**: OLS outcome regression and inverse propensity weighting (IPW), both targeting the average treatment effect on the treated (ATT).

Repository: https://github.com/sovinbirla/causal-inference-in-python-code

Use the accompanying folder archive for the exact, complete version of this submission. All required data, functions, configuration, output tables, and figures are included here; earlier project folders are not required.

## Main files

| File or directory | Purpose |
|---|---|
| `ihdp_ols_ipw_att_report.pdf` | Complete report, including references; 15 pages in the delivered build |
| `ihdp_ols_ipw_att.ipynb` | Executed notebook with all implementation functions, configuration, rubric responses, and embedded figures |
| `analysis.py` | Reproducible data audit, EDA, OLS/IPW fitting, full-refit bootstrap, evaluation, and sensitivity checks |
| `report_content.py` | Shared report narrative, tables, and all 16 verbatim rubric prompts |
| `build_report.py` | PDF renderer using portable built-in fonts |
| `make_notebook.py` | Executes the embedded notebook code and inserts the shared narrative and figure attachments |
| `validate.py` | Verifies estimates, interval quantiles, rubric coverage, PDF margins, and notebook portability |
| `config.json` | Pinned input manifest, variable dictionary, original-unit mappings, seeds, and bootstrap settings |
| `data/` | Ten raw CSVs, immutable checksum manifest, verified original-unit baseline records, and dictionary |
| `results/` | Estimates, intervals, bootstrap draws, diagnostics, sensitivity results, and metadata |
| `figures/` | Scientific figures generated from the audited files and fitted results |

## Setup

The delivered analysis was executed with Python 3.12.15. Exact package versions are recorded in `requirements.txt` and `results/run_metadata.json`.

From this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows, activate the environment with `.venv\Scripts\activate` instead.

## Reproduce the analysis and PDF

```bash
python analysis.py
python build_report.py
```

Default settings are three treatment-stratified folds with seed 2026, 500 bootstrap draws in outcome version 1, 200 in each other version, and four parallel workers. The run typically takes a few minutes, depending on hardware. Every bootstrap refits the scalers, propensity model, and untreated-outcome model.

To change computational settings explicitly:

```bash
python analysis.py --jobs 2 --bootstrap-first 500 --bootstrap-other 200
python build_report.py
```

The delivered PDF and notebook use the default settings. The notebook embeds those defaults rather than reading command-line arguments from a previous Python run.

Verify the delivered/default run with:

```bash
python validate.py
```

This also checks the notebook's actual imports and fitting functions in an isolated temporary folder containing only the ten raw CSVs, with no helper modules or earlier project folders.

## Reproduce or use the notebook

To rebuild the executed notebook from source:

```bash
python make_notebook.py
python build_report.py
```

This performs the calculations again and saves code outputs in the notebook. Every code cell is actually executed in order; outputs are not copied from the earlier OLS, IPW/DR, or CATE analyses. The notebook generator uses ordinary Python execution, so a Jupyter server is not required for regeneration.

To interact with the notebook in Jupyter:

```bash
python -m pip install jupyterlab ipykernel
python -m jupyterlab ihdp_ols_ipw_att.ipynb
```

Select the installed environment and Run All. Run from this folder so that `data/`, `results/`, and `figures/` resolve here. All functions and configuration are embedded in the notebook: it does not import `analysis.py` or another analysis folder. When the raw CSVs are absent, it downloads the same pinned files and verifies their hashes. Its figures are embedded as notebook attachments for viewing without separate image files.

## Data provenance and preprocessing

- Public semi-synthetic IHDP/CEVAE release: revision `9081f863e24ce21bd34c8d6a41bf0edc7d1b65dd`, files `ihdp_npci_1.csv` through `ihdp_npci_10.csv`.
- Each file has 747 infants, including 139 recipients and 608 controls. All ten share identical X and T, including row order; outcomes differ.
- CSV column 1 is T; column 2 is factual Y; columns 3-5 are `y_cfactual`, `mu0`, `mu1`; columns 6-30 are x1-x25.
- Raw files are preserved. In memory, x14 is recoded from 1/2 to 0/1. No observations are removed and Y is not transformed.
- The first six released X columns were already standardized upstream. Additional model scaling is learned on training rows only.
- `baseline_original_units.csv` comes from the previously verified NPCI source mapping at revision `ba08244f35575831d81990c505e70f4fc2e69d80`. The analysis verifies its checksum and matches its numerical columns to the released X. It supports readable EDA; it is not substituted for modeling X. Source scaling constants are also embedded for notebook portability.
- All 25 covariates are retained. Source indicator directions that are not documented are not assigned invented clinical yes/no labels.
- Missing, nonfinite, and duplicate checks are performed on every file. All delivered checks pass.

## Estimands and methods

Both estimators target `ATT = E[Y(1) - Y(0) | T=1]` for the same recipient population.

**OLS:** fit unpenalized control-only OLS with an intercept, all 25 X, and squares of the first six numerical columns. Predict untreated outcomes outside fitting folds; average observed-minus-predicted outcomes among recipients. Squared predictors preserve linearity in the OLS coefficients. This is recipient-standardized outcome regression, not a pooled treatment coefficient.

**IPW:** fit standardized logistic regression to treatment using all 25 original X, C=1, L2 regularization, lbfgs, max_iter=1000, and tol=1e-8. Recipients have weight one and controls have odds weights `e/(1-e)`. Subtract the normalized weighted control outcome mean from the recipient mean. Primary weights are uncapped; a numerical probability guard is counted.

Identification assumes consistency, SUTVA, untreated-potential-outcome conditional independence given X, and untreated support at recipient profiles. Both methods additionally require an adequate corresponding nuisance model. The source trial's randomized origin does not remove benchmark selection or establish the sufficiency of the 25-variable adjustment set.

## Uncertainty and evaluation

Within-arm bootstrap draws preserve the arm sizes. Every copy of an infant stays in its original fold, preventing leakage between training and evaluation copies. The 2.5th and 97.5th percentiles give approximate 95% intervals conditional on arm counts and fold assignment. They do not include uncertainty about identification.

After fitting, compute known ATT as the recipient mean of `mu1 - mu0`. It is four in each of these files by simulator construction. It is not the raw outcome gap or the mean realized noisy potential-outcome contrast. These answer-key values never enter fitting or primary model selection.

Primary version-1 results:

| Method | ATT | Approximate 95% interval |
|---|---:|---|
| OLS | 3.976 | [3.712, 4.243] |
| IPW | 3.921 | [3.431, 4.265] |

Across ten versions, OLS MAE/RMSE are 0.152/0.240; IPW MAE/RMSE are 0.242/0.379. The versions reuse the cohort, so interval containment across them is not a formal population-coverage study.

## Output evidence

| Output | Contents |
|---|---|
| `att_results.csv` | 20 primary estimate/interval/error records: two methods by ten versions |
| `bootstrap_draws.csv` | 2,300 paired full-refit bootstrap draws, with numerical guard counts |
| `known_att_calculation.csv` | Recipient counts, expected-outcome means, effect sums, and known ATT for every file |
| `method_summary.csv` | Mean estimates, signed error, MAE, RMSE, interval widths, and known-effect containment |
| `balance.csv`, `diagnostics.json` | Raw/weighted standardized differences, control ESS, weight concentration, and overlap checks |
| `predictions_version1.csv` | Held-out propensity and untreated predictions for the primary file |
| `sensitivity.csv` | Prespecified linear-only OLS, richer propensity, and capped-weight alternatives, all ten files |
| `split_sensitivity.csv` | Five fixed split seeds for both methods in all ten files |
| `data_audit.csv`, `numeric_summary.csv`, `site_composition.csv`, `outcome_summary.csv` | Data preparation and descriptive evidence |
| `run_metadata.json`, `validation.json` | Reproduction settings and final verification checks |

The no-ground-truth branch of the rubric is answered explicitly as not required here. Additional sensitivity checks are still reported; no unexecuted DoWhy refutation is claimed.

## Limitations

The outcomes are simulated, there are only 139 recipients, and the versions share a cohort. OLS can miss the response surface and extrapolate; IPW can be sensitive to propensity error and weight concentration. Mean balance and fitted overlap do not establish no unmeasured confounding. The study supports methodological comparisons under fixed specifications, not clinical IQ gains or a treatment-allocation policy.

## Sources

- Supplied course notebooks 01-05, especially Notebook 04's outcome-regression sections and Notebook 05's IPW and bootstrap sections.
- Supplied IHDP project proposal, November 4, 2026.
- [Pinned CEVAE CSV release](https://github.com/AMLab-Amsterdam/CEVAE/tree/9081f863e24ce21bd34c8d6a41bf0edc7d1b65dd/datasets/IHDP/csv).
- [Louizos et al. (2017), Causal Effect Inference with Deep Latent-Variable Models](https://arxiv.org/abs/1705.08821).
- [Pinned NPCI selection and variable-order source](https://github.com/vdorie/npci/blob/ba08244f35575831d81990c505e70f4fc2e69d80/examples/ihdp_sim/data.R).
- [DoWhy guide referenced by the conditional rubric bullet](https://www.pywhy.org/dowhy/v0.11/user_guide/refuting_causal_estimates/refuting_effect_estimates/index.html).
