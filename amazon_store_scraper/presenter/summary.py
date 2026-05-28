"""命令行结果摘要输出。"""

from __future__ import annotations

from pathlib import Path

from amazon_store_scraper.models.records import BatchFetchResult


def build_summary_lines(result: BatchFetchResult, output_path: Path) -> list[str]:
    """构建命令行输出摘要。"""

    return [
        f"输入记录数: {result.requested_count}",
        f"唯一 ASIN 数: {result.unique_asin_count}",
        f"成功记录数: {result.succeeded_count}",
        f"失败记录数: {result.failed_count}",
        f"输出文件: {output_path}",
    ]


def print_summary(result: BatchFetchResult, output_path: Path) -> None:
    """打印命令行输出摘要。"""

    for line in build_summary_lines(result, output_path):
        print(line)
