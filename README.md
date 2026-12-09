# Task & Notes Organizer Agent

An autonomous **Task & Notes Assistant** built with **LangGraph (`ReAct` + Persistent `SqliteSaver` Memory + `astream_events` Token Streaming)**.

---

## Project Structure

```text
task-notes-agent/
├── .streamlit/
│   └── config.toml                # Dark developer theme
├── langgraph.json                 # LangGraph CLI / Studio entrypoint
├── pyproject.toml                 # Package & pytest configuration
├── requirements.txt
├── .env.example
├── data/
│   └── .gitkeep                   # Local SQLite DBs (workspace.db, checkpoints.db)
├── docs/
│   └── IMPLEMENTATION_PLAN.md
├── agent/
│   ├── __init__.py
│   ├── graph.py                   # Stateful ReAct StateGraph with SqliteSaver
│   └── utils/
│       ├── config.py              # Pydantic Settings + LLM + LangSmith
│       ├── db.py                  # SQLite CRUD for tasks & notes
│       ├── nodes.py               # Pure agent node
│       ├── prompts.py             # Centralized SYSTEM_PROMPT
│       ├── schemas.py             # Pydantic tool input schemas
│       ├── state.py               # TypedDict AgentState
│       └── tools.py               # Task & Note @tool wrappers
├── apps/
│   ├── cli.py                     # Async CLI with astream_events token streaming
│   └── streamlit_app.py           # Live streaming UI + thread_id switcher + board
└── tests/
    ├── test_db.py
    └── test_tools_and_memory.py
```

---

## Quickstart

```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment variables
Copy-Item .env.example .env
# Add GROQ_API_KEY (or GOOGLE_API_KEY)
```

### Run the Streamlit Web UI

```powershell
streamlit run apps/streamlit_app.py
```

### Run the Async Streaming CLI

```powershell
python apps/cli.py --thread work-session --query "Add a high-priority task to review the LangGraph PR."
python apps/cli.py --thread work-session
```

### Run Tests

```powershell
pytest -v
```
