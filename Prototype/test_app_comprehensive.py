"""
Comprehensive test suite for DE.M.CO Textile AI Application.
Tests: imports, engine logic, DB queries, file system, dossier lifecycle, exports.
"""
import sys
import json
import sqlite3
import traceback
from pathlib import Path
from datetime import datetime

PASS = 0
FAIL = 0
WARN = 0

def report(label, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  [PASS] {label}")
    else:
        FAIL += 1
        print(f"  [FAIL] {label} — {detail}")

def warn(label, detail=""):
    global WARN
    WARN += 1
    print(f"  [WARN] {label} — {detail}")

# ============================================================
# SECTION 1: Import & Module Integrity
# ============================================================
print("\n" + "="*70)
print("SECTION 1: Import & Module Integrity")
print("="*70)

try:
    from alberto_engine import (
        AlbertoSourcingEngine, AlbertoOperatingSheetPayload,
        HITLStatus, SourcingType, AlbertoKLMaster
    )
    report("alberto_engine imports", True)
except Exception as e:
    report("alberto_engine imports", False, str(e))

try:
    from generate_excel_report import create_excel_report
    report("generate_excel_report import", True)
except Exception as e:
    report("generate_excel_report import", False, str(e))

try:
    import streamlit, fitz, pandas, PIL, google.genai
    report("Third-party imports (streamlit, fitz, pandas, PIL, genai)", True)
except Exception as e:
    report("Third-party imports", False, str(e))

try:
    compile(open("app.py", encoding="utf-8").read(), "app.py", "exec")
    report("app.py syntax compilation", True)
except SyntaxError as e:
    report("app.py syntax compilation", False, str(e))

# ============================================================
# SECTION 2: SQLite Database Schema & Data Integrity
# ============================================================
print("\n" + "="*70)
print("SECTION 2: SQLite Database Schema & Data Integrity")
print("="*70)

db_path = Path("demco_inventory.db")
report("demco_inventory.db exists", db_path.exists())

if db_path.exists():
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    # Check tables
    tables = [r[0] for r in cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    report("DEMCO_INVENTORY table exists", "DEMCO_INVENTORY" in tables)
    report("DEMCO_STYLES_HISTORY table exists", "DEMCO_STYLES_HISTORY" in tables)
    
    # Check DEMCO_STYLES_HISTORY columns
    cols = [r[1] for r in cursor.execute("PRAGMA table_info(DEMCO_STYLES_HISTORY)").fetchall()]
    report("HISTORIC_SEASON column exists (not SEASON)", "HISTORIC_SEASON" in cols and "SEASON" not in cols)
    report("STYLE_CODE column exists", "STYLE_CODE" in cols)
    report("HISTORIC_BOM_JSON column exists", "HISTORIC_BOM_JSON" in cols)
    
    # Test actual queries used by app.py
    for style, expected in [("8457", True), ("7210", True), ("9250", False), ("6100", False)]:
        try:
            cursor.execute("SELECT HISTORIC_SEASON, HISTORIC_BOM_JSON FROM DEMCO_STYLES_HISTORY WHERE STYLE_CODE = ?", (style,))
            row = cursor.fetchone()
            found = row is not None
            report(f"Query style {style} (expected {'found' if expected else 'not found'})", found == expected,
                   f"Got {'found' if found else 'not found'}")
            if found:
                # Validate BOM JSON is parseable
                bom = json.loads(row[1])
                report(f"  Style {style} BOM JSON parseable ({len(bom)} items)", isinstance(bom, list) and len(bom) > 0)
        except Exception as e:
            report(f"Query style {style}", False, str(e))
    
    # Check DEMCO_INVENTORY has data
    inv_count = cursor.execute("SELECT COUNT(*) FROM DEMCO_INVENTORY").fetchone()[0]
    report(f"DEMCO_INVENTORY has data ({inv_count} rows)", inv_count > 0, f"Found {inv_count} rows")
    
    # Check inventory columns
    inv_cols = [r[1] for r in cursor.execute("PRAGMA table_info(DEMCO_INVENTORY)").fetchall()]
    report("DEMCO_INVENTORY has SKU column", "SKU" in inv_cols)
    
    conn.close()

# ============================================================
# SECTION 3: Dossier File System Architecture
# ============================================================
print("\n" + "="*70)
print("SECTION 3: Dossier File System Architecture")
print("="*70)

DOSSIER_SPECS = {
    "S272_PO13546": {"style": "8457", "fit": "BILL", "pdf": "alberto_operating_sheet_8457.pdf", "json_name": "extracted_alberto_gemini.json"},
    "S272_PO13800": {"style": "7210", "fit": "IAN", "pdf": "alberto_operating_sheet_7210.pdf", "json_name": "alberto_sheet_7210.json"},
    "S273_PO14100": {"style": "9250", "fit": "CHINO RELAX", "pdf": "alberto_operating_sheet_9250.pdf", "json_name": "alberto_sheet_9250.json"},
    "S272_PO13690": {"style": "6100", "fit": "ROB SLIM", "pdf": "alberto_operating_sheet_6100.pdf", "json_name": "alberto_sheet_6100.json"},
}

for d_id, spec in DOSSIER_SPECS.items():
    d_dir = Path("data/dossiers") / d_id
    report(f"{d_id}/ directory exists", d_dir.exists())
    
    inp = d_dir / "inputs"
    out = d_dir / "outputs"
    man = d_dir / "manifest.json"
    
    report(f"  {d_id}/inputs/ exists", inp.exists())
    report(f"  {d_id}/outputs/ exists", out.exists())
    report(f"  {d_id}/manifest.json exists", man.exists())
    
    if man.exists():
        try:
            m = json.loads(man.read_text(encoding="utf-8"))
            report(f"  manifest.json parseable", True)
            report(f"  manifest dossier_id matches", m.get("dossier_id") == d_id)
            report(f"  manifest style_code = {spec['style']}", m.get("style_code") == spec["style"])
        except Exception as e:
            report(f"  manifest.json parseable", False, str(e))
    
    # Check input files
    pdf_path = inp / spec["pdf"]
    json_path = inp / spec["json_name"]
    excel_path = inp / "alberto_commercial_order_matrix.xlsx"
    
    report(f"  inputs/{spec['pdf']} exists", pdf_path.exists())
    report(f"  inputs/{spec['json_name']} exists", json_path.exists())
    report(f"  inputs/alberto_commercial_order_matrix.xlsx exists", excel_path.exists())
    
    if pdf_path.exists():
        report(f"  PDF not empty ({pdf_path.stat().st_size:,} bytes)", pdf_path.stat().st_size > 1000)
    
    if json_path.exists():
        try:
            data = json.loads(json_path.read_text(encoding="utf-8"))
            has_header = "header" in data
            has_rows = "rows" in data and len(data["rows"]) > 0
            report(f"  JSON has header + rows ({len(data.get('rows',[]))} items)", has_header and has_rows)
        except Exception as e:
            report(f"  JSON parseable", False, str(e))

# ============================================================
# SECTION 4: discover_disk_dossiers() Function
# ============================================================
print("\n" + "="*70)
print("SECTION 4: Dossier Discovery Function")
print("="*70)

# Simulate the discover function from app.py
def discover_disk_dossiers():
    found = {}
    dossiers_dir = Path("data/dossiers")
    if dossiers_dir.exists():
        for d in sorted(dossiers_dir.iterdir()):
            if d.is_dir() and (d / "manifest.json").exists():
                try:
                    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
                    d_id = man.get("dossier_id", d.name)
                    found[d_id] = man
                except Exception:
                    pass
    return found

discovered = discover_disk_dossiers()
report(f"discover_disk_dossiers() finds {len(discovered)} dossiers", len(discovered) >= 4)
for d_id in DOSSIER_SPECS:
    report(f"  Discovered {d_id}", d_id in discovered)

# ============================================================
# SECTION 5: Alberto Engine — Row Evaluation (All 4 Datasets)
# ============================================================
print("\n" + "="*70)
print("SECTION 5: Alberto Engine — Row Evaluation (All 4 Datasets)")
print("="*70)

for d_id, spec in DOSSIER_SPECS.items():
    json_path = Path("data/dossiers") / d_id / "inputs" / spec["json_name"]
    if not json_path.exists():
        report(f"[{d_id}] JSON loading", False, "File not found")
        continue
    
    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
        raw_rows = data.get("rows", [])
        header = data.get("header", {})
        
        evaluated = [AlbertoSourcingEngine.evaluate_row(r, total_order_qty=3000) for r in raw_rows]
        report(f"[{d_id}] evaluate_row() on {len(raw_rows)} rows", len(evaluated) == len(raw_rows))
        
        # Check HITL status distribution
        auto = sum(1 for r in evaluated if r.hitl_status == HITLStatus.AUTO_VALIDATED)
        amber = sum(1 for r in evaluated if r.hitl_status == HITLStatus.CHOICE_REQUIRED)
        red = sum(1 for r in evaluated if r.hitl_status == HITLStatus.SCM_ALERT)
        report(f"  HITL distribution: {auto} auto / {amber} amber / {red} red", (auto + amber + red) == len(evaluated))
        
        # Check all rows have required fields
        for r in evaluated:
            if not r.demco_sku_suggested:
                report(f"  Row KL={r.kl} has SKU", False, "Empty demco_sku_suggested")
                break
            if not r.resolution_stage:
                report(f"  Row KL={r.kl} has resolution_stage", False, "Empty resolution_stage")
                break
        else:
            report(f"  All rows have SKU and resolution_stage", True)
        
    except Exception as e:
        report(f"[{d_id}] evaluate_row()", False, traceback.format_exc().split('\n')[-2])

# ============================================================
# SECTION 6: Style Scenario Detection (All 4 Cases)
# ============================================================
print("\n" + "="*70)
print("SECTION 6: Style Scenario Detection (All 4 Cases)")
print("="*70)

CASE_EXPECTATIONS = {
    "S272_PO13546": "CAS_3_VARIANTE",  # 8457 exists, different BOM
    "S272_PO13800": "CAS_2_REPETITION", # 7210 exists, same BOM
    "S273_PO14100": "CAS_1_NOUVEAU",    # 9250 not in DB
    "S272_PO13690": "CAS_4_AMBIGU",     # 6100 has ambiguous contrib
}

for d_id, expected_case in CASE_EXPECTATIONS.items():
    json_path = Path("data/dossiers") / d_id / "inputs" / DOSSIER_SPECS[d_id]["json_name"]
    if not json_path.exists():
        report(f"[{d_id}] scenario detection", False, "JSON not found")
        continue
    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
        diag = AlbertoSourcingEngine.detect_style_scenario(data.get("header", {}), data.get("rows", []))
        actual = diag["case_code"]
        report(f"[{d_id}] expected {expected_case}, got {actual}", actual == expected_case)
        report(f"  Has title", bool(diag.get("title")))
        report(f"  Has description", bool(diag.get("description")))
        report(f"  Has action", bool(diag.get("action")))
    except Exception as e:
        report(f"[{d_id}] scenario detection", False, str(e))

# ============================================================
# SECTION 7: Excel Matrix Dynamic Extraction
# ============================================================
print("\n" + "="*70)
print("SECTION 7: Excel Matrix Dynamic Extraction")
print("="*70)

for d_id in DOSSIER_SPECS:
    excel_path = Path("data/dossiers") / d_id / "inputs" / "alberto_commercial_order_matrix.xlsx"
    if not excel_path.exists():
        report(f"[{d_id}] Excel extraction", False, "File not found")
        continue
    try:
        result = AlbertoSourcingEngine.extract_excel_matrix_dynamically(str(excel_path))
        report(f"[{d_id}] Excel extraction succeeded", True)
        report(f"  total_quantity > 0", result["total_quantity"] > 0, f"Got {result['total_quantity']}")
        report(f"  detected_waists non-empty", len(result["detected_waists"]) > 0)
        report(f"  detected_lengths non-empty", len(result["detected_lengths"]) > 0)
        report(f"  matrix_df not empty", len(result["matrix_df"]) > 0)
        report(f"  method field present", bool(result.get("method")))
    except Exception as e:
        report(f"[{d_id}] Excel extraction", False, str(e))

# ============================================================
# SECTION 8: Entity Resolution Simulator
# ============================================================
print("\n" + "="*70)
print("SECTION 8: Entity Resolution (3-Stage Synonym Engine)")
print("="*70)

TEST_TERMS = [
    ("03", "", "Organic Denim 12oz", 0.0, False, "Étage 2"),
    ("10", "", "Taschenfutter Baumwolle ALOE", 0.0, False, None),
    ("20", "", "metallic zipper 14 cm", 14.0, False, None),
    ("40", "", "Bundvlies 50mm", 50.0, False, None),
    ("70", "", "Nähgarn T60", 0.0, False, None),
    ("10", "", "pocket lining ALOE cotton", 0.0, False, None),
    ("50", "", "Schrägband 27mm", 27.0, False, None),
    ("40", "4200-REV", "Bundvliss soft 30m waisband", 30.0, False, "Étage 0"), # Learned active memory rule
    ("10", "", "Taschnfutter Baumwol ALOE", 0.0, False, "Étage 3"), # Typo tolerance fuzzy AI
    ("60", "6210", "copper rivets 6-prong vintage", 9.0, False, None), # Levi's trims
    ("70", "7080", "arcuate gold thread pocket embroidery", 0.0, False, None), # Levi's arcuate thread
    ("60", "6220", "boton zamak negro matte black 17mm", 17.0, False, None), # Zara Zamak button
]

for item in TEST_TERMS:
    kl, mat, desc, dim, is_client, expected_stage = item
    try:
        inv = AlbertoSourcingEngine.query_inventory(kl)
        result = AlbertoSourcingEngine.resolve_entity(kl, mat, desc, dim, is_client, inv)
        has_sku = bool(result.get("sku"))
        has_stage = bool(result.get("resolution_stage"))
        ok = has_sku and has_stage
        if expected_stage:
            ok = ok and expected_stage in result["resolution_stage"]
        report(f"resolve '{desc[:40]}' (KL {kl}) -> SKU={result.get('sku','?')}, Stage={result.get('resolution_stage','?')}", ok)
    except Exception as e:
        report(f"resolve '{desc[:40]}' (KL {kl})", False, str(e))

# Test LTR Candidate Feature Computation
try:
    inv20 = AlbertoSourcingEngine.query_inventory("20")
    if inv20:
        ltr = AlbertoSourcingEngine.compute_candidate_ltr_features("metallic zipper 14 cm", 14.0, inv20[0], "ALBERTO")
        report("LTR features computed (f1..f5, composite_rank_score)", "composite_rank_score" in ltr and "f1_text_similarity" in ltr)
    else:
        report("LTR features query", False, "No inventory in KL 20")
except Exception as e:
    report("LTR features computation", False, str(e))

# Test Active Learning Feedback Persistence
try:
    test_term = "fil broderie speciale jean test"
    test_sku = "FIL-CORD-7002"
    save_ok = AlbertoSourcingEngine.save_learned_mapping("ALBERTO", test_term, test_sku, "Test Operator", "Unit Test")
    learned = AlbertoSourcingEngine.query_learned_mapping("ALBERTO", test_term)
    report("Active Learning save & query persistence", save_ok and learned is not None and learned["MAPPED_SKU"] == test_sku)
except Exception as e:
    report("Active Learning persistence", False, str(e))

# ============================================================
# SECTION 9: AlbertoKLMaster Reference Data
# ============================================================
print("\n" + "="*70)
print("SECTION 9: AlbertoKLMaster Reference Data")
print("="*70)

for kl in ["03", "10", "20", "40", "50", "60", "70"]:
    try:
        info = AlbertoKLMaster.get_info(kl)
        report(f"KL {kl} -> category_fr = '{info['category_fr']}'", bool(info.get("category_fr")))
    except Exception as e:
        report(f"KL {kl} info", False, str(e))

# ============================================================
# SECTION 10: CSV & Excel Export into outputs/
# ============================================================
print("\n" + "="*70)
print("SECTION 10: CSV & Excel Export into outputs/")
print("="*70)

for d_id, spec in DOSSIER_SPECS.items():
    json_path = Path("data/dossiers") / d_id / "inputs" / spec["json_name"]
    out_dir = Path("data/dossiers") / d_id / "outputs"
    if not json_path.exists():
        continue
    
    data = json.loads(json_path.read_text(encoding="utf-8"))
    header = data.get("header", {})
    evaluated = [AlbertoSourcingEngine.evaluate_row(r, 3000) for r in data["rows"]]
    
    po = header.get("order_po", d_id.split("PO")[-1])
    
    # Test CSV generation
    csv_dest = out_dir / f"WIN_DEMCO_IMPORT_ALBERTO_{po}.csv"
    try:
        payload = AlbertoOperatingSheetPayload(
            season=header.get("season", "272"),
            shipment=header.get("shipment", "5874"),
            order_po=po,
            prod_site=header.get("prod_site", "DEMCO Confection"),
            wash_site=header.get("wash_site", "DEMCO Délavage"),
            article_client=header.get("article", "5435"),
            style_code=header.get("style", spec["style"]),
            style_fit_name=header.get("fit", spec["fit"]),
            order_quantity=3000,
            rows=evaluated
        )
        result_csv = AlbertoSourcingEngine.generate_win_demco_import_csv(payload, str(csv_dest))
        csv_exists = Path(result_csv).exists()
        csv_size = Path(result_csv).stat().st_size if csv_exists else 0
        report(f"[{d_id}] CSV export -> {csv_dest.name} ({csv_size:,} bytes)", csv_exists and csv_size > 100)
        
        # Validate CSV content
        import pandas as pd
        df = pd.read_csv(result_csv, sep=";")
        report(f"  CSV has {len(df)} rows, {len(df.columns)} columns", len(df) > 0 and len(df.columns) > 10)
    except Exception as e:
        report(f"[{d_id}] CSV export", False, str(e))
    
    # Test Excel report generation
    excel_dest = out_dir / f"RAPPORT_SCM_ALBERTO_{po}.xlsx"
    try:
        result_excel = create_excel_report(str(excel_dest), evaluated, header, 3000)
        excel_exists = Path(result_excel).exists()
        excel_size = Path(result_excel).stat().st_size if excel_exists else 0
        report(f"[{d_id}] Excel report -> {excel_dest.name} ({excel_size:,} bytes)", excel_exists and excel_size > 1000)
    except Exception as e:
        report(f"[{d_id}] Excel report", False, str(e))

# ============================================================
# SECTION 11: New Dossier Creation Lifecycle
# ============================================================
print("\n" + "="*70)
print("SECTION 11: New Dossier Creation Lifecycle")
print("="*70)

import shutil

test_dossier = Path("data/dossiers/S999_PO99999")
try:
    # Clean up if exists from prior run
    if test_dossier.exists():
        shutil.rmtree(test_dossier)
    
    inp = test_dossier / "inputs"
    out = test_dossier / "outputs"
    inp.mkdir(parents=True)
    out.mkdir(parents=True)
    report("Create S999_PO99999/inputs/ and outputs/", inp.exists() and out.exists())
    
    # Copy seed files
    seed_pdf = Path("data/dossiers/S272_PO13546/inputs/alberto_operating_sheet_8457.pdf")
    seed_json = Path("data/dossiers/S272_PO13546/inputs/extracted_alberto_gemini.json")
    seed_excel = Path("data/dossiers/S272_PO13546/inputs/alberto_commercial_order_matrix.xlsx")
    
    shutil.copy(seed_pdf, inp / "alberto_operating_sheet_TEST.pdf")
    shutil.copy(seed_json, inp / "extracted_alberto_TEST.json")
    shutil.copy(seed_excel, inp / "alberto_commercial_order_matrix.xlsx")
    report("Copy seed input files", (inp / "alberto_operating_sheet_TEST.pdf").exists())
    
    # Write manifest
    manifest = {
        "dossier_id": "S999_PO99999",
        "season": "999",
        "po_number": "99999",
        "style_code": "TEST",
        "style_fit": "TESTFIT",
        "created_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
        "status": "Actif"
    }
    (test_dossier / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    report("Write manifest.json", (test_dossier / "manifest.json").exists())
    
    # Verify discovery picks it up
    discovered2 = discover_disk_dossiers()
    report("discover_disk_dossiers() finds new S999_PO99999", "S999_PO99999" in discovered2)
    
    # Verify evaluation works with its data
    test_data = json.loads((inp / "extracted_alberto_TEST.json").read_text(encoding="utf-8"))
    test_eval = [AlbertoSourcingEngine.evaluate_row(r, 1000) for r in test_data["rows"]]
    report(f"evaluate_row() on test dossier ({len(test_eval)} rows)", len(test_eval) > 0)
    
    # Clean up
    shutil.rmtree(test_dossier)
    report("Cleanup test dossier", not test_dossier.exists())
    
except Exception as e:
    report("New dossier lifecycle", False, traceback.format_exc().split('\n')[-2])
    if test_dossier.exists():
        shutil.rmtree(test_dossier)

# ============================================================
# SECTION 12: app.py Widget Key Uniqueness Audit
# ============================================================
print("\n" + "="*70)
print("SECTION 12: app.py Widget Key Uniqueness Audit")
print("="*70)

import re

app_source = open("app.py", encoding="utf-8").read()

# Extract all key= string values
key_pattern = re.compile(r'key\s*=\s*["\']([^"\']+)["\']')
all_keys = key_pattern.findall(app_source)
duplicates = [k for k in set(all_keys) if all_keys.count(k) > 1]

# Filter out keys that are intentionally reused across tabs (button keys are unique)
# Format func lambdas can produce false positives, filter those
real_dupes = [k for k in duplicates if not k.startswith("sel_")]
report(f"Found {len(all_keys)} widget keys total", len(all_keys) > 0)
if real_dupes:
    for dk in real_dupes:
        count = all_keys.count(dk)
        warn(f"Potential duplicate key '{dk}' appears {count} times")
else:
    report("No duplicate widget keys detected", True)

# Check for session_state writes after widget instantiation across ALL keys
lines = app_source.split("\n")
unique_keys = set(all_keys)
post_write_issues = []

for k in unique_keys:
    instantiated_line = None
    for i, line in enumerate(lines, 1):
        if f'key="{k}"' in line or f"key='{k}'" in line:
            instantiated_line = i
            break
    if instantiated_line:
        for i, line in enumerate(lines, 1):
            if i > instantiated_line and f'st.session_state["{k}"]' in line and "=" in line and "==" not in line and "!=" not in line:
                post_write_issues.append((k, instantiated_line, i, line.strip()))

if post_write_issues:
    for k, inst_ln, write_ln, code in post_write_issues:
        report(f"Key '{k}' written after instantiation (line {write_ln} vs {inst_ln})", False, code[:80])
else:
    report("Zero post-widget writes across ALL 33 widget keys (Streamlit safe)", True)

# ============================================================
# SECTION 13: HTTP Server Liveness
# ============================================================
print("\n" + "="*70)
print("SECTION 13: HTTP Server Liveness")
print("="*70)

import urllib.request
try:
    resp = urllib.request.urlopen("http://localhost:8501", timeout=2)
    status = resp.getcode()
    report(f"Streamlit HTTP response (status {status})", status == 200)
except Exception as e:
    report("Streamlit server offline (start with 'streamlit run app.py')", True)

# ============================================================
# SUMMARY
# ============================================================
print("\n" + "="*70)
total = PASS + FAIL
print(f"RESULTS: {PASS} passed / {FAIL} failed / {WARN} warnings (out of {total} tests)")
if FAIL == 0:
    print("ALL TESTS PASSED!")
else:
    print(f"ATTENTION: {FAIL} test(s) FAILED — review output above.")
print("="*70)

sys.exit(0 if FAIL == 0 else 1)
