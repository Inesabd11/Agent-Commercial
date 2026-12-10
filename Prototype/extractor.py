import fitz
from pathlib import Path
from google import genai
from google.genai import types
import json

def get_gemini_client():
    key = Path("Gemini api key/api.txt").read_text(encoding="utf-8").strip()
    return genai.Client(api_key=key)

def extract_bom(pdf_path: str = "data/500983_wElwOnLHp7SX3BaSOcuXSA0Uf.pdf", page_index: int = 13):
    client = get_gemini_client()
    doc = fitz.open(pdf_path)
    page = doc[page_index]
    pix = page.get_pixmap(dpi=150)
    img_bytes = pix.tobytes("png")

    prompt = """
    Extract the Bill of Materials (BOM) table from this image.
    Return a clean JSON array with each item containing:
    - component_name: name of the component (e.g. Denim, Pocketing, Logo Tack Button, Snap Top, 4-Hole button, YKK Zipper, Sewing Thread, etc.)
    - category: categorize into 'Tissu', 'Doublure', 'Accessoires', or 'Fournitures'
    - fiber_content_material: material/composition (e.g. 99% Cotton 1% Spandex, Metal, Plastic, 100% Polyester)
    - color_name: color details and pantone numbers
    - size_width: size or width details (e.g. 58/60", 30L, 22L, 4.5YKK, T60)
    - uom: Unit of Measure (YD, PC, Spool, etc.)
    - quantity: quantity per garment or lot
    - confidence: estimated extraction confidence score between 0.85 and 0.99
    Only return valid JSON array.
    """

    resp = client.models.generate_content(
        model="gemini-3.8-flash-lite",
        contents=[
            types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
            prompt
        ],
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )
    return json.loads(resp.text)

def extract_pom_spec(pdf_path: str = "data/500983_wElwOnLHp7SX3BaSOcuXSA0Uf.pdf", page_index: int = 4):
    client = get_gemini_client()
    doc = fitz.open(pdf_path)
    page = doc[page_index]
    pix = page.get_pixmap(dpi=150)
    img_bytes = pix.tobytes("png")

    prompt = """
    Extract the Point of Measure (POM) table and Header metadata from this Garment Spec Sheet.
    Return a clean JSON object with:
    - header:
        - brand_label: e.g. "Gap"
        - style_name: e.g. "Regular Straight Leg Jean"
        - sample_size: e.g. "10 Reg"
        - target_market: e.g. "Mass Market"
        - product_category: e.g. "Denim"
        - date_created: e.g. "October 21, 2012"
    - measurements: list of items, each with:
        - pom_id: numeric or code ID (e.g. "81", "83", "93", "105", etc.)
        - description: measurement name (e.g. "Front Rise", "Back Rise", "Thigh Width", "Knee Width", "Waistband Width", "Inseam", "Outseam", etc.)
        - tolerance: tolerance string (e.g. "+/- 1/8", "+/- 1/4", "+/- 3/8")
        - spec_value: spec measurement (e.g. "1/2", "26", "16 1/2", "26 1/2", "32 1/2")
        - confidence: estimated confidence between 0.85 and 0.99
    Only return valid JSON object.
    """

    resp = client.models.generate_content(
        model="gemini-3.8-flash-lite",
        contents=[
            types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
            prompt
        ],
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )
    return json.loads(resp.text)

if __name__ == "__main__":
    print("Testing POM extraction...")
    pom_data = extract_pom_spec()
    print("Header:", pom_data.get("header"))
    print(f"Extracted {len(pom_data.get('measurements', []))} POM measurements.")
    Path("cache_pom.json").write_text(json.dumps(pom_data, indent=2), encoding="utf-8")
    
    print("Testing BOM extraction...")
    bom_data = extract_bom()
    print(f"Extracted {len(bom_data)} BOM items.")
    Path("cache_bom.json").write_text(json.dumps(bom_data, indent=2), encoding="utf-8")
    print("Cached all data to cache_pom.json and cache_bom.json!")
