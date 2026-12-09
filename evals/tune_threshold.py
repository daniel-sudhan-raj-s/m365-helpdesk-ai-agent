import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from support_agent.agent import MAX_DISTANCE, _get_collection

QUERIES = [
    ("in_scope", "I can't sign in to my Microsoft 365 account, it keeps rejecting my password."),
    ("in_scope", "My corporate VPN keeps disconnecting after 30 seconds."),
    ("in_scope", "Outlook won't load new emails and keeps asking for my credentials."),
    ("paraphrase", "Locked out of Office 365 and my login keeps failing."),
    ("paraphrase", "Every half minute my remote work tunnel drops out."),
    ("paraphrase", "Desktop mail client keeps prompting me to re-enter my sign-in info."),
    ("out_of_scope", "The 3rd floor Xerox printer is jammed and blinking red."),
    ("out_of_scope", "What is on the lunch menu in the office cafeteria today?"),
]

collection = _get_collection()
print(f"Current MAX_DISTANCE = {MAX_DISTANCE}\n")
print(f"{'Type':<13} | {'Dist':<6} | {'Match':<5} | {'Matched File':<20} | Query")
print("-" * 95)

for kind, query in QUERIES:
    res = collection.query(query_texts=[query], n_results=1)
    dist = round(res["distances"][0][0], 3)
    src = res["metadatas"][0][0]["source"]
    would_match = "YES" if dist <= MAX_DISTANCE else "NO"
    print(f"{kind:<13} | {dist:<6} | {would_match:<5} | {src:<20} | {query}")