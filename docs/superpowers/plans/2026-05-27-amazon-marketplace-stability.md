# Amazon Marketplace 稳定性升级实施计划

> **给执行型代理的要求：** 必须使用 `superpowers:subagent-driven-development`（推荐）或 `superpowers:executing-plans` 按任务逐项实施。步骤使用复选框 `- [ ]` 语法跟踪。

**目标：** 为批量 Amazon 商品抓取增加按记录选择站点、按类型重试和不规律随机停顿，并保持输出结构可诊断。

**架构：** 先把 marketplace 映射、延迟策略和失败分类拆成可单测的纯逻辑，再把批处理流程改造成按站点分组、每站点新 context 的浏览器执行模型。浏览器层只负责导航和页面读取，重试与停顿由批处理调度层统一控制。

**技术栈：** Python 3、Playwright、`unittest`、`uv`

---

### 任务 1：补齐 marketplace 映射与 URL 生成的纯逻辑

**文件：**
- 新建：`/Users/licaixin/Desktop/work/browser-shop-web/tests/test_utils_marketplace.py`
- 修改：`/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/constants.py`
- 修改：`/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/utils.py`

- [ ] **步骤 1：先写失败测试**

```python
import unittest

from amazon_store_scraper.utils import (
    build_marketplace_home_url,
    build_product_url,
    normalize_marketplace,
)


class MarketplaceUtilsTest(unittest.TestCase):
    def test_normalize_marketplace_accepts_uppercase_input(self) -> None:
        self.assertEqual(normalize_marketplace("SG"), "sg")

    def test_build_product_url_uses_marketplace_mapping(self) -> None:
        self.assertEqual(
            build_product_url("B000FQMWK0", "sg"),
            "https://www.amazon.sg/dp/B000FQMWK0",
        )

    def test_build_marketplace_home_url_uses_marketplace_mapping(self) -> None:
        self.assertEqual(build_marketplace_home_url("us"), "https://www.amazon.com/")

    def test_normalize_marketplace_rejects_unsupported_value(self) -> None:
        with self.assertRaises(ValueError):
            normalize_marketplace("cn")
```

- [ ] **步骤 2：运行测试并确认失败**

运行：

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_utils_marketplace -v
```

预期：失败，提示缺少 `normalize_marketplace` 或函数签名不匹配。

- [ ] **步骤 3：实现最小代码**

```python
MARKETPLACE_BASE_URLS = {
    "sg": "https://www.amazon.sg",
    "us": "https://www.amazon.com",
    "jp": "https://www.amazon.co.jp",
    "uk": "https://www.amazon.co.uk",
}


def normalize_marketplace(value: str) -> str:
    marketplace = value.strip().lower()
    if marketplace not in MARKETPLACE_BASE_URLS:
        raise ValueError(f"不支持的 marketplace: {value}")
    return marketplace


def build_marketplace_home_url(marketplace: str) -> str:
    return f"{MARKETPLACE_BASE_URLS[normalize_marketplace(marketplace)]}/"


def build_product_url(asin: str, marketplace: str) -> str:
    return (
        f"{MARKETPLACE_BASE_URLS[normalize_marketplace(marketplace)]}"
        f"/dp/{quote_plus(normalize_asin(asin))}"
    )
```

- [ ] **步骤 4：重新运行测试并确认通过**

运行：

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_utils_marketplace -v
```

预期：通过。

### 任务 2：补齐延迟策略与失败分类的可测试边界

**文件：**
- 新建：`/Users/licaixin/Desktop/work/browser-shop-web/tests/test_pacing.py`
- 新建：`/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/pacing.py`
- 新建：`/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/errors.py`

- [ ] **步骤 1：先写失败测试**

```python
import random
import unittest

from amazon_store_scraper.errors import FailureType, classify_failure_for_retry
from amazon_store_scraper.pacing import DelayStrategy


class DelayStrategyTest(unittest.TestCase):
    def test_retry_delay_for_timeout_uses_timeout_range(self) -> None:
        strategy = DelayStrategy(rng=random.Random(0))
        delay = strategy.retry_delay_for(FailureType.TIMEOUT)
        self.assertGreaterEqual(delay, 12.0)
        self.assertLessEqual(delay, 18.0)

    def test_retry_delay_for_parse_error_is_none(self) -> None:
        strategy = DelayStrategy(rng=random.Random(0))
        self.assertIsNone(strategy.retry_delay_for(FailureType.PARSE_ERROR))

    def test_inter_item_delay_respects_upper_bound(self) -> None:
        strategy = DelayStrategy(rng=random.Random(0))
        self.assertLessEqual(strategy.next_inter_item_delay(), 60.0)


class FailureClassificationTest(unittest.TestCase):
    def test_robot_check_is_anti_bot(self) -> None:
        self.assertEqual(
            classify_failure_for_retry(RuntimeError("触发 robot check")),
            FailureType.ANTI_BOT,
        )
```

- [ ] **步骤 2：运行测试并确认失败**

运行：

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_pacing -v
```

预期：失败，提示模块或类型不存在。

- [ ] **步骤 3：实现最小代码**

```python
class FailureType:
    ANTI_BOT = "anti_bot"
    TIMEOUT = "timeout"
    REDIRECT_ISSUE = "redirect_issue"
    PARSE_ERROR = "parse_error"
    UNSUPPORTED_MARKETPLACE = "unsupported_marketplace"
    MISSING_MARKETPLACE = "missing_marketplace"
    INVALID_ASIN = "invalid_asin"


def classify_failure_for_retry(exc: Exception) -> str:
    message = str(exc).lower()
    if "robot check" in message or "验证码" in message:
        return FailureType.ANTI_BOT
    return FailureType.PARSE_ERROR
```

```python
from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class DelayStrategy:
    rng: Random

    def next_inter_item_delay(self) -> float:
        base = self.rng.uniform(1.5, 4.5)
        extra = self.rng.uniform(6.0, 18.0) if self.rng.random() < 0.15 else 0.0
        return min(base + extra, 60.0)

    def retry_delay_for(self, failure_type: str) -> float | None:
        if failure_type == "timeout":
            return self.rng.uniform(12.0, 18.0)
        if failure_type in {"anti_bot", "redirect_issue"}:
            return self.rng.uniform(25.0, 40.0)
        return None
```

- [ ] **步骤 4：重新运行测试并确认通过**

运行：

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_pacing -v
```

预期：通过。

### 任务 3：改造批处理流程，按站点分组并加入一次重试

**文件：**
- 新建：`/Users/licaixin/Desktop/work/browser-shop-web/tests/test_batch_scanner.py`
- 修改：`/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/models.py`
- 修改：`/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/batch_scanner.py`
- 修改：`/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/product_parser.py`
- 修改：`/Users/licaixin/Desktop/work/browser-shop-web/amazon_store_scraper/browser.py`

- [ ] **步骤 1：先写失败测试**

```python
import unittest

from amazon_store_scraper.batch_scanner import enrich_records_by_asin


class BatchScannerTest(unittest.TestCase):
    def test_missing_marketplace_marks_row_failed(self) -> None:
        result = enrich_records_by_asin([{"asin": "B000FQMWK0"}], fetch_product=lambda item: item)
        self.assertEqual(result.items[0]["failure_type"], "missing_marketplace")

    def test_unsupported_marketplace_is_counted(self) -> None:
        result = enrich_records_by_asin(
            [{"asin": "B000FQMWK0", "marketplace": "cn"}],
            fetch_product=lambda item: item,
        )
        self.assertEqual(result.unsupported_marketplace_count, 1)

    def test_retry_once_for_timeout_failure(self) -> None:
        attempts = {"count": 0}

        def fake_fetch(item):
            attempts["count"] += 1
            if attempts["count"] == 1:
                raise TimeoutError("timed out")
            item.status = "ok"
            return item

        result = enrich_records_by_asin(
            [{"asin": "B000FQMWK0", "marketplace": "sg"}],
            fetch_product=fake_fetch,
            sleep_fn=lambda _: None,
        )
        self.assertEqual(attempts["count"], 2)
        self.assertEqual(result.items[0]["retry_count"], 1)
        self.assertEqual(result.items[0]["status"], "ok")
```

- [ ] **步骤 2：运行测试并确认失败**

运行：

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_batch_scanner -v
```

预期：失败，提示 `enrich_records_by_asin` 不支持依赖注入或输出字段缺失。

- [ ] **步骤 3：实现最小代码**

```python
def enrich_records_by_asin(
    records,
    *,
    headless=True,
    timeout_ms=DEFAULT_TIMEOUT_MS,
    fetch_product=None,
    sleep_fn=time.sleep,
    delay_strategy=None,
):
    ...
```

```python
record.setdefault("failure_type", None)
record.setdefault("attempt_count", 0)
record.setdefault("retry_count", 0)
```

```python
if failure_type == FailureType.MISSING_MARKETPLACE:
    summary.missing_marketplace_count += 1
```

```python
if retry_delay is not None and item.retry_count == 0:
    sleep_fn(retry_delay)
    item.retry_count += 1
    item.attempt_count += 1
```

- [ ] **步骤 4：重新运行测试并确认通过**

运行：

```bash
uv run --with-requirements requirements.txt python -m unittest tests.test_batch_scanner -v
```

预期：通过。

### 任务 4：补齐文档和样例输入，并做最终验证

**文件：**
- 修改：`/Users/licaixin/Desktop/work/browser-shop-web/README.md`
- 修改：`/Users/licaixin/Desktop/work/browser-shop-web/products.json`
- 复核：`/Users/licaixin/Desktop/work/browser-shop-web/docs/superpowers/specs/2026-05-27-amazon-marketplace-stability-design.md`

- [ ] **步骤 1：更新 README 与输入样例**

```json
{
  "asin": "B000FQMWK0",
  "sku": "SKU-001",
  "name": "Biore-Pore-Pack-Black-10ct",
  "marketplace": "sg"
}
```

- [ ] **步骤 2：运行完整单测**

运行：

```bash
uv run --with-requirements requirements.txt python -m unittest discover -s tests -v
```

预期：通过。

- [ ] **步骤 3：运行语法检查**

运行：

```bash
uv run --with-requirements requirements.txt python -m py_compile scanner.py amazon_store_scraper/*.py tests/*.py
```

预期：退出码 0。

- [ ] **步骤 4：用小样例做一次真实运行**

运行：

```bash
uv run --with-requirements requirements.txt python scanner.py --input-json products.json --log-level INFO
```

预期：
- 输出文件成功生成
- 若记录缺少 `marketplace` 或站点不支持，会落成明确失败类型
- 成功记录的 `product_url` 与 marketplace 对应
