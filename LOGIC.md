# Vibe LangGraph Logic & Orchestration

This document details the core engine of the Vibe platform, powered by **LangGraph**. The system uses a state-driven approach to orchestrate multiple specialized agents through a **"Planning → Execution → Verification → Recovery"** lifecycle.

## 1. High-Level Workflow

The application lifecycle follows a sophisticated directed graph:

```mermaid
graph TD
    Guardrail[Guardrail] -->|Safe| Router[Router]
    Guardrail -->|Unsafe| Chatter[Chatter]
    
    Router[Router] -->|Plan| Planner[Planner]
    Router -->|Fix| Editor[Editor]
    Router -->|Chat| Chatter[Chatter]
    
    Planner --> Assigner[Assigner]
    Assigner -->|Backend| BA[Backend Architect]
    Assigner -->|React| RS[React Specialist]
    Assigner -->|Context| Seeker[Seeker]
    
    BA --> Assigner
    RS --> Assigner
    Seeker --> Copy[Copywriter]
    
    Copy --> Fetch[Fetch Images]
    Fetch --> ImgGen[Image Generator]
    ImgGen --> Generator[Generator]
    
    Generator --> UISpec[UI Specialist]
    UISpec --> SEOSpec[SEO Specialist]
    SEOSpec --> Linker[Linker]
    
    Linker --> Validator[Validator]
    
    Validator -->|Pass| Compiler[Compiler]
    Validator -->|Minor Fail x3| Debugger[Debugger]
    Validator -->|Major Fail x3+| Editor
    Validator -->|Max Retries x8| UITest[UI Test]
    
    Debugger -->|Build Fix| Compiler
    Debugger -->|General Fix| Linker
    Compiler -->|Build Error| Debugger
    Compiler -->|Success| UITest
    UITest -->|MCP Config| Deployer[Deployer]
    UITest -->|No Deploy| END((Done))
```

## 2. Core Agents

### Orchestrators
- **Guardrail**: Entry point. Sanitizes input for safety, policy violations, and relevance.
- **Router**: Routes by intent — new generation, modification, or chat.
- **Planner**: Decomposes user requests into technical plans with file manifest, design tokens, mock data, and image prompts.
- **Assigner**: Parallelizes specialized tasks (Backend Architect, React Specialist, Seeker).

### Creators
- **Generator** (Multi-File): Produces ALL project files in ONE LLM call. Outputs a complete React/Vite project with stratified architecture (Components, Hooks, Services).
- **UI Specialist**: Injects premium aesthetics (Framer Motion, Glassmorphism, tailored CSS).
- **SEO Specialist**: Optimizes for web standards and searchability.

### Quality Control (The Self-Healing Loop)
- **Linker**: Audits file relationships, export consistency, and orphaned components. Applies surgical patches.
- **Validator**: 11 static analysis checks — import integrity, export mismatches, JSX tag matching, CSS directive validation, HashRouter enforcement, Node.js module ban, bridge file enforcement.
- **Debugger**: Two-phase fixing: (1) Pre-LLM auto-fixes for trivial issues (bridge files, BrowserRouter), (2) LLM-powered root cause analysis for complex bugs. RAG-enhanced via ChromaDB.
- **Compiler**: 10 pre-flight auto-fix routines — then signals Sandpack for client-side compilation.

## 3. Hardening Features

### Import Integrity Protection (11 Static Checks)
| Check | Description |
|-------|-------------|
| Missing File Detection | Scans all relative imports, verifies target files exist |
| Named/Default Export Mismatch | Flags `import { X }` from `export default` files |
| Duplicate Declaration | Catches symbols both imported and locally declared |
| JSX Tag Matching | Counts open/close pairs for semantic HTML |
| Tailwind Directive Ban | Blocks `@tailwind`/`@apply` when PostCSS pipeline missing |
| HashRouter Enforcement | Flags `BrowserRouter` (breaks Sandpack preview) |
| Node.js Module Ban | Blocks `fs`/`path`/`crypto` in frontend code |
| Bridge File Enforcement | Ensures `src/index.js` Sandpack bridge exists |
| Structural Manifest | Enforces mandatory files (package.json, index.html, App.jsx) |
| Script Tag Validation | Ensures correct entry point path in index.html |
| CRA Boilerplate Ban | Flags stale CRA artifacts (reportWebVitals, etc.) |

### Pre-Flight Auto-Fix Engine (Compiler — 10 Routines)
1. Auto-inject `import React` in JSX files
2. Normalize index.html script paths to relative
3. Convert CommonJS → ESM for config files
4. Auto-create Sandpack bridge file (`src/index.js`)
5. Auto-create PostCSS config when Tailwind present
6. Auto-scaffold ErrorBoundary.jsx
7. Enforce `"type": "module"` in package.json
8. Auto-replace BrowserRouter → HashRouter
9. Dependency version enforcement (React, Framer Motion, Lucide)
10. Vitest config injection

### Debugger Intelligence
- **Pre-LLM Auto-Fixes**: Bridge file creation, router replacement — resolves trivial issues without burning tokens.
- **Duplicate Fix Prevention**: MD5 checksums of applied patches prevent infinite retry loops.
- **RAG Context**: ChromaDB vector search injects relevant code patterns from the project's history.
- **Escalation Path**: Debugger (3 tries) → Editor (5 tries) → UI Test (final cleanup).

### Generator Multi-File Protocol
- Single LLM call produces all project files simultaneously.
- 9 critical rules enforced: No Markdown output, full file content, Vite-safe env vars, structural completeness, CSS purity, bridge file, export consistency, CRA ban, multi-file completeness.
- Implementation manifest enforces mandatory files: package.json, vite.config.js, tailwind.config.js, postcss.config.js, index.html, src/index.js, src/index.jsx, src/App.jsx, src/ErrorBoundary.jsx, src/index.css.

## 4. State Management

Defined in `graph/state.py` — key fields:
- `files`: Dict of all project files with content, language, and `lastEditedBy` tracking.
- `retry_count`: Annotated with `operator.add` for automatic accumulation across nodes.
- `attempted_fixes`: List of fix checksums to prevent duplicate patches.
- `compile_phase`: Tracks build progress (`install` → `build` → `dev_check` → `complete`).
- `proposed_patches`: Structured patches waiting for validation before commit.

## 5. Running the Engine
The main entry point is `graph/workflow.py`, exposed via the unified streaming endpoint in `run_server_v3.py` → `/api/v1/action`.
