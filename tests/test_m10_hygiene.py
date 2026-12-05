"""DRW-0057 / T04：发布卫生、PROGRESS 收口识别、仓根洁净、Q6 核对与评审债基线（AC-224 / C-40）。"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from typing import Any

from codist import plan, plan_render, review_debt, teaching
from codist.ledger_core import CapabilityError, LedgerError, PayloadSchemaError, envelope_hash
from codist.ledger_store import Ledger
from codist.plan_inputs import derive
from codist.plan_render import render, render_closed_milestone
from tests.support import EXPECTED_DEBT_OUTSTANDING, EXPECTED_DEBT_TOTAL, ROOT
from tests.registration_support import fixture_append

PRD_FIXTURE = {
    "schema": "codist/prd@2",
    "prd_id": "PRD-9901",
    "revision": 1,
    "title": "卫生夹具 PRD",
    "requirements": [
        {"req_id": "REQ-01", "statement": "里程碑一需求", "origin": "user", "acceptance": ["AC-01"]},
        {"req_id": "REQ-02", "statement": "里程碑二需求", "origin": "user", "acceptance": ["AC-02"]},
    ],
    "acceptance": [
        {"ac_id": "AC-01", "criterion": "甲", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
        {"ac_id": "AC-02", "criterion": "乙", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
    ],
}

DRW_M1 = {
    "schema": "codist/drawing@1",
    "drawing_id": "DRW-9901",
    "revision": 1,
    "title": "里程碑一图",
    "milestone": "M1",
    "entry": "T01",
    "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
    "tasks": [
        {
            "task_id": "T01",
            "title": "任务一",
            "kind": "build",
            "depends_on": [],
            "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "deliverables": [{"id": "D-01"}],
            "expected": [{"id": "X-01"}],
        },
        {
            "task_id": "T02",
            "title": "任务二",
            "kind": "build",
            "depends_on": ["T01"],
            "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "deliverables": [{"id": "D-02"}],
            "expected": [{"id": "X-02"}],
        },
    ],
}

DRW_M2 = {
    "schema": "codist/drawing@1",
    "drawing_id": "DRW-9902",
    "revision": 1,
    "title": "里程碑二图",
    "milestone": "M2",
    "entry": "T01",
    "scope": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]},
    "tasks": [
        {
            "task_id": "T01",
            "title": "二期任务",
            "kind": "build",
            "depends_on": [],
            "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]},
            "deliverables": [{"id": "D-01"}],
            "expected": [{"id": "X-01"}],
        },
    ],
}

MILESTONES_FIXTURE = {
    "schema": "codist/plan-milestones@2",
    "milestones": [
        {"id": "M1", "scope": "一期范围"},
        {"id": "M2", "scope": "二期范围"},
    ],
    "requirement_milestone": {"REQ-01": "M1", "REQ-02": "M2"},
    "requirement_short": {"REQ-01": "里程碑一需求", "REQ-02": "里程碑二需求"},
}

GAPS_FIXTURE = {"schema": "codist/plan-gaps@1", "underlying": [], "undecided": []}

VALIDATOR = {"role": "validator", "id": "codist.closure"}
SUPERVISOR = {"role": "supervisor", "id": "codist.supervisor"}
LEDGER_REL = Path("ledger", Ledger(ROOT).path.name).as_posix()

Q6_SPEC: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "511a7d14",
        "M9 收口：",
        ("docs/closure/M9.json", "docs/closure/replay-basis/M9.json", "docs/teaching/M9.json"),
    ),
    ("11ced7f9", "账本：", (LEDGER_REL,)),
    ("87e85b7c", "src+tests：", ("src/codist/closure.py", "tests/test_closure_replay_basis.py")),
    ("542d4bb3", "dispatch 证据：", ("dispatch/DRW-0045/T01/report.md",)),
)
FIRST_M10_DRAWING_COMMIT = "419b8a3c"
FIRST_M10_DRAWING_ID = "DRW-0048"
EXPECTED_Q6_LEDGER_MAX_SEQ = 1297
EXPECTED_FIRST_REG_SEQ = 1308


def _run_plan(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = plan.main(argv)
    return code, out.getvalue(), err.getvalue()


def _check_release_files(root: Path) -> list[str]:
    problems: list[str] = []
    license_path = root / "LICENSE"
    if not license_path.is_file() or not license_path.read_text(encoding="utf-8").strip():
        problems.append("missing LICENSE")
    changelog_path = root / "CHANGELOG"
    if not changelog_path.is_file():
        problems.append("missing CHANGELOG")
    else:
        changelog = changelog_path.read_text(encoding="utf-8")
        for token in ("0.1.0", "M9", "M10A"):
            if token not in changelog:
                problems.append(f"CHANGELOG missing {token}")
    readme_path = root / "README.md"
    if not readme_path.is_file():
        problems.append("missing README.md")
    else:
        readme = readme_path.read_text(encoding="utf-8")
        for token in ("pip install -e .", "3.12", "doctor --preflight"):
            if token not in readme:
                problems.append(f"README.md missing {token}")
    return problems


def _root_residue(root: Path) -> list[str]:
    return sorted(
        entry.name
        for entry in root.iterdir()
        if entry.name.startswith(".tmp-") or entry.name.endswith(".log")
    )


def _gitignore_rules(root: Path) -> set[str]:
    path = root / ".gitignore"
    if not path.is_file():
        return set()
    return {
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }


def _git(args: list[str], cwd: Path = ROOT) -> str:
    done = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=True,
    )
    return done.stdout


def _is_ancestor(earlier: str, later: str, cwd: Path = ROOT) -> bool:
    done = subprocess.run(
        ["git", "merge-base", "--is-ancestor", earlier, later],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    return done.returncode == 0


def _commit_record(sha: str) -> dict[str, Any]:
    meta = _git(["show", "-s", "--format=%H\t%aI\t%s", sha]).strip()
    full_sha, authored_at, subject = meta.split("\t", 2)
    files = tuple(
        line.strip()
        for line in _git(["show", "--pretty=", "--name-only", sha]).splitlines()
        if line.strip()
    )
    return {
        "sha": full_sha,
        "short": full_sha[:8],
        "at": authored_at,
        "subject": subject,
        "files": files,
    }


def _ledger_events_at_commit(sha: str) -> list[dict[str, Any]]:
    raw = _git(["show", f"{sha}:{LEDGER_REL}"])
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def _parse_aware(ts: str) -> datetime:
    moment = datetime.fromisoformat(ts)
    if moment.tzinfo is None:
        raise ValueError(f"timestamp must carry timezone offset: {ts!r}")
    return moment


def _verify_q6(
    batches: list[dict[str, Any]],
    first_reg_commit: dict[str, Any],
    first_reg_event: dict[str, Any],
    ledger_batch_max_seq: int,
    *,
    is_ancestor=_is_ancestor,
    forbidden_substitutes: set[str] | None = None,
) -> list[str]:
    errors: list[str] = []
    if len(batches) != len(Q6_SPEC):
        return [f"expected {len(Q6_SPEC)} Q6 batches, got {len(batches)}"]
    forbidden = set(forbidden_substitutes or set()) | {first_reg_commit["short"], first_reg_commit["sha"]}
    first_event_payload = first_reg_event.get("payload") or {}
    if first_event_payload.get("drawing_id") != FIRST_M10_DRAWING_ID or first_event_payload.get("revision") != 1:
        errors.append(
            f"first drawing registration must be {FIRST_M10_DRAWING_ID} rev1, got "
            f"{first_event_payload.get('drawing_id')} rev{first_event_payload.get('revision')}"
        )
    reg_seq = first_reg_event.get("seq")
    if ledger_batch_max_seq != EXPECTED_Q6_LEDGER_MAX_SEQ:
        errors.append(
            f"Q6 ledger max seq must be {EXPECTED_Q6_LEDGER_MAX_SEQ}, got {ledger_batch_max_seq}"
        )
    if reg_seq != EXPECTED_FIRST_REG_SEQ:
        errors.append(
            f"first drawing registration seq must be {EXPECTED_FIRST_REG_SEQ}, got {reg_seq}"
        )
    if type(reg_seq) is not int or ledger_batch_max_seq >= reg_seq:
        errors.append(f"Q6 ledger seq {ledger_batch_max_seq} must precede first registration seq {reg_seq}")
    reg_event_at = _parse_aware(first_reg_event["at"])
    reg_commit_at = _parse_aware(first_reg_commit["at"])

    for (expected_short, title_prefix, required_paths), batch in zip(Q6_SPEC, batches):
        short, full_sha = batch["short"], batch["sha"]
        if short in forbidden or full_sha in forbidden:
            errors.append(f"Q6 batch {short} cannot substitute M10 registration commit")
        if short != expected_short:
            errors.append(f"expected batch {expected_short}, got {short}")
        if not batch["subject"].startswith(title_prefix):
            errors.append(f"batch {short} title {batch['subject']!r} missing prefix {title_prefix!r}")
        file_set = set(batch["files"])
        missing = [path for path in required_paths if path not in file_set]
        if missing:
            errors.append(f"batch {short} missing required paths: {missing}")
        batch_at = _parse_aware(batch["at"])
        if batch_at >= reg_event_at or batch_at >= reg_commit_at:
            errors.append(f"batch {short} timestamp {batch['at']} does not precede first registration")
        if full_sha == first_reg_commit["sha"] or not is_ancestor(full_sha, first_reg_commit["sha"]):
            errors.append(f"batch {short} is not a strict ancestor of {first_reg_commit['short']}")

    for earlier, later in zip(batches, batches[1:]):
        if earlier["sha"] == later["sha"] or not is_ancestor(earlier["sha"], later["sha"]):
            errors.append(f"batch order violated: {earlier['short']} not strict ancestor of {later['short']}")
        if _parse_aware(earlier["at"]) > _parse_aware(later["at"]):
            errors.append(f"batch timestamp order violated: {earlier['short']} > {later['short']}")
    return errors


def _seed_progress_repo(root: Path) -> Ledger:
    for name in ("prd", "drawings", "docs"):
        (root / name).mkdir(parents=True, exist_ok=True)
    (root / "prd" / "PRD-9901.md").write_text(
        "# PRD\n\n```codist-prd\n" + json.dumps(PRD_FIXTURE, ensure_ascii=False) + "\n```\n",
        encoding="utf-8",
        newline="\n",
    )
    for drw in (DRW_M1, DRW_M2):
        (root / "drawings" / f"{drw['drawing_id']}.md").write_text(
            f"# {drw['title']}\n\n```codist-drawing\n{json.dumps(drw, ensure_ascii=False)}\n```\n",
            encoding="utf-8",
            newline="\n",
        )
    (root / "docs" / "plan.milestones.json").write_text(
        json.dumps(MILESTONES_FIXTURE, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    (root / "docs" / "plan.gaps.json").write_text(
        json.dumps(GAPS_FIXTURE, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    ledger = Ledger(root)
    fixture_append(ledger,
        "prd.registered",
        {"role": "validator", "id": "codist.prd"},
        {"kind": "prd", "id": "PRD-9901", "rev": 1},
        {
            "prd_id": "PRD-9901",
            "revision": 1,
            "prd_hash": "a" * 64,
            "digest": "b" * 64,
            "title": "卫生夹具 PRD",
            "req_count": 2,
            "ac_count": 2,
            "confirmed_by": "operator",
            "confirmed_at": "2026-11-29T08:00:00+08:00",
        },
        at="2026-11-29T08:00:01+08:00",
    )
    for idx, drw in enumerate((DRW_M1, DRW_M2), start=2):
        fixture_append(ledger,
            "drawing.validated",
            {"role": "validator", "id": "codist.drawing"},
            {"kind": "drawing", "id": drw["drawing_id"], "rev": 1},
            {
                "drawing_id": drw["drawing_id"],
                "revision": 1,
                "drawing_hash": f"{idx}" * 64,
                "json_hash": f"{idx + 2}" * 64,
                "prd": {"id": "PRD-9901", "rev": 1, "hash": "a" * 64},
                "task_ids": [t["task_id"] for t in drw["tasks"]],
            },
            at=f"2026-11-29T08:00:0{idx}+08:00",
        )
    return ledger


class Hygiene(unittest.TestCase):
    def test_release_files_present(self) -> None:
        self.assertEqual(_check_release_files(ROOT), [])
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", license_text)
        self.assertIn("Permission is hereby granted", license_text)

        changelog = (ROOT / "CHANGELOG").read_text(encoding="utf-8")
        for token in ("0.1.0", "M9", "M10A", "511a7d14", "11ced7f9", "87e85b7c", "542d4bb3", "docs/closure/M9.json"):
            self.assertIn(token, changelog)

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for token in (
            "pip install -e .",
            "doctor --preflight worker",
            "doctor --preflight supervisor",
            "docs/HANDOFF.md",
            "docs/HANDOFF_TWO_MACHINES.md",
            "AGENTS.md",
            "skills/codist-drawing/SKILL.md",
            "docs/TODO.md",
        ):
            self.assertIn(token, readme)

        teaching_path = ROOT / "docs" / "teaching" / "M10A.json"
        self.assertTrue(teaching_path.is_file(), "docs/teaching/M10A.json must exist")
        materials = json.loads(teaching_path.read_text(encoding="utf-8"))
        self.assertEqual(materials.get("schema"), teaching.SCHEMA)
        self.assertEqual(materials.get("milestone"), "M10A")
        self.assertTrue(materials.get("increments"))
        gaps = teaching.closure_gaps(ROOT, "M10A", now="2026-12-01T18:00:00-05:00")
        self.assertFalse(any(g["code"] == teaching.MATERIALS_MISSING for g in gaps), gaps)
        self.assertFalse(any("/increments" in g["detail"] for g in gaps), gaps)

        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp)
            problems = _check_release_files(bad)
            self.assertEqual(problems, ["missing LICENSE", "missing CHANGELOG", "missing README.md"])
            (bad / "LICENSE").write_text("MIT\n", encoding="utf-8")
            (bad / "CHANGELOG").write_text("# CHANGELOG\n", encoding="utf-8")
            (bad / "README.md").write_text("# demo\n", encoding="utf-8")
            self.assertIn("README.md missing doctor --preflight", _check_release_files(bad))
            self.assertIn("CHANGELOG missing M10A", _check_release_files(bad))

    def test_progress_recognizes_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = _seed_progress_repo(root)

            # 1. 无 milestone.closed：不得显示已收口。
            code, _, err = _run_plan(["--write", "--root", str(root)])
            self.assertEqual(code, 0, err)
            self.assertEqual(_run_plan(["--check", "--root", str(root)])[0], 0)
            initial = (root / "docs" / "PROGRESS.md").read_text(encoding="utf-8")
            self.assertIn("| M1 | 一期范围 | DRW-9901 rev1 | 1 / 2 | 1 / 2 | 当前实施 |", initial)
            self.assertNotIn("| 已收口 |", initial)

            # 2. 只有全部 task.accepted，没有 milestone.closed：仍不得显示已收口。
            for idx, task_id in enumerate(("T01", "T02"), start=1):
                ledger.append(
                    "task.accepted",
                    SUPERVISOR,
                    {"kind": "task", "id": task_id},
                    {"drawing_id": "DRW-9901", "task_id": task_id, "review_id": f"rev-{idx}"},
                    at=f"2026-11-29T08:01:0{idx}+08:00",
                )
            code, _, err = _run_plan(["--write", "--root", str(root)])
            self.assertEqual(code, 0, err)
            accepted_only = (root / "docs" / "PROGRESS.md").read_text(encoding="utf-8")
            self.assertIn("| M1 | 一期范围 | DRW-9901 rev1 | 1 / 2 | 1 / 2 | 已注册 |", accepted_only)
            self.assertIn("| M2 | 二期范围 | DRW-9902 rev1 | 1 / 2 | 1 / 2 | 当前实施 |", accepted_only)
            self.assertNotIn("| 已收口 |", accepted_only)

            # 3. 账本写入侧拒绝无效 milestone.closed（CapabilityError / PayloadSchemaError）。
            with self.assertRaises(CapabilityError) as cap_err:
                ledger.append(
                    "milestone.closed",
                    {"role": "worker", "id": "w1"},
                    {"kind": "milestone", "id": "M1"},
                    {"milestone_id": "M1", "evidence_digest": "a" * 64},
                    at="2026-11-29T08:02:00+08:00",
                )
            self.assertEqual(cap_err.exception.code, "E_CAPABILITY")
            with self.assertRaises(PayloadSchemaError) as bad_payload_err:
                ledger.append(
                    "milestone.closed",
                    VALIDATOR,
                    {"kind": "milestone", "id": "BAD"},
                    {"milestone_id": "BAD", "evidence_digest": "not-hex"},
                    at="2026-11-29T08:02:01+08:00",
                )
            self.assertEqual(bad_payload_err.exception.error_class, "payload_schema")
            self.assertEqual(bad_payload_err.exception.code, "E_SEGMENT_TAMPERED")

            # 4. 真实已验证 milestone.closed 写入后：M1 显示已收口，M2 保持当前实施。
            closed_event = ledger.append(
                "milestone.closed",
                VALIDATOR,
                {"kind": "milestone", "id": "M1"},
                {"milestone_id": "M1", "evidence_digest": "e" * 64},
                at="2026-11-29T08:03:00+08:00",
            )
            code, _, err = _run_plan(["--write", "--root", str(root)])
            self.assertEqual(code, 0, err)
            self.assertEqual(_run_plan(["--check", "--root", str(root)])[0], 0)
            after_close = (root / "docs" / "PROGRESS.md").read_text(encoding="utf-8")
            self.assertIn("| M1 | 一期范围 | DRW-9901 rev1 | 1 / 2 | 1 / 2 | 已收口 |", after_close)
            self.assertIn("| M2 | 二期范围 | DRW-9902 rev1 | 1 / 2 | 1 / 2 | 当前实施 |", after_close)
            self.assertEqual(render_closed_milestone({"id": "M1", "status": "已收口"}, closed_event), "已收口")

            # 5. 反例（W-04）：plan_render.render_closed_milestone 与 CLI 均以 E_FIELD_OUT_OF_RANGE 拒绝无效/伪造收口。
            with self.assertRaises(LedgerError) as forged_editorial:
                render_closed_milestone({"id": "M1", "status": "已收口"}, None)
            self.assertEqual(forged_editorial.exception.code, "E_FIELD_OUT_OF_RANGE")

            bad_actor = dict(closed_event, actor={"role": "worker", "id": "rogue"})
            with self.assertRaises(LedgerError) as bad_actor_err:
                render_closed_milestone({"id": "M1", "status": "已收口"}, bad_actor)
            self.assertEqual(bad_actor_err.exception.code, "E_FIELD_OUT_OF_RANGE")

            bad_hash = dict(closed_event, hash="0" * 64)
            with self.assertRaises(LedgerError) as bad_hash_err:
                render_closed_milestone({"id": "M1", "status": "已收口"}, bad_hash)
            self.assertEqual(bad_hash_err.exception.code, "E_FIELD_OUT_OF_RANGE")

            # 6. CLI 端到端反例：临时根注入篡改的 milestone.closed → 退出 2 且首行 E_FIELD_OUT_OF_RANGE。
            bad_root = Path(tmp) / "tampered"
            shutil.copytree(root, bad_root, ignore=shutil.ignore_patterns(".lock"))
            seg_path = Ledger(bad_root).path
            tampered_event = dict(closed_event, hash="0" * 64)
            raw_lines = seg_path.read_text(encoding="utf-8").splitlines()
            raw_lines[-1] = json.dumps(tampered_event, ensure_ascii=False)
            seg_path.write_text("\n".join(raw_lines) + "\n", encoding="utf-8", newline="\n")
            rc, _, stderr = _run_plan(["--stdout", "--root", str(bad_root)])
            self.assertEqual(rc, 2, stderr)
            self.assertTrue(stderr.splitlines()[0].startswith("E_FIELD_OUT_OF_RANGE:"), stderr)

            # 6b. CLI 反例：无 milestone.closed 仅在 plan.milestones.json 伪造 status="已收口" → 退出 2 且 E_FIELD_OUT_OF_RANGE。
            forged_root = Path(tmp) / "forged-editorial"
            shutil.copytree(root, forged_root, ignore=shutil.ignore_patterns(".lock"))
            ms_file = forged_root / "docs" / "plan.milestones.json"
            ms_data = json.loads(ms_file.read_text(encoding="utf-8"))
            ms_data["milestones"][1]["status"] = "已收口"
            ms_file.write_text(json.dumps(ms_data, ensure_ascii=False), encoding="utf-8", newline="\n")
            rc_f, _, err_f = _run_plan(["--stdout", "--root", str(forged_root)])
            self.assertEqual(rc_f, 2, err_f)
            self.assertTrue(err_f.splitlines()[0].startswith("E_FIELD_OUT_OF_RANGE:"), err_f)

            # 6c. 反例：前序事件缺 hash 或前序事件 hash 篡改（即使 milestone.closed 自身封套哈希自洽）→ 拒且报 E_FIELD_OUT_OF_RANGE。
            for label, mutate_prev in (
                ("missing_prev_hash", lambda ev: {k: v for k, v in ev.items() if k != "hash"}),
                ("tampered_prev_hash", lambda ev: dict(ev, hash="9" * 64)),
            ):
                with self.subTest(chain_defect=label):
                    broken_root = Path(tmp) / f"broken-{label}"
                    shutil.copytree(root, broken_root, ignore=shutil.ignore_patterns(".lock"))
                    bseg = Ledger(broken_root).path
                    blines = [json.loads(line) for line in bseg.read_text(encoding="utf-8").splitlines() if line.strip()]
                    blines[0] = mutate_prev(blines[0])
                    if label == "tampered_prev_hash":
                        # 同步把后续事件的 prev_hash/hash 重新自洽拼上，仅保留 seq=1 自身 hash 篡改。
                        prev_h = blines[0]["hash"]
                        for item in blines[1:]:
                            item["prev_hash"] = prev_h
                            item["hash"] = envelope_hash(item)
                            prev_h = item["hash"]
                    bseg.write_text(
                        "\n".join(json.dumps(item, ensure_ascii=False) for item in blines) + "\n",
                        encoding="utf-8",
                        newline="\n",
                    )
                    rc_b, _, err_b = _run_plan(["--stdout", "--root", str(broken_root)])
                    self.assertEqual(rc_b, 2, err_b)
                    self.assertTrue(err_b.splitlines()[0].startswith("E_FIELD_OUT_OF_RANGE:"), err_b)

            # 6d. 零 task.accepted 但有已验证 milestone.closed（模拟前账本历史里程碑）：M1 仍显示已收口、活动图推进至 M2。
            pre_ledger_root = Path(tmp) / "pre-ledger"
            pre_ledger = _seed_progress_repo(pre_ledger_root)
            pre_ledger.append(
                "milestone.closed",
                VALIDATOR,
                {"kind": "milestone", "id": "M1"},
                {"milestone_id": "M1", "evidence_digest": "f" * 64},
                at="2026-11-29T08:04:00+08:00",
            )
            rc_p, out_p, err_p = _run_plan(["--stdout", "--root", str(pre_ledger_root)])
            self.assertEqual(rc_p, 0, err_p)
            self.assertIn("| M1 | 一期范围 | DRW-9901 rev1 | 1 / 2 | 1 / 2 | 已收口 |", out_p)
            self.assertIn("| M2 | 二期范围 | DRW-9902 rev1 | 1 / 2 | 1 / 2 | 当前实施 |", out_p)

            # 7. 只有已验证的 milestone.closed 能使 render() 接受，未篡改的隔离状态可复算。
            self.assertEqual(render(derive(root)), after_close)

        real_progress = (ROOT / "docs" / "PROGRESS.md").read_text(encoding="utf-8")
        self.assertNotIn("```", real_progress)
        for closed_ms in ("M1", "M2", "M3", "M4", "M5", "M5B", "M5C", "M6", "M7", "M7B", "M8", "M9"):
            self.assertRegex(real_progress, rf"(?m)^\| {closed_ms} \|.*\| 已收口 \|$")
        self.assertRegex(real_progress, r"(?m)^\| M10A \|.*\| 当前实施 \|$")
        self.assertIs(plan_render.render_closed_milestone, render_closed_milestone)

    def test_root_clean(self) -> None:
        self.assertEqual(_root_residue(ROOT), [], f"正式仓根存在未清理的临时残留：{_root_residue(ROOT)}")
        rules = _gitignore_rules(ROOT)
        for required in ("run/", "*.log", ".tmp-*"):
            self.assertIn(required, rules, f".gitignore 缺少规则 {required}")
        self.assertTrue((ROOT / "run").is_dir(), "临时产物统一目录 run/ 应存在")
        for sample_path in ("run/probe.log", "run/tmp/.tmp-probe", ".tmp-probe", "probe.log"):
            check = subprocess.run(
                ["git", "check-ignore", "-v", "--no-index", sample_path],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                check=False,
            )
            self.assertEqual(check.returncode, 0, f"{sample_path} 应被 .gitignore 忽略：{check.stderr}")

        with tempfile.TemporaryDirectory() as tmp:
            fake_root = Path(tmp) / "repo"
            fake_root.mkdir()
            shutil.copy2(ROOT / ".gitignore", fake_root / ".gitignore")
            self.assertEqual(_root_residue(fake_root), [])

            # 构造残留：仓根出现 .tmp-* 与 *.log 必须变红。
            (fake_root / ".tmp-leak.txt").write_text("leak", encoding="utf-8")
            (fake_root / ".tmp-leak-dir").mkdir()
            (fake_root / "leak.log").write_text("log", encoding="utf-8")
            self.assertEqual(_root_residue(fake_root), [".tmp-leak-dir", ".tmp-leak.txt", "leak.log"])

            # 清理到被忽略的 run/ 下后变绿。
            run_dir = fake_root / "run"
            run_dir.mkdir()
            shutil.move(str(fake_root / ".tmp-leak.txt"), str(run_dir / ".tmp-leak.txt"))
            shutil.move(str(fake_root / ".tmp-leak-dir"), str(run_dir / ".tmp-leak-dir"))
            shutil.move(str(fake_root / "leak.log"), str(run_dir / "leak.log"))
            self.assertEqual(_root_residue(fake_root), [])
            self.assertIn("run/", _gitignore_rules(fake_root))

    def test_q6_four_commits_precede_first_drawing_registration(self) -> None:
        batches = [_commit_record(short) for short, _, _ in Q6_SPEC]
        first_commit = _commit_record(FIRST_M10_DRAWING_COMMIT)
        m10_prep_commit = _commit_record("f2600845")

        ledger_at_q6 = _ledger_events_at_commit("11ced7f9")
        ledger_at_first_reg = _ledger_events_at_commit(FIRST_M10_DRAWING_COMMIT)
        q6_max_seq = max(event["seq"] for event in ledger_at_q6)
        self.assertFalse(
            any(
                event.get("type") == "drawing.validated"
                and (event.get("payload") or {}).get("drawing_id") == FIRST_M10_DRAWING_ID
                for event in ledger_at_q6
            ),
            "Q6 账本批不应已包含 DRW-0048 注册事件",
        )
        first_reg_event = next(
            event
            for event in ledger_at_first_reg
            if event.get("type") == "drawing.validated"
            and (event.get("payload") or {}).get("drawing_id") == FIRST_M10_DRAWING_ID
            and (event.get("payload") or {}).get("revision") == 1
        )

        # 正例：真实四批提交标题、路径、顺序、带偏移时间与精确账本 seq（1297 < 1308）全部成立。
        self.assertEqual(q6_max_seq, EXPECTED_Q6_LEDGER_MAX_SEQ)
        self.assertEqual(first_reg_event["seq"], EXPECTED_FIRST_REG_SEQ)
        self.assertLess(q6_max_seq, first_reg_event["seq"])
        self.assertEqual(
            _verify_q6(
                batches,
                first_commit,
                first_reg_event,
                q6_max_seq,
                forbidden_substitutes={m10_prep_commit["short"], first_commit["short"]},
            ),
            [],
        )

        # 反例 0：合成序号（1296 < 1307）即使满足严格小于，偏离真实序号事实也必须拒。
        synthetic_reg = dict(first_reg_event, seq=1307)
        self.assertTrue(_verify_q6(batches, first_commit, synthetic_reg, 1296))

        # 反例 1：缺一批即拒。
        self.assertTrue(_verify_q6(batches[:-1], first_commit, first_reg_event, q6_max_seq))

        # 反例 2：用 M10 注册批次（419b8a3c 或 f2600845）代替任一批即拒。
        sub_reg = list(batches)
        sub_reg[3] = first_commit
        self.assertTrue(_verify_q6(sub_reg, first_commit, first_reg_event, q6_max_seq))
        sub_prep = list(batches)
        sub_prep[1] = m10_prep_commit
        self.assertTrue(
            _verify_q6(
                sub_prep,
                first_commit,
                first_reg_event,
                q6_max_seq,
                forbidden_substitutes={m10_prep_commit["short"]},
            )
        )

        # 反例 3：四批顺序颠倒即拒。
        swapped = [batches[0], batches[2], batches[1], batches[3]]
        self.assertTrue(_verify_q6(swapped, first_commit, first_reg_event, q6_max_seq))

        # 反例 4：缺少关键路径即拒。
        missing_path = [dict(b) for b in batches]
        missing_path[0]["files"] = tuple(f for f in missing_path[0]["files"] if f != "docs/closure/M9.json")
        self.assertTrue(_verify_q6(missing_path, first_commit, first_reg_event, q6_max_seq))

        # 反例 5：用更晚的 M10 图注册事件（DRW-0057）代替首图注册（DRW-0048 rev1）即拒。
        later_m10_event = {
            "seq": 1519,
            "type": "drawing.validated",
            "at": "2026-12-01T01:12:06.774Z",
            "payload": {"drawing_id": "DRW-0057", "revision": 1},
        }
        self.assertTrue(_verify_q6(batches, first_commit, later_m10_event, q6_max_seq))

        # 反例 6：账本 seq 不早于首图注册 seq 即拒。
        self.assertTrue(_verify_q6(batches, first_commit, first_reg_event, first_reg_event["seq"]))

    def test_review_debt_count_matches(self) -> None:
        actual_rows = review_debt.rows(ROOT)
        actual_total = len(actual_rows)
        self.assertEqual(
            actual_total,
            EXPECTED_DEBT_TOTAL,
            f"REVIEW-DEBT 总条数不匹配：actual={actual_total}, EXPECTED_DEBT_TOTAL={EXPECTED_DEBT_TOTAL}",
        )
        actual_outstanding = tuple(
            (row["artifact"]["id"], row["artifact"]["rev"], row["status"])
            for row in review_debt.outstanding(ROOT)
        )
        self.assertEqual(
            actual_outstanding,
            EXPECTED_DEBT_OUTSTANDING,
            f"REVIEW-DEBT 未清列表不匹配：actual_count={len(actual_outstanding)}, "
            f"EXPECTED_DEBT_OUTSTANDING_count={len(EXPECTED_DEBT_OUTSTANDING)}",
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
