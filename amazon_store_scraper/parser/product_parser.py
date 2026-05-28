"""从 Amazon 商品详情页中解析评分和评论数量。"""

from __future__ import annotations

import logging
import re
from typing import Callable

from playwright.sync_api import Page

from amazon_store_scraper.core.browser import BrowserSession
from amazon_store_scraper.exceptions.crawler_exceptions import FailureType, classify_failure_for_retry
from amazon_store_scraper.core.retry import DelayStrategy
from amazon_store_scraper.models.records import ProductRecord, ScanSummary

LOGGER = logging.getLogger(__name__)

RATING_PATTERN = re.compile(r"(\d+(?:\.\d+)?)\s+out of 5 stars", re.IGNORECASE)
REVIEW_COUNT_PATTERNS = [
    re.compile(r"([\d,]+)\s+(?:global\s+)?ratings?", re.IGNORECASE),
    re.compile(r"\(([\d,]+)\)"),
]


class ProductParser:
    """访问商品页并提取公开可见的评分信息。"""

    def __init__(self, browser: BrowserSession | None) -> None:
        self.browser = browser

    def enrich_products(
        self,
        items: list[ProductRecord],
        summary: ScanSummary,
        *,
        delay_strategy: DelayStrategy,
        sleep_fn: Callable[[float], None],
        fetch_product: Callable[[ProductRecord], ProductRecord] | None = None,
    ) -> list[ProductRecord]:
        """逐个抓取商品页，并把结果回填到传入的商品对象上。"""

        page = self.browser.new_page()
        try:
            for item in items:
                summary.products_attempted += 1
                self._process_one_product(
                    page=page,
                    item=item,
                    summary=summary,
                    delay_strategy=delay_strategy,
                    sleep_fn=sleep_fn,
                    fetch_product=fetch_product,
                )
        finally:
            page.close()
        return items

    def _process_one_product(
        self,
        *,
        page: Page | None,
        item: ProductRecord,
        summary: ScanSummary,
        delay_strategy: DelayStrategy,
        sleep_fn: Callable[[float], None],
        fetch_product: Callable[[ProductRecord], ProductRecord] | None,
    ) -> None:
        """抓取单个商品，并在失败时按类型重试一次。"""

        attempts = 0
        while attempts < 2:
            attempts += 1
            item.attempt_count = attempts
            try:
                LOGGER.info("正在抓取商品页: %s (%s)", item.product_url, item.marketplace)
                if fetch_product is None:
                    assert self.browser is not None
                    assert page is not None
                    self.browser.navigate(page, item.product_url)
                    html = page.content()
                    self._raise_if_blocked(html)

                    title = self._extract_title(page)
                    if title:
                        item.title = title
                    rating, review_count = self._parse_product_metrics(page)
                    item.rating = rating
                    item.review_count = review_count
                else:
                    fetch_product(item)
                item.status = "ok"
                item.error = None
                item.failure_type = None
                summary.products_succeeded += 1
                break
            except Exception as exc:  # pragma: no cover - best-effort scraper
                item.status = "error"
                item.error = str(exc)
                item.failure_type = classify_failure_for_retry(exc)
                summary.products_failed += 1
                if item.failure_type == FailureType.ANTI_BOT:
                    summary.anti_bot_count += 1

                retry_delay = delay_strategy.retry_delay_for(item.failure_type)
                if retry_delay is None or item.retry_count >= 1:
                    break

                item.retry_count += 1
                summary.retried_count += 1
                sleep_fn(retry_delay)
                continue

        sleep_fn(delay_strategy.next_inter_item_delay())

    def _parse_product_metrics(self, page: Page) -> tuple[float | None, int | None]:
        """优先用结构化选择器提取评分和评论数，失败后回退到正文文本。"""

        rating_text_candidates = [
            self._locator_text(page, "#acrPopover", attr="title"),
            self._locator_text(page, "span[data-hook='rating-out-of-text']"),
            self._locator_text(page, "i[data-hook='average-star-rating'] span"),
        ]
        rating = None
        for candidate in rating_text_candidates:
            if not candidate:
                continue
            rating = self._parse_rating(candidate)
            if rating is not None:
                break

        review_text_candidates = [
            self._locator_text(page, "#acrCustomerReviewText"),
            self._locator_text(page, "span[data-hook='total-review-count']"),
        ]
        review_count = None
        for candidate in review_text_candidates:
            if not candidate:
                continue
            review_count = self._parse_review_count(candidate)
            if review_count is not None:
                break

        body_text = page.locator("body").inner_text(timeout=5_000)
        if rating is None:
            rating = self._parse_rating(body_text)
        if review_count is None:
            review_count = self._parse_review_count(body_text)
        if review_count is None and "no customer reviews" in body_text.lower():
            review_count = 0

        if rating is None and review_count is None:
            raise ValueError("无法从商品详情页解析评分或评论数量。")

        return rating, review_count

    def _extract_title(self, page: Page) -> str | None:
        """提取商品标题，优先读取标准标题区域。"""

        candidates = [
            self._locator_text(page, "#productTitle"),
            self._locator_text(page, "span#title"),
        ]
        for candidate in candidates:
            if candidate:
                return " ".join(candidate.split())
        return None

    @staticmethod
    def _locator_text(page: Page, selector: str, attr: str | None = None) -> str | None:
        """读取选择器文本或指定属性。"""

        locator = page.locator(selector)
        if locator.count() == 0:
            return None
        if attr:
            return locator.first.get_attribute(attr)
        return locator.first.inner_text()

    @staticmethod
    def _parse_rating(text: str) -> float | None:
        """从文本里解析星级评分。"""

        match = RATING_PATTERN.search(text)
        if not match:
            return None
        return float(match.group(1))

    @staticmethod
    def _parse_review_count(text: str) -> int | None:
        """从文本里解析评价数量。"""

        for pattern in REVIEW_COUNT_PATTERNS:
            match = pattern.search(text)
            if match:
                return int(match.group(1).replace(",", ""))
        return None

    @staticmethod
    def _raise_if_blocked(html: str) -> None:
        """识别 Amazon 反爬校验页并中断解析。"""

        lowered = html.lower()
        if "enter the characters you see below" in lowered or "robot check" in lowered:
            raise RuntimeError("抓取商品页时触发了 Amazon 机器人校验页。")
