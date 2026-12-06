"""Self-contained IHDP ATT analysis: OLS outcome regression and IPW only."""
import os,tempfile
for _key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS']:
    os.environ[_key]='1'
os.environ.setdefault('MPLCONFIGDIR',os.path.join(tempfile.gettempdir(),'ihdp-ols-ipw-mpl'))
from pathlib import Path
import argparse,hashlib,importlib.metadata,json,platform,time,urllib.request
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression,LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold
from joblib import Parallel,delayed
from threadpoolctl import threadpool_limits

# Runtime configuration. The notebook embeds this configuration and all functions.
ROOT=Path(__file__).resolve().parent
CONFIG=json.loads((ROOT/'config.json').read_text())
DATA=ROOT/'data';RESULTS=ROOT/'results';FIGURES=ROOT/'figures'
METHODS=['OLS regression (ATT)','IPW (ATT)']
BLUE='#216785';GRAY='#87939b';ORANGE='#b97842'


def initialize():
    for folder in [DATA,RESULTS,FIGURES]:folder.mkdir(parents=True,exist_ok=True)
    (DATA/'manifest.json').write_text(json.dumps(CONFIG['manifest'],indent=2)+'\n')
    plt.rcParams.update({'figure.dpi':120,'axes.spines.top':False,'axes.spines.right':False,'font.size':10})


def load_inputs():
    observed,oracle,audits=[],[],[]
    for rep,item in enumerate(CONFIG['manifest']['files'],1):
        path=DATA/item['file']
        if not path.exists():urllib.request.urlretrieve(item['url'],path)
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256'],path
        raw=np.loadtxt(path,delimiter=',')
        assert raw.shape==(747,30) and np.isfinite(raw).all()
        X,T,Y=raw[:,5:].copy(),raw[:,0].astype(int),raw[:,1].copy()
        assert set(T)=={0,1} and T.sum()==139 and set(X[:,13])=={1,2}
        X[:,13]-=1;assert np.isin(X[:,6:],[0,1]).all()
        if observed:assert np.array_equal(X,observed[0]['X']) and np.array_equal(T,observed[0]['T'])
        observed.append({'X':X,'T':T,'Y':Y})
        oracle.append({'mu0':raw[:,3].copy(),'mu1':raw[:,4].copy()})
        audits.append({'version':rep,'rows':len(T),'columns':30,'recipients':int(T.sum()),'controls':int((T==0).sum()),
            'missing':int(np.isnan(raw).sum()),'nonfinite':int((~np.isfinite(raw)).sum()),
            'duplicate_full_rows':int(pd.DataFrame(raw).duplicated().sum()),
            'duplicate_X_rows':int(pd.DataFrame(X).duplicated().sum()),'sha256':item['sha256']})
    audit=pd.DataFrame(audits)
    assert (audit[['missing','nonfinite','duplicate_full_rows','duplicate_X_rows']]==0).all().all()
    names=[v['source_name'] for v in CONFIG['variables']]
    base=pd.DataFrame(observed[0]['X'].copy(),columns=names)
    for name,scale in CONFIG['source_scales'].items():base[name]=base[name]*scale['sd']+scale['mean']
    base['treat']=observed[0]['T']
    # Verify source-unit reconstruction against the bundled, previously mapped records.
    source=DATA/'baseline_original_units.csv'
    if source.exists():
        assert hashlib.sha256(source.read_bytes()).hexdigest()==CONFIG['baseline_original_units_sha256']
        source_frame=pd.read_csv(source);assert np.array_equal(source_frame.treat,base.treat)
        assert np.allclose(base[names[:6]],source_frame[names[:6]],atol=1e-10)
        assert np.array_equal(source_frame[names[6:13]],base[names[6:13]])
        assert np.array_equal(source_frame['first']-1,base['first'])
        assert np.array_equal(source_frame[names[14:]],base[names[14:]])
    audit.to_csv(RESULTS/'data_audit.csv',index=False)
    pd.DataFrame(CONFIG['variables']).to_csv(RESULTS/'variable_dictionary.csv',index=False)
    return observed,oracle,base,audit


def descriptive_analysis(observed,base):
    names=list(CONFIG['source_scales']);a=base.treat.to_numpy()==1
    rows=[]
    for name in names:
        for mask,label in [(~a,'Controls'),(a,'Recipients')]:
            v=base.loc[mask,name]
            rows.append({'variable':name,'group':label,'n':len(v),'mean':v.mean(),'sd':v.std(ddof=1),
                         'median':v.median(),'minimum':v.min(),'maximum':v.max()})
    pd.DataFrame(rows).to_csv(RESULTS/'numeric_summary.csv',index=False)
    base[names].corr().to_csv(RESULTS/'numeric_correlations.csv')
    sites=['ark','ein','har','mia','pen','tex','was'];flags=base[sites].to_numpy()
    assert np.isin(flags,[0,1]).all() and (flags.sum(axis=1)<=1).all()
    labels=np.where(flags.sum(axis=1)==0,'Reference',np.array(sites)[flags.argmax(axis=1)])
    site_rows=[]
    for site in [*sites,'Reference']:
        for mask,group in [(~a,'Controls'),(a,'Recipients')]:
            n=int(np.sum((labels==site)&mask));site_rows.append({'site':site,'group':group,'n':n,'percent':100*n/mask.sum()})
    site_frame=pd.DataFrame(site_rows);site_frame.to_csv(RESULTS/'site_composition.csv',index=False)
    outcomes=[]
    for rep,obs in enumerate(observed,1):
        for value,group in [(0,'Controls'),(1,'Recipients')]:
            y=obs['Y'][obs['T']==value];outcomes.append({'version':rep,'group':group,'n':len(y),'mean':y.mean(),
                'sd':y.std(ddof=1),'minimum':y.min(),'median':np.median(y),'maximum':y.max()})
    pd.DataFrame(outcomes).to_csv(RESULTS/'outcome_summary.csv',index=False)
    fig,axes=plt.subplots(1,2,figsize=(8.4,3.3),gridspec_kw={'width_ratios':[.8,1.5]})
    axes[0].bar(['Controls','Recipients'],[608,139],color=[GRAY,BLUE],width=.55)
    for x,n in enumerate([608,139]):axes[0].text(x,n+14,f'{n}\n({100*n/747:.1f}%)',ha='center',fontsize=10)
    axes[0].set(ylabel='Infants',ylim=(0,730),title='A. One cohort: 747 infants')
    y=np.arange(8)
    for group,color,offset in [('Controls',GRAY,-.15),('Recipients',BLUE,.15)]:
        q=site_frame[site_frame.group==group];axes[1].barh(y+offset,q.percent,height=.28,color=color,label=group)
    axes[1].set(yticks=y,yticklabels=[s.upper() for s in sites]+['Reference'],xlabel='Percent within treatment group',title='B. Site composition')
    axes[1].invert_yaxis();axes[1].legend(frameon=False,fontsize=8,loc='upper right');fig.tight_layout(w_pad=2);save_figure(fig,'cohort_sites')
    fig,axes=plt.subplots(2,3,figsize=(8.3,5.2))
    titles=['Birth weight (grams)','Head circumference (cm)','Weeks premature','Birth order','Neonatal health index','Maternal age (years)']
    for ax,name,title in zip(axes.flat,names,titles):
        b=ax.boxplot([base.loc[~a,name],base.loc[a,name]],tick_labels=['Control','Recipient'],patch_artist=True,
          widths=.5,showmeans=True,meanprops={'marker':'D','markerfacecolor':'white','markeredgecolor':BLUE,'markersize':4},
          medianprops={'color':'#203943'},flierprops={'marker':'.','markersize':3,'alpha':.5})
        for patch,color in zip(b['boxes'],[GRAY,BLUE]):patch.set(facecolor=color,alpha=.65)
        ax.set_title(title,fontsize=10);ax.tick_params(labelsize=8.5);ax.grid(axis='y',alpha=.12)
    fig.tight_layout(w_pad=1.8,h_pad=1.5);save_figure(fig,'numeric_distributions')
    fig,axes=plt.subplots(1,2,figsize=(8.3,3.0))
    for ax,rep in zip(axes,[1,9]):
        obs=observed[rep-1];edges=np.linspace(obs['Y'].min(),obs['Y'].max(),21)
        for value,group,color in [(0,'Controls',GRAY),(1,'Recipients',BLUE)]:
            y=obs['Y'][obs['T']==value];ax.hist(y,bins=edges,weights=np.full(len(y),1/len(y)),alpha=.65,color=color,label=group)
        ax.set(title=f'Outcome version {rep}',xlabel='Factual simulated outcome',ylabel='Proportion within group');ax.tick_params(labelsize=8)
    axes[0].legend(frameon=False,fontsize=8);fig.tight_layout();save_figure(fig,'outcome_settings')


def save_figure(fig,name):
    fig.savefig(FIGURES/f'{name}.png',dpi=170,bbox_inches='tight',facecolor='white');plt.close(fig)


def make_folds(T,seed=None):
    labels=np.empty(len(T),dtype=int)
    for k,(_,test) in enumerate(StratifiedKFold(3,shuffle=True,random_state=CONFIG['seed'] if seed is None else seed).split(np.zeros(len(T)),T)):
        labels[test]=k
    return labels


def features(X,quadratic=True):
    return np.column_stack([X,X[:,:6]**2]) if quadratic else X


def crossfit(obs,labels=None,quadratic=True,rich_propensity=False):
    X,T,Y=obs['X'],obs['T'],obs['Y'];labels=make_folds(T) if labels is None else labels
    e,m0=np.empty(len(T)),np.empty(len(T));ox=features(X,quadratic);px=features(X,rich_propensity)
    for k in range(3):
        train,test=labels!=k,labels==k;controls=train&(T==0)
        assert test.any() and set(T[train])=={0,1}
        propensity=make_pipeline(StandardScaler(),LogisticRegression(C=1.0,solver='lbfgs',max_iter=1000,tol=1e-8))
        propensity.fit(px[train],T[train]);e[test]=propensity.predict_proba(px[test])[:,1]
        untreated=make_pipeline(StandardScaler(),LinearRegression()).fit(ox[controls],Y[controls]);m0[test]=untreated.predict(ox[test])
    guard_count=int(np.sum((e<1e-6)|(e>1-1e-6)))
    return np.clip(e,1e-6,1-1e-6),m0,guard_count


def estimate_att(obs,e,m0,cap=None):
    T,Y=obs['T'],obs['Y'];a,c=T==1,T==0;w=e[c]/(1-e[c])
    if cap is not None:w=np.minimum(w,np.quantile(w,cap))
    return np.array([(Y[a]-m0[a]).mean(),Y[a].mean()-np.average(Y[c],weights=w)])


def validate_estimators():
    rng=np.random.default_rng(420);X=rng.normal(size=(6000,6));p=1/(1+np.exp(-.6*X[:,0]));T=rng.binomial(1,p)
    m0=2+X[:,0]+.3*X[:,1]**2;obs={'X':X,'T':T,'Y':m0+2.5*T+rng.normal(size=len(T))}
    e,m,_=crossfit(obs);est=estimate_att(obs,e,m);assert np.all(abs(est-2.5)<.15),est
    return dict(zip(METHODS,est.tolist()))


def bootstrap_one(rep,draw,obs,labels):
    rng=np.random.default_rng(880000+10000*rep+draw)
    idx=np.concatenate([rng.choice(np.flatnonzero(obs['T']==arm),size=np.sum(obs['T']==arm),replace=True) for arm in (0,1)])
    sample={key:value[idx] for key,value in obs.items()};e,m0,guard=crossfit(sample,labels[idx])
    return [*estimate_att(sample,e,m0),guard]


def run_estimation(observed):
    labels=make_folds(observed[0]['T']);primary=[];rows=[];bootstrap=[]
    with threadpool_limits(limits=1):
        for rep,obs in enumerate(observed,1):
            e,m0,guard=crossfit(obs,labels);est=estimate_att(obs,e,m0)
            primary.append({'e':e,'m0':m0,'guard':guard,'estimates':est})
            B=CONFIG['bootstrap_first'] if rep==1 else CONFIG['bootstrap_other']
            draws=np.asarray(Parallel(n_jobs=CONFIG['jobs'],prefer='threads')(
                delayed(bootstrap_one)(rep,b,obs,labels) for b in range(B)))
            for b,values in enumerate(draws):bootstrap.append({'version':rep,'draw':b+1,**dict(zip(METHODS,values[:2])),'guard_count':int(values[2])})
            for j,method in enumerate(METHODS):
                lo,hi=np.quantile(draws[:,j],[.025,.975]);rows.append({'version':rep,'method':method,'estimate':est[j],
                    'ci_low':lo,'ci_high':hi,'ci_width':hi-lo,'bootstrap_draws':B})
            print(f'Version {rep}/10: both estimators and {B} full-refit bootstrap draws complete',flush=True)
    boot=pd.DataFrame(bootstrap);boot.to_csv(RESULTS/'bootstrap_draws.csv',index=False)
    pd.DataFrame({'infant':np.arange(747),'T':observed[0]['T'],'fold':labels}).to_csv(RESULTS/'fold_assignments.csv',index=False)
    return pd.DataFrame(rows),primary,boot


def evaluate(observed,oracle,results,primary,boot):
    known={rep:float(np.mean((key['mu1']-key['mu0'])[observed[rep-1]['T']==1])) for rep,key in enumerate(oracle,1)}
    results['known_att']=results.version.map(known);results['error']=results.estimate-results.known_att
    results['absolute_error']=abs(results.error);results['known_in_interval']=(results.ci_low<=results.known_att)&(results.known_att<=results.ci_high)
    results.to_csv(RESULTS/'att_results.csv',index=False)
    summary=results.groupby('method').agg(mean_estimate=('estimate','mean'),mean_error=('error','mean'),
        mae=('absolute_error','mean'),rmse=('error',lambda x:np.sqrt(np.mean(x*x))),mean_ci_width=('ci_width','mean'),
        known_in_interval=('known_in_interval','sum')).loc[METHODS]
    summary.to_csv(RESULTS/'method_summary.csv')
    truth_rows=[]
    for rep,(obs,key) in enumerate(zip(observed,oracle),1):
        a=obs['T']==1;delta=key['mu1'][a]-key['mu0'][a]
        truth_rows.append({'version':rep,'recipient_count':int(a.sum()),'mean_mu1':key['mu1'][a].mean(),
                          'mean_mu0':key['mu0'][a].mean(),'sum_expected_effects':delta.sum(),'known_att':delta.mean()})
    pd.DataFrame(truth_rows).to_csv(RESULTS/'known_att_calculation.csv',index=False)
    obs=observed[0];X,T,Y=obs['X'],obs['T'],obs['Y'];e,m0=primary[0]['e'],primary[0]['m0'];a,c=T==1,T==0;w=e[c]/(1-e[c])
    sd=X[a].std(axis=0,ddof=1);assert np.all(sd>0)
    balance=pd.DataFrame(CONFIG['variables']);balance['smd_before']=(X[a].mean(axis=0)-X[c].mean(axis=0))/sd
    balance['smd_after']=(X[a].mean(axis=0)-np.average(X[c],weights=w,axis=0))/sd
    balance.to_csv(RESULTS/'balance.csv',index=False)
    decomposition={'observed_recipient_mean':float(Y[a].mean()),'ols_predicted_untreated_mean':float(m0[a].mean()),
        'ipw_weighted_untreated_mean':float(np.average(Y[c],weights=w)),'control_weight_sum':float(w.sum())}
    (RESULTS/'decomposition.json').write_text(json.dumps(decomposition,indent=2)+'\n')
    errors=results.pivot(index='version',columns='method',values='absolute_error')
    diagnostics={'control_ess':float(w.sum()**2/np.sum(w*w)),'max_control_weight':float(w.max()),
        'control_weight_p99':float(np.quantile(w,.99)),'balanced_before':int((abs(balance.smd_before)<.1).sum()),
        'balanced_after':int((abs(balance.smd_after)<.1).sum()),'max_abs_smd_before':float(abs(balance.smd_before).max()),
        'max_abs_smd_after':float(abs(balance.smd_after).max()),'primary_guard_count':sum(f['guard'] for f in primary),
        'bootstrap_guard_count':int(boot.guard_count.sum()),'ols_smaller_error_versions':int((errors[METHODS[0]]<errors[METHODS[1]]).sum()),
        'recipients_outside_control_score_range':int(np.sum((e[a]<e[c].min())|(e[a]>e[c].max())))}
    (RESULTS/'diagnostics.json').write_text(json.dumps(diagnostics,indent=2)+'\n')
    pd.DataFrame({'infant':np.arange(747),'T':T,'Y':Y,'propensity':e,'m0':m0,'control_weight':np.where(c,e/(1-e),np.nan)}).to_csv(RESULTS/'predictions_version1.csv',index=False)
    return results,summary,diagnostics


def result_figures(observed,results,primary):
    first=results[results.version==1].set_index('method').loc[METHODS]
    fig,ax=plt.subplots(figsize=(8.1,2.7))
    for j,(method,row) in enumerate(first.iterrows()):
        ax.errorbar(row.estimate,j,xerr=[[row.estimate-row.ci_low],[row.ci_high-row.estimate]],fmt='o',ms=7,capsize=4,color=[BLUE,ORANGE][j])
    ax.axvline(4,ls='--',color=GRAY,label='Known expected ATT')
    ax.set(yticks=[0,1],yticklabels=METHODS,xlabel='ATT in simulated outcome units',ylim=(-.5,1.7));ax.legend(frameon=False,fontsize=9);ax.grid(axis='x',alpha=.13)
    fig.tight_layout();save_figure(fig,'primary_intervals')
    obs=observed[0];e=primary[0]['e'];a=obs['T']==1;c=~a;w=e[c]/(1-e[c])
    fig,axes=plt.subplots(1,2,figsize=(8.3,3.0))
    for mask,label,color in [(c,'Controls',GRAY),(a,'Recipients',BLUE)]:
        axes[0].hist(e[mask],bins=np.linspace(0,.72,25),weights=np.full(mask.sum(),1/mask.sum()),alpha=.65,label=label,color=color)
    axes[0].set(xlabel='Held-out propensity',ylabel='Proportion within group',title='A. Estimated overlap');axes[0].legend(frameon=False,fontsize=8)
    axes[1].hist(w,bins=25,color=BLUE);axes[1].set(xlabel='Control ATT odds weight',ylabel='Controls',title='B. Weight concentration')
    fig.tight_layout();save_figure(fig,'overlap_weights')
    balance=pd.read_csv(RESULTS/'balance.csv').sort_values('smd_before',key=abs);y=np.arange(25)
    fig,ax=plt.subplots(figsize=(8.4,6.1))
    ax.plot(abs(balance.smd_before),y,'o',color=GRAY,label='Unweighted',ms=5)
    ax.plot(abs(balance.smd_after),y,'o',color=BLUE,label='ATT weighted',ms=5);ax.axvline(.1,ls='--',color=ORANGE,lw=1)
    ax.set(yticks=y,yticklabels=balance.label,xlabel='Absolute standardized mean difference');ax.tick_params(axis='y',labelsize=9.3);ax.legend(frameon=False,fontsize=9,loc='lower right');ax.grid(axis='x',alpha=.12)
    fig.tight_layout();save_figure(fig,'balance')
    fig,ax=plt.subplots(figsize=(8.2,3.0));x=np.arange(10)
    for j,method in enumerate(METHODS):
        q=results[results.method==method].sort_values('version');ax.bar(x+(j-.5)*.34,q.error,width=.33,label=method,color=[BLUE,ORANGE][j])
    ax.axhline(0,color=GRAY,lw=1);ax.set(xticks=x,xticklabels=range(1,11),xlabel='Outcome version',ylabel='Estimate minus known ATT')
    ax.legend(frameon=False,fontsize=9);ax.grid(axis='y',alpha=.12);fig.tight_layout();save_figure(fig,'errors_by_version')


def robustness(observed,primary):
    rows=[];split_rows=[]
    with threadpool_limits(limits=1):
        for rep,obs in enumerate(observed,1):
            variants=[('Primary',primary[rep-1]['estimates'])]
            for name,quadratic,rich in [('Linear-only OLS',False,False),('Richer propensity',True,True)]:
                e,m0,_=crossfit(obs,quadratic=quadratic,rich_propensity=rich);variants.append((name,estimate_att(obs,e,m0)))
            for cap in [.95,.99]:variants.append((f'Cap control weights at {int(cap*100)}th percentile',estimate_att(obs,primary[rep-1]['e'],primary[rep-1]['m0'],cap)))
            for name,values in variants:
                rows.extend({'version':rep,'variant':name,'method':m,'estimate':v} for m,v in zip(METHODS,values))
            for seed in range(2026,2031):
                e,m0,_=crossfit(obs,make_folds(obs['T'],seed));split_rows.extend({'version':rep,'seed':seed,'method':m,'estimate':v} for m,v in zip(METHODS,estimate_att(obs,e,m0)))
    frame=pd.DataFrame(rows);frame.to_csv(RESULTS/'sensitivity.csv',index=False)
    splits=pd.DataFrame(split_rows);splits.to_csv(RESULTS/'split_sensitivity.csv',index=False)
    return frame,splits


def write_metadata(start,validation):
    packages={p:importlib.metadata.version(p) for p in ['numpy','pandas','scipy','scikit-learn','matplotlib','joblib','threadpoolctl']}
    metadata={'python':platform.python_version(),'packages':packages,'data_revision':CONFIG['manifest']['revision'],
        'seed':CONFIG['seed'],'folds':3,'bootstrap_first':CONFIG['bootstrap_first'],'bootstrap_other':CONFIG['bootstrap_other'],
        'jobs':CONFIG['jobs'],'methods':METHODS,'oracle_used_for_fitting':False,'validation_estimates':validation,
        'runtime_seconds':time.time()-start,'standalone_analysis':True}
    (RESULTS/'run_metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
    return metadata


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--jobs',type=int,default=4)
    parser.add_argument('--bootstrap-first',type=int,default=500);parser.add_argument('--bootstrap-other',type=int,default=200)
    args=parser.parse_args();assert args.bootstrap_first>=2 and args.bootstrap_other>=2
    CONFIG.update(jobs=args.jobs,bootstrap_first=args.bootstrap_first,bootstrap_other=args.bootstrap_other)
    started=time.time();initialize();observed,oracle,base,audit=load_inputs();descriptive_analysis(observed,base)
    with threadpool_limits(limits=1):validation=validate_estimators()
    estimates,primary,boot=run_estimation(observed);results,summary,diagnostics=evaluate(observed,oracle,estimates,primary,boot)
    result_figures(observed,results,primary);robustness(observed,primary);write_metadata(started,validation)
    print(summary.to_string());print('All assertions passed. Standalone OLS/IPW analysis complete.')


if __name__=='__main__':main()
