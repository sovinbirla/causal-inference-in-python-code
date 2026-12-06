"""Rubric-aligned narrative shared verbatim by the PDF and executed notebook."""
from pathlib import Path
import json
import pandas as pd

SECTIONS={
1:'1. Causal Question and Motivation (Expanding on Proposal)',
2:'2. Exploratory Data Analysis (and Preprocessing if necessary)',
3:'3. Causal Identification and Estimation',
4:'4. Results and Comparative Analysis',
5:'5. Evaluation',6:'6. Conclusion and Future Work',7:'7. Link to the code repository'}
PROMPTS={
'motivation':'Motivation: Elaborate on the research question and its significance.',
'context':'Context: Briefly introduce the chosen public dataset and the specific intervention/treatment and outcome variables analyzed.',
'roadmap':"Roadmap: Provide an overview of the report's structure and key findings.",
'data_source':'Data Source: State the dataset used (e.g., IHDP).',
'variables':'Variable Description: Detail the key variables used, distinguishing between the treatment, outcome, and observed confounders/covariates.',
'preprocessing':'(Optional) Preprocessing: Document all steps taken to prepare the data for the next step.',
'assumptions':'Identification Assumptions: Explicitly state the assumptions used for causal identification (e.g., conditional independence assumption, SUTVA, etc.).',
'methods':'Causal Methods: Provide a complete description of the execution and results for at least two different causal inference methods (as proposed).',
'effects':'Estimated Effects: Present the point estimates and confidence intervals for all methods in a clear table or figure.',
'comparison':'Method Comparison: Compare the results obtained from the different methods. Explain any differences or similarities. Discuss whether the results triangulate and what this suggests about model sensitivity.',
'truth':'If ground truth is available, assess the goodness of the estimate against the ground truth.',
'no_truth':'If ground truth is not available, one can use sensitivity analysis approaches (ref: DoWhy > Refuting causal estimates)',
'summary':'Summary of Findings: Concisely restate your core causal conclusion.',
'limitations':'Limitations: Discuss the limitations of your study.',
'future':'Future Work: Suggest concrete next steps to extend or improve the analysis.',
'repository':'Provide a link to the code repository.'}


def pages(root):
    root=Path(root);R=root/'results';config=json.loads((root/'config.json').read_text())
    results=pd.read_csv(R/'att_results.csv');summary=pd.read_csv(R/'method_summary.csv').set_index('method')
    first=results[results.version==1].set_index('method');ols=first.loc['OLS regression (ATT)'];ipw=first.loc['IPW (ATT)']
    d=json.loads((R/'diagnostics.json').read_text());dec=json.loads((R/'decomposition.json').read_text())
    variables=config['variables'];stats=pd.read_csv(R/'numeric_summary.csv');sensitivity=pd.read_csv(R/'sensitivity.csv');splits=pd.read_csv(R/'split_sensitivity.csv')
    meta=json.loads((R/'run_metadata.json').read_text());f=lambda v:f'{v:.3f}'
    out=[]
    def add(section,title,subtitle,*blocks):out.append({'section':section,'title':title,'subtitle':subtitle,'blocks':list(blocks)})
    def p(s):return ('p',s)
    def h(s):return ('h',s)
    def prompt(key):return ('prompt',PROMPTS[key])
    def eq(s):return ('equation',s)
    def table(rows,widths,caption=''):return ('table',rows,widths,caption)
    def fig(name,caption,height=230):return ('figure',name,caption,height)
    def box(a,b):return ('box',a,b)
    primary=[['Method: version 1','ATT estimate','Approximate 95% interval'],
      ['OLS regression',f(ols.estimate),f'[{ols.ci_low:.3f}, {ols.ci_high:.3f}]'],
      ['Inverse propensity weighting',f(ipw.estimate),f'[{ipw.ci_low:.3f}, {ipw.ci_high:.3f}]']]

    add(1,'Final Project Report','IHDP: estimating the average treatment effect on recipients using OLS and IPW',
      p('Sovin Birla | Causal Models | December 4, 2026'),h(SECTIONS[1]),
      prompt('motivation'),
      p('Among infants who received the developmental intervention in the public IHDP benchmark, what is its average causal effect on the simulated outcome? The target is ATT = E[Y(1) - Y(0) | T=1]. This asks how recipients benefited relative to their own untreated alternatives. A raw group difference can also reflect differences in infant health, family circumstances, and site, so it does not isolate treatment benefit.'),
      p('The methodological question is whether two different adjustment strategies recover the same recipient effect. OLS models untreated outcomes; IPW models treatment assignment and constructs a weighted comparison. Known simulated effects let us assess their accuracy rather than judge success only by whether an estimate looks plausible.'),
      prompt('context'),
      p('Use ten public semi-synthetic Infant Health and Development Program (IHDP) CSV versions from the CEVAE release. Each contains 747 infants: 139 recipients and 608 controls. T identifies the developmental intervention, factual Y is a continuous simulated outcome, and 25 baseline covariates describe infant, maternal, pregnancy, and site characteristics. The outcome units are benchmark units, not clinical IQ points.'),
      prompt('roadmap'),
      p(f'The report describes provenance, variables, EDA, and preparation; states identification assumptions; executes OLS and IPW with held-out fitting and bootstrap intervals; compares all ten outcome settings; evaluates against known ATT; and discusses limitations and future work. In version 1, OLS estimates {ols.estimate:.3f} and IPW {ipw.estimate:.3f}, close to the known effect of four. OLS has lower average error in this collection, while difficult settings reveal remaining sensitivity.'))

    add(2,SECTIONS[2],'Data source and cohort composition',
      prompt('data_source'),
      p('The dataset is the public IHDP/CEVAE release ihdp_npci_1.csv through ihdp_npci_10.csv, pinned at revision 9081f863e24ce21bd34c8d6a41bf0edc7d1b65dd. The standalone data folder includes all ten files and their SHA-256 manifest. Each file has the same baseline records and treatment labels; its simulated outcomes and expected potential outcomes differ.'),
      p('Real baseline records make the comparison realistic, while simulated outcomes provide an answer key. The benchmark removes treated children with non-white mothers, so the selected sample is analyzed as observational despite its source trial\'s randomized origin. Ten outcome files are not ten independent cohorts.'),
      fig('cohort_sites','The first panel shows counts. Site percentages use each treatment group as the denominator, allowing comparison despite unequal sample sizes.',227),
      p('Recipients comprise 18.6% of the cohort, with about 4.4 controls per recipient. The site distribution differs: PEN has 2 recipients and 53 controls; WAS has 38 recipients and 80 controls. A seven-flag all-zero site pattern represents the eighth reference site, not missingness.'),
      box('EDA implication','More controls do not automatically provide the right comparison. The recipient target requires useful untreated observations at recipient baseline profiles. The recorded site and baseline differences motivate adjustment and overlap checks.'))

    numeric=[['Input','Source name','Description','Unit','Cohort range']]
    units=['grams','cm','weeks','order','source index','years']
    labels=['Birth weight','Head circumference','Weeks premature','Birth order','Neonatal health index','Maternal age at birth']
    for i,var in enumerate(variables[:6]):
      q=stats[stats.variable==var['source_name']]
      numeric.append([var['column'],var['source_name'],labels[i],units[i],f'{q.minimum.min():g}-{q.maximum.max():g}'])
    add(2,'2. Exploratory Data Analysis: variable roles','Separate treatment, outcome, baseline inputs, and evaluation fields',
      prompt('variables'),
      table([['Role','CSV columns / names','Use'],['Treatment','1: T','1 = recipient; 0 = control'],
       ['Factual outcome','2: y_factual','Observed simulated outcome Y; used in fitting'],
       ['Evaluation only','3: y_cfactual; 4: mu0; 5: mu1','Simulated alternatives; never predictors or tuning targets'],
       ['Baseline covariates','6-30: x1-x25','Pretreatment adjustment candidates; described below and on the next page']],
       [98,173,221],'CSV positions are one-based; the supplied files have no header row.'),
      table(numeric,[38,65,160,83,146],'x1-x6 are already standardized in the public release. Original units and labels are verified against the bundled source-mapped baseline records.'),
      p('The six numerical inputs summarize starting conditions and maternal age. Birth order is a discrete count even though it is treated as numerical in the modeling design. The neonatal health index is displayed on its supplied scale without assigning an unsupported clinical meaning to each point.'),
      p('mu0 and mu1 are expected outcomes under no treatment and treatment. Their difference is the known expected profile effect. They are different from factual Y, which includes simulated noise, and from real trial outcomes. A baseline covariate is not automatically a proven confounder; the sufficiency of the adjustment set is an identification assumption.'))

    binary=[['Input','Source name','Recorded baseline characteristic','Prepared code']]
    for var in variables[6:]:binary.append([var['column'],var['source_name'],var['label'],'1/2 -> 0/1' if var['column']=='x14' else '0/1 retained'])
    add(2,'2. Exploratory Data Analysis: binary covariates','All nineteen binary baseline inputs are retained',
      prompt('variables'),table(binary,[39,72,279,102],'The names identify source fields; undocumented level directions are not guessed from prevalence.'),
      p('x14 is recoded by subtracting one. Source code 2 denotes first-born and source code 1 otherwise, so the prepared indicator is one for first-born. Other binary codes retain their supplied direction; for example, a sex label is not assigned to code one without verified documentation.'),
      p('These fields describe characteristics at or before intervention start. Prenatal care and pregnancy behavior precede the developmental intervention. No later program attendance, follow-up outcome, or other measured post-treatment mediator is added to the adjustment set.'))

    add(2,'2. Exploratory Data Analysis: distributions','Use original units to understand the recipient and control profiles',
      fig('numeric_distributions','Lines mark medians; boxes cover the middle 50%; white diamonds mark means. Outlying points follow the boxplot convention and are not automatically errors.',300),
      p('Mean birth weight is 1,900.7 g among recipients versus 1,781.3 g among controls. Mean maternal age is 26.46 versus 24.89 years. Mean prematurity differs less, at 6.85 versus 7.00 weeks. The distributions overlap, but overlap in a single variable does not establish comparability in the full covariate space.'),
      p('Birth weight and head circumference correlate at 0.847, while birth weight and weeks premature correlate at -0.758. These measurements describe related aspects of starting conditions; correlations do not establish causal arrows or justify deleting adjustment variables.'),
      box('Preparation decision','Retain all observations and baseline variables. A value beyond a whisker does not justify outlier removal, and shared ranges do not prove positivity. The analysis keeps the original numerical information rather than categorizing it for model fitting.'))

    add(2,'2. Exploratory Data Analysis: preparation','Document every preparation step before estimation',
      prompt('preprocessing'),
      table([['Step','Action and purpose'],['1. Verify inputs','Check pinned hashes, 747-by-30 shape, finite values, treatment codes, duplicates, and cross-version X/T identity.'],
       ['2. Separate roles','Keep X, T, and factual Y as fitting inputs; isolate mu0, mu1, and y_cfactual for evaluation only.'],
       ['3. Recode x14','Subtract one from its source 1/2 codes; retain all other binary fields and reference-site patterns.'],
       ['4. Preserve the sample and Y','No imputation, deletion, winsorization, logging, outcome rescaling, or primary weight trimming. No missing or duplicate records were found.'],
       ['5. Define model features','OLS adds six numerical squares to all 25 X; propensity uses the 25 original X. These are model choices, not extra observed confounders.'],
       ['6. Preserve held-out fitting','Use three treatment-stratified folds, seed 2026. Fit each additional scaler and model on its training rows only.']],
       [109,383],'Published numerical standardization is upstream and cohort-wide. Additional downstream scaling is learned within the training split.'),
      fig('outcome_settings','Version 1 and version 9 illustrate different outcome scales. Proportions are calculated within each treatment group; horizontal scales differ.',156),
      p('All ten files have zero missing or nonfinite cells and zero duplicate full rows or X profiles. Version 9 has a long simulated upper tail, reaching about 255 units. That is part of its outcome setting, so the primary preparation retains it instead of silently changing the analysis problem.'))

    add(3,SECTIONS[3],'Identification assumptions for the recipient effect',
      prompt('assumptions'),
      table([['Assumption','Meaning for this analysis'],['Consistency','Y = T*Y(1) + (1-T)*Y(0): observed outcomes match treatment status.'],
       ['SUTVA','Stable unit treatment value assumption: no interference between infants and no hidden treatment versions with different consequences.'],
       ['Conditional Independence Assumption (CIA)','Assume Y(0) is independent of T given X. Recorded baselines must make controls comparable to recipients\' untreated potential outcomes, with no remaining common causes of that comparison.'],
       ['Positivity for recipients','P(T=0 | X=x) > 0 wherever recipient profiles occur. A regression prediction or a smooth fitted propensity does not prove support.'],
       ['Sampling and regularity','Treat infant records as independent within a version, with adequate moments and stable nuisance estimation. The ten versions reuse the cohort.']],
       [145,347],'Independence of Y(0) is sufficient for ATT because recipients reveal Y(1). The stronger joint potential-outcome CIA also suffices.'),
      eq('Working graph: X -> T, X -> Y, T -> Y.<br/>Adjust for baseline X to block T <- X -> Y.<br/>m0(X) = E[Y | T=0,X]<br/>ATT = E[Y | T=1] - E[m0(X) | T=1].'),
      p('The 25 inputs are baseline adjustment candidates. Avoiding post-treatment mediators preserves the total intervention effect; conditioning on a collider can create a spurious path. No measured post-treatment mediator is included. This working graph assumes the set is sufficient rather than establishing that fact from observed associations.'),
      box('Identification and estimation are different','OLS additionally needs an adequate untreated-outcome model. IPW needs an adequate treatment-assignment model. Neither model corrects omitted common causes or missing support. Source selection and the absence of race from X remain substantive limitations.'))

    add(3,'3. Causal Methods: OLS and IPW','Two estimators of the same ATT, fitted on the same data',
      prompt('methods'),h('OLS outcome regression'),
      p('Fit a control-only ordinary least-squares regression with an intercept, all 25 X, and squares of x1-x6: 31 predictors before the intercept. In each outer training split, learn StandardScaler and OLS on controls only. Predict untreated outcomes for held-out recipients, then average their observed-minus-predicted outcomes.'),
      eq('m0_hat(X) = intercept + sum_j beta_j*X_j + sum_k gamma_k*X_k^2<br/>ATT_OLS = mean over T=1 of [Y - m0_hat(X)]'),
      p(f'In version 1, observed recipient mean {dec["observed_recipient_mean"]:.3f} minus predicted untreated mean {dec["ols_predicted_untreated_mean"]:.3f} gives ATT {ols.estimate:.3f}, with approximate 95% interval [{ols.ci_low:.3f}, {ols.ci_high:.3f}]. Squared regressors allow curvature while estimation remains OLS. A single pooled treatment coefficient is not substituted for the recipient-standardized ATT.'),
      h('Inverse propensity weighting (IPW)'),
      p('Fit standardized logistic regression to T using all 25 X, with L2 regularization, C=1, lbfgs, max_iter=1000, and tol=1e-8. Predict held-out e(X). Recipients receive weight one; controls receive odds weights e_hat/(1-e_hat). Subtract their normalized weighted outcome mean from the observed recipient mean.'),
      eq('Control weight w = e_hat(X) / [1-e_hat(X)]<br/>ATT_IPW = mean(Y | T=1) - sum_controls(w*Y) / sum_controls(w)'),
      p(f'The version-1 weighted untreated mean is {dec["ipw_weighted_untreated_mean"]:.3f}, giving ATT {ipw.estimate:.3f}, with approximate 95% interval [{ipw.ci_low:.3f}, {ipw.ci_high:.3f}]. The primary weights are not capped. A 1e-6 probability guard is audited; it activates {d["primary_guard_count"]} times in primary fits and {d["bootstrap_guard_count"]} times in bootstrap fits.'))

    add(3,'3. Causal Methods: uncertainty and diagnostics','Execution details that make the two estimates comparable',
      table([['Implementation choice','Execution'],['Held-out folds','Three treatment-stratified folds, seed 2026. Held-out counts: 202 controls/47 recipients, 203/46, and 203/46.'],
       ['Training rows','Each outer split has 498 training observations. OLS uses its 406, 405, or 405 controls; logistic propensity uses both arms.'],
       ['Bootstrap','Draw infants with replacement within each treatment arm. Keep every copy of an infant in its original fold, and refit scalers and models in each resample.'],
       ['Intervals',f'{meta["bootstrap_first"]} full-refit draws in version 1; {meta["bootstrap_other"]} per other version. The 2.5th and 97.5th percentiles form approximate 95% intervals.'],
       ['Implementation verification','A separate known-effect simulation with confounding and a quadratic baseline checks both formulas before applying them to IHDP.']],
       [133,359],'Both methods use the same resamples, target, covariates, and folds. Intervals condition on arm counts and recorded folds and exclude identification uncertainty.'),
      fig('overlap_weights','Held-out propensities and control odds weights. These diagnostics apply across versions because the cohort and propensity specification do not change.',200),
      p(f'The weighted control effective sample size is {d["control_ess"]:.1f} out of 608; maximum weight is {d["max_control_weight"]:.3f}. No recipient score lies outside the fitted control-score range. These one-dimensional checks are useful but do not prove joint support or CIA.'),
      p(f'IPW reduces the maximum absolute standardized mean difference from {d["max_abs_smd_before"]:.3f} to {d["max_abs_smd_after"]:.3f}; all 25 recorded covariate means are within 0.10 after weighting. The original recipient SD is the fixed denominator. This improves measured balance without establishing balance on omitted variables.'))

    all_rows=[['Ver.','OLS: estimate [95% interval]','IPW: estimate [95% interval]','Known ATT']]
    for rep in range(1,11):
      q=results[results.version==rep].set_index('method');a=q.loc['OLS regression (ATT)'];b=q.loc['IPW (ATT)']
      all_rows.append([str(rep),f'{a.estimate:.3f} [{a.ci_low:.3f}, {a.ci_high:.3f}]',f'{b.estimate:.3f} [{b.ci_low:.3f}, {b.ci_high:.3f}]',f(a.known_att)])
    add(4,SECTIONS[4],'Point estimates and confidence intervals for both methods',
      prompt('effects'),table(all_rows,[40,194,194,64],'Each row is a separate outcome setting for one shared cohort. All intervals are approximate percentile bootstrap intervals; draw counts are documented above.'),
      fig('primary_intervals','Primary version. Both intervals contain the known expected ATT. Interval overlap alone is not a formal equality test.',158),
      p('All point estimates are positive. Most settings recover effects close to four, while version 9 has wider intervals and greater disagreement. Retaining every version makes that difficult result visible rather than relying only on the primary example.'))

    metrics=[['Metric across ten versions','OLS','IPW']]
    for label,col in [('Mean estimate','mean_estimate'),('Mean signed error','mean_error'),('Mean absolute error (MAE)','mae'),('Root mean squared error (RMSE)','rmse'),('Mean interval width','mean_ci_width')]:metrics.append([label,f(summary.loc['OLS regression (ATT)',col]),f(summary.loc['IPW (ATT)',col])])
    add(4,'4. Method Comparison','Effect agreement, precision, and sensitivity are different properties',
      prompt('comparison'),
      p(f'Both estimators target ATT for the same recipients. OLS predicts untreated outcomes, while IPW constructs a weighted control comparison. Their primary estimates differ by {ols.estimate-ipw.estimate:.3f} units and triangulate on a benefit near four. OLS has a narrower interval, but its precision depends on its outcome specification; IPW can be variable through estimated weights.'),
      table(metrics,[296,98,98],'These are descriptive comparisons across ten shared-cohort outcome settings, not independent clinical replications.'),
      fig('errors_by_version','Signed error relative to known ATT. Positive values overestimate and negative values underestimate the expected recipient effect.',169),
      p(f'OLS is closer to truth in {d["ols_smaller_error_versions"]} of ten versions. Version 9 gives OLS 4.662 versus IPW 2.912, with broad intervals, showing outcome-setting sensitivity. Agreement in version 1 does not establish universal robustness or rule out shared identification bias.'),
      p('A pooled OLS coefficient can average heterogeneous effects differently, but that is not the estimator used here. The observed differences reflect reconstruction strategy and estimation error, not intentionally different estimands.'))

    error_rows=[['Ver.','OLS absolute error','IPW absolute error']]
    for rep in range(1,11):
      q=results[results.version==rep].set_index('method');error_rows.append([str(rep),f(q.loc['OLS regression (ATT)','absolute_error']),f(q.loc['IPW (ATT)','absolute_error'])])
    known=pd.read_csv(R/'known_att_calculation.csv').iloc[0]
    add(5,SECTIONS[5],'Evaluate estimated ATT directly against known expected effects',
      prompt('truth'),
      p('Ground truth is available. Each file supplies expected outcomes mu1 and mu0. The known ATT is mean(mu1 - mu0) among the same 139 recipients, not the raw outcome gap or a realized noisy counterfactual contrast. The simulator fixes this recipient average at four while individual expected effects vary.'),
      eq(f'Version 1: mean(mu1 | T=1) = {known.mean_mu1:.9f}<br/>           mean(mu0 | T=1) = {known.mean_mu0:.9f}<br/>Known ATT = sum_recipient(mu1 - mu0) / 139<br/>          = {known.sum_expected_effects:.6f} / 139 = 4.000000'),
      table(error_rows,[58,217,217],'Absolute error is the distance from the known expected ATT. All oracle fields are withheld from fitting and primary model selection.'),
      p(f'In version 1, OLS misses the target by {ols.absolute_error:.3f} units and IPW by {ipw.absolute_error:.3f}. Across versions, OLS has MAE {summary.loc["OLS regression (ATT)","mae"]:.3f} and RMSE {summary.loc["OLS regression (ATT)","rmse"]:.3f}; IPW has {summary.loc["IPW (ATT)","mae"]:.3f} and {summary.loc["IPW (ATT)","rmse"]:.3f}. This favors OLS under the fixed specifications examined.'),
      p('Both methods contain the known target in all ten intervals. Ten dependent outcome versions, and particularly broad intervals in difficult settings, do not establish nominal 95% population coverage. Good benchmark recovery is methodological evidence, not new clinical evidence.'))

    pivot=sensitivity[sensitivity.version==1].pivot(index='variant',columns='method',values='estimate')
    sens_rows=[['Prespecified alternative: version 1','OLS ATT','IPW ATT']]
    for name in ['Primary','Linear-only OLS','Richer propensity','Cap control weights at 95th percentile','Cap control weights at 99th percentile']:
      sens_rows.append([name,f(pivot.loc[name,'OLS regression (ATT)']),f(pivot.loc[name,'IPW (ATT)'])])
    seed1=splits[splits.version==1].groupby('method').estimate.agg(['min','max'])
    add(5,'5. Evaluation: sensitivity analysis','Answer the conditional requirement and assess robustness without hiding ground truth',
      prompt('no_truth'),
      p('This branch is not required for the main goodness assessment because known effects are available. In a setting without ground truth, refutation and sensitivity checks can probe dependence on modeling choices, but cannot generally prove that an estimate is causally correct. The linked DoWhy guide describes such checks.'),
      p('<link href="https://www.pywhy.org/dowhy/v0.11/user_guide/refuting_causal_estimates/refuting_effect_estimates/index.html" color="#216785">DoWhy > Refuting causal estimates</link>. No DoWhy refutation result is claimed or substituted for the available benchmark evaluation.'),
      p('As additional robustness checks here, keep fixed alternatives for linear-only OLS, a richer propensity with six squares, 95th/99th percentile control-weight caps, and split seeds 2026-2030. Run every alternative in all ten versions and retain all results.'),
      table(sens_rows,[312,90,90],'Sensitivity point estimates only; alternative-specific confidence intervals are not computed. Changing only the outcome model leaves IPW unchanged; changing only weights leaves OLS unchanged.'),
      p(f'Across the five split seeds, version-1 OLS ranges from {seed1.loc["OLS regression (ATT)","min"]:.3f} to {seed1.loc["OLS regression (ATT)","max"]:.3f}; IPW ranges from {seed1.loc["IPW (ATT)","min"]:.3f} to {seed1.loc["IPW (ATT)","max"]:.3f}. These ranges are not confidence intervals.'),
      p('Capping trades bias for stability and generally changes ideal ATT weighting. Linear-only OLS can outperform quadratic OLS in some settings; more flexibility is not uniformly better. No primary model is replaced after inspecting the answer key, and stability cannot rule out hidden confounding.'))

    add(6,SECTIONS[6],'Core finding, its limits, and concrete extensions',
      prompt('summary'),
      p(f'Under the stated assumptions, both OLS and IPW recover a positive recipient effect close to four simulated units in the primary setting: {ols.estimate:.3f} and {ipw.estimate:.3f}. OLS has lower average error and narrower intervals in this ten-version collection. Their agreement supports limited sensitivity to these two estimation strategies in version 1, while the difficult ninth outcome setting shows that precision and agreement can deteriorate.'),
      prompt('limitations'),
      p('Outcomes are semi-synthetic and do not establish clinical IQ gains. Only 139 recipients are available, and the ten versions reuse one cohort. CIA, SUTVA, and recipient support remain assumptions; source selection and omitted race information are relevant concerns. OLS can miss functional form or extrapolate, and IPW can depend on unstable or misspecified weights. Approximate bootstrap intervals exclude identification uncertainty and use only 200 draws in most versions.'),
      prompt('future'),
      p('Examine joint baseline support and investigate whether additional source variables strengthen the adjustment argument. Predeclare OLS interactions or splines and propensity specifications evaluated for balance, keeping oracle effects out of model selection. Increase bootstrap draws, especially in version 9, and repeat split checks to assess interval stability. Evaluate further outcome mechanisms and independent cohorts before generalizing the apparent OLS advantage.'),
      box('Retain the recipient target','Any future restriction that excludes recipients must be labeled as a changed target and evaluated against its own corresponding known effect. Comparing different populations under a shared ATT label would undermine the method comparison.'))

    add(7,SECTIONS[7],'Repository, complete standalone code, and reproducibility',
      prompt('repository'),
      p('<link href="https://github.com/sovinbirla/causal-inference-in-python-code" color="#216785">https://github.com/sovinbirla/causal-inference-in-python-code</link>'),
      p('The accompanying ihdp_ols_ipw_att folder contains the complete implementation, raw data and manifest, executed notebook, this PDF, figures, results, configuration, pinned requirements, and a comprehensive README. It is self-contained: no earlier analysis folder supplies fitted models or saved comparison estimates.'),
      table([['Reproduction route','Steps'],['Notebook','Install requirements, select the environment in Jupyter, and Run All in ihdp_ols_ipw_att.ipynb. All fitting functions and configuration are embedded in the notebook.'],
       ['Python pipeline','Run python analysis.py, then python build_report.py. To regenerate the executed notebook too, run python make_notebook.py.'],
       ['Data verification','All ten CSV hashes are checked. Bundled original-unit records validate the numerical EDA mapping. Model inputs remain the released X with the documented x14 recode.'],
       ['Saved evidence','Results include 20 primary estimate/interval rows, 2,300 paired bootstrap draws, known-ATT calculations, balance, overlap diagnostics, sensitivity results, folds, and run metadata.']],
       [134,358],'The README documents full commands, expected runtime, output files, and the scope of inference.'),
      h('Sources'),
      p('Provided course Notebooks 01-05, especially Notebook 04: Regression as an Outcome Model and Non-Linearities in Linear Regression, and Notebook 05: Inverse Propensity Weighting and bootstrap. The provided project proposal defines the recipient target and specifications.'),
      p('<link href="https://github.com/AMLab-Amsterdam/CEVAE/tree/9081f863e24ce21bd34c8d6a41bf0edc7d1b65dd/datasets/IHDP/csv" color="#216785">Pinned CEVAE dataset</link>; Louizos et al. (2017), <link href="https://arxiv.org/abs/1705.08821" color="#216785">Causal Effect Inference with Deep Latent-Variable Models</link>; <link href="https://github.com/vdorie/npci/blob/ba08244f35575831d81990c505e70f4fc2e69d80/examples/ihdp_sim/data.R" color="#216785">pinned NPCI source selection and variable order</link>. Dataset construction calibrates the known expected recipient mean to four; the expected-outcome fields are evaluation only.'))
    return out
