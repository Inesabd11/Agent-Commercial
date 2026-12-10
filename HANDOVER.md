# DE.M.CO Agent-Commercial — Colleague Handover & Engineering Guide 👖🤖

> **A comprehensive onboarding, architectural breakdown, and quickstart guide for engineers collaborating on or taking over the DE.M.CO Bounded Agent platform.**

---

## 📌 Table of Contents

1. [Executive Summary & Industrial Context](#1-executive-summary--industrial-context)
2. [What "AI" Actually Exists in this Prototype](#2-what-ai-actually-exists-in-this-prototype)
3. [What is Deterministic Python (and Why It Shouldn't Be AI)](#3-what-is-deterministic-python-and-why-it-shouldnt-be-ai)
4. [Tour of the 8-Tab Operator Cockpit](#4-tour-of-the-8-tab-operator-cockpit)
5. [Quickstart & 3-Minute Installation Guide](#5-quickstart--3-minute-installation-guide)
6. [Codebase Map: Where to Touch What](#6-codebase-map-where-to-touch-what)
7. [Enterprise Testing & Verification](#7-enterprise-testing--verification)
8. [Recommended Next Engineering Steps](#8-recommended-next-engineering-steps)

---

## 1. Executive Summary & Industrial Context

### Who is DE.M.CO?
**DE.M.CO Group** (Moknine / Monastir, Tunisia — 4,000+ employees) is one of the largest Euro-Mediterranean full-package garment and denim manufacturers. They produce finished, dyed, distressed, and packaged garments for global apparel brands:
* **Alberto GmbH & Co. KG** (Germany): High-precision SAP technical spec sheets (*Operating Sheets* in German) + size breakdown matrices ($W \times L$).
* **Levi Strauss & Co.** (USA / EU): Centric PLM tech packs, heavy-weight Cone Mills denim, vintage copper rivets, arcuate embroidery.
* **Inditex / Zara Man** (Spain): Fast Fashion express replenishment (10-day cycles), super-stretch denim, QR-coded ZDHC chemical compliance.

### What Does the *Pôle Commercial* Actually Do?
The team in the *Pôle Commercial* are **not sales representatives** (they do not do phone prospecting). They are **Production Merchandisers / Order Coordinators** (*Chefs de Produit / Gestionnaires de Commandes*). 

Every day, they handle:
1. **Intake of foreign client dossiers**: Receiving complex PDFs (often in German, English, or Spanish) and size breakdown spreadsheets.
2. **ERP Data Entry (*Saisie au kilomètre*)**: Manually typing model codes, 10–15 Bill of Materials lines (*nomenclature BOM*), and 30+ size cells into **Win DEMCO** (DEMCO's enterprise ERP).
3. **Trim & SCM Qualification**: Checking whether client trims match the 30,000 items in DEMCO's central warehouse (*magasin central*), or if procurement must buy missing zippers, threads, or buttons.
4. **Cutting Dispatch (*Ordre de Coupe - ODC*)**: Calculating gross fabric meterage ($m/\text{pc} \times \text{volume} \times (1 + \text{perte})$) and issuing cutting tickets to the cutting room (*salle de coupe*).
5. **Laundry Lab Routing (*Affectation Délavage*)**: Selecting the right internal washing lab (Eco-Finish, Déla 1, Déla 2) according to chemical certifications (**ZDHC, GOTS, OEKO-TEX**) and machine drum capacities.
6. **Time & Action Retroplanning (*Chemin Critique T&A*)**: Counting backward from the non-negotiable **Ex-Factory shipping date** (*date départ usine*) to ensure cutting, sewing, and washing finish before freight departure.

**The Bottleneck:** This manual process took **2 to 4 hours per order**. This prototype collapses it down to **under 2 minutes** with Human-in-the-Loop supervision.

---

## 2. What "AI" Actually Exists in this Prototype

When management or a DSI says *"We want an AI Agent"*, they often imagine a sci-fi bot. In real industrial engineering, **this prototype implements a state-of-the-art "Compound AI System" (Berkeley / Databricks architecture)** combining specialized AI models with deterministic guardrails.

Here is the exact breakdown of the AI components in this repository:

### 👁️ A. Multimodal Foundation Document AI (VLM)
* **What it does:** Extracts structured technical Bill of Materials (*nomenclature BOM*) and header metadata directly from scanned/digital multi-page PDFs without template coordinates or fragile OCR (Tesseract).
* **Models used:**
  * **Primary:** `Google Gemini 3.8 Flash Multimodal` via the modern `google-genai` SDK.
  * **Secondary / Failover:** `Qwen3-VL 4B Instruct` (`qwen3-vl:4b-instruct`) running **locally** through Ollama. No API key, and the client documents never leave the machine.
* **Code location:** `Prototype/app.py` (`load_alberto_data()`, `extract_vision_gemini()`, `extract_vision_ollama()`, `check_ollama_status()`).

### ⚡ B. High-Availability AI Ops & Live Failover Cascade
* **What it does:** Industrial production cannot tolerate API outages. When Google Gemini experiences high-demand spikes (**HTTP 503 UNAVAILABLE** or rate limits), the engine catches the exception in real time and automatically fails over to the local Qwen3-VL 4B model served by Ollama. If all external networks fail, it gracefully falls back to sealed disk cache with an explanatory notice.
* **Code location:** `Prototype/app.py` lines 330–370.

### 🔤 C. 4-Stage Cross-Lingual Entity Resolution (NLP & Fuzzy Matching)
* **What it does:** Automatically maps foreign technical client descriptions (German: *"Taschenfutter"*, *"Bundvlies"*, *"Reißverschluss"*; Spanish: *"Bolsillo de sarga"*; English: *"Pocket lining"*) to DEMCO's internal 30,000 SKUs.
* **The 4 Stages:**
  * **Stage 0 (Active Memory):** Instant match from verified historical operator decisions (`DEMCO_LEARNED_MAPPINGS`) with 100% confidence.
  * **Stage 1 (Direct Reference):** Exact match on client material codes.
  * **Stage 2 (Multilingual Synonyms Dictionary):** Technical textile vocabulary matching across German, French, English, and Spanish.
  * **Stage 3 (Semantic & Levenshtein Typo Tolerance):** Token overlap, normalized string similarity, and category inference for unseen variants or misspelled inputs.
* **Code location:** `Prototype/alberto_engine.py` (`AlbertoSourcingEngine.resolve_entity()`).

### 📊 D. Learning-to-Rank (LTR) Candidate Scoring
* **What it does:** When multiple candidate SKUs exist in the warehouse, the system calculates a 5-dimensional feature vector for each candidate:
  $$S_{\text{rank}}(q, c) = 0.35 f_{\text{text}} + 0.25 f_{\text{dim}} + 0.20 f_{\text{cat}} + 0.10 f_{\text{col}} + 0.10 f_{\text{freq}}$$
  * $f_{\text{text}}$: Levenshtein & token overlap ratio $\in [0, 1]$.
  * $f_{\text{dim}}$: Exact physical dimension match ($1.0$ or $0.0$).
  * $f_{\text{cat}}$: Functional taxonomy agreement ($1.0$).
  * $f_{\text{col}}$: Color code and nuance concordance ($0.85$ to $1.0$).
  * $f_{\text{freq}}$: Usage frequency from active memory $\in [0, 1]$.
* **Why it matters:** It provides explainable candidate ranking today, while logging labeled examples to train a full **LambdaMART / XGBoost Ranking** model in Phase 2.
* **Code location:** `Prototype/alberto_engine.py` (`compute_candidate_ltr_features()`).

### 🧠 E. Active Learning & Closed-Loop Memory
* **What it does:** Whenever an operator resolves an ambiguous item in the UI and clicks **`[💾 Mémoriser cette équivalence]`**, the decision is stored in `DEMCO_LEARNED_MAPPINGS`. On the very next order, that term is resolved automatically with the **`🧠 AUTO (Mémoire)`** badge.
* **Code location:** `Prototype/alberto_engine.py` (`save_learned_mapping()`, `query_learned_mapping()`).

---

## 3. What is Deterministic Python (and Why It Shouldn't Be AI)

A common mistake in junior AI projects is using an LLM for tasks that **must be deterministic**. In this platform, the following operations are deliberately hardcoded in standard Python:

1. **SCM & Loss Mathematics**:
   $$\text{Métrage Brut} = \text{Volume Commande} \times \text{Consommation Unitaire} \times (1 + \text{Marge Perte})$$
   *Why not an LLM?* LLMs make rounding and arithmetic errors. Python `float` arithmetic is exact, runs in $0.0001\text{ ms}$, and costs zero tokens.
2. **Cutting Mattress Calculations (*Matelassage*)**:
   $$\text{Nb Matelas} = \left\lceil \frac{\text{Quantité Brute}}{\text{Plis} \times \text{Pièces/Marker}} \right\rceil$$
3. **Database Stock Verification**: Direct SQL queries (`SELECT STOCK_DISPONIBLE FROM DEMCO_INVENTORY`) prevent database hallucinations.
4. **Certified Win DEMCO CSV/Excel Generation**: Strict 17-column formatting compliant with ERP ingestion schemas.

---

## 4. Tour of the 8-Tab Operator Cockpit

When you launch `app.py`, the user interface on `http://localhost:8501` is divided into two halves:
* **Left Pane**: Interactive High-Resolution Document Reader with Pan & Zoom controls and golden bounding box highlights.
* **Right Pane**: The 8-tab operational cockpit:

| Tab | Title | Purpose |
|---|---|---|
| **Tab 1** | **📥 1. Dépôt & Ingestion PO** | Drop zone for PDF tech pack + Excel size matrix. Manages isolated physical dossier directories (`inputs/` and `outputs/`). |
| **Tab 2** | **📋 2. En-tête & Style Check** | Automatic diffing against historical seasons in `DEMCO_STYLES_HISTORY`. Diagnoses: *Case 1 (New)*, *Case 2 (Repeat)*, *Case 3 (Variant)*, or *Case 4 (Ambiguous)*. |
| **Tab 3** | **🧵 3. Nomenclature & HITL** | Interactive BOM table with visual badges (🟢 Auto, 🟡 Choice, 🔴 SCM Alert). Contains amber Human-in-the-Loop decision cards with LTR feature inspection and 1-click active memory saving. |
| **Tab 4** | **📦 4. SCM & Approvisionnements** | Warehouse audit comparing gross requirements vs available stock. Automatically drafts urgent procurement RFQ emails for missing supplies. |
| **Tab 5** | **🚀 5. Passerelle Win DEMCO** | 1-click generation and download of certified Win DEMCO import files (`[Importer Article]` and `[Importer Commande]`). |
| **Tab 6** | **🏛️ 6. Vision DSI & Gouvernance IA** | Executive dashboard: ML maturity gauge, ISO 9001 audit trail, AI Ops telemetry, and Anti-Poisoning memory revocation. |
| **Tab 7** | **🧪 7. Affectation Labo Délavage** | Multi-attribute scoring engine ranking washing labs (Eco-Finish, Déla 1, Déla 2, External) based on recipe technology, drum capacity, and ZDHC/GOTS compliance. |
| **Tab 8** | **✂️ 8. Ordre de Coupe & T&A** | Computes the cutting order (ODC) parameters (mattress length, pli count, markers) and retroplans the 8-stage Time & Action critical path from the contractual Ex-Factory date. |

---

## 5. Quickstart & 3-Minute Installation Guide

Follow these steps to run the complete platform on your local machine:

### Prerequisites
* **Python 3.11** or **Python 3.12**
* **Git**

### Step 1: Clone the Repository
```bash
git clone https://github.com/derCH/Agent-Commercial.git
cd Agent-Commercial
```

### Step 2: Set Up Virtual Environment
```bash
# On Windows (PowerShell):
python -m venv Prototype/.venv
Prototype\.venv\Scripts\Activate.ps1

# On macOS/Linux:
python3 -m venv Prototype/.venv
source Prototype/.venv/bin/activate
```

### Step 3: Install Dependencies
```bash
cd Prototype
pip install -r requirements.txt
```

### Step 4: Configure the Gemini API Key
Put the key in the `.env` file at the project root (already excluded from Git by `.gitignore`):
```
GEMINI_API_KEY=AQ.your_key_here
```
* Keys created in Google AI Studio now start with `AQ.` (older keys start with `AIza`). Both work.
* `app.py` looks for the key in this order: environment variable `GEMINI_API_KEY` (or `GOOGLE_API_KEY`), `Prototype/.env`, root `.env`, then the legacy file `Prototype/Gemini api key/api.txt`.
* Optional: `GEMINI_MODEL` changes the model (default `gemini-3.8-flash`).
* Check the key: `cd Prototype && python scripts/test_gemini_key.py`, or click **🔌 Tester la clé Gemini** in the sidebar. The sidebar also shows where the key was found (masked).
* No key is needed for the local fallback model (see Step 4b).

*(If you don't have keys, the system still runs 100% offline using the pre-cached extractions in `data/dossiers/`).*

### Step 4b: Install the Local Vision Model (Ollama + Qwen3-VL 4B)
The local model is used directly (sidebar mode "🖥️ qwen3-vl:4b-instruct (Ollama local) (Direct)") or as the automatic fallback when Gemini fails.

1. Install Ollama **0.12.7 or later** (required by Qwen3-VL) from https://ollama.com/download, then start it (the desktop app starts the server; otherwise run `ollama serve`).
2. Download the model (a few GB, once):
   ```bash
   ollama pull qwen3-vl:4b-instruct
   ```
3. Check that it answers on a real Operating Sheet:
   ```bash
   cd Prototype
   python scripts/test_ollama_qwen.py
   ```
4. Optional settings, read by `app.py` at start-up (set them before `streamlit run app.py`):

   | Variable | Default | Purpose |
   |---|---|---|
   | `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server address (change it if the model runs on another PC of the network) |
   | `OLLAMA_VISION_MODEL` | `qwen3-vl:4b-instruct` | Model tag, e.g. `qwen3-vl:8b` for more accuracy if the PC has enough memory |
   | `OLLAMA_TIMEOUT_S` | `300` | Seconds to wait for one page; raise it on a CPU-only PC |
   | `OLLAMA_NUM_CTX` | `16384` | Context window (image tokens + prompt + JSON answer) |
   | `OLLAMA_KEEP_ALIVE` | `10m` | How long the model stays loaded in memory after an extraction |

   Windows PowerShell example: `$env:OLLAMA_TIMEOUT_S = "600"; streamlit run app.py`

The sidebar shows 🟢 when Ollama is reachable and the model is installed, 🔴 with the exact fix otherwise.

### Step 5: Initialize the SQLite Database
```bash
python setup_mock_db.py
```
*Output: Initializes `demco_inventory.db` with 42 items, 3 client profiles, active memory mappings, and audit logs.*

### Step 6: Launch the Cockpit
```bash
streamlit run app.py
```
Open **[http://localhost:8501](http://localhost:8501)** in your browser.

---

## 6. Codebase Map: Where to Touch What

```
Agent-Commercial/
├── Prototype/
│   ├── app.py                     # MAIN UI: Layouts, tabs, interactive PDF reader, session state.
│   ├── alberto_engine.py          # BRAIN: Resolution cascade, LTR scoring, SCM math, audit logger.
│   ├── setup_mock_db.py           # DB SCHEMA: Table definitions & mock warehouse inventory.
│   ├── generate_excel_report.py   # REPORTS: Executive multi-sheet Excel generator with openpyxl.
│   ├── generate_all_mock_dossiers.py # DATASETS: Builds physical folders for all 6 test scenarios.
│   ├── demco_inventory.db         # SQLite DB: Live inventory, history, memory, audit logs.
│   ├── test_app_comprehensive.py  # TEST SUITE: 166 automated end-to-end unit and integration tests.
│   └── data/dossiers/             # SCENARIOS:
│       ├── S272_PO13546/          # Case 1 (Standard Alberto - Bill)
│       ├── S272_PO13800/          # Case 2 (Repeat Strict - Ian)
│       ├── S273_PO14100/          # Case 3 (Variant Season - Chino)
│       ├── S272_PO13690/          # Case 4 (Ambiguous Sourcing - Rob)
│       ├── LEVIS_PO88210/         # Case 5 (Levi Strauss Centric PLM)
│       └── INDITEX_PO55401/       # Case 6 (Inditex Fast Fashion Express)
├── HANDOVER.md                    # This document!
└── README.md                      # Public project repository overview.
```

---

## 7. Enterprise Testing & Verification

The codebase includes an exhaustive test harness covering 13 architectural sections:
```bash
cd Prototype
python test_app_comprehensive.py
```

### What is Tested (166 Tests):
1. **Module & Import Integrity**: Confirms PyMuPDF, Pydantic, Streamlit, and Google GenAI load cleanly.
2. **Database Schema**: Validates columns in `DEMCO_INVENTORY`, `DEMCO_STYLES_HISTORY`, `DEMCO_CLIENTS`, and `DEMCO_AUDIT_LOGS`.
3. **Physical File Integrity**: Confirms input PDFs, Excel matrices, and manifests exist across all 6 dossiers.
4. **Resolution Cascade**: Verifies Stage 0 (Memory), Stage 1 (Direct), Stage 2 (Synonyms), and Stage 3 (Fuzzy).
5. **Learning-to-Rank Features**: Confirms $f_1 \dots f_5$ vectors and composite rank scores calculate properly.
6. **Active Memory Persistence**: Tests saving, querying, and revoking mappings.
7. **ERP File Exports**: Verifies 17-column CSV files and formatted Excel workbooks generate without corruption.
8. **Widget Key Audit**: Verifies zero duplicate keys or post-widget writes in Streamlit.
9. **HTTP Server Health**: Confirms server returns HTTP 200.

---

## 8. Recommended Next Engineering Steps

If you are continuing development on this platform, here are the highest-impact improvements to tackle next:

1. **Local Sentence-Transformers Embeddings (Stage 3 Upgrade)**:
   * Replace the Levenshtein string ratio in Stage 3 with local vector embeddings (`all-MiniLM-L6-v2` or `multilingual-e5-small`) running locally in ONNX Runtime. This will give zero-cost, offline semantic similarity.
2. **LambdaMART / XGBoost Ranking Model (Phase 2 ML)**:
   * Once operators log over 100 interaction records in `DEMCO_LEARNED_MAPPINGS` and `DEMCO_AUDIT_LOGS`, train a supervised `lightgbm.LGBMRanker` model on the collected $f_1 \dots f_5$ vectors.
3. **Win DEMCO Staging API Integration**:
   * Once corporate network credentials and laptop arrive, swap the CSV export step in Tab 5 with direct REST/SOAP endpoint calls to Win DEMCO's staging server.

---

*Authored for DE.M.CO Group — Direction des Systèmes d'Information (DSI).*
