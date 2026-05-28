"""marketplace 与路径工具的行为测试。"""

import unittest

from amazon_store_scraper.utils import (
    build_marketplace_home_url,
    build_product_url,
    normalize_marketplace,
)


class MarketplaceUtilsTest(unittest.TestCase):
    def test_normalize_marketplace_accepts_uppercase_input(self) -> None:
        self.assertEqual(normalize_marketplace("SG"), "sg")

    def test_normalize_marketplace_defaults_empty_value_to_us(self) -> None:
        self.assertEqual(normalize_marketplace(""), "us")

    def test_build_product_url_uses_marketplace_mapping(self) -> None:
        self.assertEqual(
            build_product_url("B000FQMWK0", "sg"),
            "https://www.amazon.sg/dp/B000FQMWK0",
        )

    def test_build_marketplace_home_url_uses_marketplace_mapping(self) -> None:
        self.assertEqual(build_marketplace_home_url("us"), "https://www.amazon.com/")

    def test_normalize_marketplace_rejects_unsupported_value(self) -> None:
        with self.assertRaises(ValueError):
            normalize_marketplace("cn")
