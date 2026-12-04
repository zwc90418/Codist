"""``drawing registry rebuild``：从账本事件 + 产物字节修复索引，不静默删/覆盖。

测试使用临时项目与走过真实注册入口的图纸：

- 删条目 → 默认 rebuild 恢复，两次重建字节相同；
- 改条目值 → ``E_REGISTRY_DRIFT``，默认不写盘；
- 多一条孤儿 → ``E_REGISTRY_ORPHAN``，默认不删；
- 删产物 → ``E_REGISTRY_ARTIFACT``，默认不写；
- ``--check`` 只读、有漂移退 3；
- 真实仓库 ``--check`` 退 0 且一个字节都不动。
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from codist import drawing
from codist.drawing_registry import REGISTRY_PATH, load_registry, registry_bytes
from codist.ledger_store import Ledger

from tests import change_support
from tests.support import ROOT
from tests.registration_support import fixture_append

#: 持锁子进程：拿到写者锁后写一个标记文件，再睡到父进程终止它。
LOCK_CHILD = """
import sys
import time
from pathlib import Path

from codist.ledger_store import Ledger

with Ledger(sys.argv[1]).locked():
    Path(sys.argv[2]).write_text("locked", encoding="utf-8")
    time.sleep(60.0)
"""


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = drawing.main(argv)
    return code, out.getvalue(), err.getvalue()


class RegistryRebuildTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        prd = change_support.seed_project(self.root)
        first = change_support.register(self.root, change_support.base_block(prd))
        other = change_support.register(self.root, change_support.foreign_block(prd, "DRW-9998"))
        candidate = change_support.write_candidate(self.root, change_support.repair_candidate(first))
        self.assertEqual(drawing.amend_file(candidate, root=self.root, reason="repair", of=1), [])
        self.registry_path = self.root / REGISTRY_PATH
        self.original = self.registry_path.read_bytes()
        self.entries = load_registry(self.root)
        self.assertTrue(self.entries, "图纸注册应写出索引")
        self.assertEqual([(entry["drawing_id"], entry["revision"]) for entry in self.entries],
                         [(first["drawing_id"], 1), (other["drawing_id"], 1), (first["drawing_id"], 2)])
        self.target = self.entries[1]
        self.target_file = (
            self.root / "drawings"
            / f"{self.target['drawing_id']}.rev{self.target['revision']}.json"
        )
        self.assertTrue(self.target_file.is_file())

    def _write_entries(self, entries: list[dict]) -> None:
        self.registry_path.write_bytes(registry_bytes(entries))

    def _rebuild(self, *extra: str) -> tuple[int, str, str]:
        return _run(["registry", "rebuild", "--root", str(self.root), *extra])

    def _env(self) -> dict[str, str]:
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        env["PYTHONPATH"] = str(ROOT / "src")
        return env

    @contextlib.contextmanager
    def _locked_by_child(self):
        """起一个真进程持写者锁，父进程只能拿到 ``LedgerBusy``。"""
        marker = self.root / "locked.marker"
        proc = subprocess.Popen(
            [sys.executable, "-c", LOCK_CHILD, str(self.root), str(marker)],
            cwd=ROOT,
            env=self._env(),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        try:
            deadline = time.monotonic() + 10.0
            while time.monotonic() < deadline:
                if marker.exists():
                    break
                if proc.poll() is not None:
                    stderr = proc.stderr.read() if proc.stderr is not None else ""
                    self.fail(f"持锁子进程提前退出：{stderr!r}")
                time.sleep(0.05)
            else:
                self.fail("持锁子进程 10s 内没有拿到锁")
            yield proc
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=10.0)
            except subprocess.TimeoutExpired:  # pragma: no cover - 正常不会
                proc.kill()
                proc.wait(timeout=10.0)
            if proc.stderr is not None:
                proc.stderr.close()

    # ---------------------------------------------------------------- 恢复

    def test_rebuild_restores_a_missing_entry(self) -> None:
        missing = [
            entry for entry in self.entries
            if (entry["drawing_id"], entry["revision"])
            != (self.target["drawing_id"], self.target["revision"])
        ]
        self._write_entries(missing)
        self.assertEqual(load_registry(self.root), [self.entries[0], self.entries[2]])

        code, stdout, _ = self._rebuild("--check")
        self.assertEqual(code, 3)
        self.assertIn("E_REGISTRY_DRIFT", stdout)
        self.assertFalse(
            load_registry(self.root) == self.entries,
            "--check 不得写盘",
        )

        code, _, stderr = self._rebuild()
        self.assertEqual(code, 0, stderr)
        self.assertEqual(self.registry_path.read_bytes(), self.original)
        self.assertEqual(load_registry(self.root), self.entries)
        code, stdout, _ = self._rebuild("--check")
        self.assertEqual(code, 0, stdout)

    def test_two_rebuilds_are_byte_identical(self) -> None:
        self._write_entries([self.entries[0], self.entries[2]])
        self.assertEqual(self._rebuild()[0], 0)
        first = self.registry_path.read_bytes()
        self.assertEqual(self._rebuild()[0], 0)
        second = self.registry_path.read_bytes()
        self.assertEqual(first, second)
        self.assertEqual(first, self.original)

    # ---------------------------------------------------------------- 并发

    def test_default_rebuild_holds_the_writer_lock(self) -> None:
        real = Ledger.locked
        calls: list[object] = []

        @contextlib.contextmanager
        def spy(instance):
            calls.append(instance)
            with real(instance):
                yield

        with mock.patch.object(Ledger, "locked", spy):
            code, _, stderr = self._rebuild()
        self.assertEqual(code, 0, stderr)
        self.assertEqual(len(calls), 1, "默认 rebuild 必须在写者锁内完成读—核—写")

    def test_check_does_not_take_the_writer_lock(self) -> None:
        real = Ledger.locked
        calls: list[object] = []

        @contextlib.contextmanager
        def spy(instance):
            calls.append(instance)
            with real(instance):
                yield

        with mock.patch.object(Ledger, "locked", spy):
            code, _, stderr = self._rebuild("--check")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(calls, [], "--check 只读，不抢写者锁")

    def test_concurrent_registration_is_not_dropped(self) -> None:
        before = self.registry_path.read_bytes()
        with self._locked_by_child():
            code, _, stderr = self._rebuild()
        self.assertEqual(code, 4, stderr)
        self.assertEqual(self.registry_path.read_bytes(), before)

    # ---------------------------------------------------------------- 漂移

    def test_value_drift_is_reported_and_not_overwritten(self) -> None:
        drifted = [dict(entry) for entry in self.entries]
        drifted[0]["drawing_hash"] = "0" * 64
        self._write_entries(drifted)
        before = self.registry_path.read_bytes()

        code, stdout, _ = self._rebuild()
        self.assertEqual(code, 3)
        self.assertIn("E_REGISTRY_DRIFT", stdout)
        self.assertEqual(self.registry_path.read_bytes(), before, "rebuild 不得静默覆盖")

        code, stdout, _ = self._rebuild("--check")
        self.assertEqual(code, 3)
        self.assertIn("E_REGISTRY_DRIFT", stdout)

    def test_orphan_entry_is_reported_and_not_deleted(self) -> None:
        orphan = {
            "drawing_id": "DRW-9999",
            "revision": 1,
            "drawing_hash": "f" * 64,
            "prd_hash": "e" * 64,
            "at": "2026-11-06T00:00:00.000Z",
        }
        self._write_entries(self.entries + [orphan])
        before = self.registry_path.read_bytes()

        code, stdout, _ = self._rebuild()
        self.assertEqual(code, 3)
        self.assertIn("E_REGISTRY_ORPHAN", stdout)
        self.assertEqual(self.registry_path.read_bytes(), before)

    def test_missing_artifact_is_reported_and_not_rebuilt(self) -> None:
        self.target_file.unlink()
        before = self.registry_path.read_bytes()

        code, stdout, _ = self._rebuild()
        self.assertEqual(code, 3)
        self.assertIn("E_REGISTRY_ARTIFACT", stdout)
        self.assertEqual(self.registry_path.read_bytes(), before)
        self.assertFalse(self.target_file.exists(), "rebuild 不伪造产物")

    def test_tampered_artifact_is_reported(self) -> None:
        # 只改一个字节：字节 sha256 对不上事件 payload.json_hash。
        raw = bytearray(self.target_file.read_bytes())
        raw[-2] = raw[-2] ^ 0x01
        self.target_file.write_bytes(bytes(raw))
        before = self.registry_path.read_bytes()

        code, stdout, _ = self._rebuild()
        self.assertEqual(code, 3)
        self.assertIn("E_REGISTRY_ARTIFACT", stdout)
        self.assertEqual(self.registry_path.read_bytes(), before)

    def test_duplicate_event_with_conflicting_prd_hash_is_drift(self) -> None:
        """同 (id, rev) 的重复事件只差 prd.hash：不能只比 drawing/json 哈希就放过。"""
        events = Ledger(self.root).verified_events()
        source = next(item for item in events if item["type"] == "drawing.validated")
        payload = copy.deepcopy(source["payload"])
        payload["prd"]["hash"] = "f" * 64
        fixture_append(Ledger(self.root),
            "drawing.validated",
            {"role": "validator", "id": "codist.drawing"},
            {"kind": "drawing", "id": payload["drawing_id"], "rev": payload["revision"]},
            payload,
        )
        before = self.registry_path.read_bytes()

        code, stdout, _ = self._rebuild()
        self.assertEqual(code, 3)
        self.assertIn("E_REGISTRY_DRIFT", stdout)
        self.assertEqual(self.registry_path.read_bytes(), before)

    # ---------------------------------------------------------------- JSON 与真实仓库

    def test_check_json_reports_entries_and_ok(self) -> None:
        code, stdout, _ = self._rebuild("--check", "--json")
        self.assertEqual(code, 0)
        report = json.loads(stdout)
        self.assertTrue(report["ok"])
        self.assertTrue(report["check"])
        self.assertEqual(report["entries"], len(self.entries))
        self.assertEqual(report["findings"], [])

    def test_check_json_reports_byte_only_drift(self) -> None:
        """只差空白/顺序时没有逐条差异，JSON 也必须给出 E_REGISTRY_DRIFT。"""
        self.registry_path.write_bytes(self.registry_path.read_bytes() + b" ")
        code, stdout, _ = self._rebuild("--check", "--json")
        self.assertEqual(code, 3)
        report = json.loads(stdout)
        self.assertFalse(report["ok"])
        self.assertIn(
            "E_REGISTRY_DRIFT",
            [item["code"] for item in report["findings"]],
        )

    def test_real_repository_check_is_zero_and_read_only(self) -> None:
        path = ROOT / REGISTRY_PATH
        before = path.read_bytes()
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = drawing.main(["registry", "rebuild", "--check", "--root", str(ROOT)])
        self.assertEqual(code, 0, out.getvalue() + err.getvalue())
        self.assertEqual(path.read_bytes(), before, "--check 必须全程只读")


if __name__ == "__main__":
    unittest.main()
