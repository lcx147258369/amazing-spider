"""批量服务层的行为测试。"""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from amazon_store_scraper.service.batch_service import run_batch_service


class BatchServiceTest(unittest.TestCase):
    def test_run_batch_service_writes_output_and_returns_result(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = Path(tmpdir) / "input.json"
            input_path.write_text(
                '[{"asin":"B000FQMWK0","marketplace":"sg"}]',
                encoding="utf-8",
            )
            with patch(
                "amazon_store_scraper.service.batch_service.enrich_records_by_asin"
            ) as enrich_mock:
                enrich_mock.return_value.to_dict.return_value = {
                    "requested_count": 1,
                    "unique_asin_count": 1,
                    "succeeded_count": 1,
                    "failed_count": 0,
                    "items": [],
                }
                output_path, result = run_batch_service(
                    input_path,
                    timeout_ms=1000,
                    headless=True,
                )
        self.assertTrue(output_path.name.endswith(".json"))
        self.assertEqual(result.to_dict()["requested_count"], 1)
