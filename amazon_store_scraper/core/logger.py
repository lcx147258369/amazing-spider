"""日志初始化。"""

from __future__ import annotations

import logging


def configure_logging(log_level: str) -> None:
    """统一 CLI 与抓取模块的日志格式。"""

    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )

