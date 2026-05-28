"""项目级配置。"""

from __future__ import annotations

from dataclasses import dataclass

MARKETPLACE_BASE_URLS = {
    "sg": "https://www.amazon.sg",
    "us": "https://www.amazon.com",
    "jp": "https://www.amazon.co.jp",
    "uk": "https://www.amazon.co.uk",
}

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)
DEFAULT_TIMEOUT_MS = 30_000
DEFAULT_OUTPUT_DIR = "output"


@dataclass(frozen=True, slots=True)
class AppSettings:
    """集中管理项目运行配置。"""

    timeout_ms: int = DEFAULT_TIMEOUT_MS
    output_dir: str = DEFAULT_OUTPUT_DIR
    user_agent: str = DEFAULT_USER_AGENT


DEFAULT_SETTINGS = AppSettings()
