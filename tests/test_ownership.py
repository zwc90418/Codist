"""AC-78 的属主派生收据：模块声明 + ``path_prefix``、OWNERS 表与声明目标判定。

覆盖 D-04 的每一条：模块声明与最长前缀、``writes`` 越权（含属主本人）、OWNERS 路径的
``writes`` / ``modified`` 正反例、``created`` 正反例、``modified`` 纯删除与越区、
OWNERS 冲突、双声明 ``E_OWNER_DUPLICATE``、目录前缀覆盖子树、非属主 ``generated`` 放行。
"""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from codist import drawing, ownership
from codist.declarations import drawing_hash
from codist.drawing_registry import append_registry
from codist.ownership import (
    HANDOVER,
    Issue,
    OwnerEntry,
    OwnershipError,
    Owner,
    check_registration,
    declaration_issues,
    judge_file,
    matches,
    owner_issues,
    owner_of,
    relative_path,
    write_owners,
)
from codist.scope_drift import ChangedLine, FileDiff

from tests.drawing_support import drawing_markdown

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = [".git/**", "prd/**", "drawings/**", "ledger/**", "reqdiscuss/**"]


def make_block(
    modules: dict[str, str],
    tasks: list[dict],
    *,
    drawing_id: str = "DRW-0002",
    forbidden: list[str] | None = None,
) -> dict:
    return {
        "drawing_id": drawing_id,
        "revision": 1,
        "forbidden": FORBIDDEN if forbidden is None else forbidden,
        "architecture": {
            "modules": [
                {"id": module, "layer": "io", "path_prefix": prefix,
                 "responsibility": "x", "change_reason": "y"}
                for module, prefix in modules.items()
            ]
        },
        "tasks": tasks,
    }


def make_task(task_id: str, authority: tuple[str, ...] = (), **declarations) -> dict:
    return {
        "task_id": task_id,
        "kind": "build",
        "declarations": {"authority_of": list(authority), **declarations},
    }


def change(path: str, line: int, text: str = "x = 2", kind: str = "+") -> FileDiff:
    return FileDiff(path, (ChangedLine(line, kind, text),))


def codes(issues: list[Issue]) -> list[str]:
    return [issue.code for issue in issues]


class ModuleOwnershipTest(unittest.TestCase):
    def setUp(self) -> None:
        self.block = make_block(
            {"alpha": "src/codist/alpha.py", "beta": "src/codist/beta.py",
             "alpha_extra": "src/codist/alpha_extra.py"},
            [make_task("T01", ("alpha#run",)), make_task("T02", ("beta#run",))],
        )

    def test_module_path_prefix_is_the_only_source_of_write_power(self) -> None:
        self.assertIsNone(judge_file(change("src/codist/alpha.py", 1), "src/codist/alpha.py",
                                     self.block, self.block["tasks"][0]))
        finding = judge_file(change("src/codist/beta.py", 1), "src/codist/beta.py",
                             self.block, self.block["tasks"][0])
        self.assertEqual(finding.code, "E_SCOPE_DRIFT")

    def test_authority_symbol_alone_is_not_enough(self) -> None:
        task = make_task("T03", ("alpha#other", "entrypoint:EP-01"))
        finding = judge_file(change("src/codist/alpha.py", 1), "src/codist/alpha.py",
                             self.block, task)
        self.assertEqual(finding.code, "E_SCOPE_DRIFT")

    def test_longest_module_test_prefix_wins(self) -> None:
        for path, allowed in (
            ("tests/test_alpha.py", True),
            ("tests/test_alpha_extra.py", False),
            ("tests/test_beta.py", False),
        ):
            with self.subTest(path=path):
                finding = judge_file(change(path, 1), path, self.block, self.block["tasks"][0])
                self.assertEqual(finding is None, allowed, finding)

    def test_module_test_owner_follows_module_declaration(self) -> None:
        finding = judge_file(change("tests/test_beta_extra.py", 1),
                             "tests/test_beta_extra.py", self.block, self.block["tasks"][1])
        self.assertIsNone(finding)

    def test_directory_prefix_covers_subtree_but_similar_prefix_does_not(self) -> None:
        block = make_block({"pkg": "src/codist/pkg/"}, [make_task("T01", ("pkg#run",))])
        self.assertIsNone(judge_file(change("src/codist/pkg/deep/x.py", 1),
                                     "src/codist/pkg/deep/x.py", block, block["tasks"][0]))
        self.assertTrue(matches("src/codist/pkg/", "src/codist/pkg/deep/x.py"))
        self.assertFalse(matches("src/codist/pkg/", "src/codist/pkgish/x.py"))


class WritesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.block = make_block(
            {"alpha": "src/codist/alpha.py"},
            [make_task("T01", ("alpha#run",)),
             make_task("T02", ("alpha#other",))],
        )
        self.owners = (
            OwnerEntry("docs/PROGRESS.md", "DRW-0002/T01", "派生物"),
            OwnerEntry("AGENTS.md", "DRW-0002/T06", "规则文件"),
        )

    def test_writes_never_claim_src_even_for_the_owner(self) -> None:
        for task in self.block["tasks"]:
            with self.subTest(task=task["task_id"]):
                issues = declaration_issues(
                    self.block,
                    make_task(task["task_id"], task["declarations"]["authority_of"],
                              writes=["src/codist/alpha.py"]),
                    owners=self.owners,
                )
                self.assertIn("E_SCOPE_DECL_INVALID", codes(issues))

    def test_writes_never_claim_module_tests(self) -> None:
        issues = declaration_issues(self.block,
                                    make_task("T01", ("alpha#run",),
                                              writes=["tests/test_alpha_extra.py"]),
                                    owners=self.owners)
        self.assertIn("E_SCOPE_DECL_INVALID", codes(issues))
        self.assertIn("规则③", issues[0].detail)

    def test_owner_may_write_owners_path_but_others_may_not(self) -> None:
        owned = make_task("T01", ("alpha#run",), writes=["docs/PROGRESS.md"])
        self.assertEqual(declaration_issues(self.block, owned, owners=self.owners), [])
        other = make_task("T02", ("alpha#other",), writes=["docs/PROGRESS.md"])
        self.assertIn("E_SCOPE_DECL_INVALID",
                      codes(declaration_issues(self.block, other, owners=self.owners)))
        self.assertIsNone(judge_file(change("docs/PROGRESS.md", 1), "docs/PROGRESS.md",
                                     self.block, owned, owners=self.owners))

    def test_non_owner_claim_is_refused_on_authorship(self) -> None:
        task = make_task("T02", ("alpha#other",))
        finding = judge_file(change("docs/PROGRESS.md", 1), "docs/PROGRESS.md",
                             self.block, task, owners=self.owners)
        self.assertEqual(finding.code, "E_SCOPE_DRIFT")
        self.assertIn("OWNERS", finding.detail)

    def test_legacy_writes_on_unowned_file_is_allowed(self) -> None:
        task = make_task("T01", ("alpha#run",), writes=[".gitignore"])
        self.assertEqual(declaration_issues(self.block, task, owners=self.owners), [])
        self.assertIsNone(judge_file(change(".gitignore", 1), ".gitignore",
                                     self.block, task, owners=self.owners))


class CreatedModifiedTest(unittest.TestCase):
    def setUp(self) -> None:
        self.block = make_block(
            {"alpha": "src/codist/alpha.py"},
            [make_task("T01", ("alpha#run",)),
             make_task("T06", ("alpha#other",))],
        )
        self.owners = (
            OwnerEntry("AGENTS.md", "DRW-0002/T06", "规则文件"),
            OwnerEntry("docs/PROGRESS.md", "DRW-0002/T01", "派生物"),
        )
        self.created = make_task("T02", ("alpha#extension",),
                                 created=[{"path": "tests/fixtures/owners/new.json",
                                           "reason": "新夹具"}])

    def test_created_absent_from_baseline_is_valid(self) -> None:
        self.assertEqual(declaration_issues(self.block, self.created), [])

    def test_created_present_in_baseline_is_invalid(self) -> None:
        issues = declaration_issues(
            self.block, self.created,
            baseline=frozenset({"tests/fixtures/owners/new.json"}),
        )
        self.assertEqual(codes(issues), ["E_SCOPE_DECL_INVALID"])
        self.assertIn("基线", issues[0].detail)

    def test_created_diff_absent_or_present_in_baseline(self) -> None:
        new = FileDiff("tests/fixtures/owners/new.json",
                       (ChangedLine(1, "+", "{}"),), is_new=True)
        allowed = judge_file(new, "tests/fixtures/owners/new.json", self.block, self.created)
        self.assertIsNone(allowed)
        refused = judge_file(new, "tests/fixtures/owners/new.json", self.block, self.created,
                             baseline=frozenset({"tests/fixtures/owners/new.json"}))
        self.assertEqual(refused.code, "E_SCOPE_DRIFT")

    def test_created_directory_entry_covers_subtree_only(self) -> None:
        task = make_task("T02", ("alpha#extension",),
                         created=[{"path": "dispatch/M1/", "reason": "收口记录"}])
        self.assertEqual(declaration_issues(self.block, task), [])
        self.assertTrue(matches("dispatch/M1/", "dispatch/M1/manual.jsonl"))
        self.assertFalse(matches("dispatch/M1/", "dispatch/M10/x.jsonl"))

    def test_created_directory_entry_does_not_crash_global_owner_check(self) -> None:
        """R1 回归：目录条目按路径名查属主，不抛异常也不误报（ruling-r1）。"""
        task = make_task("T02", created=[{"path": "tests/fixtures/t05/", "reason": "夹具根"}])
        block = make_block({"alpha": "src/codist/alpha.py"},
                           [make_task("T01", ("alpha#run",)), task])
        self.assertEqual(codes(declaration_issues(block, task, blocks=[block])), [])

    def test_created_concrete_file_is_still_judged_by_global_owner(self) -> None:
        """R1 负例：同一声明机制对具体文件仍按全局属主判。"""
        task = make_task("T02", created=[{"path": "src/codist/alpha.py", "reason": "抢 T01 的模块"}])
        block = make_block({"alpha": "src/codist/alpha.py"},
                           [make_task("T01", ("alpha#run",)), task])
        self.assertEqual(codes(declaration_issues(block, task, blocks=[block])),
                         ["E_SCOPE_DECL_INVALID"])

    def test_created_directory_covering_others_baseline_path_is_invalid(self) -> None:
        """F4：目录 created 盖住了 baseline 里别人的既有文件 → 拒，并点名被覆盖路径。"""
        task = make_task("T02", created=[{"path": "tests/fixtures/x/", "reason": "夹具根"}])
        block = make_block({"alpha": "src/codist/alpha.py"},
                           [make_task("T01", ("alpha#run",)), task])
        owners = (OwnerEntry("tests/fixtures/x/old.txt", "DRW-0002/T01", "别人的既有文件"),)
        issues = declaration_issues(
            block, task, owners=owners,
            baseline=frozenset({"tests/fixtures/x/old.txt"}), blocks=[block],
        )
        self.assertIn("E_SCOPE_DECL_INVALID", codes(issues))
        self.assertIn("tests/fixtures/x/old.txt", " ".join(issue.detail for issue in issues))

    def test_new_file_in_another_owners_module_is_refused(self) -> None:
        """F4：新文件也过全局属主；落进别人模块前缀不许放行。"""
        task = make_task("T02")
        block = make_block({"alpha": "src/codist/alpha.py"},
                           [make_task("T01", ("alpha#run",)), task])
        new_file = FileDiff("src/codist/alpha.py", (ChangedLine(1, "+", "x = 1"),),
                            is_new=True)
        self.assertIsNotNone(
            judge_file(new_file, "src/codist/alpha.py", block, task, blocks=[block])
        )

    def test_new_file_without_any_owner_is_refused(self) -> None:
        """REQ-113 / B2：``is_new`` 不再免检；无属主的新路径同样按规则⑦拒。

        旧实现对新文件整段 ``return None``（AUDIT-2026-11-08 B2：
        ``ownership.py`` 对 ``is_new`` 直接放行），于是“新建”成了绕过属主判定的口子。
        现在新建只免掉“基线已有 / prd 下新增”两条，属主派生照走：
        没有判据指得到属主就是 ``E_OWNER_UNKNOWN``（给了 ``repo``）/ ``E_SCOPE_DRIFT``。
        """
        task = make_task("T02")
        block = make_block({"alpha": "src/codist/alpha.py"},
                           [make_task("T01", ("alpha#run",)), task])
        new_file = FileDiff("notes/scratch.txt", (ChangedLine(1, "+", "x"),), is_new=True)
        finding = judge_file(new_file, "notes/scratch.txt", block, task, blocks=[block])
        self.assertEqual(finding.code, "E_SCOPE_DRIFT", finding)
        self.assertIn("未被本任务声明", finding.detail)
        repo = ownership.RepoIndex(paths=frozenset({"src/codist/alpha.py"}))
        owned = judge_file(new_file, "notes/scratch.txt", block, task,
                           repo=repo, blocks=[block])
        self.assertEqual(owned.code, "E_OWNER_UNKNOWN", owned)

    def test_new_file_owned_by_the_task_is_allowed(self) -> None:
        """反例的另一半：合法属主的新文件仍放行（拒绝不是一刀切）。"""
        block = make_block({"pkg": "src/codist/pkg/"},
                           [make_task("T01", ("pkg#run",))])
        task = block["tasks"][0]
        new_module = FileDiff("src/codist/pkg/new.py",
                              (ChangedLine(1, "+", "x = 1"),), is_new=True)
        self.assertIsNone(
            judge_file(new_module, "src/codist/pkg/new.py", block, task, blocks=[block])
        )
        declared = make_task("T02", created=[{"path": "tests/fixtures/t04/new.json",
                                              "reason": "新夹具"}])
        block2 = make_block({"alpha": "src/codist/alpha.py"},
                            [make_task("T01", ("alpha#run",)), declared])
        new_fixture = FileDiff("tests/fixtures/t04/new.json",
                               (ChangedLine(1, "+", "{}"),), is_new=True)
        self.assertIsNone(
            judge_file(new_fixture, "tests/fixtures/t04/new.json", block2, declared)
        )

    def test_modified_needs_a_line_range_or_field(self) -> None:
        task = make_task("T06", ("alpha#other",),
                         modified=[{"path": "AGENTS.md", "reason": "规则"}])
        self.assertIn("E_SCOPE_DECL_INVALID",
                      codes(declaration_issues(self.block, task, owners=self.owners)))

    def test_modified_pure_deletion_inside_range_is_allowed(self) -> None:
        task = make_task("T06", ("alpha#other",),
                         modified=[{"path": "AGENTS.md", "lines": "10-10", "reason": "规则"}])
        self.assertEqual(declaration_issues(self.block, task, owners=self.owners), [])
        deletion = FileDiff("AGENTS.md", (ChangedLine(10, "-", "旧路径"),))
        self.assertIsNone(judge_file(deletion, "AGENTS.md", self.block, task,
                                     owners=self.owners))

    def test_modified_pure_deletion_outside_range_is_refused(self) -> None:
        task = make_task("T06", ("alpha#other",),
                         modified=[{"path": "AGENTS.md", "lines": "10-10", "reason": "规则"}])
        deletion = FileDiff("AGENTS.md", (ChangedLine(11, "-", "旧路径"),))
        finding = judge_file(deletion, "AGENTS.md", self.block, task, owners=self.owners)
        self.assertEqual((finding.code, finding.line), ("E_SCOPE_DRIFT", 11))

    def test_modified_target_must_be_an_owned_owners_path(self) -> None:
        task = make_task("T06", ("alpha#other",),
                         modified=[{"path": "docs/PROGRESS.md", "lines": "1-1", "reason": "x"}])
        self.assertIn("E_SCOPE_DECL_INVALID",
                      codes(declaration_issues(self.block, task, owners=self.owners)))


class OwnersTableTest(unittest.TestCase):
    def test_duplicate_path_is_an_owner_conflict(self) -> None:
        entries = (OwnerEntry("AGENTS.md", "DRW-0002/T06", "a"),
                   OwnerEntry("AGENTS.md", "DRW-0002/T06", "b"))
        self.assertEqual(codes(owner_issues(entries)), ["E_OWNER_DUPLICATE"])

    def test_write_owners_merges_the_global_table(self) -> None:
        """单图 check 写的是仓库级表：已有条目只增不减（A4 复核发现的回归）。"""
        block = make_block(
            {"alpha": "src/codist/alpha.py"},
            [make_task("T01", ("alpha#run",),
                       owners=[{"path": "docs/PROGRESS.md", "owner": "DRW-0002/T01",
                                "reason": "进度表"}])],
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "OWNERS.json").write_text(
                json.dumps(
                    {
                        "schema": "codist/owners@1",
                        "entries": [
                            {"path": "AGENTS.md", "owner": "DRW-0002/T06", "reason": "规则"},
                            {"path": "docs/HANDOFF.md", "owner": "DRW-0002/T06", "reason": "交接"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            before = ownership.load_owners(root)
            self.assertEqual(len(before), 2)
            write_owners(block, root=root)
            after = {entry.path: entry.owner for entry in ownership.load_owners(root)}
            self.assertEqual(len(after), 3)
            self.assertEqual(after["docs/PROGRESS.md"], "DRW-0002/T01")
            self.assertEqual(after["AGENTS.md"], "DRW-0002/T06")
            self.assertEqual(after["docs/HANDOFF.md"], "DRW-0002/T06")

    def test_check_registration_candidate_handover_to_draft_target(self) -> None:
        """承接图已登记但工作树是未注册草稿时，handover 仍生效（A4/TODO 的假重复）。"""
        module = "shared"
        prefix = "src/codist/shared.py"
        candidate = make_block(
            {module: prefix}, [make_task("T01", (f"{module}#run",))], drawing_id="DRW-0101"
        )
        candidate["handover"] = [
            {"module": module, "to_drawing": "DRW-0102", "to_task": "T01",
             "capability_ref": "tests/test_ownership.py#candidate-handover"}
        ]
        target = make_block({module: prefix}, [make_task("T01", (f"{module}#run",))],
                            drawing_id="DRW-0102")
        third = make_block({module: prefix}, [make_task("T01", (f"{module}#run",))],
                           drawing_id="DRW-0103")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "drawings").mkdir()
            # 0103 是可信的已注册块；0102 登记在 registry，但工作树是 rev2 草稿。
            (root / "drawings" / "DRW-0103.md").write_text(
                drawing_markdown(third), encoding="utf-8"
            )
            draft = copy.deepcopy(target)
            draft["revision"] = 2
            (root / "drawings" / "DRW-0102.md").write_text(
                drawing_markdown(draft), encoding="utf-8"
            )
            for block in (target, third):
                append_registry(
                    root,
                    {
                        "drawing_id": block["drawing_id"],
                        "revision": block["revision"],
                        "drawing_hash": drawing_hash(block),
                        "prd_hash": "",
                        "at": "2026-11-05T00:00:00.000Z",
                    },
                )
            findings: list[dict[str, str]] = []
            check_registration(candidate, findings, root)
        self.assertEqual(findings, [])


    def test_check_registration_reports_owner_conflict(self) -> None:
        block = make_block(
            {"alpha": "src/codist/alpha.py"},
            [make_task("T01", ("alpha#run",),
                       owners=[{"path": "AGENTS.md", "owner": "DRW-0002/T01", "reason": "a"},
                               {"path": "AGENTS.md", "owner": "DRW-0002/T01", "reason": "b"}])],
            drawing_id="DRW-9002",
        )
        findings: list[dict] = []
        check_registration(block, findings)
        self.assertIn("E_OWNER_DUPLICATE", [item["code"] for item in findings])

    def test_legacy_drawing_without_owners_is_not_judged(self) -> None:
        block = make_block(
            {"alpha": "src/codist/alpha.py"},
            [make_task("T01", ("alpha#a",)), make_task("T02", ("alpha#b",))],
            drawing_id="DRW-0001",
        )
        findings: list[dict] = []
        check_registration(block, findings)
        self.assertEqual(findings, [])

    def test_non_owner_generated_is_allowed(self) -> None:
        block = make_block({"alpha": "src/codist/alpha.py"},
                           [make_task("T02", ("alpha#extension",),
                                      generated=["docs/PROGRESS.md"])])
        owners = (OwnerEntry("docs/PROGRESS.md", "DRW-0002/T01", "派生物"),)
        self.assertEqual(declaration_issues(block, block["tasks"][0], owners=owners), [])
        changed = FileDiff("docs/PROGRESS.md", (ChangedLine(1, "+", "进度"),))
        self.assertIsNone(judge_file(changed, "docs/PROGRESS.md", block, block["tasks"][0],
                                     owners=owners))

    def test_write_owners_materializes_sorted_and_idempotent(self) -> None:
        block = make_block(
            {"alpha": "src/codist/alpha.py"},
            [make_task("T01", ("alpha#run",),
                       owners=[{"path": "docs/PROGRESS.md", "owner": "DRW-0002/T01",
                                "reason": "派生物"},
                               {"path": "AGENTS.md", "owner": "DRW-0002/T01",
                                "reason": "规则"}])],
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first = write_owners(block, root=root)
            self.assertIsNotNone(first)
            data = first.read_bytes()
            self.assertEqual(write_owners(block, root=root).read_bytes(), data)
            document = json.loads(data.decode("utf-8"))
            self.assertEqual([entry["path"] for entry in document["entries"]],
                             ["AGENTS.md", "docs/PROGRESS.md"])

    def test_write_owners_refuses_a_broken_table(self) -> None:
        block = make_block(
            {"alpha": "src/codist/alpha.py"},
            [make_task("T01", ("alpha#run",),
                       owners=[{"path": "AGENTS.md", "owner": "DRW-0002/T01", "reason": "a"},
                               {"path": "AGENTS.md", "owner": "DRW-0002/T02", "reason": "b"}])],
        )
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(RuntimeError):
                write_owners(block, root=Path(temporary))


class DerivationTest(unittest.TestCase):
    def test_relative_path_rejects_escape_and_preserves_directory_marker(self) -> None:
        self.assertEqual(relative_path("docs/PROGRESS.md"), "docs/PROGRESS.md")
        self.assertEqual(relative_path("dispatch/M1/", allow_dir=True), "dispatch/M1/")
        for value in ("", "/abs.py", "C:/a.py", "../a.py", "a\\..\\b.py", "a\x00.py"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    relative_path(value, allow_dir=True)

    def test_cross_drawing_duplicate_module_without_handover_is_a_conflict(self) -> None:
        left = make_block({"shared": "src/codist/shared.py"},
                          [make_task("T01", ("shared#run",))], drawing_id="DRW-8001")
        right = make_block({"shared": "src/codist/shared.py"},
                           [make_task("T01", ("shared#run",))], drawing_id="DRW-8002")
        with self.assertRaises(OwnershipError) as caught:
            owner_of("DRW-8001", "src/codist/shared.py", blocks=[left, right])
        self.assertEqual(caught.exception.code, "E_OWNER_DUPLICATE")

    def test_handover_table_wins_over_two_declarations(self) -> None:
        left = make_block(dict.fromkeys(["ledger"], "src/codist/ledger.py"),
                          [make_task("T01", ("ledger#main",))], drawing_id="DRW-0001")
        right = make_block(dict.fromkeys(["ledger"], "src/codist/ledger.py"),
                           [make_task("T09", ("ledger#main",))], drawing_id="DRW-0002")
        # REQ-73：移交是注册产物里的数据，不是源码常量——这里显式给一条自持记录。
        right["handover"] = [{"module": "ledger", "to_drawing": "DRW-0002", "to_task": "T09",
                              "capability_ref": "tests/test_ownership.py#handover-data"}]
        owner = owner_of("DRW-0001", "src/codist/ledger.py", blocks=[left, right])
        self.assertEqual((owner.rule, owner.drawing, owner.name), (1, "DRW-0002", "T09"))
        self.assertEqual(HANDOVER["ledger"], ("DRW-0002", "T09"))

    def test_unknown_path_names_the_path(self) -> None:
        block = make_block({"alpha": "src/codist/alpha.py"},
                           [make_task("T01", ("alpha#run",))])
        with self.assertRaises(OwnershipError) as caught:
            owner_of("DRW-0002", "notes/scratch.txt", blocks=[block])
        self.assertEqual(caught.exception.code, "E_OWNER_UNKNOWN")
        self.assertEqual(caught.exception.path, "notes/scratch.txt")

    def test_validator_artifacts_have_no_task_owner(self) -> None:
        block = make_block({"alpha": "src/codist/alpha.py"},
                           [make_task("T01", ("alpha#run",))])
        for path in ("OWNERS.json", "drawings/DRW-0002.md", "ledger/HEAD.json",
                     "docs/plan.milestones.json"):
            with self.subTest(path=path):
                owner = owner_of("DRW-0002", path, blocks=[block])
                self.assertEqual((owner.kind, owner.name), ("validator", "validator"))

    def test_registration_reports_missing_ownership_as_present(self) -> None:
        """ownership 已就位；缺项集合必须与「CHECK_MODULES 里现场不可导入的模块」一致。"""
        block = drawing.read_document(ROOT / "drawings" / "DRW-0002.md")[0]
        self.assertIsNotNone(block)
        missing = drawing.run_attached_checks(block, [])
        self.assertNotIn("ownership", missing)                # T01 复核 §5.3 的本意，保留
        expected = {spec.module for spec in drawing.CHECK_MODULES
                    if drawing.load_checker(spec) is None}     # 派生，不写死任何模块名
        self.assertEqual(set(missing), expected)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
