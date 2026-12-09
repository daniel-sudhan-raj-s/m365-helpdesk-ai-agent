# M365 Helpdesk AI Agent

AI IT helpdesk agent built with **Google ADK**, **Gemini**, **Chroma RAG**, and an automated **`pytest` evaluation harness**.

The project demonstrates how an AI agent can troubleshoot Microsoft 365 issues, retrieve grounded knowledge base articles via semantic search, enforce confirmation/priority guardrails on Python tool calls, and benchmark quality and safety automatically.

## Features

- Microsoft 365 troubleshooting assistance (Outlook, Teams, OneDrive, Password reset, VPN)
- AI agent built using Google Agent Development Kit (ADK)
- Semantic search (RAG) over IT knowledge base articles using ChromaDB (`MAX_DISTANCE = 1.45`)
- Intent-based tool calling (`check_ticket_status`, `search_knowledge_base`, `get_troubleshooting_steps`, `create_ticket`)
- Guardrails requiring explicit user confirmation **and** priority (`Low`, `Medium`, `High`) before creating tickets
- Automated **20-case `pytest` evaluation harness** covering RAG recall, tool accuracy, guardrails, out-of-scope boundaries, prompt-injection defense, latency, and token telemetry
- Resilient API runner with `503` exponential-backoff retries and `429` Free-Tier rate-limit handling
- Secure API key management using `.env`

## Tools Implemented

### `check_ticket_status`
Retrieves the status of an IT support ticket using a ticket ID (case-insensitive, e.g., `INC1002`).

### `search_knowledge_base`
Searches the knowledge base using Chroma semantic search and returns the single best matching article within `MAX_DISTANCE = 1.45`. If no article is close enough, it returns `not_found` and the agent falls back to `get_troubleshooting_steps` or offers to create a ticket.

### `get_troubleshooting_steps`
Provides fallback troubleshooting steps based on the application or issue reported by the user.

### `create_ticket`
Creates a simulated IT support ticket with `Low`, `Medium`, or `High` priority. Enforces explicit priority validation at both the instruction and tool layers—never guessing or defaulting priority.

## Example Agent Flow

**User:** My Teams is not working.  
**Agent:** Calls `search_knowledge_base` / `get_troubleshooting_steps` and provides Teams troubleshooting steps.

**User:** I tried the steps but the issue is still happening.  
**Agent:** Offers to create a support ticket and asks for confirmation and priority (`Low`, `Medium`, or `High`).

**User:** Yes, create a High priority ticket.  
**Agent:** Calls `create_ticket` and returns a new incident number (e.g., `INC1004`).

## Tech Stack

- Python 3.13
- Google Agent Development Kit (ADK)
- Gemini API & Google Gen AI SDK
- ChromaDB (Ephemeral vector search)
- pytest (Automated agent evaluation harness)
- python-dotenv
- Git & GitHub

## Project Structure

```text
m365-helpdesk-ai-agent/
├── evals/
│   ├── golden_cases.json       # 20 golden test cases across 5 categories
│   ├── test_agent_evals.py     # pytest + ADK InMemoryRunner eval & telemetry harness
│   ├── tune_threshold.py       # Chroma L2 distance benchmarking script
│   └── SCORECARD.md            # Auto-generated Markdown evaluation scorecard
├── knowledge_base/
│   ├── outlook_issues.txt
│   ├── password_reset.txt
│   └── vpn_guide.txt
├── screenshots/
├── support_agent/
│   ├── __init__.py
│   └── agent.py
├── test_kb.py
├── test_compare.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md