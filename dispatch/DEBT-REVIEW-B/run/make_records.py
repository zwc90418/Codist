"""把 6 份 codex 评审报告落成 codist/review@2 记录（只写 reviews/ 下点名的 6 个文件）。

只读输入：drawings/*.md、arch/ARCH-0001.md、prd/*、dispatch/DEBT-REVIEW-B/**。
输出：reviews/<ID>.rev<N>.review.json
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import review_checks, review_model, review_schema  # noqa: E402

BASE = Path("dispatch/DEBT-REVIEW-B")
RUN = BASE / "run"
REVIEWS = BASE / "reviews"
OUT = Path("reviews")

PRD_REV = 32
PRD_HASH = "ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a"
ARCH_REV = 17
ARCH_HASH = "aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c"

TZ = timezone(timedelta(hours=8))

#: 发现归类码（review@2 的 finding.code 只要求非空；这里按审计面分五类）。
CODE_BY_HINT = (
    ("追溯", "D_TRACE"),
    ("REQ", "D_TRACE"),
    ("AC", "D_TRACE"),
    ("模块", "D_MODULE"),
    ("ARCH", "D_MODULE"),
    ("层", "D_MODULE"),
    ("判据", "D_EVIDENCE"),
    ("命令", "D_EVIDENCE"),
    ("假绿", "D_EVIDENCE"),
    ("假红", "D_EVIDENCE"),
    ("断言", "D_EVIDENCE"),
    ("冲突", "D_CONTRACT"),
    ("契约", "D_CONTRACT"),
    ("一致", "D_CONSISTENCY"),
    ("正文", "D_CONSISTENCY"),
    ("机器块", "D_CONSISTENCY"),
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def classify(text: str) -> str:
    for hint, code in CODE_BY_HINT:
        if hint in text:
            return code
    return "D_DOC"


def parse_report(markdown: str) -> dict:
    """从评审报告里抽 findings、计数与结论（逐字取，不改写）。"""
    lines = markdown.splitlines()
    findings: list[dict] = []
    current: dict | None = None
    header = re.compile(r"^#{2,4}\s*(?:F)?(\d+)?\s*\[(P[0-3])\]\s*(.*)$")
    loc_re = re.compile(
        r"((?:drawings|arch|prd|tests|src|dispatch|docs)/[\w./\-\[\]]+?\.(?:md|json|py|ps1|txt))"
        r":(\d+(?:[-–]\d+)?)"
    )
    link_re = re.compile(r"\[([^\]]+)\]\([^)]*\)")
    for raw in lines:
        line = raw.strip()
        line = link_re.sub(lambda m: m.group(1), line)
        match = header.match(line)
        if match:
            if current:
                findings.append(current)
            rest = match.group(3).strip()
            location = ""
            found = loc_re.search(rest)
            if found:
                location = f"{found.group(1)}:{found.group(2)}"
                rest = (rest[: found.start()] + rest[found.end():]).strip(" —-—:")
            current = {
                "id": f"F{len(findings) + 1}",
                "severity": match.group(2),
                "path": location,
                "title": rest,
                "body": [],
            }
        elif current is not None:
            if line.startswith("##"):
                findings.append(current)
                current = None
            elif line:
                current["body"].append(line)
    if current:
        findings.append(current)

    counts = {sev: 0 for sev in ("p0", "p1", "p2", "p3")}
    for finding in findings:
        counts[finding["severity"].lower()] += 1

    declared = {}
    for key in ("p0", "p1", "p2", "p3"):
        hits = re.findall(rf"(?im)^\s*{key}\s*:\s*(\d+)\s*$", markdown)
        declared[key] = int(hits[-1]) if hits else None
    conclusion_hits = re.findall(
        r"(?im)^\s*conclusion\s*:\s*(pass-with-notes|pass|fail)\s*$", markdown
    )
    return {
        "findings": findings,
        "parsed_counts": counts,
        "declared_counts": declared,
        "conclusion": conclusion_hits[-1] if conclusion_hits else None,
    }


def build_one(did: str, info: dict, at: str) -> dict:
    rev = info["revision"]
    report_path = REVIEWS / f"{did}.rev{rev}.r1.md"
    markdown = report_path.read_text(encoding="utf-8")
    parsed = parse_report(markdown)

    meta = json.loads((RUN / f"{did}.rev{rev}.r1.exit.json").read_text(encoding="utf-8-sig"))
    axes = review_model.axes(".", "drawing", f"drawings/{did}.rev{rev}.json")

    drawing_bytes = Path(info["path"]).read_bytes()
    materials = {}
    for rel in (
        info["path"],
        "arch/ARCH-0001.rev17.md",
        "prd/PRD-0001.md",
        "prd/PRD-0001.rev32.json",
        f"dispatch/DEBT-REVIEW-B/prompts/{did}.r1.md",
    ):
        materials[rel] = sha256_bytes(Path(rel).read_bytes())

    findings = []
    for index, finding in enumerate(parsed["findings"], start=1):
        body = " ".join(finding["body"])
        findings.append(
            {
                "id": f"F{index}",
                "severity": finding["severity"],
                "code": classify(finding["title"] + " " + body),
                "path": finding["path"],
                "message": (finding["title"] + "：" + body).strip("："),
                "summary": finding["title"],
            }
        )

    declared = parsed["declared_counts"]
    counts = parsed["parsed_counts"]
    if any(declared[key] is None for key in counts):
        raise SystemExit(f"{did}: 报告缺少计数段 {declared}")
    conclusion = parsed["conclusion"]
    if conclusion is None:
        raise SystemExit(f"{did}: 报告缺少 conclusion")
    if any(declared[key] != counts[key] for key in counts):
        raise SystemExit(f"{did}: 报告自报计数 {declared} 与实际条目 {counts} 不一致")

    counters = (
        f"P0 {declared['p0']} / P1 {declared['p1']} / "
        f"P2 {declared['p2']} / P3 {declared['p3']}"
    )
    brief = (
        f"codex gpt-6-astra（reasoning high，-s read-only，exit {meta['exit']}）"
        f"对 {did} rev{rev} 的一次只读独立评审：结论 {conclusion}，计数 {counters}。"
        f"评审时 ARCH 已注册版本为 rev17（材料绑不可变快照 arch/ARCH-0001.rev17.md；"
        f"工作稿 arch/ARCH-0001.md 评审期间被并发会话改写为 rev18 候选，rev18 未注册），"
        f"pins 按 PRD rev32 / ARCH rev17 填；图纸自身钉 PRD rev{info['prd_pin']['rev']} / "
        f"ARCH rev{info['arch_pin']['revision']}，属历史口径。该图只读：findings 只登记不修，"
        f"本轮不改图纸、不注册、不 Git。"
    )
    if len(brief) > review_schema.MAX_BRIEF_CHARS:
        raise SystemExit(f"{did}: brief 超长 {len(brief)}")

    artifact = {
        "kind": "drawing",
        "id": did,
        "rev": rev,
        "label": info["title"],
        "sha256": sha256_bytes(drawing_bytes),
        "bytes_len": len(drawing_bytes),
        "path": info["path"],
    }

    return {
        "schema": review_schema.SCHEMA,
        "type": "drawing",
        "mode": axes["mode"],
        "stage": axes["stage"],
        "input": {
            "artifact": artifact,
            "pins": [
                {"kind": "prd", "id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH},
                {"kind": "arch", "id": "ARCH-0001", "rev": ARCH_REV, "hash": ARCH_HASH},
            ],
            "rubric": review_schema.RUBRIC,
            "materials": materials,
        },
        "coverage": {
            "anchors": info["anchors"],
            "req_refs": info["trace_req_union"],
            "ac_refs": info["trace_ac_union"],
            "tasks": info["task_ids"],
        },
        "findings": findings,
        "exits": [
            {
                "cmd": meta["cmd"],
                "exit": meta["exit"],
                "report": f"dispatch/DEBT-REVIEW-B/reviews/{did}.rev{rev}.r1.md",
            }
        ],
        "conclusion": conclusion,
        "reviewer": {
            "by": "codex-gpt-6-astra",
            "role": "独立评审",
            "independence_declared": True,
        },
        "at": at,
        "brief": brief,
    }


def main() -> int:
    dump = json.loads((RUN / "dump.json").read_text(encoding="utf-8-sig"))
    prd_machine = json.loads(
        Path("prd/PRD-0001.rev32.json").read_text(encoding="utf-8-sig")
    )["machine"]
    req_index = {row["req_id"]: row for row in prd_machine["requirements"]}
    for info in dump.values():
        anchors: list[str] = []
        for rid in info["trace_req_union"]:
            for anchor in req_index[rid].get("source_refs") or []:
                if anchor not in anchors:
                    anchors.append(anchor)
        info["anchors"] = sorted(anchors)

    now = datetime.now(TZ).replace(microsecond=0)
    summary = []
    for did, info in dump.items():
        rev = info["revision"]
        target = OUT / f"{did}.rev{rev}.review.json"
        record = build_one(did, info, now.isoformat())

        problems, _canonical = review_schema.validate_report(record)
        if problems:
            print(json.dumps({"id": did, "validate": problems}, ensure_ascii=False, indent=1))
            return 1
        payload = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
        target.write_text(payload, encoding="utf-8", newline="\n")

        written = target.read_bytes()
        reread = json.loads(written.decode("utf-8"))
        problems2, _ = review_schema.validate_report(reread)
        if problems2:
            print(json.dumps({"id": did, "revalidate": problems2}, ensure_ascii=False, indent=1))
            return 1

        drawing_digest = sha256_bytes(Path(info["path"]).read_bytes())
        artifact = reread["input"]["artifact"]
        parsed = parse_report(Path(f"dispatch/DEBT-REVIEW-B/reviews/{did}.rev{rev}.r1.md").read_text(encoding="utf-8"))
        artifact_scope = {
            "kind": "drawing",
            "id": did,
            "rev": rev,
            "path": info["path"],
            "sha256": artifact["sha256"],
            "bytes_len": artifact["bytes_len"],
            "scope": {
                key: reread["coverage"][key]
                for key in ("anchors", "req_refs", "ac_refs", "tasks")
            },
            "label": info["title"],
        }
        gate = review_checks.gates(
            ".", report=reread, artifact=artifact_scope, owner="supervisor", due="2026-12-31"
        )
        summary.append(
            {
                "id": did,
                "rev": rev,
                "record": target.as_posix(),
                "record_sha256": sha256_bytes(written),
                "artifact_sha256": artifact["sha256"],
                "drawing_bytes_sha256": drawing_digest,
                "artifact_matches_drawing_bytes": artifact["sha256"] == drawing_digest,
                "conclusion": reread["conclusion"],
                "report_declared_conclusion": parsed["conclusion"],
                "counts": parsed["declared_counts"],
                "findings_in_record": len(reread["findings"]),
                "mode": reread["mode"],
                "stage": reread["stage"],
                "registration": gate["registration"]["verdict"],
                "registration_findings": gate["registration"]["findings"],
                "dispatch": gate["dispatch"]["verdict"],
                "closure": gate["closure"]["verdict"],
                "registration_debt": gate["registration"]["debt"],
            }
        )
        print(did, "->", target, reread["conclusion"], parsed["declared_counts"], "reg=", gate["registration"]["verdict"])

    (RUN / "records_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
