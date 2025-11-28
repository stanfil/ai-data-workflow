"""Content fetching service for RSS feeds, web pages, and social media."""

import re
from datetime import datetime
from typing import Any

import feedparser
import httpx
from bs4 import BeautifulSoup

from ..config.logging import get_logger

logger = get_logger(__name__)


class ContentItem:
    """Structured content item from any source type."""

    def __init__(
        self,
        title: str,
        url: str,
        content: str,
        author: str | None = None,
        published_at: datetime | None = None,
        raw_metadata: dict | None = None,
    ):
        self.title = title
        self.url = url
        self.content = content
        self.author = author
        self.published_at = published_at
        self.raw_metadata = raw_metadata or {}


class RSSFeedFetcher:
    """Fetcher for RSS/Atom feeds."""

    def __init__(self, timeout: int = 30):
        self.timeout = timeout

    async def fetch(self, feed_url: str, max_items: int = 50) -> list[ContentItem]:
        """Fetch items from an RSS/Atom feed.

        Args:
            feed_url: URL of the RSS/Atom feed
            max_items: Maximum number of items to fetch

        Returns:
            List of content items

        Raises:
            Exception: If feed cannot be fetched or parsed
        """
        logger.info("Fetching RSS feed", url=feed_url, max_items=max_items)

        try:
            # Fetch feed (feedparser handles both sync and async internally)
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(feed_url)
                response.raise_for_status()
                feed_content = response.text

            # Parse feed
            feed = feedparser.parse(feed_content)

            if feed.bozo:
                logger.warning("Feed has parsing errors", url=feed_url, error=feed.bozo_exception)

            items = []
            for entry in feed.entries[:max_items]:
                # Extract content (try multiple fields)
                content = ""
                if hasattr(entry, "content"):
                    content = entry.content[0].value
                elif hasattr(entry, "summary"):
                    content = entry.summary
                elif hasattr(entry, "description"):
                    content = entry.description

                # Clean HTML from content
                content = self._clean_html(content)

                # Parse published date
                published_at = None
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    try:
                        published_at = datetime(*entry.published_parsed[:6])
                    except Exception:
                        pass

                # Extract author
                author = None
                if hasattr(entry, "author"):
                    author = entry.author

                item = ContentItem(
                    title=entry.get("title", "Untitled"),
                    url=entry.get("link", feed_url),
                    content=content,
                    author=author,
                    published_at=published_at,
                    raw_metadata={
                        "feed_title": feed.feed.get("title"),
                        "entry_id": entry.get("id"),
                        "tags": [tag.term for tag in entry.get("tags", [])],
                    },
                )
                items.append(item)

            logger.info("RSS feed fetched successfully", url=feed_url, items_count=len(items))

            return items

        except Exception as e:
            logger.error("Failed to fetch RSS feed", url=feed_url, error=str(e))
            raise

    def _clean_html(self, html_content: str) -> str:
        """Remove HTML tags and extract plain text.

        Args:
            html_content: HTML string

        Returns:
            Plain text content
        """
        if not html_content:
            return ""

        soup = BeautifulSoup(html_content, "html.parser")

        # Remove script and style tags
        for script in soup(["script", "style"]):
            script.decompose()

        # Get text and clean whitespace
        text = soup.get_text(separator=" ")
        text = re.sub(r"\s+", " ", text).strip()

        return text


class WebPageFetcher:
    """Fetcher for web pages."""

    def __init__(self, timeout: int = 30):
        self.timeout = timeout

    async def fetch(self, url: str) -> ContentItem:
        """Fetch and parse a web page.

        Args:
            url: URL of the web page

        Returns:
            Content item

        Raises:
            Exception: If page cannot be fetched
        """
        logger.info("Fetching web page", url=url)

        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(url)
                response.raise_for_status()
                html_content = response.text

            # Parse HTML
            soup = BeautifulSoup(html_content, "html.parser")

            # Extract title
            title = "Untitled"
            if soup.title and soup.title.string:
                title = soup.title.string.strip()

            # Extract main content (try common content selectors)
            content = self._extract_main_content(soup)

            # Extract metadata
            author = self._extract_meta_tag(soup, ["author", "article:author"])
            published_at = self._extract_published_date(soup)

            # Extract images
            images = [img.get("src") for img in soup.find_all("img")[:5] if img.get("src")]

            item = ContentItem(
                title=title,
                url=url,
                content=content,
                author=author,
                published_at=published_at,
                raw_metadata={
                    "images": images,
                    "description": self._extract_meta_tag(soup, ["description", "og:description"]),
                },
            )

            logger.info("Web page fetched successfully", url=url, content_length=len(content))

            return item

        except Exception as e:
            logger.error("Failed to fetch web page", url=url, error=str(e))
            raise

    def _extract_main_content(self, soup: BeautifulSoup) -> str:
        """Extract main content from HTML.

        Args:
            soup: BeautifulSoup object

        Returns:
            Extracted text content
        """
        # Try common content containers
        content_selectors = [
            "article",
            "main",
            '[role="main"]',
            ".post-content",
            ".entry-content",
            ".article-content",
            "#content",
        ]

        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                # Remove unwanted elements
                for unwanted in content_elem(["script", "style", "nav", "footer", "aside"]):
                    unwanted.decompose()

                text = content_elem.get_text(separator=" ")
                text = re.sub(r"\s+", " ", text).strip()

                if len(text) > 100:  # Ensure we got meaningful content
                    return text

        # Fallback: get all paragraphs
        paragraphs = soup.find_all("p")
        text = " ".join(p.get_text() for p in paragraphs)
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def _extract_meta_tag(self, soup: BeautifulSoup, names: list[str]) -> str | None:
        """Extract content from meta tags.

        Args:
            soup: BeautifulSoup object
            names: List of meta tag names to try

        Returns:
            Meta tag content or None
        """
        for name in names:
            # Try name attribute
            meta = soup.find("meta", attrs={"name": name})
            if meta and meta.get("content"):
                return meta["content"]

            # Try property attribute (for Open Graph)
            meta = soup.find("meta", attrs={"property": name})
            if meta and meta.get("content"):
                return meta["content"]

        return None

    def _extract_published_date(self, soup: BeautifulSoup) -> datetime | None:
        """Extract published date from HTML.

        Args:
            soup: BeautifulSoup object

        Returns:
            Published datetime or None
        """
        # Try meta tags
        date_str = self._extract_meta_tag(
            soup, ["article:published_time", "datePublished", "publishdate"]
        )

        if date_str:
            try:
                # Try ISO format
                return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            except Exception:
                pass

        # Try time tags
        time_tag = soup.find("time")
        if time_tag and time_tag.get("datetime"):
            try:
                return datetime.fromisoformat(time_tag["datetime"].replace("Z", "+00:00"))
            except Exception:
                pass

        return None


class ContentFetcher:
    """Unified content fetcher for all source types."""

    def __init__(self):
        self.rss_fetcher = RSSFeedFetcher()
        self.web_fetcher = WebPageFetcher()

    async def fetch(
        self,
        source_type: str,
        url_or_keyword: str,
        max_items: int = 50,
    ) -> list[ContentItem]:
        """Fetch content based on source type.

        Args:
            source_type: Type of source (rss_feed, web_page, etc.)
            url_or_keyword: Source URL or keyword
            max_items: Maximum items to fetch

        Returns:
            List of content items

        Raises:
            ValueError: If source type is not supported
        """
        logger.info(
            "Fetching content",
            source_type=source_type,
            url_or_keyword=url_or_keyword[:100],
        )

        if source_type == "rss_feed":
            return await self.rss_fetcher.fetch(url_or_keyword, max_items)

        elif source_type == "web_page":
            item = await self.web_fetcher.fetch(url_or_keyword)
            return [item]

        elif source_type in ("twitter_keyword", "youtube_channel"):
            # TODO: Implement in future iterations
            logger.warning("Source type not yet implemented", source_type=source_type)
            return []

        else:
            raise ValueError(f"Unsupported source type: {source_type}")
