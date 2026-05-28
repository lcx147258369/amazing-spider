"""延迟策略与失败分类的行为测试。"""

import random
import unittest

from amazon_store_scraper.core.retry import DelayStrategy
from amazon_store_scraper.exceptions.crawler_exceptions import (
    FailureType,
    classify_failure_for_retry,
)


class DelayStrategyTest(unittest.TestCase):
    def test_retry_delay_for_timeout_uses_timeout_range(self) -> None:
        strategy = DelayStrategy(rng=random.Random(0))
        delay = strategy.retry_delay_for(FailureType.TIMEOUT)
        self.assertGreaterEqual(delay, 12.0)
        self.assertLessEqual(delay, 18.0)

    def test_retry_delay_for_parse_error_is_none(self) -> None:
        strategy = DelayStrategy(rng=random.Random(0))
        self.assertIsNone(strategy.retry_delay_for(FailureType.PARSE_ERROR))

    def test_inter_item_delay_respects_upper_bound(self) -> None:
        strategy = DelayStrategy(rng=random.Random(0))
        self.assertLessEqual(strategy.next_inter_item_delay(), 60.0)


class FailureClassificationTest(unittest.TestCase):
    def test_robot_check_is_anti_bot(self) -> None:
        self.assertEqual(
            classify_failure_for_retry(RuntimeError("触发 robot check")),
            FailureType.ANTI_BOT,
        )

    def test_timeout_error_is_timeout(self) -> None:
        self.assertEqual(
            classify_failure_for_retry(TimeoutError("timed out")),
            FailureType.TIMEOUT,
        )

    def test_continue_shopping_is_redirect_issue(self) -> None:
        self.assertEqual(
            classify_failure_for_retry(RuntimeError("Continue shopping")),
            FailureType.REDIRECT_ISSUE,
        )
