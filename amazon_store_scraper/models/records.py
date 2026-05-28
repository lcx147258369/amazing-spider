"""当前批量 ASIN 抓取流程使用的数据模型。"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class ProductRecord:
    """单个商品的标准化抓取结果。"""

    asin: str
    title: str
    product_url: str
    marketplace: str
    rating: float | None = None
    review_count: int | None = None
    status: str = "pending"
    error: str | None = None
    failure_type: str | None = None
    attempt_count: int = 0
    retry_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ScanSummary:
    """抓取过程中的通用统计信息。"""

    pages_scanned: int = 0
    products_discovered: int = 0
    products_attempted: int = 0
    products_succeeded: int = 0
    products_failed: int = 0
    missing_marketplace_count: int = 0
    unsupported_marketplace_count: int = 0
    retried_count: int = 0
    anti_bot_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class BatchFetchResult:
    """按 ASIN 批量抓取后的最终输出结构。"""

    marketplace: str
    requested_count: int
    unique_asin_count: int
    succeeded_count: int
    failed_count: int
    missing_marketplace_count: int = 0
    unsupported_marketplace_count: int = 0
    retried_count: int = 0
    anti_bot_count: int = 0
    generated_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    items: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

