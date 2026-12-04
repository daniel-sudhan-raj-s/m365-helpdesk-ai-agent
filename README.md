# M365 Helpdesk AI Agent

AI IT helpdesk agent using Google ADK,Gemini and RAG

The project demonstrates how an AI agent can troubleshoot Microsoft 365 issues, call Python tools, create support tickets, and retrieve ticket status.

## Features

- Microsoft 365 troubleshooting assistance
- AI agent built using Google Agent Development Kit (ADK)
- Gemini-powered natural language interaction
- Semantic search (RAG) over IT knowledge base articles using Chroma
- Tool calling based on user intent
- Ticket status lookup
- Support ticket creation and escalation
- Troubleshooting knowledge base for:
  - Outlook
  - Microsoft Teams
  - OneDrive
  - Password issues
  - VPN issues
- Secure API key management using environment variables

## Tools Implemented

### check_ticket_status
Retrieves the status of an IT support ticket using a ticket ID.

### get_troubleshooting_steps
Provides troubleshooting steps based on the application or issue reported by the user.

### search_knowledge_base
Searches the knowledge base using Chroma semantic search and returns the best matching article. If no article is close enough, it returns 'not found' and the agent fall back to 'get_troubleshooting_steps' or offers to create a ticket.

### create_ticket
Creates a simulated IT support ticket with Low, Medium, or High priority.

## Example Agent Flow

User:
My Teams is not working.

Agent:
Calls the troubleshooting tool and provides Teams troubleshooting steps.

User:
I tried the steps but the issue is still happening.

Agent:
Offers to create a support ticket.

User:
Yes, create a high priority ticket.

Agent:
Calls the ticket creation tool and returns a new incident number.

## Tech Stack

- Python
- Google Agent Development Kit (ADK)
- Gemini API
- Google Gen AI SDK
- python-dotenv
- Git
- GitHub

## Project Structure

```text
m365-helpdesk-ai-agent/
├── support_agent/
│   ├── __init__.py
│   └── agent.py
├── knowledge_base/
│   ├── outlook_issues.txt
│   ├── password_reset.txt
│   └── vpn_guide.txt
├── screenshots/
├── test_kb.py
├── test_compare.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```


## RAG Upgrade: Keyword Search to Semantic Search (Chroma)

**Problem:** The first version matched the words in a query against the article text. A query like "i can't log in to my account" shares no words with the password reset article, so it returned nothing.

**Fix:** The knowledge base articles are now embedded and stored in a Chroma collection. A query is matched to the closest article by meaning. Results further away than `MAX_DISTANCE = 1.5` are dropped, and only the single best article is returned so the model doesn't blend unrelated articles.

**How the threshold was chosen:** I ran the same queries through both searches. Every correct best match had a distance of 1.283 or lower, and the query with no matching article ("printer jammed") scored 1.685 or higher. 1.5 sits between them. This is based on a small set of test queries and would need re-tuning with a larger knowledge base.

| Query | Keyword search | Chroma best match (distance) |
|---|---|---|
| i can't log in to my account | nothing found | password_reset.txt (1.283) |
| my emails are not updating | outlook_issues.txt, password_reset.txt | outlook_issues.txt (1.0) |
| cannot connect from home | vpn_guide.txt, outlook_issues.txt | vpn_guide.txt (1.181) |
| printer jammed | nothing found | password_reset.txt (1.685), rejected by threshold |

The original keyword search is kept in the code as `search_knowledge_base_keyword` for comparison (`test_compare.py`).


## Test Results

### VPN question answered from the knowledge base

![VPN test](screenshots/rag_vpn.png)


### Password reset

![Password test](screenshots/rag_password.png)

### Outlook sync

![Outlook test](screenshots/rag_outlook.png)

### Ticket status lookup

![Ticket status test](screenshots/ticket_status.png)

### Fallback when no document matches

![Fallback test](screenshots/fallback_teams.png)

### Ticket creation with confirmation

![Create ticket test](screenshots/create_ticket.png)

- Semantic search: "I can't sign in to my account" answered from the password article (keyword search found nothing)
  ![Semantic search login result](screenshots/rag_chroma_login.png)

  
- Semantic search fallback: "my printer is jammed" finds no article, so the agent offers a ticket
  ![Semantic search printer fallback](screenshots/rag_chroma_printer.png) 
