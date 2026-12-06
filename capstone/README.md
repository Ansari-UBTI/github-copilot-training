# Capstone: Real Estate Presales Assistant

A presales assistant for **Desert Bloom Properties**, an invented Dubai developer. It answers buyer enquiries from grounded docs with citations, searches units and books site visits through MCP tools, and applies guardrails.

Modelled on a presales voice-agent POC; **all data here is invented**.

## Starter files (already here)

| Path | What it is |
|---|---|
| `docs/*.md` | 5 invented knowledge docs (projects, payment plans, buying process, FAQ, policies) |
| `data/units.json` | 15 invented units across 3 projects |
| `data/visit_slots.json` | Invented site-visit slots per project |
| `llm.py` | Azure OpenAI helper (from lab 1) |
| `retriever.py` | Keyword retriever over `docs/` with `file#heading` source ids (from lab 1) |
| `agent_reference.py` | MCP tool-calling agent loop from lab 2, as a reference |
| `guardrails_reference.py` | Guardrails from lab 3, as a reference |

## To build with Copilot

- `USE_CASE.md`
- `mcp_server.py`: tools `search_policy`, `search_units`, `book_site_visit`
- `guardrails.py`, `prompts/v1.txt`
- `assistant.py`
- `test_cases.json`, `run_tests.py`, then `results.md`
