"""
DE.M.CO - Multi-Client Synthetic Mock Dossier Generator
Generates realistic dossiers for all major export clients and business cases:
1. Alberto S272_PO13546 (8457 - BILL): Case 3 Variant & Stock Alert (Fil Kuma)
2. Alberto S272_PO13800 (7210 - IAN): Case 2 Strict Repeat 100%
3. Alberto S273_PO14100 (9250 - CHINO RELAX): Case 1 Brand New Style + Typo Resolution (Bundvliss)
4. Alberto S272_PO13690 (6100 - ROB SLIM): Case 4 Ambiguous / 50% Split Contribution
5. Levi's LEVIS_PO88210 (501 - ORIGINAL FIT): Case 5 Centric PLM Tech Pack (Rigid Selvedge, Copper Rivets, Arcuate Gold)
6. Inditex INDITEX_PO55401 (ZARA - SLIM RAW): Case 6 Fast Fashion Matrix (Super-Stretch, ZDHC QR Code, Zamak Black)
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from pathlib import Path
import json
import shutil
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

styles = getSampleStyleSheet()
title_style = ParagraphStyle(
    'DocTitle', parent=styles['Normal'],
    fontName='Helvetica-Bold', fontSize=14, leading=18, textColor=colors.HexColor("#1A202C")
)
header_val_style = ParagraphStyle(
    'HeaderVal', parent=styles['Normal'],
    fontName='Helvetica', fontSize=8.5, leading=12, textColor=colors.HexColor("#1A202C")
)
table_cell_style = ParagraphStyle(
    'TableCell', parent=styles['Normal'],
    fontName='Helvetica', fontSize=7.5, leading=9.5, textColor=colors.HexColor("#2D3748")
)
table_cell_bold = ParagraphStyle(
    'TableCellBold', parent=styles['Normal'],
    fontName='Helvetica-Bold', fontSize=7.5, leading=9.5, textColor=colors.HexColor("#1A202C")
)
table_head_style = ParagraphStyle(
    'TableHead', parent=styles['Normal'],
    fontName='Helvetica-Bold', fontSize=8, leading=10, textColor=colors.white
)

def build_techpack_pdf(output_path, client_banner, sub_banner, meta, rows, brand_color="#1E3A8A"):
    doc = SimpleDocTemplate(str(output_path), pagesize=A4, rightMargin=20, leftMargin=20, topMargin=20, bottomMargin=20)
    story = []

    # Title Banner
    story.append(Paragraph(client_banner, title_style))
    story.append(Paragraph(f"<font size=8 color='#718096'>{sub_banner} • Export ID: {meta.get('export_id', 'DEM-EXP-01')}</font>", styles['Normal']))
    story.append(Spacer(1, 10))

    # Header Box
    header_data = [
        [
            Paragraph(f"<b>Season:</b> {meta.get('season', 'N/A')}", header_val_style),
            Paragraph(f"<b>Shipment / Drop:</b> {meta.get('shipment', 'N/A')}", header_val_style),
            Paragraph(f"<b>PO Number:</b> {meta.get('po', 'N/A')}", header_val_style),
            Paragraph(f"<b>Article / Style ID:</b> {meta.get('article', 'N/A')}", header_val_style),
        ],
        [
            Paragraph(f"<b>Style & Fit:</b> {meta.get('style', 'N/A')}", header_val_style),
            Paragraph(f"<b>Prod Plant:</b> {meta.get('prod_site', 'DEMCO Moknine')}", header_val_style),
            Paragraph(f"<b>Wash Plant:</b> {meta.get('wash_site', 'DEMCO Laundry')}", header_val_style),
            Paragraph(f"<b>Date:</b> {meta.get('date', '19.11.2026')}", header_val_style),
        ]
    ]
    t_header = Table(header_data, colWidths=[135, 135, 135, 150])
    t_header.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F8FAFC")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#CBD5E1")),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_header)
    story.append(Spacer(1, 12))

    # Table Header
    table_data = [[
        Paragraph("KL", table_head_style),
        Paragraph("GR", table_head_style),
        Paragraph("Material", table_head_style),
        Paragraph("Description / Trimming", table_head_style),
        Paragraph("Dim", table_head_style),
        Paragraph("Colour", table_head_style),
        Paragraph("Operation / Placement", table_head_style),
    ]]

    for r in rows:
        table_data.append([
            Paragraph(str(r.get("kl", "")), table_cell_bold),
            Paragraph(str(r.get("gr", "01")), table_cell_style),
            Paragraph(str(r.get("material", "")), table_cell_bold),
            Paragraph(str(r.get("description", "")), table_cell_style),
            Paragraph(str(r.get("dim", "-")) if float(r.get("dim", 0)) > 0 else "-", table_cell_style),
            Paragraph(str(r.get("colour", "")), table_cell_style),
            Paragraph(str(r.get("operation", "")), table_cell_style),
        ])

    col_widths = [26, 26, 52, 190, 32, 42, 187]
    t_bom = Table(table_data, colWidths=col_widths, repeatRows=1)
    t_bom.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(brand_color)),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
        ('TOPPADDING', (0, 0), (-1, 0), 5),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ('TOPPADDING', (0, 1), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_bom)
    doc.build(story)
    print(f"Generated PDF Tech Pack at {output_path}")

def build_order_matrix_excel(output_path, client_name, po_number, style_name, total_qty, size_matrix, bom_rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Matrice Commande Commerciale"
    ws.views.sheetView[0].showGridLines = True

    navy_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    light_blue_fill = PatternFill(start_color="DBEAFE", end_color="DBEAFE", fill_type="solid")
    amber_fill = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
    gray_border = Border(left=Side(style='thin', color="CBD5E1"), right=Side(style='thin', color="CBD5E1"),
                         top=Side(style='thin', color="CBD5E1"), bottom=Side(style='thin', color="CBD5E1"))

    title_font = Font(name="Segoe UI", size=13, bold=True, color="1E3A8A")
    head_font = Font(name="Segoe UI", size=9, bold=True, color="FFFFFF")
    bold_font = Font(name="Segoe UI", size=8.5, bold=True)
    reg_font = Font(name="Segoe UI", size=8.5)

    # Banner
    ws["B2"] = f"{client_name.upper()} — BORDEREAU COMMERCIAL D'ORDRE DE FABRICATION"
    ws["B2"].font = title_font
    ws["B3"] = f"Ventilation des quantités par taille & Statuts de contribution pour import Win DEMCO ERP"
    ws["B3"].font = Font(name="Segoe UI", size=8.5, italic=True, color="64748B")

    # Order Header block
    ws["B5"] = "Donneur d'Ordre :"
    ws["B5"].font = bold_font
    ws["C5"] = client_name
    ws["B6"] = "PO Client :"
    ws["B6"].font = bold_font
    ws["C6"] = str(po_number)
    ws["E5"] = "Modèle / Fit :"
    ws["E5"].font = bold_font
    ws["F5"] = style_name
    ws["E6"] = "Quantité Totale :"
    ws["E6"].font = bold_font
    ws["F6"] = f"{total_qty:,} pièces".replace(",", " ")

    # Size Matrix Table
    ws["B8"] = "GRILLE DES TAILLES (REPARTITION POUR COUPE & WIN DEMCO)"
    ws["B8"].font = Font(name="Segoe UI", size=10, bold=True, color="1E3A8A")

    waist_headers = ["Longueur / Taille", "W28", "W30", "W31", "W32", "W33", "W34", "W36", "TOTAL COUPE"]
    for col_i, h in enumerate(waist_headers, start=2):
        cell = ws.cell(row=10, column=col_i, value=h)
        cell.font = head_font
        cell.fill = navy_fill
        cell.alignment = Alignment(horizontal="center")

    for r_i, r_data in enumerate(size_matrix, start=11):
        for c_i, val in enumerate(r_data, start=2):
            cell = ws.cell(row=r_i, column=c_i, value=val)
            cell.alignment = Alignment(horizontal="center")
            cell.border = gray_border
            if r_i == 10 + len(size_matrix) or c_i == 10:
                cell.font = bold_font
                cell.fill = light_blue_fill
            else:
                cell.font = reg_font

    # Commercial BOM Table
    start_bom_row = 12 + len(size_matrix)
    ws.cell(row=start_bom_row, column=2, value="NOMENCLATURE ACHATS & STATUTS DE CONTRIBUTION SCM").font = Font(name="Segoe UI", size=10, bold=True, color="1E3A8A")

    bom_heads = ["KL", "Réf Client", "Désignation Fourniture", "Quantité Totale", "Unité", "Contribution Client", "Statut SCM Déduit", "Commentaire Métier"]
    for col_i, h in enumerate(bom_heads, start=2):
        cell = ws.cell(row=start_bom_row + 2, column=col_i, value=h)
        cell.font = head_font
        cell.fill = navy_fill
        cell.alignment = Alignment(horizontal="center")

    for idx, r_data in enumerate(bom_rows):
        cur_r = start_bom_row + 3 + idx
        for c_i, val in enumerate(r_data, start=2):
            cell = ws.cell(row=cur_r, column=c_i, value=val if val is not None else "[VIDE / NULL]")
            cell.border = gray_border
            if c_i in [2, 3, 6]:
                cell.alignment = Alignment(horizontal="center")
            elif c_i in [5, 7]:
                cell.alignment = Alignment(horizontal="right")
            
            if val is None or val == "AMBIGU_HITL_REQUIS":
                cell.fill = amber_fill
                cell.font = bold_font
            else:
                cell.font = reg_font

    ws.column_dimensions["B"].width = 8
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 34
    ws.column_dimensions["E"].width = 16
    ws.column_dimensions["F"].width = 10
    ws.column_dimensions["G"].width = 22
    ws.column_dimensions["H"].width = 26
    ws.column_dimensions["I"].width = 46

    wb.save(str(output_path))
    print(f"Generated Order Matrix Excel at {output_path}")

def generate_all():
    base_dir = Path("data/dossiers")
    base_dir.mkdir(parents=True, exist_ok=True)

    # =========================================================================
    # 1. ALBERTO S272_PO13546 (8457 - BILL) - Cas 3 Variante & Rupture Fil Kuma
    # =========================================================================
    d1 = base_dir / "S272_PO13546"
    (d1 / "inputs").mkdir(parents=True, exist_ok=True)
    (d1 / "outputs").mkdir(parents=True, exist_ok=True)
    
    meta_13546 = {
        "export_id": "ALB-272-5872", "season": "272", "shipment": "5872", "po": "13546",
        "article": "8457", "style": "8457 - BILL", "prod_site": "DEMCO Confection Moknine",
        "wash_site": "DEMCO Délavage & Laser", "date": "18.11.2026"
    }
    rows_13546 = [
        {"kl": "03", "gr": "02", "material": "1281", "description": "Organic Denim 98% CO / 2% EA 11oz", "dim": 0, "colour": "0005", "operation": "Main body construction", "category_fr": "Tissu Principal", "contrib_demco": 0.0},
        {"kl": "10", "gr": "05", "material": "1528", "description": "pocket lining ALOE Vert Coton/Polyester", "dim": 0, "colour": "0666", "operation": "pocket bag front pocket", "category_fr": "Doublure Poches", "contrib_demco": 0.85},
        {"kl": "20", "gr": "01", "material": "2101", "description": "metallic zipper 14 cm YKK Antique Brass", "dim": 14, "colour": "0247", "operation": "fly closure", "category_fr": "Fermeture à Glissière", "contrib_demco": 0.40},
        {"kl": "40", "gr": "04", "material": "4004", "description": "interlining 50mm Art. 400 Bundvlies", "dim": 50, "colour": "0008", "operation": "waistband; double fabric", "category_fr": "Thermocollant & Renfort", "contrib_demco": 0.15},
        {"kl": "40", "gr": "01", "material": "4151", "description": "waistband interlining 104 mm Knopfloch", "dim": 104, "colour": "0008", "operation": "reinforcement buttonhole", "category_fr": "Thermocollant & Renfort", "contrib_demco": 0.10},
        {"kl": "50", "gr": "08", "material": "5108", "description": "bias binding Aloe 27 mm Schrägband", "dim": 27, "colour": "0666", "operation": "fly facing edge binding", "category_fr": "Biais & Bordage", "contrib_demco": 0.20},
        {"kl": "60", "gr": "09", "material": "6902", "description": "size/composition Label PPt 4099", "dim": 0, "colour": "0010", "operation": "under waistband right", "category_fr": "Étiquettes & Badges", "contrib_demco": 0.0},
        {"kl": "60", "gr": "09", "material": "6905", "description": "foil carelabel Alberto", "dim": 0, "colour": "0010", "operation": "attached to composition label", "category_fr": "Étiquettes & Badges", "contrib_demco": 0.0},
        {"kl": "60", "gr": "09", "material": "63006", "description": "woven label recl. Oeko Tex 100", "dim": 0, "colour": "0001", "operation": "inside fly loop", "category_fr": "Étiquettes & Badges", "contrib_demco": 0.0},
        {"kl": "60", "gr": "02", "material": "6200", "description": "Alberto Premium Shank Button 28L", "dim": 28, "colour": "0247", "operation": "center waistband closure", "category_fr": "Accessoires Métal", "contrib_demco": 0.0},
        {"kl": "70", "gr": "02", "material": "7002", "description": "yarn cord Nähgarn CORD", "dim": 0, "colour": "0005", "operation": "decorative stitching front & back", "category_fr": "Fils à Coudre", "contrib_demco": 0.35},
        {"kl": "70", "gr": "01", "material": "7001", "description": "yarn kuma Schließnahtgarn", "dim": 0, "colour": "0005", "operation": "overlock and main seam assembly", "category_fr": "Fils à Coudre", "contrib_demco": 0.35}
    ]
    build_techpack_pdf(d1 / "inputs/alberto_operating_sheet_8457.pdf", "ALBERTO GMBH & CO. KG — OPERATING SHEET", "SAP Production Specification & Bill of Materials", meta_13546, rows_13546)
    (d1 / "inputs/extracted_alberto_gemini.json").write_text(json.dumps({"header": meta_13546, "rows": rows_13546}, indent=2), encoding="utf-8")
    
    size_13546 = [
        ("L30", 100, 150, 200, 150, 100, 50, 0, "=SUM(C11:I11)"),
        ("L32", 150, 250, 450, 350, 300, 150, 50, "=SUM(C12:I12)"),
        ("L34", 50, 100, 200, 150, 150, 50, 0, "=SUM(C13:I13)"),
        ("TOTAL TAILLE", "=SUM(C11:C13)", "=SUM(D11:D13)", "=SUM(E11:E13)", "=SUM(F11:F13)", "=SUM(G11:G13)", "=SUM(H11:H13)", "=SUM(I11:I13)", "=SUM(J11:J13)")
    ]
    bom_excel_13546 = [
        ("03", "1281", "Organic Denim 11oz Candiani", 4350, "Mtr", 0.0, "FOURNITURE_CLIENT", "Alberto fournit le tissu en direct (Transit douane)."),
        ("10", "1528", "pocket lining ALOE Vert", 1050, "YD", 0.85, "STOCK_DEMCO", "Stock standard magasin central DEMCO."),
        ("20", "2101", "metallic zipper 14 cm", 3000, "PC", 0.40, "STOCK_DEMCO", "Finition Laiton Antique (FERM-MET-14-0247)."),
        ("40", "4004", "interlining 50mm Art. 400", 2700, "Mtr", 0.15, "STOCK_DEMCO", "Thermocollant standard DEMCO."),
        ("40", "4151", "waistband interlining 104 mm", 3120, "Mtr", 0.10, "STOCK_DEMCO", "Renfort boutonnière standard DEMCO."),
        ("50", "5108", "bias binding Aloe 27 mm", 810, "Mtr", 0.20, "ACHAT_FOURNISSEUR", "Rupture magasin (450m dispo) -> Alerte Commande Imen."),
        ("60", "6902", "size/composition Label PPt 4099", 3000, "PC", 0.0, "FOURNITURE_CLIENT", "Étiquette griffée Alberto."),
        ("60", "6905", "foil carelabel Alberto", 3000, "PC", 0.0, "FOURNITURE_CLIENT", "Étiquette d'entretien client."),
        ("60", "63006", "woven label recl. Oeko Tex 100", 3000, "PC", 0.0, "FOURNITURE_CLIENT", "Label écologique fourni par le client."),
        ("60", "6200", "Alberto Premium Shank Button", 3000, "PC", 0.0, "FOURNITURE_CLIENT", "Bouton griffé expédié d'Allemagne."),
        ("70", "7002", "yarn cord surpiqûre", 45, "Spool", 0.35, "STOCK_DEMCO", "Fil surpiqûre disponible en stock central."),
        ("70", "7001", "yarn kuma assemblage", 45, "Spool", 0.35, "ACHAT_FOURNISSEUR", "Rupture magasin (14 spools dispo) -> Alerte Commande Imen.")
    ]
    build_order_matrix_excel(d1 / "inputs/alberto_commercial_order_matrix.xlsx", "Alberto GmbH & Co. KG", "13546", "8457 - BILL", 3000, size_13546, bom_excel_13546)
    
    (d1 / "manifest.json").write_text(json.dumps({
        "dossier_id": "S272_PO13546",
        "client_id": "ALBERTO",
        "client_name": "Alberto GmbH & Co. KG",
        "season": "272",
        "po_number": "13546",
        "style_code": "8457",
        "style_fit": "BILL",
        "created_at": "18.11.2026",
        "status": "Actif"
    }, indent=2), encoding="utf-8")

    # =========================================================================
    # 2. ALBERTO S272_PO13800 (7210 - IAN) - Cas 2 Répétition Stricte 100%
    # =========================================================================
    d2 = base_dir / "S272_PO13800"
    (d2 / "inputs").mkdir(parents=True, exist_ok=True)
    (d2 / "outputs").mkdir(parents=True, exist_ok=True)
    meta_7210 = {
        "export_id": "ALB-272-5890", "season": "272", "shipment": "5890", "po": "13800",
        "article": "5120", "style": "7210 - IAN", "prod_site": "DEMCO Confection Moknine",
        "wash_site": "DEMCO Délavage", "date": "18.11.2026"
    }
    rows_7210 = [
        {"kl": "03", "gr": "02", "material": "1281", "description": "Organic Denim", "dim": 0, "colour": "0005", "operation": "Main body construction", "category_fr": "Tissu Principal", "contrib_demco": 0.0},
        {"kl": "10", "gr": "05", "material": "1528", "description": "pocket lining ALOE", "dim": 0, "colour": "0666", "operation": "pocket bag front pocket", "category_fr": "Doublure Poches", "contrib_demco": 0.85},
        {"kl": "40", "gr": "04", "material": "4004", "description": "interlining 50mm Art. 400", "dim": 50, "colour": "0008", "operation": "waistband; double fabric", "category_fr": "Thermocollant & Renfort", "contrib_demco": 0.15},
        {"kl": "40", "gr": "01", "material": "4151", "description": "waistband interlining 104 mm", "dim": 104, "colour": "0008", "operation": "reinforcement button", "category_fr": "Thermocollant & Renfort", "contrib_demco": 0.10},
        {"kl": "20", "gr": "01", "material": "2101", "description": "metallic zipper 12 cm", "dim": 12, "colour": "0247", "operation": "fly closure", "category_fr": "Fermeture à Glissière", "contrib_demco": 0.40},
        {"kl": "60", "gr": "09", "material": "6902", "description": "size/composition Label PPt 4099", "dim": 0, "colour": "0010", "operation": "above right pocket bag under waistband", "category_fr": "Étiquettes & Badges", "contrib_demco": 0.0},
        {"kl": "60", "gr": "09", "material": "6905", "description": "foil carelabel", "dim": 0, "colour": "0010", "operation": "attached to composition label", "category_fr": "Étiquettes & Badges", "contrib_demco": 0.0},
        {"kl": "70", "gr": "02", "material": "7002", "description": "yarn cord", "dim": 0, "colour": "0005", "operation": "decorative stitching front & back", "category_fr": "Fils à Coudre", "contrib_demco": 0.35}
    ]
    build_techpack_pdf(d2 / "inputs/alberto_operating_sheet_7210.pdf", "ALBERTO GMBH & CO. KG — OPERATING SHEET", "SAP Production Specification & Bill of Materials", meta_7210, rows_7210)
    (d2 / "inputs/alberto_sheet_7210.json").write_text(json.dumps({"header": meta_7210, "rows": rows_7210}, indent=2), encoding="utf-8")
    shutil.copy(d1 / "inputs/alberto_commercial_order_matrix.xlsx", d2 / "inputs/alberto_commercial_order_matrix.xlsx")
    (d2 / "manifest.json").write_text(json.dumps({
        "dossier_id": "S272_PO13800",
        "client_id": "ALBERTO",
        "client_name": "Alberto GmbH & Co. KG",
        "season": "272",
        "po_number": "13800",
        "style_code": "7210",
        "style_fit": "IAN",
        "created_at": "18.11.2026",
        "status": "Actif"
    }, indent=2), encoding="utf-8")

    # =========================================================================
    # 3. ALBERTO S273_PO14100 (9250 - CHINO RELAX) - Cas 1 Nouveau Modèle + Typo
    # =========================================================================
    d3 = base_dir / "S273_PO14100"
    (d3 / "inputs").mkdir(parents=True, exist_ok=True)
    (d3 / "outputs").mkdir(parents=True, exist_ok=True)
    meta_9250 = {
        "export_id": "ALB-273-5910", "season": "273", "shipment": "5910", "po": "14100",
        "article": "6015", "style": "9250 - CHINO RELAX", "prod_site": "DEMCO Confection Moknine",
        "wash_site": "DEMCO Teinture", "date": "18.11.2026"
    }
    rows_9250 = [
        {"kl": "03", "gr": "01", "material": "3010", "description": "Chino Twill Gabardine Stretch 97% CO 3% EA", "dim": 0, "colour": "0240", "operation": "Chino body assembly", "category_fr": "Tissu Principal", "contrib_demco": 0.0},
        {"kl": "10", "gr": "02", "material": "1610", "description": "Herringbone Pocketing Chevron White", "dim": 0, "colour": "0001", "operation": "Slanted slash side pockets", "category_fr": "Doublure Poches", "contrib_demco": 0.90},
        {"kl": "20", "gr": "03", "material": "2305", "description": "Nylon coil zipper 16 cm YKK", "dim": 16, "colour": "0240", "operation": "Fly zipper closure", "category_fr": "Fermeture à Glissière", "contrib_demco": 0.45},
        {"kl": "40", "gr": "02", "material": "4200-REV", "description": "Bundvliss soft 30m waisband (Fusible interlinng)", "dim": 30, "colour": "0001", "operation": "Waistband stabilizing tape", "category_fr": "Thermocollant & Renfort", "contrib_demco": 0.20},
        {"kl": "60", "gr": "04", "material": "6150", "description": "Natural Corozo Horn button 4-hole 24L", "dim": 24, "colour": "0008", "operation": "Front waistband closure & back welt pockets", "category_fr": "Accessoires & Boutons", "contrib_demco": 0.0},
        {"kl": "60", "gr": "09", "material": "6920", "description": "Woven Alberto Chino label crest", "dim": 0, "colour": "0010", "operation": "Inside back waistband center", "category_fr": "Étiquettes & Badges", "contrib_demco": 0.0},
        {"kl": "70", "gr": "01", "material": "7050", "description": "Fil Polyester T60 Gold surpiqûre ton sur ton", "dim": 0, "colour": "0240", "operation": "Clean chino seam stitching", "category_fr": "Fils à Coudre", "contrib_demco": 0.30}
    ]
    build_techpack_pdf(d3 / "inputs/alberto_operating_sheet_9250.pdf", "ALBERTO GMBH & CO. KG — OPERATING SHEET", "SAP Production Specification & Bill of Materials", meta_9250, rows_9250)
    (d3 / "inputs/alberto_sheet_9250.json").write_text(json.dumps({"header": meta_9250, "rows": rows_9250}, indent=2), encoding="utf-8")
    shutil.copy(d1 / "inputs/alberto_commercial_order_matrix.xlsx", d3 / "inputs/alberto_commercial_order_matrix.xlsx")
    (d3 / "manifest.json").write_text(json.dumps({
        "dossier_id": "S273_PO14100",
        "client_id": "ALBERTO",
        "client_name": "Alberto GmbH & Co. KG",
        "season": "273",
        "po_number": "14100",
        "style_code": "9250",
        "style_fit": "CHINO RELAX",
        "created_at": "18.11.2026",
        "status": "Actif"
    }, indent=2), encoding="utf-8")

    # =========================================================================
    # 4. ALBERTO S272_PO13690 (6100 - ROB SLIM) - Cas 4 Ambigu & Split 50%
    # =========================================================================
    d4 = base_dir / "S272_PO13690"
    (d4 / "inputs").mkdir(parents=True, exist_ok=True)
    (d4 / "outputs").mkdir(parents=True, exist_ok=True)
    meta_6100 = {
        "export_id": "ALB-272-5882", "season": "272", "shipment": "5882", "po": "13690",
        "article": "5840", "style": "6100 - ROB SLIM", "prod_site": "DEMCO Confection Moknine",
        "wash_site": "DEMCO Délavage", "date": "18.11.2026"
    }
    rows_6100 = [
        {"kl": "03", "gr": "02", "material": "1281", "description": "Organic Denim", "dim": 0, "colour": "0005", "operation": "Main body construction", "category_fr": "Tissu Principal", "contrib_demco": 0.0},
        {"kl": "10", "gr": "05", "material": "1528", "description": "pocket lining ALOE", "dim": 0, "colour": "0666", "operation": "pocket bag front pocket", "category_fr": "Doublure Poches", "contrib_demco": 0.85},
        {"kl": "20", "gr": "01", "material": "2101", "description": "metallic zipper 14 cm", "dim": 14, "colour": "0247", "operation": "fly closure", "category_fr": "Fermeture à Glissière", "contrib_demco": None}, # EMPTY!
        {"kl": "40", "gr": "04", "material": "4004", "description": "interlining 50mm Art. 400", "dim": 50, "colour": "0008", "operation": "waistband; double fabric", "category_fr": "Thermocollant & Renfort", "contrib_demco": 0.15},
        {"kl": "60", "gr": "02", "material": "6200", "description": "Alberto Premium Metal Button & Rivets Set", "dim": 28, "colour": "0247", "operation": "Waistband shank & 5 pocket corners", "category_fr": "Accessoires Métal", "contrib_demco": 0.50}, # 50% Split!
        {"kl": "70", "gr": "01", "material": "7001", "description": "yarn kuma", "dim": 0, "colour": "0005", "operation": "overlock and seam joining", "category_fr": "Fils à Coudre", "contrib_demco": 0.35}
    ]
    build_techpack_pdf(d4 / "inputs/alberto_operating_sheet_6100.pdf", "ALBERTO GMBH & CO. KG — OPERATING SHEET", "SAP Production Specification & Bill of Materials", meta_6100, rows_6100)
    (d4 / "inputs/alberto_sheet_6100.json").write_text(json.dumps({"header": meta_6100, "rows": rows_6100}, indent=2), encoding="utf-8")
    shutil.copy(d1 / "inputs/alberto_commercial_order_matrix.xlsx", d4 / "inputs/alberto_commercial_order_matrix.xlsx")
    (d4 / "manifest.json").write_text(json.dumps({
        "dossier_id": "S272_PO13690",
        "client_id": "ALBERTO",
        "client_name": "Alberto GmbH & Co. KG",
        "season": "272",
        "po_number": "13690",
        "style_code": "6100",
        "style_fit": "ROB SLIM",
        "created_at": "18.11.2026",
        "status": "Actif"
    }, indent=2), encoding="utf-8")

    # =========================================================================
    # 5. LEVI'S LEVIS_PO88210 (501 - ORIGINAL FIT) - Cas 5 Centric PLM Tech Pack
    # =========================================================================
    d5 = base_dir / "LEVIS_PO88210"
    (d5 / "inputs").mkdir(parents=True, exist_ok=True)
    (d5 / "outputs").mkdir(parents=True, exist_ok=True)
    meta_levis = {
        "export_id": "LS-CENTRIC-88210", "season": "FW26", "shipment": "DROP-01", "po": "88210",
        "article": "501-0115", "style": "501 - ORIGINAL FIT", "prod_site": "DEMCO Moknine Sewing 4",
        "wash_site": "DEMCO Eco-Wash Stonewash", "date": "19.11.2026"
    }
    rows_levis = [
        {"kl": "03", "gr": "01", "material": "5011", "description": "Cone Denim rigid selvedge Heavyweight 13.5oz", "dim": 0, "colour": "0001", "operation": "Main body 5-pocket construction", "category_fr": "Tissu Principal", "contrib_demco": 0.0},
        {"kl": "10", "gr": "02", "material": "1620", "description": "heavy drill ecru pocket bags (unbleached twill)", "dim": 0, "colour": "0100", "operation": "Front pocket bags & coin pocket backing", "category_fr": "Doublure Poches", "contrib_demco": 1.0},
        {"kl": "60", "gr": "03", "material": "6210", "description": "copper rivets 6-prong vintage rivet", "dim": 9, "colour": "0247", "operation": "Reinforce front pocket corners & coin pocket", "category_fr": "Accessoires Métal", "contrib_demco": 1.0},
        {"kl": "60", "gr": "01", "material": "6211", "description": "two-horse button 501 pewter jeans button 28L", "dim": 28, "colour": "0250", "operation": "Waistband shank button & fly button closure", "category_fr": "Accessoires Métal", "contrib_demco": 1.0},
        {"kl": "60", "gr": "09", "material": "6915", "description": "leather patch two horse genuine cattle leather", "dim": 0, "colour": "0010", "operation": "Back right waistband exterior patch", "category_fr": "Étiquettes & Badges", "contrib_demco": 0.0},
        {"kl": "60", "gr": "09", "material": "6916", "description": "woven red tab back pocket folded label", "dim": 0, "colour": "0300", "operation": "Right back pocket structural seam insertion", "category_fr": "Étiquettes & Badges", "contrib_demco": 0.0},
        {"kl": "70", "gr": "01", "material": "7080", "description": "arcuate gold thread pocket embroidery thread", "dim": 0, "colour": "1409", "operation": "Back pocket dual arcuate embroidery stitching", "category_fr": "Fils à Coudre", "contrib_demco": 1.0}
    ]
    build_techpack_pdf(d5 / "inputs/levis_centric_techpack_501.pdf", "LEVI STRAUSS & CO. — CENTRIC PLM TECH SPECIFICATION", "Global Sourcing Apparel Operating Document • Specification v3.2", meta_levis, rows_levis, brand_color="#B91C1C")
    (d5 / "inputs/extracted_levis_centric.json").write_text(json.dumps({"header": meta_levis, "rows": rows_levis}, indent=2), encoding="utf-8")
    
    size_levis = [
        ("L30", 200, 300, 500, 400, 300, 200, 100, "=SUM(C11:I11)"),
        ("L32", 300, 500, 900, 700, 500, 300, 100, "=SUM(C12:I12)"),
        ("L34", 100, 200, 400, 300, 200, 100, 0, "=SUM(C13:I13)"),
        ("TOTAL TAILLE", "=SUM(C11:C13)", "=SUM(D11:D13)", "=SUM(E11:E13)", "=SUM(F11:F13)", "=SUM(G11:G13)", "=SUM(H11:H13)", "=SUM(I11:I13)", "=SUM(J11:J13)")
    ]
    bom_excel_levis = [
        ("03", "5011", "Cone Denim rigid selvedge 13.5oz", 7250, "Mtr", 0.0, "FOURNITURE_CLIENT", "Levi Strauss expédie le tissu Cone Mills sous transit douane."),
        ("10", "1620", "heavy drill ecru pocket bags", 1750, "YD", 1.0, "STOCK_DEMCO", "Toile sergé écru prélevée sur stock magasin central DEMCO."),
        ("60", "6210", "copper rivets 6-prong", 30000, "PC", 1.0, "STOCK_DEMCO", "Rivets cuivre standard certifiés Levi's (ACC-RIVET-COP-LEVI)."),
        ("60", "6211", "two-horse button 501", 25000, "PC", 1.0, "STOCK_DEMCO", "Boutons tige étain 501 en stock central DEMCO."),
        ("60", "6915", "leather patch two horse", 5000, "PC", 0.0, "FOURNITURE_CLIENT", "Jacron cuir officiel expédié par le bureau Levi's Bruxelles."),
        ("60", "6916", "woven red tab back pocket", 5000, "PC", 0.0, "FOURNITURE_CLIENT", "Red Tab authentique fournie sous scellé client."),
        ("70", "7080", "arcuate gold thread", 75, "Spool", 1.0, "STOCK_DEMCO", "Fil broderie arcuate jaune or Levi's disponible en magasin.")
    ]
    build_order_matrix_excel(d5 / "inputs/levis_commercial_cutting_ticket.xlsx", "Levi Strauss & Co.", "88210", "501 ORIGINAL FIT", 5000, size_levis, bom_excel_levis)
    (d5 / "manifest.json").write_text(json.dumps({
        "dossier_id": "LEVIS_PO88210",
        "client_id": "LEVIS",
        "client_name": "Levi Strauss & Co.",
        "season": "FW26",
        "po_number": "88210",
        "style_code": "501-ORIGINAL",
        "style_fit": "501 STRAIGHT",
        "created_at": "19.11.2026",
        "status": "Actif"
    }, indent=2), encoding="utf-8")

    # =========================================================================
    # 6. INDITEX INDITEX_PO55401 (ZARA - SLIM RAW) - Cas 6 Fast Fashion Express
    # =========================================================================
    d6 = base_dir / "INDITEX_PO55401"
    (d6 / "inputs").mkdir(parents=True, exist_ok=True)
    (d6 / "outputs").mkdir(parents=True, exist_ok=True)
    meta_inditex = {
        "export_id": "ITX-ZARA-55401", "season": "2026-AUT", "shipment": "EXP-10D", "po": "55401",
        "article": "ZARA-9941", "style": "ZARA - SLIM RAW", "prod_site": "DEMCO Confection Moknine 2",
        "wash_site": "DEMCO Ozone Wash Express", "date": "19.11.2026"
    }
    rows_inditex = [
        {"kl": "03", "gr": "01", "material": "5022", "description": "Tejido vaquero elastico Fast dye stretch denim 10.5oz", "dim": 0, "colour": "0099", "operation": "Fast fashion slim jeans construction", "category_fr": "Tissu Principal", "contrib_demco": 0.0},
        {"kl": "10", "gr": "02", "material": "1630", "description": "forro bolsillo reciclado recycled poly cotton pocketing", "dim": 0, "colour": "0001", "operation": "Pocket bags construction", "category_fr": "Doublure Poches", "contrib_demco": 1.0},
        {"kl": "20", "gr": "01", "material": "2108", "description": "cremallera metalica 14cm metallic zipper gunmetal", "dim": 14, "colour": "0099", "operation": "Fly zip closure", "category_fr": "Fermeture à Glissière", "contrib_demco": 1.0},
        {"kl": "60", "gr": "02", "material": "6220", "description": "boton zamak negro matte black button 17mm", "dim": 17, "colour": "0099", "operation": "Waistband central button", "category_fr": "Accessoires Métal", "contrib_demco": 1.0},
        {"kl": "60", "gr": "03", "material": "6221", "description": "remache plano grabado flat black rivet 9mm", "dim": 9, "colour": "0099", "operation": "Corner pocket riveting", "category_fr": "Accessoires Métal", "contrib_demco": 1.0},
        {"kl": "60", "gr": "09", "material": "6930", "description": "etiqueta composicion trazable ZDHC care label QR code", "dim": 0, "colour": "0001", "operation": "Inner left side seam insertion", "category_fr": "Étiquettes & Badges", "contrib_demco": 0.0},
        {"kl": "70", "gr": "01", "material": "7040", "description": "hilo costura negro polyester thread black T40", "dim": 0, "colour": "0099", "operation": "High tension seam assembly", "category_fr": "Fils à Coudre", "contrib_demco": 1.0}
    ]
    build_techpack_pdf(d6 / "inputs/zara_production_sheet_55401.pdf", "INDITEX / ZARA MAN — FAST FASHION TECH SHEET", "B2B Production Matrix & Chemical Compliance Specification • Lead Time: 10 Days", meta_inditex, rows_inditex, brand_color="#0F172A")
    (d6 / "inputs/extracted_zara_matrix.json").write_text(json.dumps({"header": meta_inditex, "rows": rows_inditex}, indent=2), encoding="utf-8")
    
    size_inditex = [
        ("L30", 300, 500, 800, 600, 400, 300, 100, "=SUM(C11:I11)"),
        ("L32", 500, 800, 1400, 1100, 800, 500, 200, "=SUM(C12:I12)"),
        ("L34", 100, 200, 400, 300, 200, 100, 0, "=SUM(C13:I13)"),
        ("TOTAL TAILLE", "=SUM(C11:C13)", "=SUM(D11:D13)", "=SUM(E11:E13)", "=SUM(F11:F13)", "=SUM(G11:G13)", "=SUM(H11:H13)", "=SUM(I11:I13)", "=SUM(J11:J13)")
    ]
    bom_excel_inditex = [
        ("03", "5022", "Denim Super-Stretch 10.5oz Teinture Rapide", 11600, "Mtr", 0.0, "FOURNITURE_CLIENT", "Inditex livre le rouleau tissu direct Arteixo."),
        ("10", "1630", "Doublure Pochette 65/35 Recyclée", 2800, "YD", 1.0, "STOCK_DEMCO", "Stock standard écologique DEMCO."),
        ("20", "2108", "Fermeture Métal YKK 14cm Gunmetal", 8000, "PC", 1.0, "STOCK_DEMCO", "Stock central magasin DEMCO."),
        ("60", "6220", "Bouton Clou Zamak Noir Mat 17mm", 8000, "PC", 1.0, "STOCK_DEMCO", "Bouton standard certifié Inditex."),
        ("60", "6221", "Rivet Plat Gravé Noir Mat 9mm", 48000, "PC", 1.0, "STOCK_DEMCO", "Rivet 6 points par jean en stock."),
        ("60", "6930", "Étiquette QR Traçabilité ZDHC", 8000, "PC", 0.0, "FOURNITURE_CLIENT", "Étiquette fournie par Inditex avec QR Code unique."),
        ("70", "7040", "Fil Assemblage Noir T40", 120, "Spool", 1.0, "STOCK_DEMCO", "Fil polyester haute cadence en stock.")
    ]
    build_order_matrix_excel(d6 / "inputs/zara_order_matrix_55401.xlsx", "Inditex / Zara Man", "55401", "ZARA - SLIM RAW", 8000, size_inditex, bom_excel_inditex)
    (d6 / "manifest.json").write_text(json.dumps({
        "dossier_id": "INDITEX_PO55401",
        "client_id": "INDITEX",
        "client_name": "Inditex / Zara Man",
        "season": "2026-AUT",
        "po_number": "55401",
        "style_code": "ZARA-SLIM-RAW",
        "style_fit": "SLIM FIT",
        "created_at": "19.11.2026",
        "status": "Actif"
    }, indent=2), encoding="utf-8")

    print("\nSUCCESS: Generated all 6 realistic multi-client dossiers in data/dossiers/!")

if __name__ == "__main__":
    generate_all()
