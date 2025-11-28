# Workflow Diagrams

**Feature**: AI-Driven Content Creation Workflow
**Date**: 2025-11-20

This document provides detailed workflow diagrams for all major AI agent workflows
using Mermaid syntax (compatible with LangGraph visualization).

---

## 1. Resource Collection & Curation Workflow

```mermaid
graph TD
    Start[Scheduled Trigger] --> FetchSources[Fetch Active Sources]
    FetchSources --> ParseContent[Parse Content<br/>RSS/HTML/API]

    ParseContent --> GenEmbedding[Generate Embedding<br/>OpenAI ada-002]
    GenEmbedding --> DedupCheck{Deduplication Check<br/>Cosine Similarity}

    DedupCheck -->|Similarity > 0.85| MarkDuplicate[Mark as Duplicate<br/>Log & Skip]
    DedupCheck -->|Similarity < 0.85| Summarize[AI Summarization<br/>GPT-4o Mini]

    Summarize --> ScoreRelevance[Relevance Scoring<br/>GPT-4o Mini]
    ScoreRelevance --> ExtractTags[Extract Topic Tags<br/>GPT-4o Mini]

    ExtractTags --> SaveDB[Save to Database<br/>Status: NEW]
    MarkDuplicate --> End[End]
    SaveDB --> End

    style Start fill:#e1f5e1
    style End fill:#ffe1e1
    style DedupCheck fill:#fff4e1
    style Summarize fill:#e1f0ff
    style ScoreRelevance fill:#e1f0ff
    style ExtractTags fill:#e1f0ff
```

**API Calls**:
- `GET /sources?is_active=true` - Fetch active sources
- `POST /resources` - Save new resource (internal, triggered by worker)

**State Persistence**:
- Resource entity with status NEW
- Embedding stored for future deduplication

---

## 2. Draft Generation Workflow (LangGraph)

```mermaid
graph TD
    Start[User Selects Resources] --> InitDraft[Initialize Draft<br/>Version 1]

    InitDraft --> DraftAgent[Draft Generation Agent<br/>Claude 3.5 Sonnet]
    DraftAgent --> SaveVersion[Save Draft Version]

    SaveVersion --> QualityCheck{Quality Check<br/>Word Count, Citations, Coherence}

    QualityCheck -->|Pass| UserReview{User Review}
    QualityCheck -->|Fail & Version < 5| AutoFeedback[Auto Feedback<br/>"Add more examples"]
    QualityCheck -->|Fail & Version >= 5| ForceFinal[Force Finalize<br/>Max Iterations]

    AutoFeedback --> IncrementVersion[Version++]
    IncrementVersion --> DraftAgent

    UserReview -->|Approve| Finalize[Mark as FINALIZED]
    UserReview -->|Request Changes| UserFeedback[User Provides Feedback]

    UserFeedback --> CheckMax{Version < 10?}
    CheckMax -->|Yes| IncrementVersion
    CheckMax -->|No| ForceFinal

    Finalize --> End[End]
    ForceFinal --> End

    style Start fill:#e1f5e1
    style End fill:#ffe1e1
    style QualityCheck fill:#fff4e1
    style UserReview fill:#fff4e1
    style DraftAgent fill:#e1f0ff
```

**API Calls**:
- `POST /drafts` - Create draft with resource selection
- `POST /drafts/{id}/refine` - Request refinement with feedback
- `PATCH /drafts/{id}` - Update status to FINALIZED

**LangGraph Implementation**:
```python
from langgraph.graph import StateGraph, END

workflow = StateGraph(DraftState)
workflow.add_node("draft_agent", draft_generation_node)
workflow.add_node("quality_check", quality_check_node)
workflow.add_node("save_version", save_version_node)

workflow.add_conditional_edges(
    "quality_check",
    should_continue,
    {
        "continue": "draft_agent",  # Loop back for refinement
        "finish": END
    }
)
```

**State Schema**:
```python
class DraftState(TypedDict):
    resources: List[Resource]
    topic: str
    angle: str
    current_version: int
    body: str
    feedback_history: List[str]
```

---

## 3. Platform Adaptation Workflow

```mermaid
graph TD
    Start[Finalized Draft] --> SelectPlatforms[User Selects Platforms]

    SelectPlatforms --> Twitter[Twitter Adapter<br/>Claude 3.5]
    SelectPlatforms --> Xiaohongshu[小红书 Adapter<br/>Claude 3.5]
    SelectPlatforms --> YouTube[YouTube Adapter<br/>Claude 3.5]
    SelectPlatforms --> Douyin[抖音 Adapter<br/>Claude 3.5]
    SelectPlatforms --> WeChat[WeChat Adapter<br/>Claude 3.5]

    Twitter --> FormatTwitter[Format:<br/>280 chars/tweet<br/>Thread structure]
    Xiaohongshu --> FormatXHS[Format:<br/>500-1000 chars<br/>Emojis + hashtags]
    YouTube --> FormatYT[Format:<br/>Script with timestamps<br/>B-roll suggestions]
    Douyin --> FormatDY[Format:<br/>15-60s script<br/>Hook + CTA]
    WeChat --> FormatWX[Format:<br/>Long-form HTML<br/>Rich media]

    FormatTwitter --> ComplianceCheck[Compliance Check<br/>GPT-4o Mini]
    FormatXHS --> ComplianceCheck
    FormatYT --> ComplianceCheck
    FormatDY --> ComplianceCheck
    FormatWX --> ComplianceCheck

    ComplianceCheck --> SavePlatformContent[Save Platform Content<br/>Status: Pending Approval]
    SavePlatformContent --> End[Return Previews]

    style Start fill:#e1f5e1
    style End fill:#ffe1e1
    style ComplianceCheck fill:#fff4e1
    style Twitter fill:#e1f0ff
    style Xiaohongshu fill:#e1f0ff
    style YouTube fill:#e1f0ff
```

**API Calls**:
- `POST /drafts/{id}/adapt` - Generate platform adaptations
- `PATCH /platform-content/{id}` - Edit and approve

**Parallel Execution**:
All platform adapters run concurrently (async tasks in FastAPI):
```python
async def adapt_to_platforms(draft_id: str, platforms: List[str]):
    tasks = [
        adapt_to_twitter(draft_id),
        adapt_to_xiaohongshu(draft_id),
        adapt_to_youtube(draft_id),
        # ...
    ]
    results = await asyncio.gather(*tasks)
    return results
```

---

## 4. Multi-Platform Publishing Workflow

```mermaid
graph TD
    Start[Approved Platform Content] --> Schedule[User Sets Schedule Time]

    Schedule --> QueuePost[Create PublishedPost<br/>Status: SCHEDULED]
    QueuePost --> Wait[Wait for Scheduled Time]

    Wait --> CronTrigger[Cron Job Picks Up<br/>Due Posts]
    CronTrigger --> UpdateStatus[Status: PUBLISHING]

    UpdateStatus --> TwitterAPI{Platform Type}

    TwitterAPI -->|Twitter| CallTwitter[Twitter API v2<br/>POST /tweets]
    TwitterAPI -->|小红书| CallXHS[小红书 Open Platform<br/>POST /notes]
    TwitterAPI -->|YouTube| CallYT[YouTube Data API<br/>POST /videos]
    TwitterAPI -->|抖音| CallDY[抖音 Open Platform<br/>POST /videos]
    TwitterAPI -->|WeChat| CallWX[WeChat API<br/>POST /articles]

    CallTwitter --> CheckResponse{API Success?}
    CallXHS --> CheckResponse
    CallYT --> CheckResponse
    CallDY --> CheckResponse
    CallWX --> CheckResponse

    CheckResponse -->|200 OK| UpdatePublished[Status: PUBLISHED<br/>Save post URL]
    CheckResponse -->|429 Rate Limit| Retry{Retry Count < 3?}
    CheckResponse -->|4xx/5xx Error| Retry

    Retry -->|Yes| Backoff[Exponential Backoff<br/>Wait 2^n seconds]
    Backoff --> TwitterAPI
    Retry -->|No| MarkFailed[Status: FAILED<br/>Log Error]

    UpdatePublished --> ScheduleMetrics[Schedule Metrics Fetch<br/>24h later]
    MarkFailed --> NotifyUser[Notify User<br/>Manual Retry Option]

    ScheduleMetrics --> End[End]
    NotifyUser --> End

    style Start fill:#e1f5e1
    style End fill:#ffe1e1
    style CheckResponse fill:#fff4e1
    style Retry fill:#fff4e1
    style CallTwitter fill:#e1f0ff
    style CallXHS fill:#e1f0ff
```

**API Calls**:
- `POST /platform-content/{id}/publish` - Schedule post
- Background task: Publish at scheduled time
- `GET /analytics/engagement` - Retrieve metrics

**Error Handling**:
```python
async def publish_with_retry(content: PlatformContent, max_retries=3):
    for attempt in range(max_retries):
        try:
            result = await platform_api_call(content)
            return result
        except RateLimitError:
            await asyncio.sleep(2 ** attempt)  # Exponential backoff
        except PlatformError as e:
            if attempt == max_retries - 1:
                log_failure(content.id, str(e))
                raise
    raise MaxRetriesExceeded()
```

---

## 5. Engagement Metrics Collection Workflow

```mermaid
graph TD
    Start[Published Post + 24h] --> CronCheck[Daily Metrics Cron]

    CronCheck --> FetchDue[Fetch Posts<br/>published_at < now() - 24h<br/>metrics_fetched = false]

    FetchDue --> Loop[For Each Post]

    Loop --> GetPlatform{Platform Type}

    GetPlatform -->|Twitter| TwitterMetrics[GET /tweets/:id<br/>public_metrics]
    GetPlatform -->|小红书| XHSMetrics[GET /notes/:id<br/>engagement]
    GetPlatform -->|YouTube| YTMetrics[GET /videos/:id<br/>statistics]

    TwitterMetrics --> ParseMetrics[Parse Response<br/>views, likes, retweets]
    XHSMetrics --> ParseMetrics
    YTMetrics --> ParseMetrics

    ParseMetrics --> UpdateDB[Update engagement_metrics<br/>in published_posts]
    UpdateDB --> MarkFetched[Set metrics_fetched = true]

    MarkFetched --> MorePosts{More Posts?}
    MorePosts -->|Yes| Loop
    MorePosts -->|No| End[End]

    style Start fill:#e1f5e1
    style End fill:#ffe1e1
    style GetPlatform fill:#fff4e1
    style TwitterMetrics fill:#e1f0ff
```

**API Calls**:
- `GET /analytics/engagement` - Dashboard displays aggregated metrics

**Cron Schedule**:
- Runs daily at 2 AM UTC
- Fetches metrics for posts >24h old
- Stores in `engagement_metrics` JSON field

---

## 6. Cost Tracking Workflow (Cross-Cutting)

```mermaid
graph TD
    Start[Any LLM API Call] --> PreCall[Increment Operation Counter]

    PreCall --> APICall[LLM API Request]
    APICall --> PostCall[Capture Response]

    PostCall --> ExtractTokens[Extract Token Counts<br/>prompt_tokens<br/>completion_tokens]

    ExtractTokens --> CalculateCost[Calculate Cost<br/>tokens × price_per_token]

    CalculateCost --> LogOperation[Insert ai_operation_logs<br/>user_id, model, tokens, cost]

    LogOperation --> DailyAggregation[Daily Aggregation Job<br/>Sum costs by user/date]

    DailyAggregation --> CheckThreshold{Cost > $5/day?}

    CheckThreshold -->|Yes| AlertUser[Send Cost Alert Email]
    CheckThreshold -->|No| UpdateDashboard[Update Analytics Dashboard]

    AlertUser --> End[End]
    UpdateDashboard --> End

    style Start fill:#e1f5e1
    style End fill:#ffe1e1
    style CheckThreshold fill:#fff4e1
    style LogOperation fill:#e1f0ff
```

**Implementation**:
```python
@track_llm_cost
async def call_llm(prompt: str, model: str, user_id: str):
    start_time = time.time()
    response = await llm_client.complete(prompt, model)
    latency_ms = (time.time() - start_time) * 1000

    log_ai_operation(
        user_id=user_id,
        operation_type="draft_generation",
        model=model,
        prompt_tokens=response.usage.prompt_tokens,
        completion_tokens=response.usage.completion_tokens,
        latency_ms=latency_ms,
        cost_usd=calculate_cost(response.usage, model)
    )
    return response.text
```

---

## Summary

- **6 core workflows** with state transitions
- **LangGraph integration** for cyclic draft refinement
- **Parallel execution** for platform adaptations
- **Retry logic** with exponential backoff for publishing
- **Cost tracking** across all AI operations

**Next Steps**: Generate quickstart.md for local development setup
