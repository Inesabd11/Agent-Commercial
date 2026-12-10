"""
Checks that the Google Gemini API key is found and accepted by Google.

Run from the Prototype/ folder:
    python scripts/test_gemini_key.py

The key is looked up exactly like app.py does:
    1. environment variable GEMINI_API_KEY (or GOOGLE_API_KEY)
    2. Prototype/.env, then the project root .env
    3. Prototype/Gemini api key/api.txt
The key itself is never printed, only its first and last 4 characters.
"""
import os
from pathlib import Path

from google import genai

PROTOTYPE_DIR = Path(__file__).resolve().parent.parent
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash-lite")
KEY_VARS = ("GEMINI_API_KEY", "GOOGLE_API_KEY")


def read_dotenv(path: Path) -> dict:
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            name, value = line.split("=", 1)
            values[name.strip().removeprefix("export ").strip()] = value.strip().strip('"').strip("'").strip()
    return values


def find_key():
    for var in KEY_VARS:
        if os.environ.get(var, "").strip():
            return os.environ[var].strip(), f"environment variable {var}"
    for env_path in (PROTOTYPE_DIR / ".env", PROTOTYPE_DIR.parent / ".env"):
        if env_path.exists():
            values = read_dotenv(env_path)
            for var in KEY_VARS:
                if values.get(var):
                    return values[var], str(env_path)
    key_file = PROTOTYPE_DIR / "Gemini api key" / "api.txt"
    if key_file.exists():
        for line in key_file.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                return line, str(key_file)
    return None, None


if __name__ == "__main__":
    key, source = find_key()
    if not key:
        print("[FAIL] No key found. Add a line GEMINI_API_KEY=... to the .env file at the project root.")
        raise SystemExit(1)
    kind = "Auth key (AQ.)" if key.startswith("AQ.") else ("Standard key (AIza)" if key.startswith("AIza") else "unknown format")
    print(f"[OK]   Key found in {source}: {key[:4]}...{key[-4:]} ({len(key)} characters, {kind})")
    try:
        client = genai.Client(api_key=key)  # keep a reference: the SDK closes an unreferenced client
        reply = client.models.generate_content(model=MODEL, contents="Reply with the single word OK.")
        print(f"[OK]   Google accepted the key. {MODEL} replied: {(reply.text or '').strip()[:40]}")
    except Exception as err:
        text = str(err).replace(key, "<KEY>")
        print(f"[FAIL] Google rejected the request with {MODEL}:\n       {text[:400]}")
        if "ACCESS_TOKEN_TYPE_UNSUPPORTED" in text or "OAuth 2" in text:
            print("       -> The AQ. key is refused for this account. Create a new key in Google AI Studio,")
            print("          or in the Google Cloud console restricted to the Gemini API, and paste it in .env.")
        elif "API_KEY_INVALID" in text or "API key not valid" in text:
            print("       -> The key is wrong or revoked. Generate a new one in Google AI Studio.")
        elif "NOT_FOUND" in text:
            print("       -> Model not available for this key. Try: set GEMINI_MODEL=gemini-3.8-flash-lite")
        elif "PERMISSION_DENIED" in text:
            print("       -> Enable the Generative Language API on the key's Google Cloud project.")
        elif "RESOURCE_EXHAUSTED" in text or "429" in text:
            print("       -> The key works but the quota is used up. Wait or enable billing.")
        raise SystemExit(1)
