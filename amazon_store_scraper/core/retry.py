"""批量抓取的随机停顿与重试等待策略。"""

from __future__ import annotations

from dataclasses import dataclass
from random import Random

from amazon_store_scraper.exceptions.crawler_exceptions import FailureType


@dataclass(frozen=True, slots=True)
class DelayStrategy:
    """生成不规律的停顿和按类型重试等待。"""

    rng: Random

    def next_inter_item_delay(self) -> float:
        """生成每条商品之间的停顿时间。"""

        base = self.rng.uniform(1.5, 4.5)
        extra = self.rng.uniform(6.0, 18.0) if self.rng.random() < 0.15 else 0.0
        return min(base + extra, 60.0)

    def retry_delay_for(self, failure_type: str) -> float | None:
        """按失败类型返回一次重试前的等待时间。"""

        if failure_type == FailureType.TIMEOUT:
            return self.rng.uniform(12.0, 18.0)
        if failure_type in {FailureType.ANTI_BOT, FailureType.REDIRECT_ISSUE}:
            return self.rng.uniform(25.0, 40.0)
        return None

