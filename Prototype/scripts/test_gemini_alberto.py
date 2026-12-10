import fitz
from pathlib import Path
from google import genai
from google.genai import types
import json

def test_alberto():
    key = Path("Gemini api key/api.txt").read_text(encoding="utf-8").strip()
    client = genai.Client(api_key=key)

    doc = fitz.open("data/alberto_operating_sheet_8457.pdf")
    page = doc[0]
    pix = page.get_pixmap(dpi=150)
    img_bytes = pix.tobytes("png")

    prompt = """
    Analyze this Alberto Operating Sheet image.
    Extract:
    1. Header metadata: season, shipment, order_po, prod_site, wash_site, article, style, fit
    2. Table rows with exact columns:
       - kl: 2-digit class (e.g. 03, 10, 20, 40, 50, 60, 70)
       - gr: group code
       - material: material ID (e.g. 1281, 1528, 4151, etc.)
       - description: full description text
       - dim: dimension/width/length in mm or cm (number, 0 if null)
       - colour: colour code
       - operation: assembly or stitching operation (or empty string if none)
       - confidence: float between 0.0 and 1.0 based on visual clarity and completeness
    
    Return strict JSON matching this structure:
    {
      "header": {
        "season": "272",
        "shipment": "5874",
        "order_po": "13546",
        "prod_site": "DEMCO",
        "wash_site": "DEMCO",
        "article": "5435",
        "style": "8457",
        "fit": "BILL"
      },
      "rows": [
        {
          "kl": "03",
          "gr": "02",
          "material": "1281",
          "description": "Organic Denim",
          "dim": 0,
          "colour": "0005",
          "operation": "...",
          "confidence": 0.98
        }
      ]
    }
    """

    print("Sending Alberto Operating Sheet to Gemini 3.8 Flash...")
    resp = client.models.generate_content(
        model="gemini-3.8-flash-lite",
        contents=[
            types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
            prompt
        ],
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )

    data = json.loads(resp.text)
    print("Header extracted:", data.get("header"))
    print(f"Extracted {len(data.get('rows', []))} rows.")
    for idx, r in enumerate(data.get("rows", [])):
        print(f"[{idx+1}] KL {r.get('kl')} | Mat: {r.get('material')} | {r.get('description')} | Conf: {r.get('confidence')}")

    Path("data/extracted_alberto_gemini.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("Saved to data/extracted_alberto_gemini.json")

if __name__ == "__main__":
    test_alberto()
