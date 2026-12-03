"""Plain-language narrative. Numerical tables are supplied by the PDF builder."""

def create_pages():
    pages=[]
    def page(title, subtitle, *blocks):
        pages.append(dict(title=title, subtitle=subtitle, blocks=list(blocks)))
    def p(text): return ('p',text)
    def h(text): return ('h',text)
    def box(title,text): return ('box',title,text)
    def tab(key,caption): return ('table',key,caption)
    def fig(key,caption): return ('figure',key,caption)

    page('Understanding the IHDP study','A plain-language edition of the final project report',
         p('Sovin Birla | Causal Models<br/>Expanded reader edition | November 30, 2026'),
         p('This report explains the completed study from the beginning. It assumes no background in statistics or causal inference. The numbers come from the original analysis; the explanations, worked examples, and reading aids are expanded.'),
         box('The central finding','The methods generally recover the known average benefit in this simulated testing dataset. Estimating which individual profiles benefit most is harder, and one especially difficult version of the data exposes substantial uncertainty.'),
         h('Three ideas to keep in mind'),
         p('<b>We are testing methods.</b> The dataset combines real background characteristics with computer-generated outcomes. It allows us to check answers that would usually be unknowable.'),
         p('<b>The known average benefit is four benchmark units.</b> These units belong to the simulation. They cannot be translated into four IQ points, a percentage improvement, or a clinical recommendation.'),
         p('<b>An average is only part of the story.</b> A method can estimate the overall benefit reasonably well while making large mistakes about how benefit varies across people.'),
         h('How to use this edition'),
         p('Read straight through for the full explanation. Use the contents and PDF bookmarks to jump to a question. Worked examples explicitly labeled hypothetical explain the ideas; tables labeled study results contain actual findings. A glossary and the complete interval table appear near the end.'),
         p('This is a separate explanatory copy. It does not replace the original technical report, change its estimates, or present a new analysis.'))

    page('Contents and reading routes','Find the question you want answered',('contents',),
         box('A shorter first reading','Start with the research question, the simulated dataset, the first results, the accuracy comparison, the difficult ninth version, and the conclusion. The later method and glossary pages can fill in unfamiliar terms.'),
         p('Each numbered section is designed to be read on its own. The figures are redrawn from saved results with larger labels; their explanations say what to look at, what it means, and what it cannot establish.'))

    page('1. What question are we trying to answer?','A difference between groups is not automatically a treatment effect',
         p('The study asks: <b>among the infants who received the intervention, how much did receiving it change their outcome, on average?</b> A second question asks whether the expected change differs across infants with different background characteristics.'),
         p('To understand the first question, imagine two possible futures for the same infant. In one, the infant receives the program. In the other, the infant does not. The treatment effect is the difference between those two outcomes. In an ordinary study, we see only the future that actually happened.'),
         box('A hypothetical example','Suppose an infant would score 7 with a program and 3 without it. The effect is 4. A different infant might score 7 with the program and 6 without it, giving an effect of only 1. The same treated outcome can hide very different benefits.'),
         p('The unobserved alternative is called a <b>counterfactual</b>. Causal analysis tries to reconstruct that alternative using a defensible comparison. It does not simply compare everyone who received treatment with everyone who did not.'),
         h('Whose average are we estimating?'),
         p('The primary target is called the <b>average treatment effect on the treated</b>, abbreviated ATT. It averages the effects for the 139 recipients. It does not average over all 747 infants and does not automatically describe future patients or everyone who could be offered the program.'),
         p('That choice matters here because the benchmark removes a particular subset of treated observations. Estimating an effect for the full cohort would demand stronger extrapolation into a group with no treated observations after that removal. Focusing on recipients narrows the question, although it still requires comparable untreated observations.'),
         box('What this means','An ATT estimate near 4 says that the recipient group has an estimated average gain near four simulation units relative to its own untreated alternative. It does not say that every recipient gains four units.'))

    page('2. What kind of data is IHDP here?','Real background records, simulated outcomes, and a hidden answer key',
         p('IHDP stands for the Infant Health and Development Program. The original setting involved premature, low-birth-weight infants and developmental support. This project uses a public research benchmark derived from that setting, rather than the original trial outcomes [1-3].'),
         p('A <b>benchmark</b> is a test environment for comparing methods. This one is <b>semi-synthetic</b>: it retains real background characteristics but generates the outcome numbers by computer. That combination gives methods realistic-looking inputs and gives evaluators an answer key.'),
         p('The files contain each infant\'s observed simulated outcome and additional evaluation fields. The fields called mu0 and mu1 give the expected simulated outcome without and with treatment for that infant\'s profile. Their difference is the expected effect for that profile.'),
         box('Why an answer key is useful','In a real program evaluation, two methods can agree and both be wrong. Here we can directly compare their answers with the known simulated effects. Agreement can therefore be checked against accuracy, not merely against another method.'),
         h('Why the answer is 4 in every version'),
         p('In the ten supplied files, the average of mu1 minus mu0 over recipients equals 4.000 every time. That is a property of these supplied simulated outcomes, not ten independent discoveries that a real intervention raises outcomes by exactly four units. Individual profile effects and the difficulty of estimating them still vary across versions.'),
         p('There is also a distinction between an <b>expected effect</b> and a single realized outcome difference. Random outcome noise makes the realized treated-versus-counterfactual average 4.012 in the first file, while its expected-effect answer key is 4.000. The report consistently evaluates against the expected-effect answer key.'),
         box('What this means','The study tells us how these analysis methods behave on a known-effect test. It does not independently establish the real program\'s clinical effectiveness or tell us how to convert simulation units into a real test score.'))

    page('3. What is in each file?','The sample, the variables, and the initial data checks',
         tab('data','Study data: the same sample structure appears in all ten files.'),
         p('A background characteristic is something recorded before treatment. The statistical word is <b>covariate</b>. A covariate that helps cause both treatment selection and the outcome can create confounding: an apparent treatment difference partly produced by a pre-existing difference.'),
         p('The source loader identifies six numerical covariates and nineteen binary covariates. A binary variable has two categories. The public columns are named x1 through x25; the analysis does not have a verified dictionary that safely maps each name to a specific clinical or maternal characteristic. It therefore avoids claims such as "older mothers benefit more."'),
         h('What was checked and changed?'),
         p('All files had the expected 747 rows and 30 columns, with no missing or non-finite values. No duplicate rows or duplicate treatment-and-background profiles were found. One binary column, x14, used 1 and 2; it was recoded to 0 and 1 without changing the information. No infant was removed and no outcome was transformed.'),
         p('Some models rescale their inputs so that differently sized variables do not receive arbitrary advantages in fitting. That rescaling is learned from training observations only. Clean input data make the calculation more reliable; they do not establish that the comparison is causally fair.'),
         p('In the first version, recipients average 6.432 and controls average 2.411. Their standard deviations are 1.109 and 1.596: controls have more spread in observed outcomes by this measure. Those outcome levels and their spread are not treatment benefits; the raw gap still mixes treatment with background differences.'),
         h('Ten files do not mean ten times as many infants'),
         p('The ten versions have identical background records and treatment labels. What changes is the simulated outcome setting. Think of running ten different tests on the same group of profiles. The study therefore analyzes each file separately. Treating the files as 7,470 independent infants would exaggerate how much independent information is available.'))

    page('4. What must be true for a causal interpretation?','The assumptions behind the comparison',
         p('The source trial began as a randomized study, but the benchmark deliberately removes treated children with non-white mothers [2]. After that selection, the remaining treatment groups cannot simply be treated as freshly randomized. Adjustment is needed, and its causal meaning depends on assumptions.'),
         tab('assumptions','The assumptions in everyday language. They are requirements for interpretation, not facts proved by fitting a model.'),
         p('For the recipient average, the key comparison assumption is about the untreated alternative: once we account for the recorded background variables, comparable controls must tell us what recipients would have experienced without treatment. The secondary analysis of varying effects uses a stronger assumption about both treatment alternatives.'),
         h('Why adjusting for everything is not the rule'),
         p('Adjustment should use relevant information recorded before treatment. A variable produced by treatment can be part of the route through which treatment works. Controlling for it could erase part of the effect we want to measure. Other poorly chosen adjustments can introduce an artificial relationship. The working analysis therefore uses the supplied baseline covariates.'),
         box('What this means','A well-balanced table or a narrow confidence interval cannot prove that every important background cause was measured. The numerical findings are interpreted under these assumptions. Missing causes and missing comparisons remain different problems from ordinary statistical uncertainty.'))

    page('5. How were the methods tested fairly?','Keep the answer key separate and test on observations left out of training',
         p('The fitting functions receive only the background variables, treatment label, and observed outcome. The simulated counterfactual and expected-outcome fields are kept separate from fitting and model selection. Otherwise a method could appear accurate by using information that an actual evaluator would never possess.'),
         h('A three-part training-and-testing rotation'),
         p('The infants are split into three groups, with similar treatment proportions. To make a prediction for the first group, the model learns from the other two. The process repeats so every infant receives a prediction from a model that did not train on that infant. This is called <b>cross-fitting</b>.'),
         box('An everyday analogy','A student should be evaluated on questions outside the set they used to prepare. Here the separation is between observations: an infant\'s own outcome is left out when making that infant\'s fitted prediction. The simulated answer key is also withheld from choosing model settings.'),
         p('Each training rotation contains roughly 93 treated infants and 405 controls. That is a fairly small treated training sample for complex models. The study limits model flexibility and uses the same folds for the primary methods, so changes caused by the split do not get mistaken for differences between methods.'),
         h('Checks before applying the methods to IHDP'),
         p('A separate simulated example had a known effect of 2.5. Regression adjustment estimated 2.477, weighting estimated 2.427, and the combined method estimated 2.479. An additional exact arithmetic check tested the combined estimator when the untreated prediction error was zero. These checks help detect implementation errors; they do not prove the methods will work for every outcome pattern.'),
         p('Model settings were fixed rather than selected by whichever answer was closest to the simulated truth. Cross-fitting reduces the chance of flattering results caused by overfitting, but an inappropriate model can still make systematic mistakes on observations it has not seen.'))

    page('6. Method one: predict the missing alternative','Regression adjustment builds a comparison for the actual recipients',
         p('The first method learns how background characteristics relate to the outcome among untreated infants. It then uses that relationship to predict what each treated infant might have scored without treatment. The difference between the actual treated outcome and that predicted untreated outcome is averaged over recipients.'),
         fig('regression_example','Actual first-version results, rounded to three decimals. The untreated prediction concerns recipients; it is not the ordinary average of the control group.'),
         p('In the first version, recipients\' observed average is 6.432. The model predicts an untreated recipient average of 2.456. Their difference is 3.976, the regression-adjusted estimate. The ordinary control average is 2.411, which describes a different set of background profiles.'),
         h('What the model allows'),
         p('The primary model uses all 25 background variables and squared terms for the six numerical variables. Squared terms allow some curvature instead of requiring every relationship to be a straight-line change. The model is still restricted: it cannot represent every complicated pattern.'),
         p('The technical name is <b>regression adjustment</b>, shortened to RA in the original report. Its strength is that it directly reconstructs the comparison needed for recipients. Its weakness is that an inaccurate untreated-outcome model can give plausible-looking but wrong predictions, especially for recipient profiles poorly represented among controls.'),
         box('What this means','The answer depends on whether untreated outcomes can be predicted well for recipient-like profiles. The calculation is more targeted than reading one treatment coefficient from a general regression, because it explicitly averages over the people who actually received treatment.'))

    page('7. Method two: build a fairer control average','Propensity weighting changes how much each untreated observation counts',
         p('The second method focuses on treatment selection. It estimates how likely each infant was to be treated based on recorded background variables. That estimated chance is called a <b>propensity score</b>. A model called logistic regression estimates these chances between zero and one.'),
         p('Untreated infants whose profiles look more like profiles found among recipients receive more influence in the comparison. Other untreated infants receive less influence. No extra infants are created and their outcomes do not change; only their contribution to a weighted average changes.'),
         box('A hypothetical weight example','For a recipient-targeted analysis, a control\'s weight is its estimated treatment chance divided by its estimated non-treatment chance. A score of 0.20 gives weight 0.20/0.80 = 0.25. A score of 0.50 gives weight 1.00. The second control therefore contributes four times as much to the weighted control average.'),
         p('Recipients each keep weight one. The method compares their ordinary outcome average with the normalized weighted control outcome average. "Normalized" means dividing the weighted outcome total by the total control weight, so the result is an average on the original outcome scale.'),
         h('Actual result and the central risk'),
         p('In the first version, the estimated effect is 3.921. This is close to the known value of 4.000, although less close than the regression estimate in that version. The method is called ATT weighting or inverse-probability weighting, often shortened to IPW.'),
         p('Weighting can work well when the treatment-selection model creates a fair comparison. It can also become unstable if a few controls receive disproportionate influence or if the selection model misses important relationships. Predicting who gets treated accurately is not the only goal: the weighted groups should actually resemble one another on the background characteristics.'),
         box('What this means','Weighting tackles the composition of the comparison group. Regression tackles prediction of the missing outcome. They approach the same recipient effect from different directions, which makes their comparison informative.'))

    page('8. Method three: combine prediction and weighting','Doubly robust estimation uses a prediction-error correction',
         p('The third method starts with the same untreated predictions used by regression adjustment. It then asks whether those predictions tend to be too high or too low among controls that have been weighted toward recipient-like profiles. It uses those weighted prediction errors to correct the first estimate.'),
         box('How to understand the correction','If a model predicts untreated outcomes that are too high for relevant controls, it may also be overstating recipients\' untreated alternative. Reducing that alternative raises the estimated treatment benefit. Errors in the opposite direction can lower the estimated benefit.'),
         h('What happened in the first version'),
         p('Regression adjustment gives 3.976. The combined method adds a correction of about 0.130, producing 4.106. The correction is calculated from weighted control prediction errors, divided by the 139 recipients. It moves the estimate upward; in this version it also moves it farther from the known value of 4.000.'),
         p('The technical name is <b>doubly robust estimation</b>, shortened to DR. The name refers to a mathematical protection: under the causal assumptions and suitable conditions, the estimate can approach the correct effect as the sample grows if either the untreated-outcome model or the treatment-selection model is correct. Both do not have to be correct simultaneously.'),
         h('What the name does not promise'),
         p('It does not mean twice as accurate, immune to hidden confounding, or certain to outperform the simpler methods with 139 recipients. The correction itself can add variability. If both models are poor, the mathematical protection may not apply.'),
         p('There is also a small implementation distinction. Weighting divides its weighted control outcome total by the total control weight, 153.934 in the primary design. The combined residual correction divides by the recipient count, 139. Those denominators need not match exactly in a finite sample, so the estimates need not agree even when they share the same fitted components.'),
         box('What this means','The combined estimator is useful as an additional check and can protect against one kind of model failure. The actual error and uncertainty still have to be measured. Its more sophisticated name is not evidence that its answer is better.'))

    page('9. Did weighting make the groups more comparable?','Understanding balance and the 0.10 guideline',
         fig('balance','Each dot shows a measured background difference between recipients and controls. After weighting, every dot is left of the 0.10 guide. Smaller differences are better for this diagnostic.'),
         p('The study uses a <b>standardized mean difference</b> to put background differences on a comparable scale. It divides each difference in group averages by the original recipient group\'s standard deviation, a measure of how spread out that characteristic is. The same denominator is retained before and after weighting.'),
         p('Before weighting, only 9 of the 25 variables had an absolute standardized difference below 0.10. After weighting, all 25 did. The largest difference fell from 0.609 to 0.080. These are substantial improvements in the measured, one-variable-at-a-time comparisons.'),
         box('What 0.10 does and does not mean','The 0.10 threshold is a diagnostic convention. It is not a 10% chance of bias, a 10% difference in treatment benefit, or a pass mark that proves the comparison is causal.'),
         p('The result gives us a reason to take the weighted comparison seriously. However, good balance on recorded averages cannot reveal an unrecorded cause. It can also miss differences in combinations of variables, their variability, or other aspects of their distributions. Later we will see that weighting can be well balanced and still struggle to estimate the outcome effect accurately.'))

    page('10. Were there enough useful comparisons?','Overlap, effective sample size, and sparse profiles',
         p('For every recipient-like profile, we need information about what happens without treatment. This requirement is called <b>overlap</b> or support. The estimated treatment chances range from about 0.004 to 0.608 among recipients, and 0.002 to 0.677 among controls. Every recipient\'s score falls inside the control score range.'),
         p('That is reassuring as a first check. It does not show that every recipient has an almost identical control across all 25 variables. Compressing a complicated profile into one score can hide gaps in the original background space.'),
         tab('weights','Actual weight and sample diagnostics. A weight is influence in a calculation, not a count of newly observed infants.'),
         h('Why 608 controls can act like fewer observations'),
         p('If every control had equal influence, information would be spread evenly. When influence is uneven, fewer observations drive the answer. The <b>effective sample size</b> summarizes that concentration: here the weighted control group has an effective size of about 267 rather than 608. This is a diagnostic based on weights, not a literal new sample size or a count of exact matches.'),
         p('A few recipient patterns are especially sparse: x18 has just one recipient in its zero category, and x23 has just two in its one category. Estimates involving these patterns can depend heavily on very little information. The labels are anonymous, so we cannot safely give these patterns clinical names.'),
         p('No recipient is dropped and no narrower recipient population is substituted. A tiny numerical safeguard would clip near-zero or near-one predicted probabilities, but it activates zero times in the primary analysis. The conclusions are therefore not the result of silently deleting difficult recipient cases.'),
         box('What this means','The design has usable comparison information, with encouraging measured balance. It still has information limits. The raw number of records is not the same as the number of equally informative comparisons.'))

    page('11. What did the first outcome version show?','A close-to-four result, with different levels of uncertainty',
         tab('first_results','Actual first-version results. The known expected recipient effect is 4.000. The interval is an approximate 95% bootstrap interval.'),
         fig('first_intervals','Dots are estimated average effects; lines show uncertainty intervals. The vertical line marks the known benchmark answer. Each method uses the same recipient group.'),
         p('All three adjusted point estimates are close to four and all their intervals include four. The estimates also point in the same positive direction. This is encouraging evidence of average-effect recovery for this outcome setting.'),
         p('Regression adjustment has the narrowest interval among the adjusted methods here: 3.712 to 4.243. The combined method ranges from 3.749 to 4.638. A wider range reflects more resampling variation in that estimator; it is not a larger range of effects across individual infants.'),
         h('Why the unadjusted estimate looks good here'),
         p('The raw comparison gives 4.021, which is slightly closer to four than regression adjustment is in this file. That success does not undo the background imbalance. A biased comparison can happen to land near the truth in one outcome setting. Looking across all ten versions is necessary to see whether that apparent success is reliable.'),
         p('The methods share the same infants, so their overlapping intervals should not be treated as independent confirmations or a formal test that their answers are identical. They offer several views of one dataset under related assumptions.'))

    page('12. Do the results hold across all ten versions?','Use all versions rather than choosing the most flattering example',
         tab('all_estimates','Every primary point estimate from the original report. The target is the recipient average, and the benchmark answer is 4.000 in every row.'),
         p('In most versions, the adjusted estimates cluster near four. Versions 9 and 10 are harder. Version 9 is especially striking: the raw comparison rises to 12.099, while regression gives 4.662, weighting gives 2.912, and the combined method gives 4.937.'),
         p('These comparisons separate an example from a general pattern. The first version showed that an unadjusted result could look convincing. The ninth shows that the same unadjusted procedure can miss badly when the simulated outcome relationship changes, even though the infants and their treatment labels are unchanged.'),
         p('All ten rows remain in the summaries. The study does not discard the ninth version or select a favorable subset after seeing the errors. Doing so would hide exactly the sort of difficult setting that a benchmark is meant to expose.'),
         box('What this means','The adjusted methods broadly recover the average better than the raw comparison. Their agreement is not perfect, and it weakens in the difficult outcome settings. A claim that they always give the same answer would overstate the evidence.'),
         p('Remember that the ten rows reuse one cohort. They provide ten tests under different simulated outcomes, not ten independent studies of a clinical program.'))

    page('13. Which method was most accurate?','Three ways to describe errors, and why they differ',
         tab('accuracy','Actual average-effect accuracy across all ten versions. Smaller absolute error and stress-sensitive error are better. All entries use benchmark outcome units.'),
         h('Average absolute error: typical distance from the answer'),
         p('For each version, subtract the known effect from the estimate, ignore whether the result is above or below, and then average those distances. This is <b>mean absolute error</b>, or MAE. An estimate of 3.8 and one of 4.2 are each 0.2 away from a target of four.'),
         p('Regression\'s MAE is 0.152, compared with 0.242 for weighting, 0.199 for the combined method, and 1.043 for the raw comparison. Under the primary fixed settings, regression therefore has the smallest average absolute mistake. This is an error in outcome units, not a 15.2% error rate.'),
         h('Signed error and larger mistakes'),
         p('A signed average error retains direction. Regression averages 0.066 above the truth; weighting averages 0.117 below it; the combined method averages 0.122 above it. Positive and negative mistakes can cancel, so a small signed average alone does not show consistently good estimates.'),
         p('The technical metric <b>root mean squared error</b>, or RMSE, squares mistakes before averaging and then takes the square root. Its practical purpose is to penalize occasional large misses more strongly. The raw comparison\'s RMSE of 2.583 is much larger than its MAE of 1.043 because version 9 is a large miss.'),
         box('A paired comparison','Regression has a smaller absolute error than weighting in 9 of the 10 versions, and a smaller error than the combined method in 6. Its mean paired advantage is 0.090 and 0.047 units, respectively. These are descriptive comparisons of shared-cohort tests, not a formal claim of superiority in every possible dataset.'))

    page('14. Why is the ninth version so important?','A difficult outcome pattern exposes weakness that balance alone misses',
         p('Version 9 has factual outcomes reaching 255.044. Its expected recipient effects range from about -98.464 to +42.674, even though their average is four. This means the overall average combines some very large positive and negative profile effects.'),
         p('Nothing about the background variables or treatment labels changed. The propensity scores, weights, and measured balance diagnostics are therefore the same as in the first version. The outcome relationship is what makes this setting much harder.'),
         tab('stress','Actual version-9 results. Wide intervals allow considerable uncertainty, and some include both negative and positive average effects.'),
         p('The raw comparison is 12.099 and its interval, 9.433 to 14.061, misses the known four-unit answer completely. This is an important example of an estimate that looks positive and reasonably precise but answers the causal question poorly.'),
         p('Regression is closer, at 4.662, but its interval is 0.088 to 8.733. Weighting and the combined method have even wider intervals that cross zero. If the answer key were unavailable, those intervals would not support a precise claim about the size, and for those two methods even the sign, of the average effect in this version.'),
         box('What this teaches','Getting the background comparison right and modeling the outcome well are different tasks. Favorable balance can coexist with large effect-estimation uncertainty. A difficult case should change how strongly we interpret the result, not disappear from the report.'),
         p('This version also affects which heterogeneity method looks best under an average error measure. The later pages distinguish frequent modest mistakes from occasional very large ones, rather than collapsing all performance into one ranking.'))

    page('15. What do the uncertainty intervals mean?','How the bootstrap works, and the limits of its reassurance',
         p('A point estimate is the single number produced from this dataset. A confidence interval describes statistical uncertainty around the target under a particular procedure and its assumptions. It is not the range of individual benefits, and it does not measure uncertainty from every possible source.'),
         h('Rebuild the calculation on many resampled datasets'),
         p('The study uses a <b>bootstrap</b>. It repeatedly draws from the observed infants with replacement, so an infant can appear more than once in a resampled dataset. It samples recipients and controls separately, keeping the original arm sizes, and refits the models every time.'),
         p('There are 200 resamples for each outcome version, with 500 for the first. The bottom and top 2.5% of the resulting estimates define the endpoints of the percentile interval. Repeating the complete fitting process matters: treating fitted predictions as fixed would leave out some model-fitting variation.'),
         p('When an infant is resampled more than once, all copies stay in that infant\'s original cross-fitting group. Otherwise one copy could leak its outcome into training for another copy of the same infant.'),
         h('How to read "95%" carefully'),
         p('For a well-calibrated confidence procedure, the long-run goal is that about 95% of intervals from comparable repeated studies contain the target. That does not mean this observed interval gives a literal 95% probability that a fixed true effect is inside it. Here the intervals are approximate, and the study does not establish that their long-run calibration is exactly 95%.'),
         box('Why 10 out of 10 is not proof','All adjusted intervals include the answer key in all ten files. That is reassuring as a diagnostic, but the files are few and reuse the same cohort. Very wide intervals are also more likely to include four. These containment counts are not a formal coverage study.'),
         p('The bootstrap resamples a recipient population under fixed arm sizes and original folds, while the answer key summarizes the particular recorded recipients. That target distinction is another reason to treat containment as a check rather than an exact coverage claim. Hidden confounding and an incorrect causal story are outside what these intervals repair.'))

    page('16. Would small computational choices change the answer?','Split stability and the number of bootstrap repetitions',
         p('The original analysis tests two different kinds of repeatability. Changing the cross-fitting split asks whether the result depends on which infants were used together in training. Increasing bootstrap repetitions asks whether the estimated uncertainty endpoints are still moving because only finitely many resamples were generated.'),
         tab('split','Range of estimates across five three-fold splits. The final column averages each version\'s range across the ten versions.'),
         p('For the first version, regression moves from 3.976 to 4.020 across splits. Weighting moves from 3.706 to 3.921. The combined method moves from 3.955 to 4.106. These ranges are separate from the bootstrap intervals: they measure sensitivity to the training/testing partition, not the same uncertainty quantity.'),
         p('Across all versions, regression\'s average split range is 0.087, compared with 0.449 for weighting and 0.376 for the combined method. In version 9, the ranges reach 0.386, 2.517, and 2.484. The harder outcome setting therefore also makes partition choice more consequential.'),
         h('What changed from 200 to 500 resamples?'),
         p('In the first version, regression\'s interval changes from [3.710, 4.259] using the first 200 draws to [3.712, 4.243] using all 500. That is a small shift. The combined method changes from [3.805, 4.601] to [3.749, 4.638], showing more movement in the endpoints.'),
         box('What this means','The broad first-version interpretation survives these checks, and regression is more stable under the tested splits. The interval endpoints are still numerical estimates. Reporting many decimal places would not make the resampling uncertainty disappear.'),
         p('The same fixed random seeds make these checks reproducible. Reproducibility means someone can reconstruct the calculation; it is different from showing that the model assumptions are true.'))

    page('17. Does a more complicated model help?','Sensitivity to outcome and treatment-selection models',
         p('A <b>sensitivity analysis</b> changes a defensible analysis choice and checks what happens. Here the population and the known target stay the same. The following table compares average absolute error; lower is better.'),
         tab('model_sensitivity','Actual average absolute errors across all ten outcome versions. The primary settings are retained as the main analysis even when an alternative scores better.'),
         h('Changing how untreated outcomes are predicted'),
         p('Removing the six squared terms gives a simpler outcome model. Regression\'s error falls from 0.152 to 0.137, and the combined method\'s falls from 0.199 to 0.145. That modest improvement suggests the extra flexibility was not needed to achieve the best aggregate error in these particular tests.'),
         p('A constrained boosted-tree outcome model is more able to represent some nonlinear patterns. Nevertheless, its regression error is 0.187 and its combined-method error is 0.210, both worse than the respective primary results. With limited data, extra flexibility can learn noise or miss other patterns despite its richer form.'),
         h('Changing how treatment selection is predicted'),
         p('Adding squared numerical terms to the treatment-chance model lowers weighting error from 0.242 to 0.186, but raises the combined method\'s error to 0.235. Regression is unchanged because that estimator does not use the propensity model.'),
         box('What this means','There is no general rule that more complex models produce more credible causal estimates. Different model changes can improve one estimator and worsen another. The observed changes identify sensitivity under these settings; they do not prove one model is universally correct.'),
         p('The report shows all these fixed alternatives instead of replacing the main model with the one that looks best against the answer key. A real evaluation would not have that answer key available for selecting a model.'))

    page('18. What happens when we cap the largest weights?','Trading some resemblance for less concentration',
         p('Weight capping limits how much influence any control can receive. A 95th-percentile cap replaces weights above the threshold for the largest 5% of controls with that threshold. A 99th-percentile cap affects the largest 1%. It is the control weights that are capped, not the outcomes, the treatment effects, or 5% of the recipients.'),
         tab('caps','Actual average absolute errors across all ten versions. Regression does not use these weights, so it stays at 0.152.'),
         p('The 95th-percentile cap reduces weighting error from 0.242 to 0.096 and combined-method error from 0.199 to 0.160. The gentler 99th-percentile cap gives errors of 0.203 and 0.190. The larger intervention on influence performs better in this particular comparison.'),
         h('Why a cap can help'),
         p('A highly influential observation can make an estimate sensitive to that infant\'s particular outcome. Reducing its influence can reduce variability. This can matter even when the absolute maximum weight is not enormous, especially when an influential outcome is also unusual.'),
         h('Why the improvement is not a free upgrade'),
         p('The original weights are designed to reconstruct the recipient distribution. Changing them can weaken that reconstruction and introduce bias. Capping keeps the same stated recipient target in the evaluation, but the modified calculation no longer has the same exact weighting justification in general.'),
         box('What this means','The cap results suggest that influence concentration contributes to finite-sample error. They do not establish that the 95th-percentile cap will be best on a new dataset or that it preserves the same identification guarantee. Selecting it solely because it matches the known answer here would exploit information unavailable in a real study.'),
         p('This is the <b>bias-variance trade-off</b>: a change can reduce sensitivity to noisy observations while increasing systematic mismatch. The benchmark measures the net error in these tests, not every component of that trade-off.'))

    page('19. What if we leave out background information?','Omission matters more than adding a little irrelevant noise',
         tab('covariate_sensitivity','Actual average absolute errors. The omitted blocks are defined by column numbers; they are not verified clinical categories.'),
         p('Removing x1-x6 raises regression error from 0.152 to 0.637, weighting error from 0.242 to 0.645, and combined-method error from 0.199 to 0.807. Removing x7-x25 also worsens all three: their errors become 0.458, 0.412, and 0.491.'),
         p('The recorded background information is therefore doing meaningful work. The results do not look the same when large parts of the adjustment set are omitted. This is especially relevant because causal adjustment depends on comparing profiles that are similar on the right background causes.'),
         h('Adding five irrelevant variables'),
         p('A different check adds five independently generated random-noise variables. Regression error becomes 0.170 and combined-method error 0.208, both fairly close to their primary values. Weighting error becomes 0.198. A modest change in this exercise suggests the procedure is not completely derailed by that particular addition of irrelevant inputs.'),
         box('What this does not establish','Adding independent noise does not simulate an unrecorded confounder. A hidden cause could affect both treatment and outcome. Random noise is deliberately unrelated to them in its generating process. Surviving the noise test therefore cannot rule out hidden confounding.'),
         p('Similarly, omitting a whole block changes the fitting problem in many ways. The resulting error increase does not isolate the causal importance of one named variable or quantify the bias from any specific unmeasured cause. We cannot supply those substantive interpretations without the appropriate variable dictionary and a more targeted analysis.'),
         p('The practical lesson is to take the choice and measurement of background information seriously. A sophisticated estimator cannot be assumed to repair a badly incomplete adjustment set.'))

    page('20. Can we tell who benefits more?','A different and harder question than estimating one average',
         p('The primary analysis asks for one recipient average. The secondary analysis asks how expected benefit changes with background profiles. The technical term is <b>conditional average treatment effect</b>, or CATE: an expected effect for a given profile, not a directly observed personal treatment effect.'),
         box('A hypothetical example','Person A could have expected outcomes of 8 with treatment and 7 without: benefit 1. Person B could have expected outcomes of 6 and 2: benefit 4. A model that predicts who will score highest may choose A, while a model that predicts who benefits most should favor B.'),
         h('Three ways to estimate varying benefit'),
         p('<b>Interaction regression</b> lets the effect of treatment change with each recorded background variable. It is implemented as a separate linear outcome regression in each arm. The difference between their predictions gives the profile effect.'),
         p('<b>The T-learner</b> also fits an outcome model for each arm, but uses constrained boosted trees. These models learn patterns through a sequence of small prediction rules. The two predicted outcomes are subtracted to estimate benefit.'),
         p('<b>The X-learner</b> first uses the two outcome models to create estimated benefit values in the training data. It then learns benefit directly from those constructed values, with separate models in each arm, and combines their predictions using treatment chances. This extra stage can be helpful when group sizes differ [4].'),
         p('Here there are far more controls than recipients, so the X-learner is a reasonable method to test. Yet extra stages also inherit errors from the first predictions, and the treated group remains small. Its theoretical motivation is a reason to evaluate it, not a guarantee of improvement.'),
         box('What this means','Predicting the outcome, predicting the average effect, and predicting how effects differ are separate tasks. Success on one should not be used as a substitute for measuring success on the others.'))

    page('21. How accurate were the varying-effect predictions?','Why the average and median give different rankings',
         tab('heterogeneity','Actual errors in expected profile effects, evaluated only on held-out recipients. Each mean or median summarizes ten version-specific RMSE values.'),
         p('For each recipient, the predicted expected effect is compared with the known mu1-minus-mu0 effect. RMSE combines those person-profile errors, giving more weight to large mistakes. It does not compare the prediction with an observed personal effect; ordinary outcome noise makes those different concepts.'),
         p('In the first version, the T-learner has the smallest error: 0.560, versus 0.771 for interaction regression and 0.626 for the X-learner. All three average profile predictions are near four, but near-correct averages can conceal mistakes that cancel across recipients.'),
         h('A typical version versus a severe failure'),
         p('The T-learner has the smallest median version-level RMSE, 0.569. The median is the middle of the performance distribution, so one extremely difficult version does not dominate it. Interaction regression has the smallest mean RMSE, 2.126, because the mean is more affected by the large errors in difficult versions.'),
         p('In version 9, the errors are 11.872 for interaction regression, 14.070 for T-learning, and 17.098 for X-learning. These large numbers explain much of the difference between the mean and median summaries. The conclusion depends on whether we care more about typical performance or protection against large misses.'),
         box('What this means','There is no single unqualified winner for every interpretation of heterogeneity performance. The X-learner does not consistently improve on the simpler methods under these settings. That finding concerns these models, this recipient cohort, and these ten outcome versions; it is not a universal rejection of X-learning.'),
         p('The X-learner does not directly supply a single factual-outcome predictor in this implementation, so its factual-outcome error is left blank in the saved results. It is still evaluated on its intended output: expected benefit.'))

    page('22. Did the models exaggerate differences in benefit?','Read the predicted-benefit groups against the answer key',
         fig('groups','First outcome version. Recipients are placed into low, middle, or high groups according to each method\'s held-out predicted benefit. Solid lines are predictions; dashed lines show the known group-average effect.'),
         p('The groups contain 47, 46, and 46 recipients. Each model creates its own ranking and therefore its own groups. A low group in one panel is not necessarily the same people as the low group in another.'),
         h('A concrete T-learner comparison'),
         p('The T-learner predicts an average benefit of 2.903 in its low group and 4.807 in its high group, a gap of about 1.904. The answer-key effects are 3.355 and 4.346, a gap of about 0.990. It captures a useful low-versus-high ordering here, but it predicts nearly twice as much separation as actually exists between those groups.'),
         p('Interaction regression likewise predicts too large a low-to-high spread in this version. The X-learner\'s high group is predicted to benefit more than its middle group, but the answer key gives 4.301 for the high group and 4.341 for the middle. That small reversal shows the ordering is imperfect.'),
         box('What this means','A model may identify a broad tendency while overstating the strength of its categories. This is a calibration problem: the sizes of predicted benefits do not align perfectly with known benefits. The groups are model-generated categories, not established clinical subgroups.'),
         p('These are descriptive comparisons without group-effect confidence bands. They should not be read as proof of precisely separated groups or a reason to give or withhold real treatment.'))

    page('23. What does the cumulative-benefit chart show?','Check the ordering separately from the overall average',
         fig('benefit','First outcome version. The horizontal axis moves from the highest-ranked recipients toward all recipients. The vertical axis adds their known expected effects and divides by all 139 recipients.'),
         p('To read the chart, imagine taking recipients in the order a model predicts they would benefit, starting with the highest. At each point, add up their answer-key effects. The curves show whether that ordering accumulates expected benefit earlier than a random order would.'),
         p('The random-order line shows the expected cumulative total under random selection. The ideal line orders recipients using the answer key itself. It is a reference for what perfect knowledge could achieve in this cohort, not a model that could be deployed without the answer key.'),
         h('Why every curve ends at four'),
         p('Once all 139 recipients are included, every ordering contains exactly the same people. The total expected benefit divided by 139 is therefore four regardless of which person came first. Reaching four at the end does not demonstrate good ranking; differences earlier in the curves are what matter.'),
         p('The model curves in the first version tend to accumulate benefit ahead of the random-order reference, but they do not establish a real allocation policy. Ranking and accurate numerical effect prediction are also distinct: a model can place larger effects ahead of smaller ones while exaggerating both.'),
         box('Why this is not a treatment recommendation','The chart evaluates known simulated effects among existing recipients. It does not validate predictions for untreated infants, compare real program costs, establish clinical eligibility, or measure outcomes after deploying a selection rule. Some simulated profile effects are negative, so a positive overall average also cannot justify an all-person benefit claim.'))

    page('24. What can we conclude from the whole study?','The findings together, with their practical meaning',
         tab('conclusions','A plain-language interpretation of the main discoveries.'),
         h('The strongest supported conclusion'),
         p('Under the benchmark construction and the stated comparison assumptions, the methods broadly recover a positive expected average benefit for recipients. Regression adjustment is the most accurate of the primary fixed estimators on the reported average-error measures and is also the most stable under the tested partitions.'),
         p('That conclusion is deliberately about method performance in this benchmark. It does not establish the real clinical gain from the original program, show that everyone benefits, or imply that regression will beat other estimators on a different dataset.'),
         h('Why comparing methods helped'),
         p('The methods\' first-version agreement is encouraging because they reconstruct the comparison in different ways. Their later disagreements are equally informative: they reveal dependence on weighting, outcome modeling, and finite-sample information. Reporting only one method or only the easiest version would conceal that story.'),
         p('The average-effect task is more stable than the task of estimating benefit for each background profile. That difference matters for practice: evidence strong enough to discuss an overall average may still be too weak to rank people confidently for an intervention.'))

    page('25. What remains uncertain, and what should happen next?','Limitations are clues about the next useful study',
         h('Improve the evidence base'),
         p('The ten outcome versions share one small cohort. A larger, predeclared set of simulated versions and different outcome-generating settings would test whether the rankings depend on this particular release. Independent cohorts would add information that repeated outcome simulations on the same profiles cannot provide.'),
         h('Improve the comparison and the models'),
         p('Treatment-selection models designed more directly for covariate balance could be compared with the current logistic model. Alternative forms of the combined estimator could test whether normalization improves stability. Selection criteria should be declared without using the hidden answer key to choose the winning approach after the fact.'),
         h('Improve the uncertainty assessment'),
         p('More bootstrap repetitions would reduce random movement in interval endpoints, although they would not create new infants. Other uncertainty procedures could be compared with the percentile intervals, taking care to distinguish an average for the fixed recorded cohort from an average for a population that could have generated it.'),
         h('Improve the interpretation of differing benefits'),
         p('An authoritative dictionary is needed before interpreting named background characteristics. Group calibration and ranking should be evaluated in independent data, with uncertainty bands where appropriate. Any future treatment-allocation rule would also need evidence about real outcomes, costs, eligibility, and the consequences of making a wrong prediction.'),
         box('What more computation cannot repair','Larger models or more resampling cannot by themselves recover unrecorded causal information, create missing comparisons, or turn simulated units into clinical outcomes. Better measurement, a stronger study design, or new data may be needed for those problems.'),
         p('The next steps should therefore target the weakness revealed by each check. Unstable endpoints call for better uncertainty assessment; missing covariates call for better information; poorly calibrated effect groups call for independent validation. Those are different tasks.'))

    page('26. Glossary: the core ideas','Everyday meanings of the terms used in the report',
         tab('glossary1','Use these definitions as reading aids. The main text explains how each concept applies to the study.'),
         box('Two distinctions worth remembering','A confidence interval concerns uncertainty in an estimated target; it is not the variation in effects across people. Good prediction of observed outcomes is also different from good prediction of treatment benefit.'))

    page('27. Glossary: models and accuracy','Names in the technical report, translated',
         tab('glossary2','Abbreviations are included so you can cross-reference the original report.'),
         p('A method can have a small mean signed error because overestimates and underestimates cancel. Mean absolute error and RMSE prevent that cancellation, but they emphasize different aspects of performance. None of these measures, by itself, proves the causal assumptions.'))

    page('28. Complete uncertainty results','The original interval table, with more space and explanation',
         tab('all_intervals','Approximate 95% bootstrap intervals for every outcome version. There are 500 resamples in version 1 and 200 in each other version.'),
         p('To connect this table with the point estimates, return to section 12. The first number in a bracket is the lower endpoint and the second is the upper endpoint. An interval spanning zero includes both a harmful and beneficial average effect under this uncertainty calculation; it does not mean the method found that individual people had every effect in the interval.'),
         p('The unadjusted intervals miss the four-unit answer in versions 4, 8, 9, and 10. Every adjusted interval includes it, but the version-9 intervals demonstrate how broad that inclusion can be. Comparing interval widths with actual errors is more informative than treating answer containment as a simple pass/fail test.'),
         p('Average interval widths across all ten versions are 0.983 for the raw comparison, 1.596 for regression, 3.294 for weighting, and 2.962 for the combined method. The raw comparison\'s relatively narrow average width is not evidence of greater causal credibility: it can be concentrated around an incorrect comparison.'),
         box('How to report uncertainty honestly','State the point estimate, the interval, the method used to obtain it, and the assumptions behind its causal interpretation. If a difficult version is imprecise or methods disagree, that is part of the result.'))

    page('29. Sources, code, and links to the technical report','Where the results came from and how to examine them',
         p('This reader edition explains the completed analysis dated November 29, 2026. It uses the saved point estimates, bootstrap intervals, balance diagnostics, sensitivity results, and held-out effect predictions. It adds explanatory summaries and redrawn charts; it does not rerun model selection or change the primary estimates.'),
         p('<b>Code and reproduction instructions:</b><br/><link href="https://github.com/sovinbirla/causal-inference-in-python-code/tree/codex/ihdp-final-report-2026-11-29/causal-inference-in-python/midterm_final_project/ihdp_final_report" color="#216785">Open the original analysis repository and README</link>.'),
         p('The repository contains the download script, data checksums, estimator code, notebook, saved results, chart generator, and original report builder. Reproducing a calculation is useful for checking it; assessing whether its causal assumptions are credible requires the additional reasoning discussed throughout this edition.'),
         h('Cross-reference to the original report'),
         p('The original research question and data discussion are on pages 1-2; identification and methods on pages 3-5; design checks on page 6; average-effect results on pages 7-8; uncertainty on page 9; sensitivity on page 10; varying effects on page 11; and conclusions and code on pages 12-13.'),
         h('References retained from the technical report'),
         ('references',),
         p('All hypothetical examples in this edition are teaching illustrations, not additional IHDP observations. The figures and tables labeled study results use the completed analysis outputs. The full source revision is 9081f863e24ce21bd34c8d6a41bf0edc7d1b65dd.'))
    return pages
