# Quickstart Guide

**Feature**: AI-Driven Content Creation Workflow
**Date**: 2025-11-20
**Target Audience**: Developers setting up local development environment

## Overview

This guide walks you through setting up the AI content creation platform locally using
Docker Compose. Total setup time: **15-20 minutes**.

---

## Prerequisites

### Required Software
- **Docker Desktop** 4.20+ ([Install](https://www.docker.com/products/docker-desktop/))
- **Docker Compose** 2.18+ (included with Docker Desktop)
- **Git** 2.30+
- **Node.js** 18+ (for frontend development)
- **Python** 3.11+ (for backend development)

### API Keys (Required)
- **OpenAI API Key** ([Get key](https://platform.openai.com/api-keys))
- **Anthropic API Key** ([Get key](https://console.anthropic.com/))

### Optional API Keys (for publishing features)
- Twitter API v2 credentials
- 小红书 Open Platform credentials
- YouTube Data API v3 credentials

---

## Step 1: Clone Repository

```bash
git clone https://github.com/your-org/ai-content-workflow.git
cd ai-content-workflow
```

---

## Step 2: Configure Environment Variables

Copy the example environment file and fill in your API keys:

```bash
cp .env.example .env
```

Edit `.env` with your favorite editor:

```bash
# Required AI API Keys
OPENROUTER_API_KEY=sk-or-...
LLM_PROVIDER=openrouter

# Database Configuration
DATABASE_URL=postgresql://postgres:postgres@db:5432/content_workflow
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=content_workflow

# Application Settings
SECRET_KEY=your-secret-key-here-generate-with-openssl-rand-hex-32
ENVIRONMENT=development
LOG_LEVEL=DEBUG

# AI Model Configuration
DEFAULT_EMBEDDING_MODEL=text-embedding-ada-002
DEFAULT_DRAFT_MODEL=claude-3.5-sonnet
DEFAULT_SUMMARIZATION_MODEL=gpt-4o-mini

# Cost Tracking
DAILY_COST_ALERT_THRESHOLD=5.00  # Alert if costs exceed $5/day per user

# Platform API Keys (Optional - for publishing features)
TWITTER_API_KEY=
TWITTER_API_SECRET=
XIAOHONGSHU_APP_ID=
YOUTUBE_CLIENT_ID=

# Frontend Configuration
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

---

## Step 3: Start Services with Docker Compose

### Start all services (backend + frontend + database):

```bash
docker-compose up -d
```

This will:
1. Pull PostgreSQL 15 image with pgvector extension
2. Build backend Docker image (Python 3.11 + FastAPI)
3. Build frontend Docker image (Node.js + React + Vite)
4. Start all services

### Verify services are running:

```bash
docker-compose ps
```

Expected output:
```
NAME                    STATUS          PORTS
backend                 Up 10 seconds   0.0.0.0:8000->8000/tcp
frontend                Up 10 seconds   0.0.0.0:3000->80/tcp
db                      Up 15 seconds   0.0.0.0:5432->5432/tcp
```

---

## Step 4: Initialize Database

Run database migrations to create tables and indexes:

```bash
docker-compose exec backend alembic upgrade head
```

Expected output:
```
INFO  [alembic.runtime.migration] Running upgrade  -> 001_initial_schema
INFO  [alembic.runtime.migration] Running upgrade 001 -> 002_add_indexes
```

### (Optional) Seed with test data:

```bash
docker-compose exec backend python -m src.db.seed_data
```

This creates:
- 1 test user (email: `test@example.com`, password: `password123`)
- 5 sample content sources (RSS feeds)
- 20 sample resources with embeddings

---

## Step 5: Verify Installation

### Check backend API:

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "database": "connected",
  "version": "1.0.0"
}
```

### Access API documentation:

Open [http://localhost:8000/docs](http://localhost:8000/docs) in your browser to see
interactive OpenAPI (Swagger) documentation.

### Access frontend dashboard:

Open [http://localhost:3000](http://localhost:3000) in your browser.

Login with test credentials:
- Email: `test@example.com`
- Password: `password123`

---

## Step 6: Test Core Workflows

### 6.1 Add a Content Source

Using the frontend dashboard:
1. Navigate to **Sources** page
2. Click **Add Source**
3. Select **RSS Feed**
4. Enter URL: `https://news.ycombinator.com/rss`
5. Click **Save**

Using the API:
```bash
curl -X POST http://localhost:8000/api/v1/sources \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{
    "source_type": "rss_feed",
    "url_or_keyword": "https://news.ycombinator.com/rss",
    "fetch_frequency_minutes": 60
  }'
```

### 6.2 Manually Trigger Resource Collection

```bash
docker-compose exec backend python -m src.workflows.collection_workflow --source-id YOUR_SOURCE_ID
```

This will:
1. Fetch content from the RSS feed
2. Generate embeddings for each article
3. Deduplicate against existing resources
4. AI-summarize and score relevance
5. Store in database with status NEW

### 6.3 View Collected Resources

Frontend: Navigate to **Dashboard** → **Resource Pool**

API:
```bash
curl http://localhost:8000/api/v1/resources?status=new&page=1&page_size=10 \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### 6.4 Create a Draft

Frontend:
1. Select 3-5 resources from the pool (checkbox)
2. Click **Create Draft**
3. Enter topic: "AI Trends in 2025"
4. Enter angle: "How developers can prepare"
5. Select length: "Medium"
6. Click **Generate**

API:
```bash
curl -X POST http://localhost:8000/api/v1/drafts \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{
    "resource_ids": ["uuid1", "uuid2", "uuid3"],
    "topic": "AI Trends in 2025",
    "angle": "How developers can prepare",
    "desired_length": "medium"
  }'
```

Expected: Draft generated in <2 minutes with 800-1500 words.

### 6.5 Refine Draft with Feedback

Frontend:
1. Open draft in editor
2. Click **Request Changes**
3. Enter feedback: "add more code examples"
4. Click **Regenerate**

API:
```bash
curl -X POST http://localhost:8000/api/v1/drafts/DRAFT_ID/refine \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{
    "feedback": "add more code examples"
  }'
```

### 6.6 Generate Platform Adaptations

Frontend:
1. Finalize draft (click **Approve**)
2. Click **Adapt to Platforms**
3. Select: Twitter, 小红书, YouTube
4. Click **Generate**

API:
```bash
curl -X POST http://localhost:8000/api/v1/drafts/DRAFT_ID/adapt \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{
    "platforms": ["twitter", "xiaohongshu", "youtube"]
  }'
```

Expected: 3 platform versions generated in <90 seconds.

### 6.7 Schedule Publishing (Optional)

Frontend:
1. Review platform adaptations
2. Edit if needed
3. Click **Approve** for each
4. Click **Schedule**
5. Set date/time
6. Click **Publish**

Note: Actual publishing requires platform API credentials in `.env`.

---

## Step 7: Monitor Logs and Costs

### View backend logs:

```bash
docker-compose logs -f backend
```

Logs are structured JSON (structlog):
```json
{
  "timestamp": "2025-11-20T10:00:00Z",
  "level": "info",
  "operation": "draft_generation",
  "model": "claude-3.5-sonnet",
  "prompt_tokens": 5000,
  "completion_tokens": 1500,
  "cost_usd": 0.048,
  "user_id": "user_123"
}
```

### View cost report in dashboard:

Navigate to **Analytics** → **Cost Report** to see daily AI operation costs.

### Query database directly (debugging):

```bash
docker-compose exec db psql -U postgres -d content_workflow

# List all resources
SELECT id, title, relevance_score, status FROM resources LIMIT 10;

# Check AI operation costs for today
SELECT
  operation_type,
  COUNT(*) as calls,
  SUM(cost_usd) as total_cost
FROM ai_operation_logs
WHERE created_at >= CURRENT_DATE
GROUP BY operation_type;
```

---

## Development Workflow

### Hot Reload (Backend)

Backend code changes auto-reload with volume mount:

```bash
# docker-compose.yml already has:
volumes:
  - ./backend/src:/app/src
```

Edit `backend/src/api/resources.py` → changes reflect immediately.

### Hot Reload (Frontend)

Frontend uses Vite dev server with HMR:

```bash
cd frontend
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) (Vite dev server).

### Run Tests

```bash
# Backend unit tests
docker-compose exec backend pytest tests/unit -v

# Backend integration tests (uses test database)
docker-compose exec backend pytest tests/integration -v

# Frontend tests
cd frontend
npm test
```

### Run Linting

```bash
# Backend (ruff + mypy)
docker-compose exec backend ruff check src/
docker-compose exec backend mypy src/

# Frontend (ESLint)
cd frontend
npm run lint
```

---

## Troubleshooting

### Issue: Database connection error

**Symptoms**:
```
sqlalchemy.exc.OperationalError: could not connect to server
```

**Solution**:
```bash
# Check if database is running
docker-compose ps db

# Restart database
docker-compose restart db

# Check logs
docker-compose logs db
```

### Issue: LLM API rate limit

**Symptoms**:
```json
{
  "error": "RateLimitError",
  "message": "Rate limit exceeded"
}
```

**Solution**:
- Reduce concurrent LLM calls in `.env`:
  ```
  MAX_CONCURRENT_LLM_CALLS=5  # Default: 10
  ```
- Wait for rate limit window to reset (typically 1 minute)

### Issue: Frontend can't connect to backend

**Symptoms**: Network errors in browser console

**Solution**:
- Verify backend is running: `curl http://localhost:8000/health`
- Check frontend env: `VITE_API_BASE_URL=http://localhost:8000/api/v1` in `.env`
- Clear browser cache and reload

### Issue: pgvector extension not found

**Symptoms**:
```
psycopg2.ProgrammingError: type "vector" does not exist
```

**Solution**:
```bash
# Connect to database
docker-compose exec db psql -U postgres -d content_workflow

# Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;
```

---

## Next Steps

### For Developers
1. Read [data-model.md](./data-model.md) for entity schemas
2. Read [api-spec.yaml](./contracts/api-spec.yaml) for API contracts
3. Read [workflow-diagrams.md](./contracts/workflow-diagrams.md) for LangGraph workflows
4. Read [research.md](./research.md) for technology decisions

### For Deployment
1. Configure production environment variables (secrets management)
2. Set up cloud infrastructure (AWS ECS, 阿里云 ECS, or Kubernetes)
3. Configure domain and SSL certificates
4. Set up monitoring (CloudWatch, Datadog, or Prometheus)
5. Configure backups for PostgreSQL database

### For Testing
1. Write unit tests for new agents/services
2. Record LLM fixtures for integration tests (avoid API costs)
3. Run contract tests to validate OpenAPI schema compliance
4. Test platform publishing with sandbox/staging APIs

---

## Resources

- **API Documentation**: http://localhost:8000/docs
- **Frontend Dashboard**: http://localhost:3000
- **PostgreSQL**: `psql -h localhost -U postgres -d content_workflow`
- **Logs**: `docker-compose logs -f [backend|frontend|db]`

## Support

For issues or questions:
- Check [GitHub Issues](https://github.com/your-org/ai-content-workflow/issues)
- Read [FAQ](../FAQ.md)
- Contact: dev@example.com

---

**Congratulations!** Your AI content creation platform is now running locally. 🎉
