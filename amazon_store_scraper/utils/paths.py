"""路径和文件名相关工具。"""

from __future__ import annotations

import re
from pathlib import Path

from amazon_store_scraper.config.settings import DEFAULT_OUTPUT_DIR


def ensure_output_dir(path: str | None) -> Path:
    """创建并返回输出目录。"""

    output_dir = Path(path or DEFAULT_OUTPUT_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def safe_filename(value: str) -> str:
    """把任意字符串转换成适合落盘的文件名。"""

    sanitized = re.sub(r"[^A-Za-z0-9_.-]+", "_", value).strip("._")
    return sanitized or "scan"


def build_default_output_path(input_path: Path, output_dir: Path) -> Path:
    """按输入文件名和 UTC 时间戳生成默认输出路径。"""

    from datetime import datetime, timezone

    # 时间戳用于保证同名输入每次运行都落到不同文件。
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    stem = safe_filename(input_path.stem or "products")
    return output_dir / f"{stem}_{timestamp}.json"
