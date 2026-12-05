"""AC-03/AC-04 收据：封套 11 字段、事件类型闭集、hash 复算与 payload 上限。

口径（``ledger_core#envelope_report``）：

- 封套 = ``ENVELOPE_KEYS`` 的 11 个字段逐条在场（与 ``verify_chain`` 同一闭集）；
- 类型闭集 = ``EVENT_TYPES`` 的全部类型（规模从常量取，不在实现里抄字面量）；
- hash = ``envelope_hash`` 复算，与链校验同源；
- payload 上限 = 规范化 JSON 的 UTF-8 字节数 ≤ 4096（4096 通过、4097 拒绝）；
- 非 JSON 安全值（``inf``/``nan``、孤立代理字符）是输入错误 → ``E_LEDGER_SCHEMA``，不得崩。
"""

from __future__ import annotations

import contextlib
import importlib
import inspect
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist.canonical import canonical_bytes
from codist.drawing_codes import OTHER_CODES
from codist.ledger_core import (
    ENVELOPE_KEYS,
    EVENT_TYPES,
    MAX_PAYLOAD_BYTES,
    EnvelopeError,
    LedgerError,
    envelope_hash,
    envelope_report,
)
from codist.ledger_store import Ledger
from tests.test_ledger_split import fixed_events, seed, write_events


FIXTURES = "tests/fixtures/ledger-payload"


def rehash(event: dict) -> dict:
    """用与链校验同源的 ``envelope_hash`` 重算封套哈希。"""
    event["hash"] = envelope_hash(event)
    return event


class LedgerSchemaTest(unittest.TestCase):
    def cli(self, *arguments: str) -> tuple[int, str, str]:
        main = importlib.import_module("codist.ledger").main
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(arguments))
        return code, out.getvalue(), err.getvalue()

    def assert_refused(self, code: int, out: str, err: str, expected: str) -> None:
        self.assertEqual(code, 2)
        self.assertEqual(out, "", "拒绝前不得输出成功消息")
        lines = err.splitlines()
        self.assertTrue(lines, "拒绝必须带码")
        prefix = f"{expected}: "
        self.assertTrue(lines[0].startswith(prefix), lines[0])
        self.assertTrue(lines[0][len(prefix):].strip(), "拒绝码后必须有详情")
        self.assertNotIn("Traceback", err)

    def write_raw_payload(self, root: Path, raw: str) -> None:
        """用原始 JSON 片段替换占位符，造出规范化/编码会失败的 payload。"""
        event = seed_events(1)[0]
        event["payload"] = {"value": "__VALUE__"}
        event["hash"] = "f" * 64
        text = json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        text = text.replace('"__VALUE__"', raw)
        path = Ledger(root).path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8") + b"\n")

    # ---------------------------------------------------------------- 正向

    def test_report_counts_come_from_the_closed_sets(self) -> None:
        report = envelope_report(seed_events(3))
        self.assertEqual(
            report,
            {"field_count": 11, "type_count": len(EVENT_TYPES), "event_count": 3},
        )
        self.assertEqual(report["field_count"], len(ENVELOPE_KEYS))
        self.assertEqual(report["type_count"], len(EVENT_TYPES))

    def test_schema_mode_reads_every_segment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seed(root, split=True)  # 2 条归档 + 1 条当前段
            code, out, err = self.cli("verify", "--schema", "--root", str(root))
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(
                out.splitlines(), [f"封套 11 字段 / {len(EVENT_TYPES)} 类 / 3 事件"]
            )

    # ---------------------------------------------------------------- 四种坏输入

    def test_missing_envelope_field_is_refused(self) -> None:
        event = seed_events(1)[0]
        del event["cause_seq"]
        with self.assertRaises(EnvelopeError) as caught:
            envelope_report([event])
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self.assertIn("封套字段不完整", caught.exception.detail)

        code, out, err = self.cli("verify", "--schema", "--root", f"{FIXTURES}/bad-envelope")
        self.assert_refused(code, out, err, "E_LEDGER_SCHEMA")

    def test_unknown_type_is_refused(self) -> None:
        event = rehash(dict(seed_events(1)[0], type="ledger.invented"))
        with self.assertRaises(EnvelopeError) as caught:
            envelope_report([event])
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self.assertIn("类型未登记", caught.exception.detail)

        with tempfile.TemporaryDirectory() as tmp:
            write_events(Ledger(tmp).path, [event])
            code, out, err = self.cli("verify", "--schema", "--root", tmp)
            self.assert_refused(code, out, err, "E_LEDGER_SCHEMA")

    def test_hash_that_does_not_recompute_is_refused(self) -> None:
        def tampered_event() -> dict:
            event = seed_events(1)[0]
            event["payload"]["title"] = "改了内容但保留原 hash"
            return event

        event = tampered_event()
        with self.assertRaises(EnvelopeError) as caught:
            envelope_report([event])
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self.assertIn("hash 无法从 prev_hash 复算", caught.exception.detail)
        # 同源复算后立刻放行：拒绝的是"哈希对不上"，不是"事件内容不同"。
        self.assertEqual(envelope_report([rehash(event)])["event_count"], 1)

        with tempfile.TemporaryDirectory() as tmp:
            write_events(Ledger(tmp).path, [tampered_event()])
            code, out, err = self.cli("verify", "--schema", "--root", tmp)
            self.assert_refused(code, out, err, "E_LEDGER_SCHEMA")

    def test_payload_limit_is_measured_in_canonical_utf8_bytes(self) -> None:
        event = seed_events(1)[0]
        overhead = len(canonical_bytes({"text": ""}))
        padding = MAX_PAYLOAD_BYTES - overhead
        event["payload"] = {"text": "x" * padding}
        rehash(event)
        self.assertEqual(len(canonical_bytes(event["payload"])), MAX_PAYLOAD_BYTES)
        self.assertEqual(envelope_report([event])["event_count"], 1)

        event["payload"] = {"text": "x" * (padding + 1)}
        rehash(event)
        self.assertEqual(len(canonical_bytes(event["payload"])), MAX_PAYLOAD_BYTES + 1)
        with self.assertRaises(EnvelopeError) as caught:
            envelope_report([event])
        self.assertEqual(caught.exception.code, "E_PAYLOAD_TOO_LARGE")

    def test_oversize_fixture_is_refused_by_payload_mode(self) -> None:
        code, out, err = self.cli(
            "verify", "--payload-limit", "--root", f"{FIXTURES}/oversize"
        )
        self.assert_refused(code, out, err, "E_PAYLOAD_TOO_LARGE")

    def test_infinite_number_is_a_coded_refusal_not_a_crash(self) -> None:
        """`1e400` 解析成 inf：规范化的 allow_nan=False 抛 ValueError，必须归为 E_LEDGER_SCHEMA。"""
        self.assert_non_json_safe_value("1e400")

    def test_lone_surrogate_is_a_coded_refusal_not_a_crash(self) -> None:
        """JSON 转义的孤立代理字符在 UTF-8 编码时失败，必须归为 E_LEDGER_SCHEMA。"""
        self.assert_non_json_safe_value('"\\ud800"')

    def assert_non_json_safe_value(self, raw: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.write_raw_payload(root, raw)
            for mode in ("--schema", "--payload-limit"):
                with self.subTest(mode=mode):
                    code, out, err = self.cli("verify", mode, "--root", str(root))
                    self.assert_refused(code, out, err, "E_LEDGER_SCHEMA")
            # 既有 --full 口径不变：同一份坏值仍是链校验拒绝，不是崩溃，也不是封套码。
            code, out, err = self.cli("verify", "--full", "--root", str(root))
            self.assertEqual(code, 2, err)
            self.assertEqual(out, "")
            self.assertNotIn("Traceback", err)
            self.assertTrue(err.splitlines()[0].startswith("E_SEGMENT_TAMPERED: "), err)

    # ---------------------------------------------------------------- 只读与纯函数

    def test_schema_mode_does_not_trust_the_head_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected = seed(root, split=True)
            ledger = Ledger(root)
            head = json.loads(ledger.head_path.read_bytes())
            head["last_seq"] = 1
            head["last_hash"] = "f" * 64
            ledger.head_path.write_bytes(canonical_bytes(head) + b"\n")

            # 全量校验认得出缓存坏了；封套子模式仍按全部段报真实条数。
            with self.assertRaises(LedgerError) as caught:
                ledger.verify()
            self.assertEqual(caught.exception.code, "E_HEAD_MISMATCH")
            code, out, err = self.cli("verify", "--schema", "--root", str(root))
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(
                out.splitlines(),
                [f"封套 11 字段 / {len(EVENT_TYPES)} 类 / {len(expected)} 事件"],
            )

    def test_report_is_pure_and_takes_only_events(self) -> None:
        signature = inspect.signature(envelope_report)
        self.assertEqual(list(signature.parameters), ["events"])
        with mock.patch("builtins.open", side_effect=AssertionError("纯函数不得打开文件")), \
                mock.patch.object(Path, "read_text", side_effect=AssertionError("纯函数不得读文件")):
            self.assertEqual(envelope_report(seed_events(2))["event_count"], 2)
        with self.assertRaises(TypeError):
            envelope_report(seed_events(1), root=".")  # type: ignore[call-arg]

    def test_envelope_codes_are_registered_with_owner_t09(self) -> None:
        for name in ("E_LEDGER_SCHEMA", "E_PAYLOAD_TOO_LARGE"):
            with self.subTest(code=name):
                self.assertEqual(OTHER_CODES[name]["owner"], "T09")
                self.assertTrue(OTHER_CODES[name]["fix"].strip())


def seed_events(count: int) -> list[dict]:
    """固定事件（与 T01 夹具同源），不读写文件系统。"""
    return fixed_events(count)


if __name__ == "__main__":
    unittest.main()
