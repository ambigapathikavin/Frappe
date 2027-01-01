# Personal AI (Frappe v15)

A modular **Personal AI** app for Frappe v15 designed around **pluggable domain agents** so you can add new personal apps over time—starting with **Personal Health** and **Job Search**, and easily extending to Finance, Habits, Learning, Travel, or custom DocType-backed assistants.

## Architecture

```
personal_ai/
├── ai/
│   ├── providers.py        # Multi-provider LLM adapters (Gemini, OpenAI-compatible, Ollama)
│   ├── registry.py         # Pluggable @register_agent registry & auto-discovery
│   └── service.py          # Chat orchestration, context injection, persistence
├── agents/
│   ├── general_agent.py    # General Personal AI assistant
│   ├── health_agent.py     # Personal Health agent (reads Health Log & Health Goal)
│   └── job_search_agent.py # Job Search agent (reads Candidate Profile & Job Application)
├── api/
│   └── chat.py             # Whitelisted Frappe API endpoints
├── personal_ai/            # Core module: Settings, Provider Profiles, Agents, Conversations, Hub Page
├── personal_health/        # Domain module: Health Log, Health Goal
├── job_search/             # Domain module: Candidate Profile, Job Application
└── setup/
    └── install.py          # Seeds default AI Agent records after app install
```

## Key Features

- **Multi-Provider AI**: Configure one or more `AI Provider Profile` records (Google Gemini, OpenAI / Groq / LM Studio / any OpenAI-compatible endpoint, or local Ollama) and switch defaults in `Personal AI Settings`.
- **Pluggable Domain Agents**:
  - **Built-in Python agents** in `personal_ai/agents/` using `@register_agent` with custom context builders that pull live Frappe records for the current user.
  - **No-code custom agents** created right inside Frappe Desk via the `AI Agent` DocType (optionally pointing at a `context_doctype` so the agent automatically receives recent records for the user).
- **Personal AI Hub**: Dedicated Desk page (`personal-ai-hub`) with agent switching, conversation history, starter prompts, and markdown replies.
- **Per-User Privacy**: Conversations, health logs, health goals, candidate profiles, and job applications are scoped to `frappe.session.user` by default.

## Installation (Frappe v15 Bench)

From your Frappe bench directory:

```bash
bench get-app https://github.com/ambigapathikavin/Frappe.git
bench --site <your-site> install-app personal_ai
bench --site <your-site> migrate
bench clear-cache
```

After installation:

1. Open **AI Provider Profile** and add your Gemini / OpenAI / Ollama credentials.
2. Open **Personal AI Settings** and pick your default provider profile.
3. Open **Personal AI Hub** from the **Personal AI** workspace and start chatting with **General Assistant**, **Personal Health**, or **Job Search**.

## Adding a Future Personal App / Agent

You have two options:

### Option A: No-Code via Desk
Create a new **AI Agent** record with:
- `agent_code` (e.g., `finance`)
- `agent_label` (e.g., `Personal Finance`)
- `system_prompt`
- Optional `context_doctype` (e.g., `Expense Log`)

### Option B: Dedicated Python Module
1. Add the module name to `personal_ai/modules.txt` and create its DocTypes.
2. Create `personal_ai/agents/<your_domain>_agent.py` and decorate your agent definition with `@register_agent`.
3. Export the agent in `personal_ai/agents/__init__.py` (or let auto-discovery import it).
4. Run `bench --site <your-site> migrate`—the agent appears automatically in the **Personal AI Hub**.

## Local Unit Tests

The provider adapters and agent registry can be tested locally with Python stdlib (no Frappe bench required):

```bash
python -m unittest discover -s personal_ai/tests -v
```

## License

MIT
