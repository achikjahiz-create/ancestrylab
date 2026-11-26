# Multi-Agent Chat

A LangGraph chat application with a local Ollama model and an optional remote model through OpenRouter.

- **SIMPLE** prompts are answered by the local model.
- **HARD** prompts may be routed to the configured OpenRouter model.
- Remote errors and rate limits fall back to the local model.
- Without an OpenRouter API key, the app runs in local-only mode.

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com/) running locally
- A model pulled in Ollama (default: `qwen3:8b`)
- Optional: an [OpenRouter API key](https://openrouter.ai/keys)

## Install and run

```bash
cd apps/multi-agent-chat
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
ollama pull qwen3:8b
cp .env.example .env  # Windows: copy .env.example .env
# Add OPENROUTER_API_KEY to .env only for remote routing.
python chat.py
```

One-shot run:

```bash
python demo.py "Explain why the square root of 2 is irrational."
```

## Offline tests

```bash
python -m pytest -q
```

Tests use fake chat models and do not require Ollama, model downloads, network access, or an API key (Python dependencies must still be installed).

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `LOCAL_MODEL` | `qwen3:8b` | Local routing and fallback model |
| `OPENROUTER_API_KEY` | empty | Enables remote routing |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | OpenRouter API URL |
| `HEAVY_MODEL` | `nvidia/nemotron-3-ultra-550b-a55b:free` | Remote model identifier; provider availability may change |

Do not commit `.env` or send confidential information to third-party model providers. Verify the selected remote model ID with OpenRouter before use.

## Architecture

`router` -> `local_agent` or `heavy_agent` -> `END`. The local model performs routing. The remote branch is enabled only when an API key is configured; remote errors trigger local fallback.
