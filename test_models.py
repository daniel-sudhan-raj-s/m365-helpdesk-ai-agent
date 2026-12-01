from dotenv import load_dotenv
from google import genai

load_dotenv("support_agent/.env")
client = genai.Client()

models = ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.7-flash", "gemini-3.8-flash"]

for m in models:
    try:
        r = client.models.generate_content(model=m, contents="Reply with just OK")
        print(f"{m:20} -> WORKS: {r.text.strip()}")
    except Exception as e:
        print(f"{m:20} -> FAILED: {str(e)[:70]}")
