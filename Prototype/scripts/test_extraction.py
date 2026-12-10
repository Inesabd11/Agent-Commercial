import fitz
from pathlib import Path
from google import genai
from google.genai import types
import json

def main():
    key = Path("Gemini api key/api.txt").read_text(encoding="utf-8").strip()
    client = genai.Client(api_key=key)

    doc = fitz.open("data/500983_wElwOnLHp7SX3BaSOcuXSA0Uf.pdf")
    # Page 14 is index 13 (BOM)
    page14 = doc[13]
    pix = page14.get_pixmap(dpi=150)
    img_bytes = pix.tobytes("png")

    prompt = """
    Extract the Bill of Materials (BOM) table from this image.
    Return a clean JSON array with each item containing:
    - component_name
    - fiber_content_material
    - color_name
    - size_width
    - uom
    - quantity
    Only return valid JSON array.
    """

    print("Sending page 14 (BOM) to Gemini 3.8 Flash...")
    resp = client.models.generate_content(
        model="gemini-3.8-flash-lite",
        contents=[
            types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
            prompt
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        )
    )

    data = json.loads(resp.text)
    print(f"Extracted {len(data)} BOM items successfully!\n")
    print(json.dumps(data[:3], indent=2))

if __name__ == "__main__":
    main()
