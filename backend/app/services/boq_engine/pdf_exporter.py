"""Read-only PDF projection of one immutable version; no live rates or maths."""
import hashlib
import io
import json
from pathlib import Path
from xml.sax.saxutils import escape


def export_pdf(version):
    import reportlab
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4,landscape
    from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,LongTable,TableStyle,PageBreak

    fonts=Path(reportlab.__file__).resolve().parent/'fonts'
    for name,file in [('CADVera','Vera.ttf'),('CADVeraBold','VeraBd.ttf')]:
        if name not in pdfmetrics.getRegisteredFontNames():pdfmetrics.registerFont(TTFont(name,str(fonts/file)))
    pdfmetrics.registerFontFamily('CADVera',normal='CADVera',bold='CADVeraBold',italic='CADVera',boldItalic='CADVeraBold')
    styles=getSampleStyleSheet()
    body=ParagraphStyle('CADBody',parent=styles['BodyText'],fontName='CADVera',fontSize=8,leading=11,spaceAfter=5)
    title=ParagraphStyle('CADTitle',parent=body,fontName='CADVeraBold',fontSize=16,leading=20,spaceAfter=10)
    heading=ParagraphStyle('CADHeading',parent=body,fontName='CADVeraBold',fontSize=11,leading=14,spaceBefore=10)
    def p(value,style=body):return Paragraph(escape(str(value)),style)
    snapshot=json.loads(version.snapshot_json)
    stream=io.BytesIO()
    document=SimpleDocTemplate(stream,pagesize=landscape(A4),leftMargin=36,rightMargin=36,topMargin=36,bottomMargin=36,
        title=f'CAD2BOQ version {version.id}',author='CAD2BOQ')
    story=[p('Bill of Quantities and Cost',title),p(snapshot['drawing_name'],heading),
        p(f'Stored version {version.id} | Created by {version.created_by} | UTC {version.created_at}'),
        p(snapshot['rate_label']),p('Currency: INR. Amounts and quantities below are stored values, not recalculated.'),
        p(f"Source: {snapshot['template']['source']} | Date: {snapshot['template']['source_date']}"),
        p('Snapshot SHA-256: '+hashlib.sha256(version.snapshot_json.encode('utf-8')).hexdigest())]
    columns=['sr_no','description','unit','quantity','rate','amount','category']
    rows=[[p(x) for x in ['No.','Work','Unit','Quantity','Rate (INR)','Amount (INR)','Category']]]
    rows += [[p(row[key]) for key in columns] for row in snapshot['items']]
    table=LongTable(rows,colWidths=[28,210,40,80,90,100,110],repeatRows=1,hAlign='LEFT')
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e2e8f0')),
        ('GRID',(0,0),(-1,-1),.3,colors.lightgrey),('VALIGN',(0,0),(-1,-1),'TOP'),
        ('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5)]))
    story.extend([Spacer(1,10),table,p('Cost summary',heading)])
    summary=snapshot['summary']
    for category,amount in summary['categories'].items():story.append(p(f'Category {category}: {amount} INR'))
    for key in ('subtotal','contingency_percent','contingency','grand_total'):
        story.append(p(f"{key}: {summary[key]}"+(' %' if key=='contingency_percent' else ' INR')))
    story.extend([PageBreak(),p('Traceability',title),
        p('CAD entities -> reviewed elements -> measurements/provenance -> formula -> quantity -> BOQ line.'),
        p('Default heights, thicknesses and opening sizes remain assumed unless source provenance records extraction or user entry. Stored cleanup/measurement provenance is reproduced below.')])
    for row in snapshot['items']:
        story.extend([p(f"{row['key']} | {row['description']}",heading),p('Formula: '+row['formula']),
            p('Status: '+row['calc_status'])])
        for trace in row['traces']:
            # Separate flowables can paginate even when geometry/provenance is long.
            for key,value in trace.items():
                story.append(p(key+': '+json.dumps(value,ensure_ascii=False,sort_keys=True)))
            story.append(Spacer(1,6))
    def footer(canvas,doc):
        canvas.saveState();canvas.setFont('CADVera',7)
        canvas.drawString(36,20,f'CAD2BOQ | Stored version {version.id} | Page {doc.page}')
        canvas.restoreState()
    document.build(story,onFirstPage=footer,onLaterPages=footer)
    stream.seek(0)
    return stream
