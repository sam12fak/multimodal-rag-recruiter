import re

text = '{ "revised_score": 55, "response": "While I agree with The Analyst and The Mentor that Alex is an exceptionally strong candidate for a'

sum_m = re.search(r'"?summary"?\s*:\s*"?(.*?)(?="\s*,\s*"\w+"\s*:|"\s*\}|"?\s*$)', text, re.IGNORECASE | re.DOTALL)
if sum_m:
    print("SUMMARY MATCHED: ", repr(sum_m.group(1)))
else:
    print("SUMMARY NO MATCH")

resp_m = re.search(r'"?response"?\s*:\s*"?(.*?)(?="\s*,\s*"\w+"\s*:|"\s*\}|"?\s*$)', text, re.IGNORECASE | re.DOTALL)
if resp_m:
    print("RESPONSE MATCHED: ", repr(resp_m.group(1)))
else:
    print("RESPONSE NO MATCH")
