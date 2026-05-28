"""ASIN 相关工具。"""

from __future__ import annotations

import re

RAW_ASIN_PATTERN = re.compile(r"^[A-Z0-9]{10}$")


def normalize_asin(value: str) -> str:
    """把输入值转换成标准 ASIN 格式，并在格式非法时抛错。"""

    asin = value.strip().upper()
    if not RAW_ASIN_PATTERN.fullmatch(asin):
        raise ValueError(f"非法 ASIN: {value}")
    return asin

