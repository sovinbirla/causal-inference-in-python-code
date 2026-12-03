"""Expanded descriptive EDA. Uses observed baseline/outcome data, not new fits."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
NUMERIC=['bw','b.head','preterm','birth.o','nnhealth','momage']
TITLES=['Birth weight (grams)','Head circumference (cm)','Weeks premature','Birth order',
        'Neonatal health index','Maternal age (years)']
SITES=['ark','ein','har','mia','pen','tex','was']
CONTROL='#87939b';TREATED='#216785';ACCENT='#b97842'


def build_eda(d):
    base=d['named_baseline_covariates'].copy()
    a=base.treat.to_numpy()==1
    assert len(base)==747 and a.sum()==139
    out=HERE/'results';figs=HERE/'figures'
    def save(fig,name):
        fig.savefig(figs/f'{name}.png',bbox_inches='tight',facecolor='white',dpi=150)
        plt.close(fig)
    summary=[]
    for var,label in zip(NUMERIC,TITLES):
        for mask,group in [(~a,'Controls'),(a,'Recipients')]:
            v=base.loc[mask,var]
            summary.append({'variable':var,'label':label,'group':group,'n':len(v),'mean':v.mean(),
                            'sd':v.std(ddof=1),'min':v.min(),'q25':v.quantile(.25),'median':v.median(),
                            'q75':v.quantile(.75),'max':v.max()})
    pd.DataFrame(summary).to_csv(out/'eda_expanded_baseline_summary.csv',index=False)
    flags=base[SITES].to_numpy()
    assert np.all(np.isin(flags,[0,1])) and np.all(flags.sum(axis=1)<=1)
    site=np.where(flags.sum(axis=1)==0,'Reference',np.array(SITES)[flags.argmax(axis=1)])
    site_rows=[]
    order=['ark','ein','har','mia','pen','tex','was','Reference']
    for s in order:
        for mask,group in [(~a,'Controls'),(a,'Recipients')]:
            n=int(np.sum((site==s)&mask))
            site_rows.append({'site':s,'group':group,'n':n,'denominator':int(mask.sum()),'percent':100*n/mask.sum()})
    sites=pd.DataFrame(site_rows)
    sites.to_csv(out/'eda_site_composition.csv',index=False)
    fig,ax=plt.subplots(1,2,figsize=(8.2,3.4),gridspec_kw={'width_ratios':[.8,1.5]})
    ax[0].bar(['Controls','Recipients'],[608,139],color=[CONTROL,TREATED],width=.55)
    for x,n in enumerate([608,139]):ax[0].text(x,n+12,f'{n}\n({100*n/747:.1f}%)',ha='center',va='bottom',fontsize=11)
    ax[0].set(ylabel='Infants in the analysis',ylim=(0,730),title='A. One cohort: 747 infants')
    ax[0].grid(axis='y',alpha=.15)
    y=np.arange(8)
    for group,col,offset in [('Controls',CONTROL,-.15),('Recipients',TREATED,.15)]:
        q=sites[sites.group==group].set_index('site').loc[order]
        ax[1].barh(y+offset,q.percent,height=.28,color=col,label=group)
    ax[1].set(yticks=y,yticklabels=[s.upper() if s!='Reference' else s for s in order],
              xlabel='Percent within each treatment group',title='B. The site mix differs')
    ax[1].invert_yaxis();ax[1].grid(axis='x',alpha=.15);ax[1].legend(frameon=False,fontsize=9,loc='upper right')
    fig.tight_layout(w_pad=2);save(fig,'eda_cohort_sites')
    fig,axes=plt.subplots(2,3,figsize=(8.3,5.25))
    for axis,var,title in zip(axes.flat,NUMERIC,TITLES):
        bp=axis.boxplot([base.loc[~a,var],base.loc[a,var]],tick_labels=['Control','Recipient'],patch_artist=True,
                       widths=.48,showmeans=True,meanprops={'marker':'D','markerfacecolor':'white','markeredgecolor':'#203943','markersize':4},
                       medianprops={'color':'#203943','linewidth':1.4},flierprops={'marker':'.','markersize':3,'alpha':.55})
        for patch,col in zip(bp['boxes'],[CONTROL,TREATED]):patch.set(facecolor=col,alpha=.65)
        axis.set_title(title,fontsize=10);axis.tick_params(axis='both',labelsize=9);axis.grid(axis='y',alpha=.15)
    fig.tight_layout(h_pad=1.7,w_pad=2);save(fig,'eda_six_distributions')
    corr=base[NUMERIC].corr()
    corr.to_csv(out/'eda_baseline_correlations.csv')
    labels=['Birth\nweight','Head\ncircumference','Weeks\npremature','Birth\norder','Neonatal\nhealth','Maternal\nage']
    fig,ax=plt.subplots(figsize=(7,4.85))
    im=ax.imshow(corr,vmin=-1,vmax=1,cmap='BrBG')
    short_labels=['Birth\nweight','Head\nsize','Weeks\npreterm','Birth\norder','Neonatal\nindex','Maternal\nage']
    ax.set(xticks=range(6),yticks=range(6),xticklabels=short_labels,yticklabels=labels)
    ax.tick_params(axis='both',labelsize=9)
    ax.spines[['top','right','left','bottom']].set_visible(False)
    for i in range(6):
        for j in range(6):
            value=corr.iloc[i,j]
            ax.text(j,i,f'{value:.2f}',ha='center',va='center',fontsize=11,color='white' if abs(value)>.6 else '#203943')
    bar=fig.colorbar(im,ax=ax,fraction=.045,pad=.035);bar.set_label('Correlation: negative to positive',fontsize=9)
    fig.tight_layout();save(fig,'eda_correlations')
    raw1=np.loadtxt(PROJECT/'data/ihdp_npci_1.csv',delimiter=',')
    assert np.array_equal(raw1[:,0],base.treat.to_numpy())
    y=raw1[:,1]
    bins_rows=[]
    fig,axes=plt.subplots(1,2,figsize=(8.2,3.25),sharey=True)
    for axis,var,label in zip(axes,['bw','momage'],['Birth weight (grams)','Maternal age (years)']):
        # Quartile bins are determined by baseline values only. The lines are
        # descriptive within-arm means, not fitted causal response functions.
        bins=pd.qcut(base[var],4,duplicates='drop')
        for mask,group,col in [(~a,'Controls',CONTROL),(a,'Recipients',TREATED)]:
            axis.scatter(base.loc[mask,var],y[mask],color=col,s=11,alpha=.3,edgecolors='none')
            records=[]
            for interval in bins.cat.categories:
                m=mask & (bins==interval).to_numpy()
                if not m.any():continue
                row={'variable':var,'group':group,'bin':str(interval),'n':int(m.sum()),
                     'mean_x':base.loc[m,var].mean(),'mean_factual_y':y[m].mean()}
                bins_rows.append(row);records.append(row)
            q=pd.DataFrame(records)
            axis.plot(q.mean_x,q.mean_factual_y,'o-',color=col,lw=2.1,ms=5,label=group)
        axis.set_xlabel(label);axis.grid(alpha=.14)
    axes[0].set_ylabel('Observed simulated outcome');axes[1].legend(frameon=False,fontsize=9)
    fig.tight_layout();save(fig,'eda_baseline_outcome')
    pd.DataFrame(bins_rows).to_csv(out/'eda_baseline_outcome_bins.csv',index=False)
    outcome_rows=[]
    for rep in range(1,11):
        raw=np.loadtxt(PROJECT/f'data/ihdp_npci_{rep}.csv',delimiter=',')
        assert np.array_equal(raw[:,0],raw1[:,0]) and np.array_equal(raw[:,5:],raw1[:,5:])
        for val,group in [(0,'Controls'),(1,'Recipients')]:
            v=raw[raw[:,0]==val,1]
            outcome_rows.append({'replication':rep,'group':group,'n':len(v),'mean':v.mean(),'sd':v.std(ddof=1),
                                 'min':v.min(),'median':np.median(v),'p95':np.quantile(v,.95),'max':v.max()})
    pd.DataFrame(outcome_rows).to_csv(out/'eda_outcome_versions.csv',index=False)
    fig,axes=plt.subplots(2,2,figsize=(8.3,4.7))
    for axis,rep in zip(axes.flat,[1,5,9,10]):
        raw=np.loadtxt(PROJECT/f'data/ihdp_npci_{rep}.csv',delimiter=',');v=raw[:,1]
        edges=np.linspace(v.min(),v.max(),21)
        for val,group,col in [(0,'Controls',CONTROL),(1,'Recipients',TREATED)]:
            z=v[raw[:,0]==val]
            axis.hist(z,bins=edges,weights=np.full(len(z),1/len(z)),color=col,alpha=.65,label=group)
        axis.set_title(f'Outcome version {rep}',fontsize=11);axis.set_xlabel('Simulated factual outcome',fontsize=9)
        axis.set_ylabel('Proportion within group',fontsize=9);axis.grid(axis='y',alpha=.15)
    axes[0,0].legend(frameon=False,fontsize=8);fig.tight_layout(h_pad=1.4,w_pad=1.8);save(fig,'eda_outcome_versions')
    assertions={
        'cohort_size':int(len(base)),'treated':int(a.sum()),'controls':int((~a).sum()),
        'treated_percent':float(100*a.mean()),'site_group_counts_sum_to_arm_sizes':True,
        'baseline_and_treatment_identical_in_all_ten_versions':True,
        'no_observations_removed':True,'new_model_fits':False,
        'site_pen_counts':{'treated':int(np.sum((site=='pen')&a)),'controls':int(np.sum((site=='pen')&~a))},
        'site_was_counts':{'treated':int(np.sum((site=='was')&a)),'controls':int(np.sum((site=='was')&~a))},
        'interpretation':'Descriptive EDA only. Relationships with factual outcomes do not identify CATE or effects of changing a baseline variable.'}
    assert sites.groupby('group').n.sum().to_dict()=={'Controls':608,'Recipients':139}
    (out/'eda_expansion_checks.json').write_text(json.dumps(assertions,indent=2)+'\n')
