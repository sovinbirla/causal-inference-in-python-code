"""Verify saved numerical results, rubric coverage, PDF layout, and portability."""
from pathlib import Path
import ast,base64,hashlib,json,os,shutil,tempfile
import numpy as np
import pandas as pd
from pypdf import PdfReader
import pymupdf
from threadpoolctl import threadpool_limits
from report_content import PROMPTS,SECTIONS
ROOT=Path(__file__).resolve().parent


def main():
    config=json.loads((ROOT/'config.json').read_text());R=ROOT/'results'
    result=pd.read_csv(R/'att_results.csv');boot=pd.read_csv(R/'bootstrap_draws.csv')
    methods=['OLS regression (ATT)','IPW (ATT)']
    assert len(result)==20 and set(result.method)==set(methods) and result.version.nunique()==10
    assert len(boot)==2300 and boot.groupby('version').size().to_dict()=={1:500,**{i:200 for i in range(2,11)}}
    first_X,first_T=None,None
    for rep,item in enumerate(config['manifest']['files'],1):
        path=ROOT/'data'/item['file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']
        raw=np.loadtxt(path,delimiter=',');assert raw.shape==(747,30) and np.isfinite(raw).all()
        T=raw[:,0].astype(int);X=raw[:,5:];assert T.sum()==139
        if first_X is None:first_X,first_T=X.copy(),T.copy()
        else:assert np.array_equal(X,first_X) and np.array_equal(T,first_T)
        known=np.mean((raw[:,4]-raw[:,3])[T==1]);assert np.isclose(known,4)
        for row in result[result.version==rep].itertuples():
            assert np.isclose(row.known_att,known)
            assert np.isclose(row.error,row.estimate-known)
            assert np.isclose(row.absolute_error,abs(row.error))
            assert np.allclose(np.quantile(boot.loc[boot.version==rep,row.method],[.025,.975]),[row.ci_low,row.ci_high])
    predicted=pd.read_csv(R/'predictions_version1.csv');a=predicted['T']==1;c=~a
    e=predicted.propensity.to_numpy();w=e[c]/(1-e[c])
    recalculated=[np.mean(predicted.loc[a,'Y']-predicted.loc[a,'m0']),
                  predicted.loc[a,'Y'].mean()-np.average(predicted.loc[c,'Y'],weights=w)]
    first=result[result.version==1].set_index('method').loc[methods]
    assert np.allclose(recalculated,first.estimate)
    summary=pd.read_csv(R/'method_summary.csv').set_index('method')
    for method in methods:
        q=result[result.method==method]
        assert np.isclose(summary.loc[method,'mae'],abs(q.error).mean())
        assert np.isclose(summary.loc[method,'rmse'],np.sqrt(np.mean(q.error**2)))
    assert len(pd.read_csv(R/'sensitivity.csv'))==100
    assert len(pd.read_csv(R/'split_sensitivity.csv'))==100
    notebook=ROOT/'ihdp_ols_ipw_att.ipynb';n=json.loads(notebook.read_text());code=[c for c in n['cells'] if c['cell_type']=='code']
    assert [c['execution_count'] for c in code]==list(range(1,len(code)+1))
    assert not any(o['output_type']=='error' for c in code for o in c['outputs'])
    for index,cell in enumerate(code):
        source=''.join(cell['source']);compile(source,f'cell-{index}','exec')
        for node in ast.walk(ast.parse(source)):
            if isinstance(node,ast.ImportFrom):assert node.module not in ['analysis','report_content']
    markdown='\n'.join(''.join(c['source']) for c in n['cells'] if c['cell_type']=='markdown')
    assert 'T <- X -> Y' in markdown
    for prompt in PROMPTS.values():assert prompt in markdown
    for section in SECTIONS.values():assert section in markdown
    assert len({c['id'] for c in n['cells']})==len(n['cells'])
    attachments=sum(len(c.get('attachments',{})) for c in n['cells'])
    assert attachments==6
    for cell in n['cells']:
        for attachment in cell.get('attachments',{}).values():assert base64.b64decode(attachment['image/png']).startswith(b'\x89PNG')
    pdf=ROOT/'ihdp_ols_ipw_att_report.pdf';reader=PdfReader(pdf);assert len(reader.pages)==15
    text=' '.join(' '.join(p.extract_text() for p in reader.pages).split())
    for prompt in PROMPTS.values():assert ' '.join(prompt.split()) in text
    doc=pymupdf.open(pdf);assert len(doc.get_toc())==15
    for index,page in enumerate(doc):
        for block in page.get_text('blocks'):
            assert block[0]>55 and block[2]<558 and block[1]>12 and block[3]<770,(index+1,block[:4])
    # Execute the notebook's actual imports/definitions in a new folder that contains
    # only the raw CSVs, without config.json, analysis.py, or prior analysis folders.
    previous=Path.cwd()
    with tempfile.TemporaryDirectory(prefix='ihdp-ols-ipw-portability-') as temporary:
        isolated=Path(temporary);(isolated/'data').mkdir()
        for item in config['manifest']['files']:shutil.copy2(ROOT/'data'/item['file'],isolated/'data'/item['file'])
        try:
            os.chdir(isolated);namespace={'__name__':'__main__'}
            exec(compile(''.join(code[0]['source']),'portable-setup','exec'),namespace)
            exec(compile(''.join(code[1]['source']),'portable-definitions','exec'),namespace)
            namespace['initialize']();obs,_,_,_=namespace['load_inputs']()
            with threadpool_limits(limits=1):
                e,m0,_=namespace['crossfit'](obs[0]);point=namespace['estimate_att'](obs[0],e,m0)
            assert np.allclose(point,first.estimate.to_numpy(),rtol=1e-12,atol=1e-12)
        finally:os.chdir(previous)
    validation={'methods':methods,'outcome_versions':10,'primary_result_rows':20,'paired_bootstrap_draws':2300,
       'bootstrap_quantiles_verified':True,'point_estimate_formulas_verified':True,'metric_summaries_verified':True,
       'notebook_code_cells_executed':len(code),'notebook_errors':0,'embedded_figures':attachments,
       'all_seven_sections_present':True,'verbatim_bullet_prompts_verified':len(PROMPTS),
       'pdf_pages':15,'pdf_bookmarks':15,'pdf_margins_verified':True,
       'isolated_notebook_setup_and_point_estimates_verified':True,
       'requires_previous_analysis_folders':False,'deliverable_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [pdf,notebook]}}
    (R/'validation.json').write_text(json.dumps(validation,indent=2)+'\n')
    print(json.dumps(validation,indent=2))


if __name__=='__main__':main()
