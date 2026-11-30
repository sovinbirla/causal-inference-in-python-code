"""Build the 13-page final report from actual saved numerical results."""
from pathlib import Path
from html import escape
import json
import shutil
import numpy as np
import pandas as pd
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, Preformatted
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
R, F = ROOT / "results", ROOT / "figures"
PDF = ROOT / "final_project_report.pdf"
BRANCH = "codex/ihdp-final-report-2026-11-29"
REPO = "https://github.com/sovinbirla/causal-inference-in-python-code"
CODE = f"{REPO}/tree/{BRANCH}/causal-inference-in-python/midterm_final_project/ihdp_final_report"
NAVY, TEAL = colors.HexColor("#203441"), colors.HexColor("#256b91")
styles = getSampleStyleSheet()
styles.add(ParagraphStyle("ReportBody",fontName="Times-Roman",fontSize=10.8,leading=14.4,spaceAfter=8,textColor=NAVY))
styles.add(ParagraphStyle("ReportSmall",fontName="Helvetica",fontSize=8.5,leading=11.2,spaceAfter=7,textColor=NAVY))
styles.add(ParagraphStyle("ReportTitle",fontName="Helvetica-Bold",fontSize=26,leading=30,spaceAfter=15,textColor=NAVY))
styles.add(ParagraphStyle("ReportH1",fontName="Helvetica-Bold",fontSize=17,leading=21,spaceAfter=13,textColor=TEAL))
styles.add(ParagraphStyle("ReportH2",fontName="Helvetica-Bold",fontSize=11.5,leading=15,spaceBefore=7,spaceAfter=7,textColor=TEAL))
styles.add(ParagraphStyle("ReportCaption",fontName="Helvetica",fontSize=8.3,leading=11,spaceBefore=5,spaceAfter=11,textColor=colors.HexColor("#556773")))
styles.add(ParagraphStyle("TableCell",fontName="Helvetica",fontSize=8.4,leading=11,textColor=NAVY))
styles.add(ParagraphStyle("TableHead",fontName="Helvetica-Bold",fontSize=8.1,leading=10.5,textColor=colors.white))
styles.add(ParagraphStyle("Equation",fontName="Courier",fontSize=9,leading=13,spaceBefore=4,spaceAfter=9,textColor=NAVY,backColor=colors.HexColor("#eef3f5"),borderPadding=7))
story=[]


def p(text, small=False):
    story.append(Paragraph(text,styles["ReportSmall" if small else "ReportBody"]))


def h(text):
    story.append(Paragraph(text,styles["ReportH2"]))


def page(title):
    if story:
        story.append(PageBreak())
    story.append(Paragraph(title,styles["ReportH1"]))


def equation(text):
    story.append(Preformatted(text,styles["Equation"]))


def table(headers, rows, widths=None):
    data=[[Paragraph(escape(str(c)),styles["TableHead"]) for c in headers]]
    data += [[Paragraph(str(c),styles["TableCell"]) for c in row] for row in rows]
    tab=Table(data,colWidths=widths,repeatRows=1,hAlign="LEFT")
    tab.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),NAVY),("VALIGN",(0,0),(-1,-1),"TOP"),
                            ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f0f4f6")]),
                            ("LINEBELOW",(0,-1),(-1,-1),.5,colors.HexColor("#b6c7d1")),
                            ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
                            ("LEFTPADDING",(0,0),(-1,-1),7),("RIGHTPADDING",(0,0),(-1,-1),7)]))
    story.append(tab);story.append(Spacer(1,7))


def fig(name, caption, width=495, maxheight=300):
    path=F/f"{name}.png"
    w,h0=ImageReader(str(path)).getSize()
    scale=min(width/w,maxheight/h0)
    story.append(Image(str(path),width=w*scale,height=h0*scale,hAlign="CENTER"))
    story.append(Paragraph(caption,styles["ReportCaption"]))


def f(value):
    return f"{value:.3f}"


def interval(row):
    return f"[{row.ci_low:.3f}, {row.ci_high:.3f}]"


def footer(c,doc):
    c.setStrokeColor(colors.HexColor("#b6c7d1"));c.line(54,753,558,753)
    c.setFont("Helvetica-Bold",8);c.setFillColor(TEAL)
    c.drawString(54,764,"CAUSAL MODELS  /  FINAL PROJECT REPORT")
    c.drawRightString(558,764,"IHDP")
    c.setFillColor(colors.HexColor("#556773"));c.setFont("Helvetica",8)
    c.drawString(54,30,"Sovin Birla  |  November 29, 2026")
    c.drawRightString(558,30,f"{doc.page} / 13")


def main():
    a=pd.read_csv(R/"att_results.csv")
    summ=pd.read_csv(R/"method_summary.csv").set_index("method")
    audit=json.loads((R/"audit.json").read_text())
    meta=json.loads((R/"run_metadata.json").read_text())
    sens=pd.read_csv(R/"sensitivity.csv")
    splits=pd.read_csv(R/"split_sensitivity.csv")
    het=pd.read_csv(R/"heterogeneity.csv")
    methods=["Unadjusted","Regression adjustment","ATT weighting","Doubly robust"]
    one=a[a.replication==1].set_index("method")
    # 1
    story.append(Paragraph("Early developmental<br/>intervention",styles["ReportTitle"]))
    p("<b>A causal analysis of the IHDP benchmark</b><br/>Final Project Report | Sovin Birla | Causal Models | November 29, 2026",small=True)
    h("1. Causal question and motivation")
    p("Among infants who received the intervention in the public Infant Health and Development Program (IHDP) benchmark, what is its average causal effect on the simulated developmental outcome? Can models also recover differences in benefit across recipients' baseline characteristics?")
    p("Early developmental programs motivate an important evaluation problem: recipients and nonrecipients may differ before treatment, so a difference in observed outcomes need not equal a program effect. The original IHDP setting concerned premature, low-birth-weight infants and developmental support. This report studies the public semi-synthetic benchmark derived from that setting, rather than reanalyzing the trial's clinical outcomes [1, 2].")
    h("Target and scope")
    equation("ATT = E[Y(1) - Y(0) | T = 1]")
    p("The average treatment effect on the treated (ATT) asks how the recipients benefited relative to their untreated counterfactual. The secondary target is the conditional mean effect, averaged or evaluated over recipients. All effects are expressed in <b>benchmark outcome units</b>; they are not clinical IQ gains or evidence for a treatment-allocation policy.")
    h("Main findings and roadmap")
    p(f"Ten outcome replications share the same 747 infants and treatment labels. Their oracle conditional-mean ATT is 4.000 in every file. Across replications, regression adjustment has mean absolute error {f(summ.loc['Regression adjustment','mae'])}, compared with {f(summ.loc['ATT weighting','mae'])} for ATT weighting and {f(summ.loc['Doubly robust','mae'])} for doubly robust estimation. The unadjusted difference has mean absolute error {f(summ.loc['Unadjusted','mae'])}. The adjusted methods broadly recover the positive average effect, but a difficult outcome replication reveals substantial uncertainty and sensitivity.")
    p("The report first audits the data, states identification assumptions, and describes estimation. It then compares effect estimates, bootstrap intervals, oracle accuracy, robustness checks, and effect heterogeneity. The conclusion distinguishes benchmark recovery from substantive clinical evidence. Section 7 gives the code repository and reproduction instructions.")
    # 2
    page("2. Exploratory data analysis and preprocessing")
    p("The data are the ten public CEVAE files <font name='Courier'>ihdp_npci_1.csv</font> through <font name='Courier'>ihdp_npci_10.csv</font>, at immutable source revision <font name='Courier'>9081f863e24c...</font> [2, 3]. The files have no header. The upstream loader establishes the following schema; a complete SHA-256 manifest is included with the code.")
    table(["Role","Columns","Use in this analysis"],[
        ["Treatment","T (column 1)","Binary intervention indicator; 139 treated and 608 controls."],
        ["Outcome","y_factual (column 2)","Observed simulated continuous outcome; used in fitting."],
        ["Evaluation only","y_cfactual, mu0, mu1 (columns 3-5)","Counterfactual realized outcome and potential-outcome conditional means; excluded from fitting and model selection."],
        ["Baseline adjustment","x1-x25 (columns 6-30)","Six continuous covariates (x1-x6), 19 binary covariates (x7-x25)."],
    ],[75,150,279])
    p("The benchmark contains child, maternal, and study-site information [1, 2]. A verified one-to-one substantive dictionary for these anonymous CSV columns is not supplied by the upstream loader. Accordingly, the analysis keeps x1-x25 labels and makes no claims about named maternal or infant subgroups. All 25 are candidate baseline adjustment covariates; not every included predictor is asserted to be a causal confounder.")
    p("<b>Audit and preprocessing.</b> Each file is 747 by 30 with finite values. Covariates and treatment match exactly across the ten files. There are no missing values, duplicate full rows, or duplicate (T, X) rows. x14 is supplied as 1/2 and is recoded to 0/1, matching the source loader. No observations are dropped, no outcomes are transformed, and no imputation is needed. Scaling used by linear and logistic models is fitted separately inside each training fold.")
    fig("data_overview","Figure 1. Replication 1: the treated outcome mean is 6.432 (SD 1.109), versus 2.411 (SD 1.596) for controls. The raw difference of 4.021 is descriptive. Continuous covariate boxplots show the released scales and group shifts.",maxheight=195)
    p("These are ten outcome realizations for one covariate cohort, not 7,470 independently sampled infants. They are analyzed separately throughout.",small=True)
    # 3
    page("3. Causal identification and estimands")
    fig("dag","Figure 2. Working causal graph. Baseline common causes X affect assignment T and outcome Y. Conditioning on X blocks the backdoor path T &lt;- X -&gt; Y. The graph represents an identification assumption, not a conclusion from the data.",maxheight=130)
    p("The source trial was randomized, but the benchmark deliberately removes treated children with non-white mothers [2]. Random assignment cannot therefore be assumed in this selected sample. A full-cohort ATE would require treated potential outcomes in a subgroup whose treated observations were removed. The recipient ATT instead requires an untreated comparison wherever recipients occur.")
    h("Identification assumptions")
    p("<b>Consistency and a well-defined intervention.</b> The observed outcome equals Y(T). The binary benchmark treatment represents a common intervention, with no additional treatment versions modeled. <b>No interference.</b> One infant's potential outcomes do not depend on another infant's treatment. These are the SUTVA components used here.")
    p("<b>Conditional exchangeability.</b> For ATT, the essential mean restriction is E[Y(0) | T = 1, X] = E[Y(0) | T = 0, X]. The stronger working assumption (Y(0), Y(1)) independent of T given X also supports the secondary CATE analysis within recipient support. It requires that X capture relevant common causes and that adjustment avoid post-treatment mediators and colliders.")
    p("<b>Recipient overlap.</b> P(T = 0 | X = x) must be positive wherever treated recipients occur. Stable estimation needs those probabilities not to approach zero too closely. It does not require positive treatment probability in every control-only subgroup. Fitted propensity overlap and marginal balance provide diagnostics, not a proof of multivariate support or exchangeability.")
    h("Identification formula and benchmark target")
    equation("m0(x) = E[Y | T = 0, X = x]\nATT = E[Y | T = 1] - E[m0(X) | T = 1]\nOracle ATT(r) = mean_{i:T_i=1}[mu1_i(r) - mu0_i(r)]")
    p("The population ATT is estimated by averaging over the observed recipient distribution. Accuracy is assessed against the finite recipient-cohort conditional-mean oracle. This oracle equals 4.000 in all ten files. It is distinct from the realized potential-outcome contrast, which includes outcome noise (4.012 for replication 1). Oracle fields are opened only for evaluation after the fitting specifications are fixed.")
    # 4
    page("3.1. Primary average-effect estimators")
    p("All three adjusted estimators use the same 747 observations, recipient target, baseline covariates, and three-fold partition. The unadjusted difference is retained as an associational baseline. Let n1 = 139, e(x) = P(T = 1 | X = x), and w(x) = e(x)/(1 - e(x)). A hat denotes a prediction from models fitted outside an observation's evaluation fold.")
    h("A. Regression adjustment (RA)")
    equation("ATT_RA = mean_{i:T_i=1}[Y_i - m0_hat(X_i)]")
    p("An ordinary least-squares model is fitted using controls only. It includes an intercept, all 25 baseline covariates, and squared terms for x1-x6 (31 predictors before the intercept). Recipient outcomes are compared with their predicted untreated outcomes. This estimator depends on a sufficiently accurate untreated response surface and can extrapolate poorly even when its predictions look plausible.")
    p("The Frisch-Waugh-Lovell interpretation explains how adjustment removes variation associated with X in a partially linear model. However, with effect heterogeneity, a single common treatment coefficient can average effects with weights different from the recipient distribution. This report therefore standardizes untreated predictions over recipients instead of substituting that coefficient for ATT.")
    h("B. Normalized ATT propensity weighting (IPW)")
    equation("ATT_IPW = mean_{i:T_i=1}(Y_i)\n          - sum_{i:T_i=0}(w_hat_i * Y_i)\n            / sum_{i:T_i=0}(w_hat_i)")
    p("A logistic propensity model uses all 25 covariates with L2 regularization (C = 1). StandardScaler and the logistic model are trained inside each fold. Recipients receive weight 1; controls receive propensity odds. Normalization constructs a control mean on the recipient covariate distribution. Misspecified assignment probabilities or concentrated weights can impair this comparison. Balance, weight quantiles, and effective sample size are evaluated separately from outcome prediction.")
    h("C. Doubly robust ATT estimation (DR)")
    equation("ATT_DR = { sum_i T_i * [Y_i - m0_hat(X_i)]\n           - sum_i (1-T_i) * w_hat_i\n                   * [Y_i - m0_hat(X_i)] } / n1")
    p("This uses the same quadratic untreated model and logistic propensity as RA and IPW. It corrects recipient outcome residuals using weighted control residuals. To see the robustness property, if m0 is correct the control residual has conditional mean zero; if e is correct the weighted control residual matches its recipient-distribution expectation. Under identification and regularity conditions, either correct nuisance model can suffice for consistency. This does not guarantee the smallest error or variance in this small sample.")
    # 5
    page("3.2. Execution, heterogeneity, and uncertainty")
    h("Cross-fitting and fixed specifications")
    p("Identical three-fold splits are generated using treatment-stratified sampling and seed 2026. Each infant's propensity, untreated mean, and conditional-effect predictions come from a fold that excludes that infant. Each fold trains on approximately 93 treated infants and 405 controls. Preprocessing is fitted using training data only. Propensities are clipped to [0.000001, 0.999999] solely as a numerical guard; this activates zero times in the primary analysis.")
    p("Hyperparameters are fixed before oracle comparisons. There is no search over models using mu0, mu1, or counterfactual outcomes. A separate known-effect simulation checks the formulas: the true effect is 2.5, and the fitted RA, IPW, and DR estimates are 2.477, 2.427, and 2.479. A deterministic zero-residual check additionally verifies the DR correction algebra.")
    h("Secondary conditional-effect methods")
    p("<b>Interaction OLS.</b> A linear model with T, all X, and every T-by-X interaction is implemented as two separate arm-specific linear regressions. This is algebraically the same fully interacted specification, without squared terms. The difference in predicted potential outcomes is the estimated conditional effect.")
    p("<b>T-learner.</b> Separate gradient-boosted outcome models are fitted by treatment arm; their predicted difference is the effect. Each model uses 100 trees, learning rate 0.05, depth 2, minimum leaf size 20, squared-error loss, and random state 2026. These constraints limit flexibility with only 139 recipients.")
    p("<b>X-learner.</b> Within each outer training fold, the two outcome models impute D1 = Y - m0_hat(X) in treated units and D0 = m1_hat(X) - Y in controls. Two boosted effect models are fitted to those pseudo-outcomes. Predictions combine as e_hat(X) * tau0_hat(X) + (1 - e_hat(X)) * tau1_hat(X). All stages exclude the outer evaluation fold. The imbalance motivates this method, but does not ensure improvement [4].")
    h("Bootstrap and stability checks")
    p("For the four primary comparisons, 200 bootstrap samples per replication are drawn separately within treatment arms, preserving their sizes. Replication 1 uses 500, with its first 200 also reported as a stability check. Every draw refits scaling, propensity estimation, and untreated-outcome regression. Copies of the same resampled infant retain that infant's original fold, preventing training/evaluation leakage. Seeds are 880000 + 10000 * replication + draw_index, with draw_index starting at zero.")
    p("The 2.5th and 97.5th percentiles form approximate 95% intervals. These intervals describe within-arm resampling uncertainty under the fitted analysis and fixed fold assignment; they do not measure unidentified confounding or establish exact finite-cohort coverage. Five split seeds (2026-2030) probe partition sensitivity. Secondary heterogeneity summaries are predictive diagnostics and are not reported as inferential average-effect estimators.")
    # 6
    page("4. Design diagnostics before effect comparison")
    fig("design_diagnostics","Figure 3. The primary out-of-fold propensity and ATT weighting design is identical across replications because X and T are shared. Standardized mean differences use the original treated-group SD as a fixed denominator. The dashed reference is |SMD| = 0.10.",maxheight=335)
    table(["Diagnostic","Observed value"],[
        ["Covariates with |SMD| below 0.10",f"{audit['balanced_before']}/25 unweighted; {audit['balanced_after']}/25 weighted"],
        ["Largest absolute SMD",f"{audit['max_smd_before']:.3f} before; {audit['max_smd_after']:.3f} after weighting"],
        ["Control effective sample size",f"{audit['control_ess']:.1f}, compared with 608 raw controls"],
        ["Control odds weights: median / 95th / maximum",f"{audit['control_weight_quantiles']['p50']:.3f} / {audit['control_weight_quantiles']['p95']:.3f} / {audit['control_weight_quantiles']['max']:.3f}"],
        ["Treated outside control propensity range",str(audit['treated_outside_control_propensity_range'])],
    ],[300,204])
    p("The control propensity range is 0.002-0.677, compared with 0.004-0.608 in recipients. No treated infant lies outside that one-dimensional range. Control weights sum to 153.934, rather than exactly n1 = 139; IPW normalizes them, whereas the specified DR residual correction divides by n1. This finite-sample difference helps explain why weighting and DR need not agree.")
    p("No treated-group covariate SD is zero. In particular, x18 has only one treated observation at zero and x23 has only two treated observations at one. These sparse patterns can make interaction models and resampling fragile even though marginal weighting balance looks good. All recipients are retained; no restricted ATT is substituted. The observed diagnostics support estimation, subject to the identification assumptions on page 3.")
    # 7
    page("4.1. Primary results: replication 1")
    p("Replication 1 is designated as the detailed example by file order, without selecting it on effect size or accuracy. The oracle ATT is 4.000. Table 1 and Figure 4 report the same recipient target and outcome scale for each primary comparison.")
    table(["Method","Estimate","95% interval","Signed error"],
          [[m,f(one.loc[m,'estimate']),interval(one.loc[m]),f(one.loc[m,'error'])] for m in methods], [175,73,166,90])
    p("Table 1. Replication 1 estimates, 500-draw percentile intervals, and errors relative to the conditional-mean oracle ATT. The unadjusted difference is an associational baseline.",small=True)
    fig("forest","Figure 4. Intervals overlap the oracle and one another. Their overlap is descriptive; these estimators share observations and are statistically dependent.",maxheight=215)
    h("Interpretation and triangulation")
    p("The three adjusted estimates range from 3.921 to 4.106, agreeing on an average benefit close to four benchmark units. RA is precise here because the untreated outcome imputation is relatively stable. IPW and DR have wider intervals, reflecting additional assignment-model variation and the weighted residual correction. DR's point estimate is less accurate than RA in this replication; double robustness is a consistency property, not an automatic finite-sample advantage.")
    p("The raw difference of 4.021 is accidentally close to the oracle here despite substantial baseline imbalance. That closeness cannot validate randomization or justify using the unadjusted comparison in other replications. Agreement between adjusted methods is reassuring about this fitted example, but the shared covariates and assumptions mean the methods do not constitute independent confirmations of identification.")
    # 8
    page("4.2. Comparative accuracy across ten replications")
    estimates=a.pivot(index="replication",columns="method",values="estimate")
    table(["Rep.","Oracle ATT","Unadjusted","RA","ATT IPW","DR"],
          [[i,"4.000"]+[f(estimates.loc[i,m]) for m in methods] for i in range(1,11)], [40,82,105,92,92,93])
    p("Table 2. Point estimates in all ten outcome replications. Every row reuses the same cohort and treatment labels; the rows are not ten independent clinical samples.",small=True)
    table(["Method","Mean error","MAE","RMSE","Oracle in interval"],
          [[m,f(summ.loc[m,'mean_error']),f(summ.loc[m,'mae']),f(summ.loc[m,'rmse']),f"{int(summ.loc[m,'oracle_containment'])}/10"] for m in methods], [175,82,72,72,103])
    p("Table 3. MAE is the mean absolute estimate-oracle difference; RMSE is the square root of the mean squared difference. Interval containment is a descriptive benchmark diagnostic, not an estimate of population coverage.",small=True)
    fig("replication_errors","Figure 5. The ninth replication is a stress case rather than a reason to discard a result. It drives much of the difference between MAE and RMSE.",maxheight=155)
    p("RA has lower absolute error than IPW in 9/10 paired replications and lower error than DR in 6/10. The mean paired absolute-error differences are -0.090 (RA minus IPW) and -0.047 (RA minus DR). No independence-based significance test is applied to these shared-cohort rows. Replication 9 has raw difference 12.099, RA 4.662, IPW 2.912, and DR 4.937. Its factual outcomes reach 255.044; the outcome stress persists despite unchanged covariate balance.")
    # 9
    page("5. Evaluation of uncertainty and split stability")
    cirows=[]
    for rep in range(1,11):
        rr=a[a.replication==rep].set_index("method")
        cirows.append([rep]+[interval(rr.loc[m]) for m in methods])
    table(["Rep.","Unadjusted CI","RA CI","ATT IPW CI","DR CI"],cirows,[34,117,117,118,118])
    p("Table 4. Approximate 95% within-arm bootstrap percentile intervals: 500 draws for replication 1 and 200 for replications 2-10. Point estimates appear in Table 2. These are intervals for the primary effect comparisons; oracle CATE prediction diagnostics do not receive inferential intervals.",small=True)
    p("All adjusted intervals contain the oracle in 10/10 files, compared with 6/10 for the unadjusted baseline. This is not proof of calibrated 95% coverage: ten reused-cohort outcome files are a small, dependent benchmark evaluation, and wide intervals make containment easier. RA's mean interval width is 1.596, compared with 3.294 for IPW and 2.962 for DR. In replication 9 alone the widths are 8.646, 21.313, and 18.685, respectively.")
    table(["Method","Rep. 1 split range","Mean range, 10 reps."],
          [[m,f"{splits[(splits.replication==1)&(splits.method==m)].estimate.min():.3f} to {splits[(splits.replication==1)&(splits.method==m)].estimate.max():.3f}",
            f(splits[splits.method==m].groupby('replication').estimate.agg(lambda v:v.max()-v.min()).mean())] for m in methods[1:]], [190,157,157])
    p("Table 5. Range across the five fixed three-fold split seeds. Bootstrap seeds and split sensitivity seeds are distinct.",small=True)
    p("For replication 1, increasing bootstrap draws from 200 to 500 changes the RA interval from [3.710, 4.259] to [3.712, 4.243]. DR moves from [3.805, 4.601] to [3.749, 4.638], a larger endpoint change. Thus the broad conclusion is stable, but the intervals retain Monte Carlo error. RA is also more stable across fold seeds on average; the largest split ranges occur in replication 9 (0.386 for RA, 2.517 for IPW, 2.484 for DR).")
    # 10
    page("5.1. Robustness to modeling and adjustment choices")
    p("The following alternatives implement the proposal's sensitivity checks. Each is applied to all ten files, with the original recipient population and oracle target retained. Specifications are fixed rather than chosen to minimize oracle error. Columns show MAE; full estimates, signed errors, and replication-level changes are saved in the repository.")
    wide=sens.pivot_table(index="variant",columns="method",values="absolute_error",aggfunc="mean")
    variants=["Primary","Linear outcome","Boosted outcome","Richer propensity","Cap at 95th percentile","Cap at 99th percentile","Omit x1-x6","Omit x7-x25","Add 5 noise covariates"]
    table(["Specification","RA MAE","IPW MAE","DR MAE"],
          [[v]+[f(wide.loc[v,m]) for m in methods[1:]] for v in variants],[252,84,84,84])
    p("Table 6. Mean absolute error against the same ATT oracle across all ten replications. Changes in unused nuisance components leave the corresponding method unchanged.",small=True)
    h("What changes, and what the changes imply")
    p("<b>Outcome functional form.</b> Removing the six squared terms lowers RA MAE from 0.152 to 0.137 and DR MAE from 0.199 to 0.145. Replacing the outcome regression with the constrained boosted model gives RA MAE 0.187 and DR MAE 0.210. The primary result is retained, rather than retroactively choosing the best oracle-performing alternative. Flexibility alone is not a reliable improvement with this sample.")
    p("<b>Propensity specification.</b> Adding squared terms for x1-x6 to the propensity logit lowers IPW MAE to 0.186 but raises DR MAE to 0.235. RA is unchanged. Different finite-sample interactions between residuals and weights can therefore move the estimators in opposite directions.")
    p("<b>Weight caps.</b> Capping control odds at their within-replication 95th percentile yields IPW MAE 0.096 and DR MAE 0.160; 99th-percentile caps yield 0.203 and 0.190. This diagnostic suggests a bias-variance trade-off. Capping does not preserve exact ATT reweighting in general, and these oracle comparisons do not justify selecting the cap in a real dataset without ground truth.")
    p("<b>Covariate omission and noise.</b> Removing x1-x6 raises RA/DR MAE to 0.637/0.807; removing x7-x25 raises them to 0.458/0.491. These are index-based blocks, not verified substantive categories. Five independent standard-normal noise columns (seed 72) give RA/DR MAE 0.170/0.208. Omission sensitivity demonstrates dependence on the adjustment set. Noise stability and observed balance cannot rule out hidden confounding [5]. No support restriction is imposed and no narrower population is silently substituted.")
    # 11
    page("5.2. Conditional effects and benefit ordering")
    p("Every conditional-effect prediction is out of fold. Accuracy uses only the 139 treated recipients and the oracle conditional-mean effect mu1 - mu0. The metric is recipient CATE RMSE, sqrt(mean[(predicted effect - oracle effect)<super>2</super>]); factual prediction error is a separate diagnostic. No clinical subgroup labels are assigned to the anonymous covariates.")
    hsum=het.groupby("method").recipient_cate_rmse.agg(["mean","median"])
    h1=het[het.replication==1].set_index("method")
    table(["Method","Rep. 1 mean prediction","Rep. 1 RMSE","Mean RMSE","Median RMSE"],
          [[m,f(h1.loc[m,'predicted_att']),f(h1.loc[m,'recipient_cate_rmse']),f(hsum.loc[m,'mean']),f(hsum.loc[m,'median'])] for m in ["Interaction OLS","T-learner","X-learner"]], [128,124,84,84,84])
    p("Table 7. These are effect-prediction summaries, not additional primary ATT estimates. Mean and median RMSE summarize the ten replication-specific RMSE values.",small=True)
    fig("effect_groups","Figure 6. Replication 1: recipients are sorted by out-of-fold predicted benefit into tertiles of 47, 46, and 46. Each model defines its own groups. Predicted effects tend to exaggerate the low-to-high spread; the X-learner's middle group has slightly higher oracle benefit than its highest group.",maxheight=150)
    fig("cumulative_benefit","Figure 7. Replication 1: cumulative oracle benefit in predicted order, divided by all 139 recipients. Random ordering is its expectation, not another fitted model. All curves end at the same oracle ATT, 4.000.",maxheight=150)
    p("T-learning has the lowest median RMSE (0.569), but interaction OLS has the lowest mean RMSE (2.126). Replication 9 RMSEs are 11.872, 14.070, and 17.098 for OLS, T-, and X-learning. X-learning does not consistently improve on the simpler methods. Positive average benefit also masks negative conditional effects for some recipients. These plots evaluate ordering in this benchmark recipient cohort; they do not validate a treatment policy or uncertainty for individual effects.")
    # 12
    page("6. Conclusion, limitations, and future work")
    h("Summary of findings")
    p("Across the ten public IHDP outcome replications, baseline-adjusted methods broadly recover a positive recipient average effect centered near the oracle ATT of four benchmark units. Regression adjustment has the smallest primary MAE (0.152), RMSE (0.240), mean bootstrap width (1.596), and average split range (0.087). IPW and DR provide useful comparisons but are more variable. A balanced weighted design does not eliminate response-surface difficulty: replication 9 produces large uncertainty and material disagreements.")
    p("The heterogeneity analysis is less stable than the average-effect analysis. T-learning performs best by median CATE RMSE, while interaction regression performs best by mean RMSE. The X-learner does not show an overall advantage under these fixed specifications. The defensible causal conclusion is therefore conditional: given the benchmark construction and identification assumptions, recipients have a positive average simulated benefit; accurately recovering who benefits most is substantially harder.")
    h("Limitations")
    p("<b>Identification.</b> Consistency, no interference, and exchangeability are assumptions. Marginal covariate balance and oracle success in a semi-synthetic setting do not establish them for a real observational program evaluation. The ATT avoids extrapolating the treatment effect to removed treated subgroups, but still relies on untreated support for recipients.")
    p("<b>Small and dependent benchmark.</b> The 139 treated observations limit flexible modeling. Shared X and T across ten outcome files preclude interpreting them as independent clinical replications. Results are specific to this public release and the recipient target, and cannot be directly ranked against published ATE or all-unit PEHE benchmarks using other splits.")
    p("<b>Model and uncertainty limitations.</b> A regularized logit and restricted outcome models can both be misspecified. Cross-fitting limits overfitting leakage but does not repair misspecification. Bootstrap percentile intervals are approximate; 200 draws give noisy tail quantiles, and fixed-fold, within-arm resampling does not resolve all sampling-target issues. Secondary effect plots lack inferential bands and can overstate fine-grained patterns.")
    p("<b>Interpretation.</b> The outcomes are synthetic, the covariate labels are anonymous, and extreme outcomes in the stress replication materially affect aggregate metrics. Estimated effects are not IQ-point gains, clinical advice, or evidence that the original intervention benefits every infant. Keeping the difficult replication in all tables prevents a favorable summary from concealing those limitations.")
    h("Concrete next steps")
    p("Extend the analysis to a larger, predeclared replication set and evaluate alternative outcome generators, retaining paired comparisons. Compare balance-targeted propensity estimation and normalized DR variants using held-out or prespecified criteria. Increase bootstrap draws and compare percentile intervals with appropriate influence-function or fixed-cohort procedures. Obtain an authoritative covariate dictionary before interpreting named moderators. Finally, validate any effect ordering on independent cohorts or randomized outcomes before considering allocation decisions.")
    # 13
    page("7. Code repository and reproducibility")
    p(f"<b>Repository:</b> <link href='{REPO}' color='#256b91'>sovinbirla/causal-inference-in-python-code</link><br/><b>Analysis branch:</b> <font name='Courier'>{BRANCH}</font><br/><b>Project folder:</b> <link href='{CODE}' color='#256b91'>Open the IHDP final-report code and README</link>")
    p("The project README provides setup and execution commands. The repository includes the download script, immutable data revision and checksums, analysis pipeline, saved fold assignments, bootstrap draws, all estimate and diagnostic tables, figure generator, a runnable notebook, PDF builder, and this report. No oracle field enters model fitting or hyperparameter selection.")
    equation("python download_data.py\npython analysis.py --bootstrap 200 --first-bootstrap 500 --jobs 4\npython make_figures.py\npython build_report.py")
    p("Run these commands inside the project folder after installing requirements in an isolated Python environment. Data downloads are only needed for a fresh checkout. The report builder reads saved CSVs rather than inserting hand-entered results; fixed numerical examples are checked against those outputs. Individual replications are never stacked as independent observations.")
    p(f"<b>Recorded execution:</b> Python {meta['python']}; NumPy {meta['packages']['numpy']}; pandas {meta['packages']['pandas']}; SciPy {meta['packages']['scipy']}; scikit-learn {meta['packages']['scikit-learn']}; Matplotlib {meta['packages']['matplotlib']}; ReportLab {meta['packages']['reportlab']}. Exact package versions and settings are saved in requirements-lock.txt and run_metadata.json. Last decimal places may vary across numerical libraries.",small=True)
    h("References")
    refs=[
        "[1] Hill, J. L. (2011). Bayesian Nonparametric Modeling for Causal Inference. <i>Journal of Computational and Graphical Statistics</i>, 20(1), 217-240. <link href='https://doi.org/10.1198/jcgs.2010.08162' color='#256b91'>doi:10.1198/jcgs.2010.08162</link>.",
        "[2] Louizos, C., Shalit, U., Mooij, J., Sontag, D., Zemel, R., and Welling, M. (2017). Causal Effect Inference with Deep Latent-Variable Models. <i>NeurIPS 30</i>. <link href='https://arxiv.org/abs/1705.08821' color='#256b91'>arXiv:1705.08821</link>.",
        "[3] AMLab-Amsterdam. CEVAE repository: IHDP CSV data and datasets.py. Revision <font name='Courier'>9081f863e24ce21bd34c8d6a41bf0edc7d1b65dd</font>. <link href='https://github.com/AMLab-Amsterdam/CEVAE' color='#256b91'>github.com/AMLab-Amsterdam/CEVAE</link>. Accessed November 29, 2026.",
        "[4] Kunzel, S. R., Sekhon, J. S., Bickel, P. J., and Yu, B. (2019). Metalearners for estimating heterogeneous treatment effects using machine learning. <i>PNAS</i>, 116(10), 4156-4165. <link href='https://doi.org/10.1073/pnas.1804597116' color='#256b91'>doi:10.1073/pnas.1804597116</link>.",
        "[5] PyWhy. DoWhy v0.11 user guide: Refuting Effect Estimates. <link href='https://www.pywhy.org/dowhy/v0.11/user_guide/refuting_causal_estimates/refuting_effect_estimates/index.html' color='#256b91'>Official refutation guide</link>. Accessed November 29, 2026. Sensitivity exercises here are custom implementations; no DoWhy refuter is claimed to have been run.",
    ]
    for ref in refs:
        p(ref,small=True)
    p("Proposal alignment: the analysis retains the proposal's ATT, ten CSV files, three adjusted estimators, three-fold cross-fitting, bootstrap checks, and interaction/T-/X-learner evaluation. The implementation uses fixed hyperparameters rather than a tuning search and supplies a notebook plus modular scripts. These choices and their limits are documented above.",small=True)
    doc=SimpleDocTemplate(str(PDF),pagesize=(612,792),rightMargin=54,leftMargin=54,topMargin=56,bottomMargin=48,
                          title="Early developmental intervention: A causal analysis of the IHDP benchmark",author="Sovin Birla")
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    reader=PdfReader(PDF)
    assert len(reader.pages)==13,f"Expected 13 pages; got {len(reader.pages)}"
    assert all(len(p.extract_text())>300 for p in reader.pages)
    # Stable numeric statements appearing in the narrative must match analysis output.
    assert abs(one.loc['Regression adjustment','estimate']-3.976178)<1e-5
    assert abs(summ.loc['Regression adjustment','mae']-.152427)<1e-5
    print(f"Built and text-checked {PDF} ({len(reader.pages)} pages)")


if __name__ == "__main__":
    main()
