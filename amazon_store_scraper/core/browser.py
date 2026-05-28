"""基于 Playwright 的浏览器封装。"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Iterator

from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)

from amazon_store_scraper.config.settings import DEFAULT_TIMEOUT_MS, DEFAULT_USER_AGENT

LOGGER = logging.getLogger(__name__)


class BrowserSession:
    """对 Playwright browser context 的轻量封装。"""

    def __init__(
        self,
        playwright: Playwright,
        browser: Browser,
        context: BrowserContext,
        timeout_ms: int = DEFAULT_TIMEOUT_MS,
    ) -> None:
        self._playwright = playwright
        self._browser = browser
        self._context = context
        self._timeout_ms = timeout_ms

    def new_page(self) -> Page:
        """创建新页面，并继承统一的超时策略。"""

        page = self._context.new_page()
        page.set_default_timeout(self._timeout_ms)
        return page

    def navigate(self, page: Page, url: str) -> None:
        """打开页面，并尽量处理 Amazon 常见的中转或延迟加载情况。"""

        LOGGER.debug("正在访问页面: %s", url)
        page.goto(url, wait_until="domcontentloaded", timeout=self._timeout_ms)
        self._dismiss_continue_shopping(page)
        try:
            page.wait_for_load_state("networkidle", timeout=min(self._timeout_ms, 5_000))
        except PlaywrightTimeoutError:
            LOGGER.debug("页面 %s 未达到 networkidle，继续后续流程。", url)
        page.wait_for_timeout(1_000)

    @staticmethod
    def _dismiss_continue_shopping(page: Page) -> None:
        """尝试穿过 Amazon 偶发出现的 Continue shopping 中转页。"""

        candidates = [
            page.get_by_role("button", name="Continue shopping"),
            page.get_by_role("link", name="Continue shopping"),
            page.locator("input[type='submit'][aria-labelledby*='continue']"),
            page.locator("text=Continue shopping"),
        ]
        for locator in candidates:
            try:
                if locator.count() == 0:
                    continue
                locator.first.click(timeout=2_000)
                page.wait_for_load_state("domcontentloaded", timeout=10_000)
                return
            except Exception:
                continue

    def close(self) -> None:
        self._context.close()
        self._browser.close()
        self._playwright.stop()


@contextmanager
def managed_browser(
    headless: bool = True,
    timeout_ms: int = DEFAULT_TIMEOUT_MS,
) -> Iterator[BrowserSession]:
    """提供一组带默认配置的 Chromium 会话，用于一次抓取任务。"""

    # 这段上下文只负责启动和清理 Playwright 生命周期。
    playwright = sync_playwright().start()
    # 一个真实 Chromium 实例承载整批抓取，避免每条记录都重新启动浏览器。
    browser = playwright.chromium.launch(
        headless=headless,
        args=[
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "--no-sandbox",
        ],
    )
    # 统一的 context 配置，保证每次批次运行的行为更稳定。
    context = browser.new_context(
        user_agent=DEFAULT_USER_AGENT,
        viewport={"width": 1440, "height": 2200},
        locale="en-US",
        timezone_id="America/Los_Angeles",
    )
    context.set_default_timeout(timeout_ms)
    context.set_default_navigation_timeout(timeout_ms)
    session = BrowserSession(
        playwright=playwright, browser=browser, context=context, timeout_ms=timeout_ms
    )
    try:
        yield session
    finally:
        session.close()
