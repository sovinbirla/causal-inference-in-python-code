"""Render the feedback revision, with a focused narrative and appendices."""
from pathlib import Path
from html import escape
import hashlib
import json
import shutil
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,Spacer,PageBreak,Image,Preformatted
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader
from assets import load,figures,tables,HERE,PROJECT,FIG
from content import pages

INK=colors.HexColor('#203943');TEAL=colors.HexColor('#216785');PALE=colors.HexColor('#edf5f6')
PDF=HERE/'final_project_report_plain_language.pdf'


def fonts():
    base=Path('/System/Library/Fonts/Supplemental')
    if not (base/'Georgia.ttf').exists():
        return 'Times-Roman'
    for name,file in [('ReaderSerif','Georgia.ttf'),('ReaderSerifBold','Georgia Bold.ttf'),('ReaderSerifItalic','Georgia Italic.ttf'),('ReaderSerifBoldItalic','Georgia Bold Italic.ttf')]:
        pdfmetrics.registerFont(TTFont(name,str(base/file)))
    pdfmetrics.registerFontFamily('ReaderSerif',normal='ReaderSerif',bold='ReaderSerifBold',italic='ReaderSerifItalic',boldItalic='ReaderSerifBoldItalic')
    return 'ReaderSerif'


class Report(SimpleDocTemplate):
    def afterFlowable(self,item):
        if isinstance(item,Paragraph) and item.style.name=='Chapter':
            self.canv.bookmarkPage(item.bookmark)
            self.canv.addOutlineEntry(item.getPlainText(),item.bookmark,level=0,closed=False)


def main():
    d=load();figures(d);tt=tables(d);plan=pages();serif=fonts()
    styles={
        'title':ParagraphStyle('Chapter',fontName='Helvetica-Bold',fontSize=18.4,leading=22.5,textColor=INK,spaceAfter=8),
        'sub':ParagraphStyle('Subtitle',fontName='Helvetica',fontSize=11,leading=14.3,textColor=TEAL,spaceAfter=12),
        'p':ParagraphStyle('Body',fontName=serif,fontSize=10.9,leading=15.1,textColor=INK,spaceAfter=8),
        'ap':ParagraphStyle('AppendixBody',fontName=serif,fontSize=10.3,leading=14,textColor=INK,spaceAfter=8),
        'h':ParagraphStyle('Subheading',fontName='Helvetica-Bold',fontSize=11.8,leading=15.5,textColor=TEAL,spaceBefore=4,spaceAfter=6),
        'caption':ParagraphStyle('Caption',fontName='Helvetica',fontSize=8.7,leading=11.6,textColor=colors.HexColor('#596c75'),spaceBefore=5,spaceAfter=9),
        'cell':ParagraphStyle('Cell',fontName='Helvetica',fontSize=9.3,leading=12.2,textColor=INK),
        'acell':ParagraphStyle('AppendixCell',fontName='Helvetica',fontSize=8.9,leading=11.5,textColor=INK),
        'head':ParagraphStyle('Head',fontName='Helvetica-Bold',fontSize=8.9,leading=11.5,textColor=colors.white),
        'boxh':ParagraphStyle('BoxTitle',fontName='Helvetica-Bold',fontSize=10.8,leading=14.3,textColor=TEAL,spaceAfter=4),
        'boxp':ParagraphStyle('BoxBody',fontName='Helvetica',fontSize=10.1,leading=14,textColor=INK),
        'toc':ParagraphStyle('Contents',fontName='Helvetica',fontSize=9.2,leading=12,textColor=INK),
        'ref':ParagraphStyle('Reference',fontName='Helvetica',fontSize=8.9,leading=12,textColor=INK,spaceAfter=7),
        'code':ParagraphStyle('Code',fontName='Courier',fontSize=8.7,leading=12,textColor=INK,backColor=PALE,borderPadding=7,spaceAfter=10),
    }
    story=[]
    for i,page in enumerate(plan,1):
        while story and isinstance(story[-1],Spacer):story.pop()
        if story:story.append(PageBreak())
        appendix=page['title'].startswith(('Appendix','References'))
        title=Paragraph(page['title'],styles['title']);title.bookmark=f'section-{i}'
        story.extend([title,Paragraph(page['subtitle'],styles['sub'])])
        for block in page['blocks']:
            kind=block[0]
            if kind=='p':story.append(Paragraph(block[1],styles['ap' if appendix else 'p']))
            elif kind=='h':story.append(Paragraph(block[1],styles['h']))
            elif kind=='code':story.append(Preformatted(block[1],styles['code']))
            elif kind=='box':
                tab=Table([[[Paragraph(block[1],styles['boxh']),Paragraph(block[2],styles['boxp'])]]],colWidths=[492])
                tab.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),PALE),('BOX',(0,0),(-1,-1),.5,colors.HexColor('#c7dfe4')),
                                        ('LEFTPADDING',(0,0),(-1,-1),11),('RIGHTPADDING',(0,0),(-1,-1),11),
                                        ('TOPPADDING',(0,0),(-1,-1),8),('BOTTOMPADDING',(0,0),(-1,-1),8)]))
                story.extend([tab,Spacer(1,9)])
            elif kind=='table':
                head,rows,widths=tt[block[1]];cell=styles['acell' if appendix else 'cell']
                arr=[[Paragraph(escape(str(c)),styles['head']) for c in head]]
                arr += [[Paragraph(escape(str(c)),cell) for c in row] for row in rows]
                tab=Table(arr,colWidths=widths,hAlign='LEFT',repeatRows=1)
                pad=3.2 if appendix else 4.5
                tab.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),INK),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f0f5f6')]),
                                        ('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,-1),(-1,-1),.5,colors.HexColor('#bacfd7')),
                                        ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
                                        ('TOPPADDING',(0,0),(-1,-1),pad),('BOTTOMPADDING',(0,0),(-1,-1),pad)]))
                story.extend([tab,Paragraph(block[2],styles['caption'])])
            elif kind=='figure':
                path=FIG/f'{block[1]}.png';w,h=ImageReader(str(path)).getSize()
                heights={'eda':185,'dag':205,'regression':170,'design':210,'first_intervals':155,'stress':170,
                         'cate_scatter':185,'moderators':180,'errors':170,'groups':165,'benefit':155,
                         'eda_cohort_sites':220,'eda_six_distributions':290,'eda_correlations':270,
                         'eda_baseline_outcome':215,'eda_outcome_versions':265}
                scale=min(492/w,heights[block[1]]/h)
                story.extend([Image(str(path),width=w*scale,height=h*scale),Paragraph(block[2],styles['caption'])])
            elif kind=='contents':
                rows=[]
                for j,target in enumerate(plan[2:],3):
                    rows.append([Paragraph(f'<link href="#section-{j}" color="#216785">{escape(target["title"])}</link>',styles['toc']),Paragraph(str(j),styles['toc'])])
                tab=Table(rows,colWidths=[462,30]);tab.setStyle(TableStyle([('LEFTPADDING',(0,0),(-1,-1),0),('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),2)]))
                story.extend([tab,Spacer(1,12)])
            elif kind=='references':
                refs=[
                    '[1] Hill, J. L. (2011). Bayesian Nonparametric Modeling for Causal Inference. Journal of Computational and Graphical Statistics, 20(1), 217-240. <link href="https://doi.org/10.1198/jcgs.2010.08162" color="#216785">Article</link>.',
                    '[2] Louizos and colleagues (2017). Causal Effect Inference with Deep Latent-Variable Models. NeurIPS 30. <link href="https://arxiv.org/abs/1705.08821" color="#216785">Paper</link>.',
                    '[3] AMLab-Amsterdam. CEVAE dataset and loader, revision 9081f863e24ce21bd34c8d6a41bf0edc7d1b65dd. <link href="https://github.com/AMLab-Amsterdam/CEVAE" color="#216785">Repository</link>.',
                    '[4] Kunzel, Sekhon, Bickel, and Yu (2019). Metalearners for estimating heterogeneous treatment effects using machine learning. PNAS, 116(10), 4156-4165. <link href="https://doi.org/10.1073/pnas.1804597116" color="#216785">Article</link>.',
                    '[5] PyWhy. DoWhy v0.11: Refuting Effect Estimates. <link href="https://www.pywhy.org/dowhy/v0.11/user_guide/refuting_causal_estimates/refuting_effect_estimates/index.html" color="#216785">Guide</link>. Checks here are custom sensitivity exercises, not claimed DoWhy refuter runs.',
                    '[6] Dorie, V. NPCI source: IHDP baseline selection, covariate order, and source data. Revision ba08244f35575831d81990c505e70f4fc2e69d80. <link href="https://github.com/vdorie/npci/blob/ba08244f35575831d81990c505e70f4fc2e69d80/examples/ihdp_sim/data.R" color="#216785">Source loader</link>. Source file and checksums are retained for row-level verification.',
                    '[7] PyWhy EconML. IHDP data documentation: baseline variable descriptions. <link href="https://github.com/py-why/EconML/blob/main/econml/data/data_doc.tex" color="#216785">Documentation</link>. Names were used only after matching the NPCI records to this benchmark; other IHDP releases have different variable sets.',
                ]
                story.extend(Paragraph(ref,styles['ref']) for ref in refs)
    while story and isinstance(story[-1],Spacer):story.pop()
    def footer(c,doc):
        c.setFillColor(TEAL);c.setFont('Helvetica-Bold',8);c.drawString(60,764,'IHDP  /  REVISED PLAIN-LANGUAGE REPORT')
        c.setStrokeColor(colors.HexColor('#bacfd7'));c.line(60,752,552,752)
        c.setFillColor(colors.HexColor('#596c75'));c.setFont('Helvetica',8)
        c.drawString(60,29,'Sovin Birla | Causal Models | December 2, 2026');c.drawRightString(552,29,f'{doc.page} / {len(plan)}')
    doc=Report(str(PDF),pagesize=(612,792),leftMargin=60,rightMargin=60,topMargin=57,bottomMargin=49,
               title='Early developmental intervention: revised plain-language IHDP report',author='Sovin Birla')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    pdf=PdfReader(PDF)
    check=[{'page':i,'characters':len(p.extract_text()),'start':p.extract_text().splitlines()[2:5]} for i,p in enumerate(pdf.pages,1)]
    (HERE/'layout_check.json').write_text(json.dumps({'expected':len(plan),'actual':len(pdf.pages),'pages':check},indent=2)+'\n')
    assert len(pdf.pages)==len(plan),f'Unexpected overflow: {len(pdf.pages)} pages / {len(plan)} planned; inspect layout_check.json'
    for i,page in enumerate(pdf.pages):
        assert plan[i]['title'] in page.extract_text().replace('\n',' '),(i+1,plan[i]['title'])
        assert '\ufffd' not in page.extract_text()
    meta=json.loads((HERE/'results/revision_metadata.json').read_text())
    for f,sha in meta['original_results_hashes'].items():assert hashlib.sha256((PROJECT/f).read_bytes()).hexdigest()==sha
    targets=[PROJECT.parent/'final_project_report_plain_language.pdf',
             HERE.parent/'final_project_report_plain_language.pdf']
    workspace=PROJECT.parents[3]
    if (workspace/'causal-inference-in-python-code').is_dir() and (workspace/'output/pdf').is_dir():
        targets.append(workspace/'output/pdf/final_project_report_plain_language.pdf')
    for target in targets:
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(PDF,target)
    print(f'Built {PDF}: {len(pdf.pages)} pages; original model results verified unchanged.')


if __name__=='__main__':main()
