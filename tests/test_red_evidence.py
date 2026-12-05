"""Offline tests for the red-step evidence verifier (worker_receipt._parse_red_records / _verify_red_evidence).

契约来源：派工提示只声明 ``run/<run_id>/gate-results.json`` 为机器记录，``report.md`` 的证据表列序
由施工方自定。所以消费者必须按“形状”找单元格，不得假定列位置；也不得要求仓库里没有任何生产者的
``actual_exit:`` 尾行或 ``run/gates.log`` 行作为存在性前提。
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path

from codist import worker_receipt

RED_BYTES = b"FAIL: test_dry_run_at_after_registration_is_blocked\nRan 1 test in 0.165s\nFAILED (failures=6)\n"
SHA = hashlib.sha256(RED_BYTES).hexdigest()
OTHER_SHA = "0" * 64
GATE = {"id": "C-01", "cmd": "py -m unittest tests.test_red_evidence.Demo.test_red", "expect_exit": 1}


class Fixture(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.task = "DRW-9001/T01"
        self.run_rel = "dispatch/DRW-9001/T01/run/17-red.out"
        self.bundle = "dispatch/DRW-9001/T01/code-bundle.json"
        self._write(self.run_rel, RED_BYTES)
        self._write("src/codist/demo.py", b"x = 1\n")
        self._later("src/codist/demo.py")
        self._write(self.bundle, json.dumps({"changed": ["src/codist/demo.py"]}).encode("utf-8"))

    def _write(self, rel: str, raw: bytes) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def _later(self, rel: str) -> None:
        """把实现文件的时间戳推到红证据之后，模拟“先红后绿”。"""
        stamp = (self.root / self.run_rel).stat().st_mtime_ns + 10**12
        os.utime(self.root / rel, ns=(stamp, stamp))

    def _report(self, body: str) -> None:
        self._write(f"dispatch/{self.task}/report.md", f"STATUS: done\n\n{body}\n".encode("utf-8"))

    def receipt(self, *, cmd: str | None = None, exit_code: int = 1, sha: str = SHA) -> dict:
        return {"cmd": cmd or GATE["cmd"], "exit_code": exit_code, "output_sha256": sha}

    def verify(self, **kwargs: object):
        return worker_receipt._verify_red_evidence(
            self.root, self.task, GATE, self.bundle, kwargs.pop("receipt", self.receipt()), **kwargs
        )


class RowShape(Fixture):
    def test_six_column_row_in_use_is_accepted(self) -> None:
        self._report(
            f"| C-01 | red | `1` | `gate-C-01.out` | `run/17-red.out` | `{SHA}` |"
        )
        self.assertEqual(self.verify(), ((self.run_rel, SHA), None))

    def test_four_column_row_is_accepted(self) -> None:
        self._report(f"| C-01 | `run/17-red.out` | `1` | `{SHA}` |")
        self.assertEqual(self.verify(), ((self.run_rel, SHA), None))

    def test_row_without_out_cell_is_malformed(self) -> None:
        self._report(f"| C-01 | red | `1` | `{SHA}` |")
        self.assertEqual(self.verify(), (None, "malformed report.md red evidence row for C-01"))

    def test_row_with_two_out_cells_is_malformed(self) -> None:
        self._report(f"| C-01 | `run/17-red.out` | `run/18-red.out` | `1` | `{SHA}` |")
        self.assertEqual(self.verify(), (None, "malformed report.md red evidence row for C-01"))

    def test_row_of_another_gate_does_not_count(self) -> None:
        self._report(f"| C-99 | `run/17-red.out` | `1` | `{SHA}` |")
        self.assertEqual(self.verify(), (None, "missing historical failure record for C-01 in report.md"))


class Contradictions(Fixture):
    def test_expect_exit_zero_is_rejected(self) -> None:
        gate = dict(GATE, expect_exit=0)
        self._report(f"| C-01 | `run/17-red.out` | `1` | `{SHA}` |")
        self.assertEqual(
            worker_receipt._verify_red_evidence(self.root, self.task, gate, self.bundle, self.receipt(exit_code=0)),
            (None, "red step C-01 requires non-zero expect_exit"),
        )

    def test_receipt_exit_mismatch_is_rejected(self) -> None:
        self._report(f"| C-01 | `run/17-red.out` | `1` | `{SHA}` |")
        self.assertEqual(
            self.verify(receipt=self.receipt(exit_code=0)),
            (None, "missing or mismatched worker receipt entry for red gate C-01"),
        )

    def test_report_exit_mismatch_is_rejected(self) -> None:
        self._report(f"| C-01 | `run/17-red.out` | `0` | `{SHA}` |")
        self.assertEqual(self.verify(), (None, "red evidence exit code mismatch for C-01"))

    def test_sha_mismatch_with_receipt_is_rejected(self) -> None:
        self._report(f"| C-01 | `run/17-red.out` | `1` | `{SHA}` |")
        self.assertEqual(
            self.verify(receipt=self.receipt(sha=OTHER_SHA)),
            (None, "red evidence hash differs from worker receipt for C-01"),
        )

    def test_file_bytes_must_match_the_declared_sha(self) -> None:
        self._report(f"| C-01 | `run/17-red.out` | `1` | `{SHA}` |")
        self._write(self.run_rel, b"tampered\n")
        self.assertEqual(self.verify(), (None, f"red evidence hash mismatch for {self.run_rel}"))

    def test_missing_evidence_file_is_rejected(self) -> None:
        self._report(f"| C-01 | `run/17-red.out` | `1` | `{SHA}` |")
        (self.root / self.run_rel).unlink()
        self.assertEqual(self.verify(), (None, f"missing or unreadable red evidence file: {self.run_rel}"))

    def test_red_not_older_than_implementation_is_rejected(self) -> None:
        self._report(f"| C-01 | `run/17-red.out` | `1` | `{SHA}` |")
        stamp = (self.root / "src/codist/demo.py").stat().st_mtime_ns
        os.utime(self.root / self.run_rel, ns=(stamp, stamp))
        self.assertEqual(self.verify(), (None, f"red evidence {self.run_rel} is not older than implementation"))


class OptionalLog(Fixture):
    def test_gates_log_line_corrobates_an_accepted_row(self) -> None:
        self._report(f"| C-01 | `run/17-red.out` | `1` | `{SHA}` |")
        self._write(
            f"dispatch/{self.task}/run/gates.log",
            f"- 17: C-01 | out=run/17-red.out sha256={SHA} | exit=1\n".encode("utf-8"),
        )
        self.assertEqual(self.verify(), ((self.run_rel, SHA), None))

    def test_gates_log_disagreement_is_rejected(self) -> None:
        self._report(f"| C-01 | `run/17-red.out` | `1` | `{SHA}` |")
        self._write(
            f"dispatch/{self.task}/run/gates.log",
            f"- 17: C-01 | out=run/17-red.out sha256={OTHER_SHA} | exit=1\n".encode("utf-8"),
        )
        self.assertEqual(self.verify(), (None, "conflicting red evidence records for C-01"))


if __name__ == "__main__":
    unittest.main()
