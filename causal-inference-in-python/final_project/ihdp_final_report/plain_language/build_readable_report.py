"""Build a separate plain-language PDF from the completed, unchanged results."""
import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/ihdp-matplotlib')
from pathlib import Path
from html import escape
import hashlib
import json
import shutil
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image, KeepTogether
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader
from reader_content import create_pages

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
RESULTS=PROJECT/'results'
FIGURES=HERE/'figures'
WORKSPACE=PROJECT.parents[3]
OUTPUT=WORKSPACE/'output/pdf/final_project_report_plain_language.pdf'
LOCAL=HERE/'final_project_report_plain_language.pdf'
INK=colors.HexColor('#203943')
TEAL=colors.HexColor('#216785')
PALE=colors.HexColor('#edf5f6')
GREY=colors.HexColor('#576a73')
METHODS=['Unadjusted','Regression adjustment','ATT weighting','Doubly robust']
LABELS=['Raw comparison','Regression','Weighting','Combined method']
PLOT_COLORS=['#8b939a','#216785','#b56e37','#24775f']


def read_data():
    data={name:pd.read_csv(RESULTS/f'{name}.csv') for name in [
        'att_results','method_summary','balance','split_sensitivity','sensitivity',
        'heterogeneity','effect_groups','oof_predictions','outcomes_rep1']}
    data['audit']=json.loads((RESULTS/'audit.json').read_text())
    return data


def make_figures(d):
    FIGURES.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.titlesize':12,
                         'axes.spines.right':False,'axes.spines.top':False,
                         'axes.labelsize':11,'savefig.dpi':180,'axes.axisbelow':True})
    def save(fig,name):
        fig.savefig(FIGURES/f'{name}.png',bbox_inches='tight',facecolor='white')
        plt.close(fig)
    p1=d['oof_predictions'].query('replication==1')
    observed=d['outcomes_rep1'].set_index('group').loc['Treated','mean']
    predicted=p1.loc[p1.t==1,'m0'].mean()
    fig,ax=plt.subplots(figsize=(7.1,2.65))
    ax.barh([1,0],[observed,predicted],height=.5,color=[PLOT_COLORS[1],'#a8c7d1'])
    for yy,v in zip([1,0],[observed,predicted]):ax.text(v+.08,yy,f'{v:.3f}',va='center',fontsize=12,weight='bold')
    ax.set(yticks=[1,0],yticklabels=['Recipients: observed outcome','Recipients: predicted without treatment'],xlim=(0,7.25),xlabel='Simulated outcome units')
    ax.grid(axis='x',alpha=.18);fig.tight_layout();save(fig,'regression_example')
    b=d['balance']
    fig,ax=plt.subplots(figsize=(7.1,3.45))
    y=np.arange(len(b))
    ax.scatter(abs(b.smd_unweighted),y,s=26,color=PLOT_COLORS[0],label='Before weighting')
    ax.scatter(abs(b.smd_weighted),y,s=26,color=PLOT_COLORS[1],label='After weighting')
    ax.axvline(.1,color=PLOT_COLORS[2],ls='--',lw=1.3,label='0.10 diagnostic guide')
    ax.set(yticks=y,yticklabels=b.covariate,xlabel='Measured background difference (smaller is better)',xlim=(-.01,.67))
    ax.tick_params(axis='y',labelsize=8);ax.invert_yaxis();ax.grid(axis='x',alpha=.15)
    ax.legend(frameon=False,fontsize=10,loc='upper right');fig.tight_layout();save(fig,'balance')
    a=d['att_results'].query('replication==1').set_index('method').loc[METHODS]
    fig,ax=plt.subplots(figsize=(7.1,2.8))
    for i,(_,r) in enumerate(a.iterrows()):
        ax.errorbar(r.estimate,3-i,xerr=[[r.estimate-r.ci_low],[r.ci_high-r.estimate]],fmt='o',capsize=4,color=PLOT_COLORS[i],lw=2,ms=7)
    ax.axvline(4,ls='--',color='#203943',label='Known answer: 4.000')
    ax.set(yticks=[3,2,1,0],yticklabels=LABELS,xlabel='Estimated average benefit (simulation units)',xlim=(3.25,4.8))
    ax.grid(axis='x',alpha=.15);ax.legend(frameon=False,fontsize=10,loc='lower right');fig.tight_layout();save(fig,'first_intervals')
    g=d['effect_groups'].query('replication==1')
    fig,axes=plt.subplots(1,3,figsize=(7.2,2.9),sharey=True)
    for axis,name,title,col in zip(axes,['Interaction OLS','T-learner','X-learner'],['Interaction regression','T-learner','X-learner'],PLOT_COLORS[1:]):
        q=g[g.method==name]
        axis.plot(q.group,q.predicted_effect,'o-',color=col,lw=2,label='Predicted')
        axis.plot(q.group,q.oracle_effect,'s--',color='#203943',lw=1.5,label='Known effect')
        axis.set(title=title,xticks=[1,2,3],xticklabels=['Low','Middle','High'])
        axis.tick_params(axis='x',labelsize=9);axis.set_title(title,fontsize=10)
        axis.grid(alpha=.15)
    axes[0].set_ylabel('Average expected benefit')
    axes[2].legend(frameon=False,fontsize=8,loc='upper left')
    fig.supxlabel('Groups ordered by predicted benefit',fontsize=10);fig.tight_layout();save(fig,'groups')
    mask=p1.t.to_numpy()==1;tau=p1.loc[mask,'oracle_tau'].to_numpy();frac=np.arange(1,len(tau)+1)/len(tau)
    fig,ax=plt.subplots(figsize=(7.1,3.1))
    for method,title,col in zip(['Interaction OLS','T-learner','X-learner'],['Interaction regression','T-learner','X-learner'],PLOT_COLORS[1:]):
        order=np.argsort(-p1.loc[mask,method].to_numpy(),kind='stable')
        ax.plot(frac,np.cumsum(tau[order])/len(tau),color=col,lw=1.8,label=title)
    ax.plot(frac,frac*tau.mean(),color='#8b939a',ls='--',label='Random order: expected total')
    ax.plot(frac,np.cumsum(np.sort(tau)[::-1])/len(tau),color='#203943',ls=':',label='Ideal order using answer key')
    ax.set(xlabel='Share of recipients included, highest predicted benefit first',ylabel='Cumulative benefit / all 139 recipients',xlim=(0,1.02))
    ax.grid(alpha=.15);ax.legend(frameon=False,fontsize=8.5,loc='upper left');fig.tight_layout();save(fig,'benefit')


def tables(d):
    n=lambda v:f'{v:.3f}'
    a=d['att_results'];s=d['method_summary'].set_index('method')
    interval=lambda r:f'[{r.ci_low:.3f}, {r.ci_high:.3f}]'
    out={}
    def put(key,headers,rows,widths):out[key]=(headers,rows,widths)
    put('data',['Item','What it means here'],[
        ['747 infant records','139 received the intervention; 608 did not.'],
        ['25 background variables','Six numerical variables and nineteen binary variables, recorded before treatment.'],
        ['One observed outcome per infant','The simulated outcome under the treatment status that appears in the file.'],
        ['A separate answer key','Simulated counterfactual and expected outcomes used only for evaluation.'],
        ['Ten outcome versions','The same profiles and treatment labels with different simulated outcomes.']], [145,347])
    put('assumptions',['Technical name','Everyday requirement'],[
        ['Consistency','The treatment label corresponds to the intervention whose effect we want to discuss.'],
        ['No interference','One infant\'s treatment does not change another infant\'s outcome.'],
        ['Exchangeability after adjustment','Once the right background information is taken into account, relevant untreated comparisons tell us what recipients would have experienced without treatment.'],
        ['Recipient overlap','For the profiles found among recipients, there must be information about outcomes without treatment.']], [155,337])
    au=d['audit'];put('weights',['Diagnostic','Study result'],[
        ['Number of controls actually recorded','608'],['Weighted control effective sample size',f"{au['control_ess']:.1f}"],
        ['Median control weight','0.151'],['95th-percentile control weight','0.769'],['Largest control weight','2.100'],
        ['Recipients outside the control score range','0']], [350,142])
    first=a.query('replication==1').set_index('method')
    put('first_results',['Method','Estimate','Uncertainty interval','Distance from 4'],[
        [lab,n(first.loc[m,'estimate']),interval(first.loc[m]),n(first.loc[m,'absolute_error'])] for m,lab in zip(METHODS,LABELS)], [140,75,165,112])
    vals=a.pivot(index='replication',columns='method',values='estimate')
    put('all_estimates',['Version','Raw comparison','Regression','Weighting','Combined'],[
        [str(i)]+[n(vals.loc[i,m]) for m in METHODS] for i in range(1,11)], [56,120,106,100,110])
    put('accuracy',['Method','Mean signed error','Mean absolute error','RMSE'],[
        [lab,n(s.loc[m,'mean_error']),n(s.loc[m,'mae']),n(s.loc[m,'rmse'])] for m,lab in zip(METHODS,LABELS)], [147,115,125,105])
    stress=a.query('replication==9').set_index('method')
    put('stress',['Method','Estimate','Uncertainty interval','Interval width'],[
        [lab,n(stress.loc[m,'estimate']),interval(stress.loc[m]),n(stress.loc[m,'width'])] for m,lab in zip(METHODS,LABELS)], [140,75,177,100])
    split=d['split_sensitivity'];put('split',['Method','Version-1 range','Average range, 10 versions'],[
        [lab,f"{split[(split.replication==1)&(split.method==m)].estimate.min():.3f} to {split[(split.replication==1)&(split.method==m)].estimate.max():.3f}",
         n(split[split.method==m].groupby('replication').estimate.agg(lambda v:v.max()-v.min()).mean())] for m,lab in zip(METHODS[1:],LABELS[1:])],[147,150,195])
    wide=d['sensitivity'].pivot_table(index='variant',columns='method',values='absolute_error',aggfunc='mean')
    variants={
        'model_sensitivity':[('Primary','Original settings'),('Linear outcome','Simpler outcome model'),('Boosted outcome','Boosted-tree outcome model'),('Richer propensity','More flexible selection model')],
        'caps':[('Primary','Original control weights'),('Cap at 95th percentile','Cap the largest 5% of control weights'),('Cap at 99th percentile','Cap the largest 1% of control weights')],
        'covariate_sensitivity':[('Primary','All 25 background variables'),('Omit x1-x6','Leave out x1-x6'),('Omit x7-x25','Leave out x7-x25'),('Add 5 noise covariates','Add five independent noise variables')]}
    for key,vs in variants.items():put(key,['Analysis choice','Regression','Weighting','Combined'],[
        [lab]+[n(wide.loc[v,m]) for m in METHODS[1:]] for v,lab in vs],[246,82,82,82])
    het=d['heterogeneity'];summ=het.groupby('method').recipient_cate_rmse.agg(['mean','median']);one=het.query('replication==1').set_index('method')
    put('heterogeneity',['Method','Version-1 RMSE','Mean RMSE, 10 versions','Median RMSE, 10 versions'],[
        [lab,n(one.loc[m,'recipient_cate_rmse']),n(summ.loc[m,'mean']),n(summ.loc[m,'median'])] for m,lab in zip(['Interaction OLS','T-learner','X-learner'],['Interaction regression','T-learner','X-learner'])],[152,100,120,120])
    put('conclusions',['Finding','What it means'],[
        ['Adjusted averages usually approach four','Accounting for measured background differences improves average recovery over the raw comparison in these tests.'],
        ['Regression has the lowest primary average error','A simpler prediction-based approach can perform well with limited data; sophistication does not automatically improve accuracy.'],
        ['All 25 variables pass the balance guide after weighting','The measured comparison improves, but this cannot prove that unmeasured causes or difficult outcomes are harmless.'],
        ['Version 9 is difficult for several methods','A stable design diagnostic does not guarantee a stable effect estimate.'],
        ['Some alternative settings improve some errors','The answer has model sensitivity; the main specification should not be chosen after inspecting the answer key.'],
        ['Profile-level effects are harder to recover','A good average does not justify confident claims about which individual benefits most.']], [185,307])
    put('glossary1',['Term','Plain-language meaning'],[
        ['Treatment / intervention','The program or condition whose causal effect is being studied.'],
        ['Outcome','The result measured after treatment; here it is computer-generated.'],
        ['Counterfactual','What would have happened under the alternative treatment condition.'],
        ['Causal effect','The difference treatment makes relative to the same target\'s alternative outcome.'],
        ['ATT','Average treatment effect among those who actually received treatment.'],
        ['ATE','Average treatment effect across an entire defined population, including nonrecipients.'],
        ['Covariate / baseline variable','A characteristic measured before treatment and considered in adjustment.'],
        ['Confounding','A treatment-outcome association partly created by background causes of both.'],
        ['Benchmark / semi-synthetic data','A method-testing dataset; here real profiles are paired with simulated outcomes.'],
        ['Oracle / ground truth','The simulation\'s answer key used to assess estimates.'],
        ['Exchangeability','The assumption that adjustment creates an appropriate comparison for potential outcomes.'],
        ['Overlap / support','Availability of the comparison treatment condition where the target group has profiles.']], [170,322])
    put('glossary2',['Term','Plain-language meaning'],[
        ['Regression adjustment (RA)','Predict recipients\' untreated outcomes and compare with their treated outcomes.'],
        ['Propensity score','An estimated chance of receiving treatment given recorded background information.'],
        ['Weighting / IPW','Give controls different influence to represent the recipient comparison better.'],
        ['Doubly robust (DR)','Combine outcome predictions and selection-based residual corrections.'],
        ['Cross-fitting','Predict each observation using models trained on other observations.'],
        ['Bootstrap','Repeatedly refit using resampled records to assess variability.'],
        ['Confidence interval','An uncertainty interval produced by a statistical procedure under its assumptions.'],
        ['MAE','Average distance between an estimate and the known answer, ignoring direction.'],
        ['RMSE','An error summary that penalizes large mistakes more strongly.'],
        ['Effective sample size','A weight-based measure of how concentrated information has become.'],
        ['Heterogeneity / CATE','Variation in expected treatment benefit across background profiles.'],
        ['Calibration / ranking','Whether predicted effect sizes are right / whether higher benefits are ordered first.'],
        ['Sensitivity / robustness check','Change an analysis choice and see how much the findings move.']], [170,322])
    rows=[]
    for rep in range(1,11):
        rr=a[a.replication==rep].set_index('method')
        rows.append([rep]+[interval(rr.loc[m]) for m in METHODS])
    put('all_intervals',['Version','Raw comparison','Regression','Weighting','Combined'],rows,[52,110,110,110,110])
    return out


def register_fonts():
    base=Path('/System/Library/Fonts/Supplemental')
    files={'ReaderSerif':'Georgia.ttf','ReaderSerifBold':'Georgia Bold.ttf',
           'ReaderSerifItalic':'Georgia Italic.ttf','ReaderSerifBoldItalic':'Georgia Bold Italic.ttf'}
    for name,file in files.items():pdfmetrics.registerFont(TTFont(name,str(base/file)))
    pdfmetrics.registerFontFamily('ReaderSerif',normal='ReaderSerif',bold='ReaderSerifBold',italic='ReaderSerifItalic',boldItalic='ReaderSerifBoldItalic')


class ReaderDoc(SimpleDocTemplate):
    def afterFlowable(self,flowable):
        if isinstance(flowable,Paragraph) and flowable.style.name=='ChapterTitle':
            key=flowable._bookmark
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(flowable.getPlainText(),key,level=0,closed=False)


def main():
    original=WORKSPACE/'output/pdf/final_project_report.pdf'
    original_hash=hashlib.sha256(original.read_bytes()).hexdigest()
    d=read_data();make_figures(d);tt=tables(d);pages=create_pages()
    register_fonts()
    styles={
        'title':ParagraphStyle('ChapterTitle',fontName='Helvetica-Bold',fontSize=18.5,leading=22.5,textColor=INK,spaceAfter=9),
        'subtitle':ParagraphStyle('Subtitle',fontName='Helvetica',fontSize=11.3,leading=15,textColor=TEAL,spaceAfter=12),
        'p':ParagraphStyle('Body',fontName='ReaderSerif',fontSize=11,leading=15.4,textColor=INK,spaceAfter=8),
        'h':ParagraphStyle('Subhead',fontName='Helvetica-Bold',fontSize=12,leading=16,textColor=TEAL,spaceBefore=4,spaceAfter=6),
        'caption':ParagraphStyle('Caption',fontName='Helvetica',fontSize=9,leading=12.4,textColor=GREY,spaceBefore=6,spaceAfter=9),
        'cell':ParagraphStyle('Cell',fontName='Helvetica',fontSize=9.6,leading=12.6,textColor=INK),
        'smallcell':ParagraphStyle('SmallCell',fontName='Helvetica',fontSize=9,leading=12,textColor=INK),
        'head':ParagraphStyle('Head',fontName='Helvetica-Bold',fontSize=9.3,leading=12,textColor=colors.white),
        'boxhead':ParagraphStyle('Boxhead',fontName='Helvetica-Bold',fontSize=11,leading=15,textColor=TEAL,spaceAfter=5),
        'boxbody':ParagraphStyle('Boxbody',fontName='Helvetica',fontSize=10.5,leading=14.6,textColor=INK),
        'toc':ParagraphStyle('TOC',fontName='Helvetica',fontSize=9.2,leading=12,textColor=INK),
        'ref':ParagraphStyle('Reference',fontName='Helvetica',fontSize=9.2,leading=12.7,textColor=INK,spaceAfter=7),
    }
    story=[]
    expected_titles={}
    for i,page in enumerate(pages,1):
        while story and isinstance(story[-1],Spacer):story.pop()
        if story:story.append(PageBreak())
        expected_titles[i]=page['title']
        title=Paragraph(page['title'],styles['title'])
        title._bookmark=f'section-{i}'
        story.extend([title,Paragraph(page['subtitle'],styles['subtitle'])])
        for block in page['blocks']:
            kind=block[0]
            if kind in ('p','h'):story.append(Paragraph(block[1],styles[kind]))
            elif kind=='box':
                content=[Paragraph(block[1],styles['boxhead']),Paragraph(block[2],styles['boxbody'])]
                box=Table([[content]],colWidths=[492])
                box.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),PALE),('BOX',(0,0),(-1,-1),.6,colors.HexColor('#c7dfe4')),
                                         ('LEFTPADDING',(0,0),(-1,-1),12),('RIGHTPADDING',(0,0),(-1,-1),12),
                                         ('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8)]))
                story.extend([box,Spacer(1,11)])
            elif kind=='table':
                headers,rows,widths=tt[block[1]]
                cell=styles['smallcell' if block[1]=='all_intervals' else 'cell']
                arr=[[Paragraph(escape(str(c)),styles['head']) for c in headers]]
                arr.extend([[Paragraph(escape(str(c)),cell) for c in row] for row in rows])
                tab=Table(arr,colWidths=widths,repeatRows=1,hAlign='LEFT')
                tab.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),INK),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f0f5f6')]),
                                         ('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,-1),(-1,-1),.5,colors.HexColor('#bacfd7')),
                                         ('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),
                                         ('TOPPADDING',(0,0),(-1,-1),4.5),('BOTTOMPADDING',(0,0),(-1,-1),4.5)]))
                story.extend([tab,Paragraph(block[2],styles['caption'])])
            elif kind=='figure':
                path=FIGURES/f'{block[1]}.png';w,h=ImageReader(str(path)).getSize()
                maxh={'regression_example':175,'balance':225,'first_intervals':160,'groups':185,'benefit':180}[block[1]]
                scale=min(492/w,maxh/h)
                story.extend([Image(str(path),width=w*scale,height=h*scale),Paragraph(block[2],styles['caption'])])
            elif kind=='contents':
                rows=[]
                for j,target in enumerate(pages[2:],3):
                    label=f'<link href="#section-{j}" color="#216785">{escape(target["title"])}</link>'
                    rows.append([Paragraph(label,styles['toc']),Paragraph(str(j),styles['toc'])])
                tab=Table(rows,colWidths=[462,30]);tab.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),1.5),('BOTTOMPADDING',(0,0),(-1,-1),1.5),('LEFTPADDING',(0,0),(-1,-1),0)]))
                story.extend([tab,Spacer(1,12)])
            elif kind=='references':
                refs=[
                    '[1] Hill, J. L. (2011). Bayesian Nonparametric Modeling for Causal Inference. Journal of Computational and Graphical Statistics, 20(1), 217-240. <link href="https://doi.org/10.1198/jcgs.2010.08162" color="#216785">Article link</link>.',
                    '[2] Louizos and colleagues (2017). Causal Effect Inference with Deep Latent-Variable Models. NeurIPS 30. <link href="https://arxiv.org/abs/1705.08821" color="#216785">Paper</link>.',
                    '[3] AMLab-Amsterdam. CEVAE: IHDP data and source loader, pinned revision documented in the analysis. <link href="https://github.com/AMLab-Amsterdam/CEVAE" color="#216785">Source repository</link>.',
                    '[4] Kunzel, Sekhon, Bickel, and Yu (2019). Metalearners for estimating heterogeneous treatment effects using machine learning. PNAS, 116(10), 4156-4165. <link href="https://doi.org/10.1073/pnas.1804597116" color="#216785">Article link</link>.',
                    '[5] PyWhy. DoWhy v0.11 user guide: Refuting Effect Estimates. <link href="https://www.pywhy.org/dowhy/v0.11/user_guide/refuting_causal_estimates/refuting_effect_estimates/index.html" color="#216785">Guide</link>. The original analysis used custom sensitivity exercises, not DoWhy refuter software.',
                ]
                story.extend(Paragraph(ref,styles['ref']) for ref in refs)
    while story and isinstance(story[-1],Spacer):story.pop()
    def decorate(c,doc):
        c.setFillColor(TEAL);c.setFont('Helvetica-Bold',8)
        c.drawString(60,764,'IHDP STUDY  /  PLAIN-LANGUAGE EDITION')
        c.setStrokeColor(colors.HexColor('#bacfd7'));c.line(60,752,552,752)
        c.setFillColor(GREY);c.setFont('Helvetica',8)
        c.drawString(60,29,'Sovin Birla | Reader edition | November 30, 2026')
        c.drawRightString(552,29,f'{doc.page} / {len(pages)}')
    doc=ReaderDoc(str(LOCAL),pagesize=(612,792),leftMargin=60,rightMargin=60,topMargin=57,bottomMargin=49,
                  title='Understanding the IHDP study: a plain-language edition',author='Sovin Birla',pageCompression=1)
    doc.build(story,onFirstPage=decorate,onLaterPages=decorate)
    pdf=PdfReader(LOCAL)
    actual=[]
    for i,page in enumerate(pdf.pages,1):
        text=page.extract_text()
        actual.append(dict(page=i,characters=len(text),start=text.splitlines()[2:5]))
    (HERE/'layout_check.json').write_text(json.dumps({'expected':len(pages),'actual':len(pdf.pages),'pages':actual},indent=2))
    assert len(pdf.pages)==len(pages),f'Unexpected overflow: {len(pdf.pages)} pages vs {len(pages)} planned. See layout_check.json.'
    for i,page in enumerate(pdf.pages,1):
        assert expected_titles[i] in page.extract_text().replace('\n',' '),f'Wrong section on page {i}'
        assert '\ufffd' not in page.extract_text()
    # Guard the main numerical conclusions against accidental source changes.
    summary=d['method_summary'].set_index('method')
    assert abs(summary.loc['Regression adjustment','mae']-.152427)<1e-5
    assert abs(summary.loc['ATT weighting','mae']-.242050)<1e-5
    assert abs(summary.loc['Doubly robust','mae']-.198949)<1e-5
    assert np.allclose(d['att_results'].oracle_att,4)
    assert hashlib.sha256(original.read_bytes()).hexdigest()==original_hash
    OUTPUT.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(LOCAL,OUTPUT)
    print(f'Created {len(pdf.pages)} pages: {OUTPUT}')


if __name__=='__main__':
    # The feedback revision is now the default reader edition. The earlier
    # explanatory PDF is archived as previous_edition.pdf.
    import runpy
    import sys
    sys.path.insert(0,str(HERE/'revised'))
    runpy.run_path(str(HERE/'revised/build_report.py'),run_name='__main__')
