# Amazon 爬虫工程化目录重构实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将当前扁平化的 Amazon 批量抓取项目重构为工程化分层目录，同时保持现有 CLI 行为不变，并把配置、日志、异常、重试和解析职责拆分清楚。

**Architecture:** 先建立新的分层包结构，再把现有模块逐步迁移到对应层级，最后用兼容导出让旧导入路径继续可用。入口层只负责参数解析和调用，真正的抓取、解析、重试、存储和配置分别放到独立模块中，方便后续扩展和测试。

**Tech Stack:** Python 3、Playwright、`unittest`、`uv`

---

### Task 1: 建立分层目录骨架和兼容导出

**Files:**
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/config/__init__.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/config/settings.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/core/__init__.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/crawler/__init__.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/parser/__init__.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/store/__init__.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/models/__init__.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/models/records.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/exceptions/__init__.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/exceptions/crawler_exceptions.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/utils/__init__.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/utils/asin.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/utils/marketplace.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/utils/paths.py`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/__init__.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest

from amazon_store_scraper.config.settings import DEFAULT_TIMEOUT_MS
from amazon_store_scraper.utils.marketplace import normalize_marketplace


class PackageStructureSmokeTest(unittest.TestCase):
    def test_config_module_exports_timeout(self) -> None:
        self.assertEqual(DEFAULT_TIMEOUT_MS, 30_000)

    def test_marketplace_utils_still_normalize_sg(self) -> None:
        self.assertEqual(normalize_marketplace("SG"), "sg")
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_package_structure_smoke -v
```

Expected: FAIL with import errors because the new package paths do not exist yet.

- [ ] **Step 3: Write minimal implementation**

```python
# amazon_store_scraper/config/settings.py
from amazon_store_scraper.constants import DEFAULT_TIMEOUT_MS, DEFAULT_OUTPUT_DIR, DEFAULT_USER_AGENT
```

```python
# amazon_store_scraper/utils/marketplace.py
from amazon_store_scraper.utils import normalize_marketplace
```

```python
# amazon_store_scraper/__init__.py
"""Amazon store scraper."""
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_package_structure_smoke -v
```

Expected: PASS

### Task 2: 拆分配置、工具和异常到新模块

**Files:**
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/constants.py`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/utils.py`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/errors.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/exceptions/crawler_exceptions.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/utils/asin.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_web/amazon_store_scraper/utils/marketplace.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/utils/paths.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/tests/test_structure_exports.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest

from amazon_store_scraper.utils.asin import normalize_asin
from amazon_store_scraper.utils.paths import build_product_url
from amazon_store_scraper.exceptions.crawler_exceptions import FailureType


class StructureExportsTest(unittest.TestCase):
    def test_asin_utils_still_validate_asin(self) -> None:
        self.assertEqual(normalize_asin("B000FQMWK0"), "B000FQMWK0")

    def test_paths_module_builds_product_url(self) -> None:
        self.assertEqual(
            build_product_url("B000FQMWK0", "sg"),
            "https://www.amazon.sg/dp/B000FQMWK0",
        )

    def test_exception_module_exposes_failure_type(self) -> None:
        self.assertEqual(FailureType.ANTI_BOT, "anti_bot")
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_structure_exports -v
```

Expected: FAIL because new module paths are missing.

- [ ] **Step 3: Write minimal implementation**

```python
# amazon_store_scraper/utils/asin.py
from amazon_store_scraper.utils import normalize_asin
```

```python
# amazon_store_scraper/utils/paths.py
from amazon_store_scraper.utils import build_product_url
```

```python
# amazon_store_scraper/exceptions/crawler_exceptions.py
from amazon_store_scraper.errors import FailureType, classify_failure_for_retry
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_structure_exports -v
```

Expected: PASS

### Task 3: 迁移爬虫主流程到 crawler/parser/core 分层

**Files:**
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/core/browser.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/core/retry.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/core/logger.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_web/amazon_store_scraper/crawler/batch_crawler.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/parser/product_parser.py`
- Create: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/store/json_store.py`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/scanner.py`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/tests/test_batch_scanner.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest

from amazon_store_scraper.crawler.batch_crawler import enrich_records_by_asin


class BatchCrawlerImportTest(unittest.TestCase):
    def test_batch_crawler_is_importable(self) -> None:
        self.assertTrue(callable(enrich_records_by_asin))
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_batch_crawler_import -v
```

Expected: FAIL with module import error until the new path exists.

- [ ] **Step 3: Write minimal implementation**

```python
# amazon_store_scraper/crawler/batch_crawler.py
from amazon_store_scraper.batch_scanner import enrich_records_by_asin
```

```python
# scanner.py
from amazon_store_scraper.crawler.batch_crawler import enrich_records_by_asin
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_batch_crawler_import -v
```

Expected: PASS

### Task 4: 更新文档和导出层，清理旧扁平模块

**Files:**
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/README.md`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/docs/superpowers/specs/2026-05-27-amazon-marketplace-stability-design.md`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/batch_scanner.py`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/browser.py`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/product_parser.py`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/models.py`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/pacing.py`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/errors.py`
- Modify: `/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/utils.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest

from amazon_store_scraper import __doc__


class DocsSmokeTest(unittest.TestCase):
    def test_package_doc_exists(self) -> None:
        self.assertIsNotNone(__doc__)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_docs_smoke -v
```

Expected: FAIL if package wiring is broken.

- [ ] **Step 3: Write minimal implementation**

```python
# Keep backwards-compatible re-export shims in old module paths.
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```bash
uv run --with-requirements requirements.txt python -m unittest discover -s tests -v
```

Expected: PASS
