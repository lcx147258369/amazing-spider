"""批量抓取应用服务。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from amazon_store_scraper.crawler.batch_crawler import enrich_records_by_asin
from amazon_store_scraper.store.json_store import load_input_records, write_json
from amazon_store_scraper.utils.paths import build_default_output_path, ensure_output_dir


def run_batch_service(
    input_path: Path,
    *,
    output_json: str | None = None,
    output_dir: str | None = None,
    timeout_ms: int,
    headless: bool,
) -> tuple[Path, Any]:
    """执行一次完整的批量抓取任务。"""

    # 读取输入并标准化为内部记录结构。
    records = load_input_records(input_path)

    if output_json:
        output_path = Path(output_json)
    else:
        # 未指定输出文件时，自动生成一个带时间戳的目标路径。
        output_dir_path = ensure_output_dir(output_dir)
        output_path = build_default_output_path(input_path, output_dir_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 调用批量抓取核心逻辑并将结果落盘。
    result = enrich_records_by_asin(
        records,
        headless=headless,
        timeout_ms=timeout_ms,
    )
    write_json(result, output_path)
    return output_path, result
