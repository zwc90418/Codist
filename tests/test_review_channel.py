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
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist.code_registry import KNOWN_REJECT_CODES
from codist import channel_adapter, review, review_channel
from codist.ledger_store import Ledger
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.support import ROOT
from tests.test_worker_contract import _code_bundle_fixture

FIXTURES = ROOT / "tests" / "fixtures" / "review-channel"
ARTIFACT = "tests/fixtures/review-channel/drawing.md"
ARTIFACT_HASH = hashlib.sha256((ROOT / ARTIFACT).read_bytes()).hexdigest()
PROMPT = ROOT / "src" / "codist" / "prompts" / "review.md"
FAILED_GLOB = "*" + review_channel.FAILED_SUFFIX
SEED_AT = "2026-11-14T10:00:00+08:00"


def _call(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = review.main(argv)
    return code, out.getvalue(), err.getvalue()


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


def _probe(root: Path) -> dict:
    return review_channel.probe(
        known_codes=KNOWN_REJECT_CODES,
        root=str(root), type="drawing", artifact=ARTIFACT, artifact_hash=ARTIFACT_HASH,
    )


def _reuse(root: Path, type_value: str = "drawing") -> dict:
    return review_channel.reuse(
        known_codes=KNOWN_REJECT_CODES,
        root=str(root), type=type_value, artifact=ARTIFACT, artifact_hash=ARTIFACT_HASH,
    )


def _reports(root: Path) -> list[Path]:
    directory = root / review_channel.REPORT_DIR
    return sorted(directory.glob("*.report.md")) if directory.is_dir() else []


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


def _report_channel(report: Path) -> dict:
    text = report.read_text(encoding="utf-8")
    marker = "```json\n"
    start = text.index(marker) + len(marker)
    end = text.index("\n```", start)
    return json.loads(text[start:end])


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
    def copy_fixture(self, name: str) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / name
        shutil.copytree(FIXTURES / name, root)
        return root


class Channel(_TempFixture):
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

        result = _probe(root)
        self.assertTrue(result["ok"], result)
        payload = result["payload"]
        self.assertEqual(payload["actual_group"]["name"], "c2")
        self.assertEqual(payload["actual_group_index"], 1)
        self.assertEqual([item["name"] for item in payload["attempts"]], ["c1", "c2"])
        self.assertEqual(payload["prompt_sha256"], hashlib.sha256(PROMPT.read_bytes()).hexdigest())

        before_reports = set(_reports(root))
        code, _out, err = _call([
            "run", "--type", "drawing", "--artifact", _artifact_arg(),
            "--root", str(root),
        ])
        self.assertEqual(code, 0, err)
        reports = sorted(set(_reports(root)) - before_reports)
        self.assertEqual(len(reports), 1, reports)
        channel = _report_channel(reports[0])
        self.assertEqual(channel["probe"]["actual_group"]["name"], "c2")
        self.assertEqual(
            channel["probe"]["prompt_sha256"],
            hashlib.sha256(PROMPT.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            channel["probe"]["config_sha256"], channel["reuse"]["config_sha256"],
        )
        self.assertEqual(
            channel["probe"]["probe_sha256"], channel["reuse"]["probe_sha256"],
        )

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
        before_reports = set(_reports(ok_root))
        code, _out, err = _call([
            "run", "--type", "drawing", "--artifact", _artifact_arg(),
            "--root", str(ok_root),
        ])
        self.assertEqual(code, 0, err)
        new_reports = sorted(set(_reports(ok_root)) - before_reports)
        self.assertEqual(len(new_reports), 1, new_reports)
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
    def test_c3_code_review_reuses_config(self) -> None:
        """AC-28/c3：代码评审复用制品评审的同一份配置与探针摘要；漂移即拒。"""
        root = FIXTURES / "reuse-config"
        code = _reuse(root, "code")
        drawing = _reuse(root, "drawing")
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

        # W-04 的字段类型面：priority 是字符串 → E_TYPE_MISMATCH（由 reuse 判）。
        typed = _reuse(FIXTURES / "config-type")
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
            with mock.patch.object(channel_adapter, "_default", adapter):
                code, _out, err = _call([
                    "run", "--type", type_value, "--artifact",
                    _code_artifact_arg(root) if type_value == "code" else _artifact_arg(),
                    "--root", str(root),
                ])
            self.assertEqual(code, 0, err)
            # 不按文件名排序取“最后一份”（内容哈希后缀不代表生成顺序）：
            # 只认本轮新增的那一份，并核它的 type 头，避免两轮比较同一份报告。
            added = set(_reports(root)) - before
            self.assertEqual(len(added), 1, (type_value, sorted(added)))
            path = added.pop()
            self.assertIn(f"- type: {type_value}", path.read_text(encoding="utf-8"))
            reports[type_value] = (path, _report_channel(path))
        self.assertNotEqual(reports["code"][0], reports["drawing"][0])
        code_report, drawing_report = reports["code"][1], reports["drawing"][1]
        for left, right in (
            (code_report["probe"], drawing_report["probe"]),
            (code_report["reuse"], drawing_report["reuse"]),
        ):
            for key in ("config_sha256", "probe_sha256", "prompt_sha256"):
                self.assertEqual(left[key], right[key])
        self.assertIs(code_report["reuse"]["shared"], True)
        self.assertIs(code_report["reuse"]["dedicated_config"], False)
        self.assertIs(drawing_report["reuse"]["shared"], True)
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
                refused = _reuse(root)
                self.assertFalse(refused["ok"], refused)
                self.assertEqual(refused["code"], "E_FIELD_OUT_OF_RANGE")
                self.assertIn("budget", refused["message"])

        root = self.copy_fixture("ok")
        data = json.loads(
            (root / review_channel.CONFIG_NAME).read_text(encoding="utf-8")
        )
        data["budget"] = {"max_attempts": 6, "max_wall_s": 900}
        _write_json(root / review_channel.CONFIG_NAME, data)
        self.assertTrue(_reuse(root)["ok"])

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
        root = FIXTURES / "config-type"
        code, _out, err = _call([
            "run", "--type", "drawing", "--artifact", _artifact_arg(),
            "--root", str(root),
        ])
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


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
