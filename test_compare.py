from support_agent.agent import search_knowledge_base_keyword, _get_collection

tests = [
    "vpn not connecting",
    "forgot password reset",
    "outlook not syncing",
    "printer jammed",
    "i can't log in to my account",
    "my emails are not updating",
    "cannot connect from home",
]

collection = _get_collection()

for q in tests:
    kw = search_knowledge_base_keyword(q)
    kw_sources = [a["source"] for a in kw.get("articles", [])]
    res = collection.query(query_texts=[q], n_results=2)
    chroma = [(m["source"], round(d, 3)) for m, d in zip(res["metadatas"][0], res["distances"][0])]
    print(f"\nQuery: {q}")
    print(f"  keyword: {kw_sources}")
    print(f"  chroma : {chroma}")
