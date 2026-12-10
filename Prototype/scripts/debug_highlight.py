import fitz
import json
from pathlib import Path

doc = fitz.open("data/alberto_operating_sheet_8457.pdf")
page = doc[0]
print("--- PAGE TEXT ---")
text = page.get_text()
print(text[:800])
print("-----------------")

data = json.loads(Path("data/extracted_alberto_gemini.json").read_text(encoding="utf-8"))
for r in data.get("rows", []):
    desc = r.get("description", "")
    term = desc.split(";")[0].strip()
    rects = page.search_for(term)
    print(f"Term: '{term}' -> Rects: {len(rects)}")
    if not rects:
        # try searching individual words or material
        mat = r.get("material", "")
        rects_mat = page.search_for(mat)
        print(f"   Fallback to material '{mat}' -> Rects: {len(rects_mat)}")
