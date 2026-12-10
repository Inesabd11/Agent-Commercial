"""
DE.M.CO - Local Mock Inventory Database (SQLite)
Simulates DEMCO's 30,000 SKU Central Warehouse Database.
Includes realistic French descriptions, SKUs, categories, and stock quantities
matching the multi-client taxonomy (Alberto GmbH, Levi Strauss & Co., Inditex/Zara)
and the multi-stage entity resolution cascade with active learning memory.
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime

def init_mock_db(db_path: str = "demco_inventory.db"):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Drop old tables if structure changed
    cursor.execute("DROP TABLE IF EXISTS DEMCO_INVENTORY")
    cursor.execute("DROP TABLE IF EXISTS DEMCO_STYLES_HISTORY")
    cursor.execute("DROP TABLE IF EXISTS DEMCO_CLIENTS")
    cursor.execute("DROP TABLE IF EXISTS DEMCO_LEARNED_MAPPINGS")
    
    # 1. Create Articles Table (Central Warehouse 30,000 SKU catalogue)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DEMCO_INVENTORY (
        SKU TEXT PRIMARY KEY,
        KL_CODE TEXT,
        CATEGORIE_FR TEXT,
        DESIGNATION_FR TEXT,
        SYNONYMS_EN_DE TEXT,
        DIMENSION REAL,
        COULEUR_CODE TEXT,
        UNITE TEXT,
        STOCK_DISPONIBLE REAL,
        PRIX_UNITAIRE_DT REAL
    )
    """)
    
    # 2. Create Styles History Table (Previous Season Archives for Case 2 & 3 diffing)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DEMCO_STYLES_HISTORY (
        STYLE_CODE TEXT PRIMARY KEY,
        CLIENT_ID TEXT,
        STYLE_NAME TEXT,
        HISTORIC_SEASON TEXT,
        HISTORIC_BOM_JSON TEXT
    )
    """)

    # 3. Create Multi-Client Profiles Table (Donneurs d'Ordres DEMCO)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DEMCO_CLIENTS (
        CLIENT_ID TEXT PRIMARY KEY,
        CLIENT_NAME TEXT,
        COUNTRY TEXT,
        FORMAT_TECHPACK TEXT,
        DEFAULT_LOSS_MARGIN REAL,
        LEAD_TIME_DAYS INTEGER,
        ACTIVE INTEGER DEFAULT 1
    )
    """)

    # 4. Create Active Learning & Learned Equivalence Memory Table (HITL Feedback Memory)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DEMCO_LEARNED_MAPPINGS (
        ID INTEGER PRIMARY KEY AUTOINCREMENT,
        CLIENT_ID TEXT,
        RAW_TERM TEXT,
        MAPPED_SKU TEXT,
        VALIDATED_BY TEXT,
        VALIDATION_TIMESTAMP TEXT,
        USE_COUNT INTEGER DEFAULT 1,
        NOTES TEXT,
        UNIQUE(CLIENT_ID, RAW_TERM)
    )
    """)

    # 5. Create Certified Enterprise Audit & Telemetry Log Table (ISO 9001 / Non-Repudiation Trail)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS DEMCO_AUDIT_LOGS (
        LOG_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        TIMESTAMP TEXT NOT NULL,
        EVENT_TYPE TEXT NOT NULL,
        CLIENT_ID TEXT NOT NULL,
        DOSSIER_PO TEXT,
        OPERATOR_NAME TEXT,
        DETAILS_JSON TEXT,
        SEVERITY TEXT DEFAULT 'INFO'
    )
    """)
    
    # Clear existing rows for fresh seed
    cursor.execute("DELETE FROM DEMCO_INVENTORY")
    cursor.execute("DELETE FROM DEMCO_STYLES_HISTORY")
    cursor.execute("DELETE FROM DEMCO_CLIENTS")
    cursor.execute("DELETE FROM DEMCO_LEARNED_MAPPINGS")
    cursor.execute("DELETE FROM DEMCO_AUDIT_LOGS")
    
    # ==========================================
    # SEED 1: CLIENTS PROFILES
    # ==========================================
    clients = [
        ("ALBERTO", "Alberto GmbH & Co. KG", "Allemagne (Mönchengladbach)", "SAP Operating Sheet (PDF) + Matrice WxL (Excel)", 0.03, 21, 1),
        ("LEVIS", "Levi Strauss & Co.", "USA / San Francisco & Bruxelles", "Centric PLM Tech Pack (PDF) + Cutting Ticket", 0.025, 30, 1),
        ("INDITEX", "Inditex / Zara Man", "Espagne (Arteixo)", "B2B Fast Fashion Production Sheet (PDF/XLS)", 0.015, 10, 1),
    ]
    cursor.executemany("""
    INSERT INTO DEMCO_CLIENTS (CLIENT_ID, CLIENT_NAME, COUNTRY, FORMAT_TECHPACK, DEFAULT_LOSS_MARGIN, LEAD_TIME_DAYS, ACTIVE)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, clients)

    # ==========================================
    # SEED 2: DEMCO CENTRAL WAREHOUSE INVENTORY
    # ==========================================
    mock_items = [
        # --- KL 03: Tissu Principal (Main Fabrics) ---
        ("TIS-DEN-ORG-1281", "03", "Tissu Principal", "Denim Biologique 98% CO / 2% EA 11oz", "Organic Denim, Baumwolle Stretch, 1281", 0, "0005", "Mtr", 8500.0, 14.50),
        ("TIS-DEN-STD-501", "03", "Tissu Principal", "Denim Standard 100% Coton 12.5oz", "Standard Rigid Denim, 501, Rigid Cotton Denim", 0, "0001", "Mtr", 12000.0, 11.20),
        ("TIS-CHI-GAB-01", "03", "Tissu Principal", "Toile Chino Gabardine Coton Stretch", "Chino Twill Gabardine Stretch 97% CO 3% EA, Chino Twill Pant Fabric, Baumwolltwill Chino", 0, "0240", "Mtr", 4200.0, 9.80),
        ("TIS-DEN-CONE-13OZ", "03", "Tissu Principal", "Denim Selvedge Cone Mills 13.5oz Rigide", "Cone Denim rigid selvedge, Heavyweight Indigo Selvedge, 5011", 0, "0001", "Mtr", 6400.0, 18.00),
        ("TIS-DEN-ZARA-STR", "03", "Tissu Principal", "Denim Super-Stretch 10.5oz Teinture Rapide", "Fast dye stretch denim, Tejido vaquero elastico, 5022", 0, "0099", "Mtr", 15000.0, 8.50),
        
        # --- KL 10: Doublures de Poches (Pocket Linings) ---
        ("DOUB-ALOE-1528", "10", "Doublure Poches", "Toile de pochette ALOE Coton/Polyester", "pocket lining ALOE, Taschenfutter, 1528", 0, "0666", "YD", 5200.0, 3.20),
        ("DOUB-HERR-58-WHT", "10", "Doublure Poches", "Doublure Chevron Herringbone 58\" Blanc", "Herringbone Pocketing Chevron White, Fischgrat Futter, 1610", 0, "0001", "YD", 14000.0, 2.90),
        ("DOUB-HERR-58-GRY", "10", "Doublure Poches", "Doublure Chevron Herringbone 58\" Gris", "Herringbone Pocketing Grey, 1611", 0, "0002", "YD", 8000.0, 2.90),
        ("DOUB-TWILL-UNBL-LEVI", "10", "Doublure Poches", "Toile de Poche Sergé Écru Non Blanchi 100% CO", "unbleached twill pocketing, Heavyweight cotton drill, 1620", 0, "0100", "YD", 9500.0, 3.10),
        ("DOUB-POLY-COT-IND", "10", "Doublure Poches", "Doublure Pochette 65/35 Recyclée Inditex", "recycled poly cotton pocketing, forro bolsillo reciclado, 1630", 0, "0001", "YD", 18000.0, 2.40),

        # --- KL 20: Fermetures à Glissière (Metallic & Nylon Zippers) ---
        ("FERM-MET-12-0247", "20", "Fermeture à Glissière", "Fermeture Métal YKK 12cm Laiton Antique", "metallic zipper 12 cm, Reißverschluss 12cm, 2101", 12, "0247", "PC", 4500.0, 1.10),
        ("FERM-MET-14-0247", "20", "Fermeture à Glissière", "Fermeture Métal YKK 14cm Laiton Antique", "metallic zipper 14 cm, Reißverschluss 14cm, 2101", 14, "0247", "PC", 6800.0, 1.15),
        ("FERM-MET-16-0247", "20", "Fermeture à Glissière", "Fermeture Métal YKK 16cm Laiton Antique", "metallic zipper 16 cm, Reißverschluss 16cm, 2101", 16, "0247", "PC", 3200.0, 1.25),
        ("FERM-MET-14-NKL", "20", "Fermeture à Glissière", "Fermeture Métal YKK 14cm Nickel Argent", "metallic zipper 14 cm silver nickel, 2101", 14, "0001", "PC", 5000.0, 1.15),
        ("FERM-NYL-16-0240", "20", "Fermeture à Glissière", "Fermeture Spirale Nylon YKK 16cm Beige Chino", "Nylon coil zipper 16 cm YKK, Spiralreißverschluss 16cm, 2305", 16, "0240", "PC", 2200.0, 0.95),
        ("FERM-MET-14-GUN", "20", "Fermeture à Glissière", "Fermeture Métal YKK 14cm Gunmetal Foncé", "metallic zipper gunmetal 14cm, cremallera metalica 14cm, 2108", 14, "0099", "PC", 7200.0, 1.20),

        # --- KL 40: Thermocollants & Renforts (Interlining) ---
        ("THERM-50MM-400", "40", "Thermocollant & Renfort", "Thermocollant Ceinture 50mm Art 400", "interlining 50mm Art. 400, Bundvlies, 4004", 50, "0008", "Mtr", 11500.0, 0.45),
        ("THERM-104MM-4151", "40", "Thermocollant & Renfort", "Renfort Bouton Thermocollant 104mm", "waistband interlining 104 mm, Knopflochverstärkung, 4151", 104, "0008", "Mtr", 9000.0, 0.60),
        ("THERM-30MM-STD", "40", "Thermocollant & Renfort", "Bande Renfort Sous-Pont 30mm", "Fusible interlining soft 30mm waistband, Bundverstärkung 30mm, Bundvlies soft 30m, 4200", 30, "0008", "Mtr", 4500.0, 0.35),
        ("THERM-STRETCH-35", "40", "Thermocollant & Renfort", "Thermocollant Bi-Stretch Maille 35mm", "Bi-stretch interlining 35mm, Entretela elastica 35mm, 4300", 35, "0008", "Mtr", 6200.0, 0.40),

        # --- KL 50: Biais & Bordage (Bias Binding) ---
        ("BIAIS-ALOE-27MM", "50", "Biais & Bordage", "Biais Bordage ALOE 27mm Fente Braguette", "bias binding Aloe 27 mm, Schrägband, 5108", 27, "0666", "Mtr", 450.0, 0.28), # Stock Bas!
        ("BIAIS-BLC-25MM", "50", "Biais & Bordage", "Biais Coton Blanc Standard 25mm", "White bias binding standard, 5100", 25, "0001", "Mtr", 3500.0, 0.22),
        ("BIAIS-CHINO-22MM", "50", "Biais & Bordage", "Biais Twill Coton Fin 22mm Intérieur", "Clean finish twill binding 22mm, 5122", 22, "0240", "Mtr", 5100.0, 0.25),

        # --- KL 60: Étiquettes, Badges & Accessoires Métal ---
        ("CLIENT-ALB-6902", "60", "Étiquettes & Badges", "Étiquette Taille & Composition PPt 4099", "size/composition Label PPt 4099, 6902", 0, "0010", "PC", 0.0, 0.0), # Fourniture Client!
        ("CLIENT-ALB-6905", "60", "Étiquettes & Badges", "Étiquette Foil Carelabel d'Entretien", "foil carelabel Alberto, Pflegeetikett, 6905", 0, "0010", "PC", 0.0, 0.0), # Fourniture Client!
        ("CLIENT-ALB-63006", "60", "Étiquettes & Badges", "Étiquette Tissée Boucle Oeko-Tex 100", "woven label recl. Oeko Tex 100, 63006", 0, "0001", "PC", 0.0, 0.0), # Fourniture Client!
        ("CLIENT-ALB-6920", "60", "Étiquettes & Badges", "Étiquette Tissée Alberto Chino Crest", "Woven Alberto Chino label crest, Alberto Chino Weblabel, 6920", 0, "0010", "PC", 0.0, 0.0), # Fourniture Client!
        ("ACC-BTN-COROZO-24L", "60", "Accessoires & Boutons", "Bouton Naturel Corozo Corne 4 Trous 24L", "Natural Corozo Horn button 4-hole 24L, Steinnussknopf, 6150", 24, "0008", "PC", 5000.0, 0.40),
        ("ACC-BTN-RIV-SET", "60", "Accessoires Métal", "Ensemble Bouton Queue & Rivets Alberto", "Alberto Premium Metal Button & Rivets Set, Jeansknopf und Nieten Set, 6200", 28, "0247", "PC", 3000.0, 0.65),
        ("ETIQ-EAN-GEN", "60", "Étiquettes & Badges", "Cavalier Carton Code-Barres Vierge DEMCO", "Generic blank barcode hangtag, 6001", 0, "0001", "PC", 25000.0, 0.05),
        
        # Levi's specific trims
        ("ACC-RIVET-COP-LEVI", "60", "Accessoires Métal", "Rivets Cuivre Vintage 6-Prong Levi's", "copper rivets, 6-prong vintage rivet, remaches cobre, 6210", 9, "0247", "PC", 35000.0, 0.12),
        ("ACC-BTN-LEVI-501", "60", "Accessoires Métal", "Bouton Tige 501 Étain Vieilli 28L", "two-horse button, shank button 501, pewter jeans button, 6211", 28, "0250", "PC", 8500.0, 0.48),
        ("CLIENT-LEVI-JACRON", "60", "Étiquettes & Badges", "Jacron Cuir Two-Horse Levi Strauss 501", "leather patch two horse, jacron cuir véritable, 6915", 0, "0010", "PC", 0.0, 0.0), # Fourniture Client!
        ("CLIENT-LEVI-REDTAB", "60", "Étiquettes & Badges", "Red Tab Tissée Poche Arrière Levi's", "woven red tab back pocket, 6916", 0, "0300", "PC", 0.0, 0.0), # Fourniture Client!
        
        # Inditex/Zara specific trims
        ("ACC-BTN-ZARA-17MM", "60", "Accessoires Métal", "Bouton Clou Zamak Noir Mat 17mm Zara", "matte black button 17mm, boton zamak negro, 6220", 17, "0099", "PC", 12000.0, 0.35),
        ("ACC-RIV-ZARA-FLAT", "60", "Accessoires Métal", "Rivet Plat Gravé Noir Mat Zara 9mm", "flat black rivet 9mm, remache plano grabado, 6221", 9, "0099", "PC", 22000.0, 0.08),
        ("CLIENT-IND-ZDHC-QR", "60", "Étiquettes & Badges", "Étiquette QR-Code Traçabilité ZDHC Zara", "ZDHC care label QR code, etiqueta composicion trazable, 6930", 0, "0001", "PC", 0.0, 0.0), # Fourniture Client!

        # --- KL 70: Fils à Coudre (Threads & Yarns) ---
        ("FIL-CORD-7002", "70", "Fils à Coudre", "Fil Épais Cordonnet Surpiqûre CORD Col 0005", "yarn cord, Nähgarn CORD, Zierstichgarn, 7002", 0, "0005", "Spool", 95.0, 4.80),
        ("FIL-KUMA-7001", "70", "Fils à Coudre", "Fil Assemblage Confection KUMA Col 0005", "yarn kuma, Nähgarn KUMA, Schließnahtgarn, 7001", 0, "0005", "Spool", 14.0, 3.50), # Rupture Stock!
        ("FIL-PES-T60-GLD", "70", "Fils à Coudre", "Fil Polyester T60 Gold Surpiqûre Standard", "Fil Polyester T60 Gold surpiqûre ton sur ton, Sewing thread T60 Gold, Nähgarn T60, 7050", 0, "1409", "Spool", 420.0, 3.20),
        ("FIL-ARCUATE-GLD", "70", "Fils à Coudre", "Fil Surpiqûre Arcuate Gold Levi's T80", "arcuate gold thread, Levi's double arcuate stitching, 7080", 0, "1409", "Spool", 280.0, 5.10),
        ("FIL-PES-T40-BLK", "70", "Fils à Coudre", "Fil Assemblage Haute Résistance Noir T40", "polyester thread black T40, hilo costura negro, 7040", 0, "0099", "Spool", 850.0, 3.20)
    ]
    
    cursor.executemany("""
    INSERT INTO DEMCO_INVENTORY (
        SKU, KL_CODE, CATEGORIE_FR, DESIGNATION_FR, SYNONYMS_EN_DE, DIMENSION, COULEUR_CODE, UNITE, STOCK_DISPONIBLE, PRIX_UNITAIRE_DT
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, mock_items)
    
    # ==========================================
    # SEED 3: HISTORIC STYLES ARCHIVES
    # ==========================================
    # Alberto 8457 (BILL) - Previous season
    historic_bom_8457 = [
        {"kl": "03", "material": "1281", "description": "Organic Denim", "dim": 0, "colour": "0005"},
        {"kl": "10", "material": "1528", "description": "pocket lining ALOE", "dim": 0, "colour": "0666"},
        {"kl": "20", "material": "2101", "description": "metallic zipper 12 cm", "dim": 12, "colour": "0247"},
        {"kl": "40", "material": "4004", "description": "interlining 50mm Art. 400", "dim": 50, "colour": "0008"},
        {"kl": "70", "material": "7050", "description": "Fil T60 Standard Surpiqûre", "dim": 0, "colour": "0005"}
    ]
    
    # Alberto 7210 (IAN) - Strict repeat
    historic_bom_7210 = [
        {"kl": "03", "material": "1281", "description": "Organic Denim", "dim": 0, "colour": "0005"},
        {"kl": "10", "material": "1528", "description": "pocket lining ALOE", "dim": 0, "colour": "0666"},
        {"kl": "20", "material": "2101", "description": "metallic zipper 12 cm", "dim": 12, "colour": "0247"},
        {"kl": "40", "material": "4004", "description": "interlining 50mm Art. 400", "dim": 50, "colour": "0008"},
        {"kl": "40", "material": "4151", "description": "waistband interlining 104 mm", "dim": 104, "colour": "0008"},
        {"kl": "60", "material": "6902", "description": "size/composition Label PPt 4099", "dim": 0, "colour": "0010"},
        {"kl": "60", "material": "6905", "description": "foil carelabel", "dim": 0, "colour": "0010"},
        {"kl": "70", "material": "7002", "description": "yarn cord", "dim": 0, "colour": "0005"}
    ]

    # Levi's 501 Original Fit Historic BOM
    historic_bom_levis_501 = [
        {"kl": "03", "material": "5011", "description": "Cone Denim rigid selvedge", "dim": 0, "colour": "0001"},
        {"kl": "10", "material": "1620", "description": "unbleached twill pocketing", "dim": 0, "colour": "0100"},
        {"kl": "60", "material": "6210", "description": "copper rivets vintage", "dim": 9, "colour": "0247"},
        {"kl": "60", "material": "6211", "description": "two-horse button 501", "dim": 28, "colour": "0250"},
        {"kl": "60", "material": "6915", "description": "leather patch two horse", "dim": 0, "colour": "0010"},
        {"kl": "70", "material": "7080", "description": "arcuate gold thread", "dim": 0, "colour": "1409"}
    ]
    
    cursor.execute("""
    INSERT INTO DEMCO_STYLES_HISTORY (STYLE_CODE, CLIENT_ID, STYLE_NAME, HISTORIC_SEASON, HISTORIC_BOM_JSON)
    VALUES (?, ?, ?, ?, ?)
    """, ("8457", "ALBERTO", "BILL", "271", json.dumps(historic_bom_8457)))
    
    cursor.execute("""
    INSERT INTO DEMCO_STYLES_HISTORY (STYLE_CODE, CLIENT_ID, STYLE_NAME, HISTORIC_SEASON, HISTORIC_BOM_JSON)
    VALUES (?, ?, ?, ?, ?)
    """, ("7210", "ALBERTO", "IAN", "271", json.dumps(historic_bom_7210)))

    cursor.execute("""
    INSERT INTO DEMCO_STYLES_HISTORY (STYLE_CODE, CLIENT_ID, STYLE_NAME, HISTORIC_SEASON, HISTORIC_BOM_JSON)
    VALUES (?, ?, ?, ?, ?)
    """, ("501-ORIGINAL", "LEVIS", "501 ORIGINAL FIT", "SS26", json.dumps(historic_bom_levis_501)))

    # ==========================================
    # SEED 4: ACTIVE LEARNING & HITL FEEDBACK MEMORY
    # ==========================================
    learned_seeds = [
        ("ALBERTO", "bundvliss soft 30m waisband", "THERM-30MM-STD", "Gestionnaire Commercial", "2026-11-15 14:22:00", 4, "Faute de frappe récurrente dans les PDF Alberto (Bundvlies -> Bundvliss)."),
        ("ALBERTO", "fusible interlinng 30mm", "THERM-30MM-STD", "Gestionnaire Commercial", "2026-11-16 09:10:00", 2, "Typo 'interlinng' corrigée et confirmée."),
        ("LEVIS", "heavy drill ecru pocket bags", "DOUB-TWILL-UNBL-LEVI", "Karim (Chef Produit Denim)", "2026-11-10 11:30:00", 6, "Terminologie spécifique Centric PLM Levi's mappée vers sergé écru."),
        ("INDITEX", "remache zamak negro mate", "ACC-RIV-ZARA-FLAT", "Sonia (Coord. Fast Fashion)", "2026-11-12 16:45:00", 3, "Terme espagnol Zara mappé vers rivet plat noir.")
    ]
    cursor.executemany("""
    INSERT INTO DEMCO_LEARNED_MAPPINGS (CLIENT_ID, RAW_TERM, MAPPED_SKU, VALIDATED_BY, VALIDATION_TIMESTAMP, USE_COUNT, NOTES)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, learned_seeds)

    # ==========================================
    # SEED 5: CERTIFIED ENTERPRISE AUDIT TRAIL
    # ==========================================
    audit_seeds = [
        ("2026-11-18 09:14:22", "VLM_EXTRACTION", "ALBERTO", "13546", "Système Vision (Gemini 3.8 Flash)", json.dumps({"status": "SUCCESS", "rows": 12, "duration_s": 3.8, "model": "gemini-3.8-flash-lite"}), "INFO"),
        ("2026-11-18 09:15:05", "HITL_OVERRIDE", "ALBERTO", "13546", "Opératrice Pôle Commercial", json.dumps({"field": "zipper", "suggested_sku": "FERM-MET-14-0247", "chosen_sku": "FERM-MET-14-0247", "reason": "Confirmation YKK Antique Brass 14cm"}), "INFO"),
        ("2026-11-18 09:15:40", "MEMORY_LEARNED", "ALBERTO", "13546", "Opératrice Pôle Commercial", json.dumps({"raw_term": "bundvliss soft 30m waisband", "mapped_sku": "THERM-30MM-STD", "notes": "Correction typo récurrente SAP"}), "INFO"),
        ("2026-11-18 09:16:10", "ERP_EXPORT", "ALBERTO", "13546", "Opératrice Pôle Commercial", json.dumps({"target": "WIN_DEMCO_CSV", "rows_exported": 12, "order_qty": 1200, "certified": True}), "INFO"),
        ("2026-11-19 14:32:15", "SYSTEM_FAILOVER", "ALBERTO", "13546", "Agent Superviseur", json.dumps({"trigger": "HTTP_503_UNAVAILABLE", "primary_model": "gemini-3.8-flash-lite", "fallback_model": "qwen/qwen2.5-vl-72b-instruct", "status": "FAILOVER_SUCCESS"}), "WARNING"),
        ("2026-11-19 14:32:20", "VLM_EXTRACTION", "ALBERTO", "13546", "Système Vision (Qwen 2.5 VL Failover)", json.dumps({"status": "SUCCESS", "rows": 12, "duration_s": 4.1, "model": "qwen/qwen2.5-vl-72b-instruct"}), "INFO")
    ]
    cursor.executemany("""
    INSERT INTO DEMCO_AUDIT_LOGS (TIMESTAMP, EVENT_TYPE, CLIENT_ID, DOSSIER_PO, OPERATOR_NAME, DETAILS_JSON, SEVERITY)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, audit_seeds)
    
    conn.commit()
    conn.close()
    print(f"Successfully initialized DEMCO Multi-Client Database at {db_path} with {len(mock_items)} SKUs, {len(clients)} clients, {len(learned_seeds)} learned rules, and {len(audit_seeds)} audit logs!")

if __name__ == "__main__":
    init_mock_db()
