"""marketplace 相关工具。"""

from __future__ import annotations

from urllib.parse import quote_plus

from amazon_store_scraper.config.settings import MARKETPLACE_BASE_URLS

from .asin import normalize_asin


def normalize_marketplace(value: str) -> str:
    """把输入值转换成标准 marketplace 短码，并在不支持时抛错。"""

    marketplace = value.strip().lower()
    if not marketplace:
        # 空值默认退回到 us，避免缺省 marketplace 直接失败。
        return "us"
    if marketplace not in MARKETPLACE_BASE_URLS:
        raise ValueError(f"不支持的 marketplace: {value}")
    return marketplace


def build_marketplace_home_url(marketplace: str) -> str:
    """根据 marketplace 生成站点首页链接。"""

    return f"{MARKETPLACE_BASE_URLS[normalize_marketplace(marketplace)]}/"


def build_product_url(asin: str, marketplace: str) -> str:
    """根据 ASIN 和 marketplace 生成商品详情页链接。"""

    return (
        f"{MARKETPLACE_BASE_URLS[normalize_marketplace(marketplace)]}"
        f"/dp/{quote_plus(normalize_asin(asin))}"
    )
