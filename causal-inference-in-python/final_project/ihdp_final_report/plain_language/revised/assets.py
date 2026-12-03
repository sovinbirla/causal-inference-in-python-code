"""Data-driven figures and tables for the revised narrative."""
import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/ihdp-matplotlib')
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
FIG=HERE/'figures'
METHODS=['Unadjusted','Regression adjustment','ATT weighting','Doubly robust']
LABELS=['Raw comparison','Regression','Weighting','Combined']
COLORS=['#87939b','#216785','#b97842','#2e7d68']


def load():
    d={f:pd.read_csv(PROJECT/f'results/{f}.csv') for f in ['att_results','method_summary','balance','oof_predictions',
        'heterogeneity','effect_groups','sensitivity','split_sensitivity','outcomes_rep1']}
    for f in ['named_baseline_covariates','variable_dictionary','eda_named','cate_moderator_groups','cate_moderator_contrasts']:
        d[f]=pd.read_csv(HERE/f'results/{f}.csv')
    d['audit']=json.loads((PROJECT/'results/audit.json').read_text())
    return d


def figures(d):
    FIG.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10.5,'axes.titlesize':11,
                         'axes.labelsize':10,'axes.spines.right':False,'axes.spines.top':False,
                         'axes.axisbelow':True,'savefig.dpi':150})
    def save(fig,key):
        fig.savefig(FIG/f'{key}.png',bbox_inches='tight',facecolor='white');plt.close(fig)
    base=d['named_baseline_covariates'];a=base.treat.to_numpy()==1
    raw=np.loadtxt(PROJECT/'data/ihdp_npci_1.csv',delimiter=',')
    fig,ax=plt.subplots(1,3,figsize=(8.2,2.8))
    for axis,v,label,bins in zip(ax,[base.bw.to_numpy(),base.momage.to_numpy(),raw[:,1]],
                                 ['Birth weight (grams)','Maternal age (years)','Simulated factual outcome'],[12,12,18]):
        edges=np.linspace(v.min(),v.max(),bins+1)
        for mask,name,col in [(~a,'Controls',COLORS[0]),(a,'Recipients',COLORS[1])]:
            axis.hist(v[mask],bins=edges,weights=np.full(mask.sum(),1/mask.sum()),alpha=.65,color=col,label=name)
        axis.set_xlabel(label);axis.grid(axis='y',alpha=.15)
    ax[0].set_ylabel('Proportion within group');ax[1].legend(frameon=False,fontsize=9)
    fig.tight_layout();save(fig,'eda')
    # Arrows terminate at actual node edges via patchA/patchB.
    fig,axes=plt.subplots(2,1,figsize=(8.2,3.6),gridspec_kw={'height_ratios':[2,1]})
    for axis in axes:axis.set(xlim=(0,1),ylim=(0,1));axis.axis('off')
    top=axes[0]
    nodes={
        'X':top.text(.5,.76,'X: baseline information\nInfant measurements; maternal factors;\npregnancy indicators; study site',ha='center',va='center',fontsize=10,
                     bbox={'boxstyle':'round,pad=.5','facecolor':'#edf5f6','edgecolor':COLORS[1]}),
        'T':top.text(.15,.12,'T: intervention',ha='center',va='center',fontsize=11,bbox={'boxstyle':'round,pad=.5','facecolor':'#edf5f6','edgecolor':COLORS[1]}),
        'Y':top.text(.85,.12,'Y: simulated outcome',ha='center',va='center',fontsize=11,bbox={'boxstyle':'round,pad=.5','facecolor':'#edf5f6','edgecolor':COLORS[1]})}
    fig.canvas.draw()
    for start,end in [('X','T'),('X','Y'),('T','Y')]:
        s,t=nodes[start],nodes[end]
        top.annotate('',xy=t.get_position(),xytext=s.get_position(),arrowprops={'arrowstyle':'->','lw':1.5,'color':'#334b56',
                    'patchA':s.get_bbox_patch(),'patchB':t.get_bbox_patch(),'shrinkA':5,'shrinkB':5})
    bottom=axes[1]
    selection=[]
    for x,label in [(.13,'Original T'),(.5,'S: included'),(.87,'Maternal race R')]:
        selection.append(bottom.text(x,.48,label,ha='center',va='center',fontsize=10,
                     bbox={'boxstyle':'round,pad=.4','facecolor':'#f7efe7','edgecolor':COLORS[2]}))
    fig.canvas.draw()
    for s in [selection[0],selection[2]]:
        t=selection[1]
        bottom.annotate('',xy=t.get_position(),xytext=s.get_position(),arrowprops={'arrowstyle':'->','lw':1.4,'color':COLORS[2],
                       'patchA':s.get_bbox_patch(),'patchB':t.get_bbox_patch(),'shrinkA':5,'shrinkB':5})
    bottom.text(.5,-.02,'Selection is already conditioned on: every observed record has S = included.',ha='center',fontsize=9,color='#5c6368')
    fig.tight_layout(h_pad=2);save(fig,'dag')
    p=d['oof_predictions'].query('replication==1');p_a=p.t.to_numpy()==1
    obs=d['outcomes_rep1'].set_index('group').loc['Treated','mean'];m0=p.loc[p_a,'m0'].mean()
    fig,ax=plt.subplots(figsize=(7.3,2.3));ax.barh([1,0],[obs,m0],height=.5,color=[COLORS[1],'#adcbd5'])
    for y,val in zip([1,0],[obs,m0]):ax.text(val+.1,y,f'{val:.3f}',va='center',weight='bold')
    ax.set(yticks=[1,0],yticklabels=['Recipients: observed','Recipients: predicted untreated'],xlim=(0,7.1),xlabel='Simulated outcome units');ax.grid(axis='x',alpha=.15)
    fig.tight_layout();save(fig,'regression')
    fig,axes=plt.subplots(1,2,figsize=(8.2,3.2),gridspec_kw={'width_ratios':[1,1.45]})
    for val,name,col in [(0,'Controls',COLORS[0]),(1,'Recipients',COLORS[1])]:
        v=p.loc[p.t==val,'propensity'];axes[0].hist(v,bins=np.linspace(0,.75,19),weights=np.full(len(v),1/len(v)),alpha=.65,label=name,color=col)
    axes[0].set(xlabel='Estimated treatment chance',ylabel='Proportion within group');axes[0].legend(frameon=False,fontsize=8)
    b=d['balance'].copy();b['label']=d['variable_dictionary'].label
    chosen=b.assign(size=abs(b.smd_unweighted)).nlargest(8,'size').iloc[::-1]
    for key,col,name in [('smd_unweighted',COLORS[0],'Before'),('smd_weighted',COLORS[1],'After')]:
        axes[1].scatter(abs(chosen[key]),range(8),s=30,color=col,label=name)
    axes[1].set(yticks=range(8),yticklabels=chosen.label,xlabel='Absolute standardized difference');axes[1].tick_params(axis='y',labelsize=7.5)
    axes[1].axvline(.1,ls='--',color=COLORS[2],lw=1);axes[1].legend(frameon=False,fontsize=8)
    fig.tight_layout(w_pad=1);save(fig,'design')
    first=d['att_results'].query('replication==1').set_index('method').loc[METHODS]
    fig,ax=plt.subplots(figsize=(7.2,2.3))
    for i,(_,r) in enumerate(first.iterrows()):
        ax.errorbar(r.estimate,3-i,xerr=[[r.estimate-r.ci_low],[r.ci_high-r.estimate]],fmt='o',color=COLORS[i],capsize=3,ms=6,lw=1.7)
    ax.axvline(4,ls='--',color='#203943',label='Known ATT = 4')
    ax.set(yticks=[3,2,1,0],yticklabels=LABELS,xlabel='Estimated recipient-average effect');ax.legend(frameon=False,fontsize=8,loc='lower right');ax.grid(axis='x',alpha=.15)
    fig.tight_layout();save(fig,'first_intervals')
    fig,axes=plt.subplots(1,2,figsize=(8.0,2.4))
    for axis,rep in zip(axes,[1,9]):
        v=d['oof_predictions'].query('replication==@rep and t==1').oracle_tau
        axis.hist(v,bins=18,color=COLORS[1],alpha=.8);axis.axvline(4,color=COLORS[2],ls='--',label='Mean = 4')
        axis.set(title=f'Outcome version {rep}',xlabel='Known expected profile effect',ylabel='Recipient count');axis.legend(frameon=False,fontsize=8)
    fig.tight_layout();save(fig,'stress')
    fig,axes=plt.subplots(1,2,figsize=(8,2.75))
    for axis,rep in zip(axes,[1,9]):
        q=d['oof_predictions'].query('replication==@rep and t==1');x=q.oracle_tau.to_numpy();y=q['T-learner'].to_numpy()
        lo=min(x.min(),y.min());hi=max(x.max(),y.max());pad=(hi-lo)*.05
        axis.scatter(x,y,s=17,color=COLORS[1],alpha=.65);axis.plot([lo-pad,hi+pad],[lo-pad,hi+pad],ls='--',color='#4d575c')
        axis.set(title=f'Outcome version {rep}',xlabel='Known expected effect',ylabel='Predicted effect',xlim=(lo-pad,hi+pad),ylim=(lo-pad,hi+pad));axis.grid(alpha=.12)
    fig.tight_layout();save(fig,'cate_scatter')
    fig,axes=plt.subplots(1,3,figsize=(8.2,2.65),sharey=True)
    sg=d['cate_moderator_groups'].query('replication==1')
    for axis,name,title in zip(axes,['bw','preterm','momage'],['Birth weight: 1,950 g','Prematurity: 6 weeks','Maternal age: 26 years']):
        q=sg[sg.moderator==name].set_index('group').loc[['Below median','At/above median']]
        axis.plot([0,1],q['T-learner'],'o-',color=COLORS[1],label='T-learner')
        axis.plot([0,1],q.oracle_effect,'s--',color='#203943',label='Known effect')
        axis.set(title=title,xticks=[0,1],xticklabels=[f'Below\n(n={q.n.iloc[0]})',f'At/above\n(n={q.n.iloc[1]})']);axis.tick_params(axis='x',labelsize=8)
        axis.set_title(title,fontsize=9);axis.grid(alpha=.15)
    axes[0].set_ylabel('Group-average expected benefit');axes[2].legend(frameon=False,fontsize=8)
    fig.tight_layout();save(fig,'moderators')
    fig,ax=plt.subplots(figsize=(7.3,2.4))
    for i,m in enumerate(METHODS):
        q=d['att_results'][d['att_results'].method==m];ax.plot(q.replication,q.error,'o-',color=COLORS[i],label=LABELS[i],lw=1.3,ms=4)
    ax.axhline(0,ls='--',color='#203943',lw=1);ax.set(xticks=range(1,11),xlabel='Simulated outcome version (shared cohort)',ylabel='Estimate minus known ATT')
    ax.legend(frameon=False,ncol=2,fontsize=8);ax.grid(alpha=.15);fig.tight_layout();save(fig,'errors')
    fig,axes=plt.subplots(1,3,figsize=(8.2,2.55),sharey=True)
    for axis,m,title,col in zip(axes,['Interaction OLS','T-learner','X-learner'],['Interaction regression','T-learner','X-learner'],COLORS[1:]):
        g=d['effect_groups'].query('replication==1 and method==@m')
        axis.plot(g.group,g.predicted_effect,'o-',color=col,label='Predicted');axis.plot(g.group,g.oracle_effect,'s--',color='#203943',label='Known')
        axis.set(title=title,xticks=[1,2,3],xticklabels=['Low','Mid','High']);axis.set_title(title,fontsize=9);axis.grid(alpha=.15)
    axes[0].set_ylabel('Average expected benefit');axes[2].legend(frameon=False,fontsize=8);fig.tight_layout();save(fig,'groups')
    fig,ax=plt.subplots(figsize=(7.3,2.3));tau=p.loc[p_a,'oracle_tau'].to_numpy();share=np.arange(1,140)/139
    for m,title,col in zip(['Interaction OLS','T-learner','X-learner'],['Interaction regression','T-learner','X-learner'],COLORS[1:]):
        order=np.argsort(-p.loc[p_a,m].to_numpy(),kind='stable');ax.plot(share,np.cumsum(tau[order])/139,label=title,color=col)
    ax.plot(share,share*4,ls='--',color=COLORS[0],label='Random order (expected)')
    ax.plot(share,np.cumsum(np.sort(tau)[::-1])/139,ls=':',color='#203943',label='Ideal order (answer key)')
    ax.set(xlabel='Share of recipients, highest predicted benefit first',ylabel='Cumulative benefit / 139');ax.legend(frameon=False,fontsize=7.5,ncol=2);ax.grid(alpha=.15)
    fig.tight_layout();save(fig,'benefit')
    from eda_expansion import build_eda
    build_eda(d)


def tables(d):
    out={};n=lambda x:f'{x:.3f}'
    def put(key,headers,rows,widths):out[key]=(headers,rows,widths)
    put('data',['Role','Available information','Use'],[
        ['Treatment','139 treated; 608 controls','Defines recipients and comparison group.'],
        ['Observed outcome','Simulated factual outcome','Used in estimation.'],
        ['Baseline X','25 variables: infant, maternal, pregnancy, site','Used in all original fits.'],
        ['Answer key','mu0, mu1, counterfactual outcome','Evaluation only; excluded from fitting.']], [86,203,203])
    put('roles',['Role','Actual variables and treatment in the analysis'],[
        ['Baseline candidates','x1-x6: birth weight, head circumference, prematurity, birth order, neonatal health, maternal age. x7-x18: infant/maternal/pregnancy indicators. x19-x25: site indicators. All included.'],
        ['Observed outcome','y_factual is the outcome to explain; it is not a baseline adjustment covariate.'],
        ['Post-treatment mediator','None identified among x1-x25. Later care or participation is a hypothetical mediator, not a fitted variable here.'],
        ['Collider / selection','Inclusion S has parents treatment and maternal race under the benchmark rule. S and race are not added to the original fitting set. No specific collider within X is established.'],
        ['Oracle evaluation fields','mu0, mu1, y_cfactual are never added as adjusters, predictors, or tuning criteria.']], [126,366])
    first=d['att_results'].query('replication==1').set_index('method')
    ci=lambda r:f'[{r.ci_low:.3f}, {r.ci_high:.3f}]'
    put('first',['Method','ATT estimate','95% interval','Absolute error'],[
        [label,n(first.loc[m,'estimate']),ci(first.loc[m]),n(first.loc[m,'absolute_error'])] for m,label in zip(METHODS,LABELS)], [132,89,158,113])
    put('evaluation',['Task','Compare with known effects','What a good score means'],[
        ['ATT recovery','Estimated ATT versus recipient mean of mu1 - mu0, per version.','The overall recipient average is recovered.'],
        ['CATE recovery','Held-out predicted tau(X_i) versus mu1_i - mu0_i, recipient by recipient.','The profile-effect function is recovered over recipient support.'],
        ['CATE calibration / rank','Predicted groups and ordering versus known recipient effects.','Benefit sizes and/or ordering are meaningful; these are separate checks.']], [103,223,166])
    s=d['method_summary'].set_index('method')
    put('accuracy',['Method','MAE','RMSE','Mean signed error'],[[lab,n(s.loc[m,'mae']),n(s.loc[m,'rmse']),n(s.loc[m,'mean_error'])] for m,lab in zip(METHODS,LABELS)], [156,97,97,142])
    q=d['att_results'].query('replication==9').set_index('method')
    put('stress',['Method','ATT estimate','95% interval'],[[lab,n(q.loc[m,'estimate']),ci(q.loc[m])] for m,lab in zip(METHODS,LABELS)], [164,120,208])
    put('moderator_rationale',['Baseline dimension','Why consider it?','How it is examined'],[
        ['Infant vulnerability','Birth weight, prematurity, and neonatal health describe different starting profiles.','Full-profile CATE models; exploratory birth-weight and prematurity groups.'],
        ['Maternal context','Age and education may proxy different family starting conditions or response contexts.','Included in all CATE fits; exploratory maternal-age groups.'],
        ['Pregnancy and site','Recorded pregnancy indicators and program sites may encode background and context.','Retained in full X; no named clinical allocation claims.']], [130,196,166])
    het=d['heterogeneity'];s=het.groupby('method').recipient_cate_rmse.agg(['mean','median']);q=het.query('replication==1').set_index('method')
    put('heterogeneity',['Method','Version-1 RMSE','Mean RMSE','Median RMSE'],[
        [lab,n(q.loc[m,'recipient_cate_rmse']),n(s.loc[m,'mean']),n(s.loc[m,'median'])] for m,lab in zip(['Interaction OLS','T-learner','X-learner'],['Interaction regression','T-learner','X-learner'])],[159,111,111,111])
    robust=d['sensitivity'].pivot_table(index='variant',columns='method',values='absolute_error',aggfunc='mean')
    variants=[('Primary','Primary settings'),('Linear outcome','Simpler outcome model'),('Boosted outcome','Boosted outcome model'),('Richer propensity','Richer propensity'),('Cap at 95th percentile','Cap largest 5% of weights'),('Cap at 99th percentile','Cap largest 1% of weights'),('Omit x1-x6','Omit six numeric variables'),('Omit x7-x25','Omit nineteen binary variables'),('Add 5 noise covariates','Add five noise variables')]
    for key,vs in [('robust_main',[variants[i] for i in [0,1,4,6,8]]),('robust_full',variants)]:
        put(key,['Specification','Regression MAE','Weighting MAE','Combined MAE'],[[lab]+[n(robust.loc[v,m]) for m in METHODS[1:]] for v,lab in vs],[216,92,92,92])
    put('specifications',['Component','Fixed implementation'],[
        ['Untreated outcome','OLS on controls; intercept, 25 baseline covariates, six numerical squares.'],
        ['Propensity','StandardScaler + L2 logistic, C = 1, lbfgs, max_iter = 1000, tol = 1e-8.'],
        ['Cross-fitting','Three treatment-stratified folds; seed 2026; preprocessing fitted in training only.'],
        ['Bootstrap','Separate within-arm resamples; 200 per version, 500 for version 1; all copies of an infant keep its original fold.']], [142,350])
    est=d['att_results'].pivot(index='replication',columns='method',values='estimate')
    put('all_estimates',['Version']+LABELS,[[i]+[n(est.loc[i,m]) for m in METHODS] for i in range(1,11)],[52,110,110,110,110])
    rows=[]
    for i in range(1,11):
        q=d['att_results'].query('replication==@i').set_index('method');rows.append([i]+[ci(q.loc[m]) for m in METHODS])
    put('all_intervals',['Version']+LABELS,rows,[52,110,110,110,110])
    spl=d['split_sensitivity']
    put('split',['Method','Version-1 range','Mean range, 10 versions'],[
        [lab,f"{spl[(spl.replication==1)&(spl.method==m)].estimate.min():.3f} to {spl[(spl.replication==1)&(spl.method==m)].estimate.max():.3f}",n(spl[spl.method==m].groupby('replication').estimate.agg(lambda v:v.max()-v.min()).mean())]
        for m,lab in zip(METHODS[1:],LABELS[1:])],[152,160,180])
    c=het.pivot(index='replication',columns='method',values='recipient_cate_rmse')
    put('all_cate',['Version','Interaction RMSE','T-learner RMSE','X-learner RMSE'],[[i]+[n(c.loc[i,m]) for m in ['Interaction OLS','T-learner','X-learner']] for i in range(1,11)],[60,144,144,144])
    dic=d['variable_dictionary'];put('dictionary',['Column','Source name','Meaning'],dic[['column','source_name','label']].values.tolist(),[60,106,326])
    e=d['eda_named'].iloc[:6]
    put('continuous',['Variable','Recipient mean','Control mean'],[[r.label,f'{r.treated_mean:.2f}',f'{r.control_mean:.2f}'] for r in e.itertuples()],[246,123,123])
    put('glossary',['Term','Meaning'],[
        ['ATT','Expected effect averaged over the people who received treatment.'],
        ['CATE','Expected treatment effect for a given full baseline profile.'],
        ['Confounder','A common cause of treatment and outcome.'],
        ['Mediator / collider','An intermediate consequence on a causal path / a common effect of two causes.'],
        ['MAE / RMSE','Average absolute error / error measure that penalizes large misses more strongly.'],
        ['Cross-fitting / bootstrap','Evaluate predictions outside their training fold / resample and refit to assess variability.']], [147,345])
    return out
