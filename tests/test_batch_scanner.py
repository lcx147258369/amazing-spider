"""批量抓取主流程的行为测试。"""

import unittest

from amazon_store_scraper.crawler.batch_crawler import enrich_records_by_asin


class BatchScannerTest(unittest.TestCase):
    def test_missing_marketplace_defaults_to_us(self) -> None:
        result = enrich_records_by_asin(
            [{"asin": "B000FQMWK0"}],
            fetch_product=lambda item: item,
            sleep_fn=lambda _: None,
        )
        self.assertEqual(result.items[0]["marketplace"], "us")
        self.assertEqual(result.items[0]["product_url"], "https://www.amazon.com/dp/B000FQMWK0")
        self.assertIsNone(result.items[0]["failure_type"])
        self.assertEqual(result.missing_marketplace_count, 1)

    def test_unsupported_marketplace_is_counted(self) -> None:
        result = enrich_records_by_asin(
            [{"asin": "B000FQMWK0", "marketplace": "cn"}],
            fetch_product=lambda item: item,
            sleep_fn=lambda _: None,
        )
        self.assertEqual(result.unsupported_marketplace_count, 1)

    def test_retry_once_for_timeout_failure(self) -> None:
        attempts = {"count": 0}

        def fake_fetch(item):
            attempts["count"] += 1
            if attempts["count"] == 1:
                raise TimeoutError("timed out")
            item.status = "ok"
            return item

        result = enrich_records_by_asin(
            [{"asin": "B000FQMWK0", "marketplace": "sg"}],
            fetch_product=fake_fetch,
            sleep_fn=lambda _: None,
        )
        self.assertEqual(attempts["count"], 2)
        self.assertEqual(result.items[0]["retry_count"], 1)
        self.assertEqual(result.items[0]["status"], "ok")

    def test_same_asin_in_different_marketplaces_is_not_deduplicated(self) -> None:
        seen = []

        def fake_fetch(item):
            seen.append((item.asin, item.marketplace, item.product_url))
            item.status = "ok"
            return item

        result = enrich_records_by_asin(
            [
                {"asin": "B000FQMWK0", "marketplace": "sg"},
                {"asin": "B000FQMWK0", "marketplace": "us"},
            ],
            fetch_product=fake_fetch,
            sleep_fn=lambda _: None,
        )
        self.assertEqual(len(seen), 2)
        self.assertEqual(result.items[0]["product_url"], "https://www.amazon.sg/dp/B000FQMWK0")
        self.assertEqual(result.items[1]["product_url"], "https://www.amazon.com/dp/B000FQMWK0")
