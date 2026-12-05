"""T10 / C-12：八入口 e2e（仓库外临时副本）、真仓库只读 e2e 与三个负例。

八入口按图纸 ``entrypoints`` 的 ``e2e`` 字段“按序”串跑：每个入口在副本里跑两次，
断言退出码、首行、账本事件数，并确认同副本重跑逐字相同。副本自带一份账本，
真仓库的账本与输入只做前后摘要对照，任何命令都不写回真仓库。

负例都在副本里现造（真子进程、真退出码，不 mock 不跳过）：失效图
（步骤命中后置任务的入口）与未就绪里程碑（M2 的前置 M1 未收口）各退 2 并报对应码，
EP-07 的越界 diff 退 2 报 ``E_SCOPE_DRIFT``。
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist.arch_impact import latest_prd_rev
from codist.declarations import drawing_hash
from codist.drawing_parse import parse_document
from codist.ledger_store import Ledger

from tests.support import copy_unclosed_root

ROOT = Path(__file__).resolve().parents[1]
TIMING = re.compile(r"Ran (\d+) tests in [0-9.]+s")
#: ``run/`` 是验收命令（``py -m unittest ... > run/01-full.out``）的输出，不是
#: 仓库输入；复制进 E2E 副本后会被 ``git add -A`` 收进索引，``portability --all``
#: 再把日志里的临时绝对路径当源码命中。忽略它，E2E 只扫仓库真实输入。
COPY_IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "run")

# 图纸 entrypoints 的 e2e 字段，按 EP-01…EP-08 的顺序。
EIGHT_ENTRYPOINTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("EP-01", ("-m", "codist.drawing", "check", "drawings/DRW-0002.md")),
    ("EP-02", ("-m", "codist.prd_revision", "scan", "--root", ".")),
    ("EP-03", ("-m", "unittest", "tests.test_doctor")),
    ("EP-04", ("-m", "codist.portability", "check", "--all")),
    ("EP-05", ("-m", "codist.sources", "check", "--prd", "prd/PRD-0001.md")),
    ("EP-06", ("-m", "codist.ledger", "verify", "--schema")),
    ("EP-07", ("-m", "codist.scope_drift", "check", "--diff",
               "tests/fixtures/scope-drift/import-only.diff",
               "--drawing", "drawings/DRW-0001.md", "--task", "T01")),
    ("EP-08", ("-m", "codist.prd", "check", "prd/PRD-0001.md")),
)

# D-01 的真仓库只读面：退出码 + 关键字。
REAL_REPO: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("plan --check", ("-m", "codist.plan", "--check")),
    ("drawing check DRW-0001", ("-m", "codist.drawing", "check", "drawings/DRW-0001.md")),
    ("drawing check DRW-0002", ("-m", "codist.drawing", "check", "drawings/DRW-0002.md")),
    ("prd check", ("-m", "codist.prd", "check", "prd/PRD-0001.md")),
    ("sources check", ("-m", "codist.sources", "check", "--prd", "prd/PRD-0001.md")),
    ("ledger verify --full", ("-m", "codist.ledger", "verify", "--full")),
)

# EP-07 的负例：只改实现行、超出 T01 声明的 diff。
EP07_NEGATIVE: tuple[str, ...] = (
    "-m", "codist.scope_drift", "check", "--diff",
    "tests/fixtures/scope-drift/impl-line.diff",
    "--drawing", "drawings/DRW-0001.md", "--task", "T01",
)

# 只读断言覆盖的输入面：PRD、图纸、账本、进度表、里程碑与 OWNERS。
SNAPSHOT = ("prd", "drawings", "ledger", "docs/PROGRESS.md",
            "docs/plan.milestones.json", "OWNERS.json")


def environment() -> dict[str, str]:
    """子进程环境：``src`` 进 import 路径，禁字节码，强制 UTF-8。"""
    values = dict(os.environ)
    values["PYTHONPATH"] = "src"
    values["PYTHONIOENCODING"] = "utf-8"
    values["PYTHONUTF8"] = "1"
    values["PYTHONDONTWRITEBYTECODE"] = "1"
    return values


def run(root: Path, args: tuple[str, ...]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args], cwd=root, env=environment(),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=300, check=False,
    )


def first_line(text: str) -> str:
    lines = text.splitlines()
    return lines[0] if lines else ""


def normalize(text: str) -> str:
    """抹掉 unittest 的耗时（唯一非确定字段），其余逐字比较。"""
    return TIMING.sub(r"Ran \1 tests in <t>s", text)


def digest(root: Path) -> dict[str, str]:
    """按仓库相对路径给只读输入面做 SHA-256 摘要。"""
    items: dict[str, str] = {}
    for name in SNAPSHOT:
        path = root / name
        paths = [path] if path.is_file() else sorted(path.rglob("*"))
        for item in paths:
            if (not item.is_file() or "__pycache__" in item.parts
                    or item.name.endswith(".lock")):
                continue
            relative = item.relative_to(root).as_posix()
            items[relative] = hashlib.sha256(item.read_bytes()).hexdigest()
    return items


def ledger_digest(root: Path) -> dict[str, str]:
    return {key: value for key, value in digest(root).items() if key.startswith("ledger/")}


def ledger_count(root: Path) -> int:
    """账本事件条数：走产品自己的读取面，不直接碰段文件。"""
    return len(Ledger(root).events())


def latest_prd_pin(root: Path) -> dict:
    """副本里最新已注册的 PRD 版本；新 revision 必须钉它。"""
    entries = json.loads((root / "prd" / "REGISTRY.json").read_text(encoding="utf-8"))
    mine = [item for item in entries["entries"] if item.get("prd_id") == "PRD-0001"]
    newest = max(mine, key=lambda item: item["revision"])
    return {"id": newest["prd_id"], "rev": newest["revision"],
            "hash": newest["prd_hash"]}


def next_revision(root: Path, drawing_id: str) -> int:
    entries = json.loads((root / "drawings" / "REGISTRY.json").read_text(encoding="utf-8"))
    versions = [item["revision"] for item in entries["entries"]
                if item.get("drawing_id") == drawing_id]
    return max(versions) + 1 if versions else 1


def closed_milestones(root: Path) -> set[str]:
    """副本账本里已收口的里程碑；与 ``prd_revision`` 同口径，只认事件。"""
    closed: set[str] = set()
    for event in Ledger(root).events():
        if event.get("type") != "milestone.closed":
            continue
        payload = event.get("payload")
        if isinstance(payload, dict) and isinstance(payload.get("milestone_id"), str):
            closed.add(payload["milestone_id"])
    return closed


def frozen_milestone(root: Path) -> str:
    """副本账本里**最新一个已收口**的里程碑：图纸入口必须拒绝再改它。

    早先这里找的是「前置还没收口」的里程碑；M5 收口后计划只剩 M6，而 M6 的前置
    （M5）已收口，构造不出该形态（HEAD 上已复现为红）。图纸入口的
    ``E_MILESTONE_NOT_READY`` 实际判据是「该里程碑已收口（冻结）」，所以负例改成
    最新的已收口里程碑。
    """
    plan = json.loads((root / "docs" / "plan.milestones.json").read_text(encoding="utf-8"))
    closed = closed_milestones(root)
    for item in reversed(plan["milestones"]):
        if isinstance(item, dict) and item.get("id") in closed:
            return item["id"]
    raise AssertionError("副本账本里没有已收口的里程碑，构不出冻结负例")


def broken_drawing(root: Path, mutate) -> dict:
    """以副本里真图纸的机器块为底，改坏一处、升 revision、重签。"""
    block, findings = parse_document(
        (root / "drawings" / "DRW-0002.md").read_text(encoding="utf-8"))
    if block is None or findings:
        raise AssertionError(f"读不出 DRW-0002 的机器块：{findings}")
    block = copy.deepcopy(block)
    block["prd"] = latest_prd_pin(root)
    for task in block["tasks"]:
        traces = task.get("traces") if isinstance(task.get("traces"), dict) else {}
        if isinstance(traces.get("prd"), dict):
            traces["prd"] = dict(block["prd"])
    block["revision"] = next_revision(root, block["drawing_id"])
    mutate(block)
    # 签名对象不含 confirmation，改完必须按新内容重签，否则先报 E_CONFIRMATION_STALE。
    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    return block


def write_broken_drawing(root: Path, name: str, block: dict) -> Path:
    """把派生出的坏块写到副本的 ``negatives/``：不覆盖副本自己的图纸。"""
    path = root / "negatives" / f"{name}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(f"# 负例（仅临时副本）\n\n```codist-drawing\n{body}\n```\n",
                    encoding="utf-8")
    return path


class EightEntrypointsE2ETest(unittest.TestCase):
    """副本里八个入口各跑两次：退出码、首行、账本条数与逐字重跑。"""

    copy: Path
    results: dict[str, subprocess.CompletedProcess[str]]
    repeats: dict[str, subprocess.CompletedProcess[str]]

    @classmethod
    def setUpClass(cls) -> None:
        if shutil.which("git") is None:
            raise unittest.SkipTest("未证明：本机没有 git，EP-04 的 --all 在副本里跑不了")
        cls.temporary = tempfile.TemporaryDirectory(prefix="codist-t10-e2e-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.copy = Path(cls.temporary.name) / "repo"
        shutil.copytree(ROOT, cls.copy, ignore=COPY_IGNORE)
        # EP-04 的 --all 读 git 索引；副本自带一份索引，真仓库的 .git 不进副本。
        for command in (("git", "init", "-q"), ("git", "add", "-A")):
            done = subprocess.run(command, cwd=cls.copy, capture_output=True,
                                  timeout=300, check=False)
            if done.returncode:
                raise AssertionError(
                    f"{' '.join(command)} 失败：{done.stderr.decode('utf-8', 'replace')}")
        cls.real_ledger = ledger_digest(ROOT)
        cls.real_count = ledger_count(ROOT)
        cls.count_before = ledger_count(cls.copy)
        cls.results = {}
        cls.repeats = {}
        for name, args in EIGHT_ENTRYPOINTS:
            cls.results[name] = run(cls.copy, args)
            cls.repeats[name] = run(cls.copy, args)
        cls.count_after = ledger_count(cls.copy)
        cls.real_ledger_after = ledger_digest(ROOT)

    def detail(self, name: str) -> str:
        result = self.results[name]
        return (f"{name} exit={result.returncode}\n"
                f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")

    def test_each_entrypoint_exits_expected(self) -> None:
        # 当前真实输出（2026-11-16 P2 清账 A，PRD rev33 / MILESTONES rev23 / M7 两图已注册）：
        # EP-02 ``codist.prd_revision scan`` 退 0：仍钉旧 PRD 的已收口图（DRW-0001/0002/0011/
        # 0015）按 REQ-37 / A5 D4 列进 ``historical``，不再算未处置影响面；
        # 没收口的图仍由 tests/test_prd_revision_closed.py 锁住“照报 E_PRD_HASH_MISMATCH”。
        # EP-04 ``codist.portability check --all`` 现为 0：15 个 @2 评审记录里的
        # ``-C <仓库绝对根>`` 已在收口提交 1a7ca64 中由有权方处理；worker 本轮未改
        # ``reviews/``。``run/01-full.out`` 只把临时路径替换成 ``<tmp>``，不参与扫描。
        # EP-04 ``codist.portability check --all`` 现为 0：A① 修复轮新增的
        # ``reviews/DRW-0001.rev29/rev30``、``reviews/DRW-0003.rev17`` 里的
        # ``-C <仓库绝对根>`` 已由督导归一化成 ``-C <repo>``；``dispatch/**`` 不在扫描面内。
        expected_exits: dict[str, int] = {}
        for name, _ in EIGHT_ENTRYPOINTS:
            with self.subTest(entrypoint=name):
                result = self.results[name]
                # EP-08 的 AC-141 契约债已按 R1 棘轮基线降级为 warn
                # （E_PRD_CONTRACT_DEBT），不再阻断。
                self.assertEqual(
                    result.returncode, expected_exits.get(name, 0), self.detail(name))
                self.assertNotIn("Traceback", result.stderr)
                if name == "EP-04" and result.returncode == 2:
                    # 外部债（owner=supervisor，到期=DRW-0001 rev31 / DRW-0003 rev18）：
                    # 只允许三个已知评审记录的 E_PORT_PATH；别的文件（含 .bak 这类
                    # 子串相近的新文件）与别的 E_PORT_*（尤其 E_PORT_SECRET）一律失败。
                    hits = [
                        line for line in result.stdout.splitlines()
                        if line.startswith("E_PORT")
                    ]
                    self.assertTrue(hits, self.detail(name))
                    allowed = {
                        "reviews/DRW-0001.rev29.review.json",
                        "reviews/DRW-0001.rev30.review.json",
                        "reviews/DRW-0003.rev17.review.json",
                    }
                    paths = {line.split()[1].rsplit(":", 1)[0] for line in hits}
                    self.assertEqual(paths, allowed, self.detail(name))
                    self.assertEqual(
                        {line.split()[0].rstrip(":") for line in hits},
                        {"E_PORT_PATH"},
                        self.detail(name),
                    )

    def test_first_line_matches_entrypoint(self) -> None:
        self.assertEqual(first_line(self.results["EP-01"].stdout), "pass")
        # REQ-37 / A5 D4（21297fc）：已收口的 DRW-0007 rev3 保留注册时的 pin。
        ep02 = self.results["EP-02"]
        self.assertEqual(first_line(ep02.stdout), "pass", self.detail("EP-02"))
        self.assertNotIn("E_PRD_HASH_MISMATCH", ep02.stdout, self.detail("EP-02"))
        lines = ep02.stdout.splitlines()
        # 随 prd.registered#325 更新：rev37 的变动另触及已收口的 DRW-0011 和 DRW-0021。
        self.assertEqual(len(lines), 8, self.detail("EP-02"))
        self.assertEqual(lines[1], "historical: 6 张已收口图不追溯（REQ-37 / A5 D4）")
        latest = latest_prd_rev(Ledger(self.copy).verified_events(), "PRD-0001")
        self.assertIsNotNone(latest)
        self.assertRegex(
            lines[2],
            rf"^  DRW-0007 rev3 钉 PRD-0001 rev17（最新 rev{latest}）"
            r" milestone=M2 closure=milestone\.closed changed=\S+$",
        )
        self.assertEqual([line.split()[0] for line in lines[3:]],
                         ["DRW-0011", "DRW-0013", "DRW-0016", "DRW-0018", "DRW-0021"],
                         self.detail("EP-02"))
        self.assertEqual(first_line(self.results["EP-03"].stdout), "")
        self.assertIn("OK", self.results["EP-03"].stderr)
        self.assertRegex(first_line(self.results["EP-04"].stdout),
                         r"^清理 \d+ 处，冻结 \d+ 处$")
        self.assertEqual(first_line(self.results["EP-05"].stdout),
                         "codist：全部章节都有判定")
        self.assertRegex(first_line(self.results["EP-06"].stdout),
                         r"^封套 \d+ 字段 / \d+ 类 / \d+ 事件$")
        self.assertEqual(self.results["EP-07"].stdout, "")
        self.assertEqual(self.results["EP-07"].stderr, "")
        payload = json.loads(self.results["EP-08"].stdout)
        self.assertIsInstance(payload, list)
        self.assertTrue(payload)
        for item in payload:
            self.assertNotEqual(item["severity"], "error", item)

    def test_repeat_is_byte_identical(self) -> None:
        for name, _ in EIGHT_ENTRYPOINTS:
            with self.subTest(entrypoint=name):
                first, second = self.results[name], self.repeats[name]
                self.assertEqual(second.returncode, first.returncode, self.detail(name))
                self.assertEqual(normalize(second.stdout), normalize(first.stdout),
                                 self.detail(name))
                self.assertEqual(normalize(second.stderr), normalize(first.stderr),
                                 self.detail(name))

    def test_ledger_event_count_is_stable(self) -> None:
        self.assertEqual(self.count_before, self.real_count,
                         "副本账本条数应与真仓库一致")
        self.assertEqual(self.count_after, self.count_before,
                         "e2e 不得往副本账本追加事件")

    def test_real_ledger_is_not_touched(self) -> None:
        self.assertEqual(self.real_ledger_after, self.real_ledger,
                         "副本 e2e 不得碰真仓库账本")

    def test_ep07_negative_case_is_rejected(self) -> None:
        first = run(self.copy, EP07_NEGATIVE)
        second = run(self.copy, EP07_NEGATIVE)
        self.assertEqual(first.returncode, 2, first.stderr)
        self.assertTrue(first_line(first.stdout).startswith("E_SCOPE_DRIFT "), first.stdout)
        self.assertIn("src/codist/drawing.py:80", first_line(first.stdout))
        self.assertEqual(
            (second.returncode, second.stdout, second.stderr),
            (first.returncode, first.stdout, first.stderr),
        )

    def check_broken(self, name: str, mutate) -> subprocess.CompletedProcess[str]:
        block = broken_drawing(self.copy, mutate)
        path = write_broken_drawing(self.copy, name, block)
        return run(self.copy, ("-m", "codist.drawing", "check",
                               path.relative_to(self.copy).as_posix()))

    def test_frozen_milestone_is_rejected(self) -> None:
        """已收口里程碑冻结：图纸入口必须退 2 并报 E_MILESTONE_NOT_READY。"""
        milestone = frozen_milestone(self.copy)

        def mutate(block: dict) -> None:
            block["milestone"] = milestone

        result = self.check_broken("milestone-not-ready", mutate)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        line = first_line(result.stdout)
        self.assertTrue(line.startswith("E_MILESTONE_NOT_READY "), result.stdout)
        self.assertIn(milestone, line)

    def test_step_uses_later_entrypoint_is_rejected(self) -> None:
        """失效图：T01 的步骤改成命中 T02 创建的 EP-07，必须退 2。"""
        def mutate(block: dict) -> None:
            task = next(item for item in block["tasks"]
                        if item.get("task_id") == "T01")
            task["steps"][0]["run"]["cmd"] = (
                "{python} -m codist.scope_drift check "
                "--diff tests/fixtures/scope-drift/import-only.diff "
                "--drawing drawings/DRW-0001.md --task T01"
            )

        # 底图是 M1，真账本已在 seq 75 收口 M1；负例用去收口的副本做 --root，
        # 避免冻结门先拒，同时保留“关系层错误是首行”的原始断言。
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_unclosed_root(tmp)
            block = broken_drawing(root, mutate)
            path = write_broken_drawing(root, "step-uses-later-entrypoint", block)
            result = run(ROOT, ("-m", "codist.drawing", "check",
                                str(path), "--root", str(root)))
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertTrue(
            first_line(result.stdout).startswith("E_STEP_USES_LATER_ENTRYPOINT "),
            result.stdout,
        )


class RealRepoE2ETest(unittest.TestCase):
    """真仓库只读 e2e：退出码、关键字，且命令前后输入摘要一致。"""

    before: dict[str, str]
    after: dict[str, str]
    results: dict[str, subprocess.CompletedProcess[str]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.before = digest(ROOT)
        cls.results = {name: run(ROOT, args) for name, args in REAL_REPO}
        cls.after = digest(ROOT)

    def detail(self, name: str) -> str:
        result = self.results[name]
        return (f"{name} exit={result.returncode}\n"
                f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")

    def test_plan_check_is_green(self) -> None:
        result = self.results["plan --check"]
        self.assertEqual(result.returncode, 0, self.detail("plan --check"))
        self.assertIn("与派生结果一致", result.stdout)

    def test_two_drawings_pass(self) -> None:
        for name in ("drawing check DRW-0001", "drawing check DRW-0002"):
            with self.subTest(command=name):
                result = self.results[name]
                self.assertEqual(result.returncode, 0, self.detail(name))
                first = first_line(result.stdout)
                # DRW-0001 rev30 当前只余 W_ORDER_DECLARED_ONLY warning；通过=首行 pass
                # 或 warning 行，但不得是 E_* 阻断码。
                self.assertTrue(
                    first == "pass" or first.startswith("W_"), self.detail(name)
                )
                self.assertFalse(first.startswith("E_"), self.detail(name))

    def test_prd_check_warns_contract_debt_without_block(self) -> None:
        """真实 PRD 的 unreachable 与契约债都只是 warning；默认门禁 exit 0。"""
        result = self.results["prd check"]
        self.assertEqual(result.returncode, 0, self.detail("prd check"))
        findings = json.loads(result.stdout)
        self.assertIsInstance(findings, list)
        blocked = [item for item in findings if item["severity"] == "block"]
        self.assertEqual(blocked, [])
        warnings = [item for item in findings if item["severity"] == "warn"]
        self.assertTrue(warnings, "E_AC_UNREACHABLE / 契约债的 warn 仍在")
        codes = {item["code"] for item in warnings}
        self.assertIn("E_PRD_CONTRACT_DEBT", codes)
        self.assertIn("E_AC_UNREACHABLE", codes)
        debt = [item for item in findings if item["code"] == "E_PRD_CONTRACT_DEBT"]
        self.assertTrue(debt)
        self.assertTrue(all("owner=" in item["message"] and "due=" in item["message"]
                            for item in debt), debt[:1])
        self.assertEqual(result.stderr, "")

    def test_sources_check_is_green(self) -> None:
        result = self.results["sources check"]
        self.assertEqual(result.returncode, 0, self.detail("sources check"))
        self.assertIn("全部章节都有判定", result.stdout)

    def test_ledger_verify_full_is_read_only(self) -> None:
        result = self.results["ledger verify --full"]
        self.assertEqual(result.returncode, 0, self.detail("ledger verify --full"))
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")

    def test_commands_do_not_change_inputs(self) -> None:
        before, after = self.before, self.after
        changed = sorted(set(before) ^ set(after))
        changed += sorted(key for key in set(before) & set(after)
                          if before[key] != after[key])
        self.assertEqual(changed, [], f"只读 e2e 改了仓库文件：{changed}")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
