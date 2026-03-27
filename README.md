# XHS Launch Planner Agent

This repository is now **local-workflow first**, with a FastAPI demo workspace for product-style validation.
It is designed as a compact but realistic AI application showcase: brand material in, retrieval-enhanced planning report out.

## What It Can Do Now

- Run a `LangChain + LangGraph` planning workflow locally
- Use `DeepSeek` for generation and follow-up optimization
- Use `Zhipu Embedding-3` for RAG embeddings, with local fallback embeddings when no API key is set
- Build and manage brand knowledge bases
- Store report versions for initial output, follow-up optimization, and manual edits
- Collect report feedback and aggregate usefulness signals
- Export reports as `json / md / pdf / brief(one-page html)`
- Run offline evaluation datasets for regression checks
- Open a FastAPI demo UI at `/demo` for end-to-end showcasing

## Current Product Shape

The project is no longer just a demo generator. It now includes:

- Knowledge-base aware retrieval
- Evidence-linked report output
- Version history for reports
- Feedback loop for note cards and report sections
- Task logs and duration tracking
- Offline evaluation summary for quality comparison

## Key Paths

- `backend/app/services/agent.py`: main workflow and scoring
- `backend/app/services/rag.py`: chunking, indexing, retrieval, context composition
- `backend/app/services/knowledge.py`: brand workspace and knowledge-base management
- `backend/app/services/llm.py`: DeepSeek generation, review, and refinement
- `backend/app/services/exporter.py`: markdown/json/pdf export
- `backend/app/services/evaluation.py`: offline evaluation runner
- `backend/local_workflow.py`: local CLI entrypoint
- `backend/app/web/`: FastAPI-served demo UI
- `backend/examples/`: sample campaign and evaluation dataset

## Setup

```powershell
cd "D:/xiangmu/agent demo2/backend"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` and confirm at least:

```env
LLM_MODEL=deepseek-chat
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=your_deepseek_api_key
EMBED_PROVIDER=zhipu
EMBED_BASE_URL=https://open.bigmodel.cn/api/paas/v4
EMBED_MODEL=embedding-3
EMBED_API_KEY=your_zhipu_embedding_api_key
```

If you leave `LLM_API_KEY` empty, the workflow falls back to the built-in template generator.
If you leave `EMBED_API_KEY` empty, the workflow falls back to local hash embeddings.

## Important Env Vars

```env
RAG_ENABLED=true
RAG_INDEX_DIR=./rag-index
RAG_CASE_LIBRARY_DIR=./case-library
RAG_TOP_K_ASSET=4
RAG_TOP_K_CASE=4
RAG_CHUNK_SIZE=500
RAG_CHUNK_OVERLAP=80
LOCAL_WORKSPACE_AUTH_ENABLED=true
```

## Database Migrations

The backend now uses `Alembic` as the single schema migration path.
Application startup and worker startup both run `upgrade head`, so schema drift is no longer repaired by ad-hoc runtime `ALTER TABLE` logic.

Common commands:

```powershell
cd "D:/xiangmu/agent demo2/backend"
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\alembic.exe revision --autogenerate -m "describe_change"
```

Migration files live in `backend/alembic/versions/`.

## Run The Local Workflow

```powershell
cd "D:/xiangmu/agent demo2/backend"
.\.venv\Scripts\python.exe .\local_workflow.py generate --input .\examples\sample_campaign.json
```

The run output will be written to `backend/local-runs/`.

Each run directory contains:

- `input.json`
- `parsed_assets.json`
- `report.json`
- `report.md`
- `manifest.json`

## Refine An Existing Report

```powershell
cd "D:/xiangmu/agent demo2/backend"
.\.venv\Scripts\python.exe .\local_workflow.py refine --report .\local-runs\your-run-folder\report.json --prompt "Make this better for oily skin commute scenarios and add 3 more title hooks"
```

This writes:

- `refine-timestamp.md`
- `followups.jsonl`

## Reindex The Case Library

```powershell
cd "D:/xiangmu/agent demo2/backend"
.\.venv\Scripts\python.exe .\local_workflow.py reindex-cases --case-dir .\case-library
```

## Run Offline Evaluation

```powershell
cd "D:/xiangmu/agent demo2/backend"
.\.venv\Scripts\python.exe .\local_workflow.py evaluate --dataset .\examples\evaluation_dataset.json --output-dir .\evaluation-runs\baseline
```

Artifacts:

- `evaluation-summary.json`
- `evaluation-summary.md`

## Open The Demo UI

Start the backend locally:

```powershell
cd "D:/xiangmu/agent demo2/backend"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Then open:

- `http://127.0.0.1:8000/demo`

The demo workspace lets you:

- create campaigns
- upload brand materials
- trigger report generation
- inspect task progress and logs
- manage knowledge bases
- inspect report details and evidence
- create follow-up versions
- submit feedback
- export reports

## Demo UI Walkthrough

The `/demo` page is organized as a compact operator workspace with six core views:

- `Overview`: landing dashboard for workspace health, active task progress, current report summary, and high-level usage metrics
- `New Task`: form-driven campaign setup with brand, audience, selling points, goals, and optional knowledge-base document selection
- `Knowledge Base Management`: create local knowledge bases, upload documents, organize folders and tags, preview retrieval hits, and trigger reindexing
- `History`: browse previously generated plans and reopen a report or continue iteration from past work
- `Report Center`: inspect strategy summary, score breakdown, note cards, evidence links, feedback records, and export actions
- `Follow-up Optimization`: continue the conversation on an existing report and generate improved follow-up versions

This layout makes the product easy to demo end to end: input a campaign brief, enrich it with local knowledge, generate a report, inspect supporting evidence, collect feedback, and iterate on the result.

## Main API Surfaces

- `POST /campaigns`
- `POST /campaigns/{id}/assets`
- `POST /campaigns/{id}/generate`
- `GET /tasks/{id}`
- `GET /reports/{id}`
- `GET /reports/{id}/versions`
- `POST /reports/{id}/versions`
- `POST /reports/{id}/chat`
- `POST /reports/{id}/feedback`
- `GET /reports/{id}/export` (`format=json|md|pdf|brief`)
- `GET /knowledge-bases`
- `POST /knowledge-bases`
- `POST /knowledge-bases/{id}/documents`
- `POST /knowledge-bases/{id}/toggle`
- `POST /knowledge-bases/{id}/reindex`
- `POST /knowledge-bases/{id}/preview`

## Input Format

`generate` expects a JSON file like this:

```json
{
  "brand_name": "SkinLab",
  "product_name": "Barrier Repair Serum",
  "core_selling_points": "Barrier repair, redness relief, lightweight texture",
  "target_audience": "25-35 oily sensitive skin office workers",
  "price_band": "199-299 RMB",
  "competitors": "La Roche-Posay, Winona",
  "marketing_goal": "Launch awareness and increase saves and private inquiries",
  "notes": "Focus on night repair and seasonal skin recovery scenes",
  "asset_paths": ["./assets/sample_brief.txt"]
}
```

Notes:

- `asset_paths` can be empty
- relative paths are resolved from the input JSON directory
- supported file types: `txt / md / pdf / docx / png / jpg / jpeg / webp`

## Tests

```powershell
cd "D:/xiangmu/agent demo2"
backend/.venv/Scripts/python.exe -m pytest backend/tests -q
```

## Status

This repository now covers the core capabilities expected from a compact, portfolio-ready AI product prototype:

- controllable workflow generation
- retrieval-enhanced output
- evidence explanation
- human feedback loop
- versioning and export
- offline evaluation support
