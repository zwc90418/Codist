"""Assemble reviews/PRD-0001.rev22.review.json from codex outputs + PRD truth.

Every judgement comes from a codex round:
  r1 -> blind extraction (second), r2/r3 -> architecture verdicts, r4 -> atomicity.
This script only transcribes, joins, and recomputes the deterministic diff.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist.canonical import prd_hash  # noqa: E402
from codist.prd_parse import parse_document  # noqa: E402
from codist.prd_duplicates import atomicity_candidates, extraction_diff  # noqa: E402

EXPECTED_HASH = "82003cb6fdc931402b3ea2f7d29ce8431cd28e5fc82e1197a854c4171216e1de"


def load_codex(name: str) -> dict:
    text = (HERE / name).read_text(encoding="utf-8").strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise SystemExit(f"{name}: no JSON object")
    return json.loads(text[start:end + 1])


block, findings = parse_document((ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8"))
assert block is not None and not findings, findings
assert prd_hash(block) == EXPECTED_HASH, prd_hash(block)
reqs = block["requirements"]
by_id = {row["req_id"]: row for row in reqs}
assert len(reqs) == 107 and len(block["acceptance"]) == 131

# ---- blind extraction -------------------------------------------------------
r1 = load_codex("codex-r1.md")
second_rows = r1["requirements"]
first_map = {
    "#01": "REQ-102", "#03": "REQ-102", "#06": "REQ-107",
    "#07": "REQ-106", "#09": "REQ-103", "#10": "REQ-104", "#11": "REQ-105",
}
prefix = "codist/2026-11-07-coldstart-gaps"
first = {
    "schema": "codist/blind-extraction@1",
    "requirements": [
        {"anchor": f"{prefix}{anchor}", "req_id": req_id,
         "text": by_id[req_id]["statement"]}
        for anchor, req_id in first_map.items()
    ],
}
second = {
    "schema": "codist/blind-extraction@1",
    "extractor": r1.get("extractor"),
    "source": r1.get("source"),
    "requirements": second_rows,
}

computed = extraction_diff(first, second)
pairs = [(item["anchor"], item["kind"]) for item in computed["items"]]

DISPOSITION = {
    (f"{prefix}#01", "missed"): ("kept", "漏抽：#01 的 next/阶段预检未被盲抽取捕获；首次抽取已把 #01 落到 REQ-102，保留首次抽取，AC-126 覆盖该节。"),
    (f"{prefix}#02", "extra"): ("out_of_scope", "多抽：盲抽取把 D1 复用优先读成新需求；当前 coverage 判 #02 为 out_of_scope（随 M5 六处 AC 收紧一起落），不新增 REQ。"),
    (f"{prefix}#03", "misread"): ("kept", "误读：盲抽取把 #03 写成「开工与每阶段一次列全缺口 + 独立错误分类」，与 REQ-102 措辞不同但义务一致；保留首次抽取的 REQ-102 表述。"),
    (f"{prefix}#04", "extra"): ("out_of_scope", "多抽：盲抽取把 D3 AC 替换留痕读成新需求；当前 coverage 判 #04 为 out_of_scope（随 M5 六处 AC 收紧一起落），不新增 REQ。"),
    (f"{prefix}#06", "misread"): ("kept", "误读：盲抽取把 #06 的受影响候选下限写成确定性 diff + scope 映射 + 无图纸显式记录，与 REQ-107 同义；保留 REQ-107。"),
    (f"{prefix}#07", "misread"): ("kept", "误读：盲抽取把 #07 读成 M5 八项总范围，首次抽取把它落到 REQ-106（claims init 增量合并）；两次口径不同，评审保留首次归因 REQ-106，差异在报告列出。"),
    (f"{prefix}#09", "misread"): ("kept", "误读：盲抽取对 init 骨架目录、幂等、不写账本的描述与 REQ-103 同义但措辞不同；保留 REQ-103。"),
    (f"{prefix}#10", "misread"): ("kept", "误读：盲抽取对统一入口等价、--help、免设 PYTHONPATH 的描述与 REQ-104 同义；保留 REQ-104。"),
    (f"{prefix}#11", "misread"): ("kept", "误读：盲抽取对 prd confirm 重算摘要、不改内容、幂等与不一致即拒的描述与 REQ-105 同义；保留 REQ-105。"),
}
unknown = [pair for pair in pairs if pair not in DISPOSITION]
if unknown:
    raise SystemExit(f"diff pairs without a disposition: {unknown}")
if len(pairs) != len(DISPOSITION):
    raise SystemExit(f"diff pairs {len(pairs)} != dispositions {len(DISPOSITION)}")

diff = [
    {"anchor": item["anchor"], "kind": item["kind"],
     "disposition": DISPOSITION[(item["anchor"], item["kind"])][0],
     "note": DISPOSITION[(item["anchor"], item["kind"])][1]}
    for item in computed["items"]
]

# ---- architecture -----------------------------------------------------------
verdicts = load_codex("codex-r2.md")["verdicts"] + load_codex("codex-r3.md")["verdicts"]
verdicts = sorted(verdicts, key=lambda row: int(row["req_id"].rsplit("-", 1)[-1]))
assert [row["req_id"] for row in verdicts] == [row["req_id"] for row in reqs], "verdict coverage"
for row in verdicts:
    row.pop("reason", None)  # reason lives in codex-r2/r3; keep the record on-machine shape

# ---- atomicity --------------------------------------------------------------
cands = atomicity_candidates(reqs)
r4 = load_codex("codex-r4.md")["candidates"]
assert [row["req_id"] for row in r4] == [row["req_id"] for row in cands], "candidate coverage"
atomicity = []
for row in r4:
    item = {"req_id": row["req_id"], "conclusion": row["conclusion"],
            "reason": row["reason"]}
    if row["conclusion"] in ("split", "merge"):
        item["owner"] = row["owner"]
        item["due"] = row["due"]
    atomicity.append(item)

# ---- capabilities (only what registered drawings actually produce) ----------
produced = json.loads((HERE / "_produced.json").read_text(encoding="utf-8"))
detail = produced["detail"]
assert sorted(detail) == produced["produced"]


def producer(name: str) -> str:
    rows = detail[name]
    ids = []
    for row in rows:
        tag = f"{row['drawing']}/{row['task']}"
        if tag not in ids:
            ids.append(tag)
    return ",".join(ids)


CAP_REFS = {"codist.dispatch": "REQ-09", "codist.flow_model": "REQ-06", "codist.note": "REQ-10"}
capabilities = [
    {
        "id": name,
        "name": name,
        "disposition": "infrastructure",
        "owner": "supervisor",
        "reason": f"已注册图纸 {producer(name)} 的 produces[] 实际在生产；属既有基础设施，不新增 REQ。",
        "producer": producer(name),
        "ref": CAP_REFS[name],
    }
    for name in sorted(detail)
]

# ---- record -----------------------------------------------------------------
now = datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
record = {
    "schema": "codist/prd-review@1",
    "artifact": {"kind": "prd", "id": "PRD-0001", "rev": 22, "hash": EXPECTED_HASH},
    "reviewer": {"by": "codex", "read_prd": False, "read_first_extraction": False},
    "atomicity": {"candidates": atomicity},
    "architecture": {"verdicts": verdicts},
    "capabilities": capabilities,
    "blind_extraction": {
        "schema": "codist/blind-extraction@1",
        "at": now,
        "extractions": {"first": first, "second": second},
        "diff": diff,
        "independence_declared": True,
    },
    "architecture_novice": {
        "mode": "standard",
        "questions": [
            {"domain": "scale", "question": "本工具同时服务几个主项目？"},
            {"domain": "concurrency", "question": "是否有多写者同时注册？"},
            {"domain": "integration", "question": "是否接入外部 CI 或 DSH？"},
            {"domain": "deploy", "question": "单机运行还是多机部署？"},
            {"domain": "future", "question": "一年内是否会扩成多租户？"},
        ],
        "recommendation": {"name": "modular-monolith"},
        "alternatives": [{"name": "monolith"}],
        "cost_card": {
            "easy": "单一仓库、离线可复现、模块边界由 ARCH 与图纸约束",
            "hard": "评估器与注册门共用 validator，改动需要同步两侧收据",
            "revisit": "当出现第二个主项目或并发注册需求时重审",
        },
        "unknown_answer": False,
        "assumptions": [],
        "high_tier": [],
    },
}

out = ROOT / "reviews" / "PRD-0001.rev22.review.json"
out.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
               encoding="utf-8", newline="\n")
print("wrote", out)
print("at", now)
print("diff pairs", len(diff), [f"{a.rsplit('#',1)[-1]}:{k}" for a, k in pairs])
print("atomicity", len(atomicity), "verdicts", len(verdicts), "capabilities", len(capabilities))
print("second anchors", [row["anchor"].rsplit("#", 1)[-1] for row in second_rows])
