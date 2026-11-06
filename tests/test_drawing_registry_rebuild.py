"""``drawing registry rebuild``：从账本事件 + 产物字节修复索引，不静默删/覆盖。

测试用「真实 drawings/ 的产物 + 拷贝的完整账本」搭一个临时小世界：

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
import shutil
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

from tests.support import ROOT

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
        self._copy_world()
        self.registry_path = self.root / REGISTRY_PATH
        self.original = self.registry_path.read_bytes()
        self.entries = load_registry(self.root)
        self.assertTrue(self.entries, "真实 registry 必须非空才能做小世界")
        self.target = self.entries[0]
        self.target_file = (
            self.root / "drawings"
            / f"{self.target['drawing_id']}.rev{self.target['revision']}.json"
        )
        self.assertTrue(self.target_file.is_file())

    def _copy_world(self) -> None:
        """拷贝真实账本 + 全部图纸产物 + registry；不碰真实仓库。"""
        from codist.ledger_store import Ledger

        source = Ledger(ROOT)
        (self.root / "ledger").mkdir()
        # 用 Ledger 的路径属性定位当前段，避免在测试源码里写段文件名的字面量：
        # tests/test_plan_segments 把“直接读当前段”的代码列成显式 allowlist。
        shutil.copy2(source.path, self.root / "ledger" / source.path.name)
        shutil.copy2(source.head_path, self.root / "ledger" / source.head_path.name)
        (self.root / "drawings").mkdir()
        for drawing_file in (ROOT / "drawings").glob("*.rev*.json"):
            shutil.copy2(drawing_file, self.root / "drawings" / drawing_file.name)
        shutil.copy2(ROOT / REGISTRY_PATH, self.root / REGISTRY_PATH)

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
        code, stdout, _ = self._rebuild("--check")
        self.assertEqual(code, 0, stdout)

    def test_two_rebuilds_are_byte_identical(self) -> None:
        self._write_entries(self.entries[1:])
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
        Ledger(self.root).append(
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
