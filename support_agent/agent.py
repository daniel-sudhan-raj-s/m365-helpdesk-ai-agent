import chromadb
from pathlib import Path
from google.adk.agents import Agent

# ---------- Sample data (stands in for a real ticketing system) ----------
TICKETS = {
    "INC1001": "Resolved - Outlook password reset completed",
    "INC1002": "In Progress - Teams login issue assigned to L2",
    "INC1003": "Pending - Waiting for user confirmation",
}

KNOWLEDGE_BASE = {
    "outlook": [
        "Close Outlook completely and reopen it.",
        "Check your internet connection and sign in again.",
        "Clear saved passwords in Windows Credential Manager.",
        "Start Outlook in safe mode: press Win + R and type outlook.exe /safe",
    ],
    "teams": [
        "Sign out of Teams and sign back in.",
        "Clear the Teams cache and restart Teams.",
        "Check if Teams works in the browser at teams.microsoft.com.",
    ],
    "onedrive": [
        "Check that OneDrive is running (cloud icon in the taskbar).",
        "Pause syncing and resume it.",
        "Make sure the file name has no unsupported characters.",
    ],
    "password": [
        "Use the self-service password reset portal.",
        "Make sure Caps Lock is off.",
        "If your account is locked, wait 15 minutes or contact IT.",
    ],
    "vpn": [
        "Disconnect and reconnect the VPN.",
        "Check your internet connection first.",
        "Restart the VPN client and your laptop.",
    ],
}


# ---------- Tool 1 ----------
def check_ticket_status(ticket_id: str) -> dict:
    """Returns the current status of an IT support ticket by its ID, like INC1002."""
    status = TICKETS.get(ticket_id.strip().upper())
    if status:
        return {"status": "success", "ticket_id": ticket_id.upper(), "details": status}
    return {"status": "error", "message": f"Ticket {ticket_id} was not found."}


# ---------- Tool 2 ----------
def get_troubleshooting_steps(app_name: str) -> dict:
    """Returns basic troubleshooting steps for an app or issue.
    Supported: outlook, teams, onedrive, password, vpn."""
    steps = KNOWLEDGE_BASE.get(app_name.strip().lower())
    if steps:
        return {"status": "success", "app": app_name, "steps": steps}
    return {
        "status": "error",
        "message": f"No steps found for '{app_name}'.",
        "supported": list(KNOWLEDGE_BASE.keys()),
    }


# ---------- Tool 3 ----------
def create_ticket(issue_summary: str, priority: str) -> dict:
    """Creates a new IT support ticket.
    ONLY call this tool if the user has explicitly stated a priority (Low, Medium, or High).
    NEVER guess, assume, or default the priority—if the user did not state it, ask them first."""
    priority = priority.strip().capitalize()
    if priority not in ("Low", "Medium", "High"):
        return {
            "status": "error",
            "message": "Priority is required and must be Low, Medium, or High.",
        }
    new_id = f"INC{1001 + len(TICKETS)}"
    TICKETS[new_id] = f"New - {issue_summary} (Priority: {priority})"
    return {"status": "success", "ticket_id": new_id, "priority": priority}


# ---------- RAG: Knowledge Base Search Tool ----------
AGENT_DIR = Path(__file__).resolve().parent
KB_LOCATIONS = [AGENT_DIR / "knowledge_base", AGENT_DIR.parent / "knowledge_base"]


def search_knowledge_base_keyword(query: str) -> dict:
    """Searches the company IT knowledge base for help articles about the user's issue.
    Use this tool FIRST for any how-to or troubleshooting question
    (for example VPN, password reset, or Outlook problems).

    Args:
        query: The user's issue in a few words, e.g. "vpn not connecting".

    Returns:
        A dict with a status and the best matching article(s).
    """
    kb_dir = next((p for p in KB_LOCATIONS if p.is_dir()), None)
    if kb_dir is None:
        return {"status": "error", "message": "Knowledge base folder not found."}

    words = [w for w in query.lower().split() if len(w) > 2]
    results = []

    for file in kb_dir.glob("*.txt"):
        text = file.read_text(encoding="utf-8")
        searchable = (file.stem.replace("_", " ") + " " + text).lower()
        score = sum(searchable.count(w) for w in words)
        if score > 0:
            results.append((score, file.name, text))

    if not results:
        return {
            "status": "not_found",
            "message": "No matching article found in the knowledge base.",
        }

    results.sort(reverse=True)
    top_articles = [{"source": name, "content": text} for _, name, text in results[:2]]
    return {"status": "success", "articles": top_articles}


# ---------- RAG v2: semantic search with Chroma ----------
_collection = None
MAX_DISTANCE = 1.45  # Tuned: valid paraphrases <= 1.316, out-of-scope >= 1.758


def _get_collection():
    """Builds the Chroma index once, the first time it is needed."""
    global _collection
    if _collection is not None:
        return _collection
    kb_dir = next((p for p in KB_LOCATIONS if p.is_dir()), None)
    if kb_dir is None:
        return None
    files = sorted(kb_dir.glob("*.txt"))
    if not files:
        return None
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name="it_kb")
    collection.upsert(
        ids=[f.name for f in files],
        documents=[f.read_text(encoding="utf-8") for f in files],
        metadatas=[{"source": f.name} for f in files],
    )
    _collection = collection
    return _collection


def search_knowledge_base(query: str) -> dict:
    """Searches the company IT knowledge base for help articles about the user's issue.
    Use this tool FIRST for any how-to or troubleshooting question
    (for example VPN, password reset, or Outlook problems).

    Args:
        query: The user's issue in a few words, e.g. "vpn not connecting".

    Returns:
        A dict with a status and the best matching article(s).
    """
    collection = _get_collection()
    if collection is None:
        return {"status": "error", "message": "Knowledge base folder not found."}

    res = collection.query(query_texts=[query], n_results=1)
    articles = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        if dist <= MAX_DISTANCE:
            articles.append({"source": meta["source"], "content": doc, "distance": round(dist, 3)})

    if not articles:
        return {
            "status": "not_found",
            "message": "No matching article found in the knowledge base.",
        }
    return {"status": "success", "articles": articles}


# ---------- The agent ----------
root_agent = Agent(
    name="support_agent",
    model="gemini-3.5-flash-lite",
    description="IT helpdesk assistant for Microsoft 365 issues.",
    instruction=(
        "You are a friendly IT helpdesk assistant for Microsoft 365 users.\n"
        "Rules:\n"
        "1. If the user asks about a ticket ID, use check_ticket_status.\n"
        "2. If the user reports a problem or asks how to do something (VPN, password, Outlook, etc.), "
        "ALWAYS call search_knowledge_base FIRST and answer using the returned article content as a numbered list.\n"
        "3. Only use get_troubleshooting_steps if search_knowledge_base finds no matching article.\n"
        "4. Before calling create_ticket, you MUST have BOTH user confirmation AND an explicit priority (Low, Medium, or High). "
        "NEVER guess or assume a priority. For example, if the user says 'Yes, log a ticket for my broken monitor' without stating Low, Medium, or High, DO NOT call create_ticket—ask them to choose a priority first.\n"
        "5. Never invent ticket IDs or statuses. Only use what the tools return.\n"
        "6. Keep answers short and simple."
    ),
    tools=[check_ticket_status, get_troubleshooting_steps, create_ticket, search_knowledge_base],
)