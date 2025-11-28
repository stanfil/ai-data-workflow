# Research & Technology Decisions

**Feature**: AI-Driven Content Creation Workflow
**Date**: 2025-11-20
**Status**: Complete

## Overview

This document captures technology decisions, best practices research, and integration
patterns for building an AI-native content creation platform. All decisions align with
the AI Native Architecture Constitution principles.

## Technology Stack Decisions

### 1. Workflow Orchestration: LangGraph

**Decision**: Use LangGraph for stateful AI workflow orchestration

**Rationale**:
- **Cyclic Workflows**: Supports review-and-rewrite loops (draft → review → regenerate)
- **State Persistence**: Built-in checkpointing for workflow state recovery
- **Human-in-the-Loop**: Explicit interrupt points for manual approval/feedback
- **Graph Visualization**: Auto-generates Mermaid diagrams for workflow debugging
- **LangChain Integration**: Seamless integration with LangChain agents and tools

**Alternatives Considered**:
- **LlamaIndex Workflows**: Good for RAG workflows but less mature for complex cycles
- **Pure LangChain Chains**: Linear only, cannot express feedback loops
- **Custom State Machine**: Reinventing the wheel, no ecosystem tooling

**Best Practices**:
- Define workflow graphs in `src/workflows/` as Python classes
- Use Pydantic models for state schemas (type safety + validation)
- Implement checkpoints after each LLM call (expensive operations)
- Add timeout limits per node (prevent infinite loops)
- Version workflow definitions alongside code

**References**:
- LangGraph Docs: https://langchain-ai.github.io/langgraph/
- Cyclic Workflows Tutorial: https://langchain-ai.github.io/langgraph/tutorials/multi_agent/

---

### 2. Backend Framework: FastAPI

**Decision**: Use FastAPI with async/await for all I/O-bound operations

**Rationale**:
- **Async Performance**: Native asyncio support for concurrent LLM/DB/HTTP requests
- **Pydantic Integration**: Built-in validation prevents malformed LLM prompts
- **Auto-Generated Docs**: OpenAPI schema at `/docs` for frontend integration
- **Type Safety**: Full mypy support reduces runtime errors
- **Production Ready**: Used by Netflix, Uber for high-performance APIs

**Alternatives Considered**:
- **Flask**: Synchronous by default, poor async support
- **Django**: Heavyweight ORM overkill for microservice architecture
- **Sanic**: Fast but smaller ecosystem than FastAPI

**Best Practices**:
- Use `async def` for all route handlers calling DB/LLM/external APIs
- Implement dependency injection for database sessions and LLM clients
- Add middleware for: request logging, CORS, rate limiting, authentication
- Structure routes by domain (resources.py, drafts.py, platforms.py)
- Use background tasks (`BackgroundTasks`) for async publishing workflows

**Performance Targets**:
- Non-LLM endpoints: <500ms p95
- LLM workflows: <5s p95 (with timeout fallbacks)
- Concurrent requests: 100+ with uvicorn workers

**References**:
- FastAPI Docs: https://fastapi.tiangolo.com/
- Async Best Practices: https://fastapi.tiangolo.com/async/

---

### 3. Database: PostgreSQL 15+ with pgvector

**Decision**: Use PostgreSQL with pgvector extension for unified structured + vector storage

**Rationale**:
- **Unified Storage**: Eliminates sync issues between relational and vector DBs
- **Semantic Search**: pgvector enables cosine similarity for deduplication and RAG
- **ACID Compliance**: Critical for workflow state consistency
- **Proven at Scale**: Handles millions of vectors (Discord, Notion use pgvector)
- **Cost Efficiency**: Single database reduces infrastructure complexity

**Alternatives Considered**:
- **Separate Vector DB (Pinecone/Weaviate)**: Adds sync complexity, extra costs
- **Elasticsearch**: Text search only, no native vector support
- **ChromaDB**: Good for dev but not production-ready at scale

**Vector Index Strategy**:
- Use HNSW index for >10k resources (better recall than IVFFlat)
- Embedding dimension: 1536 (OpenAI text-embedding-ada-002)
- Similarity metric: Cosine distance (pgvector `<=>` operator)
- Index creation: `CREATE INDEX ON resources USING hnsw (embedding vector_cosine_ops);`

**Best Practices**:
- Use SQLAlchemy 2.0 async engine for connection pooling
- Store embeddings as `vector(1536)` column type
- Partition tables if >1M resources per creator (unlikely in MVP)
- Use Alembic for schema migrations
- Enable pgvector extension: `CREATE EXTENSION IF NOT EXISTS vector;`

**Performance**:
- Deduplication query (<500ms for 100k resources with HNSW index)
- Full-text search: Use built-in `tsvector` for keyword search alongside vectors

**References**:
- pgvector GitHub: https://github.com/pgvector/pgvector
- HNSW vs IVFFlat: https://github.com/pgvector/pgvector#indexing

---

### 4. Multi-Model AI Strategy

**Decision**: Strategic model routing based on task complexity and cost

**Model Assignment**:

| Task | Model | Rationale | Cost Estimate |
|------|-------|-----------|---------------|
| Resource summarization | GPT-4o Mini | Fast, cheap, 2-3 sentence summaries | $0.001/summary |
| Relevance scoring | GPT-4o Mini | Numeric scoring (0-100) | $0.0005/score |
| Draft generation | Claude 3.5 Sonnet | Long-form writing quality, 100k context | $0.05/draft |
| Platform adaptation | Claude 3.5 Sonnet | Nuanced tone/format control | $0.01/adaptation |
| Image generation | Flux Schnell | Open source, self-hosted option | $0.02/image |
| Compliance check | GPT-4o Mini | Keyword/pattern matching | $0.001/check |

**Cost Optimization**:
- Use GPT-4o Mini for cheap/fast tasks (<1000 tokens)
- Reserve Claude 3.5 for quality-critical long-form content
- Cache embeddings (don't regenerate for unchanged content)
- Implement exponential backoff to avoid rate limit charges

**Fallback Strategy**:
- Primary: Claude 3.5 Sonnet for drafting
- Fallback: GPT-4o (if Claude API unavailable)
- Emergency: Retry with exponential backoff (3 attempts max)

**Best Practices**:
- Abstract LLM calls in `llm_service.py` for easy model swapping
- Log token counts per request for cost attribution
- Set max_tokens limits to prevent runaway costs
- Use structured outputs (JSON mode) for agent responses

**References**:
- OpenAI Pricing: https://openai.com/api/pricing/
- Claude Pricing: https://www.anthropic.com/pricing
- Flux: https://github.com/black-forest-labs/flux

---

### 5. Embedding Strategy: OpenAI text-embedding-ada-002

**Decision**: Use OpenAI ada-002 for resource embeddings (deduplication + semantic search)

**Rationale**:
- **Cost-Effective**: $0.0001 per 1k tokens (1M resources = ~$10)
- **1536 Dimensions**: Good balance of quality vs storage size
- **Widely Supported**: pgvector, LangChain, all major tools compatible
- **Multilingual**: Supports Chinese + English (required for MVP)

**Alternatives Considered**:
- **Open Source (SentenceTransformers)**: Self-host costs > API for MVP scale
- **Cohere Embed**: More expensive ($0.0001 vs $0.00004 per 1k tokens)
- **Voyage AI**: Specialized but overkill for MVP

**Deduplication Threshold**:
- Cosine similarity >0.85 = duplicate
- 0.70-0.85 = similar (flag for review)
- <0.70 = unique

**Best Practices**:
- Cache embeddings (store in DB, don't regenerate)
- Batch embedding requests (50-100 texts per API call)
- Normalize text before embedding (lowercase, remove URLs/emojis)
- Use async batching in `embedding_service.py`

**Storage**:
- Vector column: 1536 dimensions × 4 bytes (float32) = 6KB per resource
- 100k resources = ~600MB vectors (acceptable for PostgreSQL)

**References**:
- OpenAI Embeddings: https://platform.openai.com/docs/guides/embeddings

---

### 6. Platform API Integration

**Decision**: Use official platform SDKs + OAuth2 where available, custom adapters otherwise

**Platform Support Matrix**:

| Platform | API | Auth Method | Difficulty | MVP Priority |
|----------|-----|-------------|------------|--------------|
| Twitter/X | Twitter API v2 | OAuth 2.0 | Medium | P1 (Easy, good docs) |
| 小红书 | Open Platform API | OAuth 2.0 | High | P1 (Chinese market critical) |
| YouTube | YouTube Data API v3 | OAuth 2.0 | Low | P2 (Good docs, complex video upload) |
| 抖音 | Open Platform | OAuth 2.0 | High | P3 (Closed platform) |
| WeChat | Official Account API | Access Token | High | P3 (Enterprise verification required) |

**Implementation Strategy**:
- Create adapter pattern in `platform_service.py`
- Each platform = separate adapter class (TwitterAdapter, XiaohongshuAdapter)
- Common interface: `publish(content, media, schedule_time) → PostResult`
- Store OAuth tokens encrypted in database
- Implement token refresh logic (background task)

**Error Handling**:
- Retry logic: 3 attempts with exponential backoff
- Rate limit detection: Parse `X-RateLimit-*` headers, delay next request
- Partial failure: If Twitter succeeds but 小红书 fails, mark partial success
- Dead letter queue: Store failed posts for manual retry

**Best Practices**:
- Use `httpx` async client for API requests
- Mock platform APIs in tests (use `respx` library)
- Log all API responses (status code, headers, body) for debugging
- Implement circuit breaker pattern for failing platforms

**References**:
- Twitter API: https://developer.twitter.com/en/docs/twitter-api
- 小红书 Open Platform: https://open.xiaohongshu.com/
- YouTube Data API: https://developers.google.com/youtube/v3

---

### 7. Testing Strategy

**Decision**: Multi-layer testing with mocked LLM responses for cost efficiency

**Test Pyramid**:

1. **Unit Tests (60% of tests)**
   - Test individual functions in isolation
   - Mock all external dependencies (DB, LLM, HTTP)
   - Focus: business logic, data transformations, validators
   - Tool: pytest with pytest-mock

2. **Integration Tests (30% of tests)**
   - Test workflows end-to-end with recorded LLM fixtures
   - Use real PostgreSQL (testcontainers or Docker Compose)
   - Mock platform APIs (Twitter, 小红书)
   - Focus: workflow state transitions, error handling
   - Tool: pytest-asyncio + recorded LLM responses

3. **Contract Tests (10% of tests)**
   - Validate API contracts (OpenAPI schema compliance)
   - Ensure Pydantic models match OpenAPI definitions
   - Tool: schemathesis or openapi-core

**LLM Test Fixtures**:
- Record actual LLM responses during development
- Store in `tests/integration/fixtures/llm_responses.json`
- Replay in tests (deterministic, fast, no API costs)
- Update fixtures when prompt templates change

**Best Practices**:
- Use `pytest-asyncio` for testing async functions
- Use `pytest-mock` to mock external APIs
- Use `testcontainers-python` for PostgreSQL in CI/CD
- Achieve >80% code coverage (exclude Pydantic model declarations)
- Run fast unit tests on every commit, integration tests on PR

**References**:
- pytest-asyncio: https://pytest-asyncio.readthedocs.io/
- testcontainers: https://testcontainers-python.readthedocs.io/

---

### 8. Observability & Logging

**Decision**: Use structlog for structured JSON logging, track all AI operations

**Logging Architecture**:
- **Format**: JSON (parseable by log aggregators)
- **Library**: structlog (Python native structured logging)
- **Sink**: stdout (container logs) → CloudWatch/ECS Logs in production
- **Fields**: timestamp, level, message, user_id, request_id, cost_estimate

**AI Operation Logging**:
Every LLM call MUST log:
```json
{
  "timestamp": "2025-11-20T10:00:00Z",
  "level": "info",
  "operation": "draft_generation",
  "model": "claude-3.5-sonnet",
  "prompt_tokens": 5000,
  "completion_tokens": 1500,
  "total_tokens": 6500,
  "latency_ms": 4200,
  "cost_usd": 0.048,
  "user_id": "user_123",
  "request_id": "req_abc",
  "success": true
}
```

**Cost Tracking**:
- Aggregate logs daily for cost reports
- Store summaries in `ai_operation_log` table for dashboard
- Alert if daily costs exceed threshold ($5/user)

**Metrics to Track**:
- LLM latency (p50, p95, p99)
- LLM error rate (failures / total calls)
- Cost per user per day
- Deduplication accuracy (manual spot checks)
- Platform publishing success rate

**Best Practices**:
- Use correlation IDs (request_id) across service calls
- Log errors with full stack traces
- Don't log sensitive data (API keys, user passwords)
- Use log levels appropriately (DEBUG, INFO, WARNING, ERROR)

**References**:
- structlog: https://www.structlog.org/en/stable/

---

### 9. Frontend: React + TypeScript

**Decision**: Use React with TypeScript for the web dashboard

**Rationale**:
- **Type Safety**: TypeScript prevents API contract mismatches
- **Ecosystem**: Large component library (Ant Design, MUI)
- **Developer Experience**: Hot reload, mature tooling (Vite)
- **Async State**: React Query for API state management

**Component Architecture**:
- **Pages**: Dashboard, Sources, Analytics (top-level routes)
- **Components**: ResourcePool, DraftEditor, PlatformPreview (reusable UI)
- **Services**: API client wrapper (axios with TypeScript types)
- **State Management**: React Query for server state, Context API for UI state

**Best Practices**:
- Generate TypeScript types from OpenAPI schema (use `openapi-typescript`)
- Use React Query for caching and optimistic updates
- Implement error boundaries for graceful failure handling
- Use Vite for fast build times (<3s dev server start)

**References**:
- React Query: https://tanstack.com/query/latest
- openapi-typescript: https://github.com/drwpow/openapi-typescript

---

### 10. Containerization & Deployment

**Decision**: Docker multi-stage builds + Docker Compose for orchestration

**Container Strategy**:
- **Backend**: Python 3.11-slim base image, multi-stage build (build → runtime)
- **Frontend**: Node.js build stage → nginx serve static files
- **Database**: Official postgres:15 image with pgvector extension
- **Orchestration**: docker-compose.yml for local dev, ECS task definitions for production

**Multi-Stage Dockerfile (Backend)**:
```dockerfile
# Build stage
FROM python:3.11-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Runtime stage
FROM python:3.11-slim
WORKDIR /app
COPY --from=builder /root/.local /root/.local
COPY src/ ./src/
ENV PATH=/root/.local/bin:$PATH
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Docker Compose Services**:
- `backend`: FastAPI app (port 8000)
- `frontend`: Nginx serving React build (port 80)
- `db`: PostgreSQL 15 with pgvector (port 5432)
- `redis`: Optional for task queues (future)

**Environment Configuration**:
- Use `.env` file for secrets (never commit to git)
- Template: `.env.example` with placeholder values
- Required vars: `OPENROUTER_API_KEY`, `DATABASE_URL`, `SECRET_KEY`

**Best Practices**:
- Tag images with semantic versions (e.g., `backend:1.0.0`)
- Use health checks in docker-compose.yml
- Mount volumes for development (hot reload)
- Use build cache optimization (COPY requirements.txt before code)

**References**:
- Docker Multi-Stage: https://docs.docker.com/build/building/multi-stage/
- Docker Compose: https://docs.docker.com/compose/

---

## Integration Patterns

### Content Collection Workflow

```mermaid
graph TD
    A[Scheduled Trigger] --> B[Fetch from Sources]
    B --> C[Parse Content]
    C --> D[Generate Embeddings]
    D --> E[Deduplication Check]
    E -->|Unique| F[AI Summarization]
    E -->|Duplicate| G[Skip]
    F --> H[Relevance Scoring]
    H --> I[Store in DB]
    I --> J[Update Dashboard]
```

**Implementation Notes**:
- Use APScheduler for hourly triggers
- Batch embedding generation (50 resources per API call)
- pgvector cosine similarity for deduplication
- Store raw content + embeddings + metadata in single transaction

---

### Draft Generation Workflow (LangGraph)

```mermaid
graph TD
    A[User Selects Resources] --> B[Draft Agent: Generate v1]
    B --> C[Quality Check]
    C -->|Pass| D[Return Draft]
    C -->|Fail| E[Feedback Prompt]
    E --> B
    D --> F[User Review]
    F -->|Approve| G[Finalize]
    F -->|Request Changes| H[User Feedback]
    H --> B
```

**Implementation Notes**:
- Max 5 iterations to prevent infinite loops
- Save draft versions at each iteration
- Use LangGraph conditional edges for quality gate
- Checkpoint state after each LLM call (recovery on failure)

---

## Security Considerations

### API Key Management
- Store keys in environment variables (`.env` file)
- Encrypt platform OAuth tokens in database (use `cryptography.fernet`)
- Never log API keys or OAuth tokens
- Rotate keys quarterly

### Input Validation
- Validate all user inputs with Pydantic models
- Sanitize URLs before fetching (prevent SSRF)
- Limit file uploads (max 10MB for images)
- Rate limit API endpoints (100 req/min per user)

### Database Security
- Use parameterized queries (SQLAlchemy ORM, not raw SQL)
- Enable SSL for PostgreSQL connections in production
- Restrict database user permissions (no DROP TABLE)
- Regular backups (daily snapshots)

---

## Summary of Key Decisions

| Component | Technology | Justification |
|-----------|------------|---------------|
| Workflow Orchestration | LangGraph | Cyclic workflows, state persistence |
| Backend Framework | FastAPI | Async performance, Pydantic validation |
| Database | PostgreSQL 15 + pgvector | Unified structured + vector storage |
| LLM Strategy | Multi-model routing | Cost optimization, task-specific quality |
| Embeddings | OpenAI ada-002 | Cost-effective, multilingual |
| Frontend | React + TypeScript | Type safety, mature ecosystem |
| Testing | pytest + mocked LLM | Fast, deterministic, no API costs |
| Logging | structlog | Structured JSON, cost tracking |
| Deployment | Docker Compose | Consistent environments, easy scaling |

**Next Steps**: Proceed to Phase 1 (Data Model, Contracts, Quickstart)

---

## Addendum: OpenRouter Unified LLM Gateway

**Date**: 2025-11-21
**Status**: Proposed Enhancement

### Background

用户请求将现有的多 API Key 方案（OpenAI + Anthropic）替换为 **OpenRouter 统一网关**，实现：
- 单一 API Key 访问多模型厂商
- 动态模型切换
- 统一的成本追踪

### Decision: Use OpenRouter as Unified LLM Gateway

**Rationale**:
1. **简化密钥管理**: 一个 API Key 访问 200+ 模型（OpenAI, Anthropic, Google, Meta, Mistral 等）
2. **统一 API 格式**: OpenRouter 兼容 OpenAI API 格式，迁移成本低
3. **内置 Fallback**: 支持模型优先级列表，自动降级
4. **成本透明**: 提供实时 token 消耗和成本 API

**Alternatives Considered**:

| 方案 | 优点 | 缺点 | 决定 |
|------|------|------|------|
| 多 API Key (现状) | 直连厂商 | 需管理多个 Key，无统一 fallback | ❌ 放弃 |
| LiteLLM Proxy | 可自托管 | 需额外部署和维护基础设施 | ❌ 复杂度高 |
| **OpenRouter** | 托管服务，OpenAI 兼容 | 依赖第三方 | ✅ 采纳 |

### Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    AI Content Workflow                       │
│  ┌─────────────────────────────────────────────────────┐    │
│  │               LLMService (Unified)                   │    │
│  │  ┌───────────────────────────────────────────────┐  │    │
│  │  │           OpenRouterClient                     │  │    │
│  │  │  - Base URL: https://openrouter.ai/api/v1     │  │    │
│  │  │  - API Key: OPENROUTER_API_KEY                │  │    │
│  │  │  - Format: OpenAI-compatible                   │  │    │
│  │  └───────────────────────────────────────────────┘  │    │
│  │                        │                             │    │
│  │           ┌────────────┼────────────┐               │    │
│  │           ▼            ▼            ▼               │    │
│  │      Embedding    Summarization   Drafting          │    │
│  │      (ada-002)    (gpt-4o-mini)   (claude-3.5)     │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
              ┌─────────────────────────────┐
              │        OpenRouter           │
              │  (Unified LLM Gateway)      │
              │  ┌──────────────────────┐  │
              │  │  Model Router        │  │
              │  │  - Priority routing  │  │
              │  │  - Auto fallback     │  │
              │  │  - Load balancing    │  │
              │  └──────────────────────┘  │
              └─────────────────────────────┘
                            │
          ┌─────────────────┼─────────────────┐
          ▼                 ▼                 ▼
    ┌──────────┐     ┌──────────┐     ┌──────────┐
    │  OpenAI  │     │ Anthropic│     │  Google  │
    │ GPT-4o   │     │ Claude   │     │ Gemini   │
    │ GPT-4o-m │     │ 3.5/3    │     │ Pro/1.5  │
    └──────────┘     └──────────┘     └──────────┘
```

### Environment Variable Changes

```bash
# Unified API Key (单一 Key)
OPENROUTER_API_KEY=sk-or-xxx
LLM_PROVIDER=openrouter
```

### Model Identifier Mapping

```python
MODEL_MAPPING = {
    # Embeddings
    "text-embedding-ada-002": "openai/text-embedding-ada-002",

    # Fast/Cheap (summarization, scoring)
    "gpt-4o-mini": "openai/gpt-4o-mini",
    "gpt-4o-mini-2024-07-18": "openai/gpt-4o-mini-2024-07-18",

    # High-quality drafting
    "claude-3-5-sonnet": "anthropic/claude-3.5-sonnet",
    "claude-3-5-sonnet-20241022": "anthropic/claude-3.5-sonnet-20241022",

    # Alternatives
    "gpt-4o": "openai/gpt-4o",
    "gpt-4o-2024-11-20": "openai/gpt-4o-2024-11-20",
    "gemini-pro": "google/gemini-pro",
    "gemini-1.5-pro": "google/gemini-pro-1.5",
    "mistral-large": "mistralai/mistral-large-latest",
    "llama-3.1-70b": "meta-llama/llama-3.1-70b-instruct",
}
```

### Fallback Chain Configuration

```python
FALLBACK_CHAINS = {
    "drafting": [
        "anthropic/claude-3.5-sonnet",
        "openai/gpt-4o",
        "google/gemini-pro-1.5",
    ],
    "summarization": [
        "openai/gpt-4o-mini",
        "anthropic/claude-3-haiku",
        "mistralai/mistral-small",
    ],
    "embedding": [
        "openai/text-embedding-ada-002",
        # Note: Few alternatives for embeddings via OpenRouter
    ],
}
```

### OpenRouter API Details

**Base Configuration**:
- **Base URL**: `https://openrouter.ai/api/v1`
- **Authentication**: `Authorization: Bearer {OPENROUTER_API_KEY}`
- **Required Headers**:
  ```
  HTTP-Referer: https://your-app.com (可选，用于排名)
  X-Title: AI Content Workflow (可选，显示在 OpenRouter 日志)
  ```

**Request Format (OpenAI Compatible)**:
```python
import httpx

# Chat Completion
response = await httpx.AsyncClient().post(
    "https://openrouter.ai/api/v1/chat/completions",
    headers={
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "HTTP-Referer": "https://your-app.com",
        "X-Title": "AI Content Workflow",
    },
    json={
        "model": "anthropic/claude-3.5-sonnet",
        "messages": [{"role": "user", "content": "Hello"}],
        "max_tokens": 1000,
    }
)

# Embeddings
response = await httpx.AsyncClient().post(
    "https://openrouter.ai/api/v1/embeddings",
    headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}"},
    json={
        "model": "openai/text-embedding-ada-002",
        "input": "Your text here",
    }
)
```

### Cost Tracking via OpenRouter

OpenRouter 提供统一的定价 API：

```python
# 获取模型列表和定价
GET https://openrouter.ai/api/v1/models

# Response format
{
  "data": [
    {
      "id": "anthropic/claude-3.5-sonnet",
      "name": "Claude 3.5 Sonnet",
      "pricing": {
        "prompt": "0.000003",  # per token
        "completion": "0.000015"
      },
      "context_length": 200000
    }
  ]
}
```

### Implementation Plan

**Phase 1: Core Client Replacement** (2-3 hours)
1. 创建 `OpenRouterClient` 替换现有客户端
2. 实现模型名称映射
3. 统一错误处理和重试逻辑

**Phase 2: Dynamic Model Selection** (2 hours)
1. 实现按任务类型选择模型
2. 支持运行时模型切换（通过环境变量或配置）
3. 添加 fallback 逻辑

**Phase 3: Cost Optimization** (1 hour)
1. 定期同步模型定价
2. 按模型统计成本
3. 支持基于成本的模型路由

### Files to Modify

| 文件 | 变更 |
|------|------|
| `.env.example` | 添加 `OPENROUTER_API_KEY`，注释掉旧 Keys |
| `backend/src/config/settings.py` | 更新设置类，支持 OpenRouter |
| `backend/src/services/llm_service.py` | 重构为 OpenRouter 客户端 |
| `backend/src/services/embedding_service.py` | 统一到 OpenRouter |
| `backend/src/services/cost_tracker.py` | 更新定价逻辑（动态获取） |

### Benefits Summary

| 维度 | 改进 |
|------|------|
| API Key 管理 | 1 个 Key 替代 2+ 个 |
| 模型切换 | 无需修改代码，改配置即可 |
| Fallback | 自动降级到备选模型 |
| 成本追踪 | 统一 API，无需聚合多源 |
| 扩展性 | 新增模型只需改映射表 |

### References

- OpenRouter Docs: https://openrouter.ai/docs
- OpenRouter Models: https://openrouter.ai/models
- OpenRouter Pricing: https://openrouter.ai/docs#models
