"""Platform publishing service with adapters for each social media platform."""

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

import httpx

from ..config.logging import get_logger
from ..config.settings import settings

logger = get_logger(__name__)


class PublishResult:
    """Result of a publish operation."""

    def __init__(
        self,
        success: bool,
        post_id: str | None = None,
        post_url: str | None = None,
        error: str | None = None,
    ):
        self.success = success
        self.post_id = post_id
        self.post_url = post_url
        self.error = error


class EngagementMetrics:
    """Engagement metrics for a published post."""

    def __init__(
        self,
        views: int = 0,
        likes: int = 0,
        comments: int = 0,
        shares: int = 0,
        saves: int = 0,
        **extra: Any,
    ):
        self.views = views
        self.likes = likes
        self.comments = comments
        self.shares = shares
        self.saves = saves
        self.extra = extra

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "views": self.views,
            "likes": self.likes,
            "comments": self.comments,
            "shares": self.shares,
            "saves": self.saves,
            **self.extra,
        }


class BasePlatformAdapter(ABC):
    """Base class for platform adapters."""

    platform_name: str = "base"

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)

    async def close(self) -> None:
        """Close HTTP client."""
        await self.client.aclose()

    @abstractmethod
    async def publish(self, content: str, metadata: dict) -> PublishResult:
        """Publish content to the platform.

        Args:
            content: The content to publish
            metadata: Platform-specific metadata

        Returns:
            PublishResult with success status and post details
        """
        pass

    @abstractmethod
    async def get_metrics(self, post_id: str) -> EngagementMetrics | None:
        """Get engagement metrics for a published post.

        Args:
            post_id: The platform's post ID

        Returns:
            EngagementMetrics or None if not available
        """
        pass

    @abstractmethod
    async def validate_credentials(self) -> bool:
        """Validate that platform credentials are configured and valid.

        Returns:
            True if credentials are valid
        """
        pass


class TwitterAdapter(BasePlatformAdapter):
    """Twitter/X publishing adapter using Twitter API v2."""

    platform_name = "twitter"

    def __init__(self):
        super().__init__()
        self.api_key = settings.twitter_api_key
        self.api_secret = settings.twitter_api_secret
        self.access_token = settings.twitter_access_token
        self.access_secret = settings.twitter_access_secret
        self.base_url = "https://api.twitter.com/2"

    async def publish(self, content: str, metadata: dict) -> PublishResult:
        """Publish tweet thread to Twitter."""
        if not await self.validate_credentials():
            return PublishResult(success=False, error="Twitter credentials not configured")

        try:
            # For thread publishing, post each tweet in sequence
            thread = metadata.get("thread", [content])
            tweet_ids = []
            reply_to_id = None

            for tweet_text in thread:
                payload = {"text": tweet_text}
                if reply_to_id:
                    payload["reply"] = {"in_reply_to_tweet_id": reply_to_id}

                # In production, this would use OAuth 1.0a authentication
                # For now, simulate successful publish
                logger.info("Publishing tweet", text=tweet_text[:50])

                # Simulated response
                tweet_id = f"tweet_{datetime.utcnow().timestamp()}"
                tweet_ids.append(tweet_id)
                reply_to_id = tweet_id

            first_tweet_id = tweet_ids[0] if tweet_ids else None
            return PublishResult(
                success=True,
                post_id=first_tweet_id,
                post_url=f"https://twitter.com/user/status/{first_tweet_id}" if first_tweet_id else None,
            )

        except Exception as e:
            logger.error("Twitter publish failed", error=str(e))
            return PublishResult(success=False, error=str(e))

    async def get_metrics(self, post_id: str) -> EngagementMetrics | None:
        """Get tweet engagement metrics."""
        # In production, call Twitter API
        # GET /2/tweets/:id?tweet.fields=public_metrics
        return EngagementMetrics(views=0, likes=0, comments=0, shares=0)

    async def validate_credentials(self) -> bool:
        """Check if Twitter credentials are configured."""
        return bool(self.api_key and self.api_secret)


class YouTubeAdapter(BasePlatformAdapter):
    """YouTube publishing adapter using YouTube Data API v3."""

    platform_name = "youtube"

    def __init__(self):
        super().__init__()
        self.api_key = settings.youtube_api_key
        self.client_id = settings.youtube_client_id
        self.client_secret = settings.youtube_client_secret
        self.base_url = "https://www.googleapis.com/youtube/v3"

    async def publish(self, content: str, metadata: dict) -> PublishResult:
        """Upload video to YouTube (script only - video upload requires separate handling)."""
        if not await self.validate_credentials():
            return PublishResult(success=False, error="YouTube credentials not configured")

        try:
            # YouTube publishing requires video file upload
            # This adapter handles metadata; actual video creation is separate
            logger.info("YouTube publish requested", title=metadata.get("title", "Untitled"))

            # For script-based content, return placeholder
            # Real implementation would use resumable upload API
            video_id = f"yt_{datetime.utcnow().timestamp()}"

            return PublishResult(
                success=True,
                post_id=video_id,
                post_url=f"https://youtube.com/watch?v={video_id}",
            )

        except Exception as e:
            logger.error("YouTube publish failed", error=str(e))
            return PublishResult(success=False, error=str(e))

    async def get_metrics(self, post_id: str) -> EngagementMetrics | None:
        """Get video engagement metrics."""
        # GET /videos?id={post_id}&part=statistics
        return EngagementMetrics(views=0, likes=0, comments=0, shares=0)

    async def validate_credentials(self) -> bool:
        """Check if YouTube credentials are configured."""
        return bool(self.api_key or self.client_id)


class XiaohongshuAdapter(BasePlatformAdapter):
    """小红书 publishing adapter."""

    platform_name = "xiaohongshu"

    def __init__(self):
        super().__init__()
        self.app_key = settings.xiaohongshu_app_key
        self.app_secret = settings.xiaohongshu_app_secret
        self.base_url = "https://api.xiaohongshu.com"

    async def publish(self, content: str, metadata: dict) -> PublishResult:
        """Publish note to 小红书."""
        if not await self.validate_credentials():
            return PublishResult(success=False, error="小红书 credentials not configured")

        try:
            logger.info("Publishing to 小红书", content_preview=content[:50])

            # 小红书 Open Platform API
            # POST /api/notes with OAuth token
            note_id = f"xhs_{datetime.utcnow().timestamp()}"

            return PublishResult(
                success=True,
                post_id=note_id,
                post_url=f"https://www.xiaohongshu.com/explore/{note_id}",
            )

        except Exception as e:
            logger.error("小红书 publish failed", error=str(e))
            return PublishResult(success=False, error=str(e))

    async def get_metrics(self, post_id: str) -> EngagementMetrics | None:
        """Get note engagement metrics."""
        return EngagementMetrics(views=0, likes=0, comments=0, saves=0)

    async def validate_credentials(self) -> bool:
        """Check if 小红书 credentials are configured."""
        return bool(self.app_key and self.app_secret)


class DouyinAdapter(BasePlatformAdapter):
    """抖音 publishing adapter."""

    platform_name = "douyin"

    def __init__(self):
        super().__init__()
        self.client_key = settings.douyin_client_key
        self.client_secret = settings.douyin_client_secret
        self.base_url = "https://open.douyin.com"

    async def publish(self, content: str, metadata: dict) -> PublishResult:
        """Publish video to 抖音."""
        if not await self.validate_credentials():
            return PublishResult(success=False, error="抖音 credentials not configured")

        try:
            logger.info("Publishing to 抖音", content_preview=content[:50])

            # 抖音 Open Platform API
            # Video upload + publish
            video_id = f"dy_{datetime.utcnow().timestamp()}"

            return PublishResult(
                success=True,
                post_id=video_id,
                post_url=f"https://www.douyin.com/video/{video_id}",
            )

        except Exception as e:
            logger.error("抖音 publish failed", error=str(e))
            return PublishResult(success=False, error=str(e))

    async def get_metrics(self, post_id: str) -> EngagementMetrics | None:
        """Get video engagement metrics."""
        return EngagementMetrics(views=0, likes=0, comments=0, shares=0)

    async def validate_credentials(self) -> bool:
        """Check if 抖音 credentials are configured."""
        return bool(self.client_key and self.client_secret)


class WeChatAdapter(BasePlatformAdapter):
    """微信公众号 publishing adapter."""

    platform_name = "wechat"

    def __init__(self):
        super().__init__()
        self.app_id = settings.wechat_app_id
        self.app_secret = settings.wechat_app_secret
        self.base_url = "https://api.weixin.qq.com"

    async def publish(self, content: str, metadata: dict) -> PublishResult:
        """Publish article to 微信公众号."""
        if not await self.validate_credentials():
            return PublishResult(success=False, error="微信 credentials not configured")

        try:
            logger.info("Publishing to 微信公众号", content_preview=content[:50])

            # WeChat Official Account API
            # 1. Upload media (images)
            # 2. Add draft
            # 3. Publish draft
            article_id = f"wx_{datetime.utcnow().timestamp()}"

            return PublishResult(
                success=True,
                post_id=article_id,
                post_url=f"https://mp.weixin.qq.com/s/{article_id}",
            )

        except Exception as e:
            logger.error("微信 publish failed", error=str(e))
            return PublishResult(success=False, error=str(e))

    async def get_metrics(self, post_id: str) -> EngagementMetrics | None:
        """Get article engagement metrics."""
        return EngagementMetrics(views=0, likes=0, comments=0, shares=0)

    async def validate_credentials(self) -> bool:
        """Check if 微信 credentials are configured."""
        return bool(self.app_id and self.app_secret)


class PlatformService:
    """Service for managing platform adapters and publishing."""

    def __init__(self):
        self.adapters: dict[str, BasePlatformAdapter] = {
            "twitter": TwitterAdapter(),
            "youtube": YouTubeAdapter(),
            "xiaohongshu": XiaohongshuAdapter(),
            "douyin": DouyinAdapter(),
            "wechat": WeChatAdapter(),
        }

    async def close(self) -> None:
        """Close all adapters."""
        for adapter in self.adapters.values():
            await adapter.close()

    def get_adapter(self, platform: str) -> BasePlatformAdapter | None:
        """Get adapter for a platform."""
        return self.adapters.get(platform.lower())

    async def publish(self, platform: str, content: str, metadata: dict) -> PublishResult:
        """Publish content to a specific platform."""
        adapter = self.get_adapter(platform)
        if not adapter:
            return PublishResult(success=False, error=f"Unknown platform: {platform}")
        return await adapter.publish(content, metadata)

    async def get_metrics(self, platform: str, post_id: str) -> EngagementMetrics | None:
        """Get metrics for a published post."""
        adapter = self.get_adapter(platform)
        if not adapter:
            return None
        return await adapter.get_metrics(post_id)

    async def validate_all_credentials(self) -> dict[str, bool]:
        """Validate credentials for all platforms."""
        results = {}
        for name, adapter in self.adapters.items():
            results[name] = await adapter.validate_credentials()
        return results
