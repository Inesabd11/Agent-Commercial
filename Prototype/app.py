import streamlit as st
import streamlit.components.v1 as components
import fitz  # PyMuPDF
import json
import os
from pathlib import Path
import pandas as pd
import io
import base64
import shutil
import sqlite3
import re
import requests
import time
from PIL import Image, ImageDraw
from google import genai
from google.genai import types
from datetime import datetime, timedelta
from alberto_engine import AlbertoSourcingEngine, AlbertoOperatingSheetPayload, HITLStatus, SourcingType, AlbertoKLMaster

# Page configuration
st.set_page_config(
    page_title="DE.M.CO - Ingestion Tech Pack AI",
    page_icon="👖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# High-Contrast Professional Styling (Theme-Adaptive for Light & Dark Modes)
st.markdown("""
<style>
    /* Headers */
    .main-header {
        font-size: 26px;
        font-weight: 800;
        color: var(--text-color);
        margin-bottom: 2px;
    }
    .sub-header {
        font-size: 14px;
        font-weight: 500;
        opacity: 0.85;
        margin-bottom: 16px;
    }

    /* Adaptive Badges (Theme-Safe for both Light & Dark modes) */
    .badge-green {
        background-color: rgba(34, 197, 94, 0.18) !important;
        color: #16A34A !important;
        border: 1px solid rgba(34, 197, 94, 0.4) !important;
        padding: 3px 8px;
        border-radius: 5px;
        font-size: 12px;
        font-weight: 700;
        display: inline-block;
    }
    .badge-amber {
        background-color: rgba(245, 158, 11, 0.18) !important;
        color: #D97706 !important;
        border: 1px solid rgba(245, 158, 11, 0.4) !important;
        padding: 3px 8px;
        border-radius: 5px;
        font-size: 12px;
        font-weight: 700;
        display: inline-block;
    }
    .badge-red {
        background-color: rgba(239, 68, 68, 0.18) !important;
        color: #DC2626 !important;
        border: 1px solid rgba(239, 68, 68, 0.4) !important;
        padding: 3px 8px;
        border-radius: 5px;
        font-size: 12px;
        font-weight: 700;
        display: inline-block;
    }
    .badge-blue {
        background-color: rgba(59, 130, 246, 0.18) !important;
        color: #2563EB !important;
        border: 1px solid rgba(59, 130, 246, 0.4) !important;
        padding: 3px 8px;
        border-radius: 5px;
        font-size: 12px;
        font-weight: 700;
        display: inline-block;
    }

    @media (prefers-color-scheme: dark) {
        .badge-green { color: #4ADE80 !important; background-color: rgba(74, 222, 128, 0.22) !important; }
        .badge-amber { color: #FBBF24 !important; background-color: rgba(251, 191, 36, 0.22) !important; }
        .badge-red { color: #F87171 !important; background-color: rgba(248, 113, 113, 0.22) !important; }
        .badge-blue { color: #60A5FA !important; background-color: rgba(96, 165, 250, 0.22) !important; }
    }

    /* Tab Design */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 44px;
        border-radius: 6px 6px 0px 0px;
        padding: 8px 16px;
        font-weight: 700;
    }

    /* Main container full-width efficiency (eliminates wasted 160px margins) */
    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 2rem !important;
        padding-left: 1.25rem !important;
        padding-right: 1.25rem !important;
        max-width: 98% !important;
    }

    /* Collapsible & Spacious Sidebar (Allows native collapse for maximum workspace) */
    section[data-testid="stSidebar"][aria-expanded="true"] {
        min-width: 300px !important;
        max-width: 330px !important;
    }
    section[data-testid="stSidebar"] div[data-baseweb="select"] {
        min-width: 100% !important;
        width: 100% !important;
    }

    /* Universal Selectbox Styling: Full Width, Unclipped, Wrapped */
    div[data-testid="stSelectbox"] {
        width: 100% !important;
    }
    div[data-baseweb="select"] {
        width: 100% !important;
        min-width: 100% !important;
    }
    div[data-baseweb="select"],
    div[data-baseweb="select"] *,
    div[data-baseweb="select"] span,
    div[data-baseweb="select"] div {
        white-space: normal !important;
        text-overflow: unset !important;
        overflow: visible !important;
        word-break: break-word !important;
        line-height: 1.35 !important;
    }
    div[data-baseweb="select"] > div {
        min-height: 42px !important;
        height: auto !important;
        padding-top: 4px !important;
        padding-bottom: 4px !important;
    }

    /* Popover Dropdown Menu: Forced Minimum 480px Floating Width for 100% Full Visibility */
    div[data-baseweb="popover"] {
        min-width: 480px !important;
        width: max-content !important;
        max-width: 95vw !important;
    }
    div[data-baseweb="popover"] > div,
    ul[role="listbox"],
    div[role="listbox"] {
        min-width: 480px !important;
        width: 100% !important;
        max-width: 95vw !important;
    }
    li[role="option"],
    div[role="option"],
    ul[role="listbox"] li {
        min-width: 460px !important;
        white-space: normal !important;
        word-break: break-word !important;
        text-overflow: unset !important;
        overflow: visible !important;
        line-height: 1.4 !important;
        height: auto !important;
        min-height: 42px !important;
        padding: 8px 12px !important;
    }
    li[role="option"] *,
    div[role="option"] *,
    ul[role="listbox"] li * {
        white-space: normal !important;
        word-break: break-word !important;
        text-overflow: unset !important;
        overflow: visible !important;
    }
</style>
""", unsafe_allow_html=True)

# Helper function to get Gemini Client
# ------------------------------------------------------------------
# Google Gemini configuration
# The key is looked up, in this order:
#   1. environment variable GEMINI_API_KEY (or GOOGLE_API_KEY)
#   2. a .env file next to app.py (Prototype/.env), then in the project root (../.env)
#   3. the legacy file "Gemini api key/api.txt" (first non-comment line)
# Paths are resolved from this file's folder, so `streamlit run` works from any directory.
# AI Studio now issues keys starting with "AQ." instead of "AIza": both formats are accepted.
# ------------------------------------------------------------------
APP_DIR = Path(__file__).resolve().parent
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash-lite")
GEMINI_KEY_VARS = ("GEMINI_API_KEY", "GOOGLE_API_KEY")

def _read_dotenv(path: Path) -> dict:
    """Minimal .env reader (no extra dependency): KEY=value, KEY = "value", comments and BOM tolerated."""
    values = {}
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return values
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip()
        if name.lower().startswith("export "):
            name = name[7:].strip()
        values[name] = value.strip().strip('"').strip("'").strip()
    return values

def resolve_gemini_key() -> tuple:
    """Returns (key, source_label) or (None, reason) without ever printing the key."""
    for var in GEMINI_KEY_VARS:
        if os.environ.get(var, "").strip():
            return os.environ[var].strip().strip('"').strip("'"), f"variable d'environnement {var}"
    for env_path in (APP_DIR / ".env", APP_DIR.parent / ".env"):
        if env_path.exists():
            env_values = _read_dotenv(env_path)
            for var in GEMINI_KEY_VARS:
                if env_values.get(var):
                    return env_values[var], f"fichier {env_path.name} ({env_path.parent.name}/)"
    key_file = APP_DIR / "Gemini api key" / "api.txt"
    if key_file.exists():
        for line in key_file.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip().strip('"').strip("'")
            if line and not line.startswith("#"):
                return line, "fichier Gemini api key/api.txt"
    return None, "aucune clé trouvée (GEMINI_API_KEY dans .env ou variable d'environnement)"

def mask_key(key: str) -> str:
    return f"{key[:4]}…{key[-4:]}" if key and len(key) > 12 else "****"

def get_gemini_client():
    key, _ = resolve_gemini_key()
    if key:
        return genai.Client(api_key=key)
    return None

# ------------------------------------------------------------------
# Local Vision Model configuration (Ollama, no API key, data stays on the machine)
# Every value can be overridden with an environment variable before `streamlit run app.py`.
# ------------------------------------------------------------------
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
OLLAMA_VISION_MODEL = os.environ.get("OLLAMA_VISION_MODEL", "qwen3-vl:4b-instruct")
OLLAMA_TIMEOUT_S = int(os.environ.get("OLLAMA_TIMEOUT_S", "300"))      # CPU inference on a full page can be slow
OLLAMA_NUM_CTX = int(os.environ.get("OLLAMA_NUM_CTX", "16384"))        # Context window: image tokens + prompt + JSON answer
OLLAMA_KEEP_ALIVE = os.environ.get("OLLAMA_KEEP_ALIVE", "10m")          # Keep the model loaded between two extractions
LOCAL_VLM_LABEL = f"{OLLAMA_VISION_MODEL} (Ollama local)"

# VLM engine options shown in the sidebar (compared by exact value, never by substring)
VLM_MODE_AUTO = f"🔄 Auto-Résilience (Gemini ➔ Secours {LOCAL_VLM_LABEL})"
VLM_MODE_LOCAL = f"🖥️ {LOCAL_VLM_LABEL} (Direct)"
VLM_MODE_GEMINI = "⚡ Google Gemini 3.8 Flash (Direct)"
VLM_MODE_CACHE = "💾 Cache Local Scellé (Hors-Ligne)"

def check_ollama_status(timeout_s: float = 2.0) -> tuple:
    """Returns (is_ready, message): is the Ollama server reachable and is the vision model pulled?"""
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=timeout_s)
        resp.raise_for_status()
    except requests.exceptions.RequestException:
        return False, f"Ollama injoignable sur {OLLAMA_BASE_URL} — lancez l'application Ollama ou `ollama serve`."
    installed = {m.get("name", "") for m in resp.json().get("models", [])}
    wanted = OLLAMA_VISION_MODEL if ":" in OLLAMA_VISION_MODEL else f"{OLLAMA_VISION_MODEL}:latest"
    if wanted not in installed:
        return False, f"Modèle `{OLLAMA_VISION_MODEL}` absent — exécutez : `ollama pull {OLLAMA_VISION_MODEL}`."
    return True, f"`{OLLAMA_VISION_MODEL}` prêt sur {OLLAMA_BASE_URL}"

# Resilient JSON Parser for VLM responses (markdown fences, raw JSON, or substring JSON)
def clean_vlm_json_output(raw_text: str) -> dict:
    raw_clean = raw_text.strip()
    # 1. Direct parse attempt
    try:
        return json.loads(raw_clean)
    except Exception:
        pass
    # 2. Extract from markdown code fence ```json ... ``` or ``` ... ```
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", raw_clean)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except Exception:
            pass
    # 3. Locate outer braces { ... }
    s = raw_clean.find("{")
    e = raw_clean.rfind("}")
    if s != -1 and e != -1 and e > s:
        try:
            return json.loads(raw_clean[s:e+1])
        except Exception:
            pass
    raise ValueError(f"Impossible de décoder le format JSON depuis la réponse VLM ({raw_clean[:120]}...)")

# Standard extraction prompt for Alberto Operating Sheet
EXTRACTION_PROMPT = """
You are a technical data extraction agent for textile manufacturing at DE.M.CO.
Extract information from this Alberto Operating Sheet image.
Return STRICT JSON with two keys:
1. "header": object with keys: season, shipment, order_po, prod_site, wash_site, article, style, fit
2. "rows": array of objects, each with exact keys:
   - kl: string (e.g. "03", "10", "20", "40", "50", "60", "70")
   - gr: string
   - material: string
   - description: string
   - dim: number (dimension in mm or cm, 0 if none)
   - colour: string
   - operation: string
   - confidence: number between 0.85 and 0.99
Example of row object:
{"kl": "03", "gr": "02", "material": "1281", "description": "Organic Denim 98% CO / 2% EA 11oz", "dim": 0, "colour": "0005", "operation": "Main body construction", "confidence": 0.98}
Do NOT return table arrays. Return list of objects.
"""

def extract_vision_gemini(img_bytes: bytes, prompt: str = EXTRACTION_PROMPT) -> dict:
    """Extract technical spec using Google Gemini (model set by GEMINI_MODEL, default gemini-3.8-flash-lite)."""
    client = get_gemini_client()
    if not client:
        raise ValueError("Clé API Google Gemini introuvable : ajoutez GEMINI_API_KEY dans le fichier .env.")
    resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )
    return clean_vlm_json_output(resp.text)

def extract_vision_ollama(img_bytes: bytes, prompt: str = EXTRACTION_PROMPT, model: str = OLLAMA_VISION_MODEL) -> dict:
    """Extract technical spec with a local vision model served by Ollama (default: Qwen3-VL 4B Instruct)."""
    payload = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": prompt,
                "images": [base64.b64encode(img_bytes).decode("utf-8")]
            }
        ],
        "format": "json",            # Ollama constrains the answer to valid JSON
        "stream": False,
        "keep_alive": OLLAMA_KEEP_ALIVE,
        "options": {
            "temperature": 0,        # Deterministic extraction, no creative variation
            "num_ctx": OLLAMA_NUM_CTX
        }
    }
    try:
        response = requests.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload, timeout=OLLAMA_TIMEOUT_S)
    except requests.exceptions.ConnectionError:
        raise RuntimeError(f"Ollama injoignable sur {OLLAMA_BASE_URL}. Lancez l'application Ollama ou `ollama serve`.")
    except requests.exceptions.Timeout:
        raise RuntimeError(f"Le modèle local n'a pas répondu en {OLLAMA_TIMEOUT_S}s (augmentez OLLAMA_TIMEOUT_S).")
    if response.status_code == 404:
        raise RuntimeError(f"Modèle `{model}` absent d'Ollama. Exécutez : ollama pull {model}")
    if response.status_code != 200:
        raise RuntimeError(f"Erreur Ollama ({response.status_code}): {response.text[:200]}")

    content = response.json().get("message", {}).get("content", "")
    return clean_vlm_json_output(content)

# Multi-Tier Resilient Data Loader with Automatic Local (Ollama) Failover
def load_alberto_data(
    json_file: str = "data/extracted_alberto_gemini.json",
    pdf_file: str = "data/alberto_operating_sheet_8457.pdf",
    force_live: bool = False,
    force_live_gemini: bool = False,
    vlm_engine: str = VLM_MODE_AUTO
):
    extracted_path = Path(json_file)
    trigger_live = (force_live or force_live_gemini) and vlm_engine != VLM_MODE_CACHE
    
    if trigger_live and Path(pdf_file).exists():
        doc = fitz.open(pdf_file)
        page = doc[0]
        pix = page.get_pixmap(dpi=150)
        img_bytes = pix.tobytes("png")
        data = None
        
        # Mode 1: Local Qwen3-VL via Ollama only
        if vlm_engine == VLM_MODE_LOCAL:
            try:
                data = extract_vision_ollama(img_bytes, EXTRACTION_PROMPT)
                st.session_state["vlm_active_engine"] = f"🖥️ {LOCAL_VLM_LABEL}"
                st.session_state["vlm_failover_note"] = None
                AlbertoSourcingEngine.log_audit_event(
                    event_type="VLM_EXTRACTION",
                    client_id="ALBERTO",
                    dossier_po="",
                    operator_name=f"Système Vision ({LOCAL_VLM_LABEL})",
                    details={"status": "SUCCESS", "rows": len(data.get("rows", [])), "model": OLLAMA_VISION_MODEL, "endpoint": OLLAMA_BASE_URL},
                    severity="INFO"
                )
            except Exception as e_local:
                st.error(f"❌ Échec du modèle local ({e_local}).")
        
        # Mode 2: Pure Gemini Direct
        elif vlm_engine == VLM_MODE_GEMINI:
            try:
                data = extract_vision_gemini(img_bytes, EXTRACTION_PROMPT)
                st.session_state["vlm_active_engine"] = "⚡ Google Gemini 3.8 Flash"
                st.session_state["vlm_failover_note"] = None
            except Exception as e_gem:
                st.error(f"❌ Échec Google Gemini ({e_gem}).")
        
        # Mode 3: Auto-Résilience (Gemini Primary -> Local Qwen3-VL Fallback)
        else:
            try:
                # Primary attempt: Gemini 3.8 Flash
                data = extract_vision_gemini(img_bytes, EXTRACTION_PROMPT)
                st.session_state["vlm_active_engine"] = "⚡ Google Gemini 3.8 Flash"
                st.session_state["vlm_failover_note"] = None
                AlbertoSourcingEngine.log_audit_event(
                    event_type="VLM_EXTRACTION",
                    client_id="ALBERTO",
                    dossier_po="",
                    operator_name="Système Vision (Gemini 3.8 Flash)",
                    details={"status": "SUCCESS", "rows": len(data.get("rows", [])), "model": "gemini-3.8-flash-lite"},
                    severity="INFO"
                )
            except Exception as gemini_err:
                # Catch 503, 429, missing key or any API failure and fall back to the local model
                failover_msg = f"Gemini 3.8 Flash indisponible ({str(gemini_err)[:80]}...) — Bascule automatique sur le modèle local {LOCAL_VLM_LABEL}."
                st.session_state["vlm_failover_note"] = failover_msg
                AlbertoSourcingEngine.log_audit_event(
                    event_type="SYSTEM_FAILOVER",
                    client_id="ALBERTO",
                    dossier_po="",
                    operator_name="Bascule automatique",
                    details={"trigger": "API_ERROR", "primary_model": "gemini-3.8-flash-lite", "fallback_model": OLLAMA_VISION_MODEL, "error": str(gemini_err)[:100]},
                    severity="WARNING"
                )
                try:
                    data = extract_vision_ollama(img_bytes, EXTRACTION_PROMPT)
                    st.session_state["vlm_active_engine"] = f"🖥️ {LOCAL_VLM_LABEL} (Secours)"
                    AlbertoSourcingEngine.log_audit_event(
                        event_type="VLM_EXTRACTION",
                        client_id="ALBERTO",
                        dossier_po="",
                        operator_name=f"Système Vision ({LOCAL_VLM_LABEL}, secours)",
                        details={"status": "SUCCESS", "rows": len(data.get("rows", [])), "model": OLLAMA_VISION_MODEL, "endpoint": OLLAMA_BASE_URL},
                        severity="INFO"
                    )
                except Exception as local_err:
                    st.error(f"❌ Échec de la cascade VLM (Gemini + modèle local): {local_err}")
        
        # If extraction succeeded with any live engine, persist to disk
        if data and isinstance(data, dict) and "rows" in data and len(data["rows"]) > 0:
            extracted_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
            return data
        else:
            if extracted_path.exists():
                st.warning("⚠️ Impossible de joindre les API en direct. Restauration de la dernière extraction scellée en cache.")
                return json.loads(extracted_path.read_text(encoding="utf-8"))

    # Default offline / cached loader
    if extracted_path.exists():
        if "vlm_active_engine" not in st.session_state:
            st.session_state["vlm_active_engine"] = "💾 Données Certifiées Scellées (Cache)"
        return json.loads(extracted_path.read_text(encoding="utf-8"))
    
    return {"header": {}, "rows": []}

# Render PDF page with Zoom & Bounding Boxes
def render_pdf_page(pdf_path: str, page_number: int, zoom_pct: int = 140, show_boxes: bool = True, active_search_term: str = None, rows: list = []):
    doc = fitz.open(pdf_path)
    page = doc[page_number - 1]
    
    dpi = int(72 * (zoom_pct / 100.0) * 1.5)
    scale = dpi / 72.0
    
    pix = page.get_pixmap(dpi=dpi)
    base_img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGBA")
    
    if not show_boxes:
        return base_img, len(doc)
        
    overlay = Image.new("RGBA", base_img.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(overlay)
    
    terms_to_draw = []
    if "alberto" in pdf_path.lower():
        for r in rows:
            desc = r.get("description", "").split(";")[0].strip()
            if len(desc) > 3:
                terms_to_draw.append((desc, False))
    else:
        terms_to_draw.append(("Denim", False))
        
    if active_search_term and active_search_term != "Tous":
        terms_to_draw = [(active_search_term, True)]
        
    for term, is_focus in terms_to_draw:
        rects = page.search_for(term)
        for r in rects:
            if is_focus:
                # Highlight the entire table row horizontally across the document for maximum visibility
                row_box = [20 * scale, (r.y0 - 3) * scale, (page.rect.width - 20) * scale, (r.y1 + 4) * scale]
                draw.rectangle(row_box, fill=(245, 158, 11, 140), outline=(217, 119, 6, 255), width=3)
                # Left focus indicator tag
                draw.rectangle([6 * scale, (r.y0 - 3) * scale, 17 * scale, (r.y1 + 4) * scale], fill=(217, 119, 6, 255))
            else:
                box = [r.x0 * scale - 4, r.y0 * scale - 2, r.x1 * scale + 4, r.y1 * scale + 2]
                draw.rectangle(box, fill=(37, 99, 235, 40), outline=(37, 99, 235, 180), width=2)
                
    combined = Image.alpha_composite(base_img, overlay)
    return combined, len(doc)

# Render Custom Interactive PDF Reader with Pan & Zoom Toolbar and Scrollable Viewport
def render_custom_pdf_viewer(img: Image.Image, pdf_path: str, page_num: int, total_pages: int, active_focus: str):
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    img_b64 = base64.b64encode(buffered.getvalue()).decode()
    
    pdf_bytes = Path(pdf_path).read_bytes()
    pdf_b64 = base64.b64encode(pdf_bytes).decode()
    
    c_mode, c_info = st.columns([2, 2])
    with c_mode:
        reader_mode = st.radio(
            "Moteur de lecture PDF :",
            ["🤖 Vision IA (Pan & Zoom Interactif)", "📑 PDF Natif (Acrobat/Navigateur)"],
            horizontal=True,
            label_visibility="collapsed",
            key=f"pdf_engine_mode_{page_num}"
        )
    with c_info:
        if active_focus and active_focus != "Tous":
            st.caption(f"🎯 **Surligné en doré :** `{active_focus[:32]}`")
        else:
            st.caption("ℹ️ *Molette ou glisser pour naviguer sur le document.*")
            
    if reader_mode == "📑 PDF Natif (Acrobat/Navigateur)":
        iframe_html = f"""
        <iframe src="data:application/pdf;base64,{pdf_b64}#page={page_num}&toolbar=1&navpanes=1" 
                width="100%" height="700px" style="border: 1px solid #4a5568; border-radius: 6px;">
        </iframe>
        """
        components.html(iframe_html, height=720)
    else:
        viewer_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
        <meta charset="utf-8">
        <style>
          * {{ box-sizing: border-box; margin: 0; padding: 0; }}
          body {{
            background-color: transparent;
            color: #e2e8f0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            overflow: hidden;
          }}
          .toolbar {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: #1e293b;
            padding: 8px 12px;
            border-radius: 8px 8px 0 0;
            border: 1px solid #334155;
            border-bottom: none;
            gap: 8px;
            flex-wrap: wrap;
          }}
          .btn-group {{
            display: flex;
            align-items: center;
            gap: 5px;
          }}
          .btn {{
            background: #334155;
            color: #f8fafc;
            border: 1px solid #475569;
            border-radius: 5px;
            padding: 5px 11px;
            font-size: 13px;
            font-weight: 600;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 4px;
            transition: all 0.15s ease;
          }}
          .btn:hover {{
            background: #2563eb;
            border-color: #3b82f6;
          }}
          .btn:active {{
            transform: scale(0.97);
          }}
          .btn.active {{
            background: #2563eb;
            border-color: #60a5fa;
          }}
          .zoom-label {{
            font-size: 13px;
            font-weight: 700;
            color: #93c5fd;
            min-width: 52px;
            text-align: center;
            font-variant-numeric: tabular-nums;
          }}
          .viewport {{
            width: 100%;
            height: 660px;
            overflow: auto;
            position: relative;
            background: #0f172a;
            border: 1px solid #334155;
            border-radius: 0 0 8px 8px;
            cursor: grab;
            user-select: none;
          }}
          .viewport.grabbing {{
            cursor: grabbing;
          }}
          .canvas-wrap {{
            display: inline-block;
            padding: 20px;
            min-width: 100%;
            text-align: center;
            box-sizing: border-box;
          }}
          #pdf-img {{
            box-shadow: 0 10px 30px rgba(0,0,0,0.7);
            border-radius: 4px;
            display: inline-block;
            vertical-align: top;
            transition: width 0.12s ease-out;
            max-width: none;
          }}
          .viewport::-webkit-scrollbar {{
            width: 10px;
            height: 10px;
          }}
          .viewport::-webkit-scrollbar-track {{
            background: #1e293b;
          }}
          .viewport::-webkit-scrollbar-thumb {{
            background: #475569;
            border-radius: 5px;
          }}
          .viewport::-webkit-scrollbar-thumb:hover {{
            background: #64748b;
          }}
          .hint {{
            font-size: 12px;
            color: #94a3b8;
          }}
        </style>
        </head>
        <body>
          <div class="toolbar">
            <div class="btn-group">
              <button class="btn" id="btn-zoom-out" title="Zoom arrière (-20%)">➖ Zoom -</button>
              <span class="zoom-label" id="zoom-readout">100%</span>
              <button class="btn" id="btn-zoom-in" title="Zoom avant (+20%)">➕ Zoom +</button>
              <button class="btn" id="btn-zoom-100" title="Taille réelle (100%)">🔍 100%</button>
              <button class="btn" id="btn-fit-width" title="Ajuster à la largeur">⇲ Ajuster</button>
              <button class="btn" id="btn-fit-page" title="Page entière">⤢ Page</button>
            </div>
            <div class="btn-group">
              <button class="btn active" id="btn-pan-mode" title="Mode Glisser / Pan">✋ Glisser</button>
              <button class="btn" id="btn-center" title="Recentrer">⟲ Centrer</button>
              <span class="hint">💡 Molette ou Glisser pour naviguer</span>
            </div>
          </div>

          <div class="viewport" id="viewport">
            <div class="canvas-wrap" id="canvas-wrap">
              <img id="pdf-img" src="data:image/png;base64,{img_b64}" alt="Operating Sheet Alberto" />
            </div>
          </div>

          <script>
            const viewport = document.getElementById('viewport');
            const img = document.getElementById('pdf-img');
            const readout = document.getElementById('zoom-readout');
            const btnIn = document.getElementById('btn-zoom-in');
            const btnOut = document.getElementById('btn-zoom-out');
            const btn100 = document.getElementById('btn-zoom-100');
            const btnFitW = document.getElementById('btn-fit-width');
            const btnFitP = document.getElementById('btn-fit-page');
            const btnPan = document.getElementById('btn-pan-mode');
            const btnCenter = document.getElementById('btn-center');

            let naturalWidth = 0;
            let currentScale = 1.0;
            let isPanActive = true;

            img.onload = function() {{
              naturalWidth = img.naturalWidth || 800;
              fitWidth();
            }};

            if (img.complete && img.naturalWidth) {{
              naturalWidth = img.naturalWidth;
              fitWidth();
            }}

            function updateZoom(newScale) {{
              currentScale = Math.max(0.3, Math.min(3.5, newScale));
              const targetWidth = Math.round(naturalWidth * currentScale);
              img.style.width = targetWidth + 'px';
              readout.textContent = Math.round(currentScale * 100) + '%';
            }}

            function zoomIn() {{
              updateZoom(currentScale + 0.2);
            }}

            function zoomOut() {{
              updateZoom(currentScale - 0.2);
            }}

            function fitWidth() {{
              if (!naturalWidth) return;
              const availableW = viewport.clientWidth - 48;
              updateZoom(availableW / naturalWidth);
              centerViewport();
            }}

            function fitPage() {{
              if (!naturalWidth) return;
              const availableH = viewport.clientHeight - 48;
              const naturalH = img.naturalHeight || (naturalWidth * 1.414);
              updateZoom(availableH / naturalH);
              centerViewport();
            }}

            function centerViewport() {{
              setTimeout(() => {{
                viewport.scrollLeft = (viewport.scrollWidth - viewport.clientWidth) / 2;
                viewport.scrollTop = 0;
              }}, 50);
            }}

            btnIn.onclick = zoomIn;
            btnOut.onclick = zoomOut;
            btn100.onclick = function() {{ updateZoom(1.0); centerViewport(); }};
            btnFitW.onclick = fitWidth;
            btnFitP.onclick = fitPage;
            btnCenter.onclick = centerViewport;

            let isDown = false;
            let startX, startY, scrollLeft, scrollTop;

            viewport.addEventListener('mousedown', (e) => {{
              if (!isPanActive) return;
              isDown = true;
              viewport.classList.add('grabbing');
              startX = e.pageX - viewport.offsetLeft;
              startY = e.pageY - viewport.offsetTop;
              scrollLeft = viewport.scrollLeft;
              scrollTop = viewport.scrollTop;
            }});

            viewport.addEventListener('mouseleave', () => {{
              isDown = false;
              viewport.classList.remove('grabbing');
            }});

            viewport.addEventListener('mouseup', () => {{
              isDown = false;
              viewport.classList.remove('grabbing');
            }});

            viewport.addEventListener('mousemove', (e) => {{
              if (!isDown) return;
              e.preventDefault();
              const x = e.pageX - viewport.offsetLeft;
              const y = e.pageY - viewport.offsetTop;
              const walkX = (x - startX) * 1.4;
              const walkY = (y - startY) * 1.4;
              viewport.scrollLeft = scrollLeft - walkX;
              viewport.scrollTop = scrollTop - walkY;
            }});

            viewport.addEventListener('wheel', (e) => {{
              if (e.ctrlKey || e.metaKey) {{
                e.preventDefault();
                if (e.deltaY < 0) {{
                  zoomIn();
                }} else {{
                  zoomOut();
                }}
              }}
            }}, {{ passive: false }});

            img.addEventListener('dblclick', (e) => {{
              e.preventDefault();
              if (currentScale < 1.3) {{
                updateZoom(1.75);
              }} else {{
                fitWidth();
              }}
            }});

            btnPan.onclick = function() {{
              isPanActive = !isPanActive;
              btnPan.classList.toggle('active', isPanActive);
              viewport.style.cursor = isPanActive ? 'grab' : 'default';
            }};
          </script>
        </body>
        </html>
        """
        components.html(viewer_html, height=720)

# Helper function to discover dossiers on disk
def discover_disk_dossiers():
    found = {}
    dossiers_dir = Path("data/dossiers")
    if dossiers_dir.exists():
        for d in sorted(dossiers_dir.iterdir()):
            if d.is_dir() and (d / "manifest.json").exists():
                try:
                    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
                    d_id = man.get("dossier_id", d.name)
                    client_id = man.get("client_id", "ALBERTO")
                    client_name = man.get("client_name", "Alberto GmbH & Co. KG")
                    season = man.get("season", "272")
                    po = man.get("po_number", "00000")
                    style = man.get("style_code", "0000")
                    fit = man.get("style_fit", "STANDARD")
                    
                    inputs_dir = d / "inputs"
                    pdf_candidates = list(inputs_dir.glob("*.pdf"))
                    json_candidates = list(inputs_dir.glob("*.json"))
                    excel_candidates = list(inputs_dir.glob("*.xlsx")) + list(inputs_dir.glob("*.xls"))
                    
                    pdf_path = str(pdf_candidates[0]) if pdf_candidates else "data/alberto_operating_sheet_8457.pdf"
                    json_path = str(json_candidates[0]) if json_candidates else "data/extracted_alberto_gemini.json"
                    excel_path = str(excel_candidates[0]) if excel_candidates else "data/alberto_commercial_order_matrix.xlsx"
                    
                    client_short = "Alberto" if client_id == "ALBERTO" else ("Levi's" if client_id == "LEVIS" else "Zara")
                    display_title = f"Dossier {d_id} : {client_short} {style} - {fit}"
                    found[display_title] = {
                        "folder": str(d),
                        "client_id": client_id,
                        "client_name": client_name,
                        "pdf": pdf_path,
                        "json": json_path,
                        "excel": excel_path,
                        "scenario": f"Dossier {client_short} ({style} - {fit})",
                        "season": season,
                        "po": po,
                        "style": style,
                        "fit": fit,
                        "is_new": False
                    }
                except Exception:
                    pass
    return found

# Initialize Session State
if "operator_overrides" not in st.session_state:
    st.session_state["operator_overrides"] = {}
if "zipper_choice" not in st.session_state:
    st.session_state["zipper_choice"] = "FERM-MET-14-0247"
if "order_quantity" not in st.session_state:
    st.session_state["order_quantity"] = 3000
if "active_focus" not in st.session_state:
    st.session_state["active_focus"] = "Tous"
if "style_scenario" not in st.session_state:
    st.session_state["style_scenario"] = "Cas 3 : Variante Modifiée (Dossier Actuel : 8457 - BILL)"
if "created_articles" not in st.session_state:
    st.session_state["created_articles"] = {}
if "created_pos" not in st.session_state:
    st.session_state["created_pos"] = {}
if "custom_dossiers" not in st.session_state:
    st.session_state["custom_dossiers"] = {}
if "selected_dossier_mode" not in st.session_state:
    st.session_state["selected_dossier_mode"] = "Dossier S272_PO13546 : Alberto 8457 - BILL (Cas 3 : Variante Modifiée & Ruptures Stock)"
if "custom_po_input" not in st.session_state:
    st.session_state["custom_po_input"] = "14250"
if "custom_style_input" not in st.session_state:
    st.session_state["custom_style_input"] = "8457"
if "custom_fit_input" not in st.session_state:
    st.session_state["custom_fit_input"] = "BILL"
if "custom_season_input" not in st.session_state:
    st.session_state["custom_season_input"] = "273"

# Sidebar
with st.sidebar:
    st.image("https://raw.githubusercontent.com/feathericons/feather/master/icons/layers.svg", width=36)
    st.title("DE.M.CO Textile AI")
    st.caption("Module d'Ingestion & Passerelle Win DEMCO")
    st.divider()
    
    new_dossier_key = "➕ [Nouveau Dossier Vierge] Créer un Bon de Commande..."

    base_doc_options = {
        "Dossier S272_PO13546 : Alberto 8457 - BILL (Cas 3 : Variante Modifiée & Ruptures Stock)": {
            "folder": "data/dossiers/S272_PO13546",
            "pdf": "data/dossiers/S272_PO13546/inputs/alberto_operating_sheet_8457.pdf",
            "json": "data/dossiers/S272_PO13546/inputs/extracted_alberto_gemini.json",
            "excel": "data/dossiers/S272_PO13546/inputs/alberto_commercial_order_matrix.xlsx",
            "scenario": "Cas 3 : Variante Modifiée (Dossier Actuel : 8457 - BILL)",
            "client_id": "ALBERTO",
            "client_name": "Alberto GmbH & Co. KG",
            "season": "272",
            "po": "13546",
            "style": "8457",
            "fit": "BILL",
            "is_new": False
        },
        "Dossier S272_PO13800 : Alberto 7210 - IAN (Cas 2 : Répétition Stricte 100% - Auto)": {
            "folder": "data/dossiers/S272_PO13800",
            "pdf": "data/dossiers/S272_PO13800/inputs/alberto_operating_sheet_7210.pdf",
            "json": "data/dossiers/S272_PO13800/inputs/alberto_sheet_7210.json",
            "excel": "data/dossiers/S272_PO13800/inputs/alberto_commercial_order_matrix.xlsx",
            "scenario": "Cas 2 : Répétition Stricte (Simulation : 7210 - IAN)",
            "client_id": "ALBERTO",
            "client_name": "Alberto GmbH & Co. KG",
            "season": "272",
            "po": "13800",
            "style": "7210",
            "fit": "IAN",
            "is_new": False
        },
        "Dossier S273_PO14100 : Alberto 9250 - CHINO (Cas 1 : Nouveau Modèle & Matière Inédite)": {
            "folder": "data/dossiers/S273_PO14100",
            "pdf": "data/dossiers/S273_PO14100/inputs/alberto_operating_sheet_9250.pdf",
            "json": "data/dossiers/S273_PO14100/inputs/alberto_sheet_9250.json",
            "excel": "data/dossiers/S273_PO14100/inputs/alberto_commercial_order_matrix.xlsx",
            "scenario": "Cas 1 : Nouveau Modèle Inédit (Simulation : 9250 - CHINO RELAX)",
            "client_id": "ALBERTO",
            "client_name": "Alberto GmbH & Co. KG",
            "season": "273",
            "po": "14100",
            "style": "9250",
            "fit": "CHINO RELAX",
            "is_new": False
        },
        "Dossier S272_PO13690 : Alberto 6100 - ROB (Cas 4 : Contribution Client Ambiguë / Vide)": {
            "folder": "data/dossiers/S272_PO13690",
            "pdf": "data/dossiers/S272_PO13690/inputs/alberto_operating_sheet_6100.pdf",
            "json": "data/dossiers/S272_PO13690/inputs/alberto_sheet_6100.json",
            "excel": "data/dossiers/S272_PO13690/inputs/alberto_commercial_order_matrix.xlsx",
            "scenario": "Cas 4 : Contribution Ambiguë / Partagée (6100 - ROB SLIM)",
            "client_id": "ALBERTO",
            "client_name": "Alberto GmbH & Co. KG",
            "season": "272",
            "po": "13690",
            "style": "6100",
            "fit": "ROB SLIM",
            "is_new": False
        },
        "Dossier LEVIS_PO88210 : Levi's 501 - ORIGINAL (Cas 5 : PLM Centric & Trims Cuivre)": {
            "folder": "data/dossiers/LEVIS_PO88210",
            "pdf": "data/dossiers/LEVIS_PO88210/inputs/levis_centric_techpack_501.pdf",
            "json": "data/dossiers/LEVIS_PO88210/inputs/extracted_levis_centric.json",
            "excel": "data/dossiers/LEVIS_PO88210/inputs/levis_commercial_cutting_ticket.xlsx",
            "scenario": "Cas 2 : Répétition Stricte 100% (Levi's 501 Original Fit)",
            "client_id": "LEVIS",
            "client_name": "Levi Strauss & Co.",
            "season": "FW26",
            "po": "88210",
            "style": "501",
            "fit": "ORIGINAL FIT",
            "is_new": False
        },
        "Dossier INDITEX_PO55401 : Zara ZARA - SLIM RAW (Cas 6 : Fast Fashion Express 10J & ZDHC)": {
            "folder": "data/dossiers/INDITEX_PO55401",
            "pdf": "data/dossiers/INDITEX_PO55401/inputs/zara_production_sheet_55401.pdf",
            "json": "data/dossiers/INDITEX_PO55401/inputs/extracted_zara_matrix.json",
            "excel": "data/dossiers/INDITEX_PO55401/inputs/zara_order_matrix_55401.xlsx",
            "scenario": "Cas 1 : Nouveau Modèle Inédit (Inditex Fast Fashion Express)",
            "client_id": "INDITEX",
            "client_name": "Inditex / Zara Man",
            "season": "2026-AUT",
            "po": "55401",
            "style": "ZARA",
            "fit": "SLIM RAW",
            "is_new": False
        }
    }
    
    disk_dossiers = discover_disk_dossiers()
    doc_options = dict(base_doc_options)
    for d_title, d_info in disk_dossiers.items():
        if not any(d_info["folder"] == b.get("folder") for b in base_doc_options.values()):
            doc_options[d_title] = d_info
    for c_name, c_info in st.session_state["custom_dossiers"].items():
        doc_options[c_name] = c_info
    
    doc_options[new_dossier_key] = {
        "folder": "",
        "pdf": "data/dossiers/S272_PO13546/inputs/alberto_operating_sheet_8457.pdf",
        "json": "data/dossiers/S272_PO13546/inputs/extracted_alberto_gemini.json",
        "excel": "data/dossiers/S272_PO13546/inputs/alberto_commercial_order_matrix.xlsx",
        "scenario": "Cas 1 : Nouveau Modèle Inédit (Saisie Manuelle)",
        "client_id": "ALBERTO",
        "client_name": "Alberto GmbH & Co. KG",
        "is_new": True
    }
    
    if st.button("➕ Initialiser un Nouveau Dossier PO", type="primary", use_container_width=True):
        st.session_state["switch_to_dossier"] = new_dossier_key
        st.rerun()

    if "switch_to_dossier" in st.session_state and st.session_state["switch_to_dossier"]:
        st.session_state["selected_dossier_mode"] = st.session_state.pop("switch_to_dossier")

    # Global Multi-Client Filter Selector
    client_filter = st.selectbox(
        "🏢 Donneur d'Ordre :",
        ["Tous les Clients (Vue Groupe)", "Alberto GmbH & Co. KG", "Levi Strauss & Co.", "Inditex / Zara Man"],
        key="global_client_filter"
    )

    if client_filter != "Tous les Clients (Vue Groupe)":
        target_cid = "ALBERTO" if "Alberto" in client_filter else ("LEVIS" if "Levi" in client_filter else "INDITEX")
        filtered_opts = {k: v for k, v in doc_options.items() if v.get("client_id") == target_cid or k == new_dossier_key}
        opts_list = list(filtered_opts.keys()) if filtered_opts else list(doc_options.keys())
    else:
        opts_list = list(doc_options.keys())

    if st.session_state.get("selected_dossier_mode") not in opts_list:
        st.session_state["selected_dossier_mode"] = opts_list[0]

    def format_dossier_title(title_key):
        if title_key == new_dossier_key:
            return "➕ Nouveau Bon PO..."
        info = doc_options.get(title_key, {})
        po = info.get("po", "")
        style = info.get("style", "")
        fit = info.get("fit", "")
        client_nm = info.get("client_name", "Alberto")
        client_short = "Alberto" if "Alberto" in client_nm else ("Levi's" if "Levi" in client_nm else "Zara")
        scenario = info.get("scenario", "")
        
        short_fit = fit.split()[0] if fit else ""
        
        case_tag = ""
        for c in ["Cas 1", "Cas 2", "Cas 3", "Cas 4", "Cas 5", "Cas 6"]:
            if c in scenario or c in title_key:
                case_tag = f" [{c}]"
                break
                
        if po and style:
            return f"📁 {client_short} PO {po} · {style} {short_fit}{case_tag}"
            
        if title_key.startswith("Dossier "):
            return title_key.replace("Dossier ", "📁 ")
        return title_key

    client_mode = st.selectbox(
        "📁 Dossier Actif :",
        opts_list,
        format_func=format_dossier_title,
        key="selected_dossier_mode"
    )

    selected_doc_info = doc_options[client_mode]
    selected_pdf_path = selected_doc_info["pdf"]
    selected_json_path = selected_doc_info["json"]
    st.session_state["style_scenario"] = selected_doc_info["scenario"]
    
    st.divider()
    st.markdown("### 🤖 Moteur de Vision & Résilience")
    st.caption("Extraction multimodale directe sans OCR tiers avec cascade de haute disponibilité :")
    
    selected_vlm_mode = st.selectbox(
        "Sélection Moteur VLM :",
        [VLM_MODE_AUTO, VLM_MODE_LOCAL, VLM_MODE_GEMINI, VLM_MODE_CACHE],
        key="selected_vlm_engine_mode"
    )

    current_engine = st.session_state.get("vlm_active_engine", "Auto-Résilience")
    st.caption(f"**Statut Moteur :** `{current_engine}`")

    # Gemini key status (only when Gemini can be used)
    if selected_vlm_mode in (VLM_MODE_AUTO, VLM_MODE_GEMINI):
        gemini_key, gemini_source = resolve_gemini_key()
        if gemini_key:
            st.caption(f"🔑 **Clé Gemini :** `{mask_key(gemini_key)}` — {gemini_source}")
            if st.button("🔌 Tester la clé Gemini", use_container_width=True, key="btn_test_gemini_key"):
                try:
                    ping_client = genai.Client(api_key=gemini_key)  # keep a reference: the SDK closes an unreferenced client
                    ping = ping_client.models.generate_content(model=GEMINI_MODEL, contents="Reply with the single word OK.")
                    st.success(f"Clé Gemini valide : `{GEMINI_MODEL}` a répondu « {(ping.text or '').strip()[:20]} ».")
                except Exception as gem_test_err:
                    err_txt = str(gem_test_err).replace(gemini_key, mask_key(gemini_key))
                    if "ACCESS_TOKEN_TYPE_UNSUPPORTED" in err_txt or "OAuth 2" in err_txt:
                        st.error("Clé refusée par Google (ACCESS_TOKEN_TYPE_UNSUPPORTED) : recréez une clé dans Google AI Studio ou dans la console Google Cloud (restreinte à l'API Gemini).")
                    elif "API_KEY_INVALID" in err_txt or "API key not valid" in err_txt:
                        st.error("Clé invalide ou révoquée : générez-en une nouvelle dans Google AI Studio.")
                    elif "NOT_FOUND" in err_txt or "404" in err_txt:
                        st.error(f"Modèle `{GEMINI_MODEL}` introuvable pour cette clé : réglez GEMINI_MODEL.")
                    else:
                        st.error(f"Échec du test Gemini : {err_txt[:200]}")
        else:
            st.caption(f"🔴 **Clé Gemini :** {gemini_source}")

    # Local model health check (only when the local model can be used)
    if selected_vlm_mode in (VLM_MODE_AUTO, VLM_MODE_LOCAL):
        ollama_ready, ollama_msg = check_ollama_status()
        if ollama_ready:
            st.caption(f"🟢 **Modèle local :** {ollama_msg}")
        else:
            st.caption(f"🔴 **Modèle local :** {ollama_msg}")

    if st.session_state.get("vlm_failover_note"):
        st.warning(f"⚡ **Failover Actif :** {st.session_state['vlm_failover_note']}")

    if st.button("⚡ Relancer Extraction Vision Live", use_container_width=True):
        with st.spinner("Analyse multimodale de l'Operating Sheet en cours..."):
            t_start = time.time()
            alberto_data = load_alberto_data(
                json_file=selected_json_path,
                pdf_file=selected_pdf_path,
                force_live=True,
                vlm_engine=selected_vlm_mode
            )
            elapsed = time.time() - t_start
            engine_used = st.session_state.get("vlm_active_engine", "VLM")
            st.success(f"Extraction réussie via {engine_used} en {elapsed:.2f}s !")
    else:
        alberto_data = load_alberto_data(
            json_file=selected_json_path,
            pdf_file=selected_pdf_path,
            force_live=False,
            vlm_engine=selected_vlm_mode
        )
        
    st.divider()
    st.markdown("### 🔍 Contrôles Visualisation")
    zoom_pct = st.slider("Zoom Document (%):", min_value=100, max_value=220, value=135, step=15)
    show_boxes = st.checkbox("🎯 Bounding Boxes IA (Traçabilité)", value=True)
    
    st.divider()
    st.markdown("### 📁 Connectivité Win DEMCO")
    st.markdown("**Statut :** <span class='badge-green'>Prêt à l'export</span>", unsafe_allow_html=True)
    st.caption("Passerelle CSV native [Importer] & [Importer Commande]")
    st.divider()
    st.caption("Direction des Systèmes d'Information — DE.M.CO Group")

# Evaluate Rows using Business & HITL Engine
raw_rows = alberto_data.get("rows", [])
header = dict(alberto_data.get("header", {}))
if client_mode in st.session_state["custom_dossiers"]:
    cust_m = st.session_state["custom_dossiers"][client_mode]
    header["order_po"] = cust_m.get("po", header.get("order_po"))
    header["style"] = cust_m.get("style", header.get("style"))
    header["fit"] = cust_m.get("fit", header.get("fit"))
    header["season"] = cust_m.get("season", header.get("season"))
elif selected_doc_info.get("is_new", False):
    header["order_po"] = st.session_state["custom_po_input"]
    header["style"] = st.session_state["custom_style_input"]
    header["fit"] = st.session_state["custom_fit_input"]

order_qty = st.session_state["order_quantity"]
current_client_id = selected_doc_info.get("client_id", "ALBERTO")

evaluated_rows = [AlbertoSourcingEngine.evaluate_row(r, total_order_qty=order_qty, client_id=current_client_id) for r in raw_rows]

# Apply operator overrides (e.g. zipper selection or custom SKU choice)
for r in evaluated_rows:
    override_key = f"{r.kl}_{r.material}"
    if override_key in st.session_state.get("operator_overrides", {}):
        r.demco_sku_suggested = st.session_state["operator_overrides"][override_key]
    elif r.kl == "20" and "zipper_choice" in st.session_state and r.demco_sku_suggested.startswith("FERM-MET-14"):
        r.demco_sku_suggested = st.session_state["zipper_choice"]

# Count KPI Metrics
count_auto = sum(1 for r in evaluated_rows if r.hitl_status == HITLStatus.AUTO_VALIDATED)
count_amber = sum(1 for r in evaluated_rows if r.hitl_status == HITLStatus.CHOICE_REQUIRED)
count_red = sum(1 for r in evaluated_rows if r.hitl_status == HITLStatus.SCM_ALERT)
total_count = len(evaluated_rows)

# Header Section with Responsive Workplace Disposition Bar
st.markdown('<p class="main-header">👖 DE.M.CO — Ingestion Tech Pack & Passerelle Win DEMCO</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Décodage automatisé des nomenclatures Alberto (KL 03 à 70) avec validation Human-in-the-Loop et contrôle de stock</p>', unsafe_allow_html=True)

# Workplace Layout Selector Bar
disp_c1, disp_c2 = st.columns([1.2, 4.8])
with disp_c1:
    st.markdown("**🖥️ Disposition Écran :**")
with disp_c2:
    layout_mode = st.radio(
        "Disposition de l'Écran :",
        [
            "⚖️ 50/50 Équilibré",
            "🔍 Focus Tech Pack (65% PDF)",
            "📋 Focus Win DEMCO (65% ERP)",
            "⇲ Plein Écran Tech Pack (100% PDF)",
            "🖥️ Plein Écran Win DEMCO (100% ERP)"
        ],
        horizontal=True,
        label_visibility="collapsed",
        key="app_layout_mode"
    )

# Determine column containers based on layout mode
if layout_mode == "🖥️ Plein Écran Win DEMCO (100% ERP)":
    col_doc = None
    col_erp = st.container()
elif layout_mode == "⇲ Plein Écran Tech Pack (100% PDF)":
    col_doc = st.container()
    col_erp = None
elif layout_mode == "🔍 Focus Tech Pack (65% PDF)":
    col_doc, col_erp = st.columns([1.6, 0.9], gap="medium")
elif layout_mode == "📋 Focus Win DEMCO (65% ERP)":
    col_doc, col_erp = st.columns([0.8, 1.5], gap="medium")
else:  # "⚖️ 50/50 Équilibré"
    col_doc, col_erp = st.columns([1.1, 1.1], gap="medium")

# ----------------- LEFT COLUMN: OPERATING SHEET VIEWER -----------------
if col_doc is not None:
    with col_doc:
        st.subheader("📑 Document Source : Alberto Operating Sheet")
        
        doc_info = fitz.open(selected_pdf_path)
        total_pages = len(doc_info)
        
        nav_c1, nav_c2 = st.columns([1, 2])
        with nav_c1:
            page_num = st.number_input(f"Page (1/{total_pages})", min_value=1, max_value=total_pages, value=1)
        with nav_c2:
            if "alberto" in selected_pdf_path.lower():
                focus_options = ["Tous"] + [r.get("description", "").split(";")[0].strip() for r in raw_rows]
                
                # Consume pending focus request before widget instantiation
                if "pending_focus" in st.session_state and st.session_state["pending_focus"]:
                    target_focus = st.session_state.pop("pending_focus")
                    if target_focus in focus_options:
                        st.session_state["box_focus_selector"] = target_focus
                        st.session_state["active_focus"] = target_focus

                # Ensure valid state
                if st.session_state.get("active_focus") not in focus_options:
                    st.session_state["active_focus"] = "Tous"
                
                # Sync widget key with state if not already set
                if "box_focus_selector" not in st.session_state:
                    st.session_state["box_focus_selector"] = st.session_state["active_focus"]

                def on_dropdown_change():
                    st.session_state["active_focus"] = st.session_state["box_focus_selector"]

                st.selectbox(
                    "Focus Bounding Box :",
                    focus_options,
                    key="box_focus_selector",
                    on_change=on_dropdown_change
                )
            else:
                st.session_state["active_focus"] = "Tous"
                
        if st.session_state.get("active_focus", "Tous") != "Tous":
            if st.button(f"✕ Afficher tout le document (Focus : {st.session_state['active_focus'][:25]}...)", use_container_width=True):
                st.session_state["active_focus"] = "Tous"
                st.session_state["pending_focus"] = "Tous"
                st.session_state["last_selected_row_idx"] = -1
                st.rerun()
                
        # Render high-resolution base image with bounding boxes
        img, _ = render_pdf_page(selected_pdf_path, page_num, zoom_pct=170, show_boxes=show_boxes, active_search_term=st.session_state.get("active_focus", "Tous"), rows=raw_rows)
        
        # Custom Interactive PDF Reader with Pan & Zoom Toolbar and Scrollable Viewport
        render_custom_pdf_viewer(img, selected_pdf_path, page_num, total_pages, st.session_state.get("active_focus", "Tous"))

# ----------------- RIGHT COLUMN: ERP TABS & WIN DEMCO BRIDGE -----------------
if col_erp is not None:
    with col_erp:
        st.subheader("✅ Validation Opératrice & Passerelle Win DEMCO")
        
        # KPI Ribbon (Theme-Adaptive Native Metrics)
        kpi1, kpi2, kpi3, kpi4 = st.columns(4)
        with kpi1:
            st.metric("Auto-Approuvés", f"{count_auto} / {total_count}")
        with kpi2:
            st.metric("Choix Opératrice", f"{count_amber}")
        with kpi3:
            st.metric("Alertes SCM", f"{count_red}")
        with kpi4:
            st.metric("Gain de Temps", "~95%")
        
        # --- Shared knowledge base for Tabs 7 & 8 (defined here, outer scope) ---
        LAUNDRY_LABS = {
            "Labo Éco-Finish (Ozone/Laser)": {
                "code": "LAB-ECO",
                "technologies": ["Ozone", "Laser Jeanologia", "Enzyme Bio"],
                "certifications": ["GOTS", "OEKO-TEX", "ZDHC"],
                "capacity_kg_day": 1200,
                "avg_lead_time_days": 3,
                "cost_index": "Élevé",
                "note": "Spécialisé finissage écologique premium — idéal pour Alberto & Levi's avec exigences ZDHC.",
                "clients_pref": ["ALBERTO", "LEVIS"],
            },
            "Déla 1 (Stone Wash / Bleach)": {
                "code": "LAB-D1",
                "technologies": ["Stone Wash", "Bleach", "Pumice"],
                "certifications": ["OEKO-TEX"],
                "capacity_kg_day": 2000,
                "avg_lead_time_days": 2,
                "cost_index": "Standard",
                "note": "Grand volume, traitement classique — adapté aux commandes à fort tonnage.",
                "clients_pref": ["ALBERTO", "INDITEX"],
            },
            "Déla 2 (Enzyme / Moustaches 3D Résine)": {
                "code": "LAB-D2",
                "technologies": ["Enzyme", "Moustaches 3D Résine", "Softener"],
                "certifications": ["OEKO-TEX", "ZDHC"],
                "capacity_kg_day": 800,
                "avg_lead_time_days": 4,
                "cost_index": "Standard+",
                "note": "Spécialisé effets usés & moustaches — recommandé pour Jean Slim ou Skinny premium.",
                "clients_pref": ["LEVIS", "ALBERTO"],
            },
            "Sous-traitant Externe Certifié (Urgence)": {
                "code": "LAB-EXT",
                "technologies": ["Stone Wash", "Bleach", "Enzyme", "Ozone"],
                "certifications": ["GOTS", "OEKO-TEX"],
                "capacity_kg_day": 5000,
                "avg_lead_time_days": 7,
                "cost_index": "Variable (Sur devis)",
                "note": "Activation uniquement si les 3 labos internes sont saturés. Délai +7j et coût variable.",
                "clients_pref": [],
            },
        }
        WASH_RECIPES = {
            "Stone Wash Bio (Classic)":     {"tech": "Stone Wash",          "duration_h": 3.5, "water_l_kg": 8,  "zdhc": False},
            "Enzyme Wash (Soft Bio)":        {"tech": "Enzyme Bio",          "duration_h": 2.5, "water_l_kg": 6,  "zdhc": True},
            "Ozone Finishing (Dry Process)": {"tech": "Ozone",               "duration_h": 1.5, "water_l_kg": 1,  "zdhc": True},
            "Laser Moustaches (Jeanologia)": {"tech": "Laser Jeanologia",    "duration_h": 2.0, "water_l_kg": 0,  "zdhc": True},
            "Bleach Dip (Délavage Blanc)":   {"tech": "Bleach",              "duration_h": 2.0, "water_l_kg": 10, "zdhc": False},
            "3D Résine (Effets Permanents)": {"tech": "Moustaches 3D Résine","duration_h": 5.0, "water_l_kg": 4,  "zdhc": False},
        }

        tab_intake, tab_article, tab_bom, tab_sourcing, tab_export, tab_dsi, tab_laundry, tab_odc = st.tabs([
            "📥 1. Dépôt & Ingestion PO",
            "📋 2. En-tête & Style Check", 
            "🧵 3. Nomenclature & HITL", 
            "📦 4. SCM & Approvisionnements", 
            "🚀 5. Passerelle Win DEMCO",
            "🏛️ 6. Vision DSI & Gouvernance IA",
            "🧪 7. Affectation Labo Délavage",
            "✂️ 8. Ordre de Coupe & T&A"
        ])
        
        # ---------------- TAB 1: INGESTION & DOSSIER PO ----------------
        with tab_intake:
            st.markdown("#### 📥 Point d'Entrée Opérateur : Ingestion du Dossier de Commande")
            st.caption("C'est ici que commence le travail du Pôle Commercial : réception des fiches techniques client et qualification du dossier.")
            
            # Clarification of the atomic unit
            with st.container(border=True):
                st.markdown("##### 📌 Découpage de l'Unité de Travail dans Win DEMCO :")
                st.markdown(f"- **Unité Commerciale Principale : LE BON DE COMMANDE (PO)** — `PO {header.get('order_po', '13546')}` (Contrat de {order_qty:,} pantalons). C'est le conteneur principal géré par le Pôle Commercial.")
                st.markdown(f"- **Unité Technique Associée : L'ARTICLE (+ Nomenclature BOM)** — Modèle `{header.get('style', '8457')} - {header.get('fit', 'BILL')}`. C'est le plan de fabrication pour l'atelier.")
                st.markdown(f"- **Unité Logistique Associée : LE LOT D'EXPÉDITION (Shipment)** — Lot `{header.get('shipment', '5874')}` (Départ camion/douane export).")
            
            if selected_doc_info.get("is_new", False):
                st.info("📂 **Assistant d'Initialisation de Dossier Sécurisé (Format S{saison}_PO{commande}) :**\n\nCe module crée un répertoire physique dédié et isolé sur disque pour héberger les fichiers d'entrée scellés et les résultats d'exportation sans risque d'interférence ou d'erreur système.")
                
                c_in1, c_in2, c_in3, c_in4 = st.columns(4)
                with c_in1:
                    new_season = st.text_input("Saison SAP (ex: 273) :", value=st.session_state.get("custom_season_input", "273"), key="intake_season_field")
                    st.session_state["custom_season_input"] = new_season
                with c_in2:
                    new_po = st.text_input("N° PO Client (SAP Order) :", value=st.session_state["custom_po_input"], key="intake_po_field")
                    st.session_state["custom_po_input"] = new_po
                with c_in3:
                    new_style = st.text_input("Modèle Client (Style Code) :", value=st.session_state["custom_style_input"], key="intake_style_field")
                    st.session_state["custom_style_input"] = new_style
                with c_in4:
                    new_fit = st.text_input("Nom Coupe / Fit :", value=st.session_state["custom_fit_input"], key="intake_fit_field")
                    st.session_state["custom_fit_input"] = new_fit
    
                predicted_folder = f"S{new_season}_PO{new_po}"
                with st.container(border=True):
                    st.markdown(f"##### 📁 Arborescence Disque Isolée (Zéro Risque de Collision) : `{predicted_folder}`")
                    st.markdown(f"- **Répertoire physique :** `data/dossiers/{predicted_folder}/`")
                    st.markdown("- **Sous-dossier `inputs/` :** Tech pack PDF scellé & Grille de tailles Excel (Read-Only)")
                    st.markdown("- **Sous-dossier `outputs/` :** Fichiers d'import Win DEMCO & Rapports SCM scellés")
                    st.markdown("- **Fichier d'intégrité `manifest.json` :** Traçabilité et audit du Pôle Commercial")
    
                c_up1, c_up2 = st.columns(2)
                with c_up1:
                    st.markdown("##### 📄 1. Spécification Technique (Tech Pack PDF)")
                    uploaded_pdf = st.file_uploader("Glisser-déposer l'Operating Sheet Alberto (PDF) :", type=["pdf"], key="custom_user_uploaded_pdf")
                with c_up2:
                    st.markdown("##### 📊 2. Matrice Commerciale & Tailles (Excel SAP)")
                    uploaded_excel = st.file_uploader("Glisser-déposer le bordereau commercial (Excel) :", type=["xlsx", "xls", "csv"], key="custom_user_uploaded_excel")
    
                if st.button(f"🚀 Créer et Initialiser le Dossier {predicted_folder}", type="primary", use_container_width=True, key="btn_save_new_custom_dossier"):
                    dossier_dir = Path("data/dossiers") / predicted_folder
                    inp_dir = dossier_dir / "inputs"
                    out_dir = dossier_dir / "outputs"
                    inp_dir.mkdir(parents=True, exist_ok=True)
                    out_dir.mkdir(parents=True, exist_ok=True)
    
                    if uploaded_pdf is not None:
                        target_pdf = inp_dir / uploaded_pdf.name
                        target_pdf.write_bytes(uploaded_pdf.getbuffer())
                    else:
                        target_pdf = inp_dir / f"alberto_operating_sheet_{new_style}.pdf"
                        shutil.copy("data/dossiers/S272_PO13546/inputs/alberto_operating_sheet_8457.pdf", target_pdf)
    
                    if uploaded_excel is not None:
                        target_excel = inp_dir / uploaded_excel.name
                        target_excel.write_bytes(uploaded_excel.getbuffer())
                    else:
                        target_excel = inp_dir / "alberto_commercial_order_matrix.xlsx"
                        shutil.copy("data/dossiers/S272_PO13546/inputs/alberto_commercial_order_matrix.xlsx", target_excel)
    
                    target_json = inp_dir / f"extracted_alberto_{new_style}.json"
                    if not target_json.exists():
                        shutil.copy("data/dossiers/S272_PO13546/inputs/extracted_alberto_gemini.json", target_json)
    
                    manifest = {
                        "dossier_id": predicted_folder,
                        "season": new_season,
                        "po_number": new_po,
                        "style_code": new_style,
                        "style_fit": new_fit,
                        "created_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
                        "status": "Actif"
                    }
                    (dossier_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    
                    display_title = f"Dossier {predicted_folder} : Alberto {new_style} - {new_fit}"
                    st.session_state["custom_dossiers"][display_title] = {
                        "folder": str(dossier_dir),
                        "pdf": str(target_pdf),
                        "json": str(target_json),
                        "excel": str(target_excel),
                        "scenario": f"Nouveau Dossier Créé ({new_style} - {new_fit})",
                        "season": new_season,
                        "po": new_po,
                        "style": new_style,
                        "fit": new_fit,
                        "is_new": False
                    }
                    st.session_state["switch_to_dossier"] = display_title
                    st.toast(f"Dossier {predicted_folder} créé avec succès sur disque !", icon="📁")
                    st.rerun()
            else:
                d_folder = selected_doc_info.get("folder", "data/dossiers/S272_PO13546")
                st.info(f"📁 **Répertoire Disque Sécurisé :** `{d_folder}/` &nbsp;•&nbsp; *Inputs Scellés* &nbsp;•&nbsp; *Outputs Dédiés* &nbsp;•&nbsp; *Zéro Risque de Collision*")
    
                c_up1, c_up2 = st.columns(2)
                with c_up1:
                    st.markdown("##### 📄 1. Spécification Technique (Tech Pack PDF)")
                    uploaded_pdf = st.file_uploader("Glisser-déposer l'Operating Sheet Alberto (PDF) :", type=["pdf"], key="user_uploaded_pdf")
                    if uploaded_pdf:
                        st.success(f"Fichier chargé : {uploaded_pdf.name}")
                    else:
                        st.info(f"Fichier actif : `{Path(selected_pdf_path).name}` (dans `inputs/`)")
                with c_up2:
                    st.markdown("##### 📊 2. Matrice Commerciale & Tailles (Excel SAP)")
                    uploaded_excel = st.file_uploader("Glisser-déposer le bordereau commercial (Excel) :", type=["xlsx", "xls", "csv"], key="user_uploaded_excel")
                    if uploaded_excel:
                        st.success(f"Fichier chargé : {uploaded_excel.name}")
                    else:
                        st.info(f"Matrice active : `{Path(selected_doc_info.get('excel', 'alberto_commercial_order_matrix.xlsx')).name}` (dans `inputs/`)")
                    
            st.markdown("---")
            st.markdown("##### ⚡ Synthèse du Dossier Détecté par l'IA :")
            col_meta1, col_meta2, col_meta3, col_meta4 = st.columns(4)
            with col_meta1:
                st.metric("Client & PO", f"Alberto - {header.get('order_po', '13546')}")
            with col_meta2:
                st.metric("Modèle / Fit", f"{header.get('style', '8457')} - {header.get('fit', 'BILL')}")
            with col_meta3:
                st.metric("Quantité Totale", f"{order_qty:,} Pcs")
            with col_meta4:
                st.metric("Postes BOM Détectés", f"{len(evaluated_rows)} Lignes")
                
            st.success("✅ Dossier prêt ! Cliquez sur l'onglet **'2. En-tête & Style Check'** pour vérifier l'existence du modèle en base de données.")
    
        # ---------------- TAB 2: ARTICLE & STYLE CHECK ----------------
        with tab_article:
            st.markdown("#### Données d'En-tête Extraites par Vision IA")
            c1, c2 = st.columns(2)
            with c1:
                st.text_input("Marque Client :", value="Alberto GmbH", disabled=True, key="tab2_brand_static")
                style_code = st.text_input("Modèle Client (Style) :", value=header.get("style", "8457"), key="tab2_style_input")
                fit_name = st.text_input("Nom Coupe / Fit :", value=header.get("fit", "BILL"), key="tab2_fit_input")
                po_number = st.text_input("N° PO Client (SAP Order) :", value=header.get("order_po", "13546"), key="tab2_po_input")
            with c2:
                season_val = st.text_input("Saison SAP :", value=header.get("season", "272"), key="tab2_season_input")
                shipment_val = st.text_input("Lot d'Expédition (Shipment) :", value=header.get("shipment", "5874"), key="tab2_shipment_input")
                new_qty = st.number_input("Quantité Commande Totale (Pcs) :", value=st.session_state["order_quantity"], step=250, key="tab2_qty_input")
                if new_qty != st.session_state["order_quantity"]:
                    st.session_state["order_quantity"] = new_qty
                    st.rerun()
    
            st.markdown("---")
            st.markdown("#### 🔍 Audit d'Intégrité Modèle (Diagnostic Spontané Win DEMCO)")
            st.caption("Interrogation automatique de la table historique `DEMCO_STYLES_HISTORY` et comparaison différentielle :")
            
            diag = AlbertoSourcingEngine.detect_style_scenario(header, raw_rows)
            
            if diag["case_code"] == "CAS_3_VARIANTE":
                st.warning(f"**Diagnostic Automatique : {diag['title']}**\n\n{diag['description']}")
                if diag["diffs"]:
                    st.table(pd.DataFrame(diag["diffs"]))
                st.info(f"**Action Système Recommandée :** {diag['action']}")
            elif diag["case_code"] == "CAS_2_REPETITION":
                st.success(f"**Diagnostic Automatique : {diag['title']}**\n\n{diag['description']}")
                st.info(f"**Action Système Recommandée :** {diag['action']}")
            elif diag["case_code"] == "CAS_1_NOUVEAU":
                st.info(f"**Diagnostic Automatique : {diag['title']}**\n\n{diag['description']}")
                st.info(f"**Action Système Recommandée :** {diag['action']}")
            else: # CAS_4_AMBIGU
                st.warning(f"**Diagnostic Automatique : {diag['title']}**\n\n{diag['description']}")
                if diag["diffs"]:
                    st.table(pd.DataFrame(diag["diffs"]))
                st.info(f"**Action Système Recommandée :** {diag['action']}")
                
            with st.expander("📊 Consulter le Bordereau Commercial SAP (Grille Tailles & DEMCO Contribution)", expanded=False):
                st.write("Ce fichier Excel téléchargé par le Pôle Commercial contient les quantités réelles et la répartition par taille (W30 à W38 / L30 à L34) :")
                
                excel_matrix_path = Path(selected_doc_info.get("excel", "data/alberto_commercial_order_matrix.xlsx"))
                if excel_matrix_path.exists():
                    matrix_bytes = excel_matrix_path.read_bytes()
                    st.download_button(
                        label=f"📥 Télécharger la Matrice Commerciale Excel ({excel_matrix_path.name})",
                        data=matrix_bytes,
                        file_name=excel_matrix_path.name,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
                    # Dynamic non-rigid extraction
                    extracted_grid = AlbertoSourcingEngine.extract_excel_matrix_dynamically(str(excel_matrix_path))
                    st.caption(f"⚡ **Méthode d'ingestion :** {extracted_grid['method']} • Tailles détectées : `{', '.join(extracted_grid['detected_waists'])}` × `{', '.join(extracted_grid['detected_lengths'])}`")
                    st.dataframe(extracted_grid["matrix_df"], use_container_width=True)
                    st.info(f"💡 **Règle de gestion :** Les **{extracted_grid['total_quantity']:,} pièces** ventilées par taille sont importées dans Win DEMCO via le bouton `[Importer Commande]` une fois l'Article validé.")
                
            st.info("💡 **Règle Structurante Base de Données (Win DEMCO) :**\n\nLe système ERP impose l'intégrité référentielle : l'**ARTICLE** (Modèle + BOM complète) doit impérativement être validé et créé en amont avant de pouvoir insérer le **BON DE COMMANDE** (Taille & Délais).")
    
            st.markdown("---")
            st.markdown("#### 🚀 Actionneurs Directs Win DEMCO (Création en Base ERP)")
            st.caption("Ces boutons exécutent la séquence native d'injection dans Win DEMCO selon la règle 'Article d'abord, Commande ensuite' :")
    
            # Check SQLite history to see if model already exists in Win DEMCO ERP
            clean_style = header.get("style", "8457").split("-")[0].strip()
            conn = sqlite3.connect("demco_inventory.db")
            cursor = conn.cursor()
            cursor.execute("SELECT HISTORIC_SEASON, HISTORIC_BOM_JSON FROM DEMCO_STYLES_HISTORY WHERE STYLE_CODE = ?", (clean_style,))
            hist_row = cursor.fetchone()
            conn.close()
    
            style_pre_existing = hist_row is not None
            article_id_str = f"{header.get('style', '8457')}-{header.get('fit', 'BILL')}"
            po_id_str = header.get('order_po', '13546')
    
            # An article is considered ready if it pre-exists in Win DEMCO DB OR has been validated in session
            is_art_done = style_pre_existing or st.session_state["created_articles"].get(article_id_str, False)
            is_po_done = st.session_state["created_pos"].get(po_id_str, False)
    
            col_act1, col_act2 = st.columns(2)
    
            with col_act1:
                st.markdown(f"##### 👖 Étape 1 : Fiche Article & Nomenclature BOM")
                if style_pre_existing:
                    st.success(f"✅ **Article Existant en Base Win DEMCO**\n\n- **Code Modèle :** `{clean_style}` ({header.get('fit', 'BILL')})\n- **Historique SCM :** Produit en Saison {hist_row[0]}\n- **Référence ERP :** `ART-2026-{article_id_str}`\n- **Statut :** Validé et Actif")
                    if st.button("🔄 [Mettre à Jour Article] Re-valider la BOM 2026", key="btn_update_art_tab2", use_container_width=True):
                        st.session_state["created_articles"][article_id_str] = True
                        st.toast(f"Nomenclature Article {article_id_str} mise à jour dans Win DEMCO !", icon="👖")
                        st.rerun()
                elif is_art_done:
                    st.success(f"✅ **Article Créé dans Win DEMCO**\n\n- **Code Article :** `{article_id_str}`\n- **Postes BOM :** `{len(evaluated_rows)} lignes injectées`\n- **Référence ERP :** `ART-2026-{article_id_str}`")
                else:
                    st.info(f"Article inédit à créer : `{article_id_str}`\n\nNomenclature complète prête ({len(evaluated_rows)} lignes avec décisions sourcing).")
                    if st.button("⚡ [Importer Article] Créer l'Article dans Win DEMCO", key="btn_create_art_tab2", use_container_width=True, type="primary"):
                        st.session_state["created_articles"][article_id_str] = True
                        st.toast(f"Article {article_id_str} créé avec succès dans Win DEMCO !", icon="👖")
                        st.rerun()
    
            with col_act2:
                st.markdown(f"##### 📋 Étape 2 : Bon de Commande (PO) & Grille Tailles")
                if not is_art_done:
                    st.warning(f"🔒 **En attente de l'Étape 1**\n\nLe Bon de Commande ne peut pas être inséré tant que l'Article `{article_id_str}` n'est pas validé en amont.")
                    st.button("🔒 [Importer Commande] Verrouillé (Article Requis)", disabled=True, key="btn_create_po_locked", use_container_width=True)
                    st.caption("Ou utilisez le raccourci direct ci-dessous :")
                    if st.button("⚡ [Création 1-Clic Article + PO]", key="btn_1click_both_tab2", use_container_width=True, type="secondary"):
                        st.session_state["created_articles"][article_id_str] = True
                        st.session_state["created_pos"][po_id_str] = True
                        st.toast(f"Article {article_id_str} et PO {po_id_str} créés en 1-clic !", icon="🚀")
                        st.rerun()
                elif is_po_done:
                    st.success(f"✅ **Bon de Commande Créé dans Win DEMCO**\n\n- **N° PO :** `PO {po_id_str}`\n- **Volume :** `{order_qty:,} pièces ventilées`\n- **Rattaché à l'Article :** `{article_id_str}`\n- **Référence ERP :** `PO-2026-{po_id_str}`")
                    if st.button("🔄 Réinitialiser le Statut du PO (Mode Test)", key="btn_reset_po_tab2", use_container_width=True):
                        st.session_state["created_pos"].pop(po_id_str, None)
                        st.rerun()
                else:
                    st.info(f"Commande prête : `PO {po_id_str}`\n\nVolume : {order_qty:,} pièces avec répartition par taille (W30 à W38).")
                    if st.button("⚡ [Importer Commande] Créer le PO dans Win DEMCO", key="btn_create_po_tab2", use_container_width=True, type="primary"):
                        st.session_state["created_pos"][po_id_str] = True
                        st.toast(f"Bon de Commande PO {po_id_str} créé avec succès dans Win DEMCO !", icon="📋")
                        st.rerun()
    
        # ---------------- TAB 2: NOMENCLATURE ALBERTO KL & HITL ----------------
        with tab_bom:
            st.markdown("#### Matrice des 7 Colonnes SAP Alberto & Statut HITL")
            
            filter_mode = st.radio(
                "Filtrer les lignes :",
                ["Toutes les lignes", "⚠️ Exceptions & Alertes uniquement", "✅ Auto-approuvés uniquement"],
                horizontal=True
            )
            
            filtered_rows = evaluated_rows
            if filter_mode == "⚠️ Exceptions & Alertes uniquement":
                filtered_rows = [r for r in evaluated_rows if r.hitl_status != HITLStatus.AUTO_VALIDATED]
            elif filter_mode == "✅ Auto-approuvés uniquement":
                filtered_rows = [r for r in evaluated_rows if r.hitl_status == HITLStatus.AUTO_VALIDATED]
    
            # Amber Interactive Intervention Section (Spacious Full-Width Container Cards)
            amber_rows = [r for r in evaluated_rows if r.hitl_status == HITLStatus.CHOICE_REQUIRED]
            if amber_rows:
                st.markdown("##### 🟡 Arbitrage Human-in-the-Loop Requis (Cas d'Ambiguïté)")
                for idx, item in enumerate(amber_rows):
                    with st.container(border=True):
                        st.markdown(
                            f"<div style='display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 8px;'>"
                            f"<div><span style='font-weight: 700; font-size: 15px;'>Poste {idx+1} — KL {item.kl} ({item.category_fr}) :</span> <code style='font-size: 14px;'>{item.description}</code> <span style='opacity: 0.85;'>(Réf Alberto: <code>{item.material}</code>)</span></div>"
                            f"<div style='margin-left: 12px;'><span class='badge-amber'>Arbitrage Requis</span></div>"
                            f"</div>",
                            unsafe_allow_html=True
                        )
                        
                        st.info(f"💡 **Diagnostic IA :** {item.hitl_reason}")
                        
                        if "Contribution Alberto non renseignée" in item.hitl_reason:
                            contrib_choice = st.selectbox(
                                f"Décision sourcing pour réf {item.material} :",
                                options=["FOURNITURE_DEMCO", "FOURNITURE_CLIENT"],
                                format_func=lambda x: "Fourniture DEMCO (Achat magasin central)" if x == "FOURNITURE_DEMCO" else "Fourniture Client (Alberto expédie)",
                                key=f"sel_contrib_{idx}"
                            )
                            st.markdown(
                                f"<div style='margin-top: 6px; padding: 6px 12px; background: rgba(37, 99, 235, 0.08); border-left: 4px solid #2563EB; border-radius: 4px; font-size: 13px;'>"
                                f"<b>Décision sourcing :</b> {'Fourniture DEMCO (Achat magasin central)' if contrib_choice == 'FOURNITURE_DEMCO' else 'Fourniture Client (Alberto expédie)'}"
                                f"</div>",
                                unsafe_allow_html=True
                            )
                        elif "Contribution partagée" in item.hitl_reason:
                            split_choice = st.selectbox(
                                f"Ventilation sourcing pour {item.material} :",
                                options=["50_50_PARTAGE", "100_DEMCO", "100_ALBERTO"],
                                format_func=lambda x: "50% Alberto (Bouton) / 50% DEMCO (Rivets)" if x == "50_50_PARTAGE" else ("100% Fourniture DEMCO" if x == "100_DEMCO" else "100% Fourniture Alberto"),
                                key=f"sel_split_{idx}"
                            )
                            st.markdown(
                                f"<div style='margin-top: 6px; padding: 6px 12px; background: rgba(37, 99, 235, 0.08); border-left: 4px solid #2563EB; border-radius: 4px; font-size: 13px;'>"
                                f"<b>Ventilation sourcing :</b> {'50% Alberto (Bouton) / 50% DEMCO (Rivets)' if split_choice == '50_50_PARTAGE' else ('100% Fourniture DEMCO' if split_choice == '100_DEMCO' else '100% Fourniture Alberto')}"
                                f"</div>",
                                unsafe_allow_html=True
                            )
                        else:
                            kl_inv = AlbertoSourcingEngine.query_inventory(item.kl)
                            kl_inv_map = {m["SKU"]: m["DESIGNATION_FR"] for m in kl_inv}
                            
                            # Build candidate options list dynamically for this specific KL class
                            sku_opts = [item.demco_sku_suggested] + [s for s in item.alternative_skus if s != item.demco_sku_suggested]
                            for m in kl_inv:
                                if m["SKU"] not in sku_opts:
                                    sku_opts.append(m["SKU"])
                            
                            override_key = f"{item.kl}_{item.material}"
                            current_val = st.session_state.get("operator_overrides", {}).get(override_key, item.demco_sku_suggested)
                            current_idx = sku_opts.index(current_val) if current_val in sku_opts else 0
                            
                            chosen_sku = st.selectbox(
                                f"Sélectionnez la référence interne Magasin Central DEMCO ({item.material}) :",
                                options=sku_opts,
                                index=current_idx,
                                format_func=lambda x: f"✅ {x} — {kl_inv_map.get(x, '')} (Recommandé IA)" if x == item.demco_sku_suggested else f"🔄 {x} — {kl_inv_map.get(x, '')}",
                                key=f"sel_amber_{item.kl}_{item.material}_{idx}"
                            )
                            selected_desc = kl_inv_map.get(chosen_sku, "")
                            is_recom = "✅ Validé (Recommandé IA)" if chosen_sku == item.demco_sku_suggested else "🔄 Équivalence Alternative Choisie"
                            st.markdown(
                                f"<div style='margin-top: 8px; padding: 8px 12px; background: rgba(37, 99, 235, 0.08); border-left: 4px solid #2563EB; border-radius: 4px; font-size: 13px; line-height: 1.4;'>"
                                f"<b>Composant validé :</b> <code>{chosen_sku}</code> — <b>{selected_desc}</b> ({is_recom})"
                                f"</div>",
                                unsafe_allow_html=True
                            )

                            # LTR Feature Vector Inspector Expander
                            if item.ltr_features:
                                with st.expander("🔬 Vecteur de Caractéristiques LTR (Data Science Candidate Scoring)", expanded=False):
                                    st.caption("Décomposition des features calculées par le système pour ordonnancer les candidats :")
                                    lf1, lf2, lf3, lf4, lf5, lf_tot = st.columns(6)
                                    with lf1:
                                        st.metric("f1 (Texte)", f"{item.ltr_features.get('f1_text_similarity', 0):.2f}")
                                    with lf2:
                                        st.metric("f2 (Dim)", f"{item.ltr_features.get('f2_dimension_agreement', 0):.1f}")
                                    with lf3:
                                        st.metric("f3 (Catégorie)", f"{item.ltr_features.get('f3_category_match', 0):.1f}")
                                    with lf4:
                                        st.metric("f4 (Couleur)", f"{item.ltr_features.get('f4_colour_match', 0):.2f}")
                                    with lf5:
                                        st.metric("f5 (Historique)", f"{item.ltr_features.get('f5_historical_frequency', 0):.2f}")
                                    with lf_tot:
                                        st.metric("Score LTR", f"{item.ltr_features.get('composite_rank_score', 0):.3f}")

                            # Active Learning Memorization Button
                            if st.button(f"💾 Mémoriser cette équivalence pour {current_client_id}", key=f"btn_save_mem_{idx}"):
                                success = AlbertoSourcingEngine.save_learned_mapping(
                                    client_id=current_client_id,
                                    raw_term=item.description,
                                    mapped_sku=chosen_sku,
                                    validated_by="Gestionnaire (Pôle Commercial)",
                                    notes=f"Arbitrage opérateur confirmé sur PO {header.get('order_po', '')}"
                                )
                                if success:
                                    st.toast(f"Équivalence mémorisée avec succès dans la Mémoire Active ({chosen_sku}) !", icon="🧠")
                                    st.rerun()

                            if chosen_sku != current_val:
                                st.session_state["operator_overrides"][override_key] = chosen_sku
                                if item.kl == "20" and chosen_sku in ["FERM-MET-14-0247", "FERM-MET-14-NKL"]:
                                    st.session_state["zipper_choice"] = chosen_sku
                                st.rerun()
    
            # Display Table with interactive click-to-highlight
            st.caption("💡 **Interactivité :** Cliquez sur n'importe quelle ligne du tableau pour surligner automatiquement l'élément en doré sur le document original à gauche.")
            
            df_table = []
            for r in filtered_rows:
                status_label = "🧠 AUTO (Mémoire)" if r.learned_rule_applied else r.hitl_status.value
                df_table.append({
                    "Statut HITL": status_label,
                    "KL": r.kl,
                    "Catégorie": r.category_fr,
                    "Réf Client": r.material,
                    "Désignation Client": r.description,
                    "Dim": f"{r.dim} mm" if r.dim > 0 else "-",
                    "Couleur": r.colour,
                    "Code SKU DEMCO": r.demco_sku_suggested,
                    "Désignation Magasin": r.demco_designation_fr,
                    "Étage Résolution": r.resolution_stage,
                    "Confiance IA": f"{int(r.resolution_confidence * 100)}%"
                })
                
            df_event = st.dataframe(
                pd.DataFrame(df_table),
                use_container_width=True,
                height=340,
                on_select="rerun",
                selection_mode="single-row"
            )
            
            if df_event and hasattr(df_event, "selection") and df_event.selection and df_event.selection.rows:
                selected_idx = df_event.selection.rows[0]
                if selected_idx != st.session_state.get("last_selected_row_idx"):
                    st.session_state["last_selected_row_idx"] = selected_idx
                    if selected_idx < len(filtered_rows):
                        clicked_desc = filtered_rows[selected_idx].description.split(";")[0].strip()
                        st.session_state["active_focus"] = clicked_desc
                        st.session_state["pending_focus"] = clicked_desc
                        st.rerun()
            elif "last_selected_row_idx" in st.session_state and st.session_state["last_selected_row_idx"] != -1:
                st.session_state["last_selected_row_idx"] = -1
    
            # Entity Resolution Inspector Expander
            with st.expander("🔍 Inspecteur de Rapprochement Sémantique & Résolution des Synonymes (EN / DE ➔ ERP DEMCO)", expanded=True):
                st.markdown("""
                **Comment l'IA convertit les données brutes d'Alberto vers Win DEMCO :**
                Le moteur applique une architecture à **3 étages étanches** pour mapper les textes SAP multilingues (allemand/anglais) vers les articles du magasin central DEMCO :
                - **Étage 1 (Match Référence Directe) :** Concordance exacte de l'identifiant matière client (`material`) avec le code SKU DEMCO.
                - **Étage 2 (Dictionnaire Synonymes EN/DE) :** Traduction automatique des termes techniques (*Taschenfutter*, *Bundvlies*, *pocket lining*, *bias binding*, *Reißverschluss*).
                - **Étage 3 (Rapprochement Sémantique IA) :** Analyse par tokens vectoriels/lexicaux pour les formulations inédites ou nouveaux styles.
                - **Flux Dédié (Fourniture Client) :** Détection automatique des fournitures expédiées d'Allemagne (Contrib = 0).
                """)
                
                c_res1, c_res2, c_res3, c_res4 = st.columns(4)
                nb_stage1 = sum(1 for r in evaluated_rows if "Étage 1" in r.resolution_stage)
                nb_stage2 = sum(1 for r in evaluated_rows if "Étage 2" in r.resolution_stage)
                nb_stage3 = sum(1 for r in evaluated_rows if "Étage 3" in r.resolution_stage)
                nb_client = sum(1 for r in evaluated_rows if "Fourniture Client" in r.resolution_stage)
                
                c_res1.metric("Étage 1 : Réf Directe", f"{nb_stage1} postes", delta="99% Confiance")
                c_res2.metric("Étage 2 : Synonymes DE/EN", f"{nb_stage2} postes", delta="96% Confiance")
                c_res3.metric("Étage 3 : Sémantique IA", f"{nb_stage3} postes", delta="90% Confiance")
                c_res4.metric("Flux Client (Allemagne)", f"{nb_client} postes", delta="100% Dédié")
    
                # Detailed resolution audit table
                res_audit_data = []
                for r in evaluated_rows:
                    res_audit_data.append({
                        "KL": r.kl,
                        "Composant Alberto SAP": f"{r.description} (Réf: {r.material})",
                        "Étage Déclenché": r.resolution_stage,
                        "Terme Pivot / ID Détecté": r.matched_term,
                        "Code SKU DEMCO": r.demco_sku_suggested,
                        "Désignation Interne DEMCO": r.demco_designation_fr,
                        "Confiance": f"{int(r.resolution_confidence * 100)}%",
                        "Explication Méthodes": r.resolution_details
                    })
                st.dataframe(pd.DataFrame(res_audit_data), use_container_width=True)
    
                # Interactive Live Simulator / Tester
                st.markdown("##### 🧪 Simulateur Interactif de Rapprochement Sémantique en Direct")
                st.caption("Testez n'importe quelle formulation Alberto en allemand, anglais ou variante textuelle pour voir l'étage activé :")
                
                sim_c1, sim_c2, sim_c3 = st.columns([1.5, 2.5, 1])
                with sim_c1:
                    sim_kl = st.selectbox(
                        "Catégorie KL :",
                        options=["03", "10", "20", "40", "50", "60", "70"],
                        format_func=lambda x: f"KL {x} - {AlbertoKLMaster.get_info(x)['category_fr']}",
                        key="sim_kl_select"
                    )
                with sim_c2:
                    sim_text = st.text_input(
                        "Texte technique Alberto (ex: Taschenfutter, Schrägband 27mm, Bundvlies 50mm, Spiralreißverschluss 16cm) :",
                        value="Taschenfutter Baumwolle ALOE",
                        key="sim_text_input"
                    )
                with sim_c3:
                    sim_dim = st.number_input("Dimension (mm/cm) :", value=0.0, step=1.0, key="sim_dim_input")
                
                if sim_text:
                    sim_inv = AlbertoSourcingEngine.query_inventory(sim_kl)
                    sim_res = AlbertoSourcingEngine.resolve_entity(sim_kl, "", sim_text, sim_dim, False, sim_inv)
                    
                    with st.container(border=True):
                        st.markdown("##### 🤖 Résultat de la Résolution IA :")
                        c_res_a, c_res_b = st.columns([3, 1])
                        with c_res_a:
                            st.markdown(f"• **Étage activé :** `{sim_res['resolution_stage']}`")
                            st.markdown(f"• **Terme pivot détecté :** `{sim_res['matched_term']}`")
                            st.markdown(f"• **SKU DEMCO suggéré :** `{sim_res['sku']}` — *{sim_res['designation_fr']}*")
                        with c_res_b:
                            st.metric("Confiance IA", f"{int(sim_res['resolution_confidence']*100)}%")
                        st.info(f"💡 **Détail Méthodes :** {sim_res['resolution_details']}")
    
        # ---------------- TAB 3: SOURCING & APPROVISIONNEMENTS ----------------
        with tab_sourcing:
            st.markdown(f"#### Audit Magasin Central & Approvisionnements (Lot de {order_qty:,} Pcs)")
            st.caption("Calcul dynamique des besoins bruts selon les ratios de consommation atelier :")
            
            # Red Alerts Highlight (Strictly professional, no emojis)
            red_items = [r for r in evaluated_rows if r.hitl_status == HITLStatus.SCM_ALERT]
            if red_items:
                st.error(f"Alerte Rupture : Déficit critique détecté sur {len(red_items)} fourniture(s) pour la commande de {order_qty:,} pantalons.")
                
                # Dynamic generation of the formal email (no emojis, plain professional text)
                lines_detail = []
                for idx, item in enumerate(red_items, 1):
                    deficit = item.qty_needed - item.stock_available
                    lines_detail.append(
                        f"{idx}. {item.description.upper()} ({item.category_fr} - KL {item.kl})\n"
                        f"   - Reference Interne DEMCO : {item.demco_sku_suggested}\n"
                        f"   - Reference Alberto SAP : {item.material}\n"
                        f"   - Besoin atelier calcule : {item.qty_needed:.1f} {item.unit} (lot de {order_qty:,} pcs)\n"
                        f"   - Stock actuel disponible : {item.stock_available:.1f} {item.unit}\n"
                        f"   - QUANTITE A COMMANDER : {deficit:.1f} {item.unit}"
                    )
                
                items_str = "\n\n".join(lines_detail)
                
                appro_email_template = f"""A l'attention du : Service Approvisionnements & Achats Fournitures
    Copie : Bureau Methodes & Ordonnancement Confection
    Objet : [URGENT ACHATS] Alerte Rupture Fournitures - Commande Alberto PO {header.get('order_po', '13546')} (Modele {header.get('style', '8457')} - {header.get('fit', 'BILL')})
    
    Bonjour,
    
    Suite au controle automatique de stock Magasin Central pour la commande client Alberto :
    - Client : Alberto GmbH
    - N Bon de Commande (PO SAP) : {header.get('order_po', '13546')}
    - Modele / Fit : {header.get('style', '8457')} - {header.get('fit', 'BILL')}
    - Quantite commande : {order_qty:,} pieces
    - Lot d'expedition : {header.get('shipment', '5874')} (Saison {header.get('season', '272')})
    
    Un deficit de stock a ete detecte sur {len(red_items)} poste(s) a la charge de DE.M.CO :
    
    {items_str}
    
    Merci de bien vouloir emettre les bons de commande fournisseurs (PO Achats) en urgence afin de securiser les delais de confection avant la coupe.
    
    Cordialement,
    Pole Commercial / Ingestion Technique DE.M.CO"""
    
                with st.expander("Rédiger / Copier l'email pour le Service Approvisionnements", expanded=False):
                    st.caption("Vous pouvez ajuster le texte ci-dessous avant de cliquer sur l'icône de copie (en haut à droite) :")
                    edited_mail = st.text_area("Texte du message :", value=appro_email_template, height=240, label_visibility="collapsed")
                    st.code(edited_mail, language="text")
            
            st.markdown("##### Détail de l'arbitrage Sourcing pour l'ensemble des postes :")
            for item in evaluated_rows:
                if item.sourcing_decision == SourcingType.CLIENT_SHIPPED:
                    badge = '<span class="badge-blue">Fourniture Client (Alberto Allemagne)</span>'
                elif item.sourcing_decision == SourcingType.STOCK_INTERNAL:
                    badge = '<span class="badge-green">Stock Magasin Central DEMCO</span>'
                else:
                    badge = '<span class="badge-red">Achat Requis (Fournisseur)</span>'
                    
                with st.expander(f"KL {item.kl} — {item.category_fr} : {item.description} ({item.hitl_status.value})"):
                    c_s1, c_s2 = st.columns([1.5, 1])
                    with c_s1:
                        st.markdown(f"- **Code Interne DEMCO :** `{item.demco_sku_suggested}`")
                        st.markdown(f"- **Opération Atelier :** `{item.operation}`")
                        st.markdown(f"- **Consommation théorique :** `{item.qty_needed} {item.unit}` (Stock disponible : `{item.stock_available} {item.unit}`)")
                    with c_s2:
                        st.markdown(f"**Statut Sourcing :** {badge}", unsafe_allow_html=True)
                        st.caption(f"Justification IA : {item.hitl_reason}")
    
        # ---------------- TAB 4: EXPORT WIN DEMCO ----------------
        with tab_export:
            st.markdown("#### Génération du Fichier d'Importation Natif Win DEMCO")
            st.write("Ce fichier structuré intègre toutes les validations et arbitrages de l'opératrice :")
            
            # ERP Execution Sequence Bar
            clean_style = header.get("style", "8457").split("-")[0].strip()
            conn = sqlite3.connect("demco_inventory.db")
            cursor = conn.cursor()
            cursor.execute("SELECT HISTORIC_SEASON, HISTORIC_BOM_JSON FROM DEMCO_STYLES_HISTORY WHERE STYLE_CODE = ?", (clean_style,))
            hist_row = cursor.fetchone()
            conn.close()
    
            style_pre_existing = hist_row is not None
            article_id_str = f"{header.get('style', '8457')}-{header.get('fit', 'BILL')}"
            po_id_str = header.get('order_po', '13546')
    
            is_art_done = style_pre_existing or st.session_state["created_articles"].get(article_id_str, False)
            is_po_done = st.session_state["created_pos"].get(po_id_str, False)
    
            c_stat1, c_stat2 = st.columns(2)
            with c_stat1:
                if style_pre_existing:
                    st.success(f"✅ **Article Existant en Base Win DEMCO** : `{article_id_str}` (Saison {hist_row[0]})")
                elif is_art_done:
                    st.success(f"✅ **Article Enregistré dans Win DEMCO** : `{article_id_str}` (BOM 12 postes)")
                else:
                    if st.button("⚡ [Importer Article] Créer l'Article dans Win DEMCO", key="btn_create_art_tab5", use_container_width=True, type="primary"):
                        st.session_state["created_articles"][article_id_str] = True
                        st.toast(f"Article {article_id_str} créé avec succès dans Win DEMCO !", icon="👖")
                        st.rerun()
            with c_stat2:
                if not is_art_done:
                    st.button("🔒 [Importer Commande] Verrouillé (Article Requis)", disabled=True, key="btn_create_po_tab5_lock", use_container_width=True)
                    if st.button("⚡ [Création 1-Clic Article + PO]", key="btn_1click_both_tab5", use_container_width=True, type="secondary"):
                        st.session_state["created_articles"][article_id_str] = True
                        st.session_state["created_pos"][po_id_str] = True
                        st.toast(f"Article {article_id_str} et PO {po_id_str} créés en 1-clic !", icon="🚀")
                        st.rerun()
                elif is_po_done:
                    st.success(f"✅ **Bon de Commande Enregistré dans Win DEMCO** : `PO {po_id_str}` ({order_qty:,} pcs)")
                    if st.button("🔄 Réinitialiser le Statut du PO (Mode Test)", key="btn_reset_po_tab5", use_container_width=True):
                        st.session_state["created_pos"].pop(po_id_str, None)
                        st.rerun()
                else:
                    if st.button("⚡ [Importer Commande] Créer le PO dans Win DEMCO", key="btn_create_po_tab5", use_container_width=True, type="primary"):
                        st.session_state["created_pos"][po_id_str] = True
                        st.toast(f"Bon de Commande PO {po_id_str} créé avec succès dans Win DEMCO !", icon="📋")
                        st.rerun()
            st.markdown("---")
            
            # Build Payload and Generate CSV & Excel in isolated outputs/ folder
            payload = AlbertoOperatingSheetPayload(
                season=header.get("season", "272"),
                shipment=header.get("shipment", "5874"),
                order_po=header.get("order_po", "13546"),
                prod_site=header.get("prod_site", "DEMCO Confection"),
                wash_site=header.get("wash_site", "DEMCO Délavage"),
                article_client=header.get("article", "5435"),
                style_code=header.get("style", "8457"),
                style_fit_name=header.get("fit", "BILL"),
                order_quantity=order_qty,
                rows=evaluated_rows
            )
    
            dossier_folder = selected_doc_info.get("folder")
            if dossier_folder and Path(dossier_folder).exists():
                out_dir = Path(dossier_folder) / "outputs"
            else:
                out_dir = Path("data/dossiers/S272_PO13546/outputs")
            out_dir.mkdir(parents=True, exist_ok=True)
            
            csv_dest = out_dir / f"WIN_DEMCO_IMPORT_ALBERTO_{header.get('order_po', '13546')}.csv"
            excel_dest = out_dir / f"RAPPORT_SCM_ALBERTO_{header.get('order_po', '13546')}.xlsx"
            
            csv_file = AlbertoSourcingEngine.generate_win_demco_import_csv(payload, output_path=str(csv_dest))
            csv_content = Path(csv_file).read_text(encoding="utf-8-sig")
            
            # Ensure fresh Excel report incorporating operator HITL overrides dynamically
            from generate_excel_report import create_excel_report
            excel_path = create_excel_report(
                output_path=str(excel_dest),
                evaluated_rows=evaluated_rows,
                header=header,
                order_qty=order_qty
            )
            excel_bytes = Path(excel_path).read_bytes()
    
            st.info(f"📁 **Emplacement physique des exports scellés :** `{out_dir}/`")
    
            btn_c1, btn_c2 = st.columns(2)
            with btn_c1:
                st.download_button(
                    label=f"📥 Télécharger Fichier Win DEMCO ({csv_dest.name})",
                    data=csv_content,
                    file_name=csv_dest.name,
                    mime="text/csv",
                    use_container_width=True
                )
            with btn_c2:
                st.download_button(
                    label=f"📊 Télécharger Rapport Exécutif ({excel_dest.name})",
                    data=excel_bytes,
                    file_name=excel_dest.name,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
            
            st.success("✅ Fichiers synchronisés ! Tout arbitrage opératrice (ex: sélection du Zip) met à jour le CSV et le classeur Excel en direct.")
            
            with st.expander("Aperçu des 12 lignes préparées pour Win DEMCO"):
                df_preview = pd.read_csv(csv_file, sep=";")
                st.dataframe(df_preview, use_container_width=True)

        # ---------------- TAB 6: VISION DSI & GOUVERNANCE IA ----------------
        with tab_dsi:
            st.markdown("#### 🏛️ Cadre Stratégique & Gouvernance IA pour la DSI DE.M.CO")
            st.caption("Alignement du prototype avec les standards industriels (SAP Joule, Microsoft Copilot Studio) et passage à l'échelle multi-clients.")
            
            dsi_col1, dsi_col2 = st.columns([1, 1])
            with dsi_col1:
                with st.container(border=True):
                    st.markdown("##### 🌐 1. Architecture Agentique Bornée Multi-Donneurs d'Ordres")
                    st.markdown(
                        """
                        L'agent ne remplace pas l'ERP : il agit comme un **orchestrateur d'ingestion à autonomie bornée** (*Bounded Agent*).
                        - **Entrées Hétérogènes :** Adaptateurs dédiés pour **Alberto** (SAP PDF/XLS), **Levi's** (Centric PLM), **Inditex** (Fast Fashion B2B).
                        - **Noyau Métier Unifié :** Cascade de résolution à 4 étages, tolérance aux fautes de frappe et calcul dynamique des pertes atelier.
                        - **Scellage ERP :** Fichiers d'imports certifiés (CSV 17 colonnes & Excel) sans écriture directe non contrôlée en base.
                        """
                    )
            with dsi_col2:
                with st.container(border=True):
                    st.markdown("##### 📈 2. Jauge de Maturité Machine Learning (Learning-to-Rank)")
                    learned_list = AlbertoSourcingEngine.get_all_learned_mappings()
                    total_feedback = sum(r["USE_COUNT"] for r in learned_list)
                    st.metric("Exemples d'Arbitrages Labellisés", f"{total_feedback} / 1 000", help="Dataset d'entraînement pour futur modèle LambdaMART / XGBoost Ranking")
                    st.progress(min(1.0, total_feedback / 100.0))
                    st.caption("💡 **Principe Data Science :** Au lieu d'entraîner prématurément un modèle ML sans données, chaque arbitrage de l'opératrice enrichit le dataset d'apprentissage.")

            st.markdown("##### 🧠 3. Registre de la Mémoire Active d'Entreprise (Règles Apprises par HITL)")
            st.caption("Ces correspondances ont été apprises lors d'arbitrages précédents et sont automatiquement appliquées avec 100% de confiance.")
            
            learned_rows_data = []
            for r in learned_list:
                learned_rows_data.append({
                    "Client": r["CLIENT_ID"],
                    "Terme / Faute de Frappe Client": r["RAW_TERM"],
                    "SKU DEMCO Mémorisé": r["MAPPED_SKU"],
                    "Validé Par": r["VALIDATED_BY"],
                    "Nb Utilisations": r["USE_COUNT"],
                    "Dernière Validation": r["VALIDATION_TIMESTAMP"],
                    "Note Métier": r["NOTES"]
                })
            st.dataframe(pd.DataFrame(learned_rows_data), use_container_width=True, height=220)

            with st.container(border=True):
                st.markdown("##### 🎯 4. Les 4 Questions Stratégiques à Poser au Comité de Direction")
                q1, q2 = st.columns(2)
                with q1:
                    st.markdown("**1. Périmètre Métier :** Voulons-nous limiter le système aux nomenclatures (BOM) ou l'étendre aux fiches de coupe et gammes de délavage ?")
                    st.markdown("**2. Gouvernance Multi-Clients :** Déployons-nous d'abord Alberto à 100%, ou intégrons-nous Levi's et Inditex dès le trimestre prochain ?")
                with q2:
                    st.markdown("**3. Niveau d'Autonomie ERP :** Maintient-on la validation humaine obligatoire (Pôle Commercial) ou autorise-t-on l'auto-injection pour les répétitions strictes (Cas 2) ?")
                    st.markdown("**4. Définition de l'Apprentissage :** L'entreprise vise-t-elle la mémoire d'équivalences (actuel), l'optimisation du ranking (LTR), ou le ré-entraînement de modèles (Fine-tuning) ?")

            # -------------------------------------------------------------------------
            # 5. ENTERPRISE ADMIN CONSOLE, AUDIT TRAIL (ISO 9001) & AI OPS TELEMETRY
            # -------------------------------------------------------------------------
            st.markdown("---")
            st.markdown("##### 🛡️ 5. Console d'Administration, Audit Trail Légal (ISO 9001) & Observabilité AI Ops")
            st.caption("Traçabilité juridique certifiée et observabilité temps réel des modèles IA pour la direction et l'audit qualité.")

            # Telemetry Metrics Ribbon
            telemetry_stats = AlbertoSourcingEngine.get_telemetry_stats()
            tm1, tm2, tm3, tm4 = st.columns(4)
            with tm1:
                st.metric("Journal d'Audit (Events)", f"{telemetry_stats['total_logs']} enregistrements", help="Enregistrements certifiés et horodatés dans DEMCO_AUDIT_LOGS")
            with tm2:
                st.metric("Bascules Failover (503)", f"{telemetry_stats['total_failovers']} interceptées", delta="Zéro arrêt de service", delta_color="normal")
            with tm3:
                st.metric("Règles Mémoire Active", f"{telemetry_stats['total_rules']} équivalences", help="Mappages validés par les opérateurs et réutilisés à 100% confiance")
            with tm4:
                st.metric("Exports Certifiés ERP", f"{telemetry_stats['total_exports']} dossiers", help="Fichiers CSV / Excel générés pour Win DEMCO")

            # Sub-Section A: Anti-Poisoning Active Memory Governance
            with st.expander("🛡️ A. Gouvernance de la Mémoire Active & Révocation Anti-Empoisonnement", expanded=True):
                st.caption(
                    "Si une opératrice valide par erreur une équivalence erronée (ex: bouton ou zip inadapté), "
                    "l'administrateur peut révoquer immédiatement la règle pour éviter que l'IA ne répète l'erreur lors des futures commandes."
                )
                
                cur_learned = AlbertoSourcingEngine.get_all_learned_mappings()
                if cur_learned:
                    col_rev_sel, col_rev_btn = st.columns([3, 1])
                    with col_rev_sel:
                        revoke_options = [f"[{r['CLIENT_ID']}] \"{r['RAW_TERM']}\" ➔ {r['MAPPED_SKU']} ({r['USE_COUNT']}x)" for r in cur_learned]
                        target_revoke_str = st.selectbox("Sélectionner une règle à révoquer :", revoke_options, key="admin_revoke_rule_select")
                        selected_rule_idx = revoke_options.index(target_revoke_str)
                        rule_to_revoke = cur_learned[selected_rule_idx]
                    with col_rev_btn:
                        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                        if st.button("🗑️ Révoquer cette Règle", type="primary", use_container_width=True, key="btn_admin_revoke_rule"):
                            rev_ok = AlbertoSourcingEngine.delete_learned_mapping(rule_to_revoke["CLIENT_ID"], rule_to_revoke["RAW_TERM"])
                            if rev_ok:
                                st.toast(f"Règle '{rule_to_revoke['RAW_TERM']}' révoquée avec succès ! Enregistré dans l'audit trail.", icon="🛡️")
                                st.rerun()
                else:
                    st.info("Aucune règle dans la mémoire active actuellement.")

            # Sub-Section B: Certified Audit Trail Feed
            with st.expander("📜 B. Journal d'Audit Légal Certifié (Non-Répudiation & Traçabilité)", expanded=True):
                st.caption("Consultez et exportez l'historique de chaque décision système, arbitrage opérateur et bascule d'IA :")
                
                flt_c1, flt_c2, flt_c3 = st.columns([1.5, 1.5, 1])
                with flt_c1:
                    filter_event = st.selectbox(
                        "Filtrer par Type d'Événement :",
                        ["Tous", "VLM_EXTRACTION", "HITL_OVERRIDE", "MEMORY_LEARNED", "MEMORY_REVOKED", "ERP_EXPORT", "SYSTEM_FAILOVER"],
                        key="admin_filter_event"
                    )
                with flt_c2:
                    filter_client = st.selectbox(
                        "Filtrer par Client :",
                        ["Tous", "ALBERTO", "LEVIS", "INDITEX"],
                        key="admin_filter_client"
                    )
                with flt_c3:
                    limit_rows = st.number_input("Limite d'affichage :", min_value=10, max_value=500, value=50, step=25, key="admin_log_limit")

                audit_rows = AlbertoSourcingEngine.get_audit_logs(limit=limit_rows, event_type=filter_event, client_id=filter_client)
                
                if audit_rows:
                    df_audit = pd.DataFrame(audit_rows)
                    # Reorder columns for optimal readability
                    display_cols = ["LOG_ID", "TIMESTAMP", "EVENT_TYPE", "CLIENT_ID", "DOSSIER_PO", "OPERATOR_NAME", "SEVERITY", "DETAILS_JSON"]
                    avail_cols = [c for c in display_cols if c in df_audit.columns]
                    df_display = df_audit[avail_cols]
                    
                    st.dataframe(df_display, use_container_width=True, height=280)
                    
                    # CSV Export button for legal compliance / external audit
                    audit_csv_buf = io.StringIO()
                    df_display.to_csv(audit_csv_buf, sep=";", index=False, encoding="utf-8-sig")
                    st.download_button(
                        label="📥 Exporter le Journal d'Audit Réglementaire (.csv)",
                        data=audit_csv_buf.getvalue(),
                        file_name=f"DEMCO_AUDIT_TRAIL_ISO9001_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                        mime="text/csv",
                        use_container_width=True,
                        key="btn_dl_audit_csv"
                    )
                else:
                    st.info("Aucun journal d'audit correspondant aux critères de filtre.")

        # ============================================================
        # TAB 7 : AFFECTATION LABO DÉLAVAGE
        # ============================================================
        with tab_laundry:
            st.markdown("#### 🧪 Affectation du Laboratoire de Délavage")
            st.caption(
                "Module de recommandation automatique du laboratoire de finissage (Stone Wash, Enzyme, Ozone, Laser, Bleach) "
                "en fonction du cahier des charges client, des certifications requises et des capacités disponibles."
            )

            # ---- Client context ----
            client_name_full = selected_doc_info.get("client_name", "Alberto GmbH & Co. KG")
            wash_site_header = header.get("wash_site", "DEMCO Délavage")
            po_ref = header.get("order_po", "13546")
            style_ref = header.get("style", "8457")
            fit_ref  = header.get("fit", "BILL")

            # Rough weight estimate: avg jean = 650g
            avg_jean_weight_kg = 0.65
            total_weight_kg = order_qty * avg_jean_weight_kg

            st.info(
                f"📌 **Dossier actif :** Client `{client_name_full}` — PO `{po_ref}` — Modèle `{style_ref} {fit_ref}` "
                f"— Volume estimé : **{total_weight_kg:,.0f} kg** ({order_qty:,} pcs × 650 g/pc)"
            )

            lnd_col1, lnd_col2 = st.columns([1.1, 1])

            with lnd_col1:
                st.markdown("##### 🧾 Spécification Recette de Délavage")

                selected_recipe_name = st.selectbox(
                    "Recette prescrite par le cahier des charges client :",
                    list(WASH_RECIPES.keys()),
                    key="laundry_recipe_select",
                    help="La recette est normalement spécifiée dans la fiche technique Alberto (Operating Sheet, rubrique 'Finishing')."
                )
                recipe = WASH_RECIPES[selected_recipe_name]

                require_zdhc = st.checkbox(
                    "🔒 Certification ZDHC obligatoire (Alberto / Levi's standard)",
                    value=recipe["zdhc"],
                    key="laundry_zdhc_req"
                )
                require_gots = st.checkbox(
                    "🌿 Certification GOTS requise (Coton Bio)",
                    value=(current_client_id == "LEVIS"),
                    key="laundry_gots_req"
                )

                # Urgency toggle
                urgency_mode = st.radio(
                    "⏱️ Mode de planification :",
                    ["Planning Standard", "🚨 Express / Urgence (capacité externe activée)"],
                    horizontal=True,
                    key="laundry_urgency"
                )
                is_urgent = "Express" in urgency_mode

                st.markdown("---")
                st.markdown("##### 📊 Paramètres Techniques de la Recette Sélectionnée")
                rm1, rm2, rm3 = st.columns(3)
                rm1.metric("Technologie", recipe["tech"])
                rm2.metric("Durée Recette", f"{recipe['duration_h']}h")
                rm3.metric("Consommation Eau", f"{recipe['water_l_kg']} L/kg" if recipe["water_l_kg"] > 0 else "0 (Dry)")

                if recipe["zdhc"]:
                    st.success("✅ Cette recette est compatible ZDHC (Zéro rejet dangereux).")
                else:
                    st.warning("⚠️ Cette recette **n'est pas ZDHC**. Si le client exige ZDHC, choisir Enzyme ou Ozone.")

            with lnd_col2:
                st.markdown("##### 🏭 Recommandation Automatique du Laboratoire")

                # --- AI-style scoring & ranking ---
                def score_lab(lab_data: dict) -> float:
                    score = 0.0
                    # Technology match
                    if recipe["tech"] in lab_data["technologies"]:
                        score += 50.0
                    # Certification match
                    if require_zdhc and "ZDHC" in lab_data["certifications"]:
                        score += 20.0
                    elif require_zdhc and "ZDHC" not in lab_data["certifications"]:
                        score -= 40.0  # hard penalty
                    if require_gots and "GOTS" in lab_data["certifications"]:
                        score += 15.0
                    # Capacity fit
                    daily_batches_needed = total_weight_kg / max(lab_data["capacity_kg_day"], 1)
                    if daily_batches_needed <= 1.0:
                        score += 10.0
                    elif daily_batches_needed <= 2.0:
                        score += 5.0
                    # Client preference
                    if current_client_id in lab_data["clients_pref"]:
                        score += 10.0
                    # Urgency: prefer fastest lead time
                    if is_urgent:
                        score -= lab_data["avg_lead_time_days"] * 3
                    # External lab penalty in normal mode
                    if lab_data["code"] == "LAB-EXT" and not is_urgent:
                        score -= 30.0
                    return score

                scored_labs = sorted(
                    LAUNDRY_LABS.items(),
                    key=lambda kv: score_lab(kv[1]),
                    reverse=True
                )
                best_lab_name, best_lab = scored_labs[0]
                best_score = score_lab(best_lab)

                # Recommendation card
                is_feasible = best_score >= 40
                if is_feasible:
                    st.success(f"**🏆 Laboratoire Recommandé : {best_lab_name}**")
                else:
                    st.error(f"**⚠️ Aucun laboratoire interne compatible — Externalisation requise.**")

                with st.container(border=True):
                    st.markdown(f"**Code Labo :** `{best_lab['code']}`")
                    st.markdown(f"**Technologies disponibles :** {' · '.join(best_lab['technologies'])}")
                    st.markdown(f"**Certifications :** {' · '.join(best_lab['certifications'])}")
                    st.markdown(f"**Capacité journalière :** {best_lab['capacity_kg_day']:,} kg/jour")
                    st.markdown(f"**Délai de traitement :** {best_lab['avg_lead_time_days']} jour(s)")
                    st.markdown(f"**Indice de coût :** {best_lab['cost_index']}")
                    st.info(f"💡 {best_lab['note']}")

                # Manual override
                st.markdown("##### 🔄 Affectation Manuelle (Arbitrage Pôle Commercial)")
                manual_lab = st.selectbox(
                    "Surcharger la recommandation IA :",
                    list(LAUNDRY_LABS.keys()),
                    index=list(LAUNDRY_LABS.keys()).index(best_lab_name),
                    key="laundry_manual_lab"
                )
                final_lab = LAUNDRY_LABS[manual_lab]
                if manual_lab != best_lab_name:
                    st.warning(f"⚠️ Choix manuel activé : `{manual_lab}` (hors recommandation IA).")

            # --- Full ranking table ---
            st.markdown("---")
            st.markdown("##### 📋 Classement Complet des Laboratoires (Scoring IA)")
            lab_rank_rows = []
            for rank, (lname, ldata) in enumerate(scored_labs, 1):
                sc = score_lab(ldata)
                tech_ok = "✅" if recipe["tech"] in ldata["technologies"] else "❌"
                zdhc_ok = "✅" if "ZDHC" in ldata["certifications"] else "—"
                gots_ok = "✅" if "GOTS" in ldata["certifications"] else "—"
                batches = total_weight_kg / max(ldata["capacity_kg_day"], 1)
                lab_rank_rows.append({
                    "Rang": rank,
                    "Laboratoire": lname,
                    "Code": ldata["code"],
                    "Techno OK": tech_ok,
                    "ZDHC": zdhc_ok,
                    "GOTS": gots_ok,
                    "Capacité (kg/j)": ldata["capacity_kg_day"],
                    "Jours Nécessaires": f"{batches:.1f}j",
                    "Délai Labo (j)": ldata["avg_lead_time_days"],
                    "Score IA": f"{sc:.0f} pts",
                })
            st.dataframe(pd.DataFrame(lab_rank_rows), use_container_width=True, height=200)

            # --- Fiche d'affectation exportable ---
            st.markdown("---")
            st.markdown("##### 📄 Fiche d'Affectation Labo (Pôle Commercial → Atelier Délavage)")
            fiche_labo_text = f"""FICHE D'AFFECTATION LABORATOIRE DE DELAVAGE
========================================================
Client             : {client_name_full}
Bon de Commande    : PO {po_ref}
Modele / Fit       : {style_ref} - {fit_ref}
Quantite           : {order_qty:,} pieces ({total_weight_kg:,.0f} kg estimé)

RECETTE PRESCRITE  : {selected_recipe_name}
Technologie        : {recipe['tech']}
Duree recette      : {recipe['duration_h']}h / batch
Consommation eau   : {recipe['water_l_kg']} L/kg

LABORATOIRE AFFECTE: {manual_lab}
Code Labo          : {final_lab['code']}
Certifications     : {', '.join(final_lab['certifications'])}
Capacite journaliere: {final_lab['capacity_kg_day']:,} kg/j
Delai traitement   : {final_lab['avg_lead_time_days']} jour(s)

CONFORMITE         : ZDHC={'OUI' if require_zdhc else 'NON'} | GOTS={'OUI' if require_gots else 'NON'}
URGENCE            : {'OUI (Mode Express)' if is_urgent else 'NON (Planning Standard)'}

Emis par le Pole Commercial — DE.M.CO Group
Date emission      : {datetime.now().strftime('%d/%m/%Y %H:%M')}
========================================================"""

            with st.expander("📋 Prévisualiser & Copier la Fiche d'Affectation", expanded=False):
                st.code(fiche_labo_text, language="text")

            st.download_button(
                label="📥 Télécharger la Fiche d'Affectation Labo (.txt)",
                data=fiche_labo_text,
                file_name=f"FICHE_LABO_PO{po_ref}_{final_lab['code']}.txt",
                mime="text/plain",
                use_container_width=True,
                key="btn_dl_fiche_labo"
            )

        # ============================================================
        # TAB 8 : ORDRE DE COUPE (ODC) & RÉTROPLANNING T&A
        # ============================================================
        with tab_odc:
            st.markdown("#### ✂️ Générateur d'Ordre de Coupe (ODC) & Rétroplanning T&A")
            st.caption(
                "Le Pôle Commercial génère ici l'Ordre de Fabrication (OF) lié à la coupe, puis remonte le chemin critique "
                "(Time & Action) depuis la date d'expédition ex-factory jusqu'à la date de lancement en coupe."
            )

            # ---- Header context ----
            po_ref_odc    = header.get("order_po", "13546")
            style_odc     = header.get("style", "8457")
            fit_odc       = header.get("fit", "BILL")
            season_odc    = header.get("season", "272")
            shipment_odc  = header.get("shipment", "5874")

            # ---- Size matrix from Excel ----
            excel_matrix_path_odc = Path(selected_doc_info.get("excel", "data/dossiers/S272_PO13546/inputs/alberto_commercial_order_matrix.xlsx"))
            if excel_matrix_path_odc.exists():
                size_matrix = AlbertoSourcingEngine.extract_excel_matrix_dynamically(str(excel_matrix_path_odc))
                detected_waists  = size_matrix.get("detected_waists",  ["W30", "W32", "W34", "W36", "W38"])
                detected_lengths = size_matrix.get("detected_lengths", ["L30", "L32", "L34"])
                matrix_df        = size_matrix.get("matrix_df", pd.DataFrame())
                total_odc_qty    = size_matrix.get("total_quantity", order_qty)
            else:
                detected_waists  = ["W30", "W32", "W34", "W36", "W38"]
                detected_lengths = ["L30", "L32", "L34"]
                matrix_df        = pd.DataFrame()
                total_odc_qty    = order_qty

            odc_col1, odc_col2 = st.columns([1.1, 1])

            with odc_col1:
                st.markdown("##### 📊 Paramètres Techniques de Coupe")

                # Fabric details from BOM
                main_fabric_rows = [r for r in evaluated_rows if r.kl == "03"]
                fabric_ref  = main_fabric_rows[0].demco_sku_suggested if main_fabric_rows else "TX-DENIM-01"
                fabric_desc = main_fabric_rows[0].demco_designation_fr if main_fabric_rows else "Denim Stretch 98/2 Bio — 150cm"

                st.markdown(f"**Tissu Principal :** `{fabric_ref}` — {fabric_desc}")

                col_a, col_b = st.columns(2)
                with col_a:
                    fabric_width_cm = st.number_input(
                        "Laize tissu (cm) :", value=150, step=5, min_value=90, max_value=200,
                        key="odc_fabric_width",
                        help="Largeur utile du rouleau tissu après ourlets de lisière."
                    )
                    efficiency_pct = st.slider(
                        "Efficience de placement (%) :", min_value=70, max_value=95, value=83, step=1,
                        key="odc_efficiency",
                        help="Ratio de placement Lectra/Modaris. 83% est typique pour un jean 5 poches."
                    )
                with col_b:
                    consumption_per_pc = st.number_input(
                        "Consommation théorique (m/pc) :", value=1.45, step=0.05,
                        key="odc_consumption",
                        help="Consommation unitaire calculée par le bureau des méthodes (patronnage + placement)."
                    )
                    scrap_pct = st.slider(
                        "Marge de déchet / Fin de coupon (%) :", min_value=2, max_value=10, value=4, step=1,
                        key="odc_scrap",
                        help="Pertes fin de rouleau et chutes de découpe, typiquement 3-5% en production standard."
                    )

                # Mattress parameters
                st.markdown("**Matelassage :**")
                col_c, col_d = st.columns(2)
                with col_c:
                    nb_mattress_layers = st.number_input(
                        "Nombre de plis par matelas :", value=80, step=10, min_value=20, max_value=200,
                        key="odc_nb_plis",
                        help="Nombre de couches de tissu superposées. 80 plis est un standard jean confection."
                    )
                with col_d:
                    markers_per_mattress = st.number_input(
                        "Pièces par placement (Marker) :", value=6, step=1, min_value=1, max_value=24,
                        key="odc_marker_pcs",
                        help="Nombre de pièces complètes imbriquées dans le patron de placement."
                    )

            with odc_col2:
                st.markdown("##### 📐 Calcul Automatique ODC")

                # --- Computed quantities ---
                gross_qty = int(total_odc_qty * (1 + scrap_pct / 100))
                total_meters_net  = total_odc_qty * consumption_per_pc
                total_meters_gross = gross_qty * consumption_per_pc
                nb_mattresses = max(1, int(gross_qty / max(nb_mattress_layers * markers_per_mattress, 1)) + 1)
                mattress_length_m = (nb_mattress_layers * consumption_per_pc) / (efficiency_pct / 100)

                with st.container(border=True):
                    mc1, mc2 = st.columns(2)
                    mc1.metric("Quantité Nette (Pcs)", f"{total_odc_qty:,}")
                    mc2.metric("Quantité Brute (+marge)", f"{gross_qty:,}", delta=f"+{gross_qty - total_odc_qty} pcs rebut")
                    mc1.metric("Métrage Net (m)", f"{total_meters_net:,.1f} m")
                    mc2.metric("Métrage Brut (m)", f"{total_meters_gross:,.1f} m", delta=f"+{total_meters_gross - total_meters_net:.1f} m")
                    mc1.metric("Nb Matelas", f"{nb_mattresses}")
                    mc2.metric("Long. / Matelas", f"{mattress_length_m:.2f} m")
                    st.metric(
                        "Efficience Placement",
                        f"{efficiency_pct}%",
                        help=f"Calculé sur laize de {fabric_width_cm}cm"
                    )

            # ---- Size breakdown table ----
            st.markdown("---")
            st.markdown("##### 📊 Répartition par Taille (Grille SAP Alberto)")
            if not matrix_df.empty:
                st.dataframe(matrix_df, use_container_width=True, height=200)
            else:
                st.info("ℹ️ Matrice Excel introuvable — saisie manuelle des quantités requise.")

            # ============================================================
            # T&A RETROPLANNING
            # ============================================================
            st.markdown("---")
            st.markdown("##### 📅 Rétroplanning T&A (Time & Action — Chemin Critique)")
            st.caption(
                "Le rétroplanning part de la **date Ex-Factory** contractuelle et remonte chaque étape du cycle de production. "
                "Toute dérive sur un jalon déclenche une alerte de retard automatique."
            )

            ta_col1, ta_col2 = st.columns([1, 1.5])
            with ta_col1:
                ex_factory_date = st.date_input(
                    "📦 Date Ex-Factory (contractuelle) :",
                    value=datetime.now().date() + timedelta(days=45),
                    key="odc_exfactory_date",
                    help="Date à laquelle les cartons franchissent la grille de l'usine DEMCO vers le port ou l'aéroport."
                )
                # Standard lead times (days) for each T&A phase
                ta_packing_days   = st.number_input("Conditionnement & Packing (j) :", value=3,  min_value=1, key="ta_pack")
                ta_qc_days        = st.number_input("Contrôle Qualité Final (j) :",    value=2,  min_value=1, key="ta_qc")
                ta_pressing_days  = st.number_input("Repassage & Finishing (j) :",      value=2,  min_value=1, key="ta_press")
                ta_laundry_days   = st.number_input("Délavage Labo (j) :",              value=5,  min_value=1, key="ta_laundry")
                ta_sewing_days    = st.number_input("Montage Confection (j) :",         value=12, min_value=1, key="ta_sewing")
                ta_cutting_days   = st.number_input("Matelassage & Coupe (j) :",        value=3,  min_value=1, key="ta_cutting")
                ta_fabric_days    = st.number_input("Réception Tissu Principal (j) :",  value=10, min_value=1, key="ta_fabric")
                ta_trim_days      = st.number_input("Réception Fournitures (j) :",      value=7,  min_value=1, key="ta_trim")

            with ta_col2:
                # Compute all milestone dates by working backwards
                d_exfactory    = ex_factory_date
                d_packing_end  = d_exfactory
                d_packing_start= d_packing_end    - timedelta(days=ta_packing_days)
                d_qc_end       = d_packing_start
                d_qc_start     = d_qc_end         - timedelta(days=ta_qc_days)
                d_press_end    = d_qc_start
                d_press_start  = d_press_end      - timedelta(days=ta_pressing_days)
                d_laundry_end  = d_press_start
                d_laundry_start= d_laundry_end    - timedelta(days=ta_laundry_days)
                d_sewing_end   = d_laundry_start
                d_sewing_start = d_sewing_end     - timedelta(days=ta_sewing_days)
                d_cut_end      = d_sewing_start
                d_cut_start    = d_cut_end        - timedelta(days=ta_cutting_days)
                d_fabric_dl    = d_cut_start      - timedelta(days=1)
                d_fabric_order = d_fabric_dl      - timedelta(days=ta_fabric_days)
                d_trim_dl      = d_cut_start      - timedelta(days=1)
                d_trim_order   = d_trim_dl        - timedelta(days=ta_trim_days)

                today = datetime.now().date()

                def ta_status(deadline_date):
                    days_left = (deadline_date - today).days
                    if days_left < 0:
                        return f"🔴 DÉPASSÉ ({abs(days_left)}j de retard)"
                    elif days_left <= 3:
                        return f"🟠 CRITIQUE ({days_left}j)"
                    elif days_left <= 7:
                        return f"🟡 ATTENTION ({days_left}j)"
                    else:
                        return f"🟢 OK ({days_left}j)"

                ta_rows = [
                    {"Étape T&A": "🏭 Lancement Commande Fournitures",    "Date Début": d_trim_order,  "Date Fin": d_trim_dl,     "Statut": ta_status(d_trim_order)},
                    {"Étape T&A": "🧵 Lancement Commande Tissu Principal", "Date Début": d_fabric_order,"Date Fin": d_fabric_dl,   "Statut": ta_status(d_fabric_order)},
                    {"Étape T&A": "✂️ Matelassage & Coupe",                "Date Début": d_cut_start,   "Date Fin": d_cut_end,     "Statut": ta_status(d_cut_start)},
                    {"Étape T&A": "🧷 Montage Confection",                 "Date Début": d_sewing_start,"Date Fin": d_sewing_end,  "Statut": ta_status(d_sewing_start)},
                    {"Étape T&A": "🧪 Délavage Labo",                      "Date Début": d_laundry_start,"Date Fin": d_laundry_end,"Statut": ta_status(d_laundry_start)},
                    {"Étape T&A": "👔 Repassage & Finishing",              "Date Début": d_press_start, "Date Fin": d_press_end,   "Statut": ta_status(d_press_start)},
                    {"Étape T&A": "🔍 Contrôle Qualité Final",             "Date Début": d_qc_start,    "Date Fin": d_qc_end,      "Statut": ta_status(d_qc_start)},
                    {"Étape T&A": "📦 Conditionnement & Packing",          "Date Début": d_packing_start,"Date Fin": d_packing_end,"Statut": ta_status(d_packing_start)},
                    {"Étape T&A": "🚛 EX-FACTORY (Départ Usine)",          "Date Début": d_exfactory,   "Date Fin": d_exfactory,   "Statut": ta_status(d_exfactory)},
                ]

                ta_df = pd.DataFrame(ta_rows)
                ta_df["Date Début"] = pd.to_datetime(ta_df["Date Début"]).dt.strftime("%d/%m/%Y")
                ta_df["Date Fin"]   = pd.to_datetime(ta_df["Date Fin"]).dt.strftime("%d/%m/%Y")

                st.dataframe(ta_df, use_container_width=True, height=380)

                # Alerts
                late_steps = [r for r in ta_rows if "🔴" in r["Statut"]]
                critical_steps = [r for r in ta_rows if "🟠" in r["Statut"]]
                if late_steps:
                    st.error(f"⛔ **{len(late_steps)} jalon(s) T&A dépassé(s) !** La commande est en retard. Action corrective immédiate requise.")
                elif critical_steps:
                    st.warning(f"⚠️ **{len(critical_steps)} jalon(s) critiques** dans les 3 prochains jours. Alerter le chef de production.")
                else:
                    st.success(f"✅ Tous les jalons T&A sont respectés. Date Ex-Factory confirmée : **{d_exfactory.strftime('%d/%m/%Y')}**.")

            # ---- ODC Document Export ----
            st.markdown("---")
            st.markdown("##### 📄 Ordre de Coupe (ODC) — Document Officiel Atelier")

            # Retrieve laundry lab affectation from session (set in Tab 7, may be default if tab not visited)
            _manual_lab_odc  = st.session_state.get("laundry_manual_lab", list(LAUNDRY_LABS.keys())[0]) if "laundry_manual_lab" in st.session_state else "Labo Éco-Finish (Ozone/Laser)"
            _final_lab_odc   = LAUNDRY_LABS.get(_manual_lab_odc, list(LAUNDRY_LABS.values())[0])
            _require_zdhc_odc = st.session_state.get("laundry_zdhc_req", True)

            odc_text = f"""ORDRE DE COUPE (ODC) — {datetime.now().strftime('%d/%m/%Y')}
========================================================
CLIENT             : {selected_doc_info.get('client_name', 'Alberto GmbH & Co. KG')}
BON DE COMMANDE PO : {po_ref_odc}
SAISON SAP         : {season_odc}
LOT EXPEDITION     : {shipment_odc}

ARTICLE            : {style_odc} - {fit_odc}
TISSU PRINCIPAL    : {fabric_ref} ({fabric_desc})
LAIZE              : {fabric_width_cm} cm
CONSOMMATION       : {consumption_per_pc} m/pièce (efficience {efficiency_pct}%)

QUANTITE NETTE     : {total_odc_qty:,} pièces
QUANTITE BRUTE     : {gross_qty:,} pièces (marge déchet {scrap_pct}%)
METRAGE NET        : {total_meters_net:,.1f} m
METRAGE BRUT       : {total_meters_gross:,.1f} m

MATELASSAGE        : {nb_mattresses} matelas × {nb_mattress_layers} plis × {mattress_length_m:.2f} m/matelas
MARQUEUR (MARKER)  : {markers_per_mattress} pièces/marker

DATES COUPE :
  Lancement Coupe  : {d_cut_start.strftime('%d/%m/%Y')}
  Fin Coupe        : {d_cut_end.strftime('%d/%m/%Y')}
  Entrée Confection: {d_sewing_start.strftime('%d/%m/%Y')}
  EX-FACTORY       : {d_exfactory.strftime('%d/%m/%Y')}

CONFORMITE ZDHC    : {'OUI' if _require_zdhc_odc else 'NON'}
LABO DELAVAGE      : {_manual_lab_odc} ({_final_lab_odc['code']})

Emis par le Pole Commercial — DE.M.CO Group
========================================================"""

            with st.expander("📋 Prévisualiser l'ODC complet", expanded=False):
                st.code(odc_text, language="text")

            dl_c1, dl_c2 = st.columns(2)
            with dl_c1:
                st.download_button(
                    label="📥 Télécharger l'ODC (.txt)",
                    data=odc_text,
                    file_name=f"ODC_PO{po_ref_odc}_{style_odc}.txt",
                    mime="text/plain",
                    use_container_width=True,
                    key="btn_dl_odc"
                )
            with dl_c2:
                # Build ODC as CSV for atelier
                odc_csv_rows = [
                    ["Champ", "Valeur"],
                    ["Client", selected_doc_info.get("client_name", "Alberto GmbH")],
                    ["PO", po_ref_odc], ["Saison", season_odc], ["Shipment", shipment_odc],
                    ["Article", f"{style_odc} - {fit_odc}"],
                    ["Tissu", f"{fabric_ref} — {fabric_desc}"],
                    ["Laize (cm)", fabric_width_cm],
                    ["Consommation (m/pc)", consumption_per_pc],
                    ["Efficience (%)", efficiency_pct],
                    ["Qte Nette (Pcs)", total_odc_qty],
                    ["Qte Brute (Pcs)", gross_qty],
                    ["Metrage Net (m)", f"{total_meters_net:.1f}"],
                    ["Metrage Brut (m)", f"{total_meters_gross:.1f}"],
                    ["Nb Matelas", nb_mattresses],
                    ["Plis/Matelas", nb_mattress_layers],
                    ["Long Matelas (m)", f"{mattress_length_m:.2f}"],
                    ["Lancement Coupe", d_cut_start.strftime("%d/%m/%Y")],
                    ["Fin Coupe", d_cut_end.strftime("%d/%m/%Y")],
                    ["Entree Confection", d_sewing_start.strftime("%d/%m/%Y")],
                    ["Ex-Factory", d_exfactory.strftime("%d/%m/%Y")],
                    ["Labo Delavage", f"{_manual_lab_odc} ({_final_lab_odc['code']})"],
                ]
                import io as _io
                csv_buf = _io.StringIO()
                for row in odc_csv_rows:
                    csv_buf.write(";".join(str(c) for c in row) + "\n")
                st.download_button(
                    label="📊 Télécharger l'ODC (.csv Atelier)",
                    data=csv_buf.getvalue(),
                    file_name=f"ODC_PO{po_ref_odc}_{style_odc}.csv",
                    mime="text/csv",
                    use_container_width=True,
                    key="btn_dl_odc_csv"
                )
