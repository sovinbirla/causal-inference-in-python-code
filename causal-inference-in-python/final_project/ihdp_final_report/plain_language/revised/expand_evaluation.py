"""Add verified covariate labels, EDA, and descriptive CATE evaluation.

Original model fits, hyperparameters, folds, and estimands are unchanged.
The subgroup summaries are explicitly exploratory evaluations of frozen predictions.
"""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
import pyreadr

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
OUT=HERE/'results'
REVISION='ba08244f35575831d81990c505e70f4fc2e69d80'
NAMES=['bw','b.head','preterm','birth.o','nnhealth','momage','sex','twin','b.marr',
       'mom.lths','mom.hs','mom.scoll','cig','first','booze','drugs','work.dur','prenatal',
       'ark','ein','har','mia','pen','tex','was']
LABELS=['Birth weight','Head circumference at birth','Weeks premature','Birth order',
        'Neonatal health index','Maternal age at birth','Sex indicator','Twin indicator',
        'Maternal marital-status indicator','Less-than-high-school indicator',
        'High-school indicator','Some-college indicator','Smoking-in-pregnancy indicator',
        'First-born indicator','Alcohol-in-pregnancy indicator','Drug-use-in-pregnancy indicator',
        'Employment-in-pregnancy indicator','Prenatal-care indicator',
        'Site ARK','Site EIN','Site HAR','Site MIA','Site PEN','Site TEX','Site WAS']


def main():
    OUT.mkdir(exist_ok=True)
    tracked=list((PROJECT/'results').glob('*'))
    before={str(f.relative_to(PROJECT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in tracked if f.is_file()}
    source=HERE/'source/ihdp.RData'
    full=pyreadr.read_r(str(source))['ihdp']
    # Same selection as the original NPCI loader; check exact row alignment.
    baseline=full.loc[(full.treat!=1)|(full.momwhite!=0)].reset_index(drop=True)
    checks=[]
    for rep in range(1,11):
        raw=np.loadtxt(PROJECT/f'data/ihdp_npci_{rep}.csv',delimiter=',')
        assert np.array_equal(raw[:,0],baseline.treat.to_numpy())
        for j,name in enumerate(NAMES):
            z=baseline[name].to_numpy(dtype=float)
            expected=(z-z.mean())/z.std(ddof=1) if j<6 else z
            err=float(np.max(np.abs(expected-raw[:,5+j])))
            assert err<1e-12,(rep,name,err)
            checks.append({'replication':rep,'column':f'x{j+1}','source_name':name,'max_absolute_difference':err})
    baseline.to_csv(OUT/'named_baseline_covariates.csv',index=False)
    pd.DataFrame(checks).to_csv(OUT/'column_verification.csv',index=False)
    pd.DataFrame({'column':[f'x{i+1}' for i in range(25)],'source_name':NAMES,'label':LABELS,
                  'type':['numeric']*6+['binary']*19}).to_csv(OUT/'variable_dictionary.csv',index=False)
    a=baseline.treat.to_numpy()==1
    eda=[]
    for j,name in enumerate(NAMES):
        v=baseline[name].to_numpy(dtype=float)
        eda.append({'column':f'x{j+1}','name':name,'label':LABELS[j],'treated_mean':v[a].mean(),
                    'control_mean':v[~a].mean(),'treated_sd':v[a].std(ddof=1),'control_sd':v[~a].std(ddof=1)})
    pd.DataFrame(eda).to_csv(OUT/'eda_named.csv',index=False)
    # Full observed X is still used by every fitted CATE model. These are
    # marginal descriptive groups, not claims about changing one covariate.
    # Select moderators by subject-matter relevance and split at recipient
    # medians, without searching oracle outcomes for a favorable cut point.
    candidates=[('bw','Birth weight','g'),('preterm','Weeks premature','weeks'),('momage','Maternal age','years')]
    predictions=pd.read_csv(PROJECT/'results/oof_predictions.csv')
    rows=[]
    for name,label,unit in candidates:
        cut=float(baseline.loc[a,name].median())
        for rep in range(1,11):
            pred=predictions[predictions.replication==rep].sort_values('infant')
            assert np.array_equal(pred.infant.to_numpy(),np.arange(747))
            for high in [False,True]:
                group=a & ((baseline[name].to_numpy()>=cut)==high)
                rows.append({'replication':rep,'moderator':name,'label':label,'cut':cut,'unit':unit,
                             'group':'At/above median' if high else 'Below median','n':int(group.sum()),
                             'oracle_effect':pred.loc[group,'oracle_tau'].mean(),
                             **{m:pred.loc[group,m].mean() for m in ['Interaction OLS','T-learner','X-learner']}})
    subgroup=pd.DataFrame(rows)
    subgroup.to_csv(OUT/'cate_moderator_groups.csv',index=False)
    contrasts=[]
    for (rep,name),g in subgroup.groupby(['replication','moderator']):
        g=g.set_index('group')
        contrasts.append({'replication':rep,'moderator':name,
                          **{m:g.loc['At/above median',m]-g.loc['Below median',m]
                             for m in ['oracle_effect','Interaction OLS','T-learner','X-learner']}})
    pd.DataFrame(contrasts).to_csv(OUT/'cate_moderator_contrasts.csv',index=False)
    rows=[]
    for rep in range(1,11):
        raw=np.loadtxt(PROJECT/f'data/ihdp_npci_{rep}.csv',delimiter=',')
        tau=(raw[:,4]-raw[:,3])[a]
        rows.append({'replication':rep,'oracle_att':float(tau.mean()),'recipient_tau_min':float(tau.min()),
                     'recipient_tau_max':float(tau.max()),'recipient_tau_sd':float(tau.std(ddof=1)),
                     'factual_max':float(raw[:,1].max()),'factual_min':float(raw[:,1].min())})
    pd.DataFrame(rows).to_csv(OUT/'outcome_stress_summary.csv',index=False)
    meta={'source_revision':REVISION,'source_url':f'https://raw.githubusercontent.com/vdorie/npci/{REVISION}/examples/ihdp_sim/data/ihdp.RData',
          'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source_rows':len(full),'selected_rows':len(baseline),
          'verified_columns':25,'verified_replications':10,'largest_mapping_error':max(r['max_absolute_difference'] for r in checks),
          'selection_counts':{'treated_white':int(np.sum(a & (baseline.momwhite==1))),
                              'treated_nonwhite':int(np.sum(a & (baseline.momwhite==0))),
                              'control_white':int(np.sum(~a & (baseline.momwhite==1))),
                              'control_nonwhite':int(np.sum(~a & (baseline.momwhite==0)))},
          'bw_head_correlation':float(baseline['bw'].corr(baseline['b.head'])),
          'bw_preterm_correlation':float(baseline['bw'].corr(baseline['preterm'])),
          'exploratory_evaluation_only':True,'original_model_settings_unchanged':True,
          'original_results_hashes':before}
    assert all(hashlib.sha256((PROJECT/f).read_bytes()).hexdigest()==sha for f,sha in before.items())
    (OUT/'revision_metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    print('Verified 25 columns in all 10 files; added EDA and 60 descriptive CATE subgroup rows. Original results unchanged.')


if __name__=='__main__':main()
