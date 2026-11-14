"""AC-152 / REQ-127：``codist.review`` 唯一入口、type 闭集与能力表（DRW-0016/T07）。

四个 case 各是一条**真断言**（PRD rev31 的 AC-152；方法名就是 ``test_c1``…``test_c4``，
不带后缀）：

- ``test_c1``：``type=custom`` 报不支持且非零退出，不落到默认 type；
- ``test_c2``：四个合法 type 都能进入检查，且 ``run``/``tick`` 的消费形状符合
  DRW-0019 rev4 §4.1（``--type/--artifact/--root``；``--artifact`` 不从 root 解析）；
- ``test_c3``：评审过程写制品/账本被拒，越权角色被拒，能力表只在一处判定；
- ``test_c4``：skill 里出现的命令经 doctor 的真实 parser 全部存在（无 ``SKILL_DRIFT``），
  七个子命令也逐个可解析。

本文件只断言，不伪造：没有 skipTest、没有空断言。
"""

from __future__ import annotations

import contextlib
import hashlib
import inspect
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest import mock

from codist import (
    arch_schema, doctor, review, review_checks, review_model, review_rubric,
    review_schema, review_store,
)
from codist.canonical import canonical_bytes, prd_hash
from codist.ledger_store import Ledger
from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "review"
DRAWING_ARTIFACT = "tests/fixtures/review/drawing/DRW-9901.md"
READONLY_ARTIFACT = "tests/fixtures/review/readonly/PRD-9901.md"


def _call(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = review.main(argv)
    return code, out.getvalue(), err.getvalue()


def _snapshot(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


class ReviewEntry(unittest.TestCase):
    def test_c1(self) -> None:
        """c1：type=custom 报不支持并非零退出；未知值也不落到默认 type。"""
        code, _out, err = _call([
            "check", "--type", "custom", "--root", str(FIXTURES / "custom"),
        ])
        self.assertEqual(code, 2, err)
        first = err.splitlines()[0]
        self.assertTrue(first.startswith("E_FIELD_OUT_OF_RANGE: "), first)
        self.assertIn("custom", err)
        self.assertIn("不支持", err)
        # 判据本身在 review_schema：custom 与未知值都不是受支持 type，空值也不默认。
        self.assertFalse(review_schema.is_supported_type("custom"))
        self.assertTrue(review_schema.check_type("custom"))
        self.assertTrue(review_schema.check_type(""))
        self.assertTrue(review_schema.check_type("code"))
        # run 与 check 共用同一条 type 判据：custom 在读制品/导入通道之前就被拒。
        code, _out, err = _call([
            "run", "--type", "custom", "--artifact", DRAWING_ARTIFACT,
            "--root", str(FIXTURES / "drawing"),
        ])
        self.assertEqual(code, 2, err)
        self.assertIn("custom", err)
        self.assertNotIn("review_channel", err)

    def test_c2(self) -> None:
        """c2：prd / arch / milestones / drawing 四个合法 type 都进入检查。"""
        # 用合同原文的四个字面值驱动验收，再用实现常量交叉核对（不自我循环）。
        contract_types = ("prd", "arch", "milestones", "drawing")
        self.assertEqual(contract_types, review_schema.TYPES)
        for artifact_type in contract_types:
            with self.subTest(type=artifact_type):
                self.assertEqual(review_schema.check_type(artifact_type), [])
                code, out, err = _call([
                    "check", "--type", artifact_type,
                    "--root", str(FIXTURES / artifact_type),
                ])
                self.assertEqual(code, 0, err)
                self.assertIn(f"type={artifact_type}", out)

        # 匹配 type 的坏占位必须被拒：证明 check 真的进入了记录校验，不是只看退出码。
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "drawing"
            shutil.copytree(FIXTURES / "drawing", root)
            broken = root / "reviews" / "DRW-9901.rev1.placeholder.json"
            data = json.loads(broken.read_text(encoding="utf-8"))
            data["artifact"]["hash"] = "not-a-sha256"
            broken.write_text(
                json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8", newline="\n",
            )
            code, _out, err = _call([
                "check", "--type", "drawing", "--root", str(root),
            ])
            self.assertEqual(code, 2, err)
            self.assertIn("E_PLACEHOLDER_SHAPE", err)

        # DRW-0019 rev4 §4.1 的消费形状：run --type --artifact --root / tick --root。
        parser = review.build_parser()
        run = parser.parse_args([
            "run", "--type", "drawing", "--artifact", DRAWING_ARTIFACT,
            "--root", str(FIXTURES / "drawing"),
        ])
        self.assertEqual((run.type, run.artifact, run.root),
                         ("drawing", DRAWING_ARTIFACT, str(FIXTURES / "drawing")))
        tick = parser.parse_args(["tick", "--root", str(FIXTURES / "drawing")])
        self.assertEqual(tick.root, str(FIXTURES / "drawing"))
        self.assertEqual(parser.parse_args(["check", "--type", "prd"]).root, ".")

        # --artifact 不从 root 解析：摘要函数没有 root 参数，值只来自被评字节。
        self.assertEqual(list(inspect.signature(review.artifact_bytes).parameters), ["value"])
        expected = hashlib.sha256((ROOT / DRAWING_ARTIFACT).read_bytes()).hexdigest()
        self.assertEqual(review.artifact_digest(DRAWING_ARTIFACT), expected)

        # 相对 --root 只拼接一次：DRW-0019 EP-03 的 `--root tests/...` 形状必须能写报告。
        fake = types.SimpleNamespace(
            probe=lambda **kwargs: {"ok": True, "code": "", "message": "",
                                    "payload": {"channel": "fake"}},
            reuse=lambda **kwargs: {"ok": True, "code": "", "message": "",
                                    "payload": {"reused": True}},
        )
        with tempfile.TemporaryDirectory(dir=str(ROOT)) as temporary:
            root = Path(temporary)
            relative_root = os.path.relpath(root, Path.cwd())
            with mock.patch.object(review.importlib, "import_module", return_value=fake):
                code, out, err = _call([
                    "run", "--type", "drawing", "--artifact", DRAWING_ARTIFACT,
                    "--root", relative_root,
                ])
            self.assertEqual(code, 0, err)
            reports = list((root / "reviews").glob("DRW-9901.*.report.md"))
            self.assertEqual(len(reports), 1, out)
            self.assertIn("report=DRW-9901.", out)

    def test_c3(self) -> None:
        """c3：评审只读——写制品/账本被拒，越权角色被拒，能力表只有一张。"""
        root = FIXTURES / "readonly"
        artifact = ROOT / READONLY_ARTIFACT
        before = _snapshot(root)

        code, _out, err = _call([
            "run", "--type", "prd", "--artifact", READONLY_ARTIFACT,
            "--root", str(root), "--report", str(artifact.resolve()),
        ])
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_CAPABILITY: "), err)
        self.assertIn("制品", err)
        self.assertEqual(_snapshot(root), before, "被拒的 run 不得留下任何写")

        code, _out, err = _call([
            "run", "--type", "prd", "--artifact", READONLY_ARTIFACT,
            "--root", str(root), "--report", str((root / "ledger" / "x.json").resolve()),
        ])
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_CAPABILITY: "), err)
        self.assertIn("账本", err)
        self.assertEqual(_snapshot(root), before, "被拒的 run 不得写账本")

        # 报告必须是 reviews/ 的直接子文件：子目录一律拒（父目录替换无从发生）。
        code, _out, err = _call([
            "run", "--type", "prd", "--artifact", READONLY_ARTIFACT,
            "--root", str(root), "--report", "reviews/sub/out.md",
        ])
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_CAPABILITY: "), err)
        self.assertEqual(_snapshot(root), before, "子目录报告不得留下写")

        # 受控目录替换：发布前把 reviews/ 换掉，run 必须中止而不是把报告写进别处。
        with tempfile.TemporaryDirectory(dir=str(ROOT)) as temporary:
            swapped_root = Path(temporary)
            reviews = swapped_root / "reviews"
            reviews.mkdir()
            ok_channel = types.SimpleNamespace(
                probe=lambda **kwargs: {"ok": True, "code": "", "message": "",
                                        "payload": {"channel": "fake"}},
                reuse=lambda **kwargs: {"ok": True, "code": "", "message": "",
                                        "payload": {"reused": True}},
            )
            real_open = os.open
            swapped = {"done": False}

            def swapping_open(path, *args, **kwargs):
                if str(path).endswith(".report.md") and not swapped["done"]:
                    reviews.rename(swapped_root / "reviews-old")
                    reviews.mkdir()
                    swapped["done"] = True
                return real_open(path, *args, **kwargs)

            artifact_before = (ROOT / READONLY_ARTIFACT).read_bytes()
            with mock.patch.object(review.importlib, "import_module", return_value=ok_channel):
                with mock.patch.object(review.os, "open", side_effect=swapping_open):
                    code, _out, err = _call([
                        "run", "--type", "prd", "--artifact", READONLY_ARTIFACT,
                        "--root", str(swapped_root),
                    ])
            self.assertNotEqual(code, 0, err)
            self.assertEqual((ROOT / READONLY_ARTIFACT).read_bytes(), artifact_before)

        # 首次绑定 identity 前把 reviews/ 换成 junction：绑定必须看穿并拒绝。
        with tempfile.TemporaryDirectory(dir=str(ROOT)) as temporary:
            linked_root = Path(temporary)
            victims = linked_root / "artifacts"
            victims.mkdir()
            victim = victims / "victim.md"
            victim.write_text("VICTIM ARTIFACT\n", encoding="utf-8", newline="\n")
            junction = linked_root / "reviews"
            junction.mkdir()
            ok_channel = types.SimpleNamespace(
                probe=lambda **kwargs: {"ok": True, "code": "", "message": "",
                                        "payload": {"channel": "fake"}},
                reuse=lambda **kwargs: {"ok": True, "code": "", "message": "",
                                        "payload": {"reused": True}},
            )
            real_bind = review._bind_directory
            swapped = {"done": False}

            def swapping_bind(path):
                if path.name == "reviews" and not swapped["done"]:
                    junction.rmdir()
                    if os.name == "nt":
                        subprocess.run(
                            ["cmd", "/c", "mklink", "/J", str(junction), str(victims)],
                            check=True, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                        )
                    else:  # pragma: no cover - 本仓主跑 Windows
                        os.symlink(victims, junction, target_is_directory=True)
                    swapped["done"] = True
                return real_bind(path)

            with mock.patch.object(review.importlib, "import_module", return_value=ok_channel):
                with mock.patch.object(review, "_bind_directory", side_effect=swapping_bind):
                    code, _out, err = _call([
                        "run", "--type", "prd", "--artifact", READONLY_ARTIFACT,
                        "--root", str(linked_root), "--report", "reviews/victim.md",
                    ])
            self.assertEqual(code, 2, err)
            self.assertTrue(err.splitlines()[0].startswith("E_CAPABILITY: "), err)
            self.assertEqual(victim.read_text(encoding="utf-8"), "VICTIM ARTIFACT\n")

        # 报告目标是指向另一份文件的硬链接：不得借共享 inode 覆盖它。
        with tempfile.TemporaryDirectory() as temporary:
            linked_root = Path(temporary)
            (linked_root / "reviews").mkdir()
            other = linked_root / "other.md"
            other.write_text("OTHER ARTIFACT\n", encoding="utf-8", newline="\n")
            os.link(other, linked_root / "reviews" / "out.md")
            code, _out, err = _call([
                "run", "--type", "prd", "--artifact", READONLY_ARTIFACT,
                "--root", str(linked_root), "--report", "reviews/out.md",
            ])
            self.assertEqual(code, 2, err)
            self.assertIn("E_CAPABILITY", err.splitlines()[0])
            self.assertIn("硬链接", err)
            self.assertEqual(other.read_text(encoding="utf-8"), "OTHER ARTIFACT\n")

        # 能力表：写制品永远拒；只有 run 写 report；check/status 纯只读。
        for name in review_schema.SUBCOMMANDS:
            with self.subTest(subcommand=name):
                self.assertTrue(review_schema.check_write_target(name, "artifact"))
                self.assertFalse(review_schema.CAPABILITIES[name].writes_artifact)
        self.assertEqual(review_schema.CAPABILITIES["check"].writes, ())
        self.assertEqual(review_schema.CAPABILITIES["status"].writes, ())
        self.assertEqual(review_schema.CAPABILITIES["run"].writes, ("report",))

        # 越权角色在碰盘之前就被同一张表拒绝（worker 不直接写账本）。
        for argv in (
            ["request", "--type", "prd", "--artifact", READONLY_ARTIFACT,
             "--root", str(root), "--actor", "worker"],
            ["waive", "--type", "drawing", "--artifact-id", "DRW-9901",
             "--revision", "1", "--expires-at", "2026-12-31T00:00:00+08:00",
             "--authorization", "operator@2026-11-14:t07", "--reason", "夹具",
             "--root", str(FIXTURES / "drawing"), "--actor", "worker"],
            ["argue", "--fid", "F-01", "--reason", "反证", "--root", str(root),
             "--actor", "reviewer"],
            ["run", "--type", "prd", "--artifact", READONLY_ARTIFACT,
             "--root", str(root), "--actor", "worker"],
        ):
            with self.subTest(argv=argv[0]):
                code, _out, err = _call(argv)
                self.assertEqual(code, 2, err)
                self.assertTrue(err.splitlines()[0].startswith("E_CAPABILITY: "), err)
        self.assertEqual(_snapshot(root), before, "越权拒绝不得留下写")
        # 惰性导入：模块/函数缺失时 exit 2 并点名缺哪个接口，不抛裸 ImportError、不放行。
        with mock.patch.object(
            review.importlib, "import_module",
            side_effect=ImportError("No module named 'codist.review_channel'"),
        ):
            code, _out, err = _call([
                "run", "--type", "prd", "--artifact", READONLY_ARTIFACT,
                "--root", str(root),
            ])
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_FIELD_MISSING: "), err)
        self.assertIn("review_channel.probe", err)
        self.assertIn("probe(*, root: str", err)
        self.assertEqual(_snapshot(root), before, "缺接口的 run 不得留下写")
        with mock.patch.object(
            review.importlib, "import_module",
            return_value=types.SimpleNamespace(),
        ):
            code, _out, err = _call(["tick", "--root", str(root)])
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_FIELD_MISSING: "), err)
        self.assertIn("review_channel.backoff", err)
        self.assertEqual(_snapshot(root), before, "缺接口的 tick 不得留下写")

        # 通道返回的拒绝码必须是已登记码，且 message 单行（首行协议）。
        bogus = types.SimpleNamespace(
            probe=lambda **kwargs: {"ok": False, "code": "BOGUS",
                                    "message": "我不同意", "payload": {}},
            reuse=lambda **kwargs: {"ok": True, "code": "", "message": "", "payload": {}},
        )
        with mock.patch.object(review.importlib, "import_module", return_value=bogus):
            code, _out, err = _call([
                "run", "--type", "prd", "--artifact", READONLY_ARTIFACT,
                "--root", str(root),
            ])
        self.assertEqual(code, 2, err)
        self.assertIn("E_FIELD_MISSING", err.splitlines()[0])
        self.assertIn("BOGUS", err)

        # tick 的退避合同：payload 缺 retry_after 必须拒，不能当成“0 条到期”放行。
        missing_retry = types.SimpleNamespace(
            backoff=lambda **kwargs: {"ok": True, "code": "", "message": "",
                                      "payload": {"due": []}},
        )
        from tests.test_ledger_split import seed

        with tempfile.TemporaryDirectory() as temporary:
            ledger_root = Path(temporary)
            seed(ledger_root)
            # REQ-03：越权的事件申请被拒，但拒绝本身要进 capability.denied 审计。
            for argv, attempted in (
                (["request", "--type", "prd", "--artifact", READONLY_ARTIFACT,
                  "--root", str(ledger_root), "--actor", "worker"], "review.requested"),
                (["tick", "--root", str(ledger_root), "--actor", "worker"],
                 "review.requested"),
                (["argue", "--fid", "F-01", "--reason", "反证",
                  "--root", str(ledger_root), "--actor", "reviewer"],
                 "finding.disputed"),
                (["waive", "--type", "drawing", "--artifact-id", "DRW-9901",
                  "--revision", "1", "--expires-at", "2026-12-31T00:00:00+08:00",
                  "--authorization", "operator@2026-11-14:t07", "--reason", "夹具",
                  "--root", str(ledger_root), "--actor", "worker"], "review.waived"),
            ):
                with self.subTest(attempted=attempted):
                    code, _out, err = _call(argv)
                    self.assertEqual(code, 2, err)
                    self.assertTrue(err.splitlines()[0].startswith("E_CAPABILITY: "), err)
            denied = [
                event for event in Ledger(ledger_root).verified_events()
                if event["type"] == "capability.denied"
            ]
            self.assertEqual(len(denied), 4, denied)
            self.assertEqual(
                {event["payload"]["attempted_type"] for event in denied},
                {"review.requested", "finding.disputed", "review.waived"},
            )
            self.assertEqual(
                [event for event in Ledger(ledger_root).verified_events()
                 if event["type"] in ("review.requested", "finding.disputed",
                                      "review.waived")],
                [],
            )
            # 审计本身失败（存在性检查/写入抛异常）不得掩盖原拒绝：仍 2 + E_CAPABILITY + JSON。
            request_argv = [
                "request", "--type", "prd", "--artifact", READONLY_ARTIFACT,
                "--root", str(ledger_root), "--actor", "worker", "--json",
            ]
            for patch in (
                mock.patch.object(review, "_ledger_exists",
                                  side_effect=PermissionError("denied")),
                mock.patch.object(Ledger, "_record_denial",
                                  side_effect=RuntimeError("audit down")),
            ):
                with patch:
                    code, out, err = _call(request_argv)
                self.assertEqual(code, 2, err)
                self.assertTrue(err.splitlines()[0].startswith("E_CAPABILITY: "), err)
                self.assertIsInstance(json.loads(out), list)

            # “查不了账本”不能被当成“没有账本”；真实写入故障按内部故障（3）输出。
            class BrokenPath:
                def is_file(self) -> bool:
                    raise PermissionError("denied")

            with mock.patch.object(
                review, "_ledger",
                return_value=types.SimpleNamespace(path=BrokenPath()),
            ):
                self.assertTrue(review._ledger_exists("any-root"))
            with mock.patch.object(
                review, "_append_event", side_effect=PermissionError("denied"),
            ):
                code, out, err = _call([
                    "request", "--type", "prd", "--artifact", READONLY_ARTIFACT,
                    "--root", str(ledger_root), "--json",
                ])
            self.assertEqual(code, 3, err)
            self.assertTrue(err.splitlines()[0].startswith("E_INTERNAL: "), err)
            self.assertIsInstance(json.loads(out), list)
            with mock.patch.object(
                review.importlib, "import_module", return_value=missing_retry,
            ):
                code, _out, err = _call(["tick", "--root", str(ledger_root)])
            self.assertEqual(code, 2, err)
            self.assertIn("E_FIELD_MISSING", err.splitlines()[0])
            self.assertIn("retry_after", err)
            # 有到期任务但没有账本：拒绝，不静默丢任务。
            due_without_ledger = types.SimpleNamespace(
                backoff=lambda **kwargs: {
                    "ok": True, "code": "", "message": "",
                    "payload": {"due": ["RV-1"], "retry_after": [900, 3600, 10800]},
                },
            )
            with tempfile.TemporaryDirectory() as empty:
                with mock.patch.object(
                    review.importlib, "import_module", return_value=due_without_ledger,
                ):
                    code, _out, err = _call(["tick", "--root", empty])
                self.assertEqual(code, 2, err)
                self.assertIn("E_LEDGER_MISSING", err.splitlines()[0])

            # argue 落账失败不得触碰既有文件：锁冲突时连恢复文件都不创建。
            evidence = ledger_root / "reviews" / "rv" / "argue" / "f-01.md"
            evidence.parent.mkdir(parents=True)
            bystander = evidence.with_name("old.md")
            bystander.write_text("OLD EVIDENCE\n", encoding="utf-8", newline="\n")
            pending = evidence.with_name(".f-01.md.pending")
            # 真实第二个写者：独立进程持同一把账本锁，B 必须退 4 且不碰 A 的恢复材料。
            holder_code = (
                "import sys, time\n"
                "from pathlib import Path\n"
                "sys.path.insert(0, sys.argv[4])\n"
                "from codist.ledger_store import Ledger\n"
                "root, ready, release = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])\n"
                "with Ledger(root).locked():\n"
                "    ready.write_text('1')\n"
                "    deadline = time.time() + 15\n"
                "    while not release.exists() and time.time() < deadline:\n"
                "        time.sleep(0.02)\n"
            )
            ready = ledger_root / "holder-ready"
            release = ledger_root / "holder-release"
            holder = subprocess.Popen(
                [sys.executable, "-c", holder_code, str(ledger_root),
                 str(ready), str(release), str(ROOT / "src")],
                cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            try:
                deadline = time.time() + 10
                while not ready.exists() and time.time() < deadline:
                    time.sleep(0.02)
                self.assertTrue(ready.exists(), "持有进程没有拿到账本锁")
                a_body = review._render_argue("F-01", "RV", "worker", "", "反证")
                pending.write_text(a_body, encoding="utf-8", newline="\n")
                code, _out, err = _call([
                    "argue", "--fid", "F-01", "--reason", "反证",
                    "--review-id", "RV", "--root", str(ledger_root),
                ])
                self.assertEqual(code, 4, err)
                self.assertEqual(err.splitlines()[0].split(":")[0], "E_LEDGER_BUSY")
                self.assertFalse(evidence.exists())
                self.assertEqual(bystander.read_text(encoding="utf-8"), "OLD EVIDENCE\n")
                self.assertEqual(pending.read_text(encoding="utf-8"), a_body)
            finally:
                release.write_text("1", encoding="utf-8", newline="\n")
                try:
                    holder.wait(timeout=10)
                except subprocess.TimeoutExpired:  # pragma: no cover - 兜底
                    holder.kill()
                    holder.wait()
            # 锁释放后重试：不重复追加、发布 A 的恢复材料，并删除 .pending。
            code, out, err = _call([
                "argue", "--fid", "F-01", "--reason", "反证",
                "--review-id", "RV", "--root", str(ledger_root),
            ])
            self.assertEqual(code, 0, err)
            self.assertEqual(pending.read_text(encoding="utf-8"), a_body)
            self.assertIn("# argue F-01", evidence.read_text(encoding="utf-8"))

            # 幂等键的路径别名：`RV/.` / 尾点 / Windows 设备名/空白都不得撞同一份反证。
            before_alias = evidence.read_text(encoding="utf-8")
            for alias in ("RV/.", "rv.", "CON", "CON.txt", " RV", "RV ", "   "):
                with self.subTest(alias=alias):
                    code, _out, err = _call([
                        "argue", "--fid", "F-01", "--reason", "别名",
                        "--review-id", alias, "--root", str(ledger_root),
                    ])
                    self.assertEqual(code, 2, err)
                    self.assertIn("E_FIELD_OUT_OF_RANGE", err.splitlines()[0])
            self.assertEqual(evidence.read_text(encoding="utf-8"), before_alias)
            # 大小写变体走同一条规范化键：不新增事件。
            disputes = [
                event for event in Ledger(ledger_root).verified_events()
                if event["type"] == "finding.disputed"
            ]
            self.assertEqual(len(disputes), 1, disputes)
            code, _out, err = _call([
                "argue", "--fid", "f-01", "--reason", "大小写变体",
                "--review-id", "rv", "--root", str(ledger_root),
            ])
            self.assertEqual(code, 0, err)
            disputes = [
                event for event in Ledger(ledger_root).verified_events()
                if event["type"] == "finding.disputed"
            ]
            self.assertEqual(len(disputes), 1, disputes)

            # 发布失败（新 fid）：账本已落事件，保留 .pending，目标文件不存在。
            evidence3 = evidence.with_name("f-03.md")
            pending3 = evidence3.with_name(".f-03.md.pending")
            real_link = os.link

            def flaky_link(source, destination, *args, **kwargs):
                if Path(destination) == evidence3:
                    raise OSError("注入的发布失败")
                return real_link(source, destination, *args, **kwargs)

            with mock.patch.object(review.os, "link", side_effect=flaky_link):
                code, _out, err = _call([
                    "argue", "--fid", "F-03", "--reason", "第三条反证",
                    "--review-id", "RV", "--root", str(ledger_root),
                ])
            self.assertEqual(code, 3, err)
            self.assertTrue(err.splitlines()[0].startswith("E_INTERNAL: "), err)
            self.assertFalse(evidence3.exists())
            self.assertTrue(pending3.is_file(), "发布失败后应保留恢复材料")

            # 重试：同一 (fid, review_id) 不重复追加事件，只把 .pending 硬链接为证据。
            for _attempt in range(2):
                code, out, err = _call([
                    "argue", "--fid", "F-03", "--reason", "第三条反证",
                    "--review-id", "RV", "--root", str(ledger_root),
                ])
                self.assertEqual(code, 0, err)
                self.assertIn("review argue", out)
                self.assertTrue(pending3.is_file(), "恢复材料按设计保留")
                self.assertIn("# argue F-03", evidence3.read_text(encoding="utf-8"))
            disputes = [
                event for event in Ledger(ledger_root).verified_events()
                if event["type"] == "finding.disputed"
            ]
            self.assertEqual(len(disputes), 2, disputes)
            # 重放不同理由：仍以账本里那一条事实为准，文件跟随事件，不覆盖成第三份说法。
            code, _out, err = _call([
                "argue", "--fid", "F-01", "--reason", "不同理由",
                "--review-id", "RV", "--root", str(ledger_root),
            ])
            self.assertEqual(code, 0, err)
            self.assertIn("反证", evidence.read_text(encoding="utf-8"))
            self.assertNotIn("不同理由", evidence.read_text(encoding="utf-8"))

            # 非账本异常（即使带 .code）不能冒充业务拒绝：argue/request 都走 E_INTERNAL/3。
            class NotLedger(Exception):
                code = "E_CAPABILITY"
                detail = "伪装成能力拒绝"

            with mock.patch.object(Ledger, "append", side_effect=NotLedger()):
                code, _out, err = _call([
                    "argue", "--fid", "F-02", "--reason", "另一条反证",
                    "--review-id", "RV", "--root", str(ledger_root),
                ])
            self.assertEqual(code, 3, err)
            self.assertTrue(err.splitlines()[0].startswith("E_INTERNAL: "), err)
            with mock.patch.object(review, "_append_event", side_effect=NotLedger()):
                code, _out, err = _call([
                    "request", "--type", "prd", "--artifact", READONLY_ARTIFACT,
                    "--root", str(ledger_root),
                ])
            self.assertEqual(code, 3, err)
            self.assertTrue(err.splitlines()[0].startswith("E_INTERNAL: "), err)

            # 账本哈希链被改（reason 改了、hash 仍旧）时，argue 不得把篡改当权威。
            ledger_path = Ledger(ledger_root).path
            lines = ledger_path.read_text(encoding="utf-8").splitlines()
            for index, line in enumerate(lines):
                event = json.loads(line)
                if event.get("type") == "finding.disputed":
                    event["payload"]["reason"] = "被篡改的理由"
                    lines[index] = json.dumps(event, ensure_ascii=False, sort_keys=True)
                    break
            ledger_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            before = evidence.read_text(encoding="utf-8")
            code, _out, err = _call([
                "argue", "--fid", "F-01", "--reason", "反证",
                "--review-id", "RV", "--root", str(ledger_root),
            ])
            self.assertEqual(code, 2, err)
            self.assertIn("E_SEGMENT_TAMPERED", err.splitlines()[0])
            self.assertEqual(evidence.read_text(encoding="utf-8"), before)
        # 落账事件的允许角色直接取自 REQ-03 的账本能力表，不另写一份。
        self.assertEqual(review_schema.CAPABILITIES["request"].roles, ("supervisor",))
        self.assertEqual(review_schema.CAPABILITIES["tick"].roles, ("supervisor",))
        self.assertEqual(review_schema.CAPABILITIES["argue"].roles, ("worker",))
        self.assertEqual(review_schema.CAPABILITIES["waive"].roles, ("supervisor",))

    def test_c4(self) -> None:
        """c4：skill 里出现的每个命令都真实存在（doctor 无漂移），七个子命令可解析。"""
        references = []
        names = set()
        for entry in doctor.skills_inventory(ROOT):
            found = doctor.skill_commands(entry.text)
            names.add(entry.name)
            references.extend((entry.name, item) for item in found)
        self.assertIn("codist-review", names)
        self.assertIn("codist-router", names)
        self.assertTrue(references)
        for skill, reference in references:
            with self.subTest(skill=skill, line=reference.line):
                self.assertEqual(doctor._command_problem(reference), "")

        report = doctor.check_skills(ROOT)
        self.assertEqual(report.findings, [])
        self.assertGreaterEqual(report.references, 31)
        self.assertEqual(report.references, len(references))

        # 七个子命令都在真实 parser 里；参数形状按 REQ-127 / §12.1 的最小合法面。
        shapes = {
            "run": ["--type", "drawing", "--artifact", DRAWING_ARTIFACT],
            "check": ["--type", "drawing"],
            "status": [],
            "request": ["--type", "drawing", "--artifact", DRAWING_ARTIFACT],
            "tick": [],
            "argue": ["--fid", "F-01", "--reason", "反证"],
            "waive": [
                "--type", "drawing", "--artifact-id", "DRW-9901", "--revision", "1",
                "--expires-at", "2026-12-31T00:00:00+08:00",
                "--authorization", "operator@2026-11-14:t07", "--reason", "夹具",
            ],
        }
        self.assertEqual(tuple(shapes), review_schema.SUBCOMMANDS)
        for name, extra in shapes.items():
            with self.subTest(subcommand=name):
                reference = doctor.CommandRef(0, "codist.review", (name, *extra))
                self.assertEqual(doctor._command_problem(reference), "")


# --------------------------------------------------------------------------- #
# T08 / T09 的临时夹具：全部在 tempfile 里生成，跑完即删
# --------------------------------------------------------------------------- #

_HEX = "a" * 64


def _write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _ledger_event(
    root: Path, event_type: str, payload: dict, *, object_rev: int | None = None,
) -> dict:
    """往夹具账本追加一条**形状合法**的既有事件（不新增事件类型）。"""
    supervisor = {"drawing.reopened"}
    role = (
        "supervisor"
        if event_type.startswith("task.") or event_type in supervisor
        else "validator"
    )
    kind = {
        "arch.registered": "arch",
        "milestones.confirmed": "milestone",
        "milestone.closed": "milestone",
        "drawing.validated": "drawing",
        "drawing.closed": "drawing",
        "drawing.reopened": "drawing",
        "task.activated": "task",
        "prd.registered": "prd",
    }[event_type]
    identifier = (
        payload.get("arch_id") or payload.get("drawing_id") or payload.get("task_id")
        or payload.get("milestone_id") or payload.get("prd_id") or "fixture"
    )
    obj = {"kind": kind, "id": identifier}
    if object_rev is not None:
        obj["rev"] = object_rev
    return Ledger(root).append(
        event_type,
        {"role": role, "id": "tests"},
        obj,
        payload,
        at="2026-11-14T10:00:00+08:00",
    )


def _seed_stage(root: Path, stage: str, *, drawing_id: str = "DRW-0001") -> None:
    """按 stage 铺账本事实：arch → 里程碑 → 出图 → 开工 → 完工。"""
    if stage == "无架构":
        return
    _ledger_event(root, "arch.registered", {
        "arch_id": "ARCH-0001", "revision": 1, "arch_hash": _HEX,
    })
    if stage == "架构完成":
        return
    _ledger_event(root, "milestones.confirmed", {
        "prd_id": "PRD-0001", "prd_rev": 1, "milestone_count": 1,
        "requirement_count": 1,
    }, object_rev=1)
    if stage == "里程碑已确认":
        return
    _ledger_event(root, "drawing.validated", {
        "drawing_id": drawing_id, "revision": 1,
        "drawing_hash": _HEX, "json_hash": _HEX,
        "prd": {"id": "PRD-0001", "rev": 1, "hash": _HEX},
        "task_ids": ["T01"], "milestone": "M1",
    })
    if stage == "已出图未开工":
        return
    _ledger_event(root, "task.activated", {"task_id": "T01", "drawing_id": drawing_id})
    if stage == "已开工":
        return
    _ledger_event(root, "milestone.closed", {
        "milestone_id": "M1", "evidence_digest": _HEX,
    })


def _write_artifact(root: Path, relative: str, data: bytes) -> dict[str, str]:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return {"label": relative, "sha256": _sha(data), "bytes_len": len(data), "path": relative}


def _seed_registries(
    root: Path, *, prd_revisions: tuple[int, ...] = (), drawing_revisions: tuple[int, ...] = (),
    arch_revisions: tuple[int, ...] = (), drawing_id: str = "DRW-0001",
) -> dict[str, dict[str, str]]:
    """写注册表与对应已注册产物；返回每条产物的绑定四元组。

    图纸产物是 ``codist/drawing-json@1`` JSON（带 ``prd`` pin），ARCH 产物是一份
    可解析的 ``codist-arch`` 正文（带 ``prd`` pin）：这样 ``bind_inputs`` 才能从
    **已注册字节**取出权威上游 pin，而不是只信报告里的 ``pins``。
    """
    bindings: dict[str, dict[str, str]] = {}
    prd_hash_value = "a" * 64
    if prd_revisions:
        entries = []
        for revision in prd_revisions:
            machine = {
                "prd_id": "PRD-0001", "revision": revision, "title": "夹具 PRD",
                "requirements": [], "acceptance": [],
            }
            content = prd_hash(machine)
            wrapper = {
                "schema": "codist/prd-artifact@1",
                "prd_id": "PRD-0001",
                "revision": revision,
                "prd_hash": content,
                "digest": content,
                "machine": machine,
            }
            binding = _write_artifact(
                root, f"prd/PRD-0001.rev{revision}.json",
                canonical_bytes(wrapper) + b"\n",
            )
            binding["content"] = content
            bindings[f"prd:{revision}"] = binding
            entries.append({
                "prd_id": "PRD-0001", "revision": revision,
                "prd_hash": content,
            })
        _write_json(root / "prd" / "REGISTRY.json", {
            "schema": "codist/prd-registry@1", "entries": entries,
        })
        prd_hash_value = bindings["prd:1"]["content"]
    if arch_revisions:
        rows = []
        for revision in arch_revisions:
            block = {
                "schema": "codist/arch@3",
                "arch_id": "ARCH-0001",
                "revision": revision,
                "title": "夹具 ARCH",
                "prd": {"id": "PRD-0001", "rev": 1, "hash": prd_hash_value},
            }
            body = json.dumps(block, ensure_ascii=False, indent=2)
            content = arch_schema.content_digest(block)
            binding = _write_artifact(
                root, f"arch/ARCH-0001.rev{revision}.md",
                f"# ARCH-0001 rev{revision}\n\n```codist-arch\n{body}\n```\n".encode("utf-8"),
            )
            binding["content"] = content
            bindings[f"arch:{revision}"] = binding
            rows.append({
                "arch_id": "ARCH-0001", "revision": revision,
                "arch_hash": content,
            })
        _write_json(root / "arch" / "REGISTRY.json", {
            "schema": "codist/arch-registry@1", "archs": rows,
        })
    if drawing_revisions:
        entries = []
        for revision in drawing_revisions:
            document = {
                "schema": "codist/drawing-json@1",
                "drawing_id": drawing_id,
                "revision": revision,
                "drawing_hash": _HEX,
                "prd": {"id": "PRD-0001", "rev": 1, "hash": prd_hash_value},
                "architecture": {},
            }
            if arch_revisions:
                # 真实图纸产物的 architecture.arch 是 {arch_id,revision,hash}。
                document["architecture"]["arch"] = {
                    "arch_id": "ARCH-0001", "revision": 1,
                    "hash": bindings["arch:1"]["content"],
                }
            binding = _write_artifact(
                root, f"drawings/{drawing_id}.rev{revision}.json",
                (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
            )
            bindings[f"drawing:{revision}"] = binding
            entries.append({
                "drawing_id": drawing_id, "revision": revision,
                "drawing_hash": _HEX,
            })
        _write_json(root / "drawings" / "REGISTRY.json", {
            "schema": "codist/drawing-registry@1", "entries": entries,
        })
    return bindings


def _valid_report() -> dict:
    """一份形状/上限都合法、可放行的 ``codist/review@2`` 报告（每次新建）。"""
    pins = [
        {"kind": "prd", "id": "PRD-0001", "rev": 1, "hash": "1" * 64},
        {"kind": "arch", "id": "ARCH-0001", "rev": 1, "hash": "2" * 64},
    ]
    findings = [
        {"severity": "P2", "code": "E_FIELD_MISSING", "path": "/a", "message": "甲"},
        {"severity": "P1", "code": "E_REVIEW_RECORD_STALE", "path": "/b", "message": "乙"},
    ]
    return {
        "schema": review_schema.SCHEMA,
        "type": "drawing",
        "mode": "baseline",
        "stage": "已出图未开工",
        "input": {
            "artifact": {
                "kind": "drawing", "id": "DRW-0001", "rev": 1,
                "label": "drawings/DRW-0001.rev1.json",
                "sha256": "3" * 64, "bytes_len": 17,
                "path": "drawings/DRW-0001.rev1.json",
            },
            "pins": pins,
            "rubric": review.RUBRIC,
            "materials": {"docs/material.md": "4" * 64},
        },
        "coverage": {
            "anchors": ["codist/2026-11-11-m6-review#03", "codist/2026-11-11-m6-review#04"],
            "req_refs": ["REQ-128", "REQ-129"],
            "ac_refs": ["AC-153", "AC-154"],
            "tasks": ["DRW-0001/T01"],
        },
        "findings": findings,
        "exits": [],
        "conclusion": "pass-with-notes",
        "reviewer": {
            "by": "codex", "role": "independent-reviewer",
            "independence_declared": True,
        },
        "at": "2026-11-14T18:40:00+08:00",
        "brief": "三轴由机器算；输入绑定齐全；两条 P1/P2 finding 待处理。",
    }


class ReviewAxes(unittest.TestCase):
    """AC-153：三轴由机器从注册事实与账本算出，报告声明不符即拒。"""

    def _root(self, stage: str, **kwargs: object) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / "repo"
        root.mkdir()
        _seed_stage(root, stage, **kwargs)  # type: ignore[arg-type]
        return root

    def test_c1(self) -> None:
        """c1：没有已注册上一版却声明 mode=delta → 拒（首版必须 baseline）。"""
        root = self._root("已开工", drawing_id="DRW-0001")
        artifact = "drawings/DRW-0002.md"  # DRW-0002 没有任何已注册版本
        machine = review_model.axes(root, "drawing", artifact)
        self.assertEqual(machine["mode"], "baseline")
        self.assertEqual(machine["previous_revisions"], [])
        problems = review_model.check_axes(root, "drawing", artifact, {
            "type": "drawing", "mode": "delta", "stage": machine["stage"],
        })
        self.assertEqual(len(problems), 1, problems)
        self.assertEqual(problems[0]["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(problems[0]["path"], "/mode")
        self.assertIn("没有上一版", problems[0]["message"])
        self.assertIn("AC-153/c1", problems[0]["message"])
        # 同一份事实下声明 baseline 是放行的：拒绝点是 delta，不是“一律拒”。
        self.assertEqual(review_model.check_axes(root, "drawing", artifact, {
            "type": "drawing", "mode": "baseline", "stage": machine["stage"],
        }), [])

        # 注册表坏了不能当成“没有上一版”：严格读失败 → 拒，不回落 baseline。
        broken = self._root("架构完成")
        _write_json(broken / "arch" / "REGISTRY.json", {
            "schema": "codist/arch-registry@1", "archs": "not-a-list",
        })
        problems = review_model.check_axes(broken, "arch", "arch/ARCH-0001.md", {
            "type": "arch", "mode": "baseline", "stage": "架构完成",
        })
        self.assertEqual(len(problems), 1, problems)
        self.assertEqual(problems[0]["code"], "E_FIELD_MISSING")
        self.assertIn("注册表", problems[0]["message"])

        # 坏条目也不能被静默过滤：目标记录的 revision 类型坏了 → 拒，不是 baseline。
        corrupt_row = self._root("架构完成")
        _write_json(corrupt_row / "arch" / "REGISTRY.json", {
            "schema": "codist/arch-registry@1",
            "archs": [{"arch_id": "ARCH-0001", "revision": "1", "arch_hash": _HEX}],
        })
        problems = review_model.check_axes(
            corrupt_row, "arch", "arch/ARCH-0001.md",
            {"type": "arch", "mode": "baseline", "stage": "架构完成"},
        )
        self.assertEqual(len(problems), 1, problems)
        self.assertEqual(problems[0]["code"], "E_FIELD_MISSING")
        self.assertIn("revision", problems[0]["message"])

        # PRD/drawing 的注册表同样收紧：revision=0（或 bool / 坏哈希）不能算上一版。
        zero = self._root("已开工", drawing_id="DRW-0001")
        _write_json(zero / "drawings" / "REGISTRY.json", {
            "schema": "codist/drawing-registry@1",
            "entries": [{"drawing_id": "DRW-0001", "revision": 0,
                         "drawing_hash": _HEX}],
        })
        problems = review_model.check_axes(zero, "drawing", "drawings/DRW-0001.md", {
            "type": "drawing", "mode": "baseline", "stage": "已开工",
        })
        self.assertEqual(len(problems), 1, problems)
        self.assertEqual(problems[0]["code"], "E_FIELD_MISSING")
        self.assertIn("revision", problems[0]["message"])

        # 注册表路径存在但不是普通文件（目录）→ 拒，不是“没有注册记录”。
        directory_registry = self._root("架构完成")
        (directory_registry / "arch" / "REGISTRY.json").mkdir(parents=True)
        problems = review_model.check_axes(
            directory_registry, "arch", "arch/ARCH-0001.md",
            {"type": "arch", "mode": "baseline", "stage": "架构完成"},
        )
        self.assertEqual(len(problems), 1, problems)
        self.assertEqual(problems[0]["code"], "E_FIELD_MISSING")
        self.assertIn("普通文件", problems[0]["message"])

    def test_c2(self) -> None:
        """c2：声明的 stage 与账本不符 → 拒（机器值不被报告覆盖）。"""
        root = self._root("已开工", drawing_id="DRW-0002")
        artifact = "drawings/DRW-0002.md"
        machine = review_model.axes(root, "drawing", artifact)
        self.assertEqual(machine["stage"], "已开工")
        problems = review_model.check_axes(root, "drawing", artifact, {
            "type": "drawing", "mode": machine["mode"], "stage": "已完工",
        })
        self.assertEqual(len(problems), 1, problems)
        self.assertEqual(problems[0]["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(problems[0]["path"], "/stage")
        self.assertIn("已完工", problems[0]["message"])
        self.assertIn("已开工", problems[0]["message"])
        self.assertIn("AC-153/c2", problems[0]["message"])
        # 账本推进一档后机器值随之变化：stage 不是报告写了算。
        _ledger_event(root, "milestone.closed", {
            "milestone_id": "M1", "evidence_digest": _HEX,
        })
        self.assertEqual(review_model.axes(root, "drawing", artifact)["stage"], "已完工")

        # 没有 drawing_id 的任务事件不能算到被评图纸头上（不解释成“匹配全部”）。
        unscoped = self._root("已出图未开工", drawing_id="DRW-0002")
        _ledger_event(unscoped, "task.activated", {"task_id": "T09"})
        self.assertEqual(
            review_model.axes(unscoped, "drawing", "drawings/DRW-0002.md")["stage"],
            "已出图未开工",
        )

        # 收口事件归属不上被评图纸的里程碑 → 不算已完工（按更严的一侧）。
        unattributed = self._root("已出图未开工", drawing_id="DRW-0002")
        _ledger_event(unattributed, "task.activated", {
            "task_id": "T01", "drawing_id": "DRW-0002",
        })
        _ledger_event(unattributed, "milestone.closed", {
            "milestone_id": "M9", "evidence_digest": _HEX,
        })
        self.assertEqual(
            review_model.axes(
                unattributed, "drawing", "drawings/DRW-0002.md",
            )["stage"],
            "已开工",
        )

        # 没有 task.* 事件时，已有归属得上的收口仍必须算“已完工”（本仓真实账本
        # 就没有 task.*，但 milestone.closed 是既有事实）。
        closed = self._root("已出图未开工", drawing_id="DRW-0002")
        _ledger_event(closed, "milestone.closed", {
            "milestone_id": "M1", "evidence_digest": _HEX,
        })
        self.assertEqual(
            review_model.axes(closed, "drawing", "drawings/DRW-0002.md")["stage"],
            "已完工",
        )

        # 收口后重开：最后一次收口早于重开 → 不是已完工；再收口才恢复。
        reopened = self._root("已出图未开工", drawing_id="DRW-0002")
        _ledger_event(reopened, "milestone.closed", {
            "milestone_id": "M1", "evidence_digest": _HEX,
        })
        _ledger_event(reopened, "drawing.reopened", {
            "drawing_id": "DRW-0002", "revision": 1, "reason": "repair",
            "approved_by": "operator", "capability_ref": "operator@fixture",
            "scope": [],
        })
        self.assertEqual(
            review_model.axes(reopened, "drawing", "drawings/DRW-0002.md")["stage"],
            "已开工",
        )
        # 重开撤销“完工”，但不抹掉“已开工”：报告把档位写低也要拒。
        low = review_model.check_axes(reopened, "drawing", "drawings/DRW-0002.md", {
            "type": "drawing", "mode": "delta", "stage": "已出图未开工",
        })
        self.assertEqual(len(low), 1, low)
        self.assertEqual(low[0]["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(low[0]["path"], "/stage")
        _ledger_event(reopened, "milestone.closed", {
            "milestone_id": "M1", "evidence_digest": _HEX,
        })
        self.assertEqual(
            review_model.axes(reopened, "drawing", "drawings/DRW-0002.md")["stage"],
            "已完工",
        )

    def test_c3(self) -> None:
        """c3：机器算出的三轴与报告声明一致 → 放行（mode=delta 由上一版决定）。"""
        root = self._root("已开工", drawing_id="DRW-0002")
        _seed_registries(root, drawing_revisions=(1,), drawing_id="DRW-0002")
        artifact = "drawings/DRW-0002.md"  # 工作稿：目标版本 = 已注册最大 rev + 1
        machine = review_model.axes(root, "drawing", artifact)
        self.assertEqual(machine["mode"], "delta")
        self.assertEqual(machine["previous_revisions"], [1])
        self.assertEqual(machine["stage"], "已开工")
        self.assertEqual(machine["kind"], "drawing")
        self.assertEqual(machine["artifact_id"], "DRW-0002")
        self.assertEqual(machine["revision"], 2)
        self.assertEqual(review_model.check_axes(root, "drawing", artifact, {
            "type": "drawing", "mode": "delta", "stage": "已开工",
        }), [])
        # 判据入口不接收报告：报告只能被核对，不能被采纳。
        self.assertEqual(
            list(inspect.signature(review_model.axes).parameters),
            ["root", "type", "artifact"],
        )
        self.assertNotIn("report", inspect.signature(review_model.check_axes).parameters)
        self.assertNotIn("declared", inspect.signature(review_model.axes).parameters)

    def test_c4(self) -> None:
        """c4：报告缺 mode 或 stage → 拒（不能靠默认值补齐）。"""
        root = self._root("已开工", drawing_id="DRW-0002")
        artifact = "drawings/DRW-0002.md"
        machine = review_model.axes(root, "drawing", artifact)
        missing_mode = review_model.check_axes(root, "drawing", artifact, {
            "type": "drawing", "stage": machine["stage"],
        })
        self.assertEqual(len(missing_mode), 1, missing_mode)
        self.assertEqual(missing_mode[0]["code"], "E_FIELD_MISSING")
        self.assertEqual(missing_mode[0]["path"], "/mode")
        missing_stage = review_model.check_axes(root, "drawing", artifact, {
            "type": "drawing", "mode": machine["mode"],
        })
        self.assertEqual(len(missing_stage), 1, missing_stage)
        self.assertEqual(missing_stage[0]["code"], "E_FIELD_MISSING")
        self.assertEqual(missing_stage[0]["path"], "/stage")
        empty = review_model.check_axes(root, "drawing", artifact, {})
        self.assertEqual(
            [(item["code"], item["path"]) for item in empty],
            [("E_FIELD_MISSING", "/mode"), ("E_FIELD_MISSING", "/stage")],
        )
        unknown = review_model.check_axes(root, "drawing", artifact, {
            "type": "drawing", "mode": machine["mode"], "stage": "已验收",
        })
        self.assertEqual(unknown[0]["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(unknown[0]["path"], "/stage")

        # 里程碑计划：版本与生产者 milestones.next_rev 同一口径（object.rev 最大值），
        # 不是确认事件的条数。
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        plan_root = Path(temporary.name) / "repo"
        plan_root.mkdir()
        for revision in (1, 2):
            _ledger_event(plan_root, "milestones.confirmed", {
                "prd_id": "PRD-0001", "prd_rev": 1, "milestone_count": 1,
                "requirement_count": 1,
            }, object_rev=revision)
        self.assertEqual(
            review_store.registered_revisions(plan_root, "milestones", "PLAN"), [1, 2],
        )
        self.assertEqual(
            review_store.latest_revision(plan_root, "milestones", "PLAN"), 2,
        )
        self.assertEqual(
            review_model.previous_revisions(
                plan_root, "milestones", "docs/plan.milestones.json",
            ),
            [1],
        )
        self.assertEqual(
            review_model.target_revision(
                plan_root, "milestones", "docs/plan.milestones.json",
            ),
            2,
        )
        self.assertEqual(
            review_model.axes(
                plan_root, "milestones", "docs/plan.milestones.json",
            )["mode"],
            "delta",
        )

        # 账本里的 milestones.confirmed.object.rev 非法 → 拒，不是“没有上一版”。
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        bad_plan = Path(temporary.name) / "repo"
        bad_plan.mkdir()
        Ledger(bad_plan).append(
            "milestones.confirmed",
            {"role": "validator", "id": "tests"},
            {"kind": "milestone", "id": "PLAN", "rev": 0},
            {"prd_id": "PRD-0001", "prd_rev": 1, "milestone_count": 1,
             "requirement_count": 1},
            at="2026-11-14T10:00:00+08:00",
        )
        problems = review_model.check_axes(
            bad_plan, "milestones", "docs/plan.milestones.json",
            {"type": "milestones", "mode": "baseline", "stage": "无架构"},
        )
        self.assertEqual(len(problems), 1, problems)
        self.assertEqual(problems[0]["code"], "E_FIELD_MISSING")
        self.assertIn("rev", problems[0]["message"])


class ReviewReport(unittest.TestCase):
    """AC-155：``codist/review@2`` 的上限、稳定排序、逐字节复现与 @1 只读。"""

    def test_c1(self) -> None:
        """c1：41 条 findings 或超过 64 KB → 拒，且不许删条目/截断。"""
        over_findings = _valid_report()
        over_findings["findings"] = [
            {"severity": "P3", "code": "E_FIELD_MISSING", "path": f"/f{index}",
             "message": "x"}
            for index in range(review_schema.MAX_FINDINGS + 1)
        ]
        problems, canonical = review_schema.validate_report(over_findings)
        self.assertEqual(canonical, b"")
        self.assertTrue(problems)
        self.assertEqual(problems[0]["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertIn(str(review_schema.MAX_FINDINGS), problems[0]["message"])
        self.assertIn("不许", problems[0]["message"])
        self.assertEqual(len(over_findings["findings"]), review_schema.MAX_FINDINGS + 1)

        # 边界：正好 40 条放行（上限是 40，不是 39）。
        at_limit = _valid_report()
        at_limit["findings"] = over_findings["findings"][:review_schema.MAX_FINDINGS]
        self.assertEqual(review_schema.validate_report(at_limit)[0], [])

        # 64 KB：材料清单条目很多时整份报告超限 → 拒（不删材料、不裁 brief）。
        over_bytes = _valid_report()
        over_bytes["input"]["materials"] = {
            f"materials/{index:04d}.json": "5" * 64 for index in range(1200)
        }
        problems, canonical = review_schema.validate_report(over_bytes)
        self.assertEqual(canonical, b"")
        self.assertTrue(problems)
        self.assertEqual(problems[0]["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertIn(str(review_schema.MAX_REPORT_BYTES), problems[0]["message"])
        self.assertEqual(len(over_bytes["input"]["materials"]), 1200)

    def test_c2(self) -> None:
        """c2：缺 brief 或 brief 超 600 字 → 拒（不截断）。"""
        missing = _valid_report()
        del missing["brief"]
        problems, _canonical = review_schema.validate_report(missing)
        self.assertEqual(problems[0]["code"], "E_FIELD_MISSING")
        self.assertEqual(problems[0]["path"], "/brief")

        blank = _valid_report()
        blank["brief"] = "   "
        problems, _canonical = review_schema.validate_report(blank)
        self.assertEqual(problems[0]["code"], "E_FIELD_MISSING")
        self.assertEqual(problems[0]["path"], "/brief")

        too_long = _valid_report()
        too_long["brief"] = "字" * (review_schema.MAX_BRIEF_CHARS + 1)
        problems, _canonical = review_schema.validate_report(too_long)
        self.assertEqual(problems[0]["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(problems[0]["path"], "/brief")
        self.assertIn(str(review_schema.MAX_BRIEF_CHARS), problems[0]["message"])
        self.assertEqual(len(too_long["brief"]), review_schema.MAX_BRIEF_CHARS + 1)

        # 边界：正好 600 字放行。
        at_limit = _valid_report()
        at_limit["brief"] = "字" * review_schema.MAX_BRIEF_CHARS
        self.assertEqual(review_schema.validate_report(at_limit)[0], [])

    def test_c3(self) -> None:
        """c3：同一输入快照下校验与序列化逐字节可复现（含列表排序）。"""
        first = review_schema.validate_report(_valid_report())
        second = review_schema.validate_report(_valid_report())
        self.assertEqual(first[0], [])
        self.assertEqual(second[0], [])
        self.assertTrue(first[1])
        self.assertEqual(first[1], second[1])

        # 只有列表顺序不同 → 同一串字节（稳定排序）；内容一变 → 字节变。
        shuffled = _valid_report()
        shuffled["coverage"]["ac_refs"].reverse()
        shuffled["coverage"]["anchors"].reverse()
        shuffled["findings"].reverse()
        shuffled["input"]["pins"].reverse()
        self.assertEqual(review_schema.validate_report(shuffled)[1], first[1])

        # 核心字段相同、extra 不同：排序必须用整条 canonical 兜底，否则反序输入
        # 会得到不同字节。
        twin = _valid_report()
        twin["findings"] = [
            {"severity": "P2", "code": "E_FIELD_MISSING", "path": "/x",
             "message": "同一条", "evidence": "A"},
            {"severity": "P2", "code": "E_FIELD_MISSING", "path": "/x",
             "message": "同一条", "evidence": "B"},
        ]
        twin_reversed = json.loads(json.dumps(twin))
        twin_reversed["findings"].reverse()
        self.assertEqual(
            review_schema.validate_report(twin)[1],
            review_schema.validate_report(twin_reversed)[1],
        )
        # exits 的字符串 "{}" 与对象 {} 不是同一个值；反序也要同字节。
        exits_report = _valid_report()
        exits_report["exits"] = ["{}", {}]
        exits_reversed = json.loads(json.dumps(exits_report))
        exits_reversed["exits"].reverse()
        self.assertEqual(
            review_schema.validate_report(exits_report)[1],
            review_schema.validate_report(exits_reversed)[1],
        )

        changed = _valid_report()
        changed["brief"] = changed["brief"] + "（改）"
        self.assertNotEqual(review_schema.validate_report(changed)[1], first[1])

        # 写盘序列化 = canonical + 行尾换行，同样可复现；不写墙钟。
        self.assertEqual(
            review_schema.serialize_report(_valid_report()), first[1] + b"\n",
        )
        self.assertEqual(
            review_schema.serialize_report(_valid_report()),
            review_schema.serialize_report(_valid_report()),
        )

    def test_c4(self) -> None:
        """c4：``@1`` 能读能查，但不得作为注册/派工/放行依据。"""
        legacy_path = ROOT / "reviews" / "DRW-0017.rev1.review.r1.json"
        legacy = json.loads(legacy_path.read_text(encoding="utf-8"))
        self.assertEqual(legacy["schema"], "codist/review@1")
        # 能读：parse_report 不因 @1 就报错。
        parsed, read_problems = review_schema.parse_report(
            legacy_path.read_text(encoding="utf-8")
        )
        self.assertEqual(read_problems, [])
        self.assertEqual(parsed["schema"], "codist/review@1")
        # 不能放行：形状校验与放行判定都拒，并且点名只读。
        problems, canonical = review_schema.validate_report(legacy)
        self.assertEqual(canonical, b"")
        self.assertEqual(problems[0]["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertIn("只读", problems[0]["message"])
        self.assertFalse(review_schema.is_release_bearing(legacy))
        release = review_schema.check_release_basis(legacy)
        self.assertTrue(release)
        self.assertEqual(release[0]["path"], "/schema")
        # 合法 @2 才可放行；换成 fail 立刻不可放行。
        valid = _valid_report()
        self.assertTrue(review_schema.is_release_bearing(valid))
        self.assertEqual(review_schema.check_release_basis(valid), [])
        failed = _valid_report()
        failed["conclusion"] = "fail"
        self.assertFalse(review_schema.is_release_bearing(failed))
        self.assertEqual(
            review_schema.check_release_basis(failed)[0]["code"],
            "E_FIELD_OUT_OF_RANGE",
        )


def _input_root(directory: str) -> tuple[Path, dict[str, dict[str, str]], dict[str, str]]:
    """T09 的输入绑定夹具：已注册 PRD/ARCH/图纸 + 一份材料 + 一条账本注册事实。"""
    root = Path(directory) / "repo"
    root.mkdir()
    bindings = _seed_registries(
        root, prd_revisions=(1,), arch_revisions=(1,), drawing_revisions=(1,),
    )
    material = _write_artifact(root, "docs/material.md", b"material v1\n")
    # 图纸的内容哈希由账本事件（json_hash + drawing_hash）兜底，不能由文件自证。
    current = (root / "drawings" / "DRW-0001.rev1.json").read_bytes()
    _ledger_event(root, "drawing.validated", {
        "drawing_id": "DRW-0001", "revision": 1,
        "drawing_hash": _HEX, "json_hash": _sha(current),
        "prd": {"id": "PRD-0001", "rev": 1,
                "hash": bindings["prd:1"]["content"]},
        "task_ids": ["T01"], "milestone": "M1",
    })
    return root, bindings, material


def _input_report(bindings: dict[str, dict[str, str]], material: dict[str, str]) -> dict:
    report = _valid_report()
    artifact = {
        key: bindings["drawing:1"][key]
        for key in ("label", "sha256", "bytes_len", "path")
    }
    artifact.update({"kind": "drawing", "id": "DRW-0001", "rev": 1})
    report["input"] = {
        "artifact": artifact,
        "pins": [
            {"kind": "prd", "id": "PRD-0001", "rev": 1,
             "hash": bindings["prd:1"]["content"]},
            {"kind": "arch", "id": "ARCH-0001", "rev": 1,
             "hash": bindings["arch:1"]["content"]},
        ],
        "rubric": review.RUBRIC,
        "materials": {material["label"]: material["sha256"]},
    }
    return report


_SCOPE = {
    "anchors": ["codist/2026-11-11-m6-review#03"],
    "req_refs": ["REQ-128", "REQ-129"],
    "ac_refs": ["AC-153", "AC-154"],
    "tasks": ["DRW-0001/T01"],
}


class ReviewInput(unittest.TestCase):
    """AC-154：输入绑定、coverage 对 scope 逐项核、stale 不得降级。"""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root, self.bindings, self.material = _input_root(temporary.name)

    def test_c1(self) -> None:
        """c1：报告缺 input 哈希（或缺字节哈希）→ 拒。"""
        no_input = _valid_report()
        self.assertIn("input", no_input)
        del no_input["input"]
        result = review_checks.bind_inputs(self.root, no_input, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertFalse(result["stale"])
        self.assertEqual(result["findings"][0]["code"], "E_FIELD_MISSING")
        self.assertEqual(result["findings"][0]["path"], "/input")

        no_hash = _input_report(self.bindings, self.material)
        del no_hash["input"]["artifact"]["sha256"]
        result = review_checks.bind_inputs(self.root, no_hash, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertEqual(result["findings"][0]["code"], "E_FIELD_MISSING")
        self.assertEqual(result["findings"][0]["path"], "/input/artifact")
        self.assertIn("AC-154/c1", result["findings"][0]["message"])

        # 文件名像快照不等于已注册：孤立 .rev9.json 不能被绑定。
        isolated = _write_artifact(
            self.root, "drawings/DRW-0001.rev9.json", b'{"prd": {"id": "x"}}\n',
        )
        with self.assertRaises(review_store.StoreError) as raised:
            review_store.read_registered(self.root, "drawing", "DRW-0001", 9)
        self.assertEqual(raised.exception.code, "E_FIELD_MISSING")
        self.assertIn("没有注册记录", raised.exception.detail)
        isolated_report = _input_report(self.bindings, self.material)
        isolated_report["input"]["artifact"].update({
            "rev": 9, "label": isolated["label"], "path": isolated["path"],
            "sha256": isolated["sha256"], "bytes_len": isolated["bytes_len"],
        })
        result = review_checks.bind_inputs(self.root, isolated_report, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertTrue(result["stale"])
        self.assertIn("没有注册记录", _messages(result))

        # 材料 label 必须是可复核的仓库相对路径：逻辑名不算绑定。
        logical = _input_report(self.bindings, self.material)
        logical["input"]["materials"] = {"channel": "0" * 64}
        result = review_checks.bind_inputs(self.root, logical, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertIn("仓库相对路径", _messages(result))

        # 图纸内容哈希不能由文件自证：账本 json_hash 与快照字节必须一致。
        target = self.root / "drawings" / "DRW-0001.rev1.json"
        original = target.read_bytes()
        self.assertEqual(
            review_store.registered_content_hash(
                self.root, "drawing", "DRW-0001", 1,
            ),
            _HEX,
        )
        tampered = json.loads(original.decode("utf-8"))
        tampered["architecture"] = {"note": "改了内容但保留 drawing_hash"}
        target.write_bytes(
            (json.dumps(tampered, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        )
        with self.assertRaises(review_store.StoreError) as raised:
            review_store.registered_content_hash(
                self.root, "drawing", "DRW-0001", 1,
            )
        self.assertIn("账本事件不符", raised.exception.detail)

        # 已注册图纸缺 prd pin：上游集合不可核 → 拒，不是“没有上游”。
        without_pin = dict(tampered)
        without_pin.pop("prd", None)
        target.write_bytes(
            (json.dumps(without_pin, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        )
        with self.assertRaises(review_store.StoreError) as raised:
            review_store.registered_upstream_pins(
                self.root, "drawing", "DRW-0001", 1,
            )
        self.assertIn("缺 prd 上游 pin", raised.exception.detail)

        # rubric 版本是输入：与当前 rubric 不符即拒（不能只信报告声明）。
        wrong_rubric = _input_report(self.bindings, self.material)
        wrong_rubric["input"]["rubric"] = "codist/review-rubric@0"
        result = review_checks.bind_inputs(self.root, wrong_rubric, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertEqual(result["findings"][0]["path"], "/input/rubric")
        self.assertIn(review_schema.RUBRIC, _messages(result))

    def test_c2(self) -> None:
        """c2：评审后改制品/上游 → stale 且拒，不降级成 warning。"""
        report = _input_report(self.bindings, self.material)
        baseline = review_checks.bind_inputs(self.root, report, _SCOPE)
        self.assertTrue(baseline["ok"], baseline)
        self.assertFalse(baseline["stale"])

        # 删掉上游 pin 不能绕过 stale：权威 pin 从已注册制品字节里取。
        no_pins = _input_report(self.bindings, self.material)
        no_pins["input"]["pins"] = []
        result = review_checks.bind_inputs(self.root, no_pins, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertIn("上游 pin 缺失", _messages(result))
        self.assertTrue(result["findings"])
        self.assertEqual(
            {item["code"] for item in result["findings"]}, {"E_FIELD_MISSING"},
        )
        self.assertEqual(
            {item["path"] for item in result["findings"]}, {"/input/pins"},
        )
        without_prd = _input_report(self.bindings, self.material)
        without_prd["input"]["pins"] = [
            pin for pin in without_prd["input"]["pins"] if pin["kind"] != "prd"
        ]
        result = review_checks.bind_inputs(self.root, without_prd, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertIn("PRD-0001", _messages(result))
        self.assertIn("上游 pin 缺失", _messages(result))

        # 图纸的 architecture.arch 也是权威上游：删 ARCH pin 同样拒。
        without_arch = _input_report(self.bindings, self.material)
        without_arch["input"]["pins"] = [
            pin for pin in without_arch["input"]["pins"] if pin["kind"] != "arch"
        ]
        result = review_checks.bind_inputs(self.root, without_arch, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertIn("ARCH-0001", _messages(result))
        self.assertIn("上游 pin 缺失", _messages(result))

        # 评审后同一 rev 的字节被改：结论作废。
        target = self.root / "drawings" / "DRW-0001.rev1.json"
        before = target.read_bytes()
        target.write_bytes(before + b"tampered\n")
        result = review_checks.bind_inputs(self.root, report, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertTrue(result["stale"])
        self.assertEqual(result["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(result["findings"][0]["severity"], "block")
        self.assertNotIn(
            "warning", {item["severity"].lower() for item in result["findings"]}
        )
        self.assertEqual(result["findings"][0]["code"], "E_REVIEW_RECORD_STALE")
        self.assertIn("AC-154/c2", result["findings"][0]["message"])

        # 恢复字节后再核：上游 PRD 升版使 pin 变 stale。
        target.write_bytes(before)
        self.assertTrue(review_checks.bind_inputs(self.root, report, _SCOPE)["ok"])
        _write_artifact(
            self.root, "prd/PRD-0001.rev2.json", b"PRD-0001 rev2\n",
        )
        registry = json.loads(
            (self.root / "prd" / "REGISTRY.json").read_text(encoding="utf-8")
        )
        registry["entries"].append({
            "prd_id": "PRD-0001", "revision": 2,
            "prd_hash": _sha(b"PRD-0001 rev2\n"),
        })
        _write_json(self.root / "prd" / "REGISTRY.json", registry)
        result = review_checks.bind_inputs(self.root, report, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertTrue(result["stale"])
        self.assertEqual(result["code"], "E_REVIEW_RECORD_STALE")
        self.assertIn("rev2", _messages(result))
        self.assertIn("上游已升版", _messages(result))

        # 材料清单在评审后改过，同样是 block 级 stale。
        registry = json.loads(
            (self.root / "prd" / "REGISTRY.json").read_text(encoding="utf-8")
        )
        registry["entries"] = registry["entries"][:1]
        _write_json(self.root / "prd" / "REGISTRY.json", registry)
        (self.root / "prd" / "PRD-0001.rev2.json").unlink()
        (self.root / "docs" / "material.md").write_bytes(b"material v2\n")
        result = review_checks.bind_inputs(self.root, report, _SCOPE)
        self.assertTrue(result["stale"])
        self.assertEqual(result["code"], "E_REVIEW_RECORD_STALE")
        self.assertIn("材料", _messages(result))

        # 改快照、同步改报告里的字节哈希、再删 ARCH pin：内容复核仍判 stale，
        # 不能拿“当前文件 + 报告”互相自证。
        (self.root / "docs" / "material.md").write_bytes(b"material v1\n")
        rebound = _input_report(self.bindings, self.material)
        target = self.root / "drawings" / "DRW-0001.rev1.json"
        document = json.loads(target.read_text(encoding="utf-8"))
        document["architecture"] = {}  # 删掉 ARCH pin
        target.write_text(
            json.dumps(document, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n",
        )
        changed = target.read_bytes()
        rebound["input"]["artifact"].update({
            "sha256": _sha(changed), "bytes_len": len(changed),
        })
        rebound["input"]["pins"] = [
            pin for pin in rebound["input"]["pins"] if pin["kind"] != "arch"
        ]
        result = review_checks.bind_inputs(self.root, rebound, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertTrue(result["stale"])
        self.assertIn("内容哈希", _messages(result))

    def test_c3(self) -> None:
        """c3：coverage 缺 scope 里的一条 AC → 拒（不用报告自证覆盖）。"""
        report = _input_report(self.bindings, self.material)
        report["coverage"]["ac_refs"] = ["AC-153"]
        # 报告自己说覆盖了别的 AC 也不能替代 scope 里的 AC-154。
        report["coverage"]["ac_refs"].append("AC-999")
        result = review_checks.bind_inputs(self.root, report, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertFalse(result["stale"])
        paths = [(item["code"], item["path"]) for item in result["findings"]]
        self.assertIn(("E_FIELD_MISSING", "/coverage/ac_refs"), paths)
        self.assertIn("AC-154", _messages(result))
        self.assertIn("AC-154/c3", _messages(result))

        # 缺 scope：不拿报告里的 coverage 自证，直接拒。
        no_scope = review_checks.bind_inputs(self.root, report, None)
        self.assertFalse(no_scope["ok"])
        self.assertEqual(no_scope["findings"][0]["code"], "E_FIELD_MISSING")
        self.assertEqual(no_scope["findings"][0]["path"], "/scope")

        # scope 里有坏项：拒，不能静默丢掉后缩小覆盖范围。
        bad_scope = dict(_SCOPE)
        bad_scope["ac_refs"] = ["AC-153", None]
        result = review_checks.bind_inputs(self.root, report, bad_scope)
        self.assertFalse(result["ok"])
        self.assertEqual(result["findings"][0]["code"], "E_TYPE_MISMATCH")
        self.assertEqual(result["findings"][0]["path"], "/scope/ac_refs")
        self.assertIn("不可核", result["findings"][0]["message"])

        # 显式 null 不是“空范围”：四个面都要拒，不能静默当成空。
        for field in review_schema.COVERAGE_FIELDS:
            with self.subTest(field=field):
                null_scope = dict(_SCOPE)
                null_scope[field] = None
                result = review_checks.bind_inputs(self.root, report, null_scope)
                self.assertFalse(result["ok"])
                self.assertEqual(result["findings"][0]["code"], "E_TYPE_MISMATCH")
                self.assertEqual(result["findings"][0]["path"], f"/scope/{field}")

    def test_c4(self) -> None:
        """c4：coverage 完整覆盖 scope → 放行（且哈希与当前注册版本一致）。"""
        report = _input_report(self.bindings, self.material)
        result = review_checks.bind_inputs(self.root, report, _SCOPE)
        self.assertEqual(result["findings"], [])
        self.assertTrue(result["ok"])
        self.assertFalse(result["stale"])
        self.assertEqual(result["code"], "")
        covered = result["coverage"]
        for field, items in _SCOPE.items():
            with self.subTest(field=field):
                self.assertTrue(
                    set(items) <= set(covered[field]),
                    f"{field} 没覆盖全：{sorted(set(items) - set(covered[field]))}",
                )
        # 绑定的是字节哈希，不是路径：读注册产物的入口返回的就是同一串哈希。
        current = review_store.read_registered(self.root, "drawing", "DRW-0001", 1)
        self.assertEqual(current["sha256"], report["input"]["artifact"]["sha256"])
        self.assertEqual(current["bytes_len"], report["input"]["artifact"]["bytes_len"])
        self.assertEqual(
            sorted(current), ["bytes_len", "label", "path", "sha256"],
        )
        # pin 的 hash 是**内容哈希**（不是文件字节哈希）：与注册表值一致。
        self.assertEqual(
            review_store.registered_content_hash(
                self.root, "prd", "PRD-0001", 1,
            ),
            self.bindings["prd:1"]["content"],
        )
        self.assertEqual(
            review_store.registered_content_hash(
                self.root, "arch", "ARCH-0001", 1,
            ),
            self.bindings["arch:1"]["content"],
        )
        # 里程碑计划的上游 pin 是 prd + arch（两者都要在报告里）。
        _write_json(self.root / "docs" / "plan.milestones.json", {
            "prd": {"id": "PRD-0001", "rev": 1,
                    "hash": self.bindings["prd:1"]["content"]},
            "arch": {"id": "ARCH-0001", "rev": 1,
                     "hash": self.bindings["arch:1"]["content"]},
            "milestones": [],
        })
        plan_pins = review_store.registered_upstream_pins(
            self.root, "milestones", "PLAN", 1,
        )
        self.assertEqual(
            [(pin["kind"], pin["id"], pin["hash"]) for pin in plan_pins],
            [
                ("prd", "PRD-0001", self.bindings["prd:1"]["content"]),
                ("arch", "ARCH-0001", self.bindings["arch:1"]["content"]),
            ],
        )
        # 真实 producer 产物能被消费者正确解析（R15）：计划钉的 ARCH/PRD 内容哈希
        # 与从已注册字节重算的值一致；上游 pin 从已注册 ARCH 机器块读出来。
        plan = json.loads(
            (ROOT / "docs" / "plan.milestones.json").read_text(encoding="utf-8")
        )
        plan_arch = plan["arch"]
        self.assertEqual(
            review_store.registered_content_hash(
                ROOT, "arch", plan_arch["id"], plan_arch["rev"],
            ),
            plan_arch["hash"],
        )
        real_arch_rev = review_store.latest_revision(ROOT, "arch", "ARCH-0001")
        self.assertEqual(real_arch_rev, plan_arch["rev"])
        real_pins = review_store.registered_upstream_pins(
            ROOT, "arch", "ARCH-0001", real_arch_rev,
        )
        self.assertTrue(real_pins, "真实 ARCH 没有 prd pin")
        self.assertEqual(real_pins[0], {
            "kind": "prd", "id": plan["prd"]["id"], "rev": plan["prd"]["rev"],
            "hash": plan["prd"]["hash"],
        })
        self.assertEqual(
            review_store.registered_content_hash(
                ROOT, "prd", real_pins[0]["id"], real_pins[0]["rev"],
            ),
            real_pins[0]["hash"],
        )

        # 里程碑计划是单文件：已确认的计划也能完整绑定（内容凭据 + prd/arch pin）。
        _ledger_event(self.root, "milestones.confirmed", {
            "prd_id": "PRD-0001", "prd_rev": 1, "milestone_count": 0,
            "requirement_count": 0,
            "arch": {"id": "ARCH-0001", "rev": 1,
                     "hash": self.bindings["arch:1"]["content"]},
        }, object_rev=1)
        plan = {
            "schema": "codist/plan-milestones@2",
            "prd": {"id": "PRD-0001", "rev": 1,
                    "hash": self.bindings["prd:1"]["content"]},
            "arch": {"id": "ARCH-0001", "rev": 1,
                     "hash": self.bindings["arch:1"]["content"]},
            "milestones": [],
            "requirement_milestone": {},
        }
        _write_json(self.root / "docs" / "plan.milestones.json", plan)
        plan_bytes = (self.root / "docs" / "plan.milestones.json").read_bytes()
        plan_report = _valid_report()
        plan_report["type"] = "milestones"
        plan_report["input"]["artifact"] = {
            "kind": "milestones", "id": "PLAN", "rev": 1,
            "label": "docs/plan.milestones.json",
            "sha256": _sha(plan_bytes), "bytes_len": len(plan_bytes),
            "path": "docs/plan.milestones.json",
        }
        plan_report["input"]["pins"] = [
            {"kind": "prd", "id": "PRD-0001", "rev": 1,
             "hash": self.bindings["prd:1"]["content"]},
            {"kind": "arch", "id": "ARCH-0001", "rev": 1,
             "hash": self.bindings["arch:1"]["content"]},
        ]
        plan_report["input"]["materials"] = {"docs/material.md": self.material["sha256"]}
        result = review_checks.bind_inputs(self.root, plan_report, _SCOPE)
        self.assertEqual(result["findings"], [])
        self.assertTrue(result["ok"], result)
        self.assertFalse(result["stale"])

        # 保持 prd/arch pin 不变、改计划正文（多一个里程碑）后重绑字节哈希：
        # 计数对账与确认事件不一致 → 仍判 stale。
        tampered_plan = dict(plan)
        tampered_plan["milestones"] = [{"id": "M1", "after": [], "title": "偷加"}]
        _write_json(self.root / "docs" / "plan.milestones.json", tampered_plan)
        tampered_bytes = (self.root / "docs" / "plan.milestones.json").read_bytes()
        rebound_plan = json.loads(json.dumps(plan_report))
        rebound_plan["input"]["artifact"].update({
            "sha256": _sha(tampered_bytes), "bytes_len": len(tampered_bytes),
        })
        result = review_checks.bind_inputs(self.root, rebound_plan, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertTrue(result["stale"])
        self.assertIn("计划正文与确认事件不一致", _messages(result))


def _messages(result: dict) -> str:
    return "\n".join(item["message"] for item in result["findings"])


# --------------------------------------------------------------------------- #
# T10/T11 的题面夹具：报告骨架 + 机器事实（全部在 tempfile 里生成，跑完即删）
# --------------------------------------------------------------------------- #

_ANCHOR_PRD = "codist/2026-11-11-m6-review#07"
_ANCHOR_ARCH = "codist/2026-11-11-m6-review#09"
_ANCHOR_DRAW = "codist/2026-11-11-m6-review#11"


def _rubric_report(report_type: str, **overrides: object) -> dict:
    """一份最小 ``@2`` 报告骨架：题面段与 findings 由各用例覆盖。"""
    report = _valid_report()
    report.update({"type": report_type, "findings": [], "rubric": {}})
    report.update(overrides)
    return report


def _six_answers(**overrides: object) -> dict:
    """PRD 六问的齐全答案：默认全部 clear，每问都带可解析锚点。"""
    answers: dict = {
        question.id: {"verdict": "clear", "evidence": [_ANCHOR_PRD]}
        for question in review_rubric.PRD_BASELINE_QUESTIONS
    }
    answers.update(overrides)
    return answers


def _stage_root(
    testcase: unittest.TestCase, stage: str, *,
    drawing_id: str = "DRW-0007",
    req_refs: tuple[str, ...] = ("REQ-140",),
    ac_refs: tuple[str, ...] = ("AC-157",),
) -> Path:
    """按 stage 铺账本 + 注册表 + 图纸快照（scope 是影响面与 AC 覆盖的事实来源）。"""
    temporary = tempfile.TemporaryDirectory()
    testcase.addCleanup(temporary.cleanup)
    root = Path(temporary.name) / "repo"
    root.mkdir()
    _seed_stage(root, stage, drawing_id=drawing_id)
    _seed_registries(
        root, prd_revisions=(1,), arch_revisions=(1,), drawing_revisions=(1,),
        drawing_id=drawing_id,
    )
    _write_json(root / "drawings" / f"{drawing_id}.rev1.json", {
        "schema": "codist/drawing-json@1", "drawing_id": drawing_id, "revision": 1,
        "scope": {"req_refs": list(req_refs), "ac_refs": list(ac_refs)},
        "tasks": [{"task_id": "T01", "traces": {"ac_refs": list(ac_refs)}}],
        "architecture": {"entrypoints": []},
    })
    _write_json(root / "docs" / "plan.milestones.json", {
        "schema": "codist/plan-milestones@2",
        "prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64},
        "arch": {"id": "ARCH-0001", "rev": 1, "hash": "b" * 64},
        "milestones": [{"id": "M1", "after": [], "title": "夹具"}],
        "requirement_milestone": {req: "M1" for req in req_refs},
    })
    return root


def _delta_report(level: str, delta: dict, **overrides: object) -> dict:
    report = _rubric_report("prd", mode="delta")
    report["conclusion"] = "pass"
    report["input"]["artifact"]["path"] = "prd/PRD-0001.md"
    report["rubric"] = {"delta": delta}
    report.update(overrides)
    report["rubric"] = {"delta": delta}
    return report


def _arch_facts() -> tuple[dict, dict]:
    """ARCH 机器块与图纸机器块（四类候选都能从它们算出来）。"""
    arch = {
        "schema": "codist/arch@3", "arch_id": "ARCH-0001", "revision": 1,
        "prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64},
        "components": [
            {"id": "alpha", "req_refs": ["REQ-140"]},
            {"id": "beta", "req_refs": []},
        ],
        "layers": [{"id": "domain"}, {"id": "service"}],
        "modules": [{"id": "m1", "component": "alpha", "layer": "domain"}],
        "technology": [
            {"point": "storage", "reason": "还没定"},
            {"point": "transport", "reason": "定了", "decision": "http"},
        ],
    }
    drawing = {
        "schema": "codist/drawing-json@1", "drawing_id": "DRW-0007", "revision": 1,
        "scope": {"req_refs": ["REQ-140"], "ac_refs": ["AC-157"]},
        "tasks": [],
        "architecture": {"entrypoints": [
            {"id": "EP-01", "kind": "cli",
             "invoke": "{python} -m codist.zzz check"},
        ]},
    }
    return arch, drawing


def _arch_root(testcase: unittest.TestCase) -> Path:
    """注册事实夹具：计划 pin + 已注册 PRD/ARCH/图纸快照。"""
    temporary = tempfile.TemporaryDirectory()
    testcase.addCleanup(temporary.cleanup)
    root = Path(temporary.name) / "repo"
    root.mkdir()
    _seed_registries(
        root, prd_revisions=(1,), arch_revisions=(1,), drawing_revisions=(1,),
        drawing_id="DRW-0007",
    )
    arch, drawing = _arch_facts()
    prd = {
        "prd_id": "PRD-0001", "revision": 1,
        "requirements": [
            {"req_id": "REQ-140", "acceptance": ["AC-157"]},
            {"req_id": "REQ-141", "acceptance": ["AC-158"]},
        ],
        "acceptance": [],
    }
    _write_json(root / "prd" / "PRD-0001.rev1.json", {
        "schema": "codist/prd-artifact@1", "prd_id": "PRD-0001", "revision": 1,
        "prd_hash": "a" * 64, "digest": "a" * 64, "machine": prd,
    })
    body = json.dumps(arch, ensure_ascii=False, indent=2)
    (root / "arch" / "ARCH-0001.rev1.md").write_text(
        f"# ARCH-0001 rev1\n\n```codist-arch\n{body}\n```\n", encoding="utf-8",
    )
    _write_json(root / "drawings" / "DRW-0007.rev1.json", drawing)
    _write_json(root / "docs" / "plan.milestones.json", {
        "schema": "codist/plan-milestones@2",
        "prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64},
        "arch": {"id": "ARCH-0001", "rev": 1, "hash": "b" * 64},
        "milestones": [{"id": "M1", "after": [], "title": "夹具"}],
        "requirement_milestone": {"REQ-140": "M1"},
    })
    return root


def _arch_report(
    lines: dict, findings: list | None = None, rubric: dict | None = None,
    conclusion: str = "pass",
) -> dict:
    report = _rubric_report("arch", conclusion=conclusion)
    report["coverage"] = {
        "anchors": [_ANCHOR_ARCH], "req_refs": ["REQ-134"],
        "ac_refs": ["AC-159"], "tasks": [], "lines": lines,
    }
    report["findings"] = list(findings or [])
    report["rubric"] = rubric if rubric is not None else {"omissions": []}
    return report


def _arch_line(name: str, conclusion: str = "pass") -> dict:
    return {
        "conclusion": conclusion,
        "focus": list(review_rubric.ARCH_LINE_FOCUS[name]),
        "evidence": [_ANCHOR_ARCH],
    }


def _arch_candidates() -> list[dict]:
    arch, drawing = _arch_facts()
    prd = {
        "requirements": [
            {"req_id": "REQ-140", "acceptance": ["AC-157"]},
            {"req_id": "REQ-141", "acceptance": ["AC-158"]},
        ],
    }
    return review_checks.arch_omission_candidates(prd, arch, [drawing])


def _judged_candidates(candidates: list[dict]) -> list[dict]:
    return [
        {
            "kind": item["kind"], "subject": item["subject"],
            "severity": "P1", "evidence": [_ANCHOR_ARCH],
        }
        for item in candidates
    ]


def _milestone_facts() -> tuple[dict, dict, list[dict]]:
    """里程碑计划 + PRD 机器块 + 已注册图纸快照（l0 覆盖评估的输入）。"""
    plan = {
        "milestone": "M6",
        "prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64},
        "arch": {"id": "ARCH-0001", "rev": 1, "hash": "b" * 64},
        "requirement_milestone": {"REQ-132": "M6"},
    }
    prd = {"requirements": [
        {"req_id": "REQ-132", "acceptance": ["AC-157"]},
    ]}
    drawings = [{
        "drawing_id": "DRW-0007",
        "scope": {"req_refs": ["REQ-132"], "ac_refs": ["AC-157"]},
        "tasks": [{"task_id": "T10", "traces": {"ac_refs": ["AC-157"]}}],
    }]
    return plan, prd, drawings


def _milestone_report(
    mode: str, *, patterns: dict | None = None, delta: dict | None = None,
    findings: list | None = None,
) -> dict:
    report = _rubric_report("milestones", mode=mode)
    report["conclusion"] = "pass"
    milestone: dict = {}
    if patterns is not None:
        milestone["patterns"] = patterns
    if delta is not None:
        milestone["delta"] = delta
    report["rubric"] = {"milestone": milestone}
    report["findings"] = list(findings or [])
    return report


def _pattern_answers(**overrides: object) -> dict:
    answers = {
        pattern.id: {"hit": False, "evidence": [_ANCHOR_DRAW]}
        for pattern in review_rubric.MILESTONE_PATTERNS
    }
    answers.update(overrides)
    return answers


def _milestone_delta(**overrides: object) -> dict:
    delta = {
        "to_state": "M6 收口：评审四类题面可复跑",
        "drawing_advice": [{
            "drawing": "DRW-0016", "task": "T11", "action": "升版到 rev5",
            "reason": "最小改动：只补 T11 的题面交付物",
        }],
    }
    delta.update(overrides)
    return delta


def _drawing_block(schema: str = "codist/drawing@7") -> dict:
    return {
        "schema": schema, "drawing_id": "DRW-0007",
        "scope": {"req_refs": ["REQ-136"], "ac_refs": ["AC-160", "AC-161"]},
        "architecture": {
            "modules": [{"id": "review_rubric", "layer": "domain"}],
            "entrypoints": [{
                "id": "EP-01", "kind": "cli",
                "invoke": "{python} -m codist.review_rubric check",
            }],
        },
        "tasks": [{"task_id": "T11"}],
    }


def _arch_for_drawing() -> dict:
    return {
        "modules": [{"id": "review_rubric", "layer": "domain", "component": "alpha"}],
        "layers": [{"id": "domain"}, {"id": "service"}],
    }


def _drawing_report(
    ac_verdicts: dict, findings: list | None = None,
) -> dict:
    answers = {
        question.id: {"verdict": "clear", "evidence": [_ANCHOR_DRAW]}
        for question in review_rubric.DRAWING_QUESTIONS
    }
    answers["drawing-four#2"]["wiring"] = "EP-08 e2e 真跑 review check"
    answers["drawing-four#4"]["tasks"] = ["T10", "T11"]
    report = _rubric_report("drawing", conclusion="pass")
    report["coverage"] = {
        "anchors": [_ANCHOR_DRAW], "req_refs": ["REQ-136"],
        "ac_refs": ["AC-160", "AC-161"], "tasks": ["DRW-0007/T11"],
    }
    report["findings"] = list(findings or [])
    report["rubric"] = {"questions": answers, "ac_verdicts": ac_verdicts}
    return report


def _strong_ac(*refs: str) -> dict:
    return {
        ref: {"verdict": "strong", "evidence": [ref]} for ref in refs
    }


class PrdBaseline(unittest.TestCase):
    """AC-157：PRD baseline 六问，固定码 + 锚点/REQ 证据。"""

    def test_c1(self) -> None:
        """c1：六问缺一问被拒，且点名缺的题面与固定码。"""
        answers = _six_answers()
        missing = review_rubric.PRD_BASELINE_QUESTIONS[-1]
        del answers[missing.id]
        report = _rubric_report("prd", conclusion="pass")
        report["rubric"] = {"questions": answers}
        result = review_checks.prd_baseline(ROOT, report, omissions=[])
        self.assertFalse(result["ok"], result)
        codes = [item["code"] for item in result["findings"]]
        self.assertIn("E_RUBRIC_QUESTION_MISSING", codes)
        finding = next(
            item for item in result["findings"]
            if item["path"] == f"/rubric/questions/{missing.id}"
        )
        self.assertIn(missing.code, finding["message"])
        self.assertIn("证据", finding["message"])
        self.assertTrue(finding["fix"].strip(), "每个码都必须带可执行 fix")

        # 六问齐全（同一形状）时放行：拒绝点是缺题面，不是“PRD 一律拒”。
        full = _rubric_report("prd", conclusion="pass")
        full["rubric"] = {"questions": _six_answers()}
        self.assertTrue(
            review_checks.prd_baseline(ROOT, full, omissions=[])["ok"],
        )
        # 六问的固定码互不相同，且都能在唯一码表里找到。
        question_codes = [q.code for q in review_rubric.PRD_BASELINE_QUESTIONS]
        self.assertEqual(len(set(question_codes)), 6)
        for code in question_codes:
            self.assertIn(code, review_rubric.RULES)
            self.assertTrue(review_rubric.RULES[code].fix.strip())

    def test_c2(self) -> None:
        """c2：finding 无锚点/REQ 证据被拒（答案证据同样要可解析）。"""
        report = _rubric_report("prd", conclusion="pass")
        report["findings"] = [{
            "code": "E_RUBRIC_PRD_ANCHOR", "severity": "P1",
            "path": "/requirements/REQ-132", "message": "锚点读错了",
        }]
        report["rubric"] = {"questions": _six_answers(**{
            "prd-baseline#1": {"verdict": "finding", "evidence": [_ANCHOR_PRD]},
        })}
        result = review_checks.prd_baseline(ROOT, report, omissions=[])
        self.assertFalse(result["ok"], result)
        self.assertEqual(
            [item["code"] for item in result["findings"]],
            ["E_RUBRIC_EVIDENCE_MISSING"],
        )
        self.assertEqual(result["findings"][0]["path"], "/findings/0/evidence")
        self.assertIn("锚点", result["findings"][0]["message"])

        # 答案里写一句“见讨论”不算证据：解析不到锚点/REQ 就拒。
        bad_answer = _rubric_report("prd", conclusion="pass")
        bad_answer["rubric"] = {"questions": _six_answers(**{
            "prd-baseline#2": {"verdict": "clear", "evidence": ["见讨论"]},
        })}
        result = review_checks.prd_baseline(ROOT, bad_answer, omissions=[])
        self.assertFalse(result["ok"])
        self.assertEqual(
            result["findings"][0]["path"], "/rubric/questions/prd-baseline#2/evidence",
        )
        # 判为 finding 却没有同码 finding：判级与 finding 只能有一处。
        unbound = _rubric_report("prd", conclusion="pass")
        unbound["rubric"] = {"questions": _six_answers(**{
            "prd-baseline#5": {"verdict": "finding", "evidence": ["REQ-132"]},
        })}
        result = review_checks.prd_baseline(ROOT, unbound, omissions=[])
        self.assertFalse(result["ok"])
        self.assertIn("E_RUBRIC_ANSWER_UNBOUND", [i["code"] for i in result["findings"]])

        # 带 REQ 证据的 finding 与答案同码时通过。
        good = _rubric_report("prd", conclusion="pass")
        good["findings"] = [{
            "code": "E_RUBRIC_PRD_ANCHOR", "severity": "P1",
            "path": "/requirements/REQ-132", "message": "锚点读错了",
            "evidence": [_ANCHOR_PRD, "REQ-132"],
        }]
        good["rubric"] = {"questions": _six_answers(**{
            "prd-baseline#1": {"verdict": "finding", "evidence": [_ANCHOR_PRD]},
        })}
        self.assertTrue(review_checks.prd_baseline(ROOT, good, omissions=[])["ok"])

    def test_c3(self) -> None:
        """c3：声称遗漏但机器候选集里没有 → 降级 P2；在候选集里 → 真缺口。"""
        claim = {
            "code": "E_RUBRIC_PRD_OMITTED", "severity": "P1",
            "path": "/omissions/REQ-999", "message": "这里少了一条需求",
            "subject": "REQ-999", "evidence": [_ANCHOR_PRD],
        }
        report = _rubric_report("prd", conclusion="pass")
        report["findings"] = [dict(claim)]
        report["rubric"] = {"questions": _six_answers(**{
            "prd-baseline#3": {"verdict": "finding", "evidence": [_ANCHOR_PRD]},
        })}
        result = review_checks.prd_baseline(
            ROOT, report, omissions=[{"req": "REQ-140", "anchor": _ANCHOR_PRD}],
        )
        self.assertTrue(result["ok"], result)
        self.assertEqual(
            [(item["code"], item["severity"]) for item in result["findings"]],
            [("E_RUBRIC_OMISSION_UNGROUNDED", "P2")],
        )
        self.assertIn("候选集", result["findings"][0]["message"])
        self.assertEqual(result["payload"]["downgraded"], ["REQ-999"])

        # 候选集内的遗漏是真缺口：不降级（严重级由报告自己的 finding 承载）。
        grounded = _rubric_report("prd", conclusion="pass")
        grounded["findings"] = [dict(claim, subject="REQ-140")]
        grounded["rubric"] = dict(report["rubric"])
        result = review_checks.prd_baseline(
            ROOT, grounded, omissions=[{"req": "REQ-140"}],
        )
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["payload"]["grounded"], ["REQ-140"])

        # 机器候选集真的从注册事实算：锚点判 prd 但注册 PRD 里没有那条 REQ。
        root = _arch_root(self)
        (root / "reqdiscuss" / "codist").mkdir(parents=True)
        _write_json(root / "reqdiscuss" / "codist" / "coverage.json", {
            "anchors": {
                _ANCHOR_PRD: {"title": "夹具", "verdict": "prd", "target": "REQ-142"},
                "codist/2026-11-11-m6-review#08": {
                    "title": "已有", "verdict": "prd", "target": "REQ-140",
                },
            },
        })
        candidates, problems = review_checks.prd_omission_candidates(root)
        self.assertEqual(problems, [], "候选集读取不应有缺口")
        self.assertEqual([item["req"] for item in candidates], ["REQ-142"])
        self.assertEqual(candidates[0]["anchor"], _ANCHOR_PRD)

    def test_c4(self) -> None:
        """c4：六问齐全且证据可解析 → 放行（题面段仍是合法 @2 报告）。"""
        answers = _six_answers()
        report = _rubric_report("prd", conclusion="pass")
        report["rubric"] = {"questions": answers}
        result = review_checks.prd_baseline(ROOT, report, omissions=[])
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["code"], "")
        self.assertEqual(
            result["payload"]["questions"],
            [question.id for question in review_rubric.PRD_BASELINE_QUESTIONS],
        )
        # 六问齐全的报告仍是合法的 codist/review@2（题面段是可选字段）。
        problems, data = review_schema.validate_report(report)
        self.assertEqual(problems, [])
        self.assertTrue(data)
        # 同一份报告反复校验逐字节相同（R22）：题面段也参与稳定序列化。
        self.assertEqual(review_schema.validate_report(report)[1], data)
        # 未登记字段仍然拒：可选题面段不是“什么键都能进”。
        broken = dict(report, extra_section={})
        self.assertTrue(review_schema.validate_report(broken)[0])
        # 题面段是对象：null/字符串/数组/数字都不能借白名单混进来。
        for bad_rubric in (None, "题面", [], 1):
            with self.subTest(rubric=bad_rubric):
                bad = dict(report)
                bad["rubric"] = bad_rubric
                self.assertTrue(review_schema.validate_report(bad)[0])


class PrdDelta(unittest.TestCase):
    """AC-158：PRD delta 只审 diff；档位由机器算；出口按档位校验。"""

    def test_c1(self) -> None:
        """c1：delta 报告缺 diff 段被拒。"""
        root = _stage_root(self, "已出图未开工")
        delta = {
            "level": "已出图未开工", "exits": ["drawing_revise"],
        }
        result = review_checks.check_prd_delta(root, _delta_report("已出图未开工", delta))
        self.assertFalse(result["ok"], result)
        self.assertEqual(
            [item["code"] for item in result["findings"]],
            ["E_RUBRIC_DELTA_DIFF_MISSING"],
        )
        self.assertEqual(result["findings"][0]["path"], "/rubric/delta/diff")

        # 畸形 diff 不能“洗成没有变更”：未知分段、坏条目都按输入错误拒。
        malformed = {
            "diff": {"unexpected": 1}, "level": "已出图未开工",
            "exits": ["drawing_revise"],
        }
        result = review_checks.check_prd_delta(
            root, _delta_report("已出图未开工", malformed),
        )
        self.assertFalse(result["ok"], result)
        self.assertIn("未登记分段", _messages(result))
        # removed 里塞对象不能被静默过滤（否则可绕开三处下游处置）。
        sneaky = {
            "diff": {"requirements": {"removed": [{"id": "REQ-140"}]}},
            "level": "已出图未开工", "exits": ["drawing_revise"],
        }
        result = review_checks.check_prd_delta(
            root, _delta_report("已出图未开工", sneaky),
        )
        self.assertFalse(result["ok"])
        self.assertIn("非 REQ id", _messages(result))

        # 显式 null 不是“没写这段”：字段存在就必须是数组，不能按空变更放过。
        null_diff = {
            "diff": {"requirements": {"removed": None, "changed": None}},
            "level": "已出图未开工", "exits": ["drawing_revise"],
        }
        result = review_checks.check_prd_delta(
            root, _delta_report("已出图未开工", null_diff),
        )
        self.assertFalse(result["ok"], result)
        self.assertIn("显式 null", _messages(result))

    def test_c2(self) -> None:
        """c2：删除 REQ 未给图纸/代码/ARCH 三处下游处置被拒。"""
        root = _stage_root(self, "已完工")
        delta = {
            "diff": {"requirements": {"added": [], "removed": ["REQ-140"],
                                      "changed": []}},
            "level": "已完工",
            "exits": ["conflict_first", "milestone_adjust", "drawing_revise"],
            "dispositions": {"REQ-140": {"drawing": "DRW-0007"}},
        }
        result = review_checks.check_prd_delta(root, _delta_report("已完工", delta))
        self.assertFalse(result["ok"], result)
        self.assertEqual(
            [item["code"] for item in result["findings"]],
            ["E_RUBRIC_DELTA_DISPOSITION"],
        )
        message = result["findings"][0]["message"]
        self.assertIn("code", message)
        self.assertIn("arch", message)
        self.assertEqual(result["payload"]["impact"]["drawings"], ["DRW-0007"])
        self.assertTrue(result["payload"]["impact"]["implemented_code"])

        # 三处齐全但图纸处置没点名真实下游图纸 → 仍拒。
        named_wrong = {
            "diff": delta["diff"], "level": delta["level"],
            "exits": delta["exits"],
            "dispositions": {"REQ-140": {
                "drawing": "DRW-9999", "code": "删实现", "arch": "删组件",
            }},
        }
        result = review_checks.check_prd_delta(
            root, _delta_report("已完工", named_wrong),
        )
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["findings"][0]["code"], "E_RUBRIC_DELTA_DISPOSITION")
        self.assertIn("DRW-0007", result["findings"][0]["message"])

        # 三处处置都点名真实下游 → 通过。
        legal = {
            "diff": delta["diff"], "level": delta["level"],
            "exits": delta["exits"],
            "dispositions": {"REQ-140": {
                "drawing": "DRW-0007 升版到 rev2", "code": "删 src/codist/x.py 的实现",
                "arch": "删 ARCH 组件 alpha",
            }},
        }
        result = review_checks.check_prd_delta(root, _delta_report("已完工", legal))
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["findings"], [])

    def test_c3(self) -> None:
        """c3：报告声明的档位与账本事实不符被拒。"""
        root = _stage_root(self, "已出图未开工")
        delta = {
            "diff": {"requirements": {"added": ["REQ-141"], "removed": [],
                                      "changed": []}},
            "level": "已完工",
            "exits": ["drawing_revise"],
        }
        result = review_checks.check_prd_delta(root, _delta_report("已完工", delta))
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["findings"][0]["code"], "E_RUBRIC_DELTA_LEVEL")
        self.assertIn("已完工", result["findings"][0]["message"])
        self.assertIn("已出图未开工", result["findings"][0]["message"])
        self.assertEqual(result["payload"]["level"], "已出图未开工")

        # 影响面读不到（注册表坏）必须拒：不能把“读失败”当成“没有影响”。
        broken = _stage_root(self, "已出图未开工")
        (broken / "drawings" / "REGISTRY.json").write_text(
            "{not json\n", encoding="utf-8", newline="\n",
        )
        result = review_checks.check_prd_delta(
            broken, _delta_report("已出图未开工", delta),
        )
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["code"], "E_RUBRIC_FACTS_UNREADABLE")
        self.assertIn("注册表读不了", _messages(result))
        # 合并读取缺口时不能丢掉题面结论的 payload（level / required_exits 仍可核）。
        self.assertEqual(result["payload"]["level"], "已出图未开工")
        self.assertIn("required_exits", result["payload"])
        self.assertIn("impact", result["payload"])

        # 计划缺 arch pin：ARCH 组件影响面算不出 → fail-closed，不按“无影响”判。
        no_arch = _stage_root(self, "已出图未开工")
        plan_path = no_arch / "docs" / "plan.milestones.json"
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        plan.pop("arch", None)
        _write_json(plan_path, plan)
        result = review_checks.check_prd_delta(
            no_arch, _delta_report("已出图未开工", delta),
        )
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["code"], "E_RUBRIC_FACTS_UNREADABLE")
        self.assertIn("arch pin", _messages(result))

        # 注册投影只保留旧 revision（账本已 rev2、注册表还 rev1）：旧版会掩盖新版
        # 新增的影响面，同样必须拒，而不是按 rev1 的 scope 算“无影响”。
        stale = _stage_root(self, "已出图未开工")
        _ledger_event(stale, "drawing.validated", {
            "drawing_id": "DRW-0007", "revision": 2,
            "drawing_hash": _HEX, "json_hash": _HEX,
            "prd": {"id": "PRD-0001", "rev": 1, "hash": _HEX},
            "task_ids": ["T01"], "milestone": "M1",
        })
        result = review_checks.check_prd_delta(
            stale, _delta_report("已出图未开工", delta),
        )
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["code"], "E_RUBRIC_FACTS_UNREADABLE")
        self.assertIn("rev2", _messages(result))
        self.assertIn("注册投影", _messages(result))

    def test_c4(self) -> None:
        """c4：出口与档位不匹配（已开工却只给“改架构”）被拒。"""
        root = _stage_root(self, "已开工")
        delta = {
            "diff": {"requirements": {"added": ["REQ-141"], "removed": [],
                                      "changed": []}},
            "level": "已开工",
            "exits": ["arch_amend"],
        }
        result = review_checks.check_prd_delta(root, _delta_report("已开工", delta))
        self.assertFalse(result["ok"], result)
        codes = [item["code"] for item in result["findings"]]
        self.assertTrue(codes and set(codes) == {"E_RUBRIC_DELTA_EXIT"}, codes)
        message = _messages(result)
        self.assertIn("milestone_adjust", message)
        self.assertIn("drawing_revise", message)
        self.assertEqual(
            review_rubric.required_exits("已开工", {}),
            ("milestone_adjust", "drawing_revise"),
        )

    def test_c5(self) -> None:
        """c5：合法 delta（有上一版、档位与出口匹配）通过。"""
        root = _stage_root(self, "已出图未开工")
        legal = {
            "diff": {"requirements": {
                "added": [], "removed": [],
                "changed": [{"id": "REQ-140", "from": "旧说法", "to": "新说法"}],
            }},
            "level": "已出图未开工",
            "exits": ["milestone_adjust", "drawing_revise"],
        }
        result = review_checks.check_prd_delta(
            root, _delta_report("已出图未开工", legal),
        )
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["payload"]["level"], "已出图未开工")
        self.assertEqual(
            result["payload"]["required_exits"],
            ["milestone_adjust", "drawing_revise"],
        )
        # 出口由“档位地板 ∪ 影响面”算：图纸与里程碑都受影响，两个都要有。
        legal["exits"] = ["drawing_revise"]
        missing = review_checks.check_prd_delta(
            root, _delta_report("已出图未开工", legal),
        )
        self.assertFalse(missing["ok"])
        self.assertIn("milestone_adjust", _messages(missing))
        self.assertEqual(result["payload"]["impact"]["drawings"], ["DRW-0007"])
        # 五档闭集与折档规则：六档 stage 的“架构完成”折成五档的“仅架构完成”。
        self.assertEqual(len(review_rubric.PRD_DELTA_LEVELS), 5)
        self.assertEqual(review_rubric.delta_level("架构完成"), "仅架构完成")
        self.assertEqual(review_rubric.delta_level("仅架构"), "仅架构完成")
        self.assertEqual(review_rubric.delta_level("无架构"), "")
        # 已完工代码受影响 → conflict_first 必须排第一。
        self.assertEqual(
            review_rubric.required_exits("已完工", {"implemented_code": True})[0],
            "conflict_first",
        )

        # 序列化不得改变判定：出口优先级是有序声明，写盘再读回必须仍是同一顺序。
        ordered = _delta_report("已完工", {
            "diff": {"requirements": {"changed": [{"id": "REQ-140"}]}},
            "level": "已完工",
            "exits": ["conflict_first", "milestone_adjust", "drawing_revise"],
        })
        problems, data = review_schema.validate_report(ordered)
        self.assertEqual(problems, [])
        restored = json.loads(data.decode("utf-8"))
        self.assertEqual(
            restored["rubric"]["delta"]["exits"],
            ["conflict_first", "milestone_adjust", "drawing_revise"],
        )
        self.assertTrue(review_rubric.prd_delta(
            restored, level="已完工",
            impact={"implemented_code": True, "drawings": ["DRW-0007"]},
        )["ok"])
        self.assertEqual(
            review_schema.serialize_report(restored), data + b"\n",
        )


class ArchReview(unittest.TestCase):
    """AC-159：ARCH 双线独立判、候选集逐条判级、fundamental 禁止降级。"""

    def test_c1(self) -> None:
        """c1：coverage 缺 macro 或 micro 被拒；两条线各自独立入口。"""
        only_macro = _arch_report({"macro": _arch_line("macro")})
        result = review_checks.check_arch_review(_arch_root(self), only_macro)
        self.assertFalse(result["ok"], result)
        self.assertTrue(
            any(item["code"] == "E_RUBRIC_ARCH_LINE_MISSING"
                for item in result["findings"]),
            result["findings"],
        )
        self.assertIn(
            "/coverage/lines/micro",
            [item["path"] for item in result["findings"]],
        )
        # 双线独立判：只判 macro 的入口对“缺 micro”不负责，但 arch_micro 必须拒。
        self.assertTrue(review_rubric.arch_macro(only_macro)["ok"])
        self.assertFalse(review_rubric.arch_micro(only_macro)["ok"])
        self.assertFalse(review_rubric.arch_review(only_macro)["ok"])

    def test_c2(self) -> None:
        """c2：双线结论不一致却给单一结论被拒。"""
        report = _arch_report({
            "macro": _arch_line("macro", "pass"),
            "micro": _arch_line("micro", "fail"),
        }, conclusion="pass")
        result = review_rubric.arch_review(report)
        self.assertFalse(result["ok"], result)
        self.assertEqual(
            [item["code"] for item in result["findings"]],
            ["E_RUBRIC_ARCH_SINGLE_CONCLUSION"],
        )
        # 题面段仍是合法 @2：coverage.lines 只过容器级形状。
        self.assertEqual(review_schema.validate_report(report)[0], [])

        # 写清 operator 裁决（两条结论 + 谁裁决 + 怎么解决）后不再拒该条。
        resolved = _arch_report({
            "macro": _arch_line("macro", "pass"),
            "micro": _arch_line("micro", "fail"),
        }, conclusion="fail", rubric={
            "omissions": [],
            "lines_disagreement": {
                "macro": "pass", "micro": "fail", "decided_by": "operator",
                "resolution": "按 micro 的缺口开 P1，macro 的选型保留",
            },
        })
        result = review_rubric.arch_review(resolved)
        self.assertTrue(result["ok"], result)
        # 裁决者不是 operator 仍然拒：评审者不能自己拍板。
        self_who = _arch_report({
            "macro": _arch_line("macro", "pass"),
            "micro": _arch_line("micro", "fail"),
        }, conclusion="fail", rubric={
            "omissions": [],
            "lines_disagreement": {
                "macro": "pass", "micro": "fail", "decided_by": "reviewer",
                "resolution": "我自己定了",
            },
        })
        self.assertFalse(review_rubric.arch_review(self_who)["ok"])

    def test_c3(self) -> None:
        """c3：候选集里的缺口未逐条判级被拒（机器先算，评审逐条判）。"""
        candidates = _arch_candidates()
        self.assertEqual(
            [(item["kind"], item["subject"]) for item in candidates],
            [
                ("component_without_layer", "beta"),
                ("entrypoint_without_producer", "EP-01@DRW-0007"),
                ("req_without_component", "REQ-141"),
                ("tech_without_decision", "storage"),
            ],
        )
        report = _arch_report(
            {"macro": _arch_line("macro"), "micro": _arch_line("micro")},
        )
        result = review_checks.check_arch_review(_arch_root(self), report)
        self.assertFalse(result["ok"], result)
        unjudged = [
            item for item in result["findings"]
            if item["code"] == "E_RUBRIC_ARCH_CANDIDATE_UNJUDGED"
        ]
        self.assertEqual(len(unjudged), len(candidates), unjudged)
        self.assertIn("REQ-141", _messages(result))
        self.assertIn("入口无生产者", _messages(result))

        # 逐条判级（P0–P3 + 证据）后放行。
        judged = _arch_report(
            {"macro": _arch_line("macro"), "micro": _arch_line("micro")},
            rubric={"omissions": _judged_candidates(candidates)},
        )
        result = review_checks.check_arch_review(_arch_root(self), judged)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["payload"]["judged"], [
            "EP-01@DRW-0007", "REQ-141", "beta", "storage",
        ])
        # 候选集外的“遗漏”只能降级 P2，不得判红。
        extra = _arch_report(
            {"macro": _arch_line("macro"), "micro": _arch_line("micro")},
            rubric={"omissions": _judged_candidates(candidates) + [{
                "kind": "req_without_component", "subject": "REQ-999",
                "severity": "P1", "evidence": [_ANCHOR_ARCH],
            }]},
        )
        result = review_checks.check_arch_review(_arch_root(self), extra)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["findings"][0]["code"], "E_RUBRIC_OMISSION_UNGROUNDED")
        self.assertEqual(result["findings"][0]["severity"], "P2")

    def test_c4(self) -> None:
        """c4：fundamental 被降成 P2 债被拒；必须 fail + P0 + operator 决策。"""
        downgraded = _arch_report(
            {"macro": _arch_line("macro"), "micro": _arch_line("micro")},
            findings=[{
                "code": review_rubric.FUNDAMENTAL_CODE, "severity": "P2",
                "path": "/architecture/layers", "message": "架构不成立，先记债",
                "fundamental": True, "evidence": [_ANCHOR_ARCH],
            }],
            rubric={"omissions": [], "fundamental": True},
            conclusion="pass-with-notes",
        )
        result = review_rubric.arch_review(downgraded)
        self.assertFalse(result["ok"], result)
        codes = [item["code"] for item in result["findings"]]
        self.assertIn("E_RUBRIC_ARCH_FUNDAMENTAL_DOWNGRADED", codes)
        message = _messages(result)
        self.assertIn("P2", message)
        self.assertIn("operator", message)
        self.assertTrue(result["payload"]["fundamental"])

        # 合法出口：fail + P0 finding + fundamental:true + operator 决策。
        legal = _arch_report(
            {"macro": _arch_line("macro", "fail"), "micro": _arch_line("micro", "fail")},
            findings=[{
                "code": review_rubric.FUNDAMENTAL_CODE, "severity": "P0",
                "path": "/architecture/layers", "message": "分层方向反了",
                "fundamental": True, "evidence": [_ANCHOR_ARCH],
            }],
            rubric={
                "omissions": [], "fundamental": True,
                "operator_decision": "operator@2026-11-14：先改 ARCH 再谈图纸",
            },
            conclusion="fail",
        )
        result = review_rubric.arch_review(legal)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["findings"], [])
        # fundamental 也是唯一码表里的码（不能游离于 RULES 之外）。
        self.assertIn(review_rubric.FUNDAMENTAL_CODE, review_rubric.RULES)
        self.assertTrue(review_rubric.RULES[review_rubric.FUNDAMENTAL_CODE].fix.strip())
        # 码对了但没写 ``fundamental: true``：四项强制合同缺一，仍拒。
        unmarked = _arch_report(
            {"macro": _arch_line("macro", "fail"), "micro": _arch_line("micro", "fail")},
            findings=[{
                "code": review_rubric.FUNDAMENTAL_CODE, "severity": "P0",
                "path": "/architecture/layers", "message": "分层方向反了",
                "evidence": [_ANCHOR_ARCH],
            }],
            rubric={
                "omissions": [], "fundamental": True,
                "operator_decision": "operator@2026-11-14：先改 ARCH",
            },
            conclusion="fail",
        )
        result = review_rubric.arch_review(unmarked)
        self.assertFalse(result["ok"], result)
        self.assertIn("fundamental: true", _messages(result))

    def test_c5(self) -> None:
        """c5：双线齐全且候选集逐条判级时通过。"""
        candidates = _arch_candidates()
        report = _arch_report(
            {"macro": _arch_line("macro"), "micro": _arch_line("micro")},
            rubric={"omissions": _judged_candidates(candidates)},
        )
        result = review_checks.check_arch_review(_arch_root(self), report)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["payload"]["lines"], {"macro": "pass", "micro": "pass"})
        self.assertEqual(len(result["payload"]["machine_candidates"]), 4)
        # 双线在 coverage 里各自独立：删任一条都拒，且拒的是缺的那条。
        for line in review_rubric.ARCH_LINES:
            with self.subTest(line=line):
                lines = {
                    "macro": _arch_line("macro"), "micro": _arch_line("micro"),
                }
                del lines[line]
                broken = _arch_report(lines)
                result = review_rubric.arch_review(broken, candidates)
                self.assertFalse(result["ok"])
                self.assertIn(
                    f"/coverage/lines/{line}",
                    [item["path"] for item in result["findings"]],
                )


class MilestoneReview(unittest.TestCase):
    """AC-160：里程碑四反模式、to_state 可证性、drawing_advice 与插入路径。"""

    def test_c1(self) -> None:
        """c1：to_state 无法被收口证明被拒（只读评估，不跑收口命令）。"""
        plan, prd, drawings = _milestone_facts()
        provable = review_checks.milestone_to_state(plan, prd, drawings)
        self.assertTrue(provable["provable"], provable)
        unprovable = review_checks.milestone_to_state(plan, prd, [])
        self.assertFalse(unprovable["provable"])
        self.assertTrue(unprovable["blocking"])
        report = _milestone_report("delta", delta=_milestone_delta())
        result = review_rubric.milestone_delta(
            report, provable=False, gaps=unprovable["blocking"],
        )
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["findings"][0]["code"], "E_RUBRIC_MILESTONE_TO_STATE")
        self.assertIn("收口证明", result["findings"][0]["message"])
        self.assertIn("REQ-132", _messages(result))
        # 只读：判定路径没有任何子进程/命令执行入口。
        source = inspect.getsource(review_checks)
        self.assertNotIn("subprocess", source)
        self.assertNotIn("os.system", source)
        self.assertIn("l0_closure", inspect.getsource(review_checks.milestone_to_state))
        # 可证时同一份 delta 放行（拒绝点是 to_state，不是 delta 一律拒）。
        self.assertTrue(
            review_rubric.milestone_delta(report, provable=True)["ok"],
        )
        # 从注册事实读：计划读不了必须保留结构化缺口（code/path/fix），不是只有一句 detail。
        empty = _stage_root(self, "已出图未开工")
        (empty / "docs" / "plan.milestones.json").write_text(
            "{bad json\n", encoding="utf-8", newline="\n",
        )
        failed = review_checks.milestone_to_state_from_root(empty)
        self.assertFalse(failed["provable"])
        self.assertTrue(failed["problems"])
        self.assertEqual(
            failed["problems"][0]["code"], "E_RUBRIC_FACTS_UNREADABLE",
        )
        self.assertIn("fix", failed["problems"][0])
        self.assertIn("计划读不了", failed["problems"][0]["message"])

    def test_c2(self) -> None:
        """c2：delta 缺结构化 drawing_advice 被拒。"""
        plan, prd, drawings = _milestone_facts()
        provable = review_checks.milestone_to_state(plan, prd, drawings)["provable"]
        report = _milestone_report("delta", delta=_milestone_delta(drawing_advice=[]))
        result = review_rubric.milestone_delta(report, provable=provable)
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["findings"][0]["code"], "E_RUBRIC_MILESTONE_ADVICE")
        # 缺字段（图 id / task / 动作 / 理由）一样拒并点名缺哪个。
        report = _milestone_report("delta", delta=_milestone_delta(drawing_advice=[{
            "drawing": "DRW-0016", "task": "T11", "action": "升版",
        }]))
        result = review_rubric.milestone_delta(report, provable=provable)
        self.assertFalse(result["ok"])
        self.assertIn("reason", result["findings"][0]["message"])
        self.assertEqual(
            review_rubric.milestone_delta(
                _milestone_report("delta", delta=_milestone_delta()),
                provable=provable,
            )["payload"]["drawing_advice"],
            ["DRW-0016/T11:升版到 rev5"],
        )

    def test_c3(self) -> None:
        """c3：插入未重写 after 或未下游重确认被拒；下游有图要落 impact。"""
        plan, prd, drawings = _milestone_facts()
        provable = review_checks.milestone_to_state(plan, prd, drawings)["provable"]
        no_after = _milestone_report("delta", delta=_milestone_delta(inserted=[{
            "id": "M5C", "reason": "要先有入口", "downstream_reconfirmed": ["M6"],
        }]))
        result = review_rubric.milestone_delta(no_after, provable=provable)
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["findings"][0]["code"], "E_RUBRIC_MILESTONE_INSERT")
        self.assertIn("after", result["findings"][0]["message"])

        no_impact = _milestone_report("delta", delta=_milestone_delta(inserted=[{
            "id": "M5C", "reason": "要先有入口", "after": ["M5"],
            "downstream_reconfirmed": ["M6"],
        }]))
        result = review_rubric.milestone_delta(
            no_impact, provable=provable, downstream_drawings=["DRW-0016"],
        )
        self.assertFalse(result["ok"])
        self.assertIn("impact_record", result["findings"][0]["path"])
        self.assertIn("下游有图纸", result["findings"][0]["message"])

        # 理由 + after + 下游重确认 + impact 记录齐全 → 放行。
        legal = _milestone_report("delta", delta=_milestone_delta(inserted=[{
            "id": "M5C", "reason": "要先有入口", "after": ["M5"],
            "downstream_reconfirmed": ["M6"],
            "impact_record": "arch/impacts/IMP-0002.json",
        }]))
        result = review_rubric.milestone_delta(
            legal, provable=provable, downstream_drawings=["DRW-0016"],
        )
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["payload"]["inserted"], ["M5C"])

    def test_c4(self) -> None:
        """c4：反模式命中却无对应码被拒；未命中却出现该码也拒。"""
        report = _milestone_report("baseline", patterns=_pattern_answers(**{
            "milestone-pattern#1": {
                "hit": True, "evidence": [_ANCHOR_DRAW],
            },
        }))
        result = review_rubric.milestone_baseline(report)
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["findings"][0]["code"], "E_RUBRIC_MILESTONE_PATTERN_CODE")
        self.assertIn("E_RUBRIC_MILESTONE_BUNDLED", result["findings"][0]["message"])

        # 命中 + 同码 finding → 放行（四类反模式各给固定码）。
        hit = _milestone_report(
            "baseline", patterns=_pattern_answers(**{
                "milestone-pattern#1": {"hit": True, "evidence": [_ANCHOR_DRAW]},
            }),
            findings=[{
                "code": "E_RUBRIC_MILESTONE_BUNDLED", "severity": "P1",
                "path": "/milestones/M6", "message": "两个可独立收口的目标塞在一起",
                "evidence": [_ANCHOR_DRAW],
            }],
        )
        result = review_rubric.milestone_baseline(hit)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["payload"]["hit"], ["milestone-pattern#1"])

        # 未命中却在 findings 里写完 → 判级与 finding 只能有一处。
        contradictory = _milestone_report(
            "baseline", patterns=_pattern_answers(),
            findings=[{
                "code": "E_RUBRIC_MILESTONE_ORDER", "severity": "P1",
                "path": "/milestones/M6", "message": "顺序反了",
                "evidence": [_ANCHOR_DRAW],
            }],
        )
        self.assertFalse(review_rubric.milestone_baseline(contradictory)["ok"])
        # 四反模式各一个码，互不相同。
        pattern_codes = [p.code for p in review_rubric.MILESTONE_PATTERNS]
        self.assertEqual(len(set(pattern_codes)), 4)

    def test_c5(self) -> None:
        """c5：to_state 可证且 delta 带 drawing_advice 时通过。"""
        plan, prd, drawings = _milestone_facts()
        provable = review_checks.milestone_to_state(plan, prd, drawings)
        self.assertTrue(provable["provable"])
        report = _milestone_report("delta", delta=_milestone_delta())
        result = review_rubric.milestone_delta(
            report, provable=True, downstream_drawings=["DRW-0016"],
        )
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["payload"]["to_state"], "M6 收口：评审四类题面可复跑")
        # baseline 四反模式全 clear → 通过。
        baseline = _milestone_report("baseline", patterns=_pattern_answers())
        self.assertTrue(review_rubric.milestone_baseline(baseline)["ok"])
        # 计划缺 requirement_milestone 时 to_state 不可证（不默认通过）。
        broken = review_checks.milestone_to_state(
            {"milestone": "M6"}, prd, drawings,
        )
        self.assertFalse(broken["provable"])


class DrawingReview(unittest.TestCase):
    """AC-161：图纸四问、逐 AC 覆盖、替代验证、N4 边界、@6 记债。"""

    def test_c1(self) -> None:
        """c1：AC 未被 ac_verdicts 覆盖被拒（AC 集合从图纸 scope 读）。"""
        drawing = _drawing_block()
        report = _drawing_report(_strong_ac("AC-160"))
        result = review_checks.check_drawing_review(
            report, drawing, arch=_arch_for_drawing(),
        )
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["findings"][0]["code"], "E_RUBRIC_DRAWING_AC_UNCOVERED")
        self.assertIn("AC-161", result["findings"][0]["message"])
        self.assertEqual(result["payload"]["ac_refs"], ["AC-160", "AC-161"])
        # 补上缺失的 AC 后该条消失。
        self.assertEqual(
            review_checks.check_drawing_review(
                _drawing_report(_strong_ac("AC-160", "AC-161")), drawing,
                arch=_arch_for_drawing(),
            )["findings"],
            [],
        )

    def test_c2(self) -> None:
        """c2：weak/unverifiable 没有替代验证被拒。"""
        verdicts = _strong_ac("AC-160")
        verdicts["AC-161"] = {"verdict": "weak", "evidence": ["AC-161"]}
        report = _drawing_report(verdicts)
        result = review_checks.check_drawing_review(
            report, _drawing_block(), arch=_arch_for_drawing(),
        )
        self.assertFalse(result["ok"], result)
        self.assertEqual(
            [item["code"] for item in result["findings"]],
            ["E_RUBRIC_DRAWING_AC_ALTERNATIVE"],
        )
        self.assertIn("替代验证", result["findings"][0]["message"])
        # manual 三件套（why/judge/due）是合法替代验证。
        verdicts["AC-161"] = {
            "verdict": "unverifiable", "evidence": ["AC-161"],
            "alternative": "manual：why=需人工看图纸；judge=operator；due=M6 收口",
        }
        result = review_checks.check_drawing_review(
            _drawing_report(verdicts), _drawing_block(), arch=_arch_for_drawing(),
        )
        self.assertTrue(result["ok"], result)
        # verdict 不在闭集 → 拒。
        verdicts["AC-160"] = {"verdict": "strong-ish", "evidence": ["AC-160"]}
        self.assertFalse(review_checks.check_drawing_review(
            _drawing_report(verdicts), _drawing_block(), arch=_arch_for_drawing(),
        )["ok"])

    def test_c3(self) -> None:
        """c3：无实现沙箱（N4）却要求 AST/运行证据被拒。"""
        base = _drawing_report(_strong_ac("AC-160", "AC-161"))
        base["findings"] = [{
            "code": "E_RUBRIC_EVIDENCE_MISSING", "severity": "P1",
            "path": "/ac/AC-160", "message": "必须给 AST 解析结果",
            "evidence": ["AC-160"],
        }]
        result = review_checks.check_drawing_review(
            base, _drawing_block(), arch=_arch_for_drawing(), sandbox=False,
        )
        self.assertFalse(result["ok"], result)
        self.assertEqual(
            [item["code"] for item in result["findings"]],
            ["E_RUBRIC_DRAWING_N4_EVIDENCE"],
        )
        self.assertIn("N4", result["findings"][0]["message"])
        # 显式 requires=runtime 与措辞“运行证据”都算越界。
        runtime = _drawing_report(_strong_ac("AC-160", "AC-161"))
        runtime["findings"] = [{
            "code": "E_RUBRIC_EVIDENCE_MISSING", "severity": "P1",
            "path": "/ac/AC-160", "message": "要运行证据",
            "requires": "runtime", "evidence": ["AC-160"],
        }]
        result = review_checks.check_drawing_review(
            runtime, _drawing_block(), arch=_arch_for_drawing(), sandbox=False,
        )
        self.assertEqual(result["findings"][0]["code"], "E_RUBRIC_DRAWING_N4_EVIDENCE")
        # 有沙箱时同一份报告不触发 N4（那是沙箱该给的证据）。
        self.assertTrue(review_checks.check_drawing_review(
            runtime, _drawing_block(), arch=_arch_for_drawing(), sandbox=True,
        )["ok"])

    def test_c4(self) -> None:
        """c4：违背 ARCH 组件或分层被拒。"""
        drawing = _drawing_block()
        drawing["architecture"]["modules"] = [{"id": "ghost", "layer": "domain"}]
        result = review_checks.check_drawing_review(
            _drawing_report(_strong_ac("AC-160", "AC-161")), drawing,
            arch=_arch_for_drawing(),
        )
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["findings"][0]["code"], "E_RUBRIC_DRAWING_ARCH")
        self.assertIn("ghost", result["findings"][0]["message"])

        layer = _drawing_block()
        layer["architecture"]["modules"] = [{"id": "review_rubric", "layer": "agent"}]
        result = review_checks.check_drawing_review(
            _drawing_report(_strong_ac("AC-160", "AC-161")), layer,
            arch=_arch_for_drawing(),
        )
        self.assertFalse(result["ok"])
        self.assertIn("agent", result["findings"][0]["message"])

        # 层名合法但归属错（ARCH 说 domain，图纸写 service）同样违背 ARCH。
        misattributed = _drawing_block()
        misattributed["architecture"]["modules"] = [
            {"id": "review_rubric", "layer": "service"},
        ]
        result = review_checks.check_drawing_review(
            _drawing_report(_strong_ac("AC-160", "AC-161")), misattributed,
            arch=_arch_for_drawing(),
        )
        self.assertFalse(result["ok"], result)
        self.assertIn("层归属", result["findings"][0]["message"])
        # 组件归属与 ARCH 不一致也拒。
        wrong_component = _drawing_block()
        wrong_component["architecture"]["modules"] = [
            {"id": "review_rubric", "layer": "domain", "component": "beta"},
        ]
        result = review_checks.check_drawing_review(
            _drawing_report(_strong_ac("AC-160", "AC-161")), wrong_component,
            arch=_arch_for_drawing(),
        )
        self.assertFalse(result["ok"])
        self.assertIn("组件归属", result["findings"][0]["message"])
        # 模块与分层都在 ARCH 里 → 该条不出现。
        self.assertTrue(review_checks.check_drawing_review(
            _drawing_report(_strong_ac("AC-160", "AC-161")), _drawing_block(),
            arch=_arch_for_drawing(),
        )["ok"])

    def test_c5(self) -> None:
        """c5：声明完整、AC 全覆盖且替代验证齐全时通过；@6 只记债。"""
        verdicts = _strong_ac("AC-160")
        verdicts["AC-161"] = {
            "verdict": "weak", "evidence": ["AC-161"],
            "alternative": "人工复核：why=判不了机器；judge=operator；due=M6",
        }
        report = _drawing_report(verdicts)
        result = review_checks.check_drawing_review(
            report, _drawing_block(), arch=_arch_for_drawing(),
        )
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["payload"]["covered"], ["AC-160", "AC-161"])
        self.assertEqual(result["payload"]["alternatives"], ["AC-161"])
        self.assertFalse(result["payload"]["legacy"])

        # 存量 @6 图：同一份题面只记 P2 债，不回溯判红。
        legacy = review_checks.check_drawing_review(
            report, _drawing_block("codist/drawing@6"), arch=_arch_for_drawing(),
        )
        self.assertTrue(legacy["ok"], legacy)
        self.assertTrue(legacy["payload"]["legacy"])
        self.assertTrue(
            all(item["severity"] == "P2" for item in legacy["findings"]),
            legacy["findings"],
        )
        self.assertIn(
            "E_RUBRIC_DRAWING_LEGACY",
            [item["code"] for item in legacy["findings"]],
        )
        # 四问各一个固定码，且题面 id 稳定。
        self.assertEqual(
            [question.id for question in review_rubric.DRAWING_QUESTIONS],
            ["drawing-four#1", "drawing-four#2", "drawing-four#3", "drawing-four#4"],
        )
        # 注册产物 schema（codist/drawing-json@1）不是原图契约版本：版本不可确定
        # 必须 fail-closed，不能错误享受 @6 存量豁免。
        product = review_checks.check_drawing_review(
            report, _drawing_block("codist/drawing-json@1"), arch=_arch_for_drawing(),
        )
        self.assertFalse(product["ok"], product)
        self.assertIn(
            "E_RUBRIC_FACTS_UNREADABLE",
            [item["code"] for item in product["findings"]],
        )
        self.assertIn("版本不可确定", _messages(product))
        self.assertFalse(product["payload"]["legacy"])

        # 题面判 finding 却没有同码 finding：判级与 finding 只能有一处。
        unbound = _drawing_report(verdicts)
        unbound["rubric"]["questions"]["drawing-four#1"] = {
            "verdict": "finding", "evidence": [_ANCHOR_DRAW],
        }
        result = review_checks.check_drawing_review(
            unbound, _drawing_block(), arch=_arch_for_drawing(),
        )
        self.assertFalse(result["ok"], result)
        self.assertIn(
            "E_RUBRIC_ANSWER_UNBOUND",
            [item["code"] for item in result["findings"]],
        )

        # 序列化不得重排第四问的任务顺序（有序声明，不是集合）。
        ordered = _drawing_report(verdicts)
        ordered["rubric"]["questions"]["drawing-four#4"]["tasks"] = ["T11", "T10"]
        problems, data = review_schema.validate_report(ordered)
        self.assertEqual(problems, [])
        restored = json.loads(data.decode("utf-8"))
        self.assertEqual(
            restored["rubric"]["questions"]["drawing-four#4"]["tasks"],
            ["T11", "T10"],
        )
        self.assertTrue(review_checks.check_drawing_review(
            restored, _drawing_block(), arch=_arch_for_drawing(),
        )["ok"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()