import fitz
from pathlib import Path
from google import genai
from google.genai import types
import json
import time

def main():
    key = Path("Gemini api key/api.txt").read_text(encoding="utf-8").strip()
    client = genai.Client(api_key=key)

    doc = fitz.open("data/500983_wElwOnLHp7SX3BaSOcuXSA0Uf.pdf")
    page14 = doc[13]
    pix = page14.get_pixmap(dpi=150)
    img_bytes = pix.tobytes("png")

    prompt = """
    Extract the Bill of Materials (BOM) table from this image.
    Return a clean JSON array with each item containing:
    - component_name: name of component (e.g. Denim, Pocketing, Logo Tack Button, Snap Top, 4-Hole button, YKK Closed Ended Jean Zipper, Button Hole Elastic, Leg Sewing Thread, Pocket Sewing Thread, Top Stitching Thread, etc.)
    - category: one of 'Tissu', 'Doublure', 'Accessoires', 'Fournitures'
    - fiber_content_material: material/composition
    - color_name: color details and Pantone codes
    - size_width: size / width details
    - uom: Unit of Measure (YD, PC, Spool)
    - quantity: numeric or string quantity
    - confidence: float score between 0.85 and 0.99
    - erp_sku_suggested: realistic DEMCO ERP code (e.g. TIS-DEN-99CO-01, DOUB-PES-58, BTN-SHK-30L-AB, FERM-ECL-YKK-45, FIL-T60-GOLD)
    Only return valid JSON array.
    """

    for attempt in range(3):
        try:
            print(f"Extraction attempt {attempt+1}...")
            resp = client.models.generate_content(
                model="gemini-3.8-flash-lite",
                contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), prompt],
                config=types.GenerateContentConfig(response_mime_type="application/json")
            )
            data = json.loads(resp.text)
            Path("cache_bom.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
            print(f"Successfully saved {len(data)} BOM items to cache_bom.json!")
            return
        except Exception as e:
            print(f"Error: {e}, waiting 4 seconds before retry...")
            time.sleep(4)

if __name__ == "__main__":
    main()
