# Anikastha

> **Autonomous AI-Powered GitHub Pull Request Security Reviewer**

Anikastha is an autonomous, context-aware security code reviewer that intercepts GitHub pull requests, performs AST-based code analysis and dependency vulnerability/license auditing, orchestrates multi-agent security evaluation using **LangGraph**, verifies findings against false positives, and publishes actionable inline review comments and verdicts back to GitHub. It features a modern **Next.js** dashboard with live Server-Sent Events (SSE) updates and repository policy controls.

---

<img width="1913" height="874" alt="image" src="https://github.com/user-attachments/assets/538617b3-afa4-425a-b67d-407bdc4c9f03" />

## Key Capabilities

- **Sub-Second Webhook Ingestion & Deduplication**: Verifies GitHub HMAC-SHA256 signatures in constant time, filters duplicate `X-GitHub-Delivery` events via Redis, debounces rapid `synchronize` pushes, supersedes stale `PENDING` runs, and offloads review jobs to an asynchronous ARQ/Redis queue in <500ms.
- **Parallel File & AI Hunk Analysis**: Fetches modified PR files concurrently, skips AST scanning on lockfiles/minified bundles, batches OSV.dev & license checks, and analyzes diff hunks in parallel with configurable concurrency caps.
- **Shared Redis Caching & Push-Based Live Updates**: Shares GitHub installation tokens, OSV.dev advisories, and SPDX license lookups across all workers in Redis, and streams live review progress to the dashboard via **Redis Pub/Sub** SSE (zero DB polling while waiting).
- **Rate-Limit Resilience & LLM Fallback**: Automatically retries transient `429` / rate-limited `403` / `5xx` errors from GitHub and AI providers using exponential backoff + jitter (honoring `Retry-After` and `X-RateLimit-Reset`), with optional fallback to a secondary LLM provider.
- **AST-Aware Code Context**: Leverages **Tree-sitter** (Python & TypeScript/JavaScript) to parse enclosing functions, classes, decorators, and imports surrounding modified diff hunks.
- **OSV.dev CVE & License Auditing**: Analyzes modified package manifests (`requirements.txt`, `pyproject.toml`, `package.json`) against the OSV.dev batch vulnerability database and verifies SPDX license compliance.
- **Multi-Agent Review Pipeline (LangGraph)**:
  - **Code Security Specialist**: Evaluates OWASP Top 10 vulnerabilities, injection risks, auth bypasses, and secret leaks.
  - **Dependency & License Specialist**: Correlates CVE matches and evaluates license compatibility.
  - **Synthesis & Deduplication Node**: Merges cross-file findings and eliminates redundant alerts.
  - **Red-Team Verifier**: Adversarially evaluates candidate findings to eliminate false positives and strictly validates git diff line coordinates to prevent GitHub 422 API errors.
  - **Verdict Calculator**: Enforces custom repository security policies (`APPROVE`, `COMMENT`, or `REQUEST_CHANGES`).
- **Actionable GitHub Inline Comments**: Posts line-targeted comments with formatted ````suggestion code replacements and sticky top-level review summaries, with automatic fallback protection against GitHub 422 errors.
- **Model Context Protocol (MCP) Server & Client**: Exposes native MCP tools, resources, and prompts over `stdio` and `SSE` to Cursor, Claude Desktop, Windsurf, VS Code (Cline/Continue), and JetBrains for local pre-commit diff scanning, PR audits, and policy queries.
- **Modern Web Dashboard**: Next.js App Router (React 19), Tailwind CSS v4, and Zustand UI for tracking live review runs via SSE, inspecting findings, and configuring repository policies.

---

## System Architecture

```mermaid
flowchart TD
    GH[GitHub PR Event] -->|Webhook POST /api/v1/webhooks/github| API[FastAPI Ingestion Engine]
    API -->|1. HMAC & Dedup Check| SEC[Security / Auth Guard]
    API -->|2. Debounce & Enqueue| REDIS[(Redis Queue, Cache & Pub/Sub)]
    API -->|3. Immediate 202 Accepted| GH

    WORKER[ARQ Background Worker] -->|Pulls Job| REDIS
    WORKER -->|Parallel File Fetch & Retries| GH_CLIENT[GitHub API Client]

    subgraph Analysis_Engine [Code & Dependency Analysis Engine]
        GH_CLIENT --> DIFF_P[Git Diff & Hunk Parser]
        GH_CLIENT --> TS_PARSER["Tree-sitter AST Parser (Py/TS)"]
        GH_CLIENT --> DEP_PARSER[Manifest & Lockfile Parser]
        DEP_PARSER --> OSV_CLIENT[OSV.dev REST Client]
    end

    subgraph LangGraph_Review [LangGraph Multi-Agent Security Engine]
        DIFF_P & TS_PARSER & OSV_CLIENT --> STATE[Review Graph State]
        STATE --> CODE_AGENT[Code Security Specialist Node]
        STATE --> DEP_AGENT[Dependency & License Specialist Node]
        CODE_AGENT & DEP_AGENT --> SYNTH[Finding Synthesis Node]
        SYNTH --> VERIFIER[Red-Team Verifier & Diff-Line Validator]
        VERIFIER --> VERDICT[Verdict Determination Node]
    end

    VERDICT -->|Publish Review & Inline Comments| GH_PUB[GitHub Review Publisher]
    GH_PUB -->|"POST /pulls/{id}/reviews"| GH

    WORKER -->|Persist Results| DB[(PostgreSQL Database)]
    WORKER -->|Push Status Events| REDIS

    subgraph Frontend_App [Next.js Dashboard]
        DASH[Next.js + Tailwind v4 + Zustand UI] -->|REST / SSE /api/v1/reviews| API
        REDIS -->|Pub/Sub Push| API
        DB --> API
    end
```

---

## Tech Stack

| Layer                            | Technology                         | Version / Tooling                                                                          |
| :------------------------------- | :--------------------------------- | :----------------------------------------------------------------------------------------- |
| **Backend API**                  | Python 3.12 + FastAPI              | Async route handlers, Pydantic v2 schemas, lifespan management                             |
| **Worker Queue**                 | ARQ + Redis                        | Native `asyncio` task processing with retry policies                                       |
| **Database & ORM**               | PostgreSQL + SQLAlchemy 2.0        | Async engine (`asyncpg`), Alembic schema migrations                                        |
| **AST Analysis**                 | Tree-sitter                        | `tree-sitter-python` & `tree-sitter-typescript`                                            |
| **AI Orchestration**             | LangGraph + LangChain              | Multi-agent state graph with specialist and verifier nodes                                 |
| **LLM Support**                  | Multi-Provider Factory             | Google Gemini, OpenAI GPT-4o, Anthropic Claude, Groq, OpenRouter, HuggingFace, Custom/vLLM |
| **Vulnerability Intelligence**   | OSV.dev REST API                   | Batch querying for PyPI and npm security advisories                                        |
| **Model Context Protocol (MCP)** | Official Python MCP SDK            | FastMCP / `MCPServer`, `stdio` & Server-Sent Events (`SSE`)                                |
| **Frontend Dashboard**           | Next.js 15 (App Router) + React 19 | Tailwind CSS v4, Zustand state management, Server-Sent Events                              |
| **Containerization**             | Docker & Docker Compose            | Multi-container setup for dev and production                                               |

---

## Project Structure

```
Anikastha/
├── AGENTS.md                  # Development guidelines & architectural contract
├── README.md                  # Project overview, architecture, & quickstart
├── .env.example               # Environment variables template
├── docker-compose.yml         # Multi-container orchestrator (Postgres, Redis, API, Worker, UI)
│
├── backend/
│   ├── Dockerfile             # Multi-stage production container
│   ├── pyproject.toml         # Python packaging & dependencies
│   ├── alembic.ini            # Database migration configuration
│   ├── alembic/               # Database migration scripts
│   ├── app/
│   │   ├── main.py            # FastAPI entrypoint, CORS, lifespan, SSE & MCP routes
│   │   ├── core/              # Config (Pydantic v2), DB session, Redis pool, shared cache, Pub/Sub events, retry/backoff, HMAC
│   │   ├── models/            # SQLAlchemy declarative models (Repository, Policy, ReviewRun, Finding)
│   │   ├── schemas/           # Pydantic DTOs & validation models
│   │   ├── api/v1/            # API endpoints: Webhooks, Reviews (with Redis Pub/Sub SSE), Repositories, Auth
│   │   ├── github/            # GitHub App JWT auth (Redis-cached), REST client (with retries), diff parser, publisher
│   │   ├── analyzer/          # Tree-sitter AST parser, OSV.dev client & license compliance (Redis-cached)
│   │   ├── review_engine/     # LangGraph workflow, parallel specialist nodes, prompts, multi-provider LLM factory + fallback
│   │   ├── mcp/               # Model Context Protocol server (stdio/SSE), tools, resources & client
│   │   └── worker/            # ARQ background worker & review processing task
│   └── tests/                 # Unit and integration test suite (91 passing tests)
│
├── mcp_configs/               # IDE configuration templates (Cursor, Claude Desktop, Windsurf, VS Code)
│   ├── README.md              # Cross-IDE setup guide
│   ├── cursor.json
│   ├── claude_desktop.json
│   ├── windsurf.json
│   └── cline_vscode.json
│
└── frontend/                  # Next.js App Router Dashboard
    ├── Dockerfile             # Production container for Next.js
    ├── package.json           # Next.js 15, React 19, Tailwind CSS v4, Zustand
    ├── src/
    │   ├── app/
    │   │   ├── page.tsx       # Reviews overview & filtering
    │   │   ├── reviews/[id]/  # Live review run detail with SSE stream
    │   │   └── repositories/  # Repositories & security policy configuration
    │   ├── components/        # UI components (Header, StatusBadge, SeverityBadge, FindingCard, PolicyForm)
    │   ├── lib/               # API client & TypeScript interfaces
    │   └── store/             # Zustand state management (useReviewStore)
```

---

## Getting Started

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) & [Docker Compose](https://docs.docker.com/compose/)
- [Python 3.12+](https://www.python.org/) (for native local development)
- [Node.js 20+](https://nodejs.org/) & `npm` (for native local development)
- A GitHub App configured with:
  - Repository permissions: `Pull Requests` (Read & Write), `Contents` (Read)
  - Webhook subscription: `Pull request` events
  - Generated Private Key (`.pem` format)

---

### Option 1: Quickstart with Docker Compose

1. **Clone the repository**:

   ```bash
   git clone https://github.com/Vedant005/Anikastha.git
   cd Anikastha
   ```

2. **Configure environment variables**:

   ```bash
   cp .env.example .env
   # Edit .env and fill in your GITHUB_APP_ID, GITHUB_WEBHOOK_SECRET, and LLM API Key
   ```

3. **Start all services**:

   ```bash
   docker compose up -d
   ```

   This spins up:
   - `postgres` (Port 5432)
   - `redis` (Port 6379)
   - `backend` (FastAPI at `http://localhost:8000`)
   - `worker` (ARQ background job consumer)
   - `frontend` (Next.js Dashboard at `http://localhost:3000`)

4. **Verify health**:
   ```bash
   curl http://localhost:8000/healthz
   ```

---

### Option 2: Native Local Development

#### 1. Start Infrastructure (PostgreSQL & Redis)

```bash
docker compose up -d postgres redis
```

#### 2. Setup and Run Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\Activate.ps1

# Install dependencies in editable mode
pip install -e ".[dev]"

# Run database migrations
alembic upgrade head

# Start FastAPI API server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# In a separate terminal, start the ARQ worker
arq app.worker.worker.WorkerSettings
```

#### 3. Setup and Run Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start Next.js development server
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## Supported LLM Providers

Anikastha features a unified **Multi-Provider LLM Factory** (`app/review_engine/llm_factory.py`) supporting:

| Provider                          | `LLM_PROVIDER` Setting | Required Environment Variable | Default Model                       |
| :-------------------------------- | :--------------------- | :---------------------------- | :---------------------------------- |
| **Google Gemini** (Default)       | `gemini`               | `GEMINI_API_KEY`              | `gemini-2.5-flash`                  |
| **OpenAI**                        | `openai`               | `OPENAI_API_KEY`              | `gpt-4o`                            |
| **Anthropic**                     | `anthropic`            | `ANTHROPIC_API_KEY`           | `claude-3-5-sonnet-20241022`        |
| **Groq**                          | `groq`                 | `GROQ_API_KEY`                | `llama-3.3-70b-versatile`           |
| **OpenRouter**                    | `openrouter`           | `OPENROUTER_API_KEY`          | `anthropic/claude-3.5-sonnet`       |
| **Hugging Face**                  | `huggingface`          | `HUGGINGFACE_API_KEY`         | `meta-llama/Llama-3.3-70B-Instruct` |
| **Custom / Local (vLLM, Ollama)** | `custom`               | `LLM_BASE_URL`                | Configurable                        |

### High-Traffic & Resilience Tuning

| Environment Variable | Default | Description |
| :--- | :--- | :--- |
| `WEBHOOK_DELIVERY_TTL_SECONDS` | `86400` | TTL (seconds) for `X-GitHub-Delivery` duplicate webhook filtering in Redis |
| `PR_DEBOUNCE_SECONDS` | `5` | Defer window (seconds) for rapid `synchronize` pushes on the same PR |
| `GITHUB_FETCH_CONCURRENCY` | `10` | Max concurrent `get_file_content` calls per PR |
| `LLM_HUNK_CONCURRENCY` | `5` | Max concurrent LLM hunk analysis calls per PR |
| `MAX_HUNKS_PER_PR` | `100` | Safety cap on total hunks analyzed by the code specialist per PR |
| `OSV_CACHE_TTL_SECONDS` | `21600` | Shared Redis cache TTL (6 hours) for OSV.dev vulnerability details |
| `LICENSE_CACHE_TTL_SECONDS` | `86400` | Shared Redis cache TTL (24 hours) for SPDX package license lookups |
| `HTTP_MAX_RETRIES` | `3` | Max retry attempts for rate-limited (`429`/`403`) or transient GitHub HTTP calls |
| `LLM_MAX_RETRIES` | `3` | Max retry attempts for rate-limited or transient LLM provider calls |
| `RETRY_BASE_DELAY_SECONDS` | `1.0` | Initial exponential backoff delay (seconds) |
| `RETRY_MAX_DELAY_SECONDS` | `30.0` | Maximum backoff delay cap (seconds) |
| `LLM_FALLBACK_PROVIDER` | `""` | Optional secondary LLM provider (e.g., `openai`, `groq`) if primary fails |
| `LLM_FALLBACK_MODEL` | `""` | Optional model override for `LLM_FALLBACK_PROVIDER` |

---

## Model Context Protocol (MCP) Integration

Anikastha exposes a native **Model Context Protocol (MCP)** server supporting both `stdio` (local IDE agents) and Server-Sent Events (`SSE` at `http://localhost:8000/mcp/sse`). This empowers AI coding assistants inside **Cursor, Claude Desktop, Windsurf, VS Code (Cline / Continue), and JetBrains** to run pre-commit scans on git diffs, inspect PR review verdicts, and query security policies directly from the editor.

### Available MCP Tools & Capabilities

| Tool                 | Parameters                                    | Description                                                                                                                                                                                                                                                                                                    |
| :------------------- | :-------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `scan_local_diff`    | `diff_content`, `repo_name`                   | Analyzes unstaged or staged git unified diffs for SQL injection (`CWE-89`), hardcoded secrets (`CWE-798`), command injection (`CWE-78`), unsafe deserialization (`CWE-502`), bare exceptions (`CWE-391`), and async event loop blocking (`CWE-400`). Returns exact line coordinates and ````suggestion blocks. |
| `audit_pull_request` | `repo_full_name`, `pr_number`                 | Retrieves live PR-Sentinel audit results, verified findings, CVE status, and security metrics for any open PR.                                                                                                                                                                                                 |
| `get_repo_policy`    | `repo_full_name`                              | Retrieves active blocking severities, banned packages, and allowed licenses.                                                                                                                                                                                                                                   |
| `explain_finding`    | `cwe`, `title`, `description`, `code_snippet` | In-depth architectural explanation and attack surface breakdown for a vulnerability.                                                                                                                                                                                                                           |
| `suggest_patch`      | `cwe`, `code_snippet`, `language`             | Returns production-ready replacement suggestion blocks based on CWE pattern.                                                                                                                                                                                                                                   |

### MCP Resources & Prompts

- **Resources**:
  - `anikastha://policy/{repo_full_name}`: Active security policy rules in JSON.
  - `anikastha://reviews/{review_id}`: Review status, verdict, and findings by review UUID.
- **Prompts**:
  - `security-precommit-check`: Adversarial security review template for AI coding agents inspecting local diffs.
  - `explain-cwe-remediation`: Step-by-step remediation guide adhering to secure coding standards.

### IDE Setup

#### 1. Cursor Setup

Add to `.cursor/mcp.json` (or your Cursor Settings -> Features -> MCP):

```json
{
  "mcpServers": {
    "anikastha": {
      "command": "python",
      "args": ["-m", "app.mcp", "--transport", "stdio"],
      "cwd": "${workspaceFolder}/backend",
      "env": {
        "PYTHONPATH": "${workspaceFolder}/backend"
      }
    }
  }
}
```

#### 2. Claude Desktop Setup

Add to `%APPDATA%\Claude\claude_desktop_config.json` (Windows) or `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS):

```json
{
  "mcpServers": {
    "anikastha": {
      "command": "python",
      "args": ["-m", "app.mcp", "--transport", "stdio"],
      "cwd": "/path/to/Anikastha/backend",
      "env": {
        "PYTHONPATH": "/path/to/PrSenAnikasthatinel/backend"
      }
    }
  }
}
```

#### 3. CLI Runner

Run the MCP server directly from the terminal or in pre-commit hooks:

```bash
cd backend
python -m app.mcp --transport stdio
```

_For Windsurf, VS Code (Cline/Continue), and JetBrains configuration guides, see [mcp_configs/README.md](mcp_configs/README.md)._

---

## Running Tests & Linters

### Backend Test Suite (Pytest + Coverage)

```bash
cd backend
pytest -v --cov=app --cov-report=term-missing
```

_Current test suite: **91 passed tests** covering AST parsing, git diff coordinate validation, OSV.dev batch queries, LangGraph review pipelines, parallel file/hunk processing, shared Redis caching, Redis Pub/Sub SSE streaming, GitHub/LLM rate-limit retries & fallback, GitHub comment publishing, webhook deduplication & debouncing, Model Context Protocol (MCP) server tools, and REST/SSE endpoints._

### Code Quality (Ruff)

```bash
cd backend
ruff check .
```

### Frontend Typecheck & Build

```bash
cd frontend
npx tsc --noEmit
npm run build
```

---

## License

This project is licensed under the Apache 2.0 License. See the [LICENSE](LICENSE) file for details.
