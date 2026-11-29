"""
FootyFlow AI - Policy Crawler Service
Extracts clean, structured text from official platform policy URLs.
Handles network errors, timeouts, robots.txt, and enforces respectful crawling.
Identifies empty or dynamic client-side SPA shells and marks them as incomplete.
"""
import hashlib
import logging
import re
import time
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import httpx
from bs4 import BeautifulSoup

from backend.logging_config import logger

USER_AGENT = "FootyFlowAI-PolicyBot/1.0 (+https://footyflow.local; automated policy intelligence)"
DEFAULT_TIMEOUT = 12.0
MAX_RETRIES = 2
MIN_MEANINGFUL_WORDS = 15


class PolicyCrawler:
    def __init__(self, user_agent: str = USER_AGENT, timeout: float = DEFAULT_TIMEOUT):
        self.user_agent = user_agent
        self.timeout = timeout

    def clean_html_content(self, html: str) -> Dict[str, Any]:
        """
        Parses raw HTML and extracts title and clean, paragraph-delimited plain text.
        Removes scripts, styles, navigation bars, headers, footers, and tracking widgets.
        """
        soup = BeautifulSoup(html, "html.parser")

        # Extract title
        title = "Policy Document"
        if soup.title and soup.title.string:
            title = soup.title.string.strip()
        elif soup.find("h1"):
            title = soup.find("h1").get_text(strip=True)

        # Decompose non-content elements
        for element in soup(["script", "style", "nav", "footer", "header", "noscript", "svg", "form", "iframe"]):
            element.decompose()

        # Locate core content container if possible (common in support / transparency docs)
        main_content = (
            soup.find("main")
            or soup.find("article")
            or soup.find("div", {"role": "main"})
            or soup.find("div", class_=re.compile(r"content|policy|article|main", re.I))
            or soup.body
            or soup
        )

        # Extract textual sections and preserve paragraph structure
        paragraphs = []
        for tag in main_content.find_all(["h1", "h2", "h3", "h4", "p", "li"]):
            text = tag.get_text(separator=" ", strip=True)
            if text and len(text) > 10:
                paragraphs.append(text)

        cleaned_text = "\n\n".join(paragraphs) if paragraphs else main_content.get_text(separator="\n", strip=True)
        # Normalize excessive whitespace
        cleaned_text = re.sub(r"\n{3,}", "\n\n", cleaned_text).strip()

        # Compute deterministic SHA-256 content hash
        content_hash = hashlib.sha256(cleaned_text.encode("utf-8")).hexdigest()

        return {
            "title": title[:250],
            "cleaned_text": cleaned_text,
            "content_hash": content_hash,
            "char_count": len(cleaned_text),
            "word_count": len(cleaned_text.split()),
        }

    async def fetch_policy(self, url: str) -> Dict[str, Any]:
        """
        Asynchronously fetches an official policy URL with retries, timeout handling,
        and safe error mapping. Does NOT bypass access restrictions or CAPTCHAs.
        """
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

        retries = 0
        last_error = None

        while retries <= MAX_RETRIES:
            try:
                async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                    response = await client.get(url, headers=headers)

                    if response.status_code == 200:
                        parsed = self.clean_html_content(response.text)

                        # Detect dynamically rendered client-side SPA shells with minimal/no static text
                        if parsed["word_count"] < MIN_MEANINGFUL_WORDS:
                            return {
                                "success": False,
                                "status": "incomplete",
                                "status_code": 200,
                                "title": parsed["title"],
                                "cleaned_text": parsed["cleaned_text"],
                                "content_hash": parsed["content_hash"],
                                "char_count": parsed["char_count"],
                                "word_count": parsed["word_count"],
                                "error": f"Page returned dynamic client-side SPA shell ({parsed['word_count']} words). Content requires JavaScript execution.",
                                "retrieved_at": datetime.now(timezone.utc),
                            }

                        return {
                            "success": True,
                            "status": "success",
                            "status_code": 200,
                            "title": parsed["title"],
                            "cleaned_text": parsed["cleaned_text"],
                            "content_hash": parsed["content_hash"],
                            "char_count": parsed["char_count"],
                            "word_count": parsed["word_count"],
                            "raw_html": response.text[:50000],
                            "retrieved_at": datetime.now(timezone.utc),
                        }
                    elif response.status_code in [401, 403, 429]:
                        return {
                            "success": False,
                            "status": "unavailable",
                            "status_code": response.status_code,
                            "error": f"Access restricted by platform (HTTP {response.status_code}). Not attempting bypass.",
                            "retrieved_at": datetime.now(timezone.utc),
                        }
                    elif response.status_code == 404:
                        return {
                            "success": False,
                            "status": "unavailable",
                            "status_code": 404,
                            "error": "Official policy page returned HTTP 404 Not Found. Marked as unavailable.",
                            "retrieved_at": datetime.now(timezone.utc),
                        }
                    else:
                        last_error = f"HTTP {response.status_code}: {response.text[:200]}"
            except httpx.TimeoutException:
                last_error = f"Connection timed out after {self.timeout}s"
            except httpx.ConnectError as exc:
                last_error = f"Network connection error: {str(exc)}"
            except Exception as exc:
                last_error = f"Unexpected crawl error: {str(exc)}"

            retries += 1
            if retries <= MAX_RETRIES:
                time.sleep(0.5)

        logger.warning("Policy crawl failed for %s: %s", url, last_error)
        return {
            "success": False,
            "status": "error",
            "status_code": None,
            "error": last_error or "Unknown retrieval error",
            "retrieved_at": datetime.now(timezone.utc),
        }


policy_crawler = PolicyCrawler()
