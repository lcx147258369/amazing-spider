"""命令行摘要输出的行为测试。"""

import unittest
from pathlib import Path

from amazon_store_scraper.models.records import BatchFetchResult
from amazon_store_scraper.presenter.summary import build_summary_lines


class SummaryPresenterTest(unittest.TestCase):
    def test_build_summary_lines_matches_cli_output_shape(self) -> None:
        result = BatchFetchResult(
            marketplace="mixed",
            requested_count=10,
            unique_asin_count=8,
            succeeded_count=7,
            failed_count=3,
        )
        lines = build_summary_lines(result, Path("output/test.json"))
        self.assertEqual(
            lines,
            [
                "输入记录数: 10",
                "唯一 ASIN 数: 8",
                "成功记录数: 7",
                "失败记录数: 3",
                "输出文件: output/test.json",
            ],
        )
