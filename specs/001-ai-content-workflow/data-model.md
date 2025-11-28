# Data Model

**Feature**: AI-Driven Content Creation Workflow
**Date**: 2025-11-20
**Database**: PostgreSQL 15+ with pgvector extension

## Overview

This document defines the complete data model for the AI content creation platform,
including entity schemas, relationships, indexes, and state transitions. All entities
are implemented as SQLAlchemy ORM models with Pydantic validation.

---

## Entity Relationship Diagram

```mermaid
erDiagram
    USER ||--o{ CONTENT_SOURCE : configures
    USER ||--o{ USER_PREFERENCES : has
    CONTENT_SOURCE ||--o{ RESOURCE : generates
    RESOURCE ||--o{ DRAFT_RESOURCE : referenced_in
    DRAFT ||--o{ DRAFT_RESOURCE : references
    USER ||--o{ RESOURCE : owns
    USER ||--o{ DRAFT : creates
    DRAFT ||--o{ PLATFORM_CONTENT : adapted_to
    PLATFORM_CONTENT ||--o{ PUBLISHED_POST : published_as
    USER ||--o{ AI_OPERATION_LOG : generates

    USER {
        uuid id PK
        string email UK
        string username
        timestamp created_at
        timestamp last_login
        boolean is_active
    }

    CONTENT_SOURCE {
        uuid id PK
        uuid user_id FK
        enum source_type
        string url_or_keyword
        integer fetch_frequency_minutes
        boolean is_active
        timestamp last_fetched_at
        timestamp created_at
    }

    RESOURCE {
        uuid id PK
        uuid user_id FK
        uuid source_id FK
        string title
        text content
        string url
        vector(1536) embedding
        float relevance_score
        text ai_summary
        json topic_tags
        enum status
        timestamp collected_at
        timestamp created_at
    }

    DRAFT {
        uuid id PK
        uuid user_id FK
        string title
        text body
        enum status
        integer version
        json feedback_history
        timestamp created_at
        timestamp finalized_at
    }

    DRAFT_RESOURCE {
        uuid id PK
        uuid draft_id FK
        uuid resource_id FK
        integer order_index
    }

    PLATFORM_CONTENT {
        uuid id PK
        uuid draft_id FK
        enum platform_type
        text adapted_content
        json metadata
        text user_edits
        boolean is_approved
        timestamp created_at
    }

    PUBLISHED_POST {
        uuid id PK
        uuid platform_content_id FK
        enum platform_type
        string post_url
        string post_id
        timestamp scheduled_time
        timestamp published_at
        enum status
        json engagement_metrics
        text error_log
    }

    AI_OPERATION_LOG {
        uuid id PK
        uuid user_id FK
        enum operation_type
        string model_name
        integer prompt_tokens
        integer completion_tokens
        integer latency_ms
        decimal cost_usd
        boolean success
        timestamp created_at
    }

    USER_PREFERENCES {
        uuid id PK
        uuid user_id FK
        json interest_topics
        enum preferred_length
        enum tone_preference
        json platform_credentials
        string timezone
        json notification_settings
        timestamp updated_at
    }
```

---

## Entity Schemas

### 1. User

**Purpose**: Represents a content creator using the platform

```python
class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)  # bcrypt
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    last_login: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    # Relationships
    content_sources: Mapped[List["ContentSource"]] = relationship(back_populates="user")
    resources: Mapped[List["Resource"]] = relationship(back_populates="user")
    drafts: Mapped[List["Draft"]] = relationship(back_populates="user")
    preferences: Mapped["UserPreferences"] = relationship(back_populates="user", uselist=False)
    ai_operations: Mapped[List["AIOperationLog"]] = relationship(back_populates="user")
```

**Validation Rules**:
- Email must be valid format (RFC 5322)
- Username: 3-100 characters, alphanumeric + underscore
- Password: Min 8 characters, hashed with bcrypt (cost factor 12)

**Indexes**:
- `email` (unique, for login)
- `created_at` (for user analytics)

---

### 2. ContentSource

**Purpose**: Configuration for automated content collection (RSS, social media, web)

```python
class SourceType(str, Enum):
    RSS_FEED = "rss_feed"
    WEB_PAGE = "web_page"
    TWITTER_KEYWORD = "twitter_keyword"
    XIAOHONGSHU_HASHTAG = "xiaohongshu_hashtag"

class ContentSource(Base):
    __tablename__ = "content_sources"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    source_type: Mapped[SourceType] = mapped_column(Enum(SourceType), nullable=False)
    url_or_keyword: Mapped[str] = mapped_column(Text, nullable=False)
    fetch_frequency_minutes: Mapped[int] = mapped_column(default=60)  # Hourly default
    is_active: Mapped[bool] = mapped_column(default=True)
    last_fetched_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="content_sources")
    resources: Mapped[List["Resource"]] = relationship(back_populates="source")
```

**Validation Rules**:
- `url_or_keyword`: Max 2000 characters, valid URL for RSS/WEB types
- `fetch_frequency_minutes`: Min 15, max 1440 (daily)
- Unique constraint on `(user_id, source_type, url_or_keyword)` to prevent duplicates

**Indexes**:
- `(user_id, is_active)` (for fetching active sources)
- `last_fetched_at` (for scheduling next fetch)

---

### 3. Resource

**Purpose**: Collected content item with AI-generated metadata

```python
class ResourceStatus(str, Enum):
    NEW = "new"
    REVIEWED = "reviewed"
    FAVORITE = "favorite"
    ARCHIVED = "archived"
    DELETED = "deleted"

class Resource(Base):
    __tablename__ = "resources"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    source_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("content_sources.id"), nullable=False)

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)  # Full text archive
    url: Mapped[str] = mapped_column(Text, nullable=False)

    # AI-generated fields
    embedding: Mapped[Vector] = mapped_column(Vector(1536), nullable=False)  # pgvector
    relevance_score: Mapped[float] = mapped_column(Float, nullable=False)  # 0-100
    ai_summary: Mapped[str] = mapped_column(Text, nullable=False)  # 2-3 sentences
    topic_tags: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=False)  # 3-5 tags

    status: Mapped[ResourceStatus] = mapped_column(Enum(ResourceStatus), default=ResourceStatus.NEW)
    collected_at: Mapped[datetime] = mapped_column(nullable=False)  # Original publish date
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="resources")
    source: Mapped["ContentSource"] = relationship(back_populates="resources")
    draft_associations: Mapped[List["DraftResource"]] = relationship(back_populates="resource")
```

**Validation Rules**:
- `title`: Max 500 characters
- `content`: Max 100,000 characters (truncate long articles)
- `url`: Valid URL format
- `relevance_score`: 0.0 - 100.0
- `topic_tags`: 3-5 tags, each max 50 characters

**Indexes**:
- `(user_id, status, created_at DESC)` (dashboard filtering)
- `embedding vector_cosine_ops` (HNSW index for deduplication)
- `collected_at DESC` (timeline sorting)
- Full-text search: `CREATE INDEX resources_content_fts ON resources USING gin(to_tsvector('english', content));`

**Constraints**:
- Unique `(user_id, url)` to prevent duplicate collection

---

### 4. Draft

**Purpose**: User-created content in progress with version history

```python
class DraftStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    FINALIZED = "finalized"

class Draft(Base):
    __tablename__ = "drafts"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[DraftStatus] = mapped_column(Enum(DraftStatus), default=DraftStatus.IN_PROGRESS)
    version: Mapped[int] = mapped_column(Integer, default=1)

    # Feedback loop tracking
    feedback_history: Mapped[List[dict]] = mapped_column(JSON, default=list)
    # Format: [{"version": 1, "feedback": "make it more technical", "timestamp": "..."}]

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    finalized_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="drafts")
    resource_associations: Mapped[List["DraftResource"]] = relationship(back_populates="draft")
    platform_contents: Mapped[List["PlatformContent"]] = relationship(back_populates="draft")
```

**Validation Rules**:
- `title`: Max 500 characters
- `body`: 500-10,000 characters
- `version`: Max 10 (prevent infinite loops)
- `feedback_history`: Max 10 entries

**Indexes**:
- `(user_id, status, created_at DESC)` (dashboard listing)
- `finalized_at DESC` (ready for adaptation)

**State Transitions**:
```
IN_PROGRESS → FINALIZED (manual approval or auto after version 5)
FINALIZED → IN_PROGRESS (user requests edits)
```

---

### 5. DraftResource (Join Table)

**Purpose**: Many-to-many relationship between drafts and resources

```python
class DraftResource(Base):
    __tablename__ = "draft_resources"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    draft_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("drafts.id", ondelete="CASCADE"), nullable=False)
    resource_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("resources.id"), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)  # Preserve selection order

    # Relationships
    draft: Mapped["Draft"] = relationship(back_populates="resource_associations")
    resource: Mapped["Resource"] = relationship(back_populates="draft_associations")
```

**Validation Rules**:
- Max 10 resources per draft
- `order_index`: 0-9 (zero-indexed)

**Indexes**:
- `(draft_id, order_index)` (ordered retrieval)
- Unique `(draft_id, resource_id)` (no duplicate resources in same draft)

---

### 6. PlatformContent

**Purpose**: Platform-adapted version of a draft

```python
class PlatformType(str, Enum):
    TWITTER = "twitter"
    YOUTUBE = "youtube"
    DOUYIN = "douyin"
    XIAOHONGSHU = "xiaohongshu"
    WECHAT = "wechat"

class PlatformContent(Base):
    __tablename__ = "platform_contents"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    draft_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("drafts.id"), nullable=False, index=True)
    platform_type: Mapped[PlatformType] = mapped_column(Enum(PlatformType), nullable=False)

    adapted_content: Mapped[str] = mapped_column(Text, nullable=False)
    # Platform-specific metadata (hashtags, timestamps, etc.)
    metadata: Mapped[dict] = mapped_column(JSON, nullable=False)
    # Format: {"hashtags": ["#AI", "#tech"], "tweet_count": 8, ...}

    user_edits: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # Manual overrides
    is_approved: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    # Relationships
    draft: Mapped["Draft"] = relationship(back_populates="platform_contents")
    published_posts: Mapped[List["PublishedPost"]] = relationship(back_populates="platform_content")
```

**Validation Rules**:
- `adapted_content`: Platform-specific length constraints
  - Twitter: Max 280 chars per tweet
  - 小红书: 500-1000 chars
  - YouTube: Script format with timestamps
- Unique `(draft_id, platform_type)` (one adaptation per platform)

**Indexes**:
- `(draft_id, platform_type)` (fetch all adaptations for a draft)
- `(is_approved, created_at DESC)` (ready to publish queue)

---

### 7. PublishedPost

**Purpose**: Record of published content with engagement tracking

```python
class PublishStatus(str, Enum):
    SCHEDULED = "scheduled"
    PUBLISHING = "publishing"
    PUBLISHED = "published"
    FAILED = "failed"

class PublishedPost(Base):
    __tablename__ = "published_posts"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    platform_content_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("platform_contents.id"), nullable=False)
    platform_type: Mapped[PlatformType] = mapped_column(Enum(PlatformType), nullable=False)

    post_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # Set after publish
    post_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # Platform ID

    scheduled_time: Mapped[datetime] = mapped_column(nullable=False, index=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    status: Mapped[PublishStatus] = mapped_column(Enum(PublishStatus), default=PublishStatus.SCHEDULED)

    # Engagement metrics (fetched 24h after publish)
    engagement_metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    # Format: {"views": 1000, "likes": 50, "comments": 10, "shares": 5, "fetched_at": "..."}

    error_log: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # Failure details
    retry_count: Mapped[int] = mapped_column(Integer, default=0)

    # Relationships
    platform_content: Mapped["PlatformContent"] = relationship(back_populates="published_posts")
```

**Validation Rules**:
- `scheduled_time`: Future timestamp (for new posts)
- `retry_count`: Max 3
- `post_url`: Valid URL format

**Indexes**:
- `(status, scheduled_time)` (fetch due posts)
- `(platform_type, published_at DESC)` (per-platform timeline)
- `published_at DESC` (global timeline)

**State Transitions**:
```
SCHEDULED → PUBLISHING (cron job picks up) → PUBLISHED (success) or FAILED (error)
FAILED → SCHEDULED (manual retry)
```

---

### 8. AIOperationLog

**Purpose**: Audit trail for all AI operations (cost tracking, debugging)

```python
class OperationType(str, Enum):
    SUMMARIZATION = "summarization"
    RELEVANCE_SCORING = "relevance_scoring"
    DRAFT_GENERATION = "draft_generation"
    PLATFORM_ADAPTATION = "platform_adaptation"
    IMAGE_GENERATION = "image_generation"
    COMPLIANCE_CHECK = "compliance_check"
    EMBEDDING_GENERATION = "embedding_generation"

class AIOperationLog(Base):
    __tablename__ = "ai_operation_logs"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)

    operation_type: Mapped[OperationType] = mapped_column(Enum(OperationType), nullable=False)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)  # "gpt-4o-mini", "claude-3.5"

    prompt_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, nullable=False)

    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(10, 6), nullable=False)

    success: Mapped[bool] = mapped_column(default=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, index=True)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="ai_operations")
```

**Validation Rules**:
- `cost_usd`: Calculated based on model pricing + token count
- `latency_ms`: 0-120,000 (2 min timeout)

**Indexes**:
- `(user_id, created_at DESC)` (cost reports per user)
- `(operation_type, created_at DESC)` (performance analysis)
- `created_at` (retention policy cleanup)

**Retention Policy**:
- Keep 90 days of logs (configurable)
- Aggregate to daily summaries after 30 days

---

### 9. UserPreferences

**Purpose**: User configuration and settings

```python
class ContentLength(str, Enum):
    SHORT = "short"       # 500-800 words
    MEDIUM = "medium"     # 800-1500 words
    LONG = "long"         # 1500-3000 words

class TonePreference(str, Enum):
    CASUAL = "casual"
    PROFESSIONAL = "professional"
    TECHNICAL = "technical"

class UserPreferences(Base):
    __tablename__ = "user_preferences"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)

    interest_topics: Mapped[List[str]] = mapped_column(ARRAY(String), default=list)
    # e.g., ["AI", "blockchain", "web3"]

    preferred_length: Mapped[ContentLength] = mapped_column(Enum(ContentLength), default=ContentLength.MEDIUM)
    tone_preference: Mapped[TonePreference] = mapped_column(Enum(TonePreference), default=TonePreference.PROFESSIONAL)

    # Encrypted JSON for OAuth tokens
    platform_credentials: Mapped[dict] = mapped_column(EncryptedJSON, default=dict)
    # Format: {"twitter": {"access_token": "...", "refresh_token": "..."}, ...}

    timezone: Mapped[str] = mapped_column(String(50), default="UTC")
    notification_settings: Mapped[dict] = mapped_column(JSON, default=dict)
    # Format: {"email_on_publish": true, "daily_cost_report": true}

    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="preferences", uselist=False)
```

**Validation Rules**:
- `interest_topics`: Max 20 topics, each max 50 chars
- `timezone`: Valid IANA timezone string
- `platform_credentials`: Encrypted using Fernet symmetric encryption

**Encryption**:
- Use `cryptography.fernet.Fernet` for platform credentials
- Store encryption key in environment variable `ENCRYPTION_KEY`
- Rotate key annually

---

## Database Migrations

### Initial Schema Migration (Alembic)

```python
# alembic/versions/001_initial_schema.py
def upgrade():
    # Enable pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector;")

    # Create tables in dependency order
    op.create_table("users", ...)
    op.create_table("content_sources", ...)
    op.create_table("resources", ...)
    # ... etc

    # Create indexes
    op.create_index("idx_resources_embedding_hnsw", "resources", ["embedding"],
                    postgresql_using="hnsw",
                    postgresql_ops={"embedding": "vector_cosine_ops"})
    op.create_index("idx_resources_content_fts", "resources", ["content"],
                    postgresql_using="gin",
                    postgresql_with={"to_tsvector('english', content)"})

def downgrade():
    # Drop in reverse order
    pass
```

---

## Query Patterns

### Deduplication Query (pgvector)

```sql
SELECT id, title, url, 1 - (embedding <=> :new_embedding) AS similarity
FROM resources
WHERE user_id = :user_id
  AND 1 - (embedding <=> :new_embedding) > 0.85
ORDER BY similarity DESC
LIMIT 5;
```

### Dashboard Resource List

```sql
SELECT id, title, ai_summary, relevance_score, topic_tags, collected_at
FROM resources
WHERE user_id = :user_id
  AND status = :status
ORDER BY relevance_score DESC, collected_at DESC
LIMIT 50 OFFSET :offset;
```

### Daily Cost Report

```sql
SELECT
    DATE(created_at) as date,
    operation_type,
    COUNT(*) as call_count,
    SUM(total_tokens) as total_tokens,
    SUM(cost_usd) as total_cost
FROM ai_operation_logs
WHERE user_id = :user_id
  AND created_at >= NOW() - INTERVAL '30 days'
GROUP BY DATE(created_at), operation_type
ORDER BY date DESC, total_cost DESC;
```

---

## Summary

- **9 core entities** with full relationships
- **pgvector integration** for semantic search and deduplication
- **Audit logging** for all AI operations (cost tracking)
- **State transitions** for drafts and publishing workflow
- **Encryption** for sensitive credentials
- **Optimized indexes** for common query patterns

**Next Steps**: Generate API contracts (OpenAPI schema) in `contracts/`
