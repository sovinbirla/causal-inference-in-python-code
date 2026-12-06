"""Regenerate an executed notebook with all code and rubric responses embedded."""
from pathlib import Path
import base64,contextlib,html,inspect,io,json,os,re,time
ROOT=Path(__file__).resolve().parent


def make_code(source,section):
    return {'cell_type':'code','metadata':{'rubric_section':section},'source':source.strip().splitlines(keepends=True),
            'execution_count':None,'outputs':[]}


def narrative_cell(page,index):
    lines=[f"### {page['title']}",page['subtitle'],''];attachments={}
    def plain(s):
        s=re.sub(r'<link href="([^"]+)"[^>]*>(.*?)</link>',r'[\2](\1)',s)
        s=s.replace('<br/>','\n')
        return html.unescape(re.sub(r'</?(?:b|i|font)(?:\s[^>]*)?>','',s))
    for block in page['blocks']:
        kind=block[0]
        if kind=='prompt':lines.extend(['**'+block[1]+'**',''])
        elif kind=='p':lines.extend([plain(block[1]),''])
        elif kind=='h':lines.extend(['#### '+block[1],''])
        elif kind=='equation':lines.extend(['```text',plain(block[1]),'```',''])
        elif kind=='box':lines.extend(['**'+block[1]+'**',plain(block[2]),''])
        elif kind=='table':
            rows=block[1]
            def row(values):return '| '+' | '.join(str(v).replace('|','\\|') for v in values)+' |'
            lines.append(row(rows[0]));lines.append(row(['---']*len(rows[0])));lines.extend(row(v) for v in rows[1:]);lines.extend(['',block[3],''])
        elif kind=='figure':
            name=block[1]+'.png';attachments[name]={'image/png':base64.b64encode((ROOT/'figures'/name).read_bytes()).decode()}
            lines.extend([f'![{block[2]}](attachment:{name})',block[2],''])
    cell={'cell_type':'markdown','metadata':{'rubric_section':page['section']},'source':'\n'.join(lines).splitlines(keepends=True),'id':f'report-{index:02}'}
    if attachments:cell['attachments']=attachments
    return cell


def main():
    os.chdir(ROOT)
    import analysis
    from report_content import pages,PROMPTS,SECTIONS
    # The executable notebook has no dependency on analysis.py or config.json.
    imports=Path(analysis.__file__).read_text().split('# Runtime configuration.')[0]
    setup=imports+'\nROOT=Path.cwd()\nCONFIG='+repr(analysis.CONFIG)+"\nDATA=ROOT/'data';RESULTS=ROOT/'results';FIGURES=ROOT/'figures'\nMETHODS=['OLS regression (ATT)','IPW (ATT)']\nBLUE='#216785';GRAY='#87939b';ORANGE='#b97842'\n"
    definitions='\n\n'.join(inspect.getsource(getattr(analysis,name)) for name in
      ['initialize','load_inputs','save_figure','descriptive_analysis','make_folds','features','crossfit','estimate_att',
       'validate_estimators','bootstrap_one','run_estimation','evaluate','result_figures','robustness','write_metadata'])
    code=[make_code(setup,1),make_code(definitions,2),
      make_code("started=time.time()\ninitialize()\nobserved,oracle,base,audit=load_inputs()\ndescriptive_analysis(observed,base)\nprint(audit.drop(columns='sha256').to_string(index=False))\nprint(pd.DataFrame(CONFIG['variables']).to_string(index=False))\nprint(pd.read_csv(RESULTS/'numeric_summary.csv').to_string(index=False))",2),
      make_code("with threadpool_limits(limits=1):\n    validation=validate_estimators()\nprint('Known-effect implementation check:',validation)\nestimates,primary,boot=run_estimation(observed)\nprint(estimates.to_string(index=False))",3),
      make_code("results,summary,diagnostics=evaluate(observed,oracle,estimates,primary,boot)\nresult_figures(observed,results,primary)\nprint(results.to_string(index=False,float_format=lambda x:f'{x:.3f}'))\nprint(summary.to_string(float_format=lambda x:f'{x:.3f}'))\nprint('Overlap, balance, and weight diagnostics:',json.dumps(diagnostics,indent=2))",4),
      make_code("sensitivity,splits=robustness(observed,primary)\nprint('Known ATT calculations:')\nprint(pd.read_csv(RESULTS/'known_att_calculation.csv').to_string(index=False))\nprint('Fixed model and weight alternatives:')\nprint(sensitivity.query('version==1').pivot(index='variant',columns='method',values='estimate').to_string())\nprint('Version-1 split ranges:')\nprint(splits.query('version==1').groupby('method').estimate.agg(['min','max']).to_string())",5),
      make_code("metadata=write_metadata(started,validation)\nprint('Code repository:',CONFIG['repository'])\nprint('Run metadata:',json.dumps(metadata,indent=2))\nprint('All data, model, and role-separation assertions passed.')",7)]
    namespace={'__name__':'__main__'}
    for index,cell in enumerate(code,1):
        stream=io.StringIO();cell['execution_count']=index
        with contextlib.redirect_stdout(stream):exec(compile('\n'.join(cell['source']),f'notebook-cell-{index}','exec'),namespace)
        if stream.getvalue():cell['outputs']=[{'output_type':'stream','name':'stdout','text':stream.getvalue().splitlines(keepends=True)}]
        cell['id']=f'code-{index:02}';print(f'Executed notebook code cell {index}',flush=True)
    narrative=pages(ROOT);cells=[{'cell_type':'markdown','metadata':{},'id':'title','source':[
      '# IHDP Final Project: ATT with OLS and IPW\n',
      'This executed, self-contained notebook answers all seven report sections and quotes every rubric bullet verbatim.\n',
      'Run all cells from top to bottom. All functions and configuration are embedded; raw CSVs download from pinned URLs if absent.\n',
      'Outputs are written into data/, results/, and figures/ relative to the notebook working directory.\n']}]
    for section in range(1,8):
        cells.append({'cell_type':'markdown','metadata':{},'id':f'section-{section}', 'source':['## '+SECTIONS[section]+'\n']})
        cells.extend(narrative_cell(page,i) for i,page in enumerate(narrative) if page['section']==section)
        cells.extend(c for c in code if c['metadata']['rubric_section']==section)
    metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},
      'language_info':{'name':'python','version':namespace['platform'].python_version(),'mimetype':'text/x-python','file_extension':'.py'},
      'execution':{'all_code_cells_executed':True,'errors':0},'rubric_prompts':PROMPTS}
    notebook={'cells':cells,'metadata':metadata,'nbformat':4,'nbformat_minor':5}
    target=ROOT/'ihdp_ols_ipw_att.ipynb';target.write_text(json.dumps(notebook,indent=1)+'\n')
    md='\n'.join(''.join(c['source']) for c in cells if c['cell_type']=='markdown')
    for value in PROMPTS.values():assert value in md
    print('Saved executed notebook:',target)


if __name__=='__main__':main()
