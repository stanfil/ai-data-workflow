<!--
SYNC IMPACT REPORT
==================
Version change: 1.0.0 → 1.1.0
Constitution updated with language and Docker Compose requirements

Changes in v1.1.0:
- 添加"语言与文档规范"到 Development Workflow 部分
  - 明确中文为文档和对话主要语言
  - 代码标识符保持英文
- 更新 Technology Constraints
  - 明确 Docker Compose V2 命令格式要求

Principles defined:
- I. Container-First Architecture
- II. LLM-Driven Orchestration
- III. API-First Design
- IV. Vector-Enabled Data Storage
- V. Multi-Model AI Strategy
- VI. Observability & Cost Control

Templates requiring updates:
- ✅ plan-template.md (Constitution Check section ready)
- ✅ spec-template.md (Requirements templates ready)
- ✅ tasks-template.md (Task categorization ready)

Follow-up TODOs:
- None - all placeholders filled
-->

# AI Native Architecture Constitution

## Core Principles

### I. Container-First Architecture

Every service MUST be containerized using Docker. Deployment orchestration uses Docker
Compose for local development and cloud deployment (AWS/阿里云).

**Non-negotiable rules**:
- All services MUST have a `Dockerfile` with multi-stage builds
- All services MUST be orchestrable via `docker-compose.yml`
- Environment configuration MUST use `.env` files, never hardcoded
- Images MUST be tagged with semantic versions

**Rationale**: Container-first ensures consistent environments across development,
testing, and production. One-command deployment (`docker-compose up`) eliminates
environment-specific bugs and accelerates onboarding.

### II. LLM-Driven Orchestration

Workflow orchestration MUST use stateful graph-based frameworks (LangGraph or
LlamaIndex Workflows), NOT simple linear chains.

**Non-negotiable rules**:
- All LLM workflows MUST support cycles (e.g., review-and-rewrite loops)
- State persistence MUST be explicit and recoverable
- Human-in-the-loop checkpoints MUST be definable at any graph node
- Workflow definitions MUST be version-controlled as code

**Rationale**: AI workflows require iterative refinement cycles that linear chains
cannot express. Graph-based orchestration enables quality gates, human feedback
loops, and complex multi-agent collaboration patterns.

### III. API-First Design

All backend services MUST be built with FastAPI using async/await for I/O operations.

**Non-negotiable rules**:
- All endpoints MUST be async (`async def`) for database and LLM calls
- API contracts MUST be defined via Pydantic models with validation
- OpenAPI documentation MUST be auto-generated and accessible at `/docs`
- Rate limiting and timeout policies MUST be explicit per endpoint

**Rationale**: FastAPI's async support is essential for concurrent LLM inference,
web scraping, and database operations. Pydantic validation prevents malformed data
from reaching LLM prompts, reducing errors and costs.

### IV. Vector-Enabled Data Storage

PostgreSQL with pgvector extension MUST be used for all persistent storage,
combining structured data and semantic search.

**Non-negotiable rules**:
- All entities requiring semantic search MUST store embeddings as `vector` type
- Embedding dimension MUST match the model (e.g., 1536 for OpenAI ada-002)
- Vector indexes (HNSW or IVFFlat) MUST be created for >10k records
- Task state and metadata MUST be stored as structured columns, NOT JSON blobs

**Rationale**: Unified storage eliminates data sync issues between relational and
vector databases. pgvector enables semantic deduplication, content clustering, and
RAG without additional infrastructure.

### V. Multi-Model AI Strategy

LLM selection MUST be task-specific: GPT-4o for complex reasoning, Claude 3.5 Sonnet
for long-form writing and code generation, Flux/Midjourney for image generation.

**Non-negotiable rules**:
- Model selection rationale MUST be documented in code comments
- All LLM calls MUST include timeout (30s default) and retry logic (3 attempts)
- API costs MUST be tracked per request (log token counts and model pricing)
- Fallback models MUST be defined for critical paths (e.g., GPT-4o → Claude 3.5)

**Rationale**: No single model excels at all tasks. Strategic model routing optimizes
quality-cost tradeoffs. Mandatory fallbacks ensure system resilience against API
outages or rate limits.

### VI. Observability & Cost Control

All LLM operations, database queries, and external API calls MUST be instrumented
with structured logging and cost tracking.

**Non-negotiable rules**:
- All LLM requests MUST log: model, prompt tokens, completion tokens, latency, cost
- All database queries MUST log: query duration, rows affected
- Logs MUST be structured JSON for parsing (use `structlog` or equivalent)
- Daily cost reports MUST be auto-generated from logs

**Rationale**: LLM costs can spiral without visibility. Structured logs enable
cost attribution (per feature, per user), performance profiling, and debugging
of non-deterministic AI behaviors.

## Technology Constraints

**Mandatory Stack**:
- Language: Python 3.11+
- Backend: FastAPI
- Orchestration: LangGraph or LlamaIndex Workflows
- Database: PostgreSQL 15+ with pgvector extension
- Container Runtime: Docker + Docker Compose V2 (使用 `docker compose` 命令，非 `docker-compose`)
- AI Models: GPT-4o, Claude 3.5 Sonnet, Flux/Midjourney (via proxy)

**Prohibited Patterns**:
- Synchronous blocking calls in API handlers (use `async/await`)
- Linear LLM chains for workflows requiring feedback loops (use graphs)
- Embedding-only vector databases (use pgvector for unified storage)
- Hardcoded API keys or model names (use environment config)

## Development Workflow

**语言与文档规范**:
- 所有对话、文档、注释、commit message MUST 使用中文
- 代码标识符（变量名、函数名、类名）MUST 使用英文
- API 端点路径和参数名 MUST 使用英文
- 用户界面文本 MAY 使用中英文双语

**Feature Development**:
1. Specification MUST define user scenarios with LLM interaction flows
2. Plan MUST include workflow graph diagrams (Mermaid or ASCII)
3. Implementation MUST include contract tests for LLM prompt/response schemas
4. Deployment MUST include docker-compose validation on clean environment

**Quality Gates**:
- All PRs MUST pass: linting (ruff/black), type checking (mypy), container build
- Integration tests MUST mock LLM calls (use recorded fixtures, not live API)
- Workflow graphs MUST be validated for cycles and deadlock prevention
- Cost projections MUST be estimated based on expected traffic (tokens/day)

**LLM Prompt Engineering**:
- Prompts MUST be version-controlled as separate files (not inline strings)
- Prompt changes MUST include before/after examples in PR description
- Few-shot examples MUST be stored in database or config (not hardcoded)

## Governance

**Amendment Process**:
- Constitution changes require architecture review and approval
- Breaking changes to core principles require migration plan
- All amendments MUST update version (semantic versioning) and date below

**Compliance**:
- All features MUST pass Constitution Check in implementation plan
- Violations MUST be justified in Complexity Tracking table
- Architecture decisions conflicting with principles require documented ADR
  (Architecture Decision Record)

**Version**: 1.1.0 | **Ratified**: 2025-11-20 | **Last Amended**: 2025-11-23

**Changelog**:
- v1.1.0 (2025-11-23): 添加语言与文档规范（中文优先），明确 Docker Compose V2 要求
