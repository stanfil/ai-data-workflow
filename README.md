# AI-Driven Content Creation Workflow

An AI-native platform that automates the complete content creation workflow for media creators: automated resource collection, AI-powered curation, draft generation with iterative refinement, platform-specific content adaptation, and automated multi-platform publishing.

## 🎯 Features

### MVP (User Story 1) - Resource Collection & Curation
- **Automated Content Collection**: Fetch from RSS feeds, web pages, and social media
- **AI-Powered Deduplication**: Vector embeddings (pgvector) detect near-duplicates (>85% similarity)
- **Intelligent Curation**: AI-generated relevance scores (0-100) and 2-3 sentence summaries
- **Smart Organization**: Topic tagging and full-text search

### Planned Features
- **User Story 2**: AI-Assisted Draft Generation with Claude 3.5 Sonnet
- **User Story 3**: Platform-Specific Adaptation (Twitter, YouTube, 小红书, 抖音, WeChat)
- **User Story 4**: Automated Multi-Platform Publishing with engagement tracking

## 🏗️ Architecture

### Tech Stack
- **Backend**: Python 3.11+, FastAPI, LangGraph, SQLAlchemy 2.0
- **Frontend**: React 18, TypeScript, Vite, React Query
- **Database**: PostgreSQL 15+ with pgvector extension
- **AI Models**:
  - GPT-4o Mini (summarization, scoring)
  - Claude 3.5 Sonnet (drafting)
  - OpenAI ada-002 (embeddings)
- **Infrastructure**: Docker + Docker Compose

### Project Structure
```
.
├── backend/
│   ├── src/
│   │   ├── models/         # SQLAlchemy ORM models
│   │   ├── services/       # Business logic
│   │   ├── agents/         # LangChain/LangGraph AI agents
│   │   ├── workflows/      # LangGraph workflows
│   │   ├── api/            # FastAPI routes
│   │   ├── db/             # Database utilities
│   │   ├── prompts/        # LLM prompt templates
│   │   ├── config/         # Settings and logging
│   │   └── main.py         # Application entrypoint
│   ├── tests/              # pytest test suite
│   ├── Dockerfile
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── pages/          # Page components
│   │   ├── services/       # API client
│   │   └── App.tsx
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.ts
├── specs/                  # Design documents
├── docker-compose.yml
└── .env.example
```

## 🚀 Quick Start

### Prerequisites
- Docker Desktop 4.20+
- Docker Compose 2.18+
- OpenAI API Key
- Anthropic API Key (for draft generation)

### Installation

1. **Clone and configure**
   ```bash
   git clone <repository-url>
   cd ai-data-workflow
   cp .env.example .env
   # Edit .env with your API keys
   ```

2. **Start services**
   ```bash
   docker-compose up -d
   ```

3. **Verify installation**
   ```bash
   # Check backend health
   curl http://localhost:8000/health

   # Access API docs
   open http://localhost:8000/docs

   # Access frontend
   open http://localhost:3000
   ```

4. **Run database migrations**
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

5. **(Optional) Seed test data**
   ```bash
   docker-compose exec backend python -m src.db.seed_data
   ```

## 📖 Usage

### Configure Content Sources
```bash
# Via API
curl -X POST http://localhost:8000/api/v1/sources \
  -H "Content-Type: application/json" \
  -d '{
    "source_type": "rss_feed",
    "url_or_keyword": "https://news.ycombinator.com/rss",
    "fetch_frequency_minutes": 60
  }'
```

### View Collected Resources
```bash
# Via API
curl http://localhost:8000/api/v1/resources?status=new&page=1
```

### Frontend Dashboard
Open http://localhost:3000 and:
1. Navigate to **Sources** to add RSS feeds
2. View **Dashboard** to see collected resources
3. Filter by status, tags, or relevance score

## 🧪 Development

### Backend Development
```bash
# Install dependencies locally (optional, for IDE)
cd backend
pip install -r requirements.txt

# Run linting
docker-compose exec backend ruff check src/
docker-compose exec backend mypy src/

# Run tests
docker-compose exec backend pytest tests/
```

### Frontend Development
```bash
# Install dependencies locally
cd frontend
npm install

# Run dev server with hot reload
npm run dev

# Lint and format
npm run lint
npm run format
```

### Database Management
```bash
# Create new migration
docker-compose exec backend alembic revision --autogenerate -m "description"

# Apply migrations
docker-compose exec backend alembic upgrade head

# Rollback migration
docker-compose exec backend alembic downgrade -1

# Access PostgreSQL directly
docker-compose exec db psql -U postgres -d content_workflow
```

## 📊 Monitoring

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f db
```

### Cost Tracking
AI operation costs are logged to `ai_operation_logs` table:
```sql
SELECT
  DATE(created_at) as date,
  operation_type,
  SUM(total_tokens) as tokens,
  SUM(cost_usd) as cost
FROM ai_operation_logs
WHERE created_at >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY DATE(created_at), operation_type
ORDER BY date DESC;
```

## 🎯 Success Metrics

### MVP Targets
- **Research Time Savings**: 70% reduction (2h → 20min/day)
- **Deduplication Accuracy**: 90% near-duplicate detection
- **API Response Time**: <500ms p95 for non-LLM endpoints
- **Cost Per Creator**: <$50/month

## 📚 Documentation

- [Specification](specs/001-ai-content-workflow/spec.md) - User stories and requirements
- [Implementation Plan](specs/001-ai-content-workflow/plan.md) - Technical architecture
- [Data Model](specs/001-ai-content-workflow/data-model.md) - Entity schemas
- [API Contracts](specs/001-ai-content-workflow/contracts/api-spec.yaml) - OpenAPI specification
- [Tasks](specs/001-ai-content-workflow/tasks.md) - Implementation task breakdown
- [Quickstart](specs/001-ai-content-workflow/quickstart.md) - Detailed setup guide

## 🛠️ Troubleshooting

### Database Connection Error
```bash
# Check if database is running
docker-compose ps db

# Restart database
docker-compose restart db

# Check logs
docker-compose logs db
```

### LLM API Rate Limit
- Reduce `MAX_CONCURRENT_LLM_CALLS` in `.env` (default: 10)
- Wait for rate limit window to reset (typically 1 minute)

### Frontend Can't Connect to Backend
- Verify backend is running: `curl http://localhost:8000/health`
- Check `VITE_API_BASE_URL` in `.env`
- Clear browser cache and reload

## 📄 License

[Your License Here]

## 🤝 Contributing

[Contribution guidelines]

## 📧 Support

For issues or questions:
- Check [GitHub Issues](https://github.com/your-org/ai-content-workflow/issues)
- Email: support@example.com

---

**Status**: MVP in development (Phase 1 - Resource Collection & Curation)
