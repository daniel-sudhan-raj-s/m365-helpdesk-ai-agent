from support_agent.agent import search_knowledge_base

tests = ["vpn not connecting", "forgot password reset","outlook not syncing","printer jammed"]

for q in tests:
    result = search_knowledge_base(q)
    sources =[a["source"] for a in result.get("articles",[])]
    print(f"{q:25} -> {result['status']:10} {sources}")