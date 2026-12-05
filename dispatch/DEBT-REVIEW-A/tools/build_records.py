# -*- coding: utf-8 -*-
"""Build codist/review@2 records for DEBT-REVIEW-A from real codex reports.

Reads: drawings/<ID>.md, drawings/<ID>.rev<N>.json, the codex report under
dispatch/DEBT-REVIEW-A/reviews/, arch/ARCH-0001.md, prd/PRD-0001.md, the prompt.
Writes: reviews/<ID>.rev<N>.review.json, dispatch/DEBT-REVIEW-A/run/<ID>.gates.json,
and dispatch/DEBT-REVIEW-A/run/<ID>.record.json (same bytes as the review record).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from codist import review_checks, review_model, review_schema, review_store
from codist.drawing_arch_pin import arch_hash

ROOT = Path(__file__).resolve().parents[3]
PROMPT_DIR = ROOT / "dispatch" / "DEBT-REVIEW-A" / "prompts"
REPORT_DIR = ROOT / "dispatch" / "DEBT-REVIEW-A" / "reviews"
RUN_DIR = ROOT / "dispatch" / "DEBT-REVIEW-A" / "run"
REVIEWS_DIR = ROOT / "reviews"

ITEMS = {
    "DRW-0001": 28,
    "DRW-0002": 25,
    "DRW-0003": 16,
    "DRW-0004": 5,
    "DRW-0011": 1,
    "DRW-0012": 1,
}

PRD_ID = "PRD-0001"
PRD_REV = 32
ARCH_ID = "ARCH-0001"
ARCH_REV = 18

SEV_UP = {"p0": "P0", "p1": "P1", "p2": "P2", "p3": "P3"}
SEV_LOW = {value: key for key, value in SEV_UP.items()}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def machine_block(text: str, fence: str = "codist-drawing") -> dict:
    match = re.search(rf"```{fence}\s*\n(.*?)\n```", text, re.S)
    if match is None:
        raise SystemExit(f"no {fence} block")
    return json.loads(match.group(1))


def parse_result(report: str) -> dict:
    matches = re.findall(r"```codist-review-result\s*\n(.*?)\n```", report, re.S)
    if not matches:
        raise SystemExit("report has no ```codist-review-result block")
    data = json.loads(matches[-1])
    if not isinstance(data, dict):
        raise SystemExit("review-result block is not a JSON object")
    conclusion = data.get("conclusion")
    if conclusion not in review_schema.CONCLUSIONS:
        raise SystemExit(f"bad conclusion {conclusion!r}")
    counts = data.get("counts")
    if not isinstance(counts, dict):
        raise SystemExit("review-result counts missing")
    findings = data.get("findings")
    if not isinstance(findings, list):
        raise SystemExit("review-result findings missing")
    actual = {"p0": 0, "p1": 0, "p2": 0, "p3": 0}
    seen_ids = set()
    for item in findings:
        if not isinstance(item, dict):
            raise SystemExit("finding is not an object")
        for key in ("id", "severity", "path", "summary"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise SystemExit(f"finding missing {key}: {item}")
        sev = item["severity"].lower()
        if sev not in actual:
            raise SystemExit(f"bad severity {item['severity']!r}")
        if item["id"] in seen_ids:
            raise SystemExit(f"duplicate finding id {item['id']}")
        seen_ids.add(item["id"])
        actual[sev] += 1
    declared = {key: int(counts.get(key, 0)) for key in actual}
    if declared != actual:
        raise SystemExit(f"counts {declared} != findings {actual}")
    if (actual["p0"] or actual["p1"]) and conclusion != "fail":
        raise SystemExit(f"p0/p1 present but conclusion={conclusion}")
    if not (actual["p0"] or actual["p1"]) and (actual["p2"] or actual["p3"]) and conclusion != "pass-with-notes":
        raise SystemExit(f"only p2/p3 but conclusion={conclusion}")
    if not any(actual.values()) and conclusion != "pass":
        raise SystemExit(f"no findings but conclusion={conclusion}")
    return data


def arch_pin() -> dict:
    text = (ROOT / "arch/ARCH-0001.md").read_text(encoding="utf-8")
    block = machine_block(text, "codist-arch")
    revision = block.get("revision")
    digest = arch_hash(block)
    latest = review_store.latest_revision(ROOT, "arch", ARCH_ID)
    registered_hash = None
    if latest is not None:
        try:
            registered_hash = review_store.registered_content_hash(
                ROOT, "arch", ARCH_ID, revision
            )
        except review_store.StoreError:
            registered_hash = None
    if registered_hash is not None and registered_hash != digest:
        raise SystemExit(
            f"ARCH rev{revision} registered hash {registered_hash} != working {digest}"
        )
    return {
        "revision": revision,
        "hash": digest,
        "registered": registered_hash is not None,
        "latest": latest,
    }


def build(drawing_id: str, rev: int, exit_code: int) -> Path:
    drawing_path = ROOT / f"drawings/{drawing_id}.md"
    snapshot_path = ROOT / f"drawings/{drawing_id}.rev{rev}.json"
    report_path = REPORT_DIR / f"{drawing_id}.rev{rev}.r1.md"
    prompt_path = PROMPT_DIR / f"{drawing_id}.r1.md"
    prd_path = ROOT / "prd/PRD-0001.md"
    arch_path = ROOT / "arch/ARCH-0001.md"

    drawing_bytes = drawing_path.read_bytes()
    block = machine_block(drawing_bytes.decode("utf-8"))
    if block.get("revision") != rev:
        raise SystemExit(f"{drawing_id}: machine revision {block.get('revision')} != {rev}")
    report = report_path.read_text(encoding="utf-8")
    result = parse_result(report)

    axes = review_model.axes(ROOT, "drawing", f"drawings/{drawing_id}.md")
    scope = block["scope"]
    tasks = [item.get("task_id") for item in block.get("tasks", [])]

    # Upstream pins: current registered PRD rev32; ARCH rev18 if it is the
    # current working revision (the task says to use 18 once the file says 18).
    prd_hash = review_store.registered_content_hash(ROOT, "prd", PRD_ID, PRD_REV)
    arch = arch_pin()
    pins = [
        {"kind": "prd", "id": PRD_ID, "rev": PRD_REV, "hash": prd_hash},
        {"kind": "arch", "id": ARCH_ID, "rev": arch["revision"], "hash": arch["hash"]},
    ]

    materials = {
        f"drawings/{drawing_id}.md": sha256_bytes(drawing_bytes),
        f"drawings/{drawing_id}.rev{rev}.json": sha256_file(snapshot_path),
        "arch/ARCH-0001.md": sha256_file(arch_path),
        "prd/PRD-0001.md": sha256_file(prd_path),
        f"dispatch/DEBT-REVIEW-A/prompts/{drawing_id}.r1.md": sha256_file(prompt_path),
    }

    findings = []
    for item in result["findings"]:
        severity = SEV_UP[item["severity"].lower()]
        findings.append({
            "id": item["id"],
            "severity": severity,
            "summary": item["summary"],
            "path": item["path"],
            "code": "REVIEW-FINDING",
            "message": item["summary"],
            "owner": "supervisor",
            "due": "2026-12-31",
        })

    report_mtime = datetime.fromtimestamp(
        report_path.stat().st_mtime, tz=timezone(timedelta(hours=8))
    ).replace(microsecond=0)
    counts = result["counts"]
    conclusion = result["conclusion"]
    arch_note = (
        f"评审时 ARCH 为 rev{arch['revision']}"
        + ("" if arch["registered"] else "（尚未注册，按当前正文机器块）")
        + "。"
    )
    brief = (
        f"{drawing_id} rev{rev} 独立评审（codex gpt-6-astra，reasoning_effort=high，只读）。"
        f"结论 {conclusion}；p0={counts['p0']} p1={counts['p1']} "
        f"p2={counts['p2']} p3={counts['p3']}。{arch_note}"
        "该图只读，findings 登记不修。"
    )
    if len(brief) > review_schema.MAX_BRIEF_CHARS:
        raise SystemExit(f"brief too long: {len(brief)}")

    record = {
        "schema": "codist/review@2",
        "type": "drawing",
        "mode": axes["mode"],
        "stage": axes["stage"],
        "input": {
            "artifact": {
                "kind": "drawing",
                "id": drawing_id,
                "rev": rev,
                "label": block["title"],
                "sha256": sha256_bytes(drawing_bytes),
                "bytes_len": len(drawing_bytes),
                "path": f"drawings/{drawing_id}.md",
            },
            "pins": pins,
            "rubric": review_schema.RUBRIC,
            "materials": materials,
        },
        "coverage": {
            "anchors": [],
            "req_refs": list(scope["req_refs"]),
            "ac_refs": list(scope["ac_refs"]),
            "tasks": tasks,
        },
        "findings": findings,
        "exits": [{
            "cmd": (
                "codex exec --skip-git-repo-check -m gpt-6-astra "
                "-c model_reasoning_effort=high -s read-only -C F:/codist "
                f"-o dispatch/DEBT-REVIEW-A/reviews/{drawing_id}.rev{rev}.r1.md -"
            ),
            "exit": exit_code,
        }],
        "conclusion": conclusion,
        "reviewer": {
            "by": "codex-gpt-6-astra",
            "role": "独立评审",
            "independence_declared": True,
        },
        "at": report_mtime.isoformat(),
        "brief": brief,
    }

    problems, _ = review_schema.validate_report(record)
    if problems:
        raise SystemExit(
            "record does not validate:\n" + json.dumps(problems, ensure_ascii=False, indent=1)
        )

    out = REVIEWS_DIR / f"{drawing_id}.rev{rev}.review.json"
    text = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    out.write_text(text, encoding="utf-8", newline="\n")
    (RUN_DIR / f"{drawing_id}.record.json").write_text(text, encoding="utf-8", newline="\n")

    artifact = {
        "kind": "drawing",
        "id": drawing_id,
        "rev": rev,
        "path": f"drawings/{drawing_id}.md",
        "sha256": sha256_bytes(drawing_bytes),
        "bytes_len": len(drawing_bytes),
        "scope": record["coverage"],
        "label": block["title"],
    }
    gates = review_checks.gates(
        ROOT, report=record, artifact=artifact, owner="supervisor", due="2026-12-31"
    )
    gates_path = RUN_DIR / f"{drawing_id}.gates.json"
    gates_path.write_text(
        json.dumps(gates, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(json.dumps({
        "drawing": drawing_id,
        "rev": rev,
        "conclusion": conclusion,
        "counts": counts,
        "review": str(out.relative_to(ROOT)),
        "record_sha256": sha256_file(out),
        "artifact_sha256": record["input"]["artifact"]["sha256"],
        "actual_sha256": sha256_bytes(drawing_bytes),
        "registration": gates["registration"]["verdict"],
        "registration_findings": gates["registration"]["findings"],
        "arch": arch,
    }, ensure_ascii=False, indent=1))
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("drawing")
    parser.add_argument("--exit-code", type=int, required=True)
    args = parser.parse_args()
    drawing = args.drawing
    if drawing not in ITEMS:
        raise SystemExit(f"unknown drawing {drawing}")
    build(drawing, ITEMS[drawing], args.exit_code)


if __name__ == "__main__":
    main()
