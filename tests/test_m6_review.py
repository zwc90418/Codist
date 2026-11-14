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

from codist import doctor, review, review_schema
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


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
