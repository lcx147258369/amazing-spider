"""按 ASIN 批量补充评分信息的主流程。"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from random import Random
from typing import Any

from amazon_store_scraper.core.browser import managed_browser
from amazon_store_scraper.config.settings import DEFAULT_TIMEOUT_MS
from amazon_store_scraper.exceptions.crawler_exceptions import (
    FailureType,
    classify_failure_for_retry,
)
from amazon_store_scraper.models.records import BatchFetchResult, ProductRecord, ScanSummary
from amazon_store_scraper.core.retry import DelayStrategy
from amazon_store_scraper.parser.product_parser import ProductParser
from amazon_store_scraper.utils.marketplace import build_marketplace_home_url, build_product_url, normalize_asin, normalize_marketplace

LOGGER = logging.getLogger(__name__)


def enrich_records_by_asin(
    records: list[dict[str, Any]],
    *,
    headless: bool = True,
    timeout_ms: int = DEFAULT_TIMEOUT_MS,
    fetch_product: Any | None = None,
    sleep_fn: Any = time.sleep,
    delay_strategy: DelayStrategy | None = None,
) -> BatchFetchResult:
    """读取一组商品记录，按 ASIN 去重抓取后再回填到原始记录中。"""

    strategy = delay_strategy or DelayStrategy(rng=Random())
    # 保留原始输入的逐行结构，后面会按 record_key 原地回填抓取结果。
    output_items: list[dict[str, Any]] = [dict(record) for record in records]
    # 用 (marketplace, asin) 作为唯一键，避免不同站点同 ASIN 互相污染。
    fetch_queue: list[ProductRecord] = []
    record_key_to_item: dict[tuple[str, str], ProductRecord] = {}
    record_key_to_indexes: dict[tuple[str, str], list[int]] = {}
    marketplace_to_keys: dict[str, list[tuple[str, str]]] = {}
    unsupported_marketplace_count = 0
    missing_marketplace_count = 0

    for index, record in enumerate(output_items):
        raw_asin = record.get("asin")
        record.setdefault("status", "pending")
        record.setdefault("error", None)
        record.setdefault("rating", None)
        record.setdefault("review_count", None)
        record.setdefault("product_url", None)
        record.setdefault("title", record.get("title") or record.get("name") or None)
        record.setdefault("fetched_at", None)
        record.setdefault("failure_type", None)
        record.setdefault("attempt_count", 0)
        record.setdefault("retry_count", 0)

        if raw_asin is None:
            record["status"] = "error"
            record["error"] = "缺少 asin 字段。"
            record["failure_type"] = FailureType.INVALID_ASIN
            continue

        try:
            normalized_asin = normalize_asin(str(raw_asin))
        except ValueError as exc:
            record["status"] = "error"
            record["error"] = str(exc)
            record["failure_type"] = FailureType.INVALID_ASIN
            continue

        raw_marketplace = record.get("marketplace")
        if raw_marketplace is None or str(raw_marketplace).strip() == "":
            # marketplace 为空时默认走 us，保证缺省输入也能继续执行。
            raw_marketplace = "us"
            missing_marketplace_count += 1

        try:
            normalized_marketplace = normalize_marketplace(str(raw_marketplace))
        except ValueError as exc:
            record["status"] = "error"
            record["error"] = str(exc)
            record["failure_type"] = FailureType.UNSUPPORTED_MARKETPLACE
            unsupported_marketplace_count += 1
            continue

        record["asin"] = normalized_asin
        record["marketplace"] = normalized_marketplace
        record["product_url"] = build_product_url(normalized_asin, normalized_marketplace)
        record_key = (normalized_marketplace, normalized_asin)
        record_key_to_indexes.setdefault(record_key, []).append(index)
        marketplace_to_keys.setdefault(normalized_marketplace, []).append(record_key)

        if record_key in record_key_to_item:
            continue

        item = ProductRecord(
            asin=normalized_asin,
            title=record["title"] or normalized_asin,
            product_url=record["product_url"],
            marketplace=normalized_marketplace,
        )
        record_key_to_item[record_key] = item
        fetch_queue.append(item)

    summary = ScanSummary(products_discovered=len(fetch_queue))
    if fetch_queue and fetch_product is None:
        LOGGER.info("开始批量抓取，共 %s 个唯一 ASIN。", len(fetch_queue))
        with managed_browser(headless=headless, timeout_ms=timeout_ms) as browser:
            parser = ProductParser(browser=browser)
            for marketplace, keys in marketplace_to_keys.items():
                warmup_page = browser.new_page()
                try:
                    browser.navigate(warmup_page, build_marketplace_home_url(marketplace))
                finally:
                    warmup_page.close()

                parser.enrich_products(
                    [record_key_to_item[key] for key in keys if key in record_key_to_item],
                    summary,
                    delay_strategy=strategy,
                    sleep_fn=sleep_fn,
                    fetch_product=fetch_product,
                )
    elif fetch_queue and fetch_product is not None:
        parser = ProductParser(browser=None)  # type: ignore[arg-type]
        for item in fetch_queue:
            parser._process_one_product(
                page=None,  # type: ignore[arg-type]
                item=item,
                summary=summary,
                delay_strategy=strategy,
                sleep_fn=sleep_fn,
                fetch_product=fetch_product,
            )

    fetched_at = datetime.now(timezone.utc).isoformat()
    for record_key, item in record_key_to_item.items():
        for index in record_key_to_indexes.get(record_key, []):
            record = output_items[index]
            record["title"] = item.title
            record["rating"] = item.rating
            record["review_count"] = item.review_count
            record["status"] = item.status
            record["error"] = item.error
            record["product_url"] = item.product_url
            record["failure_type"] = item.failure_type
            record["attempt_count"] = item.attempt_count
            record["retry_count"] = item.retry_count
            record["marketplace"] = item.marketplace
            record["fetched_at"] = fetched_at

    succeeded_count = sum(1 for item in output_items if item.get("status") == "ok")
    failed_count = len(output_items) - succeeded_count

    return BatchFetchResult(
        marketplace="mixed",
        requested_count=len(records),
        unique_asin_count=len(fetch_queue),
        succeeded_count=succeeded_count,
        failed_count=failed_count,
        missing_marketplace_count=missing_marketplace_count,
        unsupported_marketplace_count=unsupported_marketplace_count,
        retried_count=summary.retried_count,
        anti_bot_count=summary.anti_bot_count,
        items=output_items,
    )
