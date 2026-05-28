"""工程化目录与顶层配置的结构测试。"""

import unittest

from amazon_store_scraper.config.settings import DEFAULT_SETTINGS
from amazon_store_scraper.core.logger import configure_logging


class PackageStructureTest(unittest.TestCase):
    def test_default_settings_exposes_timeout(self) -> None:
        self.assertEqual(DEFAULT_SETTINGS.timeout_ms, 30_000)

    def test_logger_entrypoint_is_callable(self) -> None:
        self.assertTrue(callable(configure_logging))
