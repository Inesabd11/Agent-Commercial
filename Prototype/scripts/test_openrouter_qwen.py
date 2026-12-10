import requests
from pathlib import Path
import json

def test_openrouter():
    key = Path("Gemini api key/openrouterapi.txt").read_text(encoding="utf-8").strip()
    
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json"
    }
    
    prompt = """
    You are an expert textile ERP ingestion engine.
    Translate this German SAP BOM item into clean JSON:
    KL: 20, GR: 01, Material: 2101, Description: metallic zipper 14 cm, Dim: 14, Colour: 0247, Operation: fly closure.
    
    Output JSON with:
    - category_fr
    - component_name_fr
    - demco_sku_suggested
    - operation_fr
    """
    
    payload = {
        "model": "qwen/qwen3-vl-30b-a3b-instruct",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 800,
        "response_format": {"type": "json_object"}
    }
    
    print("Testing OpenRouter with max_tokens: 800...")
    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    print("Status code:", resp.status_code)
    if resp.status_code == 200:
        data = resp.json()
        print("Model Reply:")
        print(data['choices'][0]['message']['content'])
    else:
        print("Error:", resp.text)

if __name__ == "__main__":
    test_openrouter()
