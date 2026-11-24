"""DRW-0016/T06（N1）独立回归：通道④在 ``milestone_confirm`` 的可达性与留痕。

与 ``tests/test_audit_impact_channel.py`` 同一份契约（图纸 D-02），但用例是**自建**的
另一组判据，彼此不共享断言：

1. 有效授权命中 → ``milestones confirm`` 通过，留痕写 ``gate=grant`` + ``grant_id`` /
   授权来源 / 到期 / 命中里程碑，且影响面等级仍是 ``major``（不记成 none）；
2. 过期授权 → 拒，报错点名「授权未命中」与到期时刻；把同一条授权的到期改到未来后
   同一根立即通过（证明拒绝只来自到期判定）；
3. 里程碑不匹配 → 拒；把同一份授权的 ``scope.milestones`` 改成被确认的里程碑后通过
   （证明命中与否只由上下文决定）；
4. ``--now`` 必须是带时区的 ISO-8601：未注入 / 无时区 / 不可解析都 fail-closed 拒，
   且不抛异常（不读真实时钟）；
5. 授权文件读不动或 schema 不对 → 报成「坏授权」并单列 ``E_IMPACT_GRANT_MISS``，
   不得静默退化成「没有授权」。

夹具在 ``tests/fixtures/audit/grant-channel``；测试把它复制进临时根，不碰真实
``arch/grants``。
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from codist import arch_impact, milestones
from codist.canonical import content_hash, prd_hash

from tests import design_chain_support as support

NOW = "2026-11-08T21:00:00+08:00"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "audit"
GRANT_FIXTURE = FIXTURES / "grant-channel" / "arch" / "grants" / "GRANT-001.json"


class GrantGateBase(unittest.TestCase):
    """临时根：PRD rev19 + ARCH rev4 + 一条 ``major`` 影响面 + 可确认的 plan（M6）。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.prd = support.write_prd_doc(self.root)
        self.digest = prd_hash(self.prd)
        self.arch = dict(
            support.arch_block(revision=4),
            prd={"id": "PRD-0001", "rev": 19, "hash": self.digest},
        )
        self.installed = support.append_arch(self.root, self.arch)
        support.append_prd(self.root, 19, digest=self.digest)
        self.plan = support.milestones_block(
            {"id": "ARCH-0001", "rev": 4, "hash": self.installed["digest"]},
            {"hash": self.digest},
            groups=[["REQ-01", "REQ-02"]],
        )
        self.plan["milestones"][0]["id"] = "M6"
        support.write_impact(
            self.root, level="major", prd_rev=19, arch_rev=4,
            affected={"components": [], "modules": [],
                      "milestones": ["M6"], "drawings": []},
        )

    # ------------------------------------------------------------------ 夹具
    def draft_plan(self) -> None:
        (self.root / "docs").mkdir(parents=True, exist_ok=True)
        (self.root / "docs" / "MILESTONES.draft.md").write_text(
            support.milestones_markdown(self.plan), encoding="utf-8", newline="\n"
        )
        support.write_placeholder(
            self.root, kind="milestones", artifact_id="MILESTONES", revision=1,
            digest=content_hash(milestones.plan_document(self.plan)),
        )

    def install_grant_fixture(self) -> Path:
        target = self.root / "arch" / "grants" / "GRANT-001.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(GRANT_FIXTURE, target)
        return target

    def grant_path(self) -> Path:
        """当前根里的授权文件（夹具叫 GRANT-001.json，``write_grant`` 叫 <id>.json）。"""
        files = sorted((self.root / "arch" / "grants").glob("*.json"))
        return files[0] if files else self.root / "arch" / "grants" / "GRANT-001.json"

    def rewrite_grant(self, **changes: object) -> None:
        path = self.grant_path()
        document = json.loads(path.read_text(encoding="utf-8"))
        document.update(changes)
        path.write_text(
            json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n",
        )

    # ------------------------------------------------------------------ 执行
    def confirm(self, now: str | None = NOW) -> tuple[int, str]:
        argv = ["confirm", "--root", str(self.root)]
        if now is not None:
            argv += ["--now", now]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = milestones.main(argv)
        return code, out.getvalue() + err.getvalue()

    def verdict(self) -> dict:
        return arch_impact.point_verdict(
            self.root, "milestone_confirm", events=support.events(self.root),
            prd_id="PRD-0001", prd_rev=19, arch_id="ARCH-0001", arch_rev=4,
            milestones=["M6"], now=NOW,
        )

    def plan_path(self) -> Path:
        return self.root / "docs" / "plan.milestones.json"

    def assert_refused(self, code: int, text: str, *, miss: bool = True) -> None:
        self.assertEqual(code, 2, text)
        self.assertIn("E_MS_ARCH_HOLD", text)
        if miss:
            self.assertIn("授权未命中", text)
        else:
            # 没有任何授权文件时不许多报一条「授权未命中」：两种失败要可区分。
            self.assertNotIn("授权未命中", text)
        self.assertFalse(self.plan_path().exists())


class DrawingAmendGrantTest(unittest.TestCase):
    def test_amend_passes_clock_to_impact_gate(self) -> None:
        from unittest import mock

        from codist import drawing
        from tests import test_alignment_flow as align_fx

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = align_fx._seed_two_pair_repo(root)
            align_fx._write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="major")
            candidate = align_fx._compliant_v7_drawing(
                env["p2"], "DRW-0002", 2, "M2", env["pin_a5"], module="beta",
                req_refs=["REQ-02"], ac_refs=["AC-02"],
                ac_cmd=env["p2"]["acceptance"][2]["verify"]["cmd"], test_file="tests/test_beta.py",
            )
            support.write_placeholder(root, kind="drawing", artifact_id="DRW-0002", revision=2,
                                      digest=candidate["confirmation"]["drawing_hash"])
            path = align_fx._write_candidate(root, candidate)
            argv = ["amend", str(path), "--reason", "repair", "--of", "1", "--root", str(root), "--json"]
            without_grant = io.StringIO()
            with contextlib.redirect_stdout(without_grant):
                self.assertEqual(drawing.main(argv), 2)
            self.assertIn("E_IMPACT_HOLD", [item["code"] for item in json.loads(without_grant.getvalue())])

            support.write_grant(root, task="DRW-0002/T01", drawings=["DRW-0002"])
            with_grant = io.StringIO()
            with mock.patch.object(drawing.clock, "utc_now", return_value=drawing.clock_arg(NOW)), contextlib.redirect_stdout(with_grant):
                exit_code = drawing.main(argv)
            findings = json.loads(with_grant.getvalue())
            self.assertNotIn("E_IMPACT_GRANT_SHAPE", [item["code"] for item in findings], findings)
            self.assertNotIn("E_IMPACT_HOLD", [item["code"] for item in findings], findings)
            self.assertEqual(exit_code, 0, findings)


class ValidGrantTest(GrantGateBase):
    def test_hit_passes_and_leaves_grant_facts_in_the_trail(self) -> None:
        self.draft_plan()
        # 没有授权时先证明通道④ 确实挡着（否则后面的通过证明不了它）。
        code, text = self.confirm()
        self.assert_refused(code, text, miss=False)
        self.assertNotIn("gate=grant", text)

        self.install_grant_fixture()
        code, text = self.confirm()
        self.assertEqual(code, 0, text)
        self.assertIn("gate=grant", text)
        self.assertIn("G-0001", text)
        self.assertIn("operator@2026-11-08:authorize-DRW-0016#independent-task", text)
        self.assertIn("2026-12-31T23:59:59+08:00", text)
        self.assertIn("命中里程碑=['M6']", text)
        # 授权放行 ≠ 影响面为 none：等级必须还是 major。
        self.assertIn("影响面等级 major", text)
        self.assertNotIn("gate=none", text)

        gate = self.verdict()["gate"]
        self.assertEqual(gate["kind"], "grant")
        self.assertEqual(gate["impact"], "major")
        self.assertEqual(gate["grant_id"], "G-0001")
        self.assertEqual(gate["source"],
                         "operator@2026-11-08:authorize-DRW-0016#independent-task")
        self.assertEqual(gate["expires_at"], "2026-12-31T23:59:59+08:00")
        self.assertEqual(gate["milestones"], ["M6"])

        plan = json.loads(self.plan_path().read_text(encoding="utf-8"))
        self.assertEqual([item["id"] for item in plan["milestones"]], ["M6"])
        self.assertEqual(support.events(self.root)[-1]["type"], "milestones.confirmed")

    def test_json_report_carries_the_same_gate_object(self) -> None:
        self.draft_plan()
        self.install_grant_fixture()
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = milestones.main(
                ["confirm", "--root", str(self.root), "--now", NOW, "--json"]
            )
        self.assertEqual(code, 0, out.getvalue())
        report = json.loads(out.getvalue())
        self.assertEqual(report["gate"]["kind"], "grant")
        self.assertEqual(report["gate"]["grant_id"], "G-0001")
        self.assertEqual(report["gate"]["impact"], "major")
        self.assertEqual(report["event"]["type"], "milestones.confirmed")


class ExpiredGrantTest(GrantGateBase):
    def test_expired_is_a_miss_and_not_an_absence(self) -> None:
        self.draft_plan()
        self.install_grant_fixture()
        self.rewrite_grant(expires_at="2026-11-07T00:00:00+08:00")
        code, text = self.confirm()
        self.assert_refused(code, text)
        self.assertIn("到期", text)
        self.assertIn("2026-11-07T00:00:00+08:00", text)
        verdict = self.verdict()
        self.assertIn("E_IMPACT_GRANT_MISS", [item["code"] for item in verdict["hold"]])
        self.assertIsNone(verdict["gate"])

        # 只把到期改到未来：同一根、同一份 plan 立即通过 —— 拒绝只来自到期判定。
        self.rewrite_grant(expires_at="2026-12-31T23:59:59+08:00")
        code, text = self.confirm()
        self.assertEqual(code, 0, text)
        self.assertIn("gate=grant", text)


class MilestoneMismatchTest(GrantGateBase):
    def test_scope_outside_the_confirmed_plan_is_a_miss(self) -> None:
        self.draft_plan()
        support.write_grant(
            self.root, task="M6/T01", drawings=[], milestones=["M9"]
        )
        code, text = self.confirm()
        self.assert_refused(code, text)
        self.assertIn("M9", text)
        self.assertIn("不覆盖 ['M6']", text)
        verdict = self.verdict()
        self.assertIn("E_IMPACT_GRANT_MISS", [item["code"] for item in verdict["hold"]])
        self.assertIsNone(verdict["gate"])

        # 只把 scope 换到被确认的里程碑：同一份授权立即命中 —— 命中只由上下文决定。
        self.rewrite_grant(scope={"drawings": [], "milestones": ["M6"]})
        code, text = self.confirm()
        self.assertEqual(code, 0, text)
        self.assertIn("gate=grant", text)


class ClockInjectionTest(GrantGateBase):
    def test_missing_clock_still_fails_closed_with_a_grant(self) -> None:
        self.draft_plan()
        self.install_grant_fixture()
        code, text = self.confirm(now=None)
        self.assert_refused(code, text)
        self.assertIn("未注入时钟", text)

    def test_naive_clock_is_refused_without_crashing(self) -> None:
        self.draft_plan()
        self.install_grant_fixture()
        code, text = self.confirm(now="2026-11-08T21:00:00")     # 无时区
        self.assert_refused(code, text)
        self.assertIn("不是带时区的 ISO-8601", text)

        code, text = self.confirm(now="不是时间")
        self.assert_refused(code, text)
        self.assertIn("不是带时区的 ISO-8601", text)

        # 注入一个合法时钟后同一根通过：坏时钟是输入问题，不是「没有授权」。
        code, text = self.confirm()
        self.assertEqual(code, 0, text)

    def test_active_grants_returns_findings_instead_of_raising(self) -> None:
        self.install_grant_fixture()
        for bad in ("2026-11-08T21:00:00", "不是时间"):
            grants, findings = arch_impact.active_grants(self.root, bad)
            self.assertEqual(grants, [])
            self.assertIn("E_IMPACT_GRANT_SHAPE",
                          [item["code"] for item in findings])
        grants, findings = arch_impact.active_grants(self.root, NOW)
        self.assertEqual([grant["grant_id"] for grant in grants], ["G-0001"])
        self.assertEqual(findings, [])


class BadGrantFileTest(GrantGateBase):
    def test_wrong_schema_grant_is_not_treated_as_absent(self) -> None:
        self.draft_plan()
        path = self.grant_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "schema": "codist/impact-grant@0",
            "grant_id": "G-0001",
        }), encoding="utf-8", newline="\n")
        code, text = self.confirm()
        self.assert_refused(code, text)
        self.assertIn("codist/impact-grant@0", text)
        verdict = self.verdict()
        self.assertIn("E_IMPACT_GRANT_MISS", [item["code"] for item in verdict["hold"]])

        grants, findings = arch_impact.active_grants(self.root, NOW)
        self.assertEqual(grants, [])
        self.assertIn("E_IMPACT_GRANT_SHAPE", [item["code"] for item in findings])

    def test_unreadable_grant_file_is_reported(self) -> None:
        path = self.grant_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{ 这不是 json", encoding="utf-8", newline="\n")
        grants, findings = arch_impact.active_grants(self.root, NOW)
        self.assertEqual(grants, [])
        self.assertIn("E_IMPACT_GRANT_SHAPE", [item["code"] for item in findings])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
