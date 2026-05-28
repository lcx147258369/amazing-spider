"""批量 ASIN 抓取的命令行入口。"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from amazon_store_scraper.config.settings import DEFAULT_SETTINGS
from amazon_store_scraper.core.logger import configure_logging
from amazon_store_scraper.presenter.summary import print_summary
from amazon_store_scraper.service.batch_service import run_batch_service


def parse_args(argv: list[str]) -> argparse.Namespace:
    """定义命令行参数。"""

    parser = argparse.ArgumentParser(
        description="读取本地商品 JSON，按 ASIN 抓取 Amazon.com 评分和评论数，并输出增强后的 JSON 文件。"
    )
    parser.add_argument(
        "--input-json",
        required=True,
        help="输入 JSON 文件路径。文件顶层必须是对象数组，且每项包含 asin 字段。",
    )
    parser.add_argument(
        "--output-json",
        default=None,
        help="输出 JSON 文件路径。未提供时默认写入 ./output/<输入名>_<时间戳>.json",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="未显式传入 --output-json 时使用的输出目录，默认为 ./output",
    )
    parser.add_argument(
        "--timeout-ms",
        type=int,
        default=DEFAULT_SETTINGS.timeout_ms,
        help=f"单个页面抓取超时时间，单位毫秒，默认 {DEFAULT_SETTINGS.timeout_ms}",
    )
    parser.add_argument(
        "--show-browser",
        action="store_true",
        help="以可见浏览器模式运行，便于调试页面行为。",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="日志级别。",
    )
    return parser.parse_args(argv)

def main(argv: list[str] | None = None) -> int:
    """串联输入读取、抓取执行和结果落盘。"""

    args = parse_args(argv or sys.argv[1:])
    configure_logging(args.log_level)

    if args.timeout_ms <= 0:
        raise SystemExit("--timeout-ms 必须大于 0。")

    input_path = Path(args.input_json)

    try:
        output_path, result = run_batch_service(
            input_path,
            output_json=args.output_json,
            output_dir=args.output_dir,
            timeout_ms=args.timeout_ms,
            headless=not args.show_browser,
        )
    except Exception as exc:
        logging.getLogger(__name__).exception("Batch ASIN enrichment failed: %s", exc)
        print(f"批量 ASIN 抓取失败: {exc}", file=sys.stderr)
        return 1

    print_summary(result, output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
