"""AC-27 / AC-28（REQ-19）的 reviewer 通道测试：DRW-0019/T02。

四组判据（PRD rev31 的 case 方法名逐字保留）：

- ``Channel``：1–5 组闭集、探针失败不发起、全失败落 ``review.failed`` 不放行、
  实际组与提示词哈希入报告、探针先于发起；
- ``Backoff``：全失败写 15m / 1h / 3h 三段 ``retry_after``；未到点重复发起被拒；
- ``Reuse``：代码评审（M8）复用同一份配置与探针摘要，漂移即拒；
- ``Negatives``：CLI 首行码（W-03/W-04/W-05）、缺配置/坏 schema/BOM、不放行记录。

测试只读/只写临时目录（``tempfile``），不连网、不读墙钟；时钟全部由
``review-clock.json`` 或 ``--at`` 注入。
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist.code_registry import KNOWN_REJECT_CODES
from codist import agents_config, arch_schema, arch_snapshot, channel_adapter, channel_probe, review, review_channel, review_schema
from codist.ledger_store import Ledger
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.support import ROOT
from tests.test_worker_contract import _code_bundle_fixture

FIXTURES = ROOT / "tests" / "fixtures" / "review-channel"
ARTIFACT = "tests/fixtures/review-channel/drawing.md"
ARTIFACT_HASH = hashlib.sha256((ROOT / ARTIFACT).read_bytes()).hexdigest()
PRD_ARTIFACT = "tests/fixtures/prd-review/prd/PRD-9201.md"
PROMPT = ROOT / "src" / "codist" / "prompts" / "review.md"
FAILED_GLOB = "*" + review_channel.FAILED_SUFFIX
SEED_AT = "2026-11-14T10:00:00+08:00"


def _call(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = review.main(argv)
    return code, out.getvalue(), err.getvalue()


def _call_document(root, kind, candidate, *, at=SEED_AT):
    with contextlib.chdir(root):
        return _call(["run", "--type", kind, "--artifact", candidate.relative_to(root).as_posix(),
                      "--root", str(root), "--at", at, "--json"])


def _artifact_arg() -> str:
    """仓库相对 POSIX 路径；与 ``--artifact`` 的解析口径一致（CWD 为仓库根）。"""
    try:
        return (ROOT / ARTIFACT).relative_to(Path.cwd()).as_posix()
    except ValueError:  # pragma: no cover - 测试从仓库根跑
        return ARTIFACT


def _code_artifact_arg(root: Path) -> str:
    confirm_discipline(root)
    configure_readonly(root)
    source = root / ARTIFACT
    source.parent.mkdir(parents=True)
    shutil.copy2(ROOT / ARTIFACT, source)
    return _code_bundle_fixture(root, source, SEED_AT).relative_to(root).as_posix()


def _probe(root: Path, type_value: str = "drawing") -> dict:
    return review_channel.probe(
        known_codes=KNOWN_REJECT_CODES,
        root=str(root), type=type_value, artifact=ARTIFACT, artifact_hash=ARTIFACT_HASH,
    )


def _document_candidate(root: Path, kind: str) -> Path:
    if kind == "prd":
        candidate = root / "prd" / Path(PRD_ARTIFACT).name
        candidate.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / PRD_ARTIFACT, candidate)
        return candidate
    # Use registered upstream snapshots without copying their ledger into channel tests.
    source = ROOT / "tests/fixtures/audit/grant-channel"
    shutil.copytree(source / "prd", root / "prd")
    arch_path = Path("arch/ARCH-0001.rev1.md")
    (root / arch_path).parent.mkdir(exist_ok=True)
    shutil.copyfile(source / arch_path, root / arch_path)
    arch, findings = arch_schema.parse((root / arch_path).read_text(encoding="utf-8"))
    assert arch is not None and not findings, findings
    prd, digest = arch["prd"], arch_schema.content_digest(arch)
    _write_json(root / arch_snapshot.REGISTRY, {
        "schema": arch_snapshot.REGISTRY_SCHEMA,
        "archs": [{"arch_id": arch["arch_id"], "revision": arch["revision"], "arch_hash": digest, "prd": prd}],
    })
    candidate = root / "drawings/DRW-9902.md"
    candidate.parent.mkdir()
    scope = {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}
    block = {
        "schema": "codist/drawing@7", "drawing_id": "DRW-9902", "revision": 1,
        "title": "通道夹具", "milestone": "M1", "entry": "T01", "prd": prd, "scope": scope,
        "tasks": [{"task_id": "T01", "depends_on": [], "traces": {"prd": prd, **scope}}],
        "architecture": {"arch": {"arch_id": arch["arch_id"], "revision": arch["revision"], "hash": digest},
                         "entrypoints": [], "wiring": []},
    }
    candidate.write_text(f"# DRW-9902\n\n```codist-drawing\n{json.dumps(block, indent=2)}\n```\n", encoding="utf-8")
    return candidate


def _document_failures(root: Path) -> set[Path]:
    return set((root / "reviews/attempts").glob("*.fail.json"))


def _reuse(root: Path, type_value: str = "drawing") -> dict:
    return review_channel.reuse(
        known_codes=KNOWN_REJECT_CODES,
        root=str(root), type=type_value, artifact=ARTIFACT, artifact_hash=ARTIFACT_HASH,
    )


def _reports(root: Path) -> list[Path]:
    directory = root / review_channel.REPORT_DIR
    return sorted(directory.glob("RV-*.json")) if directory.is_dir() else []


def _failed_records(root: Path) -> list[Path]:
    directory = root / review_channel.REPORT_DIR
    return sorted(directory.glob(FAILED_GLOB)) if directory.is_dir() else []


def _failure(root: Path) -> dict:
    records = _failed_records(root)
    assert len(records) == 1, records
    return json.loads(records[0].read_text(encoding="utf-8"))


def _write_json(path: Path, data: object) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )


def _agent_group(model: str, priority: int = 1) -> dict:
    return {"channel": "fake", "provider": "offline", "model": model, "effort": "high",
            "priority": priority, "timeout_s": 10, "read_only": True}


def _report_channel(report: Path) -> dict:
    return json.loads(report.read_bytes())["rubric"]["run_channel"]


def _set_clock(root: Path, at: str) -> None:
    _write_json(root / review_channel.CLOCK_NAME, {"schema": review_channel.CLOCK_SCHEMA, "at": at})


def _reset_ledger(root: Path) -> None:
    """夹具账本回到“只有种子”的状态：backoff 的已派发判定不读上一轮证据。"""
    directory = root / "ledger"
    if directory.exists():
        shutil.rmtree(directory)
    Ledger(root).append(
        "note.recorded",
        {"role": "worker", "id": "codist.note"},
        {"kind": "note", "id": "test-seed"},
        {
            "note_id": "test-seed", "kind": "review",
            "affects_current": False, "text": "测试夹具的账本种子",
        },
        at=SEED_AT,
    )


class _TempFixture(unittest.TestCase):
    def assert_fake_document_refused(self, result, failure, root, candidate, kind, *, at=SEED_AT):
        code, output, error = result
        self.assertEqual(code, 2, (output, error))
        self.assertIn("E_FIELD_MISSING: /shards/1:", error)
        findings = json.loads(output)
        self.assertEqual((findings[0]["code"], findings[0]["path"]), ("E_FIELD_MISSING", "/shards/1"))
        self.assertIn("readonly_policy_unverified", findings[0]["message"])
        record = json.loads(failure.read_bytes())
        self.assertEqual((record["type"], record["verdict"], record["at"]), (kind, "fail", at))
        self.assertEqual(record["artifact"]["path"], candidate.relative_to(root).as_posix())
        self.assertEqual(record["artifact"]["sha256"], hashlib.sha256(candidate.read_bytes()).hexdigest())
        self.assertIsNone(record["attempt"])
        self.assertIs(record["reviewer"]["independence_declared"], False)
        self.assertEqual(record["findings"], findings)

    def isolated_agents(self, root: Path, groups: dict | list) -> Path:
        self.enterContext(mock.patch.dict(os.environ, {"CODIST_HOME": str(root / "isolated-home")}))
        config = agents_config.project_path(root)
        config.parent.mkdir(exist_ok=True)
        _write_json(config, {"review": groups})
        return config

    def copy_fixture(self, name: str) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / name
        shutil.copytree(FIXTURES / name, root)
        return root


class Channel(_TempFixture):
    def test_grouped_agents_probe_is_type_specific_and_bound(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.isolated_agents(root, {
            "code": [_agent_group("code-only")],
            "prd": [_agent_group("never-tried", 3), _agent_group("prd-second", 2), _agent_group("prd-first")],
        })
        self.assertFalse(review_channel.legacy_config_present(root))
        resolved = agents_config.resolve(root, include_legacy=False)

        def transport(channel, *, timeout_s):
            return {"ok": channel["model"] != "prd-first", "latency_ms": 1}

        for role, models in (("prd", ["prd-first", "prd-second"]), ("code", ["code-only"])):
            with self.subTest(role=role), mock.patch.object(review_channel, "TRANSPORT", side_effect=transport) as fake:
                result = _probe(root, role)
                self.assertTrue(result["ok"], result)
                receipt = result["payload"]
                self.assertEqual([call.args[0]["model"] for call in fake.call_args_list], models)
                self.assertEqual([attempt["ok"] for attempt in receipt["attempts"]], [False] * (len(models) - 1) + [True])
                plan = [
                    {"name": f"group-{index}", "kind": group["channel"],
                     **{field: group[field] for field in ("provider", "model", "effort", "priority", "timeout_s")}}
                    for index, group in enumerate(resolved.review[role], start=1)
                ]
                selected = plan[len(models) - 1]
                self.assertEqual(receipt["config_sha256"], resolved.config_digest)
                self.assertEqual(receipt["probe_sha256"], review_channel.plan_digest({"channels": plan}))
                self.assertEqual(receipt["actual_group"], selected | {"group_id": channel_probe.group_id({
                    "channel": selected["kind"], "vendor": selected["provider"],
                    "model": models[-1], "effort": selected["effort"],
                })})

    def test_legacy_file_controls_all_review_types_without_fallback(self) -> None:
        root = self.copy_fixture("reuse-config")
        agents = self.isolated_agents(root, {role: [_agent_group(f"agents-{role}")] for role in review_schema.TYPES})
        legacy = root / review_channel.CONFIG_NAME
        reuse = root / review_channel.REUSE_NAME
        before = {path: path.read_bytes() for path in (legacy, reuse, agents)}
        legacy_plan = json.loads(before[legacy])
        with mock.patch.object(review_channel, "TRANSPORT", return_value={"ok": True}) as transport:
            for role in review_schema.TYPES:
                with self.subTest(layout="legacy", role=role):
                    result = _probe(root, role)
                    self.assertTrue(result["ok"], result)
                    self.assertEqual(result["payload"]["actual_group"]["model"], "fake-1")
                    self.assertEqual(result["payload"]["config_sha256"], hashlib.sha256(before[legacy]).hexdigest())
                    self.assertEqual(result["payload"]["probe_sha256"], review_channel.plan_digest(legacy_plan))
            self.assertEqual({path: path.read_bytes() for path in before}, before)
            transport.reset_mock()
            legacy.write_bytes(b"not JSON")
            for role in review_schema.TYPES:
                with self.subTest(layout="invalid legacy", role=role):
                    rejected = _probe(root, role)
                    self.assertEqual((rejected["ok"], rejected["code"]), (False, "E_TYPE_MISMATCH"))
            transport.assert_not_called()
            legacy.unlink()
            resolved = agents_config.resolve(root, include_legacy=False)
            for role in review_schema.TYPES:
                with self.subTest(layout="agents", role=role):
                    result = _probe(root, role)
                    self.assertTrue(result["ok"], result)
                    self.assertEqual(result["payload"]["actual_group"]["model"], f"agents-{role}")
                    self.assertEqual(result["payload"]["config_sha256"], resolved.config_digest)
            self.assertEqual(transport.call_count, len(review_schema.TYPES))

    def test_c1_group_bounds(self) -> None:
        """AC-27/c1：0 组与 6 组在探针之前被拒（``E_FIELD_OUT_OF_RANGE``）。"""
        self.assertEqual((review_channel.MIN_GROUPS, review_channel.MAX_GROUPS), (1, 5))
        for name, count in (("zero-groups", 0), ("six-groups", 6)):
            with self.subTest(groups=count):
                root = FIXTURES / name
                result = _probe(root)
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["code"], "E_FIELD_OUT_OF_RANGE")
                self.assertIn(f"{count} 组", result["message"])
                # 条数越界在探针之前：没有写任何 review.failed 记录。
                self.assertEqual(_failed_records(root), [])
                self.assertEqual(_reports(root), [])

    def test_c2_probe_failed_no_request(self) -> None:
        """AC-27/c2：探针失败不发起评审（不写报告），但仍逐组探完。"""
        root = self.copy_fixture("all-failed")
        result = _probe(root)
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["code"], "E_FIELD_MISSING")
        self.assertIn("no_channel", result["message"])
        self.assertEqual([item["name"] for item in result["payload"]["attempts"]], ["c1", "c2"])
        self.assertTrue(all(item["ok"] is False for item in result["payload"]["attempts"]))
        self.assertFalse(result["payload"]["released"])
        self.assertEqual(len(_failed_records(root)), 1)
        self.assertEqual(_reports(root), [])

        fresh = self.copy_fixture("all-failed")
        code, _out, err = _call([
            "run", "--type", "drawing", "--artifact", _artifact_arg(),
            "--root", str(fresh),
        ])
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_FIELD_MISSING: "), err)
        self.assertEqual(_reports(fresh), [])
        # 探针失败没有发起 review.requested：账本里只有夹具种子。
        self.assertEqual(
            [event["type"] for event in Ledger(fresh).verified_events()],
            ["note.recorded"],
        )

    def test_c3_all_failed_not_released(self) -> None:
        """AC-27/c3：全失败落 ``review.failed`` 且不放行；记录形状取自 M6 §4.3。"""
        root = self.copy_fixture("all-failed")
        result = _probe(root)
        self.assertFalse(result["ok"], result)
        record = _failure(root)
        self.assertEqual(record["schema"], "codist/review.failed@1")
        self.assertEqual(record["type"], "review.failed")
        self.assertEqual(record["reason"], "no_channel")
        self.assertEqual(record["attempt"], 1)
        self.assertEqual(record["at"], SEED_AT)
        self.assertIs(record["released"], False)
        self.assertEqual(record["retry_after"], [900, 3600, 10800])
        self.assertEqual(len(record["attempts"]), 2)
        self.assertEqual(_reports(root), [])
        # 未到点再跑一次：拒绝且不追加第二条记录（幂等键 = 配置+制品+revision）。
        again = _probe(root)
        self.assertFalse(again["ok"], again)
        self.assertEqual(again["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertIn("退避未到点", again["message"])
        self.assertEqual(_failure(root)["attempt"], 1)
        self.assertEqual(len(_failed_records(root)), 1)

    def test_c4_actual_group_recorded(self) -> None:
        """AC-27/c4：报告记录实际使用的组与提示词哈希；首个成功即用。"""
        root = self.copy_fixture("all-failed")
        config = json.loads((root / review_channel.CONFIG_NAME).read_text(encoding="utf-8"))
        config["channels"][1]["probe"]["ok"] = True
        _write_json(root / review_channel.CONFIG_NAME, config)
        self.isolated_agents(root, {"drawing": [_agent_group("fake-1"), _agent_group("fake-2", 2)]})

        result = _probe(root)
        self.assertTrue(result["ok"], result)
        payload = result["payload"]
        self.assertEqual(payload["actual_group"]["name"], "c2")
        self.assertEqual(payload["actual_group_index"], 1)
        self.assertEqual([item["name"] for item in payload["attempts"]], ["c1", "c2"])
        self.assertEqual(payload["prompt_sha256"], hashlib.sha256(PROMPT.read_bytes()).hexdigest())

        before_reports = set(_reports(root))
        candidate = _document_candidate(root, "drawing")
        refusal = _call_document(root, "drawing", candidate)
        self.assertEqual(set(_reports(root)), before_reports)
        failed, = _document_failures(root)
        self.assert_fake_document_refused(refusal, failed, root, candidate, "drawing")
        channel = _report_channel(failed)
        self.assertEqual(channel["probe"]["actual_group"]["name"], "c2")
        self.assertEqual(
            channel["probe"]["prompt_sha256"],
            hashlib.sha256(PROMPT.read_bytes()).hexdigest(),
        )
        for field in ("config_sha256", "probe_sha256"):
            self.assertEqual(channel["probe"][field], payload[field])

    def test_c4_probe_before_request(self) -> None:
        """AC-28/c4：探针成功之前不发起评审（失败时没有报告、没有 review.requested）。"""
        root = self.copy_fixture("all-failed")
        code, _out, err = _call([
            "run", "--type", "drawing", "--artifact", _artifact_arg(),
            "--root", str(root),
        ])
        self.assertEqual(code, 2, err)
        self.assertEqual(_reports(root), [])
        self.assertEqual(
            [event["type"] for event in Ledger(root).verified_events()],
            ["note.recorded"],
        )

        # 首个成功即用：c1 成功时不再探 c2（attempts 只到 c1）。
        first = _probe(FIXTURES / "ok")
        self.assertTrue(first["ok"], first)
        self.assertEqual(first["payload"]["actual_group"]["name"], "c1")
        self.assertEqual(len(first["payload"]["attempts"]), 1)

        ok_root = self.copy_fixture("ok")
        self.isolated_agents(ok_root, {"drawing": [_agent_group("fake-1"), _agent_group("fake-2", 2)]})
        before_reports = set(_reports(ok_root))
        candidate = _document_candidate(ok_root, "drawing")
        refusal = _call_document(ok_root, "drawing", candidate)
        self.assertEqual(set(_reports(ok_root)), before_reports)
        failed, = _document_failures(ok_root)
        self.assert_fake_document_refused(refusal, failed, ok_root, candidate, "drawing")
        self.assertEqual(_report_channel(failed)["probe"]["actual_group"]["name"], "c1")
        self.assertEqual(
            [event["type"] for event in Ledger(ok_root).verified_events()],
            ["note.recorded"],
        )


class Backoff(_TempFixture):
    def _retry_record(self, root: Path) -> Path:
        records = _failed_records(root)
        self.assertEqual(len(records), 1, records)
        return records[0]

    def test_c1_retry_after_schedule(self) -> None:
        """AC-28/c1：全失败写 15m / 1h / 3h；三段都真按 attempt 推进。"""
        self.assertEqual(review_channel.RETRY_AFTER, (900, 3600, 10800))
        root = self.copy_fixture("retry-due")
        _reset_ledger(root)
        record_path = self._retry_record(root)
        original = record_path.read_bytes()
        expected_id = review_channel.review_id(ARTIFACT, ARTIFACT_HASH)
        initial_dispatch = review_channel.dispatch_review_id(
            json.loads(original.decode("utf-8"))
        )

        # attempt 1 → 15m；attempt 2 → 1h；attempt 3 → 3h；attempt 4 → 用尽。
        for attempt, due_at, before_at in (
            (1, "2026-11-14T10:15:00+08:00", "2026-11-14T10:14:59+08:00"),
            (2, "2026-11-14T11:00:00+08:00", "2026-11-14T10:59:59+08:00"),
            (3, "2026-11-14T13:00:00+08:00", "2026-11-14T12:59:59+08:00"),
        ):
            with self.subTest(attempt=attempt):
                record = json.loads(original.decode("utf-8"))
                record["attempt"] = attempt
                _write_json(record_path, record)
                dispatch_id = review_channel.dispatch_review_id(record)
                on_time = review_channel.backoff(root=str(root), at=due_at, known_codes=KNOWN_REJECT_CODES)
                self.assertTrue(on_time["ok"], on_time)
                self.assertEqual(on_time["payload"]["due"], [dispatch_id])
                self.assertEqual(on_time["payload"]["retry_after"], [900, 3600, 10800])
                before = review_channel.backoff(root=str(root), at=before_at, known_codes=KNOWN_REJECT_CODES)
                self.assertTrue(before["ok"], before)
                self.assertEqual(before["payload"]["due"], [])
                self.assertEqual(before["payload"]["waiting"][0]["next_due_at"], due_at)

        record = json.loads(original.decode("utf-8"))
        record["attempt"] = 4
        _write_json(record_path, record)
        exhausted = review_channel.backoff(
            known_codes=KNOWN_REJECT_CODES,
            root=str(root), at="2026-11-14T18:00:00+08:00",
        )
        self.assertTrue(exhausted["ok"], exhausted)
        self.assertEqual(exhausted["payload"]["due"], [])
        self.assertEqual(len(exhausted["payload"]["exhausted"]), 1)

        _write_json(record_path, json.loads(original.decode("utf-8")))
        due = review_channel.backoff(root=str(root), at="2026-11-14T11:00:00+08:00", known_codes=KNOWN_REJECT_CODES)
        self.assertTrue(due["ok"], due)
        self.assertEqual(due["payload"]["due"], [initial_dispatch])
        # 重试前/后记录字节不变：backoff 只读，不写第二条 retry_after。
        self.assertEqual(record_path.read_bytes(), original)
        before_tick = [
            event for event in Ledger(root).verified_events()
            if event["type"] == "review.requested"
        ]
        code, _out, err = _call([
            "tick", "--root", str(root), "--at", "2026-11-14T11:00:00+08:00",
        ])
        self.assertEqual(code, 0, err)
        landed = [
            event for event in Ledger(root).verified_events()
            if event["type"] == "review.requested"
        ]
        self.assertEqual(len(landed), len(before_tick) + 1, landed)
        self.assertEqual(landed[-1]["payload"]["review_id"], initial_dispatch)
        self.assertEqual(_reports(root), [])
        # 同一轮第二次 tick：已派发的记录不再重复发起（C-08 的“不额外发起”）。
        second = review_channel.backoff(root=str(root), at="2026-11-14T11:00:00+08:00", known_codes=KNOWN_REJECT_CODES)
        self.assertTrue(second["ok"], second)
        self.assertEqual(second["payload"]["due"], [])
        self.assertEqual(
            [item["review_id"] for item in second["payload"]["dispatched"]],
            [initial_dispatch],
        )
        code, out, err = _call([
            "tick", "--root", str(root), "--at", "2026-11-14T11:00:00+08:00",
        ])
        self.assertEqual(code, 0, err)
        self.assertIn("due=0", out)
        self.assertEqual(
            len([
                event for event in Ledger(root).verified_events()
                if event["type"] == "review.requested"
            ]),
            len(before_tick) + 1,
        )

    def test_c1_next_attempt_not_swallowed_by_previous_tick(self) -> None:
        """派发→同一时点失败→下一段到期：旧请求不得吞掉 attempt 2。"""
        root = self.copy_fixture("retry-due")
        _reset_ledger(root)
        record_path = self._retry_record(root)
        first_record = json.loads(record_path.read_text(encoding="utf-8"))
        first_dispatch = review_channel.dispatch_review_id(first_record)
        code, _out, err = _call([
            "tick", "--root", str(root), "--at", "2026-11-14T10:15:00+08:00",
        ])
        self.assertEqual(code, 0, err)
        requested = [
            event for event in Ledger(root).verified_events()
            if event["type"] == "review.requested"
        ]
        self.assertEqual(requested[-1]["payload"]["review_id"], first_dispatch)

        # 重试仍在同一注入时点失败：attempt 2 的记录 at=10:15，下一段 1h。
        record = first_record
        record["attempt"] = 2
        record["at"] = "2026-11-14T10:15:00+08:00"
        _write_json(record_path, record)
        second_dispatch = review_channel.dispatch_review_id(record)
        due = review_channel.backoff(root=str(root), at="2026-11-14T11:15:00+08:00", known_codes=KNOWN_REJECT_CODES)
        self.assertTrue(due["ok"], due)
        self.assertEqual(due["payload"]["due"], [second_dispatch])
        self.assertNotEqual(due["payload"]["due"][0], first_dispatch)

    def test_c1_config_change_gets_new_dispatch_id(self) -> None:
        """旧配置的 .a1 已派发，不能吞掉新配置失败链的 .a1。"""
        root = self.copy_fixture("all-failed")
        first = _probe(root)
        self.assertFalse(first["ok"], first)
        first_record = json.loads(
            _failed_records(root)[0].read_text(encoding="utf-8")
        )
        first_dispatch = review_channel.dispatch_review_id(first_record)
        _call(["tick", "--root", str(root), "--at", "2026-11-14T10:15:00+08:00"])
        self.assertTrue(any(
            event["type"] == "review.requested"
            and event["payload"]["review_id"] == first_dispatch
            for event in Ledger(root).verified_events()
        ))

        # 修配置（仍是合法配置）后全失败：新的失败链从 attempt 1 开始。
        config = json.loads((root / review_channel.CONFIG_NAME).read_text(encoding="utf-8"))
        config["channels"][0]["model"] = "fake-1-fixed"
        _write_json(root / review_channel.CONFIG_NAME, config)
        # 同一个注入时点：A、B 两条失败链的 at 相同，latest 不能按文件顺序丢掉 B。
        _set_clock(root, "2026-11-14T10:00:00+08:00")
        second = _probe(root)
        self.assertFalse(second["ok"], second)
        second_records = [
            json.loads(path.read_text(encoding="utf-8"))
            for path in _failed_records(root)
        ]
        second_record = next(
            item for item in second_records
            if item["config_sha256"] != first_record["config_sha256"]
        )
        second_dispatch = review_channel.dispatch_review_id(second_record)
        self.assertNotEqual(second_dispatch, first_dispatch)
        due = review_channel.backoff(root=str(root), at="2026-11-14T10:15:00+08:00", known_codes=KNOWN_REJECT_CODES)
        self.assertTrue(due["ok"], due)
        self.assertIn(second_dispatch, due["payload"]["due"])

    def test_c2_retry_before_due_rejected(self) -> None:
        """AC-28/c2：未到点的重复发起被拒；tick 不发起、probe 不跑。"""
        root = self.copy_fixture("retry-due")
        _reset_ledger(root)
        _set_clock(root, "2026-11-14T10:05:00+08:00")
        record_path = self._retry_record(root)
        before = record_path.read_bytes()
        before_tick = [
            event for event in Ledger(root).verified_events()
            if event["type"] == "review.requested"
        ]

        result = review_channel.backoff(root=str(root), known_codes=KNOWN_REJECT_CODES)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["payload"]["due"], [])
        self.assertEqual(
            result["payload"]["waiting"][0]["next_due_at"], "2026-11-14T10:15:00+08:00",
        )
        self.assertEqual(result["payload"]["retry_after"], [900, 3600, 10800])

        refused = _probe(root)
        self.assertFalse(refused["ok"], refused)
        self.assertEqual(refused["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertIn("退避未到点", refused["message"])

        code, out, _err = _call(["tick", "--root", str(root)])
        self.assertEqual(code, 0)
        self.assertIn("due=0", out)
        self.assertIn("landed=0", out)
        after_tick = [
            event for event in Ledger(root).verified_events()
            if event["type"] == "review.requested"
        ]
        self.assertEqual(len(after_tick), len(before_tick))
        self.assertEqual(record_path.read_bytes(), before)
        self.assertEqual(_reports(root), [])


class Reuse(_TempFixture):
    def test_prd_run_ignores_missing_and_drifted_reuse(self) -> None:
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                root = self.copy_fixture("reuse-config")
                config = root / review_channel.CONFIG_NAME
                if not legacy:
                    config.unlink()
                self.isolated_agents(root, {"prd": [_agent_group("fake-1" if legacy else "agents-prd")]})
                reuse = root / review_channel.REUSE_NAME
                candidate = _document_candidate(root, "prd")
                declaration = json.loads(reuse.read_bytes())
                declaration["declarations"]["prd"] = {"config_sha256": "0" * 64, "probe_sha256": "1" * 64}
                for drift in (False, True):
                    with self.subTest(drift=drift):
                        if drift:
                            _write_json(reuse, declaration)
                        else:
                            reuse.unlink()
                        with mock.patch.object(review_channel, "_read_json", wraps=review_channel._read_json) as read:
                            neutral = _reuse(root, "prd")
                        read.assert_not_called()
                        self.assertTrue(neutral["ok"], neutral)
                        self.assertEqual(neutral["payload"], {"type": "prd"})
                        before = set(_reports(root))
                        previous_failures = _document_failures(root)
                        artifact = (ROOT / PRD_ARTIFACT).read_bytes()
                        at = "2026-11-14T10:01:00+08:00" if drift else SEED_AT
                        with mock.patch.object(review_channel, "TRANSPORT", return_value={"ok": True}) as transport:
                            refusal = _call_document(root, "prd", candidate, at=at)
                        transport.assert_called_once()
                        self.assertEqual(set(_reports(root)), before)
                        self.assertEqual(candidate.read_bytes(), artifact)
                        self.assertEqual((ROOT / PRD_ARTIFACT).read_bytes(), artifact)
                        failed, = _document_failures(root) - previous_failures
                        self.assert_fake_document_refused(refusal, failed, root, candidate, "prd", at=at)
                        self.assertEqual(_report_channel(failed)["probe"]["actual_group"]["model"],
                                         "fake-1" if legacy else "agents-prd")

    def test_c3_code_review_reuses_config(self) -> None:
        """AC-28/c3：代码评审复用制品评审的同一份配置与探针摘要；漂移即拒。"""
        root = FIXTURES / "reuse-config"
        code = _reuse(root, "code")
        drawing = _probe(root, "drawing")
        self.assertTrue(code["ok"], code)
        self.assertTrue(drawing["ok"], drawing)
        for key in ("config_sha256", "probe_sha256", "prompt_sha256"):
            self.assertEqual(code["payload"][key], drawing["payload"][key])
        self.assertEqual(
            code["payload"]["config_sha256"],
            hashlib.sha256((root / review_channel.CONFIG_NAME).read_bytes()).hexdigest(),
        )
        declaration = json.loads(
            (root / review_channel.REUSE_NAME).read_text(encoding="utf-8")
        )["declarations"]["code"]
        self.assertEqual(code["payload"]["declaration"], declaration)
        self.assertIs(code["payload"]["dedicated_config"], False)
        self.assertIs(code["payload"]["shared"], True)

        temporary = self.copy_fixture("reuse-config")
        reuse = temporary / review_channel.REUSE_NAME
        reuse_data = json.loads(reuse.read_bytes())
        reuse_data["declarations"]["prd"] = {"config_sha256": "0" * 64, "probe_sha256": "1" * 64}
        _write_json(reuse, reuse_data)
        with mock.patch.dict(os.environ, {"CODIST_HOME": str(temporary / "isolated-home")}):
            resolved = agents_config.resolve(temporary)
        self.assertEqual(resolved.review["prd"], resolved.review["code"])
        self.assertEqual(resolved.review["prd"][0]["model"], "fake-1")

        drift = _reuse(FIXTURES / "reuse-drift", "code")
        self.assertFalse(drift["ok"], drift)
        self.assertEqual(drift["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertIn("漂移", drift["message"])

        # 配置改了（仍是合法配置），复用声明没改：代码评审必须拒；制品评审仍可用。
        temporary = self.copy_fixture("reuse-config")
        config = json.loads((temporary / review_channel.CONFIG_NAME).read_text(encoding="utf-8"))
        config["channels"][1]["model"] = "fake-2-changed"
        _write_json(temporary / review_channel.CONFIG_NAME, config)
        self.assertFalse(_reuse(temporary, "code")["ok"])
        self.assertTrue(_reuse(temporary, "drawing")["ok"])

        # 没有复用声明：代码评审不许“另写一份配置”，直接拒。
        temporary = self.copy_fixture("reuse-config")
        (temporary / review_channel.REUSE_NAME).unlink()
        missing = _reuse(temporary, "code")
        self.assertFalse(missing["ok"], missing)
        self.assertEqual(missing["code"], "E_FIELD_MISSING")

        # W-04 的字段类型面：代码复用仍严格检查旧配置。
        typed = _reuse(FIXTURES / "config-type", "code")
        self.assertFalse(typed["ok"], typed)
        self.assertEqual(typed["code"], "E_TYPE_MISMATCH")

    def test_c3_code_review_via_unified_entry(self) -> None:
        """AC-28/c3（F2）：经统一入口 `review run --type code` 复用同一配置与探针。

        只比较直接调用 ``reuse()`` 的摘要不算接缝证明：这里真实走 ``review.main``
        的 ``run``，分别跑 code 与 drawing 两轮，再逐项比较两份报告里的
        ``channel.probe`` / ``channel.reuse`` 摘要。报告写在临时夹具副本里。
        """
        root = self.copy_fixture("reuse-config")
        reports: dict[str, tuple[Path, dict]] = {}
        adapter = FakeAdapter(baseline_answer())
        for type_value in ("code", "drawing"):
            before = set(_reports(root))
            if type_value == "drawing":
                candidate = _document_candidate(root, "drawing")
                config = agents_config.project_path(root)
                code_groups = json.loads(config.read_bytes())["review"]
                _write_json(config, {"review": {"code": code_groups, "drawing": code_groups}})
                with mock.patch.object(channel_adapter, "_default", adapter):
                    refusal = _call_document(root, "drawing", candidate)
                self.assertEqual(set(_reports(root)), before)
                failed, = _document_failures(root)
                self.assert_fake_document_refused(refusal, failed, root, candidate, "drawing")
                reports[type_value] = (failed, _report_channel(failed))
                continue
            with mock.patch.object(channel_adapter, "_default", adapter):
                code, _out, err = _call([
                    "run", "--type", type_value, "--artifact",
                    _code_artifact_arg(root),
                    "--root", str(root),
                ])
            self.assertEqual(code, 0, err)
            # 不按文件名排序取“最后一份”（内容哈希后缀不代表生成顺序）：
            # 只认本轮新增的那一份，并核它的 type 头，避免两轮比较同一份报告。
            added = set(_reports(root)) - before
            self.assertEqual(len(added), 1, (type_value, sorted(added)))
            path = added.pop()
            self.assertEqual(json.loads(path.read_bytes())["type"], type_value)
            reports[type_value] = (path, _report_channel(path))
        self.assertNotEqual(reports["code"][0], reports["drawing"][0])
        code_report, drawing_report = reports["code"][1], reports["drawing"][1]
        for left, right in (
            (code_report["probe"], drawing_report["probe"]),
            (code_report["reuse"], drawing_report["probe"]),
        ):
            for key in ("config_sha256", "probe_sha256", "prompt_sha256"):
                self.assertEqual(left[key], right[key])
        self.assertIs(code_report["reuse"]["shared"], True)
        self.assertIs(code_report["reuse"]["dedicated_config"], False)
        self.assertEqual(len(adapter.calls), 1)
        (root / "arch" / "discipline.json").unlink()
        with mock.patch.object(channel_adapter, "_default", adapter):
            code, _out, err = _call(["run", "--type", "code", "--task", "DRW-9901/T01", "--root", str(root)])
        self.assertEqual(code, 2, err)
        self.assertIn("BLOCK_CONFIRM_REQUIRED", err)
        self.assertEqual(len(adapter.calls), 1)

        # 没有 code 复用声明时，统一入口的代码评审必须拒绝（不许另写配置）。
        temporary = self.copy_fixture("reuse-config")
        (temporary / review_channel.REUSE_NAME).unlink()
        code, _out, err = _call([
            "run", "--type", "code", "--artifact", _code_artifact_arg(temporary),
            "--root", str(temporary),
        ])
        self.assertEqual(code, 2)
        self.assertTrue(err.splitlines()[0].startswith("E_FIELD_MISSING: "), err)


class TickEvidence(_TempFixture):
    """F5：tick 证据必须从独立夹具副本出发，并证明“确实新增”与“第二次幂等”。"""

    def test_c1_fresh_copy_tick_adds_request_then_is_idempotent(self) -> None:
        root = self.copy_fixture("retry-due")
        _reset_ledger(root)
        records = _failed_records(root)
        self.assertEqual(len(records), 1, records)
        expected = review_channel.dispatch_review_id(
            json.loads(records[0].read_text(encoding="utf-8"))
        )
        before = [
            event for event in Ledger(root).verified_events()
            if event["type"] == "review.requested"
        ]
        self.assertEqual(before, [])

        code, out, err = _call([
            "tick", "--root", str(root), "--at", "2026-11-14T11:00:00+08:00",
        ])
        self.assertEqual(code, 0, err)
        self.assertIn("due=1", out)
        self.assertIn("landed=1", out)
        after = [
            event for event in Ledger(root).verified_events()
            if event["type"] == "review.requested"
        ]
        self.assertEqual(len(after), len(before) + 1, after)
        self.assertEqual(after[-1]["payload"]["review_id"], expected)

        # 第二次调用必须是幂等的：exit 0，但不新增第二条请求。
        code, out, err = _call([
            "tick", "--root", str(root), "--at", "2026-11-14T11:00:00+08:00",
        ])
        self.assertEqual(code, 0, err)
        self.assertIn("due=0", out)
        again = [
            event for event in Ledger(root).verified_events()
            if event["type"] == "review.requested"
        ]
        self.assertEqual(again, after)


class Budget(_TempFixture):
    """F3（REQ-19 / REQ-146）：单轮次数上限与重试预算的边界证据。

    - 配置里的 ``budget.max_attempts`` / ``budget.max_wall_s`` 是**闭集**上限；
    - 重试预算用尽后 ``backoff`` 不再给 ``due``，``probe`` 在调用传输之前就拒绝；
    - 单轮尝试次数受 1–5 组闭集约束（≤5 < 6）。

    单轮 **wall 上限的运行时拒绝** 由红探针
    ``tests.review_channel.budget_probe`` 登记为待修合同（T02 repair），本类不冒充。
    """

    def test_c1_declared_budget_is_closed(self) -> None:
        for key, value in (("max_attempts", 7), ("max_wall_s", 901)):
            with self.subTest(key=key):
                root = self.copy_fixture("ok")
                data = json.loads(
                    (root / review_channel.CONFIG_NAME).read_text(encoding="utf-8")
                )
                data.setdefault("budget", {})[key] = value
                _write_json(root / review_channel.CONFIG_NAME, data)
                refused = _probe(root)
                self.assertFalse(refused["ok"], refused)
                self.assertEqual(refused["code"], "E_FIELD_OUT_OF_RANGE")
                self.assertIn("budget", refused["message"])

        root = self.copy_fixture("ok")
        data = json.loads(
            (root / review_channel.CONFIG_NAME).read_text(encoding="utf-8")
        )
        data["budget"] = {"max_attempts": 6, "max_wall_s": 900}
        _write_json(root / review_channel.CONFIG_NAME, data)
        self.assertTrue(_probe(root)["ok"])

    def test_c2_exhausted_retry_budget_stops_before_transport(self) -> None:
        root = self.copy_fixture("retry-due")
        _reset_ledger(root)
        record_path = _failed_records(root)[0]
        record = json.loads(record_path.read_text(encoding="utf-8"))
        record["attempt"] = 4
        _write_json(record_path, record)
        with mock.patch.object(
            review_channel, "_invoke_transport",
            side_effect=AssertionError("预算用尽后不得再调用传输"),
        ) as transport:
            refused = _probe(root)
        self.assertFalse(refused["ok"], refused)
        self.assertEqual(refused["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertIn("用尽", refused["message"])
        transport.assert_not_called()

        due = review_channel.backoff(root=str(root), at="2026-11-14T18:00:00+08:00", known_codes=KNOWN_REJECT_CODES)
        self.assertTrue(due["ok"], due)
        self.assertEqual(due["payload"]["due"], [])
        self.assertEqual(len(due["payload"]["exhausted"]), 1)

    def test_c3_single_round_attempts_stay_below_six(self) -> None:
        self.assertEqual((review_channel.MIN_GROUPS, review_channel.MAX_GROUPS), (1, 5))
        self.assertEqual(review_channel.MAX_ATTEMPTS, 6)
        self.assertLess(review_channel.MAX_GROUPS, review_channel.MAX_ATTEMPTS)
        root = self.copy_fixture("all-failed")
        _reset_ledger(root)
        with mock.patch.object(
            review_channel, "_invoke_transport",
            wraps=review_channel._invoke_transport,
        ) as transport:
            refused = _probe(root)
        self.assertFalse(refused["ok"], refused)
        self.assertEqual(refused["code"], "E_FIELD_MISSING")
        payload = refused["payload"]
        self.assertLessEqual(len(payload["attempts"]), review_channel.MAX_GROUPS)
        self.assertEqual(transport.call_count, len(payload["attempts"]))


class Negatives(_TempFixture):
    def test_missing_prd_group_refuses_flat_and_grouped_code_only(self) -> None:
        for groups in ([_agent_group("code-only")], {"code": [_agent_group("code-only")]}):
            with self.subTest(groups=groups), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                self.isolated_agents(root, groups)
                with mock.patch.object(review_channel, "TRANSPORT") as transport:
                    result = _probe(root, "prd")
                    transport.assert_not_called()
                self.assertEqual((result["ok"], result["code"]), (False, "E_FIELD_MISSING"))
                self.assertIn("review.prd", result["message"])
                self.assertIn(".codist/agents.json", result["message"])
                self.assertEqual(result["payload"], {})
                self.assertEqual(_reports(root), [])
                self.assertEqual(_failed_records(root), [])

    def test_cli_six_groups_first_line(self) -> None:
        """W-03：6 组在探针前被拒，CLI 首行码 E_FIELD_OUT_OF_RANGE。"""
        root = FIXTURES / "six-groups"
        code, _out, err = _call([
            "run", "--type", "drawing", "--artifact", _artifact_arg(),
            "--root", str(root),
        ])
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_FIELD_OUT_OF_RANGE: "), err)
        self.assertEqual(_reports(root), [])
        self.assertEqual(_failed_records(root), [])

    def test_cli_config_type_first_line(self) -> None:
        """W-04：priority 字符串 → E_TYPE_MISMATCH，不写报告。"""
        root = self.copy_fixture("config-type")
        with mock.patch.object(review_channel, "TRANSPORT") as transport:
            code, _out, err = _call([
                "run", "--type", "drawing", "--artifact", _artifact_arg(),
                "--root", str(root),
            ])
            transport.assert_not_called()
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_TYPE_MISMATCH: "), err)
        self.assertEqual(_reports(root), [])

    def test_cli_retry_missing_first_line(self) -> None:
        """W-05：退避记录缺一段 → E_FIELD_MISSING，不继续发起。"""
        root = FIXTURES / "retry-missing"
        code, _out, err = _call(["tick", "--root", str(root)])
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_FIELD_MISSING: "), err)

    def test_missing_config_and_bad_schema(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        missing = _probe(root)
        self.assertFalse(missing["ok"], missing)
        self.assertEqual(missing["code"], "E_FIELD_MISSING")

        _write_json(root / review_channel.CONFIG_NAME, {
            "schema": "codist/reviewers@99", "channels": [],
        })
        bad = _probe(root)
        self.assertFalse(bad["ok"], bad)
        self.assertEqual(bad["code"], "E_SCHEMA_UNKNOWN")

    def test_bom_rejected(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        body = json.dumps({"schema": review_channel.CONFIG_SCHEMA, "channels": []})
        (root / review_channel.CONFIG_NAME).write_bytes(b"\xef\xbb\xbf" + body.encode("utf-8"))
        result = _probe(root)
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["code"], "E_DOC_BOM")

    def test_failure_record_cannot_release(self) -> None:
        root = self.copy_fixture("retry-due")
        record_path = _failed_records(root)[0]
        record = json.loads(record_path.read_text(encoding="utf-8"))
        record["released"] = True
        _write_json(record_path, record)
        result = review_channel.backoff(root=str(root), at="2026-11-14T11:00:00+08:00", known_codes=KNOWN_REJECT_CODES)
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertIn("released", result["message"])

    def test_failure_record_retry_after_must_be_canonical(self) -> None:
        """记录里的三段不能改写成 0 秒来绕过 15m/1h/3h 冷却。"""
        root = self.copy_fixture("retry-due")
        record_path = _failed_records(root)[0]
        record = json.loads(record_path.read_text(encoding="utf-8"))
        record["retry_after"] = [0, 0, 0]
        _write_json(record_path, record)
        result = review_channel.backoff(root=str(root), at="2026-11-14T11:00:00+08:00", known_codes=KNOWN_REJECT_CODES)
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertIn("retry_after", result["message"])

    def test_missing_clock_fails_closed_without_record(self) -> None:
        """没有注入时钟就不写 at="" 的不可读记录；全失败仍不放行。"""
        root = self.copy_fixture("all-failed")
        (root / review_channel.CLOCK_NAME).unlink()
        result = _probe(root)
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["code"], "E_FIELD_MISSING")
        self.assertIn("时钟", result["message"])
        self.assertEqual(_failed_records(root), [])

    def test_same_stem_distinct_artifacts_do_not_collide(self) -> None:
        """幂等键含完整 artifact 路径：a/drawing.md 与 b/drawing.md 不互相覆盖。"""
        root = self.copy_fixture("all-failed")
        for artifact in ("a/drawing.md", "b/drawing.md"):
            result = review_channel.probe(
                known_codes=KNOWN_REJECT_CODES,
                root=str(root), type="drawing", artifact=artifact,
                artifact_hash=ARTIFACT_HASH,
            )
            self.assertFalse(result["ok"], result)
        records = _failed_records(root)
        self.assertEqual(len(records), 2, records)
        loaded = [json.loads(path.read_text(encoding="utf-8")) for path in records]
        artifacts = {item["artifact"] for item in loaded}
        self.assertEqual(artifacts, {"a/drawing.md", "b/drawing.md"})
        # 两个制品是两个独立到期任务，不能在 due 里被 stem 去重合并。
        _set_clock(root, "2026-11-14T11:00:00+08:00")
        due = review_channel.backoff(root=str(root), known_codes=KNOWN_REJECT_CODES)
        self.assertTrue(due["ok"], due)
        self.assertEqual(
            due["payload"]["due"],
            sorted(review_channel.dispatch_review_id(item) for item in loaded),
        )

    def test_failure_write_rejects_hardlinked_target(self) -> None:
        """目标已有硬链接：不得借共享 inode 覆盖另一份文件。"""
        root = self.copy_fixture("all-failed")
        config_sha = hashlib.sha256(
            (root / review_channel.CONFIG_NAME).read_bytes()
        ).hexdigest()
        name = review_channel.failure_name(ARTIFACT, ARTIFACT_HASH, config_sha, 1)
        reviews = root / review_channel.REPORT_DIR
        reviews.mkdir()
        record = {
            "schema": review_channel.FAILED_SCHEMA,
            "type": "review.failed",
            "review_id": review_channel.review_id(ARTIFACT, ARTIFACT_HASH),
            "artifact": ARTIFACT,
            "artifact_sha256": ARTIFACT_HASH,
            "config_sha256": config_sha,
            "reason": "no_channel",
            "attempts": [],
            "retry_after": [900, 3600, 10800],
            "attempt": 1,
            "at": SEED_AT,
            "released": False,
        }
        target = reviews / name
        _write_json(target, record)
        victim = root / "victim.json"
        os.link(target, victim)
        _set_clock(root, "2026-11-14T11:00:00+08:00")
        before = victim.read_bytes()
        result = review_channel._write_failure(  # noqa: SLF001 - 直接测写入边界
            str(root), artifact=ARTIFACT, artifact_hash=ARTIFACT_HASH,
            config_sha=config_sha, attempts=[], previous=None,
        )
        self.assertFalse(result["written"], result)
        self.assertIn("硬链接", result["problem"])
        self.assertEqual(victim.read_bytes(), before)

    def test_failure_write_rejects_linked_reviews_dir(self) -> None:
        """reviews/ 被换成链接/junction：失败记录不得写进链接目标。"""
        root = self.copy_fixture("all-failed")
        victim = root / "victim"
        victim.mkdir()
        reviews = root / review_channel.REPORT_DIR
        if os.name == "nt":
            subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(reviews), str(victim)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        else:  # pragma: no cover - 本仓主跑 Windows
            os.symlink(victim, reviews, target_is_directory=True)
        result = _probe(root)
        self.assertFalse(result["ok"], result)
        self.assertTrue(result["payload"].get("failed_record_problem"))
        self.assertEqual(list(victim.iterdir()), [])

    def test_failure_write_does_not_create_after_directory_swap(self) -> None:
        """写入前目录 identity 变化：不创建失败记录，也不清理任何路径。"""
        root = self.copy_fixture("all-failed")
        # 第 1 次在 _bind_directory 内（正常）；第 2 次是 open 前的身份复检（模拟被替换）。
        with mock.patch.object(
            review_channel, "_dir_changed", side_effect=[False, True],
        ):
            result = _probe(root)
        self.assertFalse(result["ok"], result)
        self.assertIn("写入前", result["payload"]["failed_record_problem"])
        self.assertEqual(_failed_records(root), [])

    def test_failure_write_does_not_overwrite_target_appearing_at_publish(self) -> None:
        """最后检查之后目标才出现（同名、不同内容）：O_EXCL 只拒，不覆盖。"""
        root = self.copy_fixture("all-failed")
        reviews = root / review_channel.REPORT_DIR
        config_sha = hashlib.sha256(
            (root / review_channel.CONFIG_NAME).read_bytes()
        ).hexdigest()
        name = review_channel.failure_name(ARTIFACT, ARTIFACT_HASH, config_sha, 1)
        real_open = os.open
        appeared = {"done": False}

        def appearing_open(path, flags, *args, **kwargs):
            if str(path).endswith(review_channel.FAILED_SUFFIX) and not appeared["done"]:
                reviews.mkdir(exist_ok=True)
                (reviews / name).write_text("VICTIM\n", encoding="utf-8", newline="\n")
                appeared["done"] = True
            return real_open(path, flags, *args, **kwargs)

        with mock.patch.object(review_channel.os, "open", side_effect=appearing_open):
            result = _probe(root)
        self.assertFalse(result["ok"], result)
        self.assertIn("已出现", result["payload"]["failed_record_problem"])
        self.assertEqual(
            (reviews / name).read_text(encoding="utf-8"), "VICTIM\n",
        )

    def test_directory_lease_holds_identity(self) -> None:
        """租约必须绑定已验证目录：Windows 持句柄，POSIX 用 O_NOFOLLOW + fstat。"""
        root = self.copy_fixture("all-failed")
        reviews = root / review_channel.REPORT_DIR
        reviews.mkdir()
        lease, problem = review_channel._lease_directory(reviews)
        self.assertIsNotNone(lease, problem)
        assert lease is not None
        try:
            if os.name == "nt":
                self.assertIsNotNone(lease.handle)
                self.assertIsNone(lease.identity)
            else:  # pragma: no cover - 本仓主跑 Windows
                info = reviews.lstat()
                self.assertEqual(lease.identity, (info.st_dev, info.st_ino))
        finally:
            lease.close()

    def test_failure_write_blocks_external_junction_replacement(self) -> None:
        """租约持有期间把 reviews/ 换成指向外部的 junction：外部目录不得新增文件。"""
        if os.name != "nt":  # pragma: no cover - 本仓主跑 Windows
            root = self.copy_fixture("all-failed")
            reviews = root / review_channel.REPORT_DIR
            reviews.mkdir()
            lease, problem = review_channel._lease_directory(reviews)
            self.assertIsNotNone(lease, problem)
            try:
                self.assertIsNotNone(lease.fd)
            finally:
                lease.close()
            return
        root = self.copy_fixture("all-failed")
        victim = root / "victim"
        victim.mkdir()
        reviews = root / review_channel.REPORT_DIR
        real_open = os.open
        swapped = {"done": False}

        def swapping_open(path, flags, *args, **kwargs):
            if str(path).endswith(review_channel.FAILED_SUFFIX) and not swapped["done"]:
                reviews.rename(root / "reviews-old")
                subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(reviews), str(victim)],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
                swapped["done"] = True
            return real_open(path, flags, *args, **kwargs)

        with mock.patch.object(review_channel.os, "open", side_effect=swapping_open):
            result = _probe(root)
        self.assertFalse(result["ok"], result)
        self.assertTrue(result["payload"].get("failed_record_problem"))
        self.assertEqual(list(victim.iterdir()), [])

    def test_failure_write_rechecks_identity_after_publish(self) -> None:
        """发布后目录 identity 变化：记录已写但结果不可信，返回 problem。"""
        root = self.copy_fixture("all-failed")
        with mock.patch.object(
            review_channel, "_dir_changed", side_effect=[False, False, True],
        ):
            result = _probe(root)
        self.assertFalse(result["ok"], result)
        self.assertIn("发布后", result["payload"]["failed_record_problem"])
        self.assertEqual(len(_failed_records(root)), 1)

    def test_no_network_call(self) -> None:
        """默认传输只读夹具声明：探针成功过程中创建 socket 即失败。"""
        root = self.copy_fixture("ok")
        with mock.patch("socket.socket", side_effect=AssertionError("不许真实网络调用")):
            result = _probe(root)
        self.assertTrue(result["ok"], result)

    def test_incomplete_registry_fails_before_io(self) -> None:
        with mock.patch.object(review_channel, "_read_json") as read_json:
            with self.assertRaisesRegex(ValueError, "E_DOC_BOM"):
                review_channel.probe(
                    root=".", type="drawing", artifact=ARTIFACT, artifact_hash=ARTIFACT_HASH,
                    known_codes=KNOWN_REJECT_CODES - {"E_DOC_BOM"},
                )
        read_json.assert_not_called()

    def test_all_reject_codes_registered(self) -> None:
        from codist.code_registry import is_known_reject_code

        self.assertEqual(
            review_channel.CODES,
            frozenset({
                "E_DOC_BOM", "E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE",
                "E_SCHEMA_UNKNOWN", "E_SEGMENT_TAMPERED", "E_TYPE_MISMATCH",
            }),
        )
        for code in review_channel.CODES:
            self.assertTrue(is_known_reject_code(code), code)


class ReadonlyReviewOnce(unittest.TestCase):
    """只读评审通道取答（不写盘）、可定位解析错误、priority 回退与全失败汇总。"""

    def _groups(self, root: Path, *, second_readonly: bool = True) -> list[dict]:
        second = {
            "channel": "agy", "provider": "google", "model": "gemini-4-carbon",
            "effort": "high", "priority": 2, "timeout_s": 60, "project": str(root),
        }
        if second_readonly:
            second["read_only"] = True
        return [
            {
                "channel": "codex", "provider": "custom", "model": "gpt-6.2-astra",
                "effort": "high", "priority": 1, "timeout_s": 60, "project": str(root),
                "read_only": True,
            },
            second,
        ]

    def _probe_for(self, groups: list[dict], index: int = 0) -> dict:
        grp = groups[index]
        return {
            "actual_group_index": index,
            "actual_group": {
                "name": f"group-{index + 1}", "kind": grp["channel"],
                "provider": grp["provider"], "model": grp["model"],
                "effort": grp["effort"], "priority": grp["priority"], "timeout_s": grp["timeout_s"],
            },
        }

    def _prompt(self, path: str) -> str:
        return (
            f"代码评审 baseline。只把结构化作答写成 JSON 对象到此文件：{path}\n"
            "作答文件必须是完整三栏 JSON：{lenses:{biz:{...},break:{...},arch:{...}},findings:[...]}。"
            "不要在消息中回正文；不得运行测试命令、改源码或重跑门禁。\n"
        )

    def test_readonly_codex_and_agy_extract_without_disk_answer_file(self) -> None:
        answer = baseline_answer()
        answer_json = json.dumps(answer, ensure_ascii=False)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            groups = self._groups(root)

            # 1) codex via --output-last-message receipt (no lens-answer.json written)
            seen_prompts: list[str] = []
            def exec_codex_receipt(group, req):
                self.assertTrue(req.read_only)
                seen_prompts.append(req.prompt)
                spool = req.log_dir / "channel-1"
                spool.mkdir()
                stdout = spool / "stdout.log"
                stdout.write_text('{"type":"turn.completed"}\n', encoding="utf-8")
                req_hash = "a" * 64
                (spool / "output.json").write_text(
                    json.dumps({"request_hash": req_hash, "result": answer_json}, ensure_ascii=False),
                    encoding="utf-8",
                )
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash=req_hash)

            raw, proof = review_channel.review_once(groups, self._probe_for(groups, 0), self._prompt, exec_codex_receipt, channel_adapter.ExecRequest)
            self.assertEqual(json.loads(raw), answer)
            self.assertEqual(proof, {"provider": "custom", "model": "gpt-6.2-astra", "group_index": 0, "read_only": "declared"})
            self.assertIn("无法写盘", seen_prompts[0].splitlines()[0])
            self.assertNotIn("不要在消息中回正文", seen_prompts[0])

            # 2) real ChannelAdapter + codex stdout-only receipt (no output.json written)
            def replay_stdout_only(argv, *, cwd, prompt_file, stdout, stderr, timeout):
                text = prompt_file.read_text(encoding="utf-8")
                req_hash = re.search(r'"request_hash":"([a-f0-9]{64})"', text)[1]
                stderr.write_bytes(b"")
                receipt = json.dumps({"request_hash": req_hash, "result": f"```json\n{answer_json}\n```"}, ensure_ascii=False)
                stdout.write_text(
                    json.dumps({"type": "item.completed", "item": {"id": "item_1", "type": "agent_message", "text": receipt}}, ensure_ascii=False) + "\n"
                    '{"type":"turn.completed"}\n',
                    encoding="utf-8",
                )
                return channel_adapter.ProcessResult(0)

            real_adapter = channel_adapter.ChannelAdapter(runner=replay_stdout_only)
            raw2, _ = review_channel.review_once(groups, self._probe_for(groups, 0), self._prompt, real_adapter.execute, channel_adapter.ExecRequest)
            self.assertEqual(json.loads(raw2), answer)

            # 3) agy via stream-json event=result response text (no lens-answer.json written)
            def exec_agy_result(group, req):
                spool = req.log_dir / "channel-3"
                spool.mkdir()
                stdout = spool / "stdout.log"
                stdout.write_text(
                    json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": f"```json\n{answer_json}\n```"}}, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)

            raw3, proof3 = review_channel.review_once(groups, self._probe_for(groups, 1), self._prompt, exec_agy_result, channel_adapter.ExecRequest)
            self.assertEqual(json.loads(raw3), answer)
            self.assertEqual(proof3["model"], "gemini-4-carbon")

            # 4) channel output takes priority over lens-answer.json when both exist
            channel_answer = {**answer, "findings": [{
                "id": "F-CH", "lens": "break", "severity": "P3", "code": "BREAK_API_CHANGED",
                "path": "a.py", "line": 1, "message": "from channel", "evidence": "line 1",
            }]}
            def exec_both(group, req):
                (req.log_dir / "lens-answer.json").write_text(answer_json, encoding="utf-8")
                spool = req.log_dir / "channel-4"
                spool.mkdir()
                stdout = spool / "stdout.log"
                stdout.write_text("", encoding="utf-8")
                (spool / "output.json").write_text(
                    json.dumps({"request_hash": "c" * 64, "result": json.dumps(channel_answer, ensure_ascii=False)}, ensure_ascii=False),
                    encoding="utf-8",
                )
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="c" * 64)

            raw4, _ = review_channel.review_once(groups, self._probe_for(groups, 0), self._prompt, exec_both, channel_adapter.ExecRequest)
            self.assertEqual(json.loads(raw4)["findings"][0]["id"], "F-CH")

    def test_codex_receipt_accepts_object_result_and_prompt_says_so(self) -> None:
        answer = baseline_answer()
        prompt = review_channel._readonly_prompt(self._prompt("/tmp/lens-answer.json"), "/tmp/lens-answer.json", "codex")
        self.assertIn("无法写盘", prompt.splitlines()[0])
        self.assertIn('"result":{"lenses"', prompt)
        self.assertNotIn("序列化成 JSON 字符串", prompt)
        self.assertIn("request_hash", prompt)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            groups = self._groups(root)

            def exec_codex_object(group, req):
                spool = req.log_dir / "channel-object"
                spool.mkdir()
                stdout = spool / "stdout.log"
                stdout.write_text('{"type":"turn.completed"}\n', encoding="utf-8")
                (spool / "output.json").write_text(
                    json.dumps({"request_hash": "a" * 64, "result": answer}, ensure_ascii=False), encoding="utf-8")
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)

            raw, proof = review_channel.review_once(
                groups, self._probe_for(groups, 0), self._prompt, exec_codex_object, channel_adapter.ExecRequest)
            self.assertEqual(json.loads(raw), answer)
            self.assertEqual(proof["group_index"], 0)

    def test_parse_failure_gives_diagnosable_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            single = [self._groups(root)[0]]
            for label, payload, expected_fragment in (
                ("missing_lens", json.dumps({"lenses": {"biz": {}, "break": {}}, "findings": []}), "lenses 缺少 ['arch']"),
                ("prose_only", "I looked at the code and it seems fine.", "非合法 JSON"),
                ("empty", "", "无通道输出"),
            ):
                with self.subTest(case=label):
                    def exec_bad(group, req, body=payload):
                        spool = req.log_dir / "channel-bad"
                        spool.mkdir()
                        stdout = spool / "stdout.log"
                        stdout.write_text('{"type":"turn.completed"}\n', encoding="utf-8")
                        if body:
                            (spool / "output.json").write_text(
                                json.dumps({"request_hash": "d" * 64, "result": body}), encoding="utf-8",
                            )
                        return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="d" * 64)

                    with self.assertRaises(review_channel.review_lenses.LensError) as ctx:
                        review_channel.review_once(single, self._probe_for(single, 0), self._prompt, exec_bad, channel_adapter.ExecRequest)
                    self.assertEqual(ctx.exception.code, "E_FIELD_MISSING")
                    self.assertEqual(ctx.exception.path, "/lenses")
                    self.assertIn("priority=1 codex/custom/gpt-6.2-astra", ctx.exception.detail)
                    self.assertIn(expected_fragment, ctx.exception.detail)
                    if payload:
                        self.assertIn(f"bytes={len(payload.encode('utf-8'))}", ctx.exception.detail)
                        self.assertIn("preview=", ctx.exception.detail)

    def test_primary_failure_falls_back_to_priority_two_and_records_fallback(self) -> None:
        answer = baseline_answer()
        answer_json = json.dumps(answer, ensure_ascii=False)
        for mode, expected_reason in (
            ("nonzero_exit", "exit=1"),
            ("timeout", "process_timeout"),
            ("unparseable", "非合法 JSON"),
        ):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                groups = self._groups(root)
                probe_result = self._probe_for(groups, 0)
                tried: list[str] = []

                def exec_fb(group, req, fail_mode=mode):
                    tried.append(group["channel"])
                    spool = req.log_dir / f"channel-{group['channel']}"
                    spool.mkdir()
                    stdout = spool / "stdout.log"
                    stderr = spool / "stderr.log"
                    if group["channel"] == "codex":
                        if fail_mode == "nonzero_exit":
                            stderr.write_text("401 unauthorized upstream\n", encoding="utf-8")
                            return channel_adapter.ExecResult(ok=False, terminal="failed", error="process_failed", exit_code=1, stdout=stdout, stderr=stderr)
                        if fail_mode == "timeout":
                            return channel_adapter.ExecResult(ok=False, terminal="timed_out", error="process_timeout", exit_code=None, stdout=stdout, stderr=stderr)
                        stdout.write_text('{"type":"turn.completed"}\n', encoding="utf-8")
                        (spool / "output.json").write_text(json.dumps({"request_hash": "e" * 64, "result": "plain prose without json"}), encoding="utf-8")
                        return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="e" * 64)
                    stdout.write_text(
                        json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": answer_json}]}}, ensure_ascii=False) + "\n",
                        encoding="utf-8",
                    )
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)

                err_buf = io.StringIO()
                with contextlib.redirect_stderr(err_buf):
                    raw, proof = review_channel.review_once(groups, probe_result, self._prompt, exec_fb, channel_adapter.ExecRequest)
                self.assertEqual(tried, ["codex", "agy"])
                self.assertEqual(json.loads(raw), answer)
                self.assertEqual((proof["group_index"], proof["provider"], proof["model"]), (1, "google", "gemini-4-carbon"))
                self.assertEqual(proof["fallback_from"], [0])
                self.assertEqual(len(probe_result["fallback"]), 1)
                self.assertEqual(probe_result["fallback"][0]["channel"], "codex")
                self.assertIn(expected_reason, probe_result["fallback"][0]["reason"])
                self.assertEqual(probe_result["initial_group_index"], 0)
                self.assertEqual(probe_result["initial_group"]["model"], "gpt-6.2-astra")
                self.assertEqual(probe_result["actual_group_index"], 1)
                self.assertEqual(probe_result["actual_group"]["model"], "gemini-4-carbon")
                self.assertIn("fallback to priority=2 agy/gemini-4-carbon", err_buf.getvalue())

    def test_all_channels_failed_lists_every_channel_reason_and_skips_non_readonly_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            groups = self._groups(root)

            def exec_all_fail(group, req):
                spool = req.log_dir / f"channel-{group['channel']}"
                spool.mkdir()
                stdout = spool / "stdout.log"
                stderr = spool / "stderr.log"
                if group["channel"] == "codex":
                    stderr.write_text("codex upstream 503\n", encoding="utf-8")
                    return channel_adapter.ExecResult(ok=False, terminal="failed", error="process_failed", exit_code=2, stdout=stdout, stderr=stderr)
                stdout.write_text(
                    json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": '{"lenses":{"biz":{}}}'}}) + "\n",
                    encoding="utf-8",
                )
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)

            with self.assertRaises(review_channel.review_lenses.LensError) as ctx:
                review_channel.review_once(groups, self._probe_for(groups, 0), self._prompt, exec_all_fail, channel_adapter.ExecRequest)
            msg = ctx.exception.detail
            self.assertIn("已尝试 2 路全部失败", msg)
            self.assertIn("priority=1 codex/custom/gpt-6.2-astra", msg)
            self.assertIn("exit=2", msg)
            self.assertIn("codex upstream 503", msg)
            self.assertIn("priority=2 agy/google/gemini-4-carbon", msg)
            self.assertIn("lenses 缺少 ['break', 'arch']", msg)

            # Non-readonly priority=2 must never be executed
            unsafe_groups = self._groups(root, second_readonly=False)
            called: list[str] = []
            def exec_primary_only(group, req):
                called.append(group["channel"])
                return channel_adapter.ExecResult(ok=False, terminal="timed_out", error="process_timeout")

            with self.assertRaises(review_channel.review_lenses.LensError) as ctx2:
                review_channel.review_once(unsafe_groups, self._probe_for(unsafe_groups, 0), self._prompt, exec_primary_only, channel_adapter.ExecRequest)
            self.assertEqual(called, ["codex"])
            self.assertIn("只读校验未过", ctx2.exception.detail)

    def test_e2e_fallback_report_passes_review_check(self) -> None:
        """回退到 priority=2 产出的正式报告能通过 `codist.review check` 全部绑定核验。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            confirm_discipline(root)
            (root / ".codist").mkdir()
            _write_json(root / ".codist" / "agents.json", {
                "review": [
                    {"channel": "fake", "provider": "p1", "model": "m1", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True},
                    {"channel": "fake", "provider": "p2", "model": "m2", "effort": "high", "priority": 2, "timeout_s": 10, "read_only": True},
                ],
            })
            source = root / ARTIFACT
            source.parent.mkdir(parents=True)
            shutil.copy2(ROOT / ARTIFACT, source)
            artifact = _code_bundle_fixture(root, source, SEED_AT).relative_to(root).as_posix()
            answer = baseline_answer()

            class FallbackAdapter:
                def __init__(self):
                    self.calls = []
                def probe(self, group):
                    return channel_adapter.ChannelAdapter().probe(group)
                def execute(self, group, req):
                    self.calls.append(group["model"])
                    if group["model"] == "m1":
                        return channel_adapter.ExecResult(ok=False, terminal="failed", error="process_failed", exit_code=1)
                    spool = req.log_dir / "spool"
                    spool.mkdir()
                    stdout = spool / "stdout.log"
                    stdout.write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)

            adapter = FallbackAdapter()
            with mock.patch.object(channel_adapter, "_default", adapter):
                code, _out, err = _call([
                    "run", "--type", "code", "--artifact", artifact,
                    "--root", str(root), "--report", "reviews/RV-FALLBACK.json",
                    "--dispatch-id", "D-FB", "--self-review-round", "1",
                ])
            self.assertEqual(code, 0, err)
            self.assertEqual(adapter.calls, ["m1", "m2"])
            check_code, _out, check_err = _call(["check", "--type", "code", "--report", "reviews/RV-FALLBACK.json", "--root", str(root)])
            self.assertEqual(check_code, 0, check_err)
            doc = json.loads((root / "reviews" / "RV-FALLBACK.json").read_bytes())
            self.assertEqual(doc["reviewer"]["channel"]["model"], "m2")
            self.assertEqual(doc["reviewer"]["channel"]["fallback_from"], [0])
            self.assertEqual(doc["rubric"]["run_channel"]["probe"]["fallback"][0]["model"], "m1")
            self.assertEqual(doc["rubric"]["run_channel"]["probe"]["initial_group"]["model"], "m1")
            self.assertEqual(doc["rubric"]["run_channel"]["probe"]["actual_group"]["model"], "m2")

    def test_security_and_resource_guards_for_final_message_parsing(self) -> None:
        """封堵历史草稿复用、receipt hash 错绑绕过、异常 Unicode、围栏回溯、混合夹具回退与截断诊断。"""
        import re as _re
        import time as _time

        answer = baseline_answer()
        answer_json = json.dumps(answer, ensure_ascii=False)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            groups = self._groups(root)

            # 1) Historical draft must NOT override non-JSON final output (codex & agy)
            def exec_retracted_draft(group, req):
                spool = req.log_dir / f"s-{group['channel']}"
                spool.mkdir()
                stdout = spool / "stdout.log"
                if group["channel"] == "codex":
                    stdout.write_text(
                        json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": answer_json}}) + "\n",
                        encoding="utf-8",
                    )
                    (spool / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": "retracted"}), encoding="utf-8")
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)
                stdout.write_text(
                    json.dumps({"type": "assistant", "message": {"content": answer_json}}) + "\n"
                    + json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": "retracted"}}) + "\n",
                    encoding="utf-8",
                )
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)

            with self.assertRaises(review_channel.review_lenses.LensError) as ctx:
                review_channel.review_once(groups, self._probe_for(groups, 0), self._prompt, exec_retracted_draft, channel_adapter.ExecRequest)
            self.assertIn("已尝试 2 路全部失败", ctx.exception.detail)

            # 2) Mismatched receipt request_hash must NOT be unwrapped by review_channel
            def exec_wrong_hash(group, req):
                spool = req.log_dir / f"h-{group['channel']}"
                spool.mkdir()
                stdout = spool / "stdout.log"
                if group["channel"] == "codex":
                    stdout.write_text("", encoding="utf-8")
                    (spool / "output.json").write_text(json.dumps({"request_hash": "0" * 64, "result": answer_json}), encoding="utf-8")
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="f" * 64)
                stdout.write_text(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": answer_json}}) + "\n", encoding="utf-8")
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)

            probe = self._probe_for(groups, 0)
            raw, proof = review_channel.review_once(groups, probe, self._prompt, exec_wrong_hash, channel_adapter.ExecRequest)
            self.assertEqual((proof["group_index"], proof["fallback_from"]), (1, [0]))
            self.assertIn("receipt_mismatch", probe["fallback"][0]["reason"])
            self.assertEqual(json.loads(raw), answer)

            # 3) Lone surrogate in stdout falls back cleanly instead of escaping as UnicodeEncodeError
            def exec_surrogate(group, req):
                spool = req.log_dir / f"u-{group['channel']}"
                spool.mkdir()
                stdout = spool / "stdout.log"
                if group["channel"] == "codex":
                    stdout.write_text('{"type":"item.completed","item":{"type":"agent_message","text":"\\ud800"}}\n', encoding="utf-8")
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)
                stdout.write_text(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": answer_json}}) + "\n", encoding="utf-8")
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)

            probe_u = self._probe_for(groups, 0)
            raw_u, proof_u = review_channel.review_once(groups, probe_u, self._prompt, exec_surrogate, channel_adapter.ExecRequest)
            self.assertEqual((proof_u["group_index"], json.loads(raw_u)), (1, answer))
            self.assertIn("encoding_error", probe_u["fallback"][0]["reason"])

            # 4) Byte-budgeted brace scan: total UTF-8 bytes handed to raw_decode stays <= MAX_ANSWER_BYTES even on unclosed strings
            adversarial = ('```json\n' + '{' * 5000 + ' "lenses" "' + '测' * 2000 + '\n') * 15
            handed_bytes: list[int] = []
            orig_raw_decode = json.JSONDecoder.raw_decode
            def counting_decode(self_dec, s, *args, **kwargs):
                handed_bytes.append(len(s.encode("utf-8")))
                return orig_raw_decode(self_dec, s, *args, **kwargs)
            t0 = _time.monotonic()
            with mock.patch.object(json.JSONDecoder, "raw_decode", counting_decode):
                scan_found, _ = review_channel._scan_lenses_text(adversarial)
            self.assertIsNone(scan_found)
            self.assertLess(_time.monotonic() - t0, 1.0)
            self.assertTrue(handed_bytes)
            self.assertLessEqual(sum(handed_bytes), review_channel.review_lenses.MAX_ANSWER_BYTES)
            handed_bytes.clear()
            with mock.patch.object(json.JSONDecoder, "raw_decode", counting_decode):
                parsed, diag = review_channel._extract_lenses(adversarial.encode("utf-8"))
            self.assertIsNone(parsed)
            self.assertLessEqual(sum(handed_bytes), review_channel.review_lenses.MAX_ANSWER_BYTES * 2)
            self.assertIn("非合法 JSON", diag)

            # 4a) Huge integer ValueError & non-UTF-8 (UTF-16) & bad biz.coverage [{}] & codex side-file bypass all fall back cleanly
            huge_int_payload = '{"lenses":{"biz":{"n":' + ("9" * 5000) + '}}}'
            bad_cov = baseline_answer()
            bad_cov["lenses"]["biz"]["coverage"] = [{}]
            # Short valid {} prefixes & U+00A0-wrapped 600KB JSON string (with inner braces) stay strictly <= MAX_ANSWER_BYTES
            # and verify unwrapped string does NOT fall through to outer _fenced_blocks / _brace_positions
            for label_b, attack_s in (
                ("short_braces", ("{} " * 20) + ("a" * 300000) + ' "lenses"'),
                ("nbsp_wrapped_json_str", "\u00a0" + json.dumps(("{" * 20) + "a" * 500000 + ' "lenses" {}') + "\u00a0"),
            ):
                with self.subTest(budget_case=label_b):
                    handed_bytes.clear()
                    fenced_calls, brace_calls = [], []
                    orig_fb, orig_bp = review_channel._fenced_blocks, review_channel._brace_positions
                    with (mock.patch.object(json.JSONDecoder, "raw_decode", counting_decode),
                          mock.patch.object(review_channel, "_fenced_blocks", side_effect=lambda t, **kw: (fenced_calls.append(t), orig_fb(t, **kw))[1]),
                          mock.patch.object(review_channel, "_brace_positions", side_effect=lambda t, **kw: (brace_calls.append(t), orig_bp(t, **kw))[1])):
                        p_sp, _ = review_channel._scan_lenses_text(attack_s)
                    self.assertIsNone(p_sp)
                    self.assertTrue(handed_bytes)
                    self.assertLessEqual(sum(handed_bytes), review_channel.review_lenses.MAX_ANSWER_BYTES)
                    if label_b == "nbsp_wrapped_json_str":
                        self.assertEqual(len(fenced_calls), 1)
                        self.assertEqual(len(brace_calls), 1)
                        self.assertFalse(fenced_calls[0].startswith('"'))
                        self.assertFalse(brace_calls[0].startswith('"'))

            # Unfenced prose with nested valid example object (findings=[]) MUST NOT shadow outer answer's P1 finding,
            # AND if outer answer has invalid finding code, nested valid example MUST NOT let primary pass (must fall back!)
            outer_with_nested = {
                **baseline_answer(),
                "findings": [{"id": "P1-OUTER", "lens": "break", "severity": "P1", "code": "BREAK_API_CHANGED",
                              "path": "a.py", "line": 1, "message": "outer p1", "evidence": "line 1"}],
                "example": baseline_answer(),
            }
            prose_nested = "Here is the review:\n" + json.dumps(outer_with_nested, ensure_ascii=False)
            p_nest, diag_nest = review_channel._extract_lenses(prose_nested.encode("utf-8"), strict_shape=True)
            self.assertIsNotNone(p_nest, diag_nest)
            self.assertEqual([f["id"] for f in json.loads(p_nest)["findings"]], ["P1-OUTER"])

            outer_bad_with_valid_nested = {
                **baseline_answer(),
                "findings": [{"id": "P1-BAD", "lens": "break", "severity": "P1", "code": "UNKNOWN_BAD_CODE",
                              "path": "a.py", "line": 1, "message": "bad", "evidence": "line 1"}],
                "example": baseline_answer(),
            }
            prose_bad_nested = "Preface:\n" + json.dumps(outer_bad_with_valid_nested, ensure_ascii=False)
            def exec_bad_nested(group, req):
                spool = req.log_dir / f"bn-{group['channel']}"
                spool.mkdir()
                stdout = spool / "stdout.log"
                if group["channel"] == "codex":
                    stdout.write_text("", encoding="utf-8")
                    (spool / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": prose_bad_nested}), encoding="utf-8")
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)
                stdout.write_text(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": answer_json}}) + "\n", encoding="utf-8")
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)
            probe_bn = self._probe_for(groups, 0)
            raw_bn, proof_bn = review_channel.review_once(groups, probe_bn, self._prompt, exec_bad_nested, channel_adapter.ExecRequest)
            self.assertEqual((proof_bn["group_index"], json.loads(raw_bn)), (1, answer))
            self.assertIn("UNKNOWN_BAD_CODE", probe_bn["fallback"][0]["reason"])

            # Same check when outer "lenses" key is Unicode-escaped ("l\u0065nses") -> still rejects & falls back
            prose_bad_escaped = prose_bad_nested.replace('"lenses"', '"l\\u0065nses"', 1)
            def exec_bad_escaped(group, req):
                spool = req.log_dir / f"be-{group['channel']}"
                spool.mkdir()
                stdout = spool / "stdout.log"
                if group["channel"] == "codex":
                    stdout.write_text("", encoding="utf-8")
                    (spool / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": prose_bad_escaped}), encoding="utf-8")
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)
                stdout.write_text(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": answer_json}}) + "\n", encoding="utf-8")
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)
            probe_be = self._probe_for(groups, 0)
            raw_be, proof_be = review_channel.review_once(groups, probe_be, self._prompt, exec_bad_escaped, channel_adapter.ExecRequest)
            self.assertEqual((proof_be["group_index"], json.loads(raw_be)), (1, answer))
            self.assertIn("UNKNOWN_BAD_CODE", probe_be["fallback"][0]["reason"])

            # Earlier fenced empty-findings example MUST NOT shadow later unfenced final answer with P1 finding,
            # even when prose between them contains a stray '"' character; and a broken trailing-comma final object
            # MUST fail (trigger fallback) instead of falling back to the earlier fenced example!
            final_p1 = {
                **baseline_answer(),
                "findings": [{"id": "P1-FINAL", "lens": "break", "severity": "P1", "code": "BREAK_API_CHANGED",
                              "path": "a.py", "line": 1, "message": "final p1", "evidence": "line 1"}],
            }
            earlier_fence_later_final = (
                "Format example:\n```json\n" + answer_json + '\n```\n此处缺少一个 " 字符且含 "{" 字面量，最终结论：\n'
                + json.dumps(final_p1, ensure_ascii=False)
            )
            p_ef, diag_ef = review_channel._extract_lenses(earlier_fence_later_final.encode("utf-8"), strict_shape=True)
            self.assertIsNotNone(p_ef, diag_ef)
            self.assertEqual([f["id"] for f in json.loads(p_ef)["findings"]], ["P1-FINAL"])

            # Truncated OR closed-but-missing-lenses latest formal object MUST fail & trigger fallback
            # instead of selecting an earlier empty example
            for tag, expected_diag, bad_final in (
                ("tf", "最新候选 JSON 未闭合", "Format example:\n```json\n" + answer_json + "\n```\n最终结论：\n"
                 + json.dumps(final_p1, ensure_ascii=False)[:-1]),
                ("tff", "最新候选 JSON 未闭合", "Format example:\n```json\n" + answer_json
                 + '\n```\n最终结论：\n{"findings":[{"id":"P1-FINAL","severity":"P1"}],'),
                ("cml", "缺少 lenses", "Format example:\n```json\n" + answer_json
                 + '\n```\n最终结论：{"findings":[{"id":"P1-FINAL","severity":"P1"}]}'),
                ("ufn", "缺少 lenses", "Format example:\n```json\n" + answer_json
                 + '\n```\n{"note":\n最终结论：{"findings":[{"id":"P1-FINAL","severity":"P1"}]}'),
                ("ufs", "缺少 lenses", "Format example:\n```json\n" + answer_json
                 + '\n```\n{"note":"草稿\n最终结论：{"findings":[{"id":"P1-FINAL","severity":"P1"}]}'),
                ("ufb", "缺少 lenses", "Format example:\n```json\n" + answer_json
                 + '\n```\n{"note":"草稿\\\n最终结论：{"findings":[{"id":"P1-FINAL","severity":"P1"}]}'),
            ):
                def exec_bad_final(group, req, _payload=bad_final, _tag=tag):
                    spool = req.log_dir / f"{_tag}-{group['channel']}"
                    spool.mkdir()
                    stdout = spool / "stdout.log"
                    if group["channel"] == "codex":
                        stdout.write_text("", encoding="utf-8")
                        (spool / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": _payload}), encoding="utf-8")
                        return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)
                    stdout.write_text(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": answer_json}}) + "\n", encoding="utf-8")
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)
                probe_tf = self._probe_for(groups, 0)
                raw_tf, proof_tf = review_channel.review_once(groups, probe_tf, self._prompt, exec_bad_final, channel_adapter.ExecRequest)
                self.assertEqual((proof_tf["group_index"], json.loads(raw_tf)), (1, answer))
                self.assertIn(expected_diag, probe_tf["fallback"][0]["reason"])

            # Earlier incomplete fenced snippet (both ``` and ~~~) MUST NOT shadow a later complete fenced formal answer
            for ftag, fence in (("bt", "```"), ("tl", "~~~")):
                earlier_broken_fence = (
                    f"说明片段：\n{fence}json\n{{\"lenses\":\n{fence}\n最终结论：\n{fence}json\n"
                    + json.dumps(final_p1, ensure_ascii=False)
                    + f"\n{fence}"
                )
                p_ebf, diag_ebf = review_channel._extract_lenses(earlier_broken_fence.encode("utf-8"), strict_shape=True)
                self.assertIsNotNone(p_ebf, diag_ebf)
                self.assertEqual([f["id"] for f in json.loads(p_ebf)["findings"]], ["P1-FINAL"])
                def exec_ebf(group, req, _payload=earlier_broken_fence, _ftag=ftag):
                    spool = req.log_dir / f"ebf-{_ftag}-{group['channel']}"
                    spool.mkdir()
                    stdout = spool / "stdout.log"
                    stdout.write_text("", encoding="utf-8")
                    (spool / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": _payload}), encoding="utf-8")
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)
                probe_ebf = self._probe_for(groups, 0)
                raw_ebf, proof_ebf = review_channel.review_once(groups, probe_ebf, self._prompt, exec_ebf, channel_adapter.ExecRequest)
                self.assertEqual(proof_ebf["group_index"], 0)
                self.assertEqual([f["id"] for f in json.loads(raw_ebf)["findings"]], ["P1-FINAL"])

            # Escaped key near-limit object stays <= MAX_ANSWER_BYTES and invokes raw_decode ONLY on the full candidate (zero key json.loads)
            near_esc = {**baseline_answer(), "findings": []}
            near_esc["lenses"]["arch"]["evidence"] = "e" * (review_channel.review_lenses.MAX_ANSWER_BYTES - 1024)
            esc_cand = json.dumps(near_esc, ensure_ascii=False, separators=(",", ":")).replace('"lenses"', '"l\\u0065nses"', 1)
            esc_prose = "Preface:\n" + esc_cand
            handed_bytes.clear()
            with mock.patch.object(json.JSONDecoder, "raw_decode", counting_decode):
                p_esc, diag_esc = review_channel._scan_lenses_text(esc_prose, strict_shape=True)
            self.assertIsNotNone(p_esc, diag_esc)
            self.assertLessEqual(sum(handed_bytes), review_channel.review_lenses.MAX_ANSWER_BYTES)
            self.assertEqual(handed_bytes, [len(esc_cand.encode("utf-8"))])

            broken_final = (
                "Format example:\n```json\n" + answer_json + "\n```\n最终结论：\n"
                + json.dumps(final_p1, ensure_ascii=False)[:-1] + ",}"
            )
            p_bf, diag_bf = review_channel._extract_lenses(broken_final.encode("utf-8"), strict_shape=True)
            self.assertIsNone(p_bf)
            self.assertIn("最新候选 JSON 解析失败", diag_bf)

            # Linear O(N) span filtering on 30,000 sibling {"lenses":{}} objects AND 5,000 LF-only broken draft lines (< 1.0s)
            many_siblings = ('{"lenses":{}} ' * 30000)
            t_sib = _time.monotonic()
            sib_spans = review_channel._outer_lenses_spans(many_siblings)
            self.assertEqual(len(sib_spans), 30000)
            self.assertLess(_time.monotonic() - t_sib, 1.0)
            many_broken_lf = ('{"note":"草稿\n' * 5000) + json.dumps(final_p1, ensure_ascii=False)
            t_lf = _time.monotonic()
            p_lf, diag_lf = review_channel._extract_lenses(many_broken_lf.encode("utf-8"), strict_shape=True)
            self.assertLess(_time.monotonic() - t_lf, 1.0)
            self.assertIsNotNone(p_lf, diag_lf)
            self.assertEqual([f["id"] for f in json.loads(p_lf)["findings"]], ["P1-FINAL"])

            # Unfenced prose with finding whose message IS "lenses" + 600KB evidence BEFORE real "lenses": {...} key
            big_ordered = {"findings": [{"id": "F1", "lens": "break", "severity": "P3", "code": "BREAK_API_CHANGED",
                                         "path": "a.py", "line": 1, "message": "lenses", "evidence": "e" * 600000}],
                           "lenses": baseline_answer()["lenses"]}
            prose_ordered = "Review result:\n" + json.dumps(big_ordered, ensure_ascii=False, separators=(",", ":"))
            p_ord, diag_ord = review_channel._extract_lenses(prose_ordered.encode("utf-8"), strict_shape=True)
            self.assertIsNotNone(p_ord, diag_ord)
            self.assertEqual(json.loads(p_ord)["findings"][0]["id"], "F1")

            # Double-encoded JSON string containing escaped lone surrogate is rejected as encoding_error (not rewritten to '?')
            surr_str_wrapped = json.dumps('{"lenses":{"biz":{"coverage":[]},"break":{"diff":"d","callers":"c","boundaries":{"concurrency":{"status":"not-applicable","evidence":"e"},"exceptions":{"status":"not-applicable","evidence":"e"},"resources":{"status":"not-applicable","evidence":"e"}}},"arch":{"evidence":"\ud800"}},"findings":[]}', ensure_ascii=True)
            p_sw, diag_sw = review_channel._extract_lenses(surr_str_wrapped.encode("utf-8"), strict_shape=True)
            self.assertIsNone(p_sw)
            self.assertIn("encoding_error", diag_sw)

            # Near-1MiB compact valid JSON (compact <= MAX < default spaced dumps) is accepted without false rejection
            near_limit = baseline_answer()
            near_limit["lenses"]["biz"]["coverage"] = [
                {"req": "REQ-12", "ac": "AC-18", "evidence": "e" * 20, "assertion": "not-applicable", "reason": "r"}
                for _ in range(9500)
            ]
            compact_raw = json.dumps(near_limit, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            spaced_raw = json.dumps(near_limit, ensure_ascii=False).encode("utf-8")
            self.assertLessEqual(len(compact_raw), review_channel.review_lenses.MAX_ANSWER_BYTES)
            self.assertGreater(len(spaced_raw), review_channel.review_lenses.MAX_ANSWER_BYTES)
            p_cl, diag_cl = review_channel._extract_lenses(compact_raw, strict_shape=True)
            self.assertEqual(p_cl, compact_raw, diag_cl)

            # Malformed / duplicate terminal in agy compat read rejects and never falls back to post-terminal assistant
            spool_dup = root / "spool-dup"
            spool_dup.mkdir()
            st_mal = spool_dup / "mal.log"
            st_mal.write_text(
                json.dumps({"event": "result", "result": 123}) + "\n"
                + json.dumps({"type": "assistant", "message": {"content": answer_json}}) + "\n",
                encoding="utf-8",
            )
            self.assertEqual(channel_adapter.read_channel_outputs("agy", channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=st_mal), root=root)[0][0], "agy_malformed_terminal")
            st_dup = spool_dup / "dup.log"
            st_dup.write_text(
                json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": "first"}}) + "\n"
                + json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": answer_json}}) + "\n",
                encoding="utf-8",
            )
            self.assertEqual(channel_adapter.read_channel_outputs("agy", channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=st_dup), root=root)[0][0], "agy_duplicate_terminal")

            # AGY compat path rejects status=FAILED & string result with outer is_error=True, triggering fallback
            st_af = spool_dup / "agy_fail.log"
            st_af.write_text(
                json.dumps({"event": "result", "result": {"status": "FAILED", "response": answer_json}}) + "\n",
                encoding="utf-8",
            )
            self.assertEqual(channel_adapter.read_channel_outputs("agy", channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=st_af), root=root)[0][0], "agy_session_failed")
            agy_first_groups = [
                {**groups[1], "priority": 1},
                {**groups[0], "priority": 2},
            ]
            def exec_agy_str_err(group, req):
                spool = req.log_dir / f"ase-{group['channel']}"
                spool.mkdir()
                stdout = spool / "stdout.log"
                if group["channel"] == "agy":
                    stdout.write_text(json.dumps({"event": "result", "is_error": True, "result": answer_json}) + "\n", encoding="utf-8")
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)
                stdout.write_text("", encoding="utf-8")
                (spool / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": answer_json}), encoding="utf-8")
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)
            probe_ase = self._probe_for(agy_first_groups, 0)
            raw_ase, proof_ase = review_channel.review_once(agy_first_groups, probe_ase, self._prompt, exec_agy_str_err, channel_adapter.ExecRequest)
            self.assertEqual((proof_ase["group_index"], json.loads(raw_ase)), (1, answer))
            self.assertIn("agy_session_failed", probe_ase["fallback"][0]["reason"])

            # Codex compat path checks stdout turn.failed / duplicate terminal BEFORE trusting output.json
            st_cf = spool_dup / "codex_fail.log"
            st_cf.write_text('{"type":"turn.failed"}\n', encoding="utf-8")
            (spool_dup / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": answer_json}), encoding="utf-8")
            self.assertEqual(channel_adapter.read_channel_outputs("codex", channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=st_cf, request_hash="a" * 64), root=root)[0][0], "codex_turn_failed")
            st_cd = spool_dup / "codex_dup.log"
            st_cd.write_text('{"type":"turn.completed"}\n{"type":"turn.completed"}\n', encoding="utf-8")
            self.assertEqual(channel_adapter.read_channel_outputs("codex", channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=st_cd, request_hash="a" * 64), root=root)[0][0], "codex_duplicate_terminal")

            # Post-terminal messages in agy and codex are ignored (frozen at terminal event)
            def replay_post_term_agy(argv, *, cwd, prompt_file, stdout, stderr, timeout):
                text = json.loads(prompt_file.read_text(encoding="utf-8"))["message"]["content"]
                req_hash = re.search(r'"request_hash":"([a-f0-9]{64})"', text)[1]
                stderr.write_bytes(b"")
                stdout.write_text(
                    json.dumps({"type": "result", "is_error": False, "structured_output": {"request_hash": req_hash, "state": "succeeded"}}) + "\n"
                    + json.dumps({"type": "assistant", "message": {"content": answer_json}}) + "\n",
                    encoding="utf-8",
                )
                return channel_adapter.ProcessResult(0)

            res_pta = channel_adapter.ChannelAdapter(runner=replay_post_term_agy).execute(groups[1], channel_adapter.ExecRequest("pt-agy", "prompt", root, read_only=True))
            self.assertTrue(res_pta.ok)
            self.assertEqual(channel_adapter.read_channel_outputs("agy", res_pta, root=root), ())

            def replay_post_term_codex(argv, *, cwd, prompt_file, stdout, stderr, timeout):
                req_hash = re.search(r'"request_hash":"([a-f0-9]{64})"', prompt_file.read_text(encoding="utf-8"))[1]
                stderr.write_bytes(b"")
                receipt = json.dumps({"request_hash": req_hash, "result": answer_json}, ensure_ascii=False)
                stdout.write_text(
                    '{"type":"turn.completed"}\n'
                    + json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": receipt}}) + "\n",
                    encoding="utf-8",
                )
                return channel_adapter.ProcessResult(0)

            res_ptc = channel_adapter.ChannelAdapter(runner=replay_post_term_codex).execute(groups[0], channel_adapter.ExecRequest("pt-codex", "prompt", root, read_only=True))
            self.assertFalse(res_ptc.ok)
            self.assertEqual(res_ptc.error, "receipt_unverifiable")

            # Baseline empty biz.coverage & P1 arch finding missing basis trigger fallback; valid P1 arch finding does NOT
            empty_base = baseline_answer()
            empty_base["lenses"]["biz"]["coverage"] = []
            bad_arch = baseline_answer()
            bad_arch["findings"] = [{"id": "A1", "lens": "arch", "severity": "P1", "code": "ARCH_LAYER_VIOLATION",
                                     "path": "a.py", "line": 1, "message": "bad", "evidence": "x", "rule": "R1", "basis": "hypothetical"}]
            good_arch = baseline_answer()
            # Snapshot with U+2028 + traces/rules: valid P1 arch finding accepted by review_once (no fallback);
            # missing trace AC or unconfirmed rule triggers fallback to priority=2
            snap_with_u2028 = {
                "rules": ["R1"], "prior_report_sha256": "",
                "code_facts": {"known_defects": [], "undeclared": []},
                "diff": "line1\u2028line2",
                "traces": {"req_refs": ["REQ-12"], "ac_refs": ["AC-18"]},
            }
            prompt_snap = lambda p: self._prompt(p) + "输入快照（JSON）：\n" + json.dumps(snap_with_u2028, ensure_ascii=False) + "\nfinding.code 必须取自：ARCH_LAYER_VIOLATION"
            good_arch["findings"] = [{"id": "A1", "lens": "arch", "severity": "P1", "code": "ARCH_LAYER_VIOLATION",
                                      "path": "a.py", "line": 1, "message": "real", "evidence": "x", "rule": "R1",
                                      "basis": "observed", "observation": "module A imports B", "reproduction": "run arch check"}]
            called_ga: list[str] = []
            received_prompts: list[str] = []
            def exec_good_arch(group, req):
                called_ga.append(group["channel"])
                received_prompts.append(req.prompt)
                spool = req.log_dir / "ga"
                spool.mkdir()
                stdout = spool / "stdout.log"
                stdout.write_text("", encoding="utf-8")
                (spool / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": json.dumps(good_arch, ensure_ascii=False)}), encoding="utf-8")
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)
            raw_ga, proof_ga = review_channel.review_once(groups, self._probe_for(groups, 0), prompt_snap, exec_good_arch, channel_adapter.ExecRequest)
            self.assertEqual((called_ga, proof_ga["group_index"], json.loads(raw_ga)["findings"][0]["id"]), (["codex"], 0, "A1"))
            # Verify actual prompt sent to execute still has intact JSON snapshot with U+2028 (not corrupted by splitlines)
            sent_snap_line = received_prompts[0].split("输入快照（JSON）：\n", 1)[1].split("\n", 1)[0]
            self.assertEqual(json.loads(sent_snap_line), snap_with_u2028)

            # Unknown finding code & delta missing pending finding both trigger fallback to priority=2
            unknown_code_ans = baseline_answer()
            unknown_code_ans["findings"] = [{**good_arch["findings"][0], "lens": "break", "code": "UNKNOWN_CUSTOM_CODE"}]
            unconfirmed_rule = baseline_answer()
            unconfirmed_rule["findings"] = [{**good_arch["findings"][0], "rule": "R999"}]
            for bad_case, bad_payload, exp_frag, use_prompt in (
                ("unconfirmed_rule", unconfirmed_rule, "rule 不在项目已确认清单", prompt_snap),
                ("unknown_finding_code", unknown_code_ans, "未知代码评审 finding 码", prompt_snap),
                ("delta_missing_pending", baseline_answer(), "delta 遗漏旧未结 finding",
                 lambda p: self._prompt(p).replace("baseline", "delta", 1) + "输入快照（JSON）：\n" + json.dumps({
                     "rules": ["R1"], "prior_report_sha256": "a" * 64, "code_facts": {"known_defects": [], "undeclared": []},
                     "diff": "", "changed": [], "pending": [{"id": "OLD-1", "lens": "break", "severity": "P1", "code": "BREAK_API_CHANGED",
                                                             "path": "a.py", "line": 1, "message": "old", "evidence": "e"}],
                 }, ensure_ascii=False)),
            ):
                with self.subTest(strict_fallback=bad_case):
                    fallback_ok = baseline_answer()
                    if bad_case == "delta_missing_pending":
                        fallback_ok["findings"] = [{"id": "OLD-1", "lens": "break", "severity": "P1", "code": "BREAK_API_CHANGED",
                                                    "path": "a.py", "line": 1, "message": "old", "evidence": "e", "recheck": "still open"}]
                    def exec_strict_fb(group, req, p1=bad_payload, p2=fallback_ok):
                        spool = req.log_dir / f"sf-{group['channel']}"
                        spool.mkdir()
                        stdout = spool / "stdout.log"
                        if group["channel"] == "codex":
                            stdout.write_text("", encoding="utf-8")
                            (spool / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": json.dumps(p1, ensure_ascii=False)}), encoding="utf-8")
                            return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)
                        stdout.write_text(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": json.dumps(p2, ensure_ascii=False)}}) + "\n", encoding="utf-8")
                        return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)
                    probe_sf = self._probe_for(groups, 0)
                    raw_sf, proof_sf = review_channel.review_once(groups, probe_sf, use_prompt, exec_strict_fb, channel_adapter.ExecRequest)
                    self.assertEqual((proof_sf["group_index"], json.loads(raw_sf)), (1, fallback_ok))
                    self.assertIn(exp_frag, probe_sf["fallback"][0]["reason"])
            # Real ReviewLenses.evaluate reused in review_once: delta P1 on cumulative-diff unchanged line falls back to priority=2
            prior_doc = {
                "schema": "codist/review@2", "type": "code",
                "input": {"artifact": {"id": "DRW-9901/T01", "path": "dispatch/DRW-9901/T01/code-bundle.json"}},
                "rubric": {"lenses": {"round": 1, "dispatch_id": "D-DELTA"}}, "findings": [],
            }
            delta_lenses = review_channel.review_lenses.ReviewLenses(
                rules=["R1"], code_facts={"arch_check": {"exit": 0}, "tests": {"exit": 0}, "undeclared": []},
                changed=["example.py"], declared=["example.py"],
                diff="--- /dev/null\n+++ b/example.py\n@@ -0,0 +1,2 @@\n+old_line = 1\n+new_line = 2\n",
                diff_hash="b" * 64,
                sources={"example.py": b"old_line = 1\nnew_line = 2\n"},
                old_sources={"example.py": b"old_line = 1\n"},
                task="DRW-9901/T01", artifact="dispatch/DRW-9901/T01/code-bundle.json",
                round_number=2, dispatch="D-DELTA",
                prior_raw=json.dumps(prior_doc).encode("utf-8"), prior_sha="c" * 64, traces=None,
            )
            bad_delta_line = {**baseline_answer(), "findings": [{"id": "N1", "lens": "break", "severity": "P1", "code": "BREAK_API_CHANGED",
                                                                 "path": "example.py", "line": 1, "message": "unchanged line", "evidence": "old_line = 1"}]}
            good_delta_line = {**baseline_answer(), "findings": [{"id": "N1", "lens": "break", "severity": "P1", "code": "BREAK_API_CHANGED",
                                                                  "path": "example.py", "line": 2, "message": "changed line", "evidence": "new_line = 2"}]}
            def exec_delta_unchanged(group, req):
                spool = req.log_dir / f"du-{group['channel']}"
                spool.mkdir()
                stdout = spool / "stdout.log"
                if group["channel"] == "codex":
                    stdout.write_text("", encoding="utf-8")
                    (spool / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": json.dumps(bad_delta_line)}), encoding="utf-8")
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)
                stdout.write_text(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": json.dumps(good_delta_line)}}) + "\n", encoding="utf-8")
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)
            probe_du = self._probe_for(groups, 0)
            raw_du, proof_du = review_channel.review_once(groups, probe_du, lambda p: delta_lenses.prompt(p), exec_delta_unchanged, channel_adapter.ExecRequest)
            self.assertEqual((proof_du["group_index"], json.loads(raw_du)), (1, good_delta_line))
            self.assertIn("delta 在未改旧行新增阻塞 finding", probe_du["fallback"][0]["reason"])

            for label, mode_body in (
                ("huge_int", huge_int_payload),
                ("bad_biz_coverage", json.dumps(bad_cov, ensure_ascii=False)),
                ("baseline_empty_coverage", json.dumps(empty_base, ensure_ascii=False)),
                ("arch_missing_basis", json.dumps(bad_arch, ensure_ascii=False)),
                ("codex_side_file_blocked", "retracted"),
            ):
                with self.subTest(guard=label):
                    def exec_guard(group, req, body=mode_body, case=label):
                        spool = req.log_dir / f"g-{case}-{group['channel']}"
                        spool.mkdir()
                        stdout = spool / "stdout.log"
                        if group["channel"] == "codex":
                            if case == "codex_side_file_blocked":
                                (req.log_dir / "lens-answer.json").write_text(answer_json, encoding="utf-8")
                            stdout.write_text("", encoding="utf-8")
                            (spool / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": body}), encoding="utf-8")
                            return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)
                        stdout.write_text(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": answer_json}}) + "\n", encoding="utf-8")
                        return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)

                    probe_g = self._probe_for(groups, 0)
                    raw_g, proof_g = review_channel.review_once(groups, probe_g, self._prompt, exec_guard, channel_adapter.ExecRequest)
                    self.assertEqual((proof_g["group_index"], json.loads(raw_g)), (1, answer))

            # Non-UTF-8 (UTF-16) raw bytes rejected before json.loads
            utf16_raw = answer_json.encode("utf-16")
            p_u16, diag_u16 = review_channel._extract_lenses(utf16_raw, strict_shape=True)
            self.assertIsNone(p_u16)
            self.assertIn("非 UTF-8", diag_u16)

            # Single-pass agy binding: modifying stdout.log after ChannelAdapter.execute does NOT change read_channel_outputs
            def replay_agy_bind(argv, *, cwd, prompt_file, stdout, stderr, timeout):
                text = json.loads(prompt_file.read_text(encoding="utf-8"))["message"]["content"]
                req_hash = re.search(r'"request_hash":"([a-f0-9]{64})"', text)[1]
                stderr.write_bytes(b"")
                stdout.write_text(json.dumps({"event": "result", "result": {
                    "status": "SUCCESS", "response": answer_json,
                    "structured_output": {"request_hash": req_hash, "state": "succeeded"},
                }}) + "\n", encoding="utf-8")
                return channel_adapter.ProcessResult(0)

            agy_res = channel_adapter.ChannelAdapter(runner=replay_agy_bind).execute(groups[1], channel_adapter.ExecRequest("agy-bind", "prompt", root, read_only=True))
            self.assertTrue(agy_res.ok)
            agy_res.stdout.write_text('{"event":"result","result":{"status":"SUCCESS","response":"TAMPERED"}}\n', encoding="utf-8")
            self.assertEqual(json.loads(channel_adapter.read_last_message("agy", agy_res, root=root)), answer)

            # Mid-scan OSError discards earlier draft; hardlinked stderr is never leaked into result_summary
            spool_io = root / "spool-io"
            spool_io.mkdir()
            st_io = spool_io / "stdout.log"
            st_io.write_text(json.dumps({"type": "assistant", "message": {"content": answer_json}}) + "\n", encoding="utf-8")
            def failing_records(*args, **kwargs):
                yield {"type": "assistant", "message": {"content": answer_json}}
                raise OSError("disk read failure mid-stream")
            with mock.patch.object(channel_adapter, "_records", failing_records):
                io_out = channel_adapter.read_channel_outputs("agy", channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=st_io), root=root)
            self.assertEqual(io_out[0][0], "stdout_read_error")

            secret = root.parent / f"hardlink-secret-{root.name}.txt"
            secret.write_text("TOP_SECRET_OUTSIDE\n", encoding="utf-8")
            self.addCleanup(lambda: secret.unlink(missing_ok=True))
            hl_stderr = spool_io / "stderr.log"
            os.link(secret, hl_stderr)
            summary_hl = channel_adapter.result_summary(channel_adapter.ExecResult(ok=False, terminal="failed", error="process_failed", exit_code=1, stderr=hl_stderr), root=root)
            self.assertNotIn("TOP_SECRET_OUTSIDE", summary_hl)

            # 4b) Inner escaped lone surrogate inside 3-lens object reports encoding_error (not 'lenses 缺少 []')
            surr_inner = '{"lenses":{"biz":{"coverage":[]},"break":{"diff":"d","callers":"c","boundaries":{"concurrency":{"status":"not-applicable","evidence":"e"},"exceptions":{"status":"not-applicable","evidence":"e"},"resources":{"status":"not-applicable","evidence":"e"}}},"arch":{"evidence":"\\ud800"}},"findings":[]}'
            p_s, diag_s = review_channel._extract_lenses(surr_inner.encode("utf-8"), strict_shape=True)
            self.assertIsNone(p_s)
            self.assertIn("encoding_error", diag_s)
            self.assertNotIn("lenses 缺少 []", diag_s)

            # 4c) Structurally incomplete 3-lens object (missing findings) triggers fallback to priority=2
            def exec_incomplete_primary(group, req):
                spool = req.log_dir / f"inc-{group['channel']}"
                spool.mkdir()
                stdout = spool / "stdout.log"
                if group["channel"] == "codex":
                    stdout.write_text("", encoding="utf-8")
                    (spool / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": json.dumps({"lenses": {"biz": {}, "break": {}, "arch": {}}})}), encoding="utf-8")
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout, request_hash="a" * 64)
                stdout.write_text(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": answer_json}}) + "\n", encoding="utf-8")
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)

            probe_inc = self._probe_for(groups, 0)
            raw_inc, proof_inc = review_channel.review_once(groups, probe_inc, self._prompt, exec_incomplete_primary, channel_adapter.ExecRequest)
            self.assertEqual((proof_inc["group_index"], json.loads(raw_inc)), (1, answer))
            self.assertIn("答案结构不合格", probe_inc["fallback"][0]["reason"])

            # 4d) Empty final assistant message clears earlier draft; receipt_hash mismatch rejected
            spool_e = root / "spool-empty"
            spool_e.mkdir()
            st_e = spool_e / "stdout.log"
            st_e.write_text(
                json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": answer_json}}) + "\n"
                + json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": ""}}) + "\n",
                encoding="utf-8",
            )
            self.assertEqual(channel_adapter.read_channel_outputs("codex", channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=st_e), root=root), ())
            st_ea = spool_e / "agy.log"
            st_ea.write_text(
                json.dumps({"type": "assistant", "message": {"content": answer_json}}) + "\n"
                + json.dumps({"type": "assistant", "message": {"content": ""}}) + "\n",
                encoding="utf-8",
            )
            self.assertEqual(channel_adapter.read_channel_outputs("agy", channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=st_ea), root=root), ())
            (spool_e / "output.json").write_text(json.dumps({"request_hash": "a" * 64, "result": answer_json}), encoding="utf-8")
            rcpt_bad = channel_adapter.read_channel_outputs("codex", channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=st_e, request_hash="a" * 64, receipt_hash="1" * 64), root=root)
            self.assertEqual(rcpt_bad[0][0], "output_file_receipt_mismatch")

            # 5) Mixed fixture primary + real agy backup still falls back to agy; pure fixture stays single-call even on ok=False
            mixed = [
                {"channel": "fake", "provider": "offline", "model": "fake-1", "effort": "high", "priority": 1, "timeout_s": 10, "project": str(root), "read_only": True},
                groups[1],
            ]
            mixed_probe = {"actual_group_index": 0, "actual_group": {"kind": "fixture", "provider": "offline", "model": "fake-1", "effort": "high", "priority": 1, "timeout_s": 10}}
            def exec_mixed(group, req):
                if group["channel"] == "fake":
                    return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0)
                spool = req.log_dir / "mix-agy"
                spool.mkdir()
                stdout = spool / "stdout.log"
                stdout.write_text(json.dumps({"event": "result", "result": {"status": "SUCCESS", "response": answer_json}}) + "\n", encoding="utf-8")
                return channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout)

            raw_m, proof_m = review_channel.review_once(mixed, mixed_probe, self._prompt, exec_mixed, channel_adapter.ExecRequest)
            self.assertEqual((proof_m["group_index"], json.loads(raw_m)), (1, answer))

            pure_fakes = [
                {"channel": "fake", "provider": "offline", "model": "fake-1", "effort": "high", "priority": 1, "timeout_s": 10, "project": str(root), "read_only": True},
                {"channel": "fake", "provider": "offline", "model": "fake-2", "effort": "high", "priority": 2, "timeout_s": 10, "project": str(root), "read_only": True},
            ]
            pure_probe = {"actual_group_index": 0, "actual_group": {"kind": "fixture", "provider": "offline", "model": "fake-1", "effort": "high", "priority": 1, "timeout_s": 10}}
            pure_calls = []
            with self.assertRaises(review_channel.review_lenses.LensError):
                review_channel.review_once(pure_fakes, pure_probe, self._prompt, lambda g, r: (pure_calls.append(g["model"]), channel_adapter.ExecResult(ok=False, terminal="failed", error="process_failed", exit_code=1))[1], channel_adapter.ExecRequest)
            self.assertEqual(pure_calls, ["fake-1"])

            # 6) Real ChannelAdapter probes fallback group into fallback_probes (original attempts untouched); refuses unavailable fallback
            with mock.patch.object(channel_adapter, "_default", channel_adapter.ChannelAdapter(fake_available=lambda g: g["model"] == "m1")):
                fakes = [
                    {"channel": "fake", "provider": "p1", "model": "m1", "effort": "high", "priority": 1, "timeout_s": 10, "project": str(root), "read_only": True},
                    {"channel": "fake", "provider": "p2", "model": "m2", "effort": "high", "priority": 2, "timeout_s": 10, "project": str(root), "read_only": True},
                ]
                fake_probe = {
                    "actual_group_index": 0, "attempts": [{"index": 0, "name": "group-1", "ok": True, "latency_ms": 0, "reason": ""}],
                    "actual_group": {"kind": "fake", "provider": "p1", "model": "m1", "effort": "high", "priority": 1, "timeout_s": 10},
                }
                with self.assertRaises(review_channel.review_lenses.LensError) as ctx_p:
                    review_channel.review_once(fakes, fake_probe, self._prompt, channel_adapter.execute, channel_adapter.ExecRequest)
                self.assertIn("回退探针失败", ctx_p.exception.detail)
                self.assertEqual(len(fake_probe["attempts"]), 1)
                self.assertEqual(len(fake_probe["fallback_probes"]), 1)
                self.assertFalse(fake_probe["fallback_probes"][0]["ok"])

            # 7) Truncated stdout discards prefix draft and reports stdout_truncated; '..' traversal & junction rejected
            spool_t = root / "spool-t"
            spool_t.mkdir()
            valid_prefix = json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": answer_json}}) + "\n"
            oversized_line = '{"type":"item.completed","pad":"' + ("x" * (channel_adapter._MAX_RECORD_BYTES + 32)) + '"}\n'
            user_msg = json.dumps({"type": "message", "role": "user", "content": answer_json}) + "\n"
            stdout_t = spool_t / "stdout.log"
            stdout_t.write_text(valid_prefix + user_msg + oversized_line, encoding="utf-8")
            res_t = channel_adapter.ExecResult(ok=True, terminal="succeeded", exit_code=0, stdout=stdout_t)
            outs_t = channel_adapter.read_channel_outputs("codex", res_t, root=root)
            self.assertEqual(outs_t[0][0], "stdout_truncated")

            outside = root.parent / f"outside-{root.name}.txt"
            outside.write_text(answer_json, encoding="utf-8")
            self.addCleanup(lambda: outside.unlink(missing_ok=True))
            self.assertIsNone(channel_adapter.read_bounded_file(outside, root=root))
            self.assertIsNone(channel_adapter.read_bounded_file(spool_t / ".." / ".." / outside.name, root=root))
            if os.name == "nt":
                junc = spool_t / "junc"
                victim_dir = root.parent / f"victim-{root.name}"
                victim_dir.mkdir(exist_ok=True)
                self.addCleanup(lambda: shutil.rmtree(victim_dir, ignore_errors=True))
                (victim_dir / "output.json").write_text(answer_json, encoding="utf-8")
                subprocess.run(["cmd", "/c", "mklink", "/J", str(junc), str(victim_dir)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                self.addCleanup(lambda: subprocess.run(["cmd", "/c", "rmdir", str(junc)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
                self.assertIsNone(channel_adapter.read_bounded_file(junc / "output.json", root=root))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
