"""
Smoke test for the local vision model (Ollama + Qwen3-VL 4B Instruct).
Replaces the former OpenRouter test (qwen/qwen3-vl-30b-a3b-instruct).

Run from the Prototype/ folder:
    python scripts/test_ollama_qwen.py
    python scripts/test_ollama_qwen.py data/dossiers/S273_PO14100/inputs/alberto_operating_sheet_9250.pdf

Uses the same environment variables as app.py:
    OLLAMA_BASE_URL (default http://localhost:11434)
    OLLAMA_VISION_MODEL (default qwen3-vl:4b-instruct)
    OLLAMA_TIMEOUT_S (default 300), OLLAMA_NUM_CTX (default 16384)
"""
import base64
import json
import os
import sys
import time

import fitz  # PyMuPDF
import requests

BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
MODEL = os.environ.get("OLLAMA_VISION_MODEL", "qwen3-vl:4b-instruct")
TIMEOUT_S = int(os.environ.get("OLLAMA_TIMEOUT_S", "300"))
NUM_CTX = int(os.environ.get("OLLAMA_NUM_CTX", "16384"))
DEFAULT_PDF = "data/dossiers/S272_PO13546/inputs/alberto_operating_sheet_8457.pdf"

PROMPT = """
You are a technical data extraction agent for textile manufacturing at DE.M.CO.
Extract information from this Operating Sheet image.
Return STRICT JSON with two keys:
1. "header": object with keys: season, shipment, order_po, prod_site, wash_site, article, style, fit
2. "rows": array of objects with keys: kl, gr, material, description, dim, colour, operation
"""


def check_server() -> bool:
    try:
        resp = requests.get(f"{BASE_URL}/api/tags", timeout=3)
        resp.raise_for_status()
    except requests.exceptions.RequestException as err:
        print(f"[FAIL] Ollama unreachable at {BASE_URL}: {err}")
        print("       Start the Ollama app or run `ollama serve`.")
        return False
    names = [m.get("name", "") for m in resp.json().get("models", [])]
    wanted = MODEL if ":" in MODEL else f"{MODEL}:latest"
    if wanted not in names:
        print(f"[FAIL] Model {MODEL} not installed. Run: ollama pull {MODEL}")
        print(f"       Installed models: {', '.join(names) or 'none'}")
        return False
    print(f"[OK]   Ollama reachable at {BASE_URL}, model {MODEL} installed")
    return True


def extract(pdf_path: str) -> None:
    page = fitz.open(pdf_path)[0]
    img_b64 = base64.b64encode(page.get_pixmap(dpi=150).tobytes("png")).decode("utf-8")
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": PROMPT, "images": [img_b64]}],
        "format": "json",
        "stream": False,
        "options": {"temperature": 0, "num_ctx": NUM_CTX},
    }
    print(f"[..]   Sending page 1 of {pdf_path} (first call also loads the model, it can take a while)")
    t0 = time.time()
    resp = requests.post(f"{BASE_URL}/api/chat", json=payload, timeout=TIMEOUT_S)
    elapsed = time.time() - t0
    if resp.status_code != 200:
        print(f"[FAIL] HTTP {resp.status_code}: {resp.text[:300]}")
        return
    content = resp.json().get("message", {}).get("content", "")
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        print(f"[FAIL] Answer is not valid JSON ({elapsed:.1f}s):\n{content[:500]}")
        return
    rows = data.get("rows", [])
    print(f"[OK]   Answer in {elapsed:.1f}s: header={data.get('header')} | {len(rows)} BOM rows")
    for r in rows[:5]:
        print(f"       KL {r.get('kl')} | {r.get('material')} | {r.get('description')}")


if __name__ == "__main__":
    if check_server():
        extract(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PDF)
