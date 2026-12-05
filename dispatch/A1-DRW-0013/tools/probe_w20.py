"""W-20 接线证据：经真实 drawing.check_file → check_milestone → review_gate 链。

模式：
- ``entry``：PRD 已注册、首张图、缺独立评审记录 → 必须出现 E_DECISION_MISSING；
- ``disconnected``：同一夹具，把 ``prd_revision.review_gate`` 进程内置为 no-op →
  E_DECISION_MISSING 必须消失（证明到达该调用的唯一路径是 check_milestone 的调用）。

夹具是 ``tests/fixtures/hidden-review`` 的 @2 最小图；这里在**临时副本**里补齐 @2
结构必填字段（不改测试夹具、不改真仓库），让它能走到里程碑门。只读仓库。
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from codist import prd_revision  # noqa: E402
from codist.canonical import prd_hash  # noqa: E402
from codist.drawing import check_file  # noqa: E402
from codist.prd import read_document as read_prd  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "hidden-review"


def _block_of(path: Path) -> tuple[str, dict]:
    text = path.read_text(encoding="utf-8")
    marker = "```codist-drawing\n"
    start = text.index(marker) + len(marker)
    end = text.index("\n```", start)
    return text, json.loads(text[start:end])


def _repair(block: dict, prd: dict) -> dict:
    block = json.loads(json.dumps(block))
    block["schema"] = "codist/drawing@2"
    block["forbidden"] = []
    arch = block.setdefault("architecture", {})
    arch["forbidden_edges"] = []
    arch["ceilings"] = {"file_lines": 1500, "method_lines": 80, "type_members": 20}
    arch["entrypoints"] = []
    arch["wiring"] = []
    for task in block.get("tasks") or []:
        task["depends_on"] = []
        task["prerequisite"] = []
        task["done_when"] = {"evidence": [], "fail": ["夹具"]}
        task["expected"] = []
        task["must_not"] = ["夹具"]
        task["touches"] = []
        task["declarations"] = {"authority_of": ["fixture#main"]}
        task["traces"] = {
            "prd": {"id": prd.get("prd_id"), "rev": prd.get("revision"),
                    "hash": prd_hash(prd)},
            "req_refs": ["REQ-941"],
            "ac_refs": ["AC-941"],
        }
        for deliverable in task.get("deliverables") or []:
            deliverable.pop("produces", None)
    return block


def _root(tmp: str) -> Path:
    root = Path(tmp) / "repo"
    root.mkdir()
    for name in ("prd", "drawings", "docs"):
        shutil.copytree(FIXTURES / name, root / name)
    prd, findings = read_prd(root / "prd" / "PRD-9301.md")
    if prd is None or findings:
        raise SystemExit(f"fixture PRD 解析失败：{findings}")
    (root / "prd" / "REGISTRY.json").write_text(
        json.dumps({"schema": "codist/prd-registry@1", "entries": [{
            "at": "2026-11-01T00:00:00Z", "prd_id": "PRD-9301",
            "revision": 1, "prd_hash": prd_hash(prd),
        }]}, ensure_ascii=False, indent=2),
        encoding="utf-8", newline="\n",
    )
    (root / "reviews").mkdir(exist_ok=True)
    path = root / "drawings" / "DRW-9301.md"
    text, block = _block_of(path)
    marker = "```codist-drawing\n"
    start = text.index(marker) + len(marker)
    end = text.index("\n```", start)
    path.write_text(
        text[:start] + json.dumps(_repair(block, prd), ensure_ascii=False, indent=2, sort_keys=True)
        + text[end:],
        encoding="utf-8", newline="\n",
    )
    return root


def _run(disconnect: bool) -> list[dict[str, str]]:
    with tempfile.TemporaryDirectory() as tmp:
        root = _root(tmp)
        if disconnect:
            with mock.patch.object(prd_revision, "review_gate", return_value=None):
                findings = check_file(root / "drawings" / "DRW-9301.md",
                                      stage="full", root=root)
        else:
            findings = check_file(root / "drawings" / "DRW-9301.md",
                                  stage="full", root=root)
    return findings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("entry", "disconnected"), required=True)
    args = parser.parse_args()
    findings = _run(args.mode == "disconnected")
    codes = [item["code"] for item in findings]
    hit = "E_DECISION_MISSING" in codes
    print(f"mode={args.mode} findings={sorted(set(codes))} review_gate_hit={hit}")
    if args.mode == "entry":
        return 0 if hit else 1
    return 0 if not hit else 1


if __name__ == "__main__":
    raise SystemExit(main())
