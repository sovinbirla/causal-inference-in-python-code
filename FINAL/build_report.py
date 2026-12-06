"""Render the rubric-aligned standalone PDF with portable built-in fonts."""
from pathlib import Path
from xml.sax.saxutils import escape
import json
from PIL import Image as PILImage
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,TableStyle,Image,Spacer,PageBreak
from report_content import pages,PROMPTS
ROOT=Path(__file__).resolve().parent


def build():
    blue='#216785';ink='#203943'
    body=ParagraphStyle('body',fontName='Helvetica',fontSize=10.5,leading=14.6,textColor=colors.HexColor(ink),spaceAfter=9)
    title=ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=18.1,leading=22.1,textColor=colors.HexColor(blue),spaceAfter=8)
    subtitle=ParagraphStyle('subtitle',fontName='Helvetica',fontSize=10.4,leading=13.8,textColor=colors.HexColor('#637782'),spaceAfter=14)
    heading=ParagraphStyle('heading',fontName='Helvetica-Bold',fontSize=11.7,leading=15.5,textColor=colors.HexColor(blue),spaceBefore=4,spaceAfter=7)
    prompt=ParagraphStyle('prompt',fontName='Helvetica-Bold',fontSize=10.0,leading=13.5,textColor=colors.HexColor(blue),spaceBefore=5,spaceAfter=7)
    caption=ParagraphStyle('caption',fontName='Helvetica-Oblique',fontSize=8.7,leading=11.5,textColor=colors.HexColor('#50646e'),spaceAfter=10)
    cell=ParagraphStyle('cell',fontName='Helvetica',fontSize=9.2,leading=12.0,textColor=colors.HexColor(ink))
    equation=ParagraphStyle('equation',fontName='Courier',fontSize=9.1,leading=13.2,textColor=colors.HexColor(ink))
    content=pages(ROOT);story=[]
    def P(text,style=body):return Paragraph(text,style)
    class Document(SimpleDocTemplate):
        def afterFlowable(self,flowable):
            if getattr(flowable,'_bookmark',None):
                self.canv.bookmarkPage(flowable._bookmark);self.canv.addOutlineEntry(flowable.getPlainText(),flowable._bookmark,0,False)
    def footer(canvas,doc):
        canvas.saveState();canvas.setStrokeColor(colors.HexColor('#c6d7de'));canvas.setLineWidth(.5);canvas.line(60,752,552,752)
        canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#607782'));canvas.drawString(60,764,'IHDP | STANDALONE OLS AND IPW ATT REPORT')
        canvas.drawString(60,29,'Sovin Birla | December 4, 2026');canvas.drawRightString(552,29,f'{doc.page} / {len(content)}');canvas.restoreState()
    for index,page in enumerate(content):
        if index:story.append(PageBreak())
        head=P(page['title'],title);head._bookmark=f'section-{index+1}';story.extend([head,P(page['subtitle'],subtitle)])
        for block in page['blocks']:
            kind=block[0]
            if kind=='p':story.append(P(block[1]))
            elif kind=='h':story.append(P(block[1],heading))
            elif kind=='prompt':story.append(P(escape(block[1]),prompt))
            elif kind in ['box','equation']:
                inside=[P(block[1],equation)] if kind=='equation' else [P(block[1],heading),P(block[2])]
                table=Table([[inside]],colWidths=[492]);table.setStyle(TableStyle([
                    ('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#edf4f6')),('BOX',(0,0),(-1,-1),.5,colors.HexColor('#d2e1e8')),
                    ('LEFTPADDING',(0,0),(-1,-1),11),('RIGHTPADDING',(0,0),(-1,-1),11),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7 if kind=='equation' else 2)]))
                story.extend([table,Spacer(1,10)])
            elif kind=='table':
                rows,widths,text=block[1:]
                t=Table([[P(escape(str(value)),cell) for value in row] for row in rows],colWidths=widths,repeatRows=1)
                t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#d9e8ee')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f4f7f8')]),
                    ('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),
                    ('TOPPADDING',(0,0),(-1,-1),4.6),('BOTTOMPADDING',(0,0),(-1,-1),4.6),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#b4cbd5'))]))
                story.extend([t,Spacer(1,6)])
                if text:story.append(P(text,caption))
            elif kind=='figure':
                _,name,text,height=block;path=ROOT/'figures'/f'{name}.png';w,h=PILImage.open(path).size;scale=min(492/w,height/h)
                story.extend([Image(str(path),width=w*scale,height=h*scale),Spacer(1,6),P(text,caption)])
    path=ROOT/'ihdp_ols_ipw_att_report.pdf'
    Document(str(path),pagesize=(612,792),leftMargin=60,rightMargin=60,topMargin=57,bottomMargin=49,
        title='IHDP Final Project: ATT with OLS and IPW',author='Sovin Birla').build(story,onFirstPage=footer,onLaterPages=footer)
    reader=PdfReader(path);assert len(reader.pages)==len(content),(len(reader.pages),len(content))
    for index,p in enumerate(reader.pages):assert content[index]['title'] in p.extract_text().replace('\n',' '),(index+1,'Section overflow')
    normalized=' '.join(' '.join(p.extract_text() for p in reader.pages).split())
    for key,value in PROMPTS.items():assert ' '.join(value.split()) in normalized,('Missing verbatim prompt',key)
    print(json.dumps({'pdf':str(path),'pages':len(reader.pages),'verbatim_prompts_verified':len(PROMPTS)},indent=2))
    return path


if __name__=='__main__':build()
