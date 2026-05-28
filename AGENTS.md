# Repository Guidelines

## 项目结构与模块组织
- `scanner.py`：命令行入口。读取本地商品 JSON，按 `asin` 批量抓取并输出增强后的 JSON。
- `amazon_store_scraper/`：核心抓取逻辑。
- `amazon_store_scraper/batch_scanner.py`：批量 ASIN 处理主流程，负责去重、调度浏览器抓取、回填结果。
- `amazon_store_scraper/product_parser.py`：解析商品页中的 `rating`、`review_count` 和标题。
- `amazon_store_scraper/browser.py`：Playwright 浏览器生命周期与页面导航封装。
- `amazon_store_scraper/utils.py`：ASIN、路径、URL、JSON 写入等工具函数。
- `output/`：本地输入样例和运行产物，视为生成目录。

## 构建、测试与开发命令
- `uv run --with-requirements requirements.txt python -m playwright install chromium`
  安装 Playwright 所需浏览器。
- `uv run --with-requirements requirements.txt python scanner.py --input-json .\products.json`
  运行批量 ASIN 抓取。
- `uv run --with-requirements requirements.txt python -m py_compile scanner.py amazon_store_scraper\*.py`
  做快速语法检查。

## 代码风格与命名约定
- 使用 Python 3、4 空格缩进、公共函数保留类型标注。
- 函数、变量、模块用 `snake_case`，常量用 `UPPER_SNAKE_CASE`。
- 注释保持简短，优先解释不直观的逻辑，例如 ASIN 去重、页面中转、反爬拦截。
- 默认使用 ASCII；只有文件本身已经包含中文说明时再继续使用中文。

## 测试建议
- 目前没有正式测试框架，变更后至少执行：
  - `py_compile` 语法检查
  - 一次真实样例抓取，例如 `output/sample_products.json`
- 重点验证正常商品、重复 ASIN、非法 ASIN、被拦截页面这几类情况。

## 提交与合并请求建议
- 当前工作区没有 Git 历史可参考，建议使用简短祈使句提交信息，例如：`Add batch ASIN enrichment flow`。
- PR 保持单一主题，并附上：
  - 修改内容
  - 验证命令
  - 如有抓取行为变化，附示例输入输出路径

## 安全与配置提示
- 不要提交真实客户数据或大体积抓取结果。
- Amazon 可能触发验证码或限流，先用小批量输入验证，再扩大规模。
