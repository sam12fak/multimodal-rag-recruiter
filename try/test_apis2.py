import os
import sys
import requests
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from resume_search.llm_clients import call_groq, call_gemini

models_to_test = [
    "llama-3.1-8b-instant",
    "llama-3.3-70b-versatile",
    "gemma2-9b-it",
    "mixtral-8x7b-32768"
]

print("Testing Groq Models:")
for m in models_to_test:
    res = call_groq("Hello", model_name=m)
    print(f"{m}: {'OK' if res['ok'] else res['error']}")
    if not res['ok']:
        # to get full error body
        try:
            from resume_search.config import GROQ_API_URL, GROQ_API_KEY
            resp = requests.post(
                GROQ_API_URL,
                headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
                json={"model": m, "messages": [{"role": "user", "content": "Hello"}], "temperature": 0.2},
            )
            print(f"  {resp.text}")
        except Exception as e:
            pass

print("\nTesting Gemini 1.5 Flash:")
import resume_search.config
resume_search.config.GEMINI_MODEL = "gemini-1.5-flash"
res = call_gemini("Hello")
print(f"gemini-1.5-flash: {'OK' if res['ok'] else res['error']}")
