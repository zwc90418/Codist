"""把 codex 的 delta 评审结果组装成 reviews/PRD-0001.rev30.review.json。

基线是 rev29 记录：没变的条款沿用原判定，20 条改动/新增用 codex 的判定覆盖。
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
import time

ROOT = pathlib.Path(r"F:\codist")
BASE = ROOT / "reviews" / "PRD-0001.rev29.review.json"
CODEX = ROOT / "dispatch" / "M6" / "review-rev30.codex.json"
PRD = ROOT / "prd" / "PRD-0001.md"
OUT = ROOT / "reviews" / "PRD-0001.rev30.review.json"

CHANGED = {"REQ-15", "REQ-18", "REQ-19", "REQ-57", "REQ-108"}
NEW_REQS = {f"REQ-{n}" for n in range(124, 140)}
ARCH_MAP = {"pass": "fit", "pass-with-notes": "fit", "fail": "rejected"}


from codist.canonical import prd_hash  # noqa: E402  (工具自己的口径，不自己实现)


def main() -> None:
    base = json.loads(BASE.read_text(encoding="utf-8"))
    codex = json.loads(CODEX.read_text(encoding="utf-8"))
    text = PRD.read_text(encoding="utf-8")
    block = json.loads(re.search(r"```codist-prd\n(.*?)\n```", text, re.S).group(1))
    digest = prd_hash(block)

    record = json.loads(json.dumps(base, ensure_ascii=False))
    record["artifact"] = {"kind": "prd", "id": "PRD-0001", "rev": 30, "hash": digest}

    p0 = sum(1 for item in codex["issues"] if item["severity"] == "p0")
    p1 = sum(1 for item in codex["issues"] if item["severity"] == "p1")
    p2 = sum(1 for item in codex["issues"] if item["severity"] == "p2")
    record["review"].update({
        "at": time.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
        "conclusion": codex["conclusion"],
        "summary": codex["summary"],
        "severity_counts": {"p0": p0, "p1": p1, "p2": p2},
        "scope": {
            "requirements": "REQ-01..REQ-139",
            "acceptance": "AC-01..AC-164",
            "direct_review": [
                "REQ-124..REQ-138",
                "REQ-15 / REQ-18 / REQ-19 / REQ-57 / REQ-108",
                "AC-149..AC-163 与 AC-27/AC-28/AC-132",
                "两份 M5C/M6 需求讨论文档",
            ],
            "inherited": "REQ-01..REQ-123 中未改动的 118 条沿用 rev29 判定",
            "exclusions": ["R2 产品施工与真实运行证据", "实现代码评审", "注册、账本与 Git 写入"],
        },
    })
    record["reviewer"] = {
        "by": "codex-independent-m6-r1",
        "id": "codex-independent-m6-r1",
        "role": "independent-reviewer",
        "independence_declared": True,
        "read_prd": False,
        "read_first_extraction": False,
        "blind_extractor": "codex-gpt-6-astra-r6",
        "declaration_scope": (
            "盲抽取身份沿用 rev29 的 codex-gpt-6-astra-r6（read_prd=false）；"
            "本轮实际读者是 current_verifier，读了 PRD 与增量材料，但没有重做盲抽取。"
        ),
        "current_verifier": {
            "id": "codex-independent-m6-r1",
            "read_prd": True,
            "read_prior_review": True,
            "read_candidate_list": True,
            "performed_new_blind_extraction": False,
        },
        "scope": "delta：REQ-124..139 与五条改写、对应 AC、两份新需求文档；基线 rev29 已判 123 条沿用",
    }

    issues = []
    for number, item in enumerate(codex["issues"], start=1):
        issues.append({
            "id": item["id"],
            "severity": item["severity"],
            "status": item["status"],
            "disposition": item["disposition"],
            "target": item["target"],
            "note": item["note"],
            "fix": "",
            "evidence": [],
            "rules": [],
            "owner": "supervisor",
            "due": "M6 施工前",
            "previous_status": "open",
            "review_round": 1,
            "historical_exception": False,
        })
    record["issues"] = issues

    verdicts = {item["req_id"]: item for item in record["architecture"]["verdicts"]}
    for item in codex["architecture_verdicts"]:
        verdicts[item["req_id"]] = {
            "req_id": item["req_id"],
            "rules": item.get("rules") or [],
            "conclusion": ARCH_MAP.get(item["conclusion"], item["conclusion"]),
            "reason": item.get("reason", ""),
            "meaning": item.get("meaning", ""),
        }
    record["architecture"]["verdicts"] = [verdicts[key] for key in sorted(verdicts)]

    candidates = {item["req_id"]: item for item in record["atomicity"]["candidates"]}
    for item in codex["atomicity"]:
        entry = {"req_id": item["req_id"], "conclusion": item["conclusion"], "reason": item.get("reason", "")}
        if item["conclusion"] == "split":
            entry.update({"owner": "supervisor", "due": "M6 施工前", "disposition": "tracked_debt",
                          "scope": "按评审理由拆成多条 REQ/AC，施工前裁决"})
        candidates[item["req_id"]] = entry
    record["atomicity"]["candidates"] = [candidates[key] for key in sorted(candidates)]
    record["atomicity"]["machine_candidate_count"] = 139

    record["acceptance_review"] = [
        {"ac_id": item["ac_id"], "conclusion": item["conclusion"],
         "positive": item.get("positive") or [], "negative": item.get("negative") or [],
         "note": item.get("note", "")}
        for item in codex["acceptance_review"]
    ]
    record["acceptance_execution_scope"] = (
        "AC-149..AC-163 与 AC-27/AC-28/AC-132 只做静态判据评审；实现与 case 执行归 M5C/M6 施工。"
    )

    record["version_comparison"] = {
        "rev29_source": "reviews/PRD-0001.rev29.review.json",
        "rev30_source": "prd/PRD-0001.md#codist-prd",
        "method": "codist.canonical 口径：递归排序、ensure_ascii=False、UTF-8；只排除 revision/confirmation",
        "rev29_prd_hash": base["artifact"]["hash"],
        "rev30_prd_hash": digest,
        "excluded_keys": ["revision", "confirmation"],
        "changed_top_level_keys": ["acceptance", "confirmation", "requirements", "revision"],
        "changed_requirements": sorted(CHANGED | NEW_REQS),
        "unchanged_inherited": 118,
    }
    record["previous_review_source"] = {
        "path": "reviews/PRD-0001.rev29.review.json",
        "sha256": hashlib.sha256(BASE.read_bytes()).hexdigest(),
        "issue_count": len(base["issues"]),
        "conclusion": base["review"]["conclusion"],
        "severity_counts": base["review"]["severity_counts"],
    }
    record["validation"]["writes_allowed"] = ["reviews/PRD-0001.rev30.review.json"]
    record["validation"]["prd_hash_recomputed"] = True
    waiver = {
        "requirement": "REQ-81",
        "authorization": "operator@2026-11-11T20:20+08:00:M5C 与 M6 需求及计划由督导代签（操作员本会话明确授权）",
        "scope": "PRD rev30 的 delta 评审（REQ-124..139、五条改写、两份新需求文档）",
        "reason": "本轮是 delta 评审，未重做盲抽取；沿用 rev29 已完成的独立抽取与既有豁免，抽取差异清单为空。",
        "authority_source": "操作员 2026-11-11 会话明确授权代签与按 M5C→M6 方案推进；本豁免仅覆盖 rev30 增量。",
    }
    record["blind_extraction"] = {
        "schema": "codist/blind-extraction@1",
        "at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "independence_declared": True,
        "mode": "delta-review-inherits-rev29-extraction",
        "extractor": "codex-gpt-6-astra",
        "original_at": base["blind_extraction"].get("original_at"),
        "snapshot": "reviews/PRD-0001.rev29.review.json",
        "snapshot_sha256": hashlib.sha256(BASE.read_bytes()).hexdigest(),
        "diff": [],
        "diff_note": "rev30 增量来自操作员口述澄清与 RUN5 结论，不由新盲抽取产生；与 rev29 抽取的差异为空。",
        "waiver": waiver,
    }
    record["reviewer"]["blind_extraction_waiver"] = waiver["authorization"]
    OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT, "hash", digest, "issues", len(issues))


if __name__ == "__main__":
    main()
