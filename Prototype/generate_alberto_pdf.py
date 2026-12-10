from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from pathlib import Path

def create_alberto_pdf(output_path: str = "data/alberto_operating_sheet_8457.pdf"):
    Path("data").mkdir(exist_ok=True)
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=30
    )
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        textColor=colors.HexColor("#1A202C")
    )
    header_label_style = ParagraphStyle(
        'HeaderLabel',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#4A5568")
    )
    header_val_style = ParagraphStyle(
        'HeaderVal',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#1A202C")
    )
    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#2D3748")
    )
    table_cell_bold = ParagraphStyle(
        'TableCellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#1A202C")
    )
    table_head_style = ParagraphStyle(
        'TableHead',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=colors.white
    )

    story = []

    # 1. Title Banner
    story.append(Paragraph("ALBERTO GMBH & CO. KG — OPERATING SHEET", title_style))
    story.append(Paragraph("<font size=9 color='#718096'>SAP Production Specification & Bill of Materials • Export ID: ALB-272-5874</font>", styles['Normal']))
    story.append(Spacer(1, 14))

    # 2. Header Metadata Box
    header_data = [
        [
            Paragraph("<b>Season:</b> 272", header_val_style),
            Paragraph("<b>Shipment:</b> 5874", header_val_style),
            Paragraph("<b>Order PO:</b> 13546", header_val_style),
            Paragraph("<b>Article SAP:</b> 5435", header_val_style),
        ],
        [
            Paragraph("<b>Style:</b> 8457 - BILL", header_val_style),
            Paragraph("<b>Prod Site:</b> DEMCO Confection", header_val_style),
            Paragraph("<b>Wash Site:</b> DEMCO Délavage", header_val_style),
            Paragraph("<b>Date:</b> 18.11.2026", header_val_style),
        ]
    ]
    t_header = Table(header_data, colWidths=[130, 130, 130, 140])
    t_header.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F7FAFC")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#CBD5E0")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_header)
    story.append(Spacer(1, 15))

    # 3. The 7 Columns BOM Table
    table_rows = [
        [
            Paragraph("KL", table_head_style),
            Paragraph("GR", table_head_style),
            Paragraph("Material", table_head_style),
            Paragraph("Description", table_head_style),
            Paragraph("Dim", table_head_style),
            Paragraph("Colour", table_head_style),
            Paragraph("Operation", table_head_style),
        ]
    ]

    raw_items = [
        ("03", "02", "1281", "Organic Denim", "0", "0005", "Main body construction"),
        ("10", "05", "1528", "pocket lining ALOE", "0", "0666", "pocket bag front pocket"),
        ("40", "04", "4004", "interlining 50mm Art. 400", "50", "0008", "waistband; double fabric"),
        ("40", "01", "4151", "waistband interlining 104 mm", "104", "0008", "reinforcement button"),
        ("50", "01", "5108", "bias binding Aloe 27 mm", "27", "0666", "slit trimming upper fly edging"),
        ("20", "01", "2101", "metallic zipper 14 cm", "14", "0247", "fly closure"),
        ("60", "09", "6902", "size/composition Label PPt 4099", "0", "0010", "above right pocket bag under waistband"),
        ("60", "09", "6905", "foil carelabel", "0", "0010", "attached to composition label"),
        ("60", "10", "63006", "woven label recl. Oeko Tex 100", "0", "0001", "above composition label under waistband as loop"),
        ("60", "07", "6740", "woven label care instruction denim/ppt", "0", "0001", "care labeling"),
        ("70", "02", "7002", "yarn cord", "0", "0005", "pocket & inseam heavy stitching"),
        ("70", "01", "7001", "yarn kuma", "0", "0005", "general assembly seam"),
    ]

    for kl, gr, mat, desc, dim, col, op in raw_items:
        table_rows.append([
            Paragraph(kl, table_cell_bold),
            Paragraph(gr, table_cell_style),
            Paragraph(mat, table_cell_bold),
            Paragraph(desc, table_cell_style),
            Paragraph(dim if dim != "0" else "-", table_cell_style),
            Paragraph(col, table_cell_style),
            Paragraph(op, table_cell_style),
        ])

    t_bom = Table(table_rows, colWidths=[30, 25, 55, 160, 35, 45, 180])
    t_bom.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1E3A8A")),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#CBD5E1")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]))
    story.append(t_bom)

    doc.build(story)
    print(f"Successfully generated authentic Alberto Operating Sheet PDF: {output_path}")

if __name__ == "__main__":
    create_alberto_pdf()
