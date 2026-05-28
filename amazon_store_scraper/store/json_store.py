"""JSON 持久化。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_input_records(path: Path) -> list[dict[str, Any]]:
    """读取本地 JSON 文件，并确保顶层是对象数组。"""

    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as exc:
        raise SystemExit(f"输入文件不存在: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit(f"输入文件不是合法 JSON: {exc}") from exc

    if not isinstance(payload, list):
        raise SystemExit("输入 JSON 顶层必须是对象数组。")

    records: list[dict[str, Any]] = []
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            raise SystemExit(
                f"输入中索引 {index} 的元素必须是对象，实际类型是 {type(item).__name__}。"
        )
        records.append(dict(item))
    return records


def write_json(result: object, destination: Path) -> None:
    """将结果对象序列化并写入 JSON 文件。"""

    if hasattr(result, "to_dict"):
        payload = result.to_dict()
    else:
        payload = result
    destination.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
