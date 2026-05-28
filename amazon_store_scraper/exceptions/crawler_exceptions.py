"""抓取失败分类和识别逻辑。"""

from __future__ import annotations


class FailureType:
    """机器可读失败类型。"""

    ANTI_BOT = "anti_bot"
    TIMEOUT = "timeout"
    REDIRECT_ISSUE = "redirect_issue"
    PARSE_ERROR = "parse_error"
    UNSUPPORTED_MARKETPLACE = "unsupported_marketplace"
    MISSING_MARKETPLACE = "missing_marketplace"
    INVALID_ASIN = "invalid_asin"


def classify_failure_for_retry(exc: Exception) -> str:
    """根据异常内容判断重试分类。"""

    message = str(exc).lower()
    if "robot check" in message or "验证码" in message:
        return FailureType.ANTI_BOT
    if (
        isinstance(exc, TimeoutError)
        or "timeout" in message
        or "timed out" in message
        or exc.__class__.__name__.lower().endswith("timeouterror")
    ):
        return FailureType.TIMEOUT
    if "continue shopping" in message or "redirect" in message:
        return FailureType.REDIRECT_ISSUE
    return FailureType.PARSE_ERROR

