# Architecture

## Overview

This project is organized as a layered Amazon scraping application:

- `scanner.py` is the CLI entrypoint.
- `service/` orchestrates one batch job.
- `crawler/` owns batch scheduling and product enrichment.
- `parser/` owns Amazon page parsing.
- `core/` owns browser, retry, and logging infrastructure.
- `store/` owns JSON input and output.
- `models/` owns the data structures shared across layers.
- `exceptions/` owns typed scraper failures.
- `utils/` owns small pure helpers.

## Flow

1. `scanner.py` parses CLI arguments.
2. `service.batch_service.run_batch_service()` loads input, resolves output path, runs the batch crawler, and persists the result.
3. `crawler.batch_crawler.enrich_records_by_asin()` normalizes ASINs and marketplaces, deduplicates work, and orchestrates browser execution.
4. `parser.product_parser.ProductParser` opens product pages and extracts title, rating, and review count.
5. `core.browser` manages Playwright sessions.
6. `core.retry` supplies pacing and retry delays.
7. `store.json_store` reads input JSON and writes output JSON.

## Compatibility

The old flat modules were removed after migration. New code should use the layered package paths listed above.

## Notes

- Marketplace defaults to `us` when empty.
- Missing or unsupported marketplaces are tracked separately in batch output.
- Failure classification is machine-readable via `failure_type`.
