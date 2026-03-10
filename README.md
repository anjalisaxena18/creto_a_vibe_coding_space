# Zyno Genie — Vibe LangGraph Platform

> A production-grade generative coding platform powered by LangGraph multi-agent orchestration.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   FastAPI Backend (SSE)                       │
│  POST /api/v1/action  →  Unified generation + editing        │
│  GET  /api/v1/projects → Project history (Supabase)          │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                 LangGraph Orchestrator                        │
│                                                               │
│  ┌──────┐   ┌────────┐   ┌───────────┐   ┌──────────┐       │
│  │Guard │──▶│ Router │──▶│  Planner  │──▶│Generator │       │
│  │ rail │   │        │   │           │   │(Multi-   │       │
│  └──────┘   └────────┘   └───────────┘   │ File)    │       │
│                                           └─────┬────┘       │
│              ┌──────────────────────────────────┘            │
│              ▼                                                │
│  ┌───────────┐   ┌──────────┐   ┌─────────┐   ┌────────┐   │
│  │ Validator │──▶│ Debugger │──▶│ Linker  │──▶│Compiler│   │
│  │(Static   │   │(Auto-Fix │   │(Dep     │   │(Pre-   │   │
│  │ Analysis)│   │ + LLM)   │   │ Graph)  │   │ flight)│   │
│  └───────────┘   └──────────┘   └─────────┘   └────────┘   │
│                                                               │
│  Self-Healing Loop: Validator ↔ Debugger ↔ Editor (8 retries)│
└─────────────────────────────────────────────────────────────┘
```

## Core Agents

| Agent | Role | Key Features |
|-------|------|--------------|
| **Guardrail** | Safety filter | Rejects malicious/irrelevant requests |
| **Router** | Intent classifier | Routes to Planner (new) or Editor (edit) |
| **Planner** | Architecture designer | Creates file manifest, design tokens, mock data schema |
| **Generator** | Multi-file code gen | Produces ALL files in ONE LLM call (React/Vite) |
| **Validator** | Static analysis | 11 structural checks (imports, exports, JSX, CSS) |
| **Debugger** | Surgical fixer | Pre-LLM auto-fixes + LLM-powered root cause analysis |
| **Linker** | Dependency auditor | Export consistency, orphan detection, route mapping |
| **Compiler** | Pre-flight engine | 10 auto-fix routines before Sandpack compilation |
| **Editor** | Existing code modifier | Vector-search powered precision edits |
| **UI Test** | Final quality gate | Last-pass visual audit |

## Hardening Features

### Import Integrity Protection (Validator)
- **Missing file detection**: Scans all relative imports and verifies target files exist in the project state.
- **Named vs Default export mismatch**: Detects `import { X }` from a file with `export default X`.
- **Duplicate declaration detection**: Catches files where a symbol is both imported and locally declared.
- **JSX tag matching**: Counts open/close pairs for semantic HTML tags.
- **Tailwind directive validation**: Blocks `@tailwind`/`@apply` in CSS when PostCSS pipeline is missing.
- **HashRouter enforcement**: Flags `BrowserRouter` usage (incompatible with Sandpack).
- **Node.js module ban**: Blocks `fs`, `path`, `crypto`, `os` etc. in frontend code.
- **Bridge file enforcement**: Ensures `src/index.js` exists as Sandpack bridge.

### Pre-Flight Auto-Fix Engine (Compiler)
- Auto-injects `import React` when missing from JSX files.
- Normalizes `index.html` script paths to relative (`./src/index.jsx`).
- Converts CommonJS `module.exports` to ESM `export default`.
- Auto-creates Sandpack bridge file (`src/index.js`).
- Auto-creates PostCSS config when Tailwind is present.
- Auto-scaffolds `ErrorBoundary.jsx` when missing.
- Enforces `"type": "module"` in `package.json`.
- Auto-replaces `BrowserRouter` with `HashRouter`.
- Dependency version enforcement (stable React, Framer Motion, Lucide).

### Self-Healing Recovery (Debugger)
- Pre-LLM trivial fixes (bridge file, router replacement) to save token budget.
- Duplicate fix detection via MD5 checksums to prevent infinite loops.
- RAG-powered error pattern matching via ChromaDB vector store.
- Fix escalation path: Debugger (3 tries) → Editor (5 tries) → UI Test (final).

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI + Uvicorn + SSE streaming |
| Orchestration | LangGraph (State Machine) |
| LLM | Google Gemini (primary) + Groq/Ollama (fallback) |
| Database | Supabase (PostgreSQL) — dual-state storage |
| Vector Store | ChromaDB — project-scoped RAG |
| Frontend | Vanilla HTML/CSS/JS Dashboard + Sandpack preview |
| Checkpointing | PostgreSQL-backed LangGraph Checkpointer |

## Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set environment variables:**
   ```bash
   cp .env.example .env
   # Fill in: GOOGLE_API_KEY, GROQ_API_KEY, SUPABASE_URL, SUPABASE_KEY
   ```

3. **Run the server:**
   ```bash
   python run_server_v3.py
   ```

4. **Access the dashboard:**
   ```
   http://localhost:4040
   ```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/action` | POST | Unified handler (chat, generate, edit) |
| `/api/v1/projects` | GET | List saved projects |
| `/api/v1/projects/{id}` | GET | Fetch project files |

## Project Structure

```
poc/
├── agents/
│   ├── guardrail/     # Safety filter
│   ├── router/        # Intent classifier
│   ├── planner/       # Architecture designer
│   ├── generator/     # Multi-file code generator
│   ├── validator/     # Static analysis (11 checks)
│   ├── debugger/      # Surgical fixer (auto-fix + LLM)
│   ├── linker/        # Dependency graph auditor
│   ├── compiler/      # Pre-flight auto-fix engine
│   ├── editor/        # Existing code modifier
│   └── ui_test/       # Final quality gate
├── graph/
│   ├── state.py       # LangGraph state definition
│   ├── workflow.py    # Node composition + checkpointing
│   └── router.py      # Conditional routing logic
├── utils/
│   ├── llm.py         # Model abstraction + resilient_call
│   ├── formatter.py   # JSON parsing utilities
│   ├── db.py          # Supabase client
│   └── vector_store.py # ChromaDB integration
├── frontend/
│   ├── index.html     # Dashboard UI
│   └── p/             # Generated project storage
├── tests/             # Automated test suite
├── run_server_v3.py   # Production server entry
├── LOGIC.md           # Workflow architecture doc
└── .env               # Environment configuration
```
