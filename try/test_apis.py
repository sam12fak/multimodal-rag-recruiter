import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from resume_search.llm_clients import call_groq, call_gemini

print("Testing Groq Default:")
res = call_groq("Hello")
print(res)

print("\nTesting Groq Mixtral:")
res = call_groq("Hello", model_name="mixtral-8x7b-32768")
print(res)

print("\nTesting Gemini Default:")
res = call_gemini("Hello")
print(res)
