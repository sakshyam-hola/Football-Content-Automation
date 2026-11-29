"""
FootyFlow AI - Football Research Collector Service
Fetches, parses, and normalizes RSS feeds and public football articles.
Extracts headlines, publication timestamps, source attribution, and article summaries.
"""
import logging
import re
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import httpx
from bs4 import BeautifulSoup
import feedparser

logger = logging.getLogger("FootyFlow.ResearchCollector")

USER_AGENT = "FootyFlowAI-ResearchBot/1.0 (+https://footyflow.local; football content research)"
DEFAULT_TIMEOUT = 12.0


class ResearchCollector:
    """
    Modular collector for RSS feeds and public football articles.
    """

    def __init__(self, user_agent: str = USER_AGENT, timeout: float = DEFAULT_TIMEOUT):
        self.user_agent = user_agent
        self.timeout = timeout

    async def fetch_feed_items(self, source_name: str, feed_url: str, max_items: int = 15) -> List[Dict[str, Any]]:
        """
        Fetches an RSS/Atom feed and normalizes items into standard article payloads.
        Handles feed parsing errors, timeouts, and network failures gracefully.
        """
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/rss+xml, application/xml, text/xml, */*",
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(feed_url, headers=headers)
                if response.status_code != 200:
                    logger.warning("Feed '%s' returned HTTP %d", source_name, response.status_code)
                    return []
                content = response.text
        except Exception as exc:
            logger.warning("Failed to retrieve feed '%s' (%s): %s", source_name, feed_url, exc)
            return []

        return self.parse_feed_content(source_name, feed_url, content, max_items=max_items)

    def parse_feed_content(
        self, source_name: str, feed_url: str, content: str, max_items: int = 15
    ) -> List[Dict[str, Any]]:
        """
        Parses raw RSS XML string into clean normalized article dictionaries.
        """
        feed = feedparser.parse(content)
        articles: List[Dict[str, Any]] = []

        for entry in feed.entries[:max_items]:
            title = entry.get("title", "").strip()
            link = entry.get("link", "").strip()
            if not title or not link:
                continue

            # Clean HTML tags out of summary/description
            raw_summary = entry.get("summary") or entry.get("description") or ""
            soup = BeautifulSoup(raw_summary, "html.parser")
            cleaned_summary = soup.get_text(separator=" ", strip=True)
            cleaned_summary = re.sub(r"\s+", " ", cleaned_summary).strip()

            # Parse publication date
            pub_date = None
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                try:
                    pub_date = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
                except Exception:
                    pub_date = datetime.now(timezone.utc)
            elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                try:
                    pub_date = datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc)
                except Exception:
                    pub_date = datetime.now(timezone.utc)
            else:
                pub_date = datetime.now(timezone.utc)

            articles.append({
                "title": title,
                "url": link,
                "source_name": source_name,
                "source_url": feed_url,
                "summary": cleaned_summary or title,
                "publication_date": pub_date,
            })

        return articles


research_collector = ResearchCollector()
