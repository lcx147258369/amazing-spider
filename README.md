# Amazon ASIN 批量抓取工具

这是一个面向多个 Amazon 站点的批量抓取工具，当前做三件事：

1. 读取本地商品 JSON 列表
2. 按每条记录的 `marketplace` 打开对应站点的商品详情页
3. 抓取 `rating` 和 `review_count`，再把结果补充回原始记录并保存为本地 JSON

## 当前支持

- 支持按记录指定 `marketplace`
- 支持混合站点输入
- 输入格式为本地 JSON 对象数组
- 输出格式为本地 JSON 文件
- 输出中保留原始商品字段
- 基于 Playwright 做真实浏览器抓取

## 目录结构

项目已经按工程化爬虫的思路做了分层：

- `amazon_store_scraper/config/`：配置项，例如超时、站点映射、默认输出目录
- `amazon_store_scraper/core/`：浏览器会话、延迟重试、日志初始化
- `amazon_store_scraper/crawler/`：批量调度与回填主流程
- `amazon_store_scraper/parser/`：商品详情页解析
- `amazon_store_scraper/store/`：JSON 落盘
- `amazon_store_scraper/models/`：数据模型
- `amazon_store_scraper/exceptions/`：失败类型和异常分类
- `amazon_store_scraper/utils/`：ASIN、marketplace、路径工具

根目录下保留了 `scanner.py` 作为 CLI 入口，`amazon_store_scraper/` 下的旧扁平模块则保留为兼容导出层，避免现有调用方式失效。
这些旧模块只建议作为过渡层使用，新的开发请优先走下方推荐导入路径。

## 推荐导入路径

- `amazon_store_scraper.config.settings`
- `amazon_store_scraper.core.browser`
- `amazon_store_scraper.core.retry`
- `amazon_store_scraper.core.logger`
- `amazon_store_scraper.crawler.batch_crawler`
- `amazon_store_scraper.parser.product_parser`
- `amazon_store_scraper.store.json_store`
- `amazon_store_scraper.models.records`
- `amazon_store_scraper.exceptions.crawler_exceptions`
- `amazon_store_scraper.utils.asin`
- `amazon_store_scraper.utils.marketplace`
- `amazon_store_scraper.utils.paths`
- `amazon_store_scraper.presenter.summary`
- `amazon_store_scraper.service.batch_service`

## 输入格式

输入文件必须是 JSON 数组，每一项至少包含 `asin` 字段。`marketplace` 建议填写短码，例如 `sg`、`us`；如果为空，会默认走 `us` 对应的 `https://www.amazon.com/`。例如：

```json
[
  {
    "asin": "B09QQ6GWW3",
    "sku": "SKU-001",
    "name": "Product A",
    "marketplace": "sg"
  },
  {
    "asin": "B09QQ662C1",
    "sku": "SKU-002",
    "name": "Product B",
    "marketplace": "us"
  }
]
```

## 环境准备

先安装 Python 3.11+，再安装依赖和 Playwright 浏览器：

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
```

如果你使用 `uv`，可直接执行：

```powershell
uv run --with-requirements requirements.txt python -m playwright install chromium
uv run --with-requirements requirements.txt python scanner.py --input-json .\products.json
```

## 使用方式

基础运行：

```powershell
python scanner.py --input-json .\products.json
```

指定输出文件：

```powershell
python scanner.py --input-json .\products.json --output-json .\output\products_enriched.json
```

打开浏览器窗口便于调试：

```powershell
python scanner.py --input-json .\products.json --show-browser --log-level DEBUG
```

## 输出结构

默认输出到 `output/` 目录，文件内容会保留你原始的字段，并补充：

- `product_url`
- `title`
- `rating`
- `review_count`
- `status`
- `error`
- `failure_type`
- `attempt_count`
- `retry_count`
- `fetched_at`

批次级字段还包括：

- `marketplace`
- `requested_count`
- `unique_asin_count`
- `succeeded_count`
- `failed_count`
- `missing_marketplace_count`
- `unsupported_marketplace_count`
- `retried_count`
- `anti_bot_count`
- `generated_at`

## 调试说明

- `failure_type`：机器可读失败类型，便于区分 `anti_bot`、`timeout`、`redirect_issue`、`parse_error`、`unsupported_marketplace` 等。
- `attempt_count`：当前条目一共尝试了几次，未重试时为 `1`。
- `retry_count`：当前条目实际重试了几次，最多为 `1`。
- 如果 `marketplace` 为空，会默认使用 `us`，也就是 `https://www.amazon.com/`。

## 注意事项

- 缺少 `asin`、缺少 `marketplace`、ASIN 非法或站点不支持的记录会被标记为失败，但不会中断整批任务。
- 同一 `marketplace` 下的重复 ASIN 只会真正抓一次，结果会回填到所有重复记录。
- Amazon 可能触发验证码、限流或中转页，这类问题会写入 `status`、`error` 和 `failure_type`。
- 这是本地验证用 MVP，不是生产级采集系统。
