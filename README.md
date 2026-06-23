# Startup Agent Catalog — Rebuilt

A clean workspace-style AI agent catalog for composing startup operating workflows from the uploaded media, finance, product, strategy, meeting, email, launch and research agents.

## AI mode
Offline mode works immediately. Set `LLM_PROVIDER=deepseek` or `LLM_PROVIDER=gemini` in `apps/api/.env` to use real generation.

## Run
```bash
cd apps/api && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && cp .env.example .env && uvicorn main:app --reload
cd apps/web && npm install --registry=https://registry.npmjs.org/ && npm run dev -- --host 0.0.0.0
```
