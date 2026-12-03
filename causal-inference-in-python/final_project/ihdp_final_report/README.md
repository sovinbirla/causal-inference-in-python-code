# IHDP final project: early developmental intervention

This project executes the attached IHDP proposal and produces a **13-page final report**. It estimates the average treatment effect on the treated (ATT), compares regression adjustment, ATT propensity weighting, and a doubly robust ATT score, and evaluates interaction regression, T-learning, and X-learning for conditional effects.

**Report:** [final_project_report.pdf](final_project_report.pdf)

**Repository branch:** `codex/ihdp-final-report-2026-11-29`

**Project:** https://github.com/sovinbirla/causal-inference-in-python-code/tree/codex/ihdp-final-report-2026-11-29/causal-inference-in-python/midterm_final_project/ihdp_final_report

## Findings

The oracle recipient conditional-mean ATT is 4.000 in each of the ten public outcome replications. Primary mean absolute errors are 0.152 for regression adjustment, 0.242 for ATT weighting, and 0.199 for doubly robust estimation (1.043 for the unadjusted difference). All adjusted bootstrap intervals contain the oracle, a descriptive diagnostic rather than a formal coverage estimate. Replication 9 is a stress case and is retained in every summary. X-learning does not consistently outperform the simpler methods. These are semi-synthetic benchmark effects, **not clinical IQ gains**.

## Quick start

Tested with Python 3.14.5 on macOS. Use an isolated environment. The exact executed environment, including the optional PDF renderer used in quality checks, is in `requirements-lock.txt`. The smaller `requirements.txt` lists the analysis and report dependencies; versions other than the recorded environment have not been verified.

```bash
git clone --branch codex/ihdp-final-report-2026-11-29 https://github.com/sovinbirla/causal-inference-in-python-code.git
cd causal-inference-in-python-code/causal-inference-in-python/midterm_final_project/ihdp_final_report
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python download_data.py
python analysis.py --bootstrap 200 --first-bootstrap 500 --jobs 4
python make_figures.py
python build_report.py
```

For an existing checkout, switch to the named branch and enter the project folder. Install from `requirements.txt` if an exact locked wheel is unavailable for your platform, while recognizing that this changes the tested environment. The analysis uses only NumPy/pandas/SciPy/scikit-learn; it does not need DoWhy, a GPU, TensorFlow, or credentials. A fresh download requires access to `raw.githubusercontent.com`. The report can be rebuilt immediately from the saved CSVs and PNGs without downloading data or refitting models.

The recorded analysis took approximately 32 seconds with four worker processes, excluding environment setup and figure generation. Runtime depends on hardware and numerical libraries. `--jobs 1` runs serially. With fixed seeds the same inputs/settings reproduce the results up to numerical library rounding. The final report is checked to have exactly 13 pages, below the 15-page limit including references. A runnable notebook, `ihdp_analysis.ipynb`, calls the same scripts and displays saved results.

## Data provenance and schema

The ten CSV files are from [AMLab-Amsterdam/CEVAE](https://github.com/AMLab-Amsterdam/CEVAE), pinned to revision `9081f863e24ce21bd34c8d6a41bf0edc7d1b65dd`. `data/manifest.json` records immutable URLs, byte counts, and SHA-256 hashes. Downloads are git-ignored; the analysis verifies every checksum before fitting. The source's `datasets.py` is downloaded for schema inspection.

There is no CSV header. The first five columns are `T`, `y_factual`, `y_cfactual`, `mu0`, and `mu1`, followed by `x1` through `x25`. Each file contains 747 infants, 139 treated and 608 controls. The first six covariates are continuous; the remaining nineteen are binary. `x14` is recoded from 1/2 to 0/1, as in the upstream loader. No authoritative one-to-one substantive dictionary is asserted for these anonymous columns.

The benchmark retains real covariates and simulates outcomes, with selected treated observations removed from the original trial. The same X and T appear in all ten replications; these files are never pooled as independent infants. ATT avoids requiring treated observations in removed treated subgroups, but still assumes untreated support for recipients. The report states consistency, no interference, conditional exchangeability, and recipient overlap assumptions.

## Fitting, evaluation, and uncertainty

- The fitting functions accept an `Observed` object containing **only X, T, and factual Y**. Oracle fields are returned separately by the data loader and used only after model fitting for evaluation. No hyperparameters are tuned to oracle error.
- Primary RA: control-only OLS with all 25 covariates plus squares of x1-x6, recipient standardization. This differs from simply reading a common treatment coefficient from pooled regression.
- Propensity: StandardScaler plus L2 logistic regression (`C=1`, `lbfgs`, `max_iter=1000`, `tol=1e-8`). IPW uses normalized control odds, e/(1-e); treated weights equal 1.
- DR: the proposal's unnormalized ATT residual score, with the same m0 and e as the primary models, divided by n1. The report explains why it need not equal normalized IPW in finite samples.
- Three treatment-stratified folds (`StratifiedKFold`, shuffle enabled, seed 2026). Scaling and nuisance fitting exclude each evaluation fold. The complete split is in `results/fold_assignments.csv`.
- Within-arm bootstrap with replacement: 200 draws per file; 500 for file 1. Every draw refits preprocessing and both nuisance models. All copies of a sampled infant retain the original infant's fold. The random seed is `880000 + 10000 * replication + zero_based_draw_index`. Percentiles 2.5 and 97.5 give approximate 95% intervals. The first 200 draws for file 1 are also saved for comparison with all 500.
- Split sensitivity uses seeds 2026-2030. No recipient is trimmed; there is no unreported change of target population.
- Heterogeneity: fully interacted linear OLS is implemented as separate arm-specific OLS fits. T-/X-learners use 100 gradient-boosting trees, learning rate .05, depth 2, minimum leaf 20, squared-error loss, seed 2026. X-learner pseudo-outcomes and both effect models are built entirely within the outer training fold; combination is e*tau0 + (1-e)*tau1.
- CATE RMSE and ranking use held-out treated recipients and `mu1-mu0`. These are predictive diagnostics, not individual-effect confidence statements. The X-learner has no standalone factual-outcome predictor, so its factual RMSE is intentionally blank.
- Robustness alternatives: linear and boosted outcome models, quadratic propensity logit, 95th/99th percentile caps on control odds, omission of x1-x6 or x7-x25, and five independent normal noise columns (seed 72). All alternatives are reported. Omission blocks are anonymous column groups, not named clinical categories. Caps need not preserve exact ATT identification.
- `validate_estimators()` checks recovery in a confounded known-effect simulation and verifies the deterministic zero-residual DR identity. Each input audit checks finite values, schema, treatment counts, binary coding, and shared X/T. Checksum validation guards against silent source changes.

Bootstrap uncertainty concerns a resampled recipient population conditional on arm sizes and original fold assignments. Comparing these intervals with a fixed-cohort conditional-mean oracle is a **containment diagnostic**, not a claim of nominal frequentist coverage. Observational assumptions, misspecification, hidden confounding, and clinical transportability are not resolved by narrow intervals or balance.

## Files and saved outputs

| File | Purpose |
| --- | --- |
| `download_data.py` | Download the ten files and source loader at an immutable revision. |
| `analysis.py` | Audits, estimators, bootstrap, sensitivity, oracle evaluation, and CATE analysis. |
| `make_figures.py` | Rebuild seven PNG/PDF figure pairs from saved outputs. |
| `build_report.py` | Editable report source; builds the report and checks its page count/text. |
| `ihdp_analysis.ipynb` | Notebook interface to the same reproducible analysis. |
| `data/manifest.json` | Immutable data URLs and SHA-256 checksums. |
| `results/att_results.csv` | Every primary point estimate, CI, signed/absolute error, width, and containment. |
| `results/method_summary.csv` | Mean signed error, MAE, RMSE, widths, and containment counts. |
| `results/bootstrap_draws.csv` | All 2,300 refitted bootstrap effect draws. |
| `results/balance.csv`, `audit.json` | Covariate means/SDs/SMDs, missingness, support and weight diagnostics. |
| `results/sensitivity.csv` | Every fixed alternative by method and replication. |
| `results/split_sensitivity.csv` | All primary effects under five fold seeds. |
| `results/heterogeneity.csv` | Recipient CATE RMSE, average predictions, rank correlations, factual RMSE. |
| `results/effect_groups.csv` | Counts, predictions, and oracle effects in model-defined tertiles. |
| `results/oof_predictions.csv` | Observation-level out-of-fold nuisance/CATE predictions and evaluation effects. |
| `results/paired_comparisons.csv` | Paired method differences across shared-cohort outcome files. |
| `results/run_metadata.json` | Exact versions, seeds, bootstrap settings, validation results, runtime. |
| `figures/` | Seven report figures as PNG; vector PDFs can be regenerated. |

## Verification and interpretation

The submitted PDF was rendered page by page and visually inspected. Numerical estimates in the report are based on the saved tables. The ninth outcome replication is not excluded or winsorized. The primary analysis remains the proposal's quadratic RA/logistic IPW/DR comparison even when a sensitivity alternative has lower oracle error. The code does not claim to run DoWhy refuters; the cited DoWhy guide motivates the distinction between sensitivity exercises and proof of identification.

Original proposal details are extended into a completed report. Fixed model specifications replace the proposal's possible tuning budget. Both a notebook and reusable scripts are provided. References and detailed limitations appear in the final report. The source book/repository's unrelated files and existing local edits are outside this project.

## Revised plain-language report

The [31-page revised reader report](plain_language/revised/final_project_report_plain_language.pdf) presents the ATT/CATE narrative, a verified covariate dictionary, an expanded visual EDA section and DAGs, and exploratory CATE evaluation along birth weight, prematurity, and maternal age. The original primary model results are retained. See [revision reproduction instructions](plain_language/revised/README.md) for the additional source checks, descriptive summaries, and report builder.
