"""JSON 输入/输出层的行为测试。"""

import json
import tempfile
import unittest
from pathlib import Path

from amazon_store_scraper.store.json_store import load_input_records


class JsonStoreTest(unittest.TestCase):
    def test_load_input_records_reads_object_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "records.json"
            path.write_text(json.dumps([{"asin": "B000FQMWK0"}]), encoding="utf-8")
            records = load_input_records(path)
        self.assertEqual(records, [{"asin": "B000FQMWK0"}])

    def test_load_input_records_rejects_non_list_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "records.json"
            path.write_text(json.dumps({"asin": "B000FQMWK0"}), encoding="utf-8")
            with self.assertRaises(SystemExit):
                load_input_records(path)
