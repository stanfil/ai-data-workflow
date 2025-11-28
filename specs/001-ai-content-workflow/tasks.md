---

description: "Task list for AI-Driven Content Creation Workflow implementation"
---

# Tasks: AI-Driven Content Creation Workflow

**Input**: Design documents from `/specs/001-ai-content-workflow/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: No test tasks included (not requested in specification)

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `backend/src/` at repository root
- **Frontend**: `frontend/src/` at repository root
- **Database**: PostgreSQL 15+ with pgvector extension
- **Docker**: Root-level `docker-compose.yml` orchestrates all services

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [X] T001 Create root directory structure with backend/, frontend/, and docker-compose.yml
- [X] T002 [P] Initialize backend Python project with requirements.txt and pyproject.toml
- [X] T003 [P] Initialize frontend React+TypeScript project with package.json and Vite config
- [X] T004 [P] Create .env.example with all required environment variables (API keys, database URL)
- [X] T005 [P] Create backend/Dockerfile with multi-stage build (Python 3.11-slim base)
- [X] T006 [P] Create frontend/Dockerfile with multi-stage build (Node.js build → nginx serve)
- [X] T007 Create root docker-compose.yml with backend, frontend, and PostgreSQL services
- [X] T008 [P] Configure backend/pyproject.toml with ruff, mypy, and pytest settings
- [X] T009 [P] Configure frontend ESLint and Prettier settings
- [X] T010 Create README.md with project overview and quickstart instructions

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T011 Create backend/src/config/settings.py with Pydantic Settings for environment variables
- [X] T012 [P] Create backend/src/config/logging.py with structlog JSON logging configuration
- [X] T013 Create backend/src/db/database.py with SQLAlchemy async engine and session management
- [X] T014 Initialize Alembic in backend/src/db/migrations/ for database schema migrations
- [X] T015 Create initial Alembic migration (001_initial_schema) with pgvector extension enabled
- [X] T016 [P] Create backend/src/models/user.py with User SQLAlchemy model
- [X] T017 [P] Create backend/src/models/user_preferences.py with UserPreferences model
- [X] T018 [P] Create backend/src/models/ai_operation_log.py with AIOperationLog model for cost tracking
- [X] T019 Create backend/src/services/llm_service.py with LLM API routing, retry logic, and timeout handling
- [X] T020 [P] Create backend/src/services/embedding_service.py with OpenAI ada-002 embedding generation
- [X] T021 [P] Create backend/src/services/cost_tracking_service.py with token counting and cost calculation
- [X] T022 Create backend/src/main.py with FastAPI app initialization, CORS, and middleware
- [X] T023 [P] Create frontend/src/services/api.ts with axios API client and TypeScript types
- [X] T024 [P] Create frontend/src/App.tsx with React Router and main navigation
- [X] T025 Run Alembic upgrade head to create all foundational database tables

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Resource Collection & Curation (Priority: P1) 🎯 MVP

**Goal**: Automatically collect content from multiple sources (RSS, web, social media), deduplicate using vector embeddings, and AI-curate with relevance scores and summaries

**Independent Test**: Configure source feeds, run collection for 24 hours, verify resource pool contains deduplicated content with AI-generated scores and summaries

### Implementation for User Story 1

- [X] T026 [P] [US1] Create backend/src/models/content_source.py with ContentSource SQLAlchemy model
- [X] T027 [P] [US1] Create backend/src/models/resource.py with Resource model including vector(1536) embedding column
- [X] T028 [US1] Add Alembic migration (002_add_sources_resources) for content_source and resources tables with HNSW vector index
- [X] T029 [P] [US1] Create backend/src/services/collection_service.py with RSS/web/social media fetching (feedparser, beautifulsoup4, httpx)
- [X] T030 [P] [US1] Create backend/src/agents/curator_agent.py with AI relevance scoring (GPT-4o Mini) and summarization
- [X] T031 [P] [US1] Create backend/src/agents/deduplication_agent.py with pgvector cosine similarity deduplication (>0.85 threshold)
- [X] T032 [US1] Create backend/src/workflows/collection_workflow.py with LangGraph workflow: fetch → parse → embed → deduplicate → curate → store
- [X] T033 [P] [US1] Create backend/src/prompts/summarization.txt with LLM prompt template for 2-3 sentence summaries
- [X] T034 [P] [US1] Create backend/src/prompts/relevance_scoring.txt with LLM prompt template for 0-100 scoring
- [X] T035 [P] [US1] Create backend/src/api/sources.py with FastAPI endpoints: POST /sources, GET /sources, DELETE /sources/{id}
- [X] T036 [P] [US1] Create backend/src/api/resources.py with FastAPI endpoints: GET /resources (with filters), GET /resources/{id}, PATCH /resources/{id}, DELETE /resources/{id}
- [X] T037 [US1] Implement scheduled collection trigger using APScheduler in backend/src/main.py (hourly default)
- [X] T038 [P] [US1] Create frontend/src/components/ResourcePool.tsx with resource list, filters (status, tags, date), and search
- [X] T039 [P] [US1] Create frontend/src/pages/Sources.tsx with source configuration UI (add RSS/web/social sources)
- [X] T040 [P] [US1] Create frontend/src/pages/Dashboard.tsx with resource pool overview and statistics
- [X] T041 [US1] Integrate ResourcePool component into Dashboard page with API calls to backend
- [X] T042 [US1] Add AI operation logging to all LLM calls in curator_agent.py (log tokens, cost, latency to ai_operation_logs table)
- [X] T043 [US1] Create backend/src/db/seed_data.py with sample data: 1 test user, 5 RSS sources, 20 sample resources

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently. Users can configure sources, collect resources, and view curated pool.

---

## Phase 4: User Story 2 - AI-Assisted Content Creation (Priority: P2)

**Goal**: Select resources from pool, provide topic and angle, and have AI generate coherent draft with iterative refinement based on feedback

**Independent Test**: Select 3-5 resources, provide topic "AI Trends" and angle "Developer perspective", verify draft generation <2 min with 800-1500 words incorporating sources with citations

### Implementation for User Story 2

- [X] T044 [P] [US2] Create backend/src/models/draft.py with Draft SQLAlchemy model including version and feedback_history fields
- [X] T045 [P] [US2] Create backend/src/models/draft_resource.py with DraftResource join table for many-to-many relationship
- [X] T046 [US2] Add Alembic migration (003_add_drafts) for drafts and draft_resources tables
- [X] T047 [P] [US2] Create backend/src/agents/draft_agent.py with AI draft generation using Claude 3.5 Sonnet
- [X] T048 [P] [US2] Create backend/src/prompts/drafting.txt with LLM prompt template for long-form content generation with citations
- [X] T049 [US2] Create backend/src/workflows/drafting_workflow.py with LangGraph workflow: init → draft → quality_check → (loop if needed) → finalize
- [X] T050 [US2] Implement quality check node in drafting workflow (word count 500-3000, citation validation, coherence check)
- [X] T051 [US2] Implement feedback loop in drafting workflow with max 5 iterations, state persistence after each LLM call
- [X] T052 [P] [US2] Create backend/src/api/drafts.py with FastAPI endpoints: POST /drafts (create with resource_ids), GET /drafts, GET /drafts/{id}, PATCH /drafts/{id}, POST /drafts/{id}/refine
- [X] T053 [P] [US2] Create frontend/src/components/DraftEditor.tsx with rich text editor, resource selection, and feedback input
- [X] T054 [P] [US2] Create frontend/src/pages/Drafts.tsx with draft list and status filters (in_progress, finalized)
- [X] T055 [US2] Integrate DraftEditor with ResourcePool for resource selection (multi-select with checkboxes)
- [X] T056 [US2] Implement draft refinement UI with feedback textarea and "Regenerate" button calling POST /drafts/{id}/refine
- [X] T057 [US2] Add version history display in DraftEditor showing all feedback and iterations
- [ ] T058 [US2] Implement image generation integration in draft_agent.py using Flux API for key concept visuals (2-3 images per draft)
- [X] T059 [US2] Add AI operation logging to all draft generation and refinement calls

**Checkpoint**: At this point, User Stories 1 AND 2 both work independently. Users can create AI-generated drafts from curated resources with iterative refinement.

---

## Phase 5: User Story 3 - Platform-Specific Adaptation (Priority: P3)

**Goal**: Generate platform-optimized versions (Twitter, YouTube, 小红书, 抖音, WeChat) from finalized draft, enforcing platform constraints and maintaining core message

**Independent Test**: Provide finalized 1200-word draft, generate 5 platform versions in <90s, verify Twitter <280 chars/tweet, 小红书 500-1000 chars with emojis, YouTube script format

### Implementation for User Story 3

- [X] T060 [P] [US3] Create backend/src/models/platform_content.py with PlatformContent SQLAlchemy model
- [X] T061 [US3] Add Alembic migration (004_add_platform_content) for platform_contents table
- [X] T062 [P] [US3] Create backend/src/agents/adaptation_agent.py with platform-specific adaptation logic using Claude 3.5
- [X] T063 [P] [US3] Create backend/src/agents/compliance_agent.py with platform guideline checking using GPT-4o Mini
- [X] T064 [P] [US3] Create backend/src/prompts/platform_adaptation.txt with LLM prompt template for each platform (Twitter, YouTube, etc.)
- [X] T065 [P] [US3] Create backend/src/prompts/compliance_check.txt with LLM prompt for platform policy validation
- [X] T066 [US3] Create backend/src/workflows/adaptation_workflow.py with parallel adaptation for all selected platforms
- [X] T067 [US3] Implement Twitter adapter in adaptation_agent.py: 280 chars/tweet, 5-12 tweet threads, hashtag generation
- [X] T068 [US3] Implement 小红书 adapter in adaptation_agent.py: 500-1000 chars, emoji-rich, 5-8 hashtags
- [X] T069 [US3] Implement YouTube adapter in adaptation_agent.py: script format with timestamps, B-roll suggestions
- [X] T070 [US3] Implement 抖音 adapter in adaptation_agent.py: 15-60s short video script with hook and CTA
- [X] T071 [US3] Implement WeChat adapter in adaptation_agent.py: long-form HTML article (1000-5000 words)
- [X] T072 [P] [US3] Create backend/src/api/platforms.py with FastAPI endpoints: POST /drafts/{id}/adapt, GET /platform-content/{id}, PATCH /platform-content/{id}
- [X] T073 [P] [US3] Create frontend/src/components/PlatformPreview.tsx with multi-platform preview cards (Twitter, 小红书, YouTube tabs)
- [X] T074 [US3] Integrate PlatformPreview into DraftEditor with "Adapt to Platforms" button
- [X] T075 [US3] Implement platform-specific editing in PlatformPreview (user_edits field, independent per platform)
- [X] T076 [US3] Add approval workflow in PlatformPreview with "Approve" checkbox per platform (is_approved field)
- [X] T077 [US3] Add AI operation logging to all adaptation and compliance check calls

**Checkpoint**: At this point, all User Stories 1, 2, AND 3 work independently. Users can generate platform-optimized content from drafts.

---

## Phase 6: User Story 4 - Automated Multi-Platform Publishing (Priority: P4)

**Goal**: Schedule and automatically publish platform-optimized content to X (Twitter), YouTube, 抖音, 小红书, WeChat with retry logic and engagement tracking

**Independent Test**: Schedule 5 posts across platforms for specific time, verify successful authentication, posting at scheduled time, and retrieval of post URLs with engagement metrics after 24h

### Implementation for User Story 4

- [X] T078 [P] [US4] Create backend/src/models/published_post.py with PublishedPost SQLAlchemy model
- [X] T079 [US4] Add Alembic migration (005_add_published_posts) for published_posts table
- [X] T080 [P] [US4] Create backend/src/services/platform_service.py with base adapter interface for all platforms
- [X] T081 [P] [US4] Implement TwitterAdapter in platform_service.py with Twitter API v2 integration (OAuth 2.0, POST /tweets)
- [X] T082 [P] [US4] Implement XiaohongshuAdapter in platform_service.py with 小红书 Open Platform API (OAuth 2.0, POST /notes)
- [X] T083 [P] [US4] Implement YouTubeAdapter in platform_service.py with YouTube Data API v3 (OAuth 2.0, POST /videos)
- [X] T084 [P] [US4] Implement DouyinAdapter in platform_service.py with 抖音 Open Platform API (OAuth 2.0, POST /videos)
- [X] T085 [P] [US4] Implement WeChatAdapter in platform_service.py with WeChat Official Account API (Access Token, POST /articles)
- [X] T086 [US4] Create backend/src/workflows/publishing_workflow.py with scheduled publishing, retry logic (3 attempts), exponential backoff
- [X] T087 [US4] Implement OAuth token management in platform_service.py with token refresh logic and encrypted storage (cryptography.fernet)
- [X] T088 [US4] Implement error handling in publishing_workflow.py with partial failure support (mark failed, continue others)
- [X] T089 [US4] Add scheduled publishing cron job in backend/src/main.py using APScheduler (check every minute for due posts)
- [X] T090 [P] [US4] Create backend/src/api/platforms.py POST /platform-content/{id}/publish endpoint for scheduling
- [X] T091 [P] [US4] Create frontend/src/components/PublishScheduler.tsx with calendar UI for scheduling multi-platform posts
- [X] T092 [US4] Integrate PublishScheduler into PlatformPreview with timezone-aware scheduling
- [X] T093 [US4] Implement engagement metrics collection in platform_service.py (fetch views, likes, comments, shares after 24h)
- [X] T094 [US4] Add daily metrics collection cron job in backend/src/main.py (runs 2 AM UTC, fetches posts >24h old)
- [X] T095 [P] [US4] Create backend/src/api/analytics.py with GET /analytics/engagement endpoint
- [X] T096 [P] [US4] Create frontend/src/pages/Analytics.tsx with engagement metrics dashboard (charts for views, likes over time)
- [ ] T097 [US4] Implement notification system for publishing failures (email or in-app alerts)
- [X] T098 [US4] Add AI operation logging for all compliance checks during publishing

**Checkpoint**: All user stories 1-4 complete. End-to-end workflow functional from resource collection to multi-platform publishing.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories

- [ ] T099 [P] Add comprehensive error handling middleware in backend/src/main.py with structured error responses
- [ ] T100 [P] Implement rate limiting middleware in backend/src/main.py (100 req/min per user)
- [ ] T101 [P] Add authentication middleware in backend/src/api/ with JWT token validation (Bearer auth)
- [ ] T102 [P] Create backend/src/api/analytics.py GET /analytics/costs endpoint with daily cost breakdown by operation type
- [ ] T103 [P] Implement daily cost report email generation in backend/src/services/cost_tracking_service.py
- [ ] T104 [P] Add cost alert threshold check in cost_tracking_service.py (alert if >$5/day per user)
- [ ] T105 [P] Create frontend authentication flow with login/logout UI components
- [ ] T106 [P] Add React Query integration in frontend for API state management and caching
- [ ] T107 [P] Implement optimistic updates in frontend for resource status changes
- [ ] T108 [P] Add loading states and skeleton screens in all frontend components
- [ ] T109 [P] Create error boundary components in frontend for graceful failure handling
- [ ] T110 [P] Add internationalization (i18n) support in frontend for Chinese and English
- [ ] T111 [P] Implement responsive design for mobile devices in all frontend pages
- [ ] T112 [P] Add comprehensive logging to all API endpoints with request/response correlation IDs
- [ ] T113 [P] Create health check endpoint in backend/src/main.py at /health (checks database, LLM APIs)
- [ ] T114 [P] Add database connection pooling optimization in backend/src/db/database.py
- [ ] T115 [P] Implement vector index optimization in backend/src/db/ for >10k resources (HNSW parameters tuning)
- [ ] T116 [P] Add full-text search support for resources using PostgreSQL tsvector
- [ ] T117 [P] Create backend/src/db/seed_data.py with comprehensive test data for all user stories
- [ ] T118 [P] Write deployment documentation in docs/deployment.md (AWS ECS, 阿里云 ECS, Docker Compose)
- [ ] T119 [P] Create CI/CD pipeline configuration (GitHub Actions or GitLab CI) with linting, type checking, and container builds
- [ ] T120 [P] Add monitoring and alerting configuration docs (CloudWatch, Datadog, or Prometheus)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-6)**: All depend on Foundational phase completion
  - User Story 1 (P1): Can start after Foundational ✅ FIRST
  - User Story 2 (P2): Can start after Foundational, reads from US1 resources (functional dependency)
  - User Story 3 (P3): Can start after Foundational, reads from US2 drafts (functional dependency)
  - User Story 4 (P4): Can start after Foundational, reads from US3 platform content (functional dependency)
- **Polish (Phase 7)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Foundation - No dependencies on other stories ✅ MVP
- **User Story 2 (P2)**: Functional dependency on US1 (reads resources), but independently testable with seeded data
- **User Story 3 (P3)**: Functional dependency on US2 (reads drafts), but independently testable with seeded data
- **User Story 4 (P4)**: Functional dependency on US3 (reads platform content), but independently testable with seeded data

**Note**: While US2-4 have functional dependencies (read from previous story's data), they are designed to be independently testable by seeding appropriate test data. This enables parallel development by different team members.

### Within Each User Story

- Models before workflows (database schema must exist)
- Agents and services can be parallel (different files)
- Workflows depend on agents/services being complete
- API endpoints depend on workflows being complete
- Frontend components can be parallel with backend (use mocked data initially)
- Integration happens last (wire frontend to actual backend APIs)

### Parallel Opportunities

- **Setup (Phase 1)**: T002-T009 can all run in parallel (different configuration files)
- **Foundational (Phase 2)**: T016-T018, T020-T021, T023-T024 can run in parallel (different models, services, frontend setup)
- **User Story 1**: T026-T027, T029-T031, T033-T034, T035-T036, T038-T040 can run in parallel
- **User Story 2**: T044-T045, T047-T048, T052-T054 can run in parallel
- **User Story 3**: T060, T062-T065, T072-T073 can run in parallel
- **User Story 4**: T078, T080-T085, T090-T091, T095-T096 can run in parallel (platform adapters are independent)
- **Polish (Phase 7)**: Almost all tasks (T099-T120) can run in parallel

---

## Parallel Example: User Story 1

```bash
# Launch all model creation tasks together:
Task: "Create backend/src/models/content_source.py"
Task: "Create backend/src/models/resource.py"

# Launch all agent tasks together:
Task: "Create backend/src/services/collection_service.py"
Task: "Create backend/src/agents/curator_agent.py"
Task: "Create backend/src/agents/deduplication_agent.py"

# Launch all API endpoint tasks together:
Task: "Create backend/src/api/sources.py"
Task: "Create backend/src/api/resources.py"

# Launch all frontend component tasks together:
Task: "Create frontend/src/components/ResourcePool.tsx"
Task: "Create frontend/src/pages/Sources.tsx"
Task: "Create frontend/src/pages/Dashboard.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T010)
2. Complete Phase 2: Foundational (T011-T025) - **CRITICAL BLOCKING PHASE**
3. Complete Phase 3: User Story 1 (T026-T043)
4. **STOP and VALIDATE**: Test US1 independently (configure sources, run collection, verify deduplicated curated resources)
5. Deploy/demo if ready

**Estimated effort**: 3-4 weeks for MVP
**Value delivered**: 70% reduction in research time (2h → 20min/day per creator)

### Incremental Delivery (MVP → Full Platform)

1. **Week 1-2**: Setup + Foundational → Infrastructure ready
2. **Week 3-4**: User Story 1 → Test independently → Deploy/Demo (MVP! ✅)
3. **Week 5-6**: User Story 2 → Test independently → Deploy/Demo (Draft generation)
4. **Week 7-8**: User Story 3 → Test independently → Deploy/Demo (Platform adaptation)
5. **Week 9-10**: User Story 4 → Test independently → Deploy/Demo (Automated publishing)
6. **Week 11-12**: Polish (Phase 7) → Production hardening

**Total estimated effort**: 10-12 weeks for complete platform
**Value delivered at each increment**:
- MVP: 70% research time savings
- +US2: 3x content output (1-2 → 5-6 posts/week)
- +US3: Multi-platform reach
- +US4: Complete automation

### Parallel Team Strategy

With multiple developers:

1. **Week 1-2**: Entire team completes Setup + Foundational together
2. **Week 3+**: Once Foundational is done, split work:
   - Developer A: User Story 1 (T026-T043)
   - Developer B: User Story 2 (T044-T059) with seeded US1 test data
   - Developer C: User Story 3 (T060-T077) with seeded US2 test data
   - Developer D: Frontend polish and integration
3. Stories complete and integrate independently
4. Integration testing at end to verify full workflow

**Parallel execution benefit**: Reduces 10-12 weeks to 6-8 weeks with 3-4 developers

---

## Notes

- **Total tasks**: 120 tasks across all phases
- **Parallel opportunities**: 60+ tasks can run in parallel (marked with [P])
- **MVP scope**: 43 tasks (T001-T043) for User Story 1 only
- **Critical path**: Setup (10 tasks) → Foundational (15 tasks) → User Story 1 (18 tasks) = 43 tasks for MVP
- **Each user story is independently testable** with seeded test data
- **No test tasks included** (not requested in specification - can add later if TDD approach desired)
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Use [P] marker to identify parallelizable tasks for team coordination

---

## Task Validation

✅ **Format Check**: All tasks follow `- [ ] [ID] [P?] [Story?] Description with file path` format
✅ **Story Organization**: Tasks organized by user story (US1, US2, US3, US4)
✅ **Dependencies**: Clear phase dependencies and parallel opportunities documented
✅ **Independent Testing**: Each user story has clear independent test criteria
✅ **File Paths**: All tasks include specific file paths for implementation
✅ **MVP Scope**: User Story 1 (P1) identified as MVP with 43 tasks
✅ **Parallel Execution**: 60+ tasks marked with [P] for team coordination
