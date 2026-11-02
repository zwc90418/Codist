"""结构重复与近似重复（REQ-77）。"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

PUNCT = re.compile(r"[\s，。；：、,.!?！？；：()（）\[\]【】`*_#\-]+")


def normalize(text: str) -> str:
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return PUNCT.sub("", text).lower()


def structural(requirements: list[dict]) -> list[dict[str, str]]:
    seen: dict[str, str] = {}
    findings: list[dict[str, str]] = []
    for item in requirements:
        key = normalize(str(item.get("statement", "")))
        req = item.get("req_id")
        if key and key in seen:
            findings.append({"code": "E_REQ_DUPLICATE", "severity": "block",
                             "path": f"/requirements/{req}", "message": f"与 {seen[key]} 结构重复"})
        seen[key] = str(req)
    return findings


def near(requirements: list[dict], threshold: float = 0.9) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for i, left in enumerate(requirements):
        for right in requirements[i + 1:]:
            a, b = normalize(str(left.get("statement", ""))), normalize(str(right.get("statement", "")))
            if a and b and SequenceMatcher(None, a, b).ratio() >= threshold:
                findings.append({"code": "E_REQ_NEAR_DUPLICATE", "severity": "warn",
                                 "path": f"/requirements/{left.get('req_id')}",
                                 "message": f"与 {right.get('req_id')} 近似重复，须进评审队列"})
    return findings
