"""REQ-153 / AC-179：钉死输入的契约冲击锥与 codist/impact@2（M7B T3）。

覆盖 AC-179 全部 5 个 case（c1..c5）：
- c1: T0 rev35/26 @1→@2 后在注册态根上 ``impact_cone check --pair`` 退 0；历史 @1 仍可读，新建 @1 被拒；
- c2: ``cone.inputs[]`` 乱序重排同 ``sha256``；新增 REQ/AC 不进锥；
- c3: 记录后改源码/加导入仍 0；记录后注册无关新图（及原图升版）仍 0（P0 回归）；
- c4: 删除被旧图认领的 REQ 按旧并新认领不判 ``degraded_unknown``；新旧均无人认领判 ``degraded_unknown``；
  二阶覆盖 wiring / produces→consumes / 跨图 ref & depends_on / 同组件模块 / 关联 ADR；
- c5: 篡改 ``sha256``、漏答二阶、证据路径不存在或越界、缺记录 → 精确错误码且退 2（含四点位透传）。
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from codist import (
    arch_impact, closure, dispatch, drawing, drawing_registry, impact,
    impact_cone, impact_cone_inputs, milestones, prd_registry,
)
from codist.arch_schema import content_digest as arch_digest, parse as parse_arch
from codist.canonical import content_hash, prd_digest, prd_hash, sha256_hex
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger
from codist.prd_parse import parse_document as parse_prd

from tests import design_chain_support as support
from tests import drawing_support as drawing_support
from tests.support import ROOT
from tests.registration_support import fixture_append


def _run_cli(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = impact_cone.main(argv)
    return code, out.getvalue(), err.getvalue()


def _prd_doc(
    revision: int,
    reqs: list[dict[str, Any]],
    acs: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "schema": "codist/prd@2",
        "prd_id": "PRD-0001",
        "revision": revision,
        "title": f"夹具 PRD rev{revision}",
        "requirements": reqs,
        "acceptance": acs,
    }


def _register_prd(root: Path, block: dict[str, Any]) -> str:
    h = prd_hash(block)
    d = prd_digest(block.get("requirements"), block.get("acceptance"))
    prd_registry.write_artifact(root, block, h, d)
    prd_registry.append_registry(root, {
        "prd_id": block["prd_id"], "revision": block["revision"],
        "prd_hash": h, "digest": d, "at": support.FIXED_AT,
    })
    support.write_prd_block(root, block)
    fixture_append(Ledger(root),
        "prd.registered", {"role": "validator", "id": "codist.prd"},
        {"kind": "prd", "id": block["prd_id"], "rev": block["revision"]},
        {
            "prd_id": block["prd_id"], "revision": block["revision"],
            "prd_hash": h, "digest": d, "title": block["title"],
            "req_count": len(block["requirements"]), "ac_count": len(block["acceptance"]),
            "confirmed_by": "operator", "confirmed_at": support.FIXED_AT,
        },
    )
    return h


def _register_drawing(root: Path, block: dict[str, Any], *, archive: bool = True) -> str:
    dhash = drawing_hash(block)
    art = drawing_registry.write_artifact(root, block)
    jhash = sha256_hex(art.read_bytes())
    md_text = (
        f"# {block['drawing_id']}\n\n```codist-drawing\n"
        + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n"
    )
    md_path = root / "drawings" / f"{block['drawing_id']}.md"
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(md_text, encoding="utf-8", newline="\n")
    if archive:
        arch_path = root / "drawings" / "archive" / f"{block['drawing_id']}.rev{block['revision']}.md"
        arch_path.parent.mkdir(parents=True, exist_ok=True)
        arch_path.write_text(md_text, encoding="utf-8", newline="\n")
    drawing_registry.append_registry(root, {
        "drawing_id": block["drawing_id"], "revision": block["revision"],
        "drawing_hash": dhash, "prd_hash": block["prd"]["hash"], "at": support.FIXED_AT,
    })
    fixture_append(Ledger(root),
        "drawing.validated", {"role": "validator", "id": "codist.drawing"},
        {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
        {
            "drawing_id": block["drawing_id"], "revision": block["revision"],
            "drawing_hash": dhash, "json_hash": jhash, "prd": block["prd"],
            "task_ids": [t["task_id"] for t in block.get("tasks") or ()],
        },
    )
    return dhash


def _make_drawing(
    drawing_id: str,
    revision: int,
    prd_hash_val: str,
    *,
    req_refs: list[str],
    ac_refs: list[str],
    modules: list[str],
    tasks: list[dict[str, Any]],
    entrypoints: list[dict[str, Any]] | None = None,
    wiring: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "schema": "codist/drawing@7",
        "drawing_id": drawing_id,
        "revision": revision,
        "milestone": "M7B",
        "prd": {"id": "PRD-0001", "rev": 1, "hash": prd_hash_val},
        "scope": {"req_refs": req_refs, "ac_refs": ac_refs},
        "architecture": {
            "layers": [{"id": "domain"}, {"id": "service"}],
            "modules": [{"id": m, "layer": "domain", "path_prefix": f"src/codist/{m}.py"} for m in modules],
            "entrypoints": entrypoints or [],
            "wiring": wiring or [],
        },
        "tasks": tasks,
    }


def _build_defenses(root: Path, cone: dict[str, Any], evidence_rel: str = "docs/ev.md") -> dict[str, Any]:
    ev_file = root / evidence_rel
    ev_file.parent.mkdir(parents=True, exist_ok=True)
    ev_file.write_text("evidence\n", encoding="utf-8", newline="\n")
    return {
        "contract_break": [
            {
                "kind": k, "target": t, "verdict": "no_break",
                "rationale": f"{k}:{t} 已核验无契约破坏", "evidence": evidence_rel,
            }
            for k, t in impact_cone.second_order_targets(cone)
        ],
        "scope_drift": "无越界扩范围",
        "silent_degrade": "钉死输入与账本核验，fail-closed 不降级",
    }


def _seed_cone_root(root: Path) -> dict[str, Any]:
    """构造含双版本 PRD/ARCH、主图 DRW-0001 与二阶依赖图 DRW-0002 的完整临时根。"""
    p1 = _prd_doc(
        1,
        [
            {"req_id": "REQ-01", "statement": "旧条款一", "origin": "user", "acceptance": ["AC-01"]},
            {"req_id": "REQ-02", "statement": "旧条款二", "origin": "user", "acceptance": ["AC-02"]},
        ],
        [
            {"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
            {"ac_id": "AC-02", "criterion": "验二", "verify": {"kind": "command", "cmd": "y", "expect_exit": 0}},
        ],
    )
    h1 = _register_prd(root, p1)
    a1 = support.arch_block(
        revision=4,
        prd={"id": "PRD-0001", "rev": 1, "hash": h1},
        components=[
            {"id": "core", "req_refs": ["REQ-01"], "rejects": ["r1"]},
            {"id": "review", "req_refs": ["REQ-02"], "rejects": ["r2"]},
        ],
        modules=[
            {"id": "alpha", "component": "core", "layer": "domain", "status": "existing"},
            {"id": "alpha_peer", "component": "core", "layer": "domain", "status": "existing"},
            {"id": "beta", "component": "review", "layer": "service", "status": "existing"},
            {"id": "gamma", "component": "review", "layer": "service", "status": "existing"},
        ],
        adrs=[{"id": "ADR-001", "gap": "REQ-01 约束", "options": "a/b", "decision": "围绕 REQ-01", "owner": "op", "revisit": "M8"}],
    )
    support.append_arch(root, a1)

    d1 = _make_drawing(
        "DRW-0001", 1, h1, req_refs=["REQ-01"], ac_refs=["AC-01"], modules=["alpha"],
        entrypoints=[{"id": "EP-01", "kind": "api", "created_by": "T01", "invoke": "x"}],
        wiring=[{"id": "W-01", "from": "entrypoint:EP-01", "to": "alpha#run"}],
        tasks=[{
            "task_id": "T01", "kind": "build",
            "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "declarations": {"authority_of": ["alpha#run"]},
            "deliverables": [{"id": "D-01", "name": "src/codist/alpha.py", "produces": [{"kind": "symbol", "ref": "alpha#run"}]}],
        }],
    )
    _register_drawing(root, d1)

    d2 = _make_drawing(
        "DRW-0002", 1, h1, req_refs=["REQ-02"], ac_refs=["AC-02"], modules=["beta", "gamma"],
        entrypoints=[
            {"id": "EP-01", "kind": "api", "ref": {"drawing_id": "DRW-0001", "revision": 1, "entrypoint": "EP-01"}},
        ],
        wiring=[{"id": "W-01", "from": "beta#call", "to": "alpha#run"}],
        tasks=[
            {
                "task_id": "T01", "kind": "build", "depends_on": ["DRW-0001/T01"],
                "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]},
                "consumes": [{"kind": "symbol", "ref": "alpha#run"}],
                "deliverables": [{"id": "D-01", "name": "src/codist/beta.py"}],
            },
            {
                "task_id": "T02", "kind": "build",
                "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]},
                "deliverables": [{"id": "D-02", "name": "src/codist/gamma.py"}],
            },
        ],
    )
    _register_drawing(root, d2)

    p2 = _prd_doc(
        2,
        [
            {"req_id": "REQ-01", "statement": "修订后的条款一", "origin": "user", "acceptance": ["AC-01"]},
            {"req_id": "REQ-02", "statement": "旧条款二", "origin": "user", "acceptance": ["AC-02"]},
            {"req_id": "REQ-03", "statement": "新增条款三（不进锥）", "origin": "user", "acceptance": ["AC-03"]},
        ],
        [
            {"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
            {"ac_id": "AC-02", "criterion": "验二", "verify": {"kind": "command", "cmd": "y", "expect_exit": 0}},
            {"ac_id": "AC-03", "criterion": "新增验三", "verify": {"kind": "command", "cmd": "z", "expect_exit": 0}},
        ],
    )
    h2 = _register_prd(root, p2)
    a2 = dict(a1, revision=5, prd={"id": "PRD-0001", "rev": 2, "hash": h2})
    support.append_arch(root, a2)

    bp = {"prd_id": "PRD-0001", "prd_rev": 1, "arch_id": "ARCH-0001", "arch_rev": 4}
    hp = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 5}
    bundle = impact_cone_inputs.load_cone_inputs(root, base_pair=bp, head_pair=hp)
    cone = impact_cone.compute(bundle)
    td = _build_defenses(root, cone)
    diff = arch_impact.diff_blocks(a1, a2, drawings=arch_impact.drawings_index(root))
    record: dict[str, Any] = {
        "schema": impact_cone.SCHEMA_V2, "pair": hp, "level": "minor",
        "affected": {
            "components": sorted(cone["first_order"]["components"]),
            "modules": sorted(cone["first_order"]["modules"]),
            "milestones": ["M7B"],
            "drawings": sorted(cone["first_order"]["drawings"]),
        },
        "evidence": {"diff_sha256": arch_impact.diff_digest(diff), "summary": "v2", "diff": diff, "verified_content": True},
        "rationale": "修订 REQ-01", "decided_by": "operator", "at": support.FIXED_AT, "revision": 1,
        "cone": cone, "three_defenses": td, "source_callers_hint": [],
    }
    return {"base_pair": bp, "head_pair": hp, "bundle": bundle, "cone": cone, "record": record, "h2": h2}


class ImpactCone(unittest.TestCase):
    def test_c1(self) -> None:
        """T0 rev35/26 升 @2 后 check --pair 退 0；历史 @1 仍可读，新建 @1 被拒。"""
        v2_path = ROOT / "arch" / "impacts" / "PRD-0001.rev35__ARCH-0001.rev26.json"
        v2_rec = json.loads(v2_path.read_text(encoding="utf-8"))
        self.assertEqual(v2_rec["schema"], "codist/impact@2")
        self.assertEqual(v2_rec["cone"]["status"], "complete")
        self.assertEqual(v2_rec["cone"]["first_order"]["reqs"], ["REQ-126", "REQ-129", "REQ-66"])
        # 历史 @1 记录仍可读
        loaded = arch_impact.load_records(ROOT)
        self.assertTrue(any(r.get("schema") == "codist/impact@1" for r in loaded))
        self.assertTrue(any(r.get("schema") == "codist/impact@2" for r in loaded))

        # 在独立真实账本截面 + 补齐注册态 rev35/26 的隔离临时根上验证 check --pair 退 0
        # 图纸清单严格从真实账本 Ledger(ROOT) 独立派生，不从被测记录自己的 cone.inputs 反推
        real_drws: dict[str, dict[str, Any]] = {}
        for ev in Ledger(ROOT).verified_events():
            if ev.get("type") != "drawing.validated":
                continue
            p = ev.get("payload") or {}
            did, rev = p.get("drawing_id"), p.get("revision")
            if isinstance(did, str) and isinstance(rev, int):
                prev = real_drws.get(did)
                if prev is None or rev > prev["revision"]:
                    real_drws[did] = dict(p)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 先按真实时间顺序注册上一对 PRD rev34 / ARCH rev25 与真实账本全部 20 张已注册图纸最新版
            p34 = json.loads((ROOT / "prd" / "PRD-0001.rev34.json").read_text(encoding="utf-8"))["machine"]
            _register_prd(root, p34)
            text25 = (ROOT / "arch" / "ARCH-0001.rev25.md").read_text(encoding="utf-8")
            blk25, fnd25 = parse_arch(text25)
            self.assertEqual(fnd25, [])
            assert blk25 is not None
            snap25 = root / "arch" / "ARCH-0001.rev25.md"
            snap25.parent.mkdir(parents=True, exist_ok=True)
            snap25.write_text(text25, encoding="utf-8", newline="\n")
            fixture_append(Ledger(root),
                "arch.registered", {"role": "validator", "id": "codist.arch"},
                {"kind": "arch", "id": "ARCH-0001", "rev": 25},
                {
                    "schema": "codist/arch@3", "arch_id": "ARCH-0001", "revision": 25,
                    "arch_hash": arch_digest(blk25), "prd": blk25.get("prd"),
                    "confirmation": blk25.get("confirmation") or {"by": "operator", "at": support.FIXED_AT},
                    "snapshot": {"path": "arch/ARCH-0001.rev25.md", "sha256": sha256_hex(snap25.read_bytes())},
                },
            )
            for did, meta in sorted(real_drws.items()):
                rev, dhash = int(meta["revision"]), str(meta["drawing_hash"])
                src_art = ROOT / "drawings" / f"{did}.rev{rev}.json"
                dst_art = root / "drawings" / f"{did}.rev{rev}.json"
                dst_art.parent.mkdir(parents=True, exist_ok=True)
                raw = src_art.read_bytes()
                dst_art.write_bytes(raw)
                src_md = ROOT / "drawings" / f"{did}.md"
                if src_md.is_file():
                    shutil.copyfile(src_md, root / "drawings" / f"{did}.md")
                fixture_append(Ledger(root),
                    "drawing.validated", {"role": "validator", "id": "codist.drawing"},
                    {"kind": "drawing", "id": did, "rev": rev},
                    {
                        "drawing_id": did, "revision": rev, "drawing_hash": dhash,
                        "json_hash": sha256_hex(raw),
                        "prd": json.loads(raw.decode("utf-8"))["prd"], "task_ids": [],
                    },
                )
            # 再注册当前新对 PRD rev35 与 ARCH rev26（读已落盘 rev35/rev26 快照，不依赖工作树最新 rev）
            p35 = json.loads((ROOT / "prd" / "PRD-0001.rev35.json").read_text(encoding="utf-8"))["machine"]
            _register_prd(root, p35)
            text26 = (ROOT / "arch" / "ARCH-0001.rev26.md").read_text(encoding="utf-8")
            blk26, fnd26 = parse_arch(text26)
            self.assertEqual(fnd26, [])
            assert blk26 is not None
            snap26 = root / "arch" / "ARCH-0001.rev26.md"
            snap26.write_text(text26, encoding="utf-8", newline="\n")
            fixture_append(Ledger(root),
                "arch.registered", {"role": "validator", "id": "codist.arch"},
                {"kind": "arch", "id": "ARCH-0001", "rev": 26},
                {
                    "schema": "codist/arch@3", "arch_id": "ARCH-0001", "revision": 26,
                    "arch_hash": arch_digest(blk26), "prd": blk26.get("prd"),
                    "confirmation": blk26.get("confirmation") or {"by": "operator", "at": support.FIXED_AT},
                    "snapshot": {"path": "arch/ARCH-0001.rev26.md", "sha256": sha256_hex(snap26.read_bytes())},
                },
            )
            # 按真实注册态重算 rev35/26 冲击锥（验证同组件 plan#main -> DRW-0001/T06 进入二阶）并校验通过
            bp35 = {"prd_id": "PRD-0001", "prd_rev": 34, "arch_id": "ARCH-0001", "arch_rev": 25}
            hp35 = {"prd_id": "PRD-0001", "prd_rev": 35, "arch_id": "ARCH-0001", "arch_rev": 26}
            cone35 = impact_cone.compute(impact_cone_inputs.load_cone_inputs(root, base_pair=bp35, head_pair=hp35))
            self.assertEqual(cone35["status"], "complete")
            self.assertIn("DRW-0001/T06", cone35["second_order"]["tasks"])
            rec35 = json.loads(json.dumps(v2_rec))
            rec35["cone"] = cone35
            rec35["three_defenses"] = _build_defenses(root, cone35, "docs/ev-rev35.md")
            impact_cone.write_record(root, rec35)
            code, out, _err = _run_cli(["check", "--pair", "PRD-0001.rev35__ARCH-0001.rev26", "--root", str(root)])
            self.assertEqual(code, 0, out)
            code_all, out_all, _ = _run_cli(["check", "--root", str(root)])
            self.assertEqual(code_all, 0, out_all)

            # 历史 @1 可被 load_records 读取，但新建 @1 一律被拒
            v1_path = ROOT / "arch" / "impacts" / "PRD-0001.rev34__ARCH-0001.rev25.json"
            v1_rec = json.loads(v1_path.read_text(encoding="utf-8"))
            self.assertEqual(arch_impact.validate_record(v1_rec), [])
            self.assertIn("E_IMPACT_SHAPE", [f["code"] for f in arch_impact.validate_record(v1_rec, writable=True)])
            with self.assertRaises(ValueError):
                impact_cone._write_record_unchecked(root, v1_rec)
            with self.assertRaises(ValueError):
                arch_impact.write_impact_v2(root, v1_rec)
            cli_v1, out_v1, _ = _run_cli([
                "record", "--root", str(root), "--prd-rev", "35", "--arch-rev", "26",
                "--level", "minor", "--summary", "x", "--rationale", "x",
                "--at", support.FIXED_AT, "--schema", "codist/impact@1",
            ])
            self.assertEqual(cli_v1, 2, out_v1)
            self.assertIn("E_IMPACT_SHAPE", out_v1)

        # 未注册 rev35/26 的临时根不得伪造通过：必须 fail-closed 报 E_IMPACT_CONE_MISMATCH 退 2
        with tempfile.TemporaryDirectory() as tmp_unreg:
            u_root = Path(tmp_unreg)
            impact_cone._write_record_unchecked(u_root, v2_rec)
            Ledger(u_root).append("loop.started", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {"degraded": False})
            unreg_code, unreg_out, _ = _run_cli(["check", "--pair", "PRD-0001.rev35__ARCH-0001.rev26", "--root", str(u_root)])
            self.assertEqual(unreg_code, 2, unreg_out)
            self.assertIn("E_IMPACT_CONE_MISMATCH", unreg_out)

    def test_c2(self) -> None:
        """乱序 inputs[] 重排同哈希；新增 REQ/AC 不进锥。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seeded = _seed_cone_root(root)
            cone = seeded["cone"]
            # 新增 REQ-03 / AC-03 不进锥
            self.assertEqual(cone["first_order"]["reqs"], ["REQ-01"])
            self.assertNotIn("REQ-03", cone["first_order"]["reqs"])
            self.assertNotIn("AC-03", cone["first_order"]["acs"])
            # 乱序 inputs[] 传入 compute 与写盘重算均得同一 sha256
            scrambled_bundle = dict(seeded["bundle"], inputs=list(reversed(seeded["bundle"]["inputs"])))
            cone_scrambled = impact_cone.compute(scrambled_bundle)
            self.assertEqual(cone_scrambled["sha256"], cone["sha256"])
            self.assertEqual(cone_scrambled["inputs"], cone["inputs"])

            rec = dict(seeded["record"])
            rec["cone"] = dict(cone, inputs=list(reversed(cone["inputs"])))
            impact_cone.write_record(root, rec)
            code, out, _ = _run_cli(["check", "--pair", "PRD-0001.rev2__ARCH-0001.rev5", "--root", str(root)])
            self.assertEqual(code, 0, out)

    def test_c3(self) -> None:
        """记录后改源码/加导入仍 0；记录后注册无关新图与原图升版仍 0（P0 回归）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seeded = _seed_cone_root(root)
            impact_cone.write_record(root, seeded["record"])
            orig_sha = seeded["cone"]["sha256"]

            # 1) 修改工作区源码并新增导入 + 字符串字面量（不进哈希）
            src_dir = root / "src" / "codist"
            src_dir.mkdir(parents=True, exist_ok=True)
            (src_dir / "__init__.py").write_text("", encoding="utf-8")
            (src_dir / "alpha.py").write_text("def run():\n    return 1\n", encoding="utf-8")
            (src_dir / "new_caller.py").write_text(
                "from . import alpha\nLITERAL = 'beta gamma'\n", encoding="utf-8"
            )
            hints = impact_cone_inputs.source_callers_hint(root, ["alpha"])
            self.assertEqual([h["caller"] for h in hints], ["new_caller"])
            # 不扫字符串字面量
            self.assertEqual(impact_cone_inputs.source_callers_hint(root, ["beta"]), [])

            code, out, _ = _run_cli(["check", "--pair", "PRD-0001.rev2__ARCH-0001.rev5", "--root", str(root)])
            self.assertEqual(code, 0, out)

            # 2) P0 回归：记录之后注册一张全新无关图纸 DRW-0099
            d_new = _make_drawing(
                "DRW-0099", 1, seeded["h2"], req_refs=["REQ-03"], ac_refs=["AC-03"], modules=["delta"],
                tasks=[{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}}],
            )
            _register_drawing(root, d_new)
            # 同时把旧图 DRW-0001 升版到 rev2（覆盖 drawings/DRW-0001.md）
            d1_v2 = _make_drawing(
                "DRW-0001", 2, seeded["h2"], req_refs=["REQ-01", "REQ-03"], ac_refs=["AC-01", "AC-03"], modules=["alpha"],
                tasks=[{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03"]}}],
            )
            _register_drawing(root, d1_v2)

            code2, out2, _ = _run_cli(["check", "--pair", "PRD-0001.rev2__ARCH-0001.rev5", "--root", str(root)])
            self.assertEqual(code2, 0, out2)
            # 确认重算哈希一字节不变
            pinned = impact_cone_inputs.load_pinned_inputs(
                root, seeded["cone"]["inputs"], head_pair=seeded["head_pair"],
                base_pair=seeded["base_pair"], ledger_seq=seeded["cone"].get("ledger_seq"),
                pin_base_pair=("base_pair" in seeded["cone"]),
            )
            self.assertEqual(impact_cone.compute(pinned)["sha256"], orig_sha)

    def test_c4(self) -> None:
        """删除被旧图认领的 REQ 按旧并新认领不判 degraded_unknown；新旧均空判 degraded_unknown；二阶闭包全覆盖。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seeded = _seed_cone_root(root)
            so = seeded["cone"]["second_order"]
            # 验证二阶覆盖 wiring / produces->consumes / 跨图 ref & depends_on / 同组件模块 / 关联 ADR
            self.assertIn("DRW-0002", so["drawings"])
            self.assertIn("DRW-0002/T01", so["tasks"])
            self.assertIn("beta", so["modules"])        # wiring 反向
            self.assertIn("alpha_peer", so["modules"])  # 同组件模块
            self.assertIn("ADR-001", so["adrs"])        # 关联 ADR

        # 场景 A：删除被旧图认领的 REQ-01，且新 ARCH 也摘除 REQ-01 → 仍从旧快照定位认领方，不 degraded_unknown
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p1 = _prd_doc(1, [{"req_id": "REQ-01", "statement": "将被删", "origin": "user", "acceptance": ["AC-01"]}],
                          [{"ac_id": "AC-01", "criterion": "c", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}}])
            h1 = _register_prd(root, p1)
            a1 = support.arch_block(revision=4, prd={"id": "PRD-0001", "rev": 1, "hash": h1},
                                    components=[{"id": "core", "req_refs": [], "rejects": ["r"]}],
                                    modules=[{"id": "alpha", "component": "core", "layer": "domain", "status": "existing"}])
            support.append_arch(root, a1)
            d1 = _make_drawing("DRW-0001", 1, h1, req_refs=["REQ-01"], ac_refs=["AC-01"], modules=["alpha"],
                               tasks=[{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}])
            _register_drawing(root, d1)
            p2 = _prd_doc(2, [], [])
            h2 = _register_prd(root, p2)
            a2 = dict(a1, revision=5, prd={"id": "PRD-0001", "rev": 2, "hash": h2})
            support.append_arch(root, a2)
            bp = {"prd_id": "PRD-0001", "prd_rev": 1, "arch_id": "ARCH-0001", "arch_rev": 4}
            hp = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 5}
            cone = impact_cone.compute(impact_cone_inputs.load_cone_inputs(root, base_pair=bp, head_pair=hp))
            self.assertEqual(cone["status"], "complete")
            self.assertEqual(cone["first_order"]["reqs"], ["REQ-01"])
            self.assertEqual(cone["first_order"]["drawings"], ["DRW-0001"])

        # 场景 B：修改新旧均无人认领的 REQ-99 → degraded_unknown
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p1 = _prd_doc(1, [{"req_id": "REQ-99", "statement": "无人认领旧文", "origin": "user", "acceptance": ["AC-99"]}],
                          [{"ac_id": "AC-99", "criterion": "c", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}}])
            h1 = _register_prd(root, p1)
            a1 = support.arch_block(revision=4, prd={"id": "PRD-0001", "rev": 1, "hash": h1},
                                    components=[{"id": "core", "req_refs": [], "rejects": ["r"]}],
                                    modules=[{"id": "alpha", "component": "core", "layer": "domain", "status": "existing"}])
            support.append_arch(root, a1)
            p2 = _prd_doc(2, [{"req_id": "REQ-99", "statement": "无人认领新文", "origin": "user", "acceptance": ["AC-99"]}],
                          [{"ac_id": "AC-99", "criterion": "c", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}}])
            h2 = _register_prd(root, p2)
            a2 = dict(a1, revision=5, prd={"id": "PRD-0001", "rev": 2, "hash": h2})
            support.append_arch(root, a2)
            bp = {"prd_id": "PRD-0001", "prd_rev": 1, "arch_id": "ARCH-0001", "arch_rev": 4}
            hp = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 5}
            cone = impact_cone.compute(impact_cone_inputs.load_cone_inputs(root, base_pair=bp, head_pair=hp))
            self.assertEqual(cone["status"], "degraded_unknown")
            self.assertEqual(cone["first_order"]["reqs"], ["REQ-99"])

    def test_c5(self) -> None:
        """篡改 sha256、漏答二阶、证据路径缺失、缺记录 → 精确码且退 2（含四点位）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seeded = _seed_cone_root(root)
            events = support.events(root)
            pair_str = "PRD-0001.rev2__ARCH-0001.rev5"

            # 0) 缺记录：check --pair 退 2（E_IMPACT_MISSING），四点位报 E_IMPACT_HOLD
            code_miss, out_miss, _ = _run_cli(["check", "--pair", pair_str, "--root", str(root)])
            self.assertEqual(code_miss, 2, out_miss)
            self.assertIn("E_IMPACT_MISSING", out_miss)
            for pt in arch_impact.POINTS:
                self.assertIn("E_IMPACT_HOLD", support.codes(arch_impact.check_hold(
                    root, pt, events=events, prd_rev=2, arch_rev=5, milestone="M7B",
                    drawing_id="DRW-0001", modules=["alpha"], task="DRW-0001/T01", now=support.FIXED_AT,
                )))

            # 1) 篡改 cone.sha256 → E_IMPACT_CONE_MISMATCH，退 2 + 四点位透传
            rec_file = root / "arch" / "impacts" / f"{pair_str}.json"
            bad_sha = json.loads(json.dumps(seeded["record"]))
            bad_sha["cone"]["sha256"] = "0" * 64
            impact_cone._write_record_unchecked(root, bad_sha)
            c1, o1, _ = _run_cli(["check", "--pair", pair_str, "--root", str(root)])
            self.assertEqual(c1, 2, o1)
            self.assertIn("E_IMPACT_CONE_MISMATCH", o1)
            for pt in arch_impact.POINTS:
                self.assertIn("E_IMPACT_CONE_MISMATCH", support.codes(arch_impact.check_hold(
                    root, pt, events=events, prd_rev=2, arch_rev=5, milestone="M7B",
                    drawing_id="DRW-0001", modules=["alpha"], task="DRW-0001/T01", now=support.FIXED_AT,
                )))

            # 2) 漏答二阶某一项 → E_IMPACT_CONE_UNANSWERED，退 2 + 四点位透传
            rec_file.unlink()
            bad_ans = json.loads(json.dumps(seeded["record"]))
            bad_ans["three_defenses"]["contract_break"].pop()
            impact_cone._write_record_unchecked(root, bad_ans)
            c2, o2, _ = _run_cli(["check", "--pair", pair_str, "--root", str(root)])
            self.assertEqual(c2, 2, o2)
            self.assertIn("E_IMPACT_CONE_UNANSWERED", o2)
            for pt in arch_impact.POINTS:
                self.assertIn("E_IMPACT_CONE_UNANSWERED", support.codes(arch_impact.check_hold(
                    root, pt, events=events, prd_rev=2, arch_rev=5, milestone="M7B",
                    drawing_id="DRW-0001", modules=["alpha"], task="DRW-0001/T01", now=support.FIXED_AT,
                )))

            # 3) 证据路径不存在 → E_IMPACT_CONE_UNANSWERED，退 2
            rec_file.unlink()
            bad_ev = json.loads(json.dumps(seeded["record"]))
            bad_ev["three_defenses"]["contract_break"][0]["evidence"] = "docs/does-not-exist.md"
            impact_cone._write_record_unchecked(root, bad_ev)
            c3, o3, _ = _run_cli(["check", "--pair", pair_str, "--root", str(root)])
            self.assertEqual(c3, 2, o3)
            self.assertIn("E_IMPACT_CONE_UNANSWERED", o3)

            # 4) 通过 CLI impact_cone record --write 写合法 @2 记录后，check 退 0
            rec_file.unlink()
            td_path = root / "defenses.json"
            td_path.write_text(json.dumps(seeded["record"]["three_defenses"], ensure_ascii=False), encoding="utf-8")
            c4, o4, e4 = _run_cli([
                "record", "--root", str(root), "--prd-rev", "2", "--arch-rev", "5",
                "--base-prd-rev", "1", "--base-arch-rev", "4", "--level", "minor",
                "--summary", "cli v2", "--rationale", "cli 记录", "--decided-by", "operator",
                "--at", support.FIXED_AT, "--defenses", str(td_path), "--write",
            ])
            self.assertEqual(c4, 0, o4 + e4)
            c5, o5, _ = _run_cli(["check", "--pair", pair_str, "--root", str(root)])
            self.assertEqual(c5, 0, o5)

    def test_p0_four_points_old_cli_and_grants(self) -> None:
        """P0 回归：四点位走旧 CLI 缺 @2（含有效 grant/@1）全 E_IMPACT_HOLD；有 @2 且 complete 局部放行；grant 只放行 scope；impact record --write 拒写适用新对 @1。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p19 = _prd_doc(
                19,
                [
                    {"req_id": "REQ-01", "statement": "旧条款一", "origin": "user", "acceptance": ["AC-01"]},
                    {"req_id": "REQ-02", "statement": "旧条款二", "origin": "user", "acceptance": ["AC-02"]},
                ],
                [
                    {"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
                    {"ac_id": "AC-02", "criterion": "验二", "verify": {"kind": "command", "cmd": "y", "expect_exit": 0}},
                ],
            )
            h19 = _register_prd(root, p19)
            a4 = support.arch_block(
                revision=4,
                prd={"id": "PRD-0001", "rev": 19, "hash": h19},
                components=[
                    {"id": "core", "req_refs": ["REQ-01"], "rejects": ["r1"]},
                    {"id": "review", "req_refs": ["REQ-02"], "rejects": ["r2"]},
                ],
                modules=[
                    {"id": "alpha", "component": "core", "layer": "domain", "status": "existing"},
                    {"id": "beta", "component": "review", "layer": "service", "status": "existing"},
                ],
            )
            support.append_arch(root, a4)
            support.write_impact(root, level="none", prd_rev=19, arch_rev=4, bootstrap=True)
            d1 = _make_drawing(
                "DRW-0001", 1, h19, req_refs=["REQ-01"], ac_refs=["AC-01"], modules=["alpha"],
                tasks=[{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}],
            )
            d2 = _make_drawing(
                "DRW-0002", 1, h19, req_refs=["REQ-02"], ac_refs=["AC-02"], modules=["beta"],
                tasks=[{"task_id": "T02", "kind": "build", "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]}}],
            )
            _register_drawing(root, d1)
            _register_drawing(root, d2)

            p20 = _prd_doc(
                20,
                [
                    {"req_id": "REQ-01", "statement": "修订后的条款一", "origin": "user", "acceptance": ["AC-01"]},
                    {"req_id": "REQ-02", "statement": "旧条款二", "origin": "user", "acceptance": ["AC-02"]},
                ],
                [
                    {"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
                    {"ac_id": "AC-02", "criterion": "验二", "verify": {"kind": "command", "cmd": "y", "expect_exit": 0}},
                ],
            )
            h20 = _register_prd(root, p20)
            a5 = dict(a4, revision=5, prd={"id": "PRD-0001", "rev": 20, "hash": h20})
            inst5 = support.append_arch(root, a5)

            # 准备四个旧 CLI 的输入：plan 草案、新图草案、派工 spec、有效 grant
            plan_blk = {
                "schema": "codist/milestones@2",
                "prd": {"id": "PRD-0001", "rev": 20, "hash": h20},
                "arch": {"id": "ARCH-0001", "rev": 5, "hash": inst5["digest"]},
                "milestones": [
                    {"id": "M1", "title": "一", "after": [], "from_state": "起点",
                     "to_state": "完成", "req_refs": ["REQ-01"]},
                    {"id": "M2", "title": "二", "after": ["M1"], "from_state": "起点",
                     "to_state": "完成", "req_refs": ["REQ-02"]},
                ],
                "scale_hint": {"mode": "target_count", "target": 2,
                               "derived_count": 2, "rationale": "夹具"},
            }
            support.write_plan_draft(root, plan_blk)
            support.write_plan_placeholder(root, plan_blk)
            (root / "prompt.md").write_text("prompt\n", encoding="utf-8")
            (root / "worker").mkdir(exist_ok=True)
            (root / "worker" / "code.json").write_text(
                '{"channels": [{"vendor": "offline", "model": "fake", "effort": "high", "channel": "local"}]}\n',
                encoding="utf-8",
            )

            def _mk_drw_candidate(did: str, rev: int, mod: str, req: str, ac: str) -> Path:
                blk = drawing_support.minimal_drawing(p20, schema="codist/drawing@7")
                blk.update({
                    "drawing_id": did, "revision": rev, "milestone": "M1",
                    "prd": {"id": "PRD-0001", "rev": 20, "hash": h20},
                    "scope": {"req_refs": [req], "ac_refs": [ac]},
                })
                blk["architecture"]["arch"] = {
                    "arch_id": "ARCH-0001", "revision": 5, "hash": inst5["digest"],
                }
                blk["architecture"]["modules"] = [
                    {"id": mod, "layer": "domain", "path_prefix": f"src/codist/{mod}.py",
                     "responsibility": "候选模块", "change_reason": "P0 fixture"},
                ]
                blk["architecture"]["wiring"][0]["to"] = f"{mod}#run"
                task = drawing_support.minimal_task(authority=(f"{mod}#run",), req_refs=(req,), ac_refs=(ac,))
                task["prerequisite"] = ["prd_registered(PRD-0001,20)"]
                task["traces"] = {"prd": dict(blk["prd"]), "req_refs": [req], "ac_refs": [ac]}
                blk["tasks"] = [task]
                blk = drawing_support.upgrade_to_v7(blk)
                p = root / f"cand-{did}.md"
                p.write_text(f"# {did}\n\n```codist-drawing\n{json.dumps(blk, ensure_ascii=False, indent=2)}\n```\n", encoding="utf-8")
                return p

            cand_d1 = _mk_drw_candidate("DRW-0001", 2, "alpha", "REQ-01", "AC-01")
            cand_d2 = _mk_drw_candidate("DRW-0002", 2, "beta", "REQ-02", "AC-02")

            def _spec(target: str) -> dispatch.DispatchSpec:
                return dispatch.parse_spec({
                    "schema": dispatch.SCHEMA, "dispatch_id": "D-P0-0001", "kind": "worker",
                    "target": target, "runner": {"channel": "local", "vendor": "offline", "model": "fake"},
                    "timeout_s": 30, "prompt": {"path": "prompt.md"},
                    "command": ["{python}", "-c", "print('ok')"],
                    "worker_type": "code", "artifact_kind": "code", "stage": "build",
                }, root)

            # 1) 旧 CLI codist.impact record --write 禁止给适用新对写 @1
            out_buf = io.StringIO()
            with self.assertRaises(ValueError), contextlib.redirect_stdout(out_buf):
                impact.main([
                    "record", "--root", str(root), "--prd-rev", "20", "--arch-rev", "5",
                    "--level", "minor", "--milestones", "M1", "--modules", "alpha", "--drawings", "DRW-0001",
                    "--summary", "try v1", "--rationale", "try v1", "--decided-by", "operator",
                    "--at", support.FIXED_AT, "--write",
                ])
            v2_target = root / "arch" / "impacts" / "PRD-0001.rev20__ARCH-0001.rev5.json"
            self.assertFalse(v2_target.exists(), "适用新对不得通过 codist.impact record --write 落盘 @1")
            # prd/arch register 仍不在四点位闭集
            self.assertNotIn("prd_register", arch_impact.POINTS)
            self.assertNotIn("arch_register", arch_impact.POINTS)

            # 2) 即使存在覆盖全部对象的有效 grant，缺 @2 时四点位经旧 CLI 全部 E_IMPACT_HOLD
            grant_path = support.write_grant(
                root, task="DRW-0001/T01", drawings=["DRW-0001", "DRW-0002"], milestones=["M1", "M2"],
            )
            events = support.events(root)
            for label, put_v1 in (("缺记录", False), ("强塞@1(level=none)", True)):
                if put_v1:
                    raw_v1 = arch_impact.make_record(
                        value=arch_impact.pair("PRD-0001", 20, "ARCH-0001", 5), level="none",
                        affected={"components": [], "modules": [], "milestones": [], "drawings": []},
                        diff=arch_impact.diff_blocks(a4, a5, drawings=arch_impact.drawings_index(root)),
                        summary="rogue v1", rationale="rogue v1", decided_by="operator", at=support.FIXED_AT,
                    )
                    v2_target.write_text(json.dumps(raw_v1, ensure_ascii=False, indent=2), encoding="utf-8")
                with self.subTest(case=label):
                    # 四点位 check_hold 全部 E_IMPACT_HOLD
                    for pt in arch_impact.POINTS:
                        self.assertIn("E_IMPACT_HOLD", support.codes(arch_impact.check_hold(
                            root, pt, events=events, prd_rev=20, arch_rev=5, milestone="M1", milestones=["M1", "M2"],
                            drawing_id="DRW-0001", modules=["alpha"], task="DRW-0001/T01", now=support.FIXED_AT,
                        )))
                    # 旧 CLI ① milestones confirm
                    ms_out, ms_err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(ms_out), contextlib.redirect_stderr(ms_err):
                        ms_code = milestones.main(["confirm", "--root", str(root), "--now", support.FIXED_AT])
                    self.assertEqual(ms_code, 2, ms_out.getvalue() + ms_err.getvalue())
                    self.assertIn("codist/impact@2", ms_out.getvalue() + ms_err.getvalue())
                    # 旧 CLI ② drawing check（drawing_register）
                    drw_out, drw_err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(drw_out), contextlib.redirect_stderr(drw_err):
                        drw_code = drawing.main(["check", str(cand_d1), "--root", str(root), "--now", support.FIXED_AT])
                    self.assertEqual(drw_code, 2, drw_out.getvalue() + drw_err.getvalue())
                    self.assertIn("E_IMPACT_HOLD", drw_out.getvalue() + drw_err.getvalue())
                    # 旧 CLI ③ dispatch（dispatch_request）
                    with self.assertRaises(dispatch.DispatchError) as disp_exc:
                        dispatch.impact_gate(root, _spec("DRW-0001/T01"), now=support.FIXED_AT)
                    self.assertIn("E_IMPACT_HOLD", disp_exc.exception.detail)
                    # 旧 CLI ④ closure confirm（milestone_close）
                    cl_out, cl_err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(cl_out), contextlib.redirect_stderr(cl_err):
                        cl_code = closure.main(["confirm", "--milestone", "M1", "--root", str(root), "--now", support.FIXED_AT])
                    self.assertEqual(cl_code, 2, cl_out.getvalue() + cl_err.getvalue())
                    self.assertIn("E_IMPACT_HOLD", cl_err.getvalue())

            # 3) 落合法 @2（complete + minor）并移除 grant：未受影响对象局部放行，受影响对象仍挡
            v2_target.unlink()
            grant_path.unlink()
            bp = {"prd_id": "PRD-0001", "prd_rev": 19, "arch_id": "ARCH-0001", "arch_rev": 4}
            hp = {"prd_id": "PRD-0001", "prd_rev": 20, "arch_id": "ARCH-0001", "arch_rev": 5}
            bundle = impact_cone_inputs.load_cone_inputs(root, base_pair=bp, head_pair=hp)
            cone = impact_cone.compute(bundle)
            self.assertEqual(cone["status"], "complete")
            td = _build_defenses(root, cone)
            diff = arch_impact.diff_blocks(a4, a5, drawings=arch_impact.drawings_index(root))
            v2_rec: dict[str, Any] = {
                "schema": impact_cone.SCHEMA_V2, "pair": hp, "level": "minor",
                "affected": {
                    "components": sorted(cone["first_order"]["components"]),
                    "modules": sorted(cone["first_order"]["modules"]),
                    "milestones": ["M1"],
                    "drawings": sorted(cone["first_order"]["drawings"]),
                },
                "evidence": {"diff_sha256": arch_impact.diff_digest(diff), "summary": "v2", "diff": diff, "verified_content": True},
                "rationale": "修订 REQ-01", "decided_by": "operator", "at": support.FIXED_AT, "revision": 1,
                "cone": cone, "three_defenses": td, "source_callers_hint": [],
            }
            impact_cone.write_record(root, v2_rec)
            # milestone_confirm 放行（exit 0）
            ms_out2 = io.StringIO()
            with contextlib.redirect_stdout(ms_out2):
                self.assertEqual(milestones.main(["confirm", "--root", str(root), "--now", support.FIXED_AT]), 0, ms_out2.getvalue())
            # 未受影响图纸 DRW-0002 / 派工 DRW-0002/T02 / 里程碑 M2 局部放行
            drw2_out, drw2_err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(drw2_out), contextlib.redirect_stderr(drw2_err):
                drawing.main(["check", str(cand_d2), "--root", str(root), "--now", support.FIXED_AT])
            self.assertNotIn("E_IMPACT_HOLD", drw2_out.getvalue() + drw2_err.getvalue())
            dispatch.impact_gate(root, _spec("DRW-0002/T02"), now=support.FIXED_AT)
            self.assertEqual(closure._impact_hold_findings(root, "M2", now=support.FIXED_AT), [])
            # 钉头候选仅由独立 scope 判据拦截；派工 DRW-0001/T01 与里程碑 M1 仍受 hold。
            drw1_out, drw1_err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(drw1_out), contextlib.redirect_stderr(drw1_err):
                self.assertEqual(drawing.main(["check", str(cand_d1), "--root", str(root), "--now", support.FIXED_AT]), 2)
            drw1_findings = drw1_out.getvalue() + drw1_err.getvalue()
            self.assertIn("E_ALIGNMENT_REQUIRED /scope:", drw1_findings)
            self.assertNotIn("E_IMPACT_HOLD", drw1_findings)
            with self.assertRaises(dispatch.DispatchError) as d1_exc:
                dispatch.impact_gate(root, _spec("DRW-0001/T01"), now=support.FIXED_AT)
            self.assertIn("E_IMPACT_HOLD", d1_exc.exception.detail)
            cl1_err = io.StringIO()
            with contextlib.redirect_stderr(cl1_err):
                self.assertEqual(closure.main(["confirm", "--milestone", "M1", "--root", str(root), "--now", support.FIXED_AT]), 2)
            self.assertIn("E_IMPACT_HOLD", cl1_err.getvalue())

            # 4) 有合法 @2 后再加局部 grant（只授权 DRW-0001 / DRW-0001/T01）：
            #    grant 解除其 scope 内的 E_IMPACT_HOLD，但 T4 对齐流下待对齐普通 build 任务仍报 E_ALIGNMENT_REQUIRED；
            #    未授权的 DRW-0001/T02 与 M1 仍报 E_IMPACT_HOLD。
            support.write_grant(root, task="DRW-0001/T01", drawings=["DRW-0001"], milestones=[])
            drw1_g_out, drw1_g_err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(drw1_g_out), contextlib.redirect_stderr(drw1_g_err):
                drawing.main(["check", str(cand_d1), "--root", str(root), "--now", support.FIXED_AT])
            self.assertNotIn("E_IMPACT_HOLD", drw1_g_out.getvalue() + drw1_g_err.getvalue())
            with self.assertRaises(dispatch.DispatchError) as d1_t1_exc:
                dispatch.impact_gate(root, _spec("DRW-0001/T01"), now=support.FIXED_AT)
            self.assertIn("E_ALIGNMENT_REQUIRED", d1_t1_exc.exception.detail)
            self.assertNotIn("E_IMPACT_HOLD", d1_t1_exc.exception.detail)
            with self.assertRaises(dispatch.DispatchError) as d1_t2_exc:
                dispatch.impact_gate(root, _spec("DRW-0001/T02"), now=support.FIXED_AT)
            self.assertIn("E_IMPACT_HOLD", d1_t2_exc.exception.detail)
            cl1_g_err = io.StringIO()
            with contextlib.redirect_stderr(cl1_g_err):
                self.assertEqual(closure.main(["confirm", "--milestone", "M1", "--root", str(root), "--now", support.FIXED_AT]), 2)
            self.assertIn("E_IMPACT_HOLD", cl1_g_err.getvalue())

    def test_p1_1_input_completeness_and_integrity(self) -> None:
        """P1-1 回归：显式绑定上一对+当前对+全部图纸与 ledger_seq；单版本不能同当基线/当前；删基线/删图后重算哈希不同且被拒。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seeded = _seed_cone_root(root)
            orig_cone = seeded["cone"]
            orig_sha = orig_cone["sha256"]
            pair_str = "PRD-0001.rev2__ARCH-0001.rev5"
            rec_file = root / "arch" / "impacts" / f"{pair_str}.json"
            events = support.events(root)

            # 1) 记录显式绑定 ledger_seq 与 base_pair，且 inputs 含上一对+当前对+两张图纸
            self.assertIn("ledger_seq", orig_cone)
            self.assertEqual(orig_cone.get("base_pair"), seeded["base_pair"])
            got_keys = {(r["kind"], r["id"], r["rev"]) for r in orig_cone["inputs"]}
            self.assertEqual(got_keys, {
                ("prd", "PRD-0001", 1), ("prd", "PRD-0001", 2),
                ("arch", "ARCH-0001", 4), ("arch", "ARCH-0001", 5),
                ("drawing", "DRW-0001", 1), ("drawing", "DRW-0002", 1),
            })

            # 2) compute 不得让单版本同时当基线/当前（只给当前对或 base_pair == head_pair → degraded_unknown）
            head_only_inputs = [r for r in orig_cone["inputs"] if not (r["kind"] in ("prd", "arch") and r["rev"] in (1, 4))]
            head_only_bundle = {
                "inputs": head_only_inputs,
                "base_pair": seeded["head_pair"],
                "head_pair": seeded["head_pair"],
                "prd": {("PRD-0001", 2): seeded["bundle"]["prd"][("PRD-0001", 2)]},
                "arch": {("ARCH-0001", 5): seeded["bundle"]["arch"][("ARCH-0001", 5)]},
                "drawings": seeded["bundle"]["drawings"],
                "missing": [],
            }
            self.assertEqual(impact_cone.compute(head_only_bundle)["status"], "degraded_unknown")
            no_bp_bundle = dict(head_only_bundle, base_pair=None)
            self.assertEqual(impact_cone.compute(no_bp_bundle)["status"], "degraded_unknown")

            # 3) 删基线（删掉 PRD rev1 / ARCH rev4）后重算哈希：哈希不同且 check 与四点位一律拒绝
            dropped_base_inputs = [r for r in orig_cone["inputs"] if not (r["kind"] in ("prd", "arch") and r["rev"] in (1, 4))]
            dropped_base_cone = {
                "inputs": dropped_base_inputs,
                "status": "complete",
                "first_order": {"reqs": [], "acs": [], "components": [], "drawings": [], "tasks": [], "modules": []},
                "second_order": {"drawings": [], "tasks": [], "modules": [], "adrs": []},
                "ledger_seq": orig_cone["ledger_seq"],
            }
            dropped_base_cone["sha256"] = impact_cone.cone_digest(dropped_base_cone)
            self.assertNotEqual(dropped_base_cone["sha256"], orig_sha)
            rec_drop_base = json.loads(json.dumps(seeded["record"]))
            rec_drop_base["cone"] = dropped_base_cone
            impact_cone._write_record_unchecked(root, rec_drop_base)
            c_base, o_base, _ = _run_cli(["check", "--pair", pair_str, "--root", str(root)])
            self.assertEqual(c_base, 2, o_base)
            self.assertIn("E_IMPACT_CONE_MISMATCH", o_base)
            for pt in arch_impact.POINTS:
                self.assertIn("E_IMPACT_CONE_MISMATCH", support.codes(arch_impact.check_hold(
                    root, pt, events=events, prd_rev=2, arch_rev=5, milestone="M7B",
                    drawing_id="DRW-0001", modules=["alpha"], task="DRW-0001/T01", now=support.FIXED_AT,
                )))

            # 4) 删一张已注册图纸（DRW-0002）后重算整棵锥与 sha256 及答复：哈希不同且 check 与四点位一律拒绝
            rec_file.unlink()
            dropped_drw_inputs = [r for r in orig_cone["inputs"] if not (r["kind"] == "drawing" and r["id"] == "DRW-0002")]
            dropped_drw_bundle = impact_cone_inputs.load_pinned_inputs(
                root, dropped_drw_inputs, events=events, head_pair=seeded["head_pair"],
                base_pair=seeded["base_pair"], ledger_seq=orig_cone["ledger_seq"], pin_base_pair=True,
            )
            dropped_drw_cone = impact_cone.compute(dropped_drw_bundle)
            self.assertNotEqual(dropped_drw_cone["sha256"], orig_sha)
            rec_drop_drw = json.loads(json.dumps(seeded["record"]))
            rec_drop_drw["cone"] = dropped_drw_cone
            rec_drop_drw["three_defenses"] = _build_defenses(root, dropped_drw_cone)
            impact_cone._write_record_unchecked(root, rec_drop_drw)
            c_drw, o_drw, _ = _run_cli(["check", "--pair", pair_str, "--root", str(root)])
            self.assertEqual(c_drw, 2, o_drw)
            self.assertIn("E_IMPACT_CONE_MISMATCH", o_drw)
            for pt in arch_impact.POINTS:
                self.assertIn("E_IMPACT_CONE_MISMATCH", support.codes(arch_impact.check_hold(
                    root, pt, events=events, prd_rev=2, arch_rev=5, milestone="M7B",
                    drawing_id="DRW-0001", modules=["alpha"], task="DRW-0001/T01", now=support.FIXED_AT,
                )))

            # 5) 篡改 ledger_seq（早于 pair_seq）或 base_pair → E_IMPACT_CONE_MISMATCH
            rec_file.unlink()
            bad_seq = json.loads(json.dumps(seeded["record"]))
            bad_seq["cone"]["ledger_seq"] = 1
            bad_seq["cone"]["sha256"] = impact_cone.cone_digest(bad_seq["cone"])
            impact_cone._write_record_unchecked(root, bad_seq)
            c_seq, o_seq, _ = _run_cli(["check", "--pair", pair_str, "--root", str(root)])
            self.assertEqual(c_seq, 2, o_seq)
            self.assertIn("E_IMPACT_CONE_MISMATCH", o_seq)

    def test_p1_1_ledger_seq_required_no_fallback(self) -> None:
        """P1-1：新 @2 必填写入时刻 ledger_seq；省略不得回退到对注册时而漏掉中间注册的新图。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seeded = _seed_cone_root(root)
            pair_seq = seeded["cone"]["ledger_seq"]
            # 在当前对注册之后、写记录之前再注册一张新图 DRW-0003
            d3 = _make_drawing(
                "DRW-0003", 1, seeded["h2"], req_refs=["REQ-03"], ac_refs=["AC-03"], modules=["gamma"],
                tasks=[{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}}],
            )
            _register_drawing(root, d3)
            events = support.events(root)
            rec_seq = max(int(ev["seq"]) for ev in events)
            self.assertGreater(rec_seq, pair_seq)

            # 1) load_cone_inputs 必须写入记录时刻账本序号并包含 DRW-0003
            bundle = impact_cone_inputs.load_cone_inputs(root, base_pair=seeded["base_pair"], head_pair=seeded["head_pair"])
            cone = impact_cone.compute(bundle)
            self.assertEqual(cone.get("ledger_seq"), rec_seq)
            self.assertIn(("drawing", "DRW-0003", 1), {(r["kind"], r["id"], r["rev"]) for r in cone["inputs"]})

            # 2) expected_inputs_at 省略 ledger_seq 不得回退到 pair_seq
            exp_in, _bp, _anchor, errs = impact_cone_inputs.expected_inputs_at(events, seeded["head_pair"], ledger_seq=None)
            self.assertIsNone(exp_in)
            self.assertTrue(errs)

            # 3) 省略 cone.ledger_seq（试图回退到 pair_seq 漏掉 DRW-0003）必须被 shape/verify/CLI 拒绝
            no_seq_rec = json.loads(json.dumps(seeded["record"]))
            no_seq_rec["cone"].pop("ledger_seq")
            no_seq_rec["cone"]["sha256"] = impact_cone.cone_digest(no_seq_rec["cone"])
            self.assertIn("E_IMPACT_SHAPE", [f["code"] for f in impact_cone.validate_v2_fields(no_seq_rec)])
            self.assertIn("E_IMPACT_SHAPE", [f["code"] for f in impact_cone.verify_record(root, no_seq_rec, events=events)])
            with patch.object(impact_cone_inputs, "write_json_atomic") as atomic_write:
                with self.assertRaisesRegex(ValueError, r"^E_IMPACT_SHAPE:"):
                    impact_cone.write_record(root, no_seq_rec)
                atomic_write.assert_not_called()
            impact_cone._write_record_unchecked(root, no_seq_rec)
            code, out, _ = _run_cli(["check", "--pair", "PRD-0001.rev2__ARCH-0001.rev5", "--root", str(root)])
            self.assertEqual(code, 2, out)
            self.assertIn("E_IMPACT_SHAPE", out)

    def test_p1_2_drawing_snapshot_without_scope_degrades(self) -> None:
        """P1-2：旧正文不可用时，不带 scope 的注册 JSON 不得当成完整输入，必须判 degraded_unknown。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p1 = _prd_doc(
                1,
                [{"req_id": "REQ-01", "statement": "旧条款一", "origin": "user", "acceptance": ["AC-01"]}],
                [{"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}}],
            )
            h1 = _register_prd(root, p1)
            a1 = support.arch_block(
                revision=4, prd={"id": "PRD-0001", "rev": 1, "hash": h1},
                components=[{"id": "core", "req_refs": [], "rejects": ["r1"]}],
                modules=[{"id": "alpha", "component": "core", "layer": "domain", "status": "existing"}],
            )
            support.append_arch(root, a1)
            # REQ-01 / AC-01 仅写在旧图 scope 里，任务 traces 里没有
            d1_v1 = _make_drawing(
                "DRW-0001", 1, h1, req_refs=["REQ-01"], ac_refs=["AC-01"], modules=["alpha"],
                tasks=[{"task_id": "T01", "kind": "build", "traces": {"req_refs": [], "ac_refs": []}}],
            )
            _register_drawing(root, d1_v1, archive=False)
            p2 = _prd_doc(
                2,
                [{"req_id": "REQ-01", "statement": "修订条款一", "origin": "user", "acceptance": ["AC-01"]}],
                [{"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}}],
            )
            h2 = _register_prd(root, p2)
            a2 = dict(a1, revision=5, prd={"id": "PRD-0001", "rev": 2, "hash": h2})
            support.append_arch(root, a2)
            # 升版覆盖 drawings/DRW-0001.md 且无 archive 快照：rev1 只剩不含 scope 的 DRW-0001.rev1.json
            d1_v2 = _make_drawing(
                "DRW-0001", 2, h2, req_refs=[], ac_refs=[], modules=["alpha"],
                tasks=[{"task_id": "T01", "kind": "build", "traces": {"req_refs": [], "ac_refs": []}}],
            )
            _register_drawing(root, d1_v2, archive=False)
            bp = {"prd_id": "PRD-0001", "prd_rev": 1, "arch_id": "ARCH-0001", "arch_rev": 4}
            hp = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 5}

            bundle = impact_cone_inputs.load_cone_inputs(root, base_pair=bp, head_pair=hp)
            self.assertIn("drawing:DRW-0001.rev1", bundle["missing"])
            self.assertEqual(impact_cone.compute(bundle)["status"], "degraded_unknown")

            # 即使直接把不含 scope 的 JSON 塞进 compute，也不得判 complete
            raw_json = json.loads((root / "drawings" / "DRW-0001.rev1.json").read_text(encoding="utf-8"))
            self.assertNotIn("scope", raw_json)
            direct_bundle = dict(bundle, missing=[], drawings={("DRW-0001", 1): raw_json, ("DRW-0001", 2): d1_v2})
            self.assertEqual(impact_cone.compute(direct_bundle)["status"], "degraded_unknown")

            # 补齐按版本+哈希匹配且带 scope 的 archive 快照后，恢复为 complete 并捕获旧 scope 认领
            arch_md = root / "drawings" / "archive" / "DRW-0001.rev1.md"
            arch_md.parent.mkdir(parents=True, exist_ok=True)
            arch_md.write_text(
                "# DRW-0001\n\n```codist-drawing\n" + json.dumps(d1_v1, ensure_ascii=False, indent=2) + "\n```\n",
                encoding="utf-8", newline="\n",
            )
            bundle_ok = impact_cone_inputs.load_cone_inputs(root, base_pair=bp, head_pair=hp)
            self.assertEqual(bundle_ok["missing"], [])
            cone_ok = impact_cone.compute(bundle_ok)
            self.assertEqual(cone_ok["status"], "complete")
            self.assertEqual(cone_ok["first_order"]["drawings"], ["DRW-0001"])

    def test_p1_3_same_component_module_consumers_in_closure(self) -> None:
        """P1-3：同组件模块放进同一轮迭代，plan#main -> DRW-0001/T06 及其下游消费者均进入二阶闭包。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p1 = _prd_doc(
                1,
                [{"req_id": "REQ-01", "statement": "旧条款", "origin": "user", "acceptance": ["AC-01"]}],
                [{"ac_id": "AC-01", "criterion": "c1", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}}],
            )
            h1 = _register_prd(root, p1)
            a1 = support.arch_block(
                revision=4, prd={"id": "PRD-0001", "rev": 1, "hash": h1},
                components=[
                    {"id": "plan", "req_refs": ["REQ-01"], "rejects": ["r1"]},
                    {"id": "cli-gates", "req_refs": [], "rejects": ["r2"]},
                ],
                modules=[
                    {"id": "prd_revision", "component": "plan", "layer": "service", "status": "existing"},
                    {"id": "plan", "component": "plan", "layer": "cli", "status": "existing"},
                    {"id": "drawing", "component": "cli-gates", "layer": "cli", "status": "existing"},
                    {"id": "downstream", "component": "cli-gates", "layer": "cli", "status": "existing"},
                ],
            )
            support.append_arch(root, a1)
            d1 = _make_drawing(
                "DRW-0001", 1, h1, req_refs=[], ac_refs=[], modules=["plan", "drawing"],
                tasks=[
                    {
                        "task_id": "T04", "kind": "build", "traces": {"req_refs": [], "ac_refs": []},
                        "deliverables": [{"id": "D-01", "name": "src/codist/plan.py", "produces": [{"kind": "symbol", "ref": "plan#main"}]}],
                    },
                    {
                        "task_id": "T06", "kind": "build", "traces": {"req_refs": [], "ac_refs": []},
                        "deliverables": [{
                            "id": "D-02", "name": "src/codist/drawing.py",
                            "consumes": [{"kind": "symbol", "ref": "plan#main"}],
                            "produces": [{"kind": "symbol", "ref": "drawing#main"}],
                        }],
                    },
                ],
            )
            _register_drawing(root, d1)
            d2 = _make_drawing(
                "DRW-0002", 1, h1, req_refs=[], ac_refs=[], modules=["downstream"],
                tasks=[{
                    "task_id": "T01", "kind": "build", "traces": {"req_refs": [], "ac_refs": []},
                    "consumes": [{"kind": "symbol", "ref": "drawing#main"}],
                    "deliverables": [{"id": "D-01", "name": "src/codist/downstream.py"}],
                }],
            )
            _register_drawing(root, d2)
            d3 = _make_drawing(
                "DRW-0018", 1, h1, req_refs=["REQ-01"], ac_refs=["AC-01"], modules=["prd_revision"],
                tasks=[{
                    "task_id": "T03", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
                    "deliverables": [{"id": "D-01", "name": "src/codist/prd_revision.py"}],
                }],
            )
            _register_drawing(root, d3)
            p2 = _prd_doc(
                2,
                [{"req_id": "REQ-01", "statement": "新条款", "origin": "user", "acceptance": ["AC-01"]}],
                [{"ac_id": "AC-01", "criterion": "c1", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}}],
            )
            h2 = _register_prd(root, p2)
            a2 = dict(a1, revision=5, prd={"id": "PRD-0001", "rev": 2, "hash": h2})
            support.append_arch(root, a2)
            bp = {"prd_id": "PRD-0001", "prd_rev": 1, "arch_id": "ARCH-0001", "arch_rev": 4}
            hp = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 5}
            cone = impact_cone.compute(impact_cone_inputs.load_cone_inputs(root, base_pair=bp, head_pair=hp))
            self.assertEqual(cone["status"], "complete")
            self.assertIn("plan", cone["second_order"]["modules"])
            self.assertIn("DRW-0001/T06", cone["second_order"]["tasks"])
            self.assertIn("DRW-0002/T01", cone["second_order"]["tasks"])
            self.assertIn("DRW-0001", cone["second_order"]["drawings"])
            self.assertIn("DRW-0002", cone["second_order"]["drawings"])

    def test_p1_5_record_milestones_and_verify_content(self) -> None:
        """P1-5：record --write 支持 --milestones；有 ARCH flags 缺里程碑拒写；落盘前执行消费端 verify_content。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seeded = _seed_cone_root(root)
            # 新增一版 ARCH rev6 并增加模块（产生 flags=["modules"]）
            p3 = _prd_doc(
                3,
                [
                    {"req_id": "REQ-01", "statement": "再修订条款一", "origin": "user", "acceptance": ["AC-01"]},
                    {"req_id": "REQ-02", "statement": "旧条款二", "origin": "user", "acceptance": ["AC-02"]},
                ],
                [
                    {"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
                    {"ac_id": "AC-02", "criterion": "验二", "verify": {"kind": "command", "cmd": "y", "expect_exit": 0}},
                ],
            )
            h3 = _register_prd(root, p3)
            a5, _ = parse_arch((root / "arch" / "ARCH-0001.rev5.md").read_text(encoding="utf-8"))
            assert a5 is not None
            a6 = json.loads(json.dumps(a5))
            a6["revision"] = 6
            a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": h3}
            a6["modules"].append({"id": "delta", "component": "core", "layer": "domain", "status": "existing"})
            support.append_arch(root, a6)

            bp = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 5}
            hp = {"prd_id": "PRD-0001", "prd_rev": 3, "arch_id": "ARCH-0001", "arch_rev": 6}
            cone = impact_cone.compute(impact_cone_inputs.load_cone_inputs(root, base_pair=bp, head_pair=hp))
            td_path = root / "defenses.json"
            td_path.write_text(json.dumps(_build_defenses(root, cone), ensure_ascii=False), encoding="utf-8")
            rec_path = root / "arch" / "impacts" / "PRD-0001.rev3__ARCH-0001.rev6.json"

            # 1) 有 flags=["modules"] 且未传 --milestones → 拒写（E_IMPACT_AFFECTED_NARROW）
            c_no_ms, _o1, e1 = _run_cli([
                "record", "--root", str(root), "--prd-rev", "3", "--arch-rev", "6",
                "--level", "minor", "--summary", "arch flags", "--rationale", "增模块",
                "--decided-by", "operator", "--at", support.FIXED_AT, "--defenses", str(td_path), "--write",
            ])
            self.assertEqual(c_no_ms, 2, e1)
            self.assertIn("E_IMPACT_AFFECTED_NARROW", e1)
            self.assertFalse(rec_path.exists())

            # 2) 篡改 ARCH rev5 机器块内容（破坏 verify_content）→ 即使填了 --milestones 也在写前被消费端 verify_content 拒绝
            rev5_snap = root / "arch" / "ARCH-0001.rev5.md"
            orig_rev5 = rev5_snap.read_text(encoding="utf-8")
            rev5_snap.write_text(orig_rev5.replace('"alpha_peer"', '"alpha_tampered"'), encoding="utf-8")
            c_bad_ev, _o2, e2 = _run_cli([
                "record", "--root", str(root), "--prd-rev", "3", "--arch-rev", "6",
                "--level", "minor", "--milestones", "M7B,M3", "--summary", "arch flags", "--rationale", "增模块",
                "--decided-by", "operator", "--at", support.FIXED_AT, "--defenses", str(td_path), "--write",
            ])
            self.assertEqual(c_bad_ev, 2, e2)
            self.assertIn("E_IMPACT_EVIDENCE", e2)
            self.assertFalse(rec_path.exists())
            rev5_snap.write_text(orig_rev5, encoding="utf-8")

            # 2b) 仅 PRD 升版（base_arch_rev == head_arch_rev == 5）：verify_record 不读 rev4，篡改 rev4 机器块仍由 verify_content 拦截
            bp_p3 = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 5}
            hp_p3 = {"prd_id": "PRD-0001", "prd_rev": 3, "arch_id": "ARCH-0001", "arch_rev": 5}
            cone_p3 = impact_cone.compute(impact_cone_inputs.load_cone_inputs(root, base_pair=bp_p3, head_pair=hp_p3))
            td_p3 = root / "defenses-p3.json"
            td_p3.write_text(json.dumps(_build_defenses(root, cone_p3), ensure_ascii=False), encoding="utf-8")
            rev4_snap = root / "arch" / "ARCH-0001.rev4.md"
            orig_rev4 = rev4_snap.read_text(encoding="utf-8")
            rev4_snap.write_text(orig_rev4.replace('"alpha_peer"', '"alpha_tampered"'), encoding="utf-8")
            rec_p3_path = root / "arch" / "impacts" / "PRD-0001.rev3__ARCH-0001.rev5.json"
            c_bad_ev2, _o2b, e2b = _run_cli([
                "record", "--root", str(root), "--prd-rev", "3", "--arch-rev", "5",
                "--base-prd-rev", "2", "--base-arch-rev", "5",
                "--level", "minor", "--milestones", "M7B", "--summary", "prd only", "--rationale", "只改 PRD",
                "--decided-by", "operator", "--at", support.FIXED_AT, "--defenses", str(td_p3), "--write",
            ])
            self.assertEqual(c_bad_ev2, 2, e2b)
            self.assertIn("E_IMPACT_EVIDENCE", e2b)
            self.assertFalse(rec_p3_path.exists())
            rev4_snap.write_text(orig_rev4, encoding="utf-8")

            # 3) 恢复快照并显式传 --milestones M7B,M3 → 写盘成功，且消费端全校验通过
            c_ok, _o3, e3 = _run_cli([
                "record", "--root", str(root), "--prd-rev", "3", "--arch-rev", "6",
                "--level", "minor", "--milestones", "M7B,M3", "--summary", "arch flags", "--rationale", "增模块",
                "--decided-by", "operator", "--at", support.FIXED_AT, "--defenses", str(td_path), "--write",
            ])
            self.assertEqual(c_ok, 0, e3)
            written = json.loads(rec_path.read_text(encoding="utf-8"))
            self.assertEqual(written["affected"]["milestones"], ["M3", "M7B"])
            events = support.events(root)
            self.assertEqual(arch_impact.validate_record(written, value=hp, writable=True), [])
            self.assertEqual(arch_impact.validate_against_record(written), [])
            self.assertEqual(arch_impact.verify_content(root, written, events), [])
            c_chk, o_chk, _ = _run_cli(["check", "--pair", "PRD-0001.rev3__ARCH-0001.rev6", "--root", str(root)])
            self.assertEqual(c_chk, 0, o_chk)

    def test_p2_1_inplace_v1_upgrade_restricted_to_t0_pairs(self) -> None:
        """P2-1：非获准 T0 对的 @1/revision=1 禁止被 @2 原地覆盖；获准 T0 对允许。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seeded = _seed_cone_root(root)
            # 先写一条非 T0 对的 @1/revision=1
            v1_path = root / "arch" / "impacts" / "PRD-0001.rev2__ARCH-0001.rev5.json"
            v1_path.parent.mkdir(parents=True, exist_ok=True)
            v1_stub = {"schema": "codist/impact@1", "pair": seeded["head_pair"], "revision": 1}
            v1_bytes = json.dumps(v1_stub, ensure_ascii=False, indent=2) + "\n"
            v1_path.write_text(v1_bytes, encoding="utf-8")

            # 1) write_record 试图用 @2/revision=1 原地覆盖非 T0 对 → FileExistsError，原 @1 不变
            with self.assertRaises(FileExistsError):
                impact_cone.write_record(root, seeded["record"])
            self.assertEqual(v1_path.read_text(encoding="utf-8"), v1_bytes)

            # 2) CLI record --write 面对非 T0 对的 @1/revision=1 → 升版写 .r2.json，不动原 @1
            td_path = root / "defenses.json"
            td_path.write_text(json.dumps(seeded["record"]["three_defenses"], ensure_ascii=False), encoding="utf-8")
            c_r2, _o, err = _run_cli([
                "record", "--root", str(root), "--prd-rev", "2", "--arch-rev", "5",
                "--level", "minor", "--summary", "r2", "--rationale", "r2",
                "--decided-by", "operator", "--at", support.FIXED_AT, "--defenses", str(td_path), "--write",
            ])
            self.assertEqual(c_r2, 0, err)
            self.assertEqual(v1_path.read_text(encoding="utf-8"), v1_bytes)
            r2_path = root / "arch" / "impacts" / "PRD-0001.rev2__ARCH-0001.rev5.r2.json"
            self.assertTrue(r2_path.is_file())
            self.assertEqual(json.loads(r2_path.read_text(encoding="utf-8"))["revision"], 2)

            # 3) 获准的两个 T0 对（rev35/26 与 rev36/27）允许 @1/revision=1 原地升级为 @2/revision=1
            for prd_rev, arch_rev in ((35, 26), (36, 27)):
                t0_pair = {"prd_id": "PRD-0001", "prd_rev": prd_rev, "arch_id": "ARCH-0001", "arch_rev": arch_rev}
                t0_path = root / "arch" / "impacts" / f"PRD-0001.rev{prd_rev}__ARCH-0001.rev{arch_rev}.json"
                t0_path.write_text(json.dumps({"schema": "codist/impact@1", "pair": t0_pair, "revision": 1}), encoding="utf-8")
                t0_v2 = dict(seeded["record"], pair=t0_pair, revision=1)
                impact_cone._write_record_unchecked(root, t0_v2)
                self.assertEqual(json.loads(t0_path.read_text(encoding="utf-8"))["schema"], "codist/impact@2")

    def test_p1_revision_ledger_seq_monotonic_and_head_pin(self) -> None:
        """T3-FIX3 P1：新写绑定当前账本头；同 pair 新修订拒绝低于前一 @2 的 ledger_seq（含 r2@306 → r3@304）；历史记录仍按自身序号回放。"""
        # 1) 真实仓只读内存复算：PRD-0001.rev36__ARCH-0001.rev27 的 r2 钉在 306 含 DRW-0022.rev1；
        #    构造同 pair 的 r3 显式填 304（24 项，漏 DRW-0022.rev1）并补齐全部二阶答复 → 写前/直接校验均拒。
        real_r2 = json.loads((ROOT / "arch" / "impacts" / "PRD-0001.rev36__ARCH-0001.rev27.r2.json").read_text(encoding="utf-8"))
        self.assertEqual(real_r2["revision"], 2)
        self.assertEqual(real_r2["cone"]["ledger_seq"], 306)
        self.assertEqual(len(real_r2["cone"]["inputs"]), 25)
        self.assertIn(("drawing", "DRW-0022", 1), {(i["kind"], i["id"], i["rev"]) for i in real_r2["cone"]["inputs"]})
        real_events = list(Ledger(ROOT).verified_events())
        exp_304, bp_304, _a304, errs_304 = impact_cone_inputs.expected_inputs_at(real_events, real_r2["pair"], ledger_seq=304)
        self.assertEqual(errs_304, [])
        assert exp_304 is not None and bp_304 is not None
        self.assertEqual(len(exp_304), 24)
        self.assertNotIn(("drawing", "DRW-0022", 1), {(i["kind"], i["id"], i["rev"]) for i in exp_304})
        b_304 = impact_cone_inputs.load_pinned_inputs(
            ROOT, exp_304, events=real_events, head_pair=real_r2["pair"], base_pair=bp_304,
            ledger_seq=304, pin_base_pair=("base_pair" in real_r2["cone"]),
        )
        c_304 = impact_cone.compute(b_304)
        r3_304 = json.loads(json.dumps(real_r2))
        r3_304["revision"] = 3
        r3_304["cone"] = c_304
        ans_map = {(it["kind"], it["target"]): it for it in real_r2["three_defenses"]["contract_break"]}
        r3_304["three_defenses"]["contract_break"] = [
            ans_map.get((k, t), {"kind": k, "target": t, "verdict": "no_break", "rationale": "r3", "evidence": "arch/ARCH-0001.md"})
            for k, t in impact_cone.second_order_targets(c_304)
        ]
        # 写前校验与直接校验均必须拒绝 r2@306 -> r3@304
        f_pre = impact_cone.validate_v2_record_common(r3_304) + impact_cone.verify_record(ROOT, r3_304, events=real_events, require_head=True) + impact_cone.verify_content(ROOT, r3_304, events=real_events)
        self.assertIn("E_IMPACT_CONE_MISMATCH", [f["code"] for f in f_pre])
        f_direct = impact_cone.verify_record(ROOT, r3_304, events=real_events)
        self.assertIn("E_IMPACT_CONE_MISMATCH", [f["code"] for f in f_direct])
        with patch.object(impact_cone_inputs, "write_json_atomic") as atomic_write:
            with self.assertRaisesRegex(ValueError, r"^E_IMPACT_CONE_MISMATCH:"):
                impact_cone.write_record(ROOT, r3_304)
            atomic_write.assert_not_called()

        # 2) 隔离临时根端到端：r1@seq1 → 注册新图推进到 seq2 → 写 r2@seq2 → 再注册新图推进到 seq3；
        #    验证：新写必绑当前头、历史 r1/r2 按自身 seq 回放仍 0、回退 r3@seq1 被 check --pair / 全仓 / 四点位全部拒绝、同 seq r3@seq2 放行。
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seeded = _seed_cone_root(root)
            pair_str = "PRD-0001.rev2__ARCH-0001.rev5"
            seq1 = seeded["cone"]["ledger_seq"]
            d3 = _make_drawing(
                "DRW-0003", 1, seeded["h2"], req_refs=["REQ-03"], ac_refs=["AC-03"], modules=["gamma"],
                tasks=[{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}}],
            )
            _register_drawing(root, d3)
            ev2 = support.events(root)
            seq2 = max(int(e["seq"]) for e in ev2)
            self.assertGreater(seq2, seq1)

            # 2a) 无前修订时，新写校验(require_head=True)拒绝早于当前账本头 seq2 的 seq1
            f_stale_new = impact_cone.verify_record(root, seeded["record"], events=ev2, require_head=True)
            self.assertIn("E_IMPACT_CONE_MISMATCH", [f["code"] for f in f_stale_new])

            # 2b) 历史已落盘的 r1@seq1 按自身序号回放通过
            impact_cone._write_record_unchecked(root, seeded["record"])
            c_r1, o_r1, _ = _run_cli(["check", "--pair", pair_str, "--root", str(root)])
            self.assertEqual(c_r1, 0, o_r1)

            # 2c) 通过 CLI record --write 升版写 r2：自动绑定本次读取的账本头 seq2 并包含 DRW-0003
            b2 = impact_cone_inputs.load_cone_inputs(root, base_pair=seeded["base_pair"], head_pair=seeded["head_pair"], events=ev2)
            c2 = impact_cone.compute(b2)
            self.assertEqual(c2["ledger_seq"], seq2)
            td2_path = root / "td2.json"
            td2_path.write_text(json.dumps(_build_defenses(root, c2), ensure_ascii=False), encoding="utf-8")
            c_rec2, _o_rec2, e_rec2 = _run_cli([
                "record", "--root", str(root), "--prd-rev", "2", "--arch-rev", "5",
                "--level", "minor", "--milestones", "M7B", "--summary", "r2", "--rationale", "r2 at seq2",
                "--decided-by", "operator", "--at", support.FIXED_AT, "--defenses", str(td2_path), "--write",
            ])
            self.assertEqual(c_rec2, 0, e_rec2)
            r2_file = root / "arch" / "impacts" / f"{pair_str}.r2.json"
            r2_written = json.loads(r2_file.read_text(encoding="utf-8"))
            self.assertEqual(r2_written["revision"], 2)
            self.assertEqual(r2_written["cone"]["ledger_seq"], seq2)

            # 2d) 再注册新图推进到 seq3：历史 r1@seq1 与 r2@seq2 按各自序号回放仍全部通过
            d4 = _make_drawing(
                "DRW-0004", 1, seeded["h2"], req_refs=["REQ-03"], ac_refs=["AC-03"], modules=["delta"],
                tasks=[{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}}],
            )
            _register_drawing(root, d4)
            c_hist_pair, o_hist_pair, _ = _run_cli(["check", "--pair", pair_str, "--root", str(root)])
            self.assertEqual(c_hist_pair, 0, o_hist_pair)
            c_hist_all, o_hist_all, _ = _run_cli(["check", "--root", str(root)])
            self.assertEqual(c_hist_all, 0, o_hist_all)

            # 2e) 构造同 pair 的 r3 显式回退到 seq1（< r2 的 seq2，漏 DRW-0003）→ 写前/pair/全仓/四点位一律拒绝
            r3_back = json.loads(json.dumps(seeded["record"]))
            r3_back["revision"] = 3
            ev3 = support.events(root)
            self.assertIn("E_IMPACT_CONE_MISMATCH", [f["code"] for f in impact_cone.verify_record(root, r3_back, events=ev3)])
            r3_file = impact_cone._write_record_unchecked(root, r3_back)
            c_back_pair, o_back_pair, _ = _run_cli(["check", "--pair", pair_str, "--root", str(root)])
            self.assertEqual(c_back_pair, 2, o_back_pair)
            self.assertIn("E_IMPACT_CONE_MISMATCH", o_back_pair)
            c_back_all, o_back_all, _ = _run_cli(["check", "--root", str(root)])
            self.assertEqual(c_back_all, 2, o_back_all)
            self.assertIn("E_IMPACT_CONE_MISMATCH", o_back_all)
            for pt in arch_impact.POINTS:
                self.assertIn("E_IMPACT_CONE_MISMATCH", support.codes(arch_impact.check_hold(
                    root, pt, events=ev3, prd_rev=2, arch_rev=5, milestone="M7B",
                    drawing_id="DRW-0001", modules=["alpha"], task="DRW-0001/T01", now=support.FIXED_AT,
                )))

            # 2f) 替换为同序号 r3@seq2（不低于前一 @2）→ check --pair 回放通过
            r3_file.unlink()
            r3_same = json.loads(json.dumps(r2_written))
            r3_same["revision"] = 3
            r3_same["rationale"] = "r3 same seq"
            impact_cone._write_record_unchecked(root, r3_same)
            c_same, o_same, _ = _run_cli(["check", "--pair", pair_str, "--root", str(root)])
            self.assertEqual(c_same, 0, o_same)

    def test_r05c_drawing_json_scope_recovery_and_negatives(self) -> None:
        """R05-C：无顶层 scope 的 drawing-json@1 按 tasks[].traces 并集补出 scope；畸形或哈希不匹配 fail-closed 返回 None。"""
        dhash = "a" * 64
        base_doc: dict[str, Any] = {
            "schema": "codist/drawing-json@1",
            "drawing_id": "DRW-9100",
            "revision": 1,
            "drawing_hash": dhash,
            "tasks": [
                {"task_id": "T01", "traces": {"req_refs": ["REQ-02", "REQ-01"], "ac_refs": ["AC-02"]}},
                {"task_id": "T02", "traces": {"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-02"]}},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            art = root / "drawings" / "DRW-9100.rev1.json"
            art.parent.mkdir(parents=True, exist_ok=True)
            raw = json.dumps(base_doc, ensure_ascii=False, sort_keys=True).encode("utf-8")
            art.write_bytes(raw)
            jhash = sha256_hex(raw)

            blk, got_h = impact_cone_inputs._load_one(root, "drawing", "DRW-9100", 1, exp=dhash, jhash=jhash)
            self.assertIsNotNone(blk)
            assert blk is not None
            self.assertEqual(got_h, dhash)
            self.assertEqual(blk["drawing_hash"], dhash)
            self.assertEqual(blk["scope"], {"req_refs": ["REQ-01", "REQ-02", "REQ-03"], "ac_refs": ["AC-01", "AC-02"]})
            self.assertTrue(impact_cone_inputs.has_scope(blk))

            # 反例：drawing_hash / jhash 不匹配
            self.assertEqual(impact_cone_inputs._load_one(root, "drawing", "DRW-9100", 1, exp="b" * 64, jhash=jhash), (None, None))
            self.assertEqual(impact_cone_inputs._load_one(root, "drawing", "DRW-9100", 1, exp=dhash, jhash="c" * 64), (None, None))

            # 反例：tasks / traces 结构异常一律 fail-closed 返回 None（不拼部分 scope）
            bad_cases: list[tuple[str, dict[str, Any]]] = [
                ("task_missing_traces", {**base_doc, "tasks": [base_doc["tasks"][0], {"task_id": "T02"}]}),
                ("req_refs_is_str", {**base_doc, "tasks": [{"task_id": "T01", "traces": {"req_refs": "REQ-01", "ac_refs": ["AC-01"]}}]}),
                ("ac_refs_non_str", {**base_doc, "tasks": [{"task_id": "T01", "traces": {"req_refs": ["REQ-01"], "ac_refs": [123]}}]}),
                ("tasks_not_list", {**base_doc, "tasks": {"T01": {}}}),
                ("task_not_dict", {**base_doc, "tasks": ["T01"]}),
            ]
            for label, doc in bad_cases:
                with self.subTest(case=label):
                    raw_bad = json.dumps(doc, ensure_ascii=False, sort_keys=True).encode("utf-8")
                    art.write_bytes(raw_bad)
                    self.assertEqual(
                        impact_cone_inputs._load_one(root, "drawing", "DRW-9100", 1, exp=dhash, jhash=sha256_hex(raw_bad)),
                        (None, None),
                    )

    def test_r05c_amend_repair_with_json_only_and_impact_v2_e2e(self) -> None:
        """R05-C e2e：amend-cycle 副本仅留 DRW-9002.rev1.json（无 archive md）且挂 impact@2 时，amend --reason repair --of 1 退 0 并落 drawing.validated。"""
        from codist.drawing_parse import parse_document as parse_drawing
        from tests import change_support

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "amend-cycle"
            shutil.copytree(ROOT / "tests" / "fixtures" / "amend-cycle", root)
            for stale in (root / "drawings" / "archive" / "DRW-9002.rev1.md", root / "drawings" / "DRW-9002.rev1.md"):
                if stale.exists():
                    stale.unlink()
            rev1_json = json.loads((root / "drawings" / "DRW-9002.rev1.json").read_text(encoding="utf-8"))
            self.assertNotIn("scope", rev1_json)

            # 升级 ARCH-9001 到 rev2(@3) + PRD-0001 rev1->rev2（仅改 REQ-02，DRW-9002 未受影响）并落 impact@2 钉死 DRW-9002.rev1
            arch1_text = (root / "arch" / "ARCH-9001.md").read_text(encoding="utf-8")
            (root / "arch" / "ARCH-9001.rev1.md").write_text(arch1_text, encoding="utf-8", newline="\n")
            p1 = _prd_doc(
                1,
                [
                    {"req_id": "REQ-01", "statement": "旧条款一", "origin": "user", "acceptance": ["AC-01"]},
                    {"req_id": "REQ-02", "statement": "旧条款二", "origin": "user", "acceptance": ["AC-02"]},
                ],
                [
                    {"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
                    {"ac_id": "AC-02", "criterion": "验二", "verify": {"kind": "command", "cmd": "y", "expect_exit": 0}},
                ],
            )
            _register_prd(root, p1)
            p2 = _prd_doc(
                2,
                [
                    {"req_id": "REQ-01", "statement": "旧条款一", "origin": "user", "acceptance": ["AC-01"]},
                    {"req_id": "REQ-02", "statement": "修订条款二（不影响 DRW-9002）", "origin": "user", "acceptance": ["AC-02"]},
                ],
                [
                    {"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
                    {"ac_id": "AC-02", "criterion": "验二", "verify": {"kind": "command", "cmd": "y", "expect_exit": 0}},
                ],
            )
            h2 = _register_prd(root, p2)

            a1, fnd_a1 = parse_arch(arch1_text)
            self.assertEqual(fnd_a1, [])
            assert a1 is not None
            a2 = support.arch_block(
                arch_id="ARCH-9001", revision=2, prd={"id": "PRD-0001", "rev": 2, "hash": h2},
                components=[
                    {"id": "demo", "req_refs": ["REQ-01"], "rejects": ["r1"]},
                    {"id": "other", "req_refs": ["REQ-02"], "rejects": ["r2"]},
                ],
                modules=[{**m, "status": "existing"} for m in a1["modules"]] + [{"id": "other_mod", "component": "other", "layer": "domain", "status": "existing"}],
            )
            inst2 = support.append_arch(root, a2)

            bp = {"prd_id": "PRD-0001", "prd_rev": 1, "arch_id": "ARCH-9001", "arch_rev": 1}
            hp = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-9001", "arch_rev": 2}
            bundle = impact_cone_inputs.load_cone_inputs(root, base_pair=bp, head_pair=hp)
            self.assertEqual(bundle["missing"], [])
            cone = impact_cone.compute(bundle)
            self.assertEqual(cone["status"], "complete")
            self.assertIn(("drawing", "DRW-9002", 1), {(i["kind"], i["id"], i["rev"]) for i in cone["inputs"]})
            diff = arch_impact.diff_blocks(a1, a2, drawings=impact_cone.drawings_modules_index(bundle["drawings"]))
            v2_rec: dict[str, Any] = {
                "schema": impact_cone.SCHEMA_V2, "pair": hp, "level": "minor",
                "affected": {
                    "components": sorted(set(cone["first_order"]["components"]) | set(diff["components"]["added"])),
                    "modules": sorted(set(cone["first_order"]["modules"]) | set(diff["modules"]["added"])),
                    "milestones": ["M10"],
                    "drawings": sorted(cone["first_order"]["drawings"]),
                },
                "evidence": {"diff_sha256": arch_impact.diff_digest(diff), "summary": "r05c e2e", "diff": diff, "verified_content": True},
                "rationale": "修订 REQ-02（不影响 DRW-9002）", "decided_by": "operator", "at": support.FIXED_AT, "revision": 1,
                "cone": cone, "three_defenses": _build_defenses(root, cone), "source_callers_hint": [],
            }
            impact_cone.write_record(root, v2_rec)
            chk_code, chk_out, _ = _run_cli(["check", "--pair", "PRD-0001.rev2__ARCH-9001.rev2", "--root", str(root)])
            self.assertEqual(chk_code, 0, chk_out)

            # 候选 rev2 重钉 ARCH-9001 rev2 并补齐 dry-run 与 rev2 占位；rev1 仍只有 DRW-9002.rev1.json
            cand, cand_fnd = parse_drawing((root / "drawings" / "DRW-9002.md").read_text(encoding="utf-8"))
            self.assertEqual(cand_fnd, [])
            assert cand is not None
            cand["architecture"]["arch"] = {"arch_id": "ARCH-9001", "revision": 2, "hash": inst2["digest"]}
            cand = change_support.resign(cand)
            cand_path = change_support.write_candidate(root, cand)
            support.write_placeholder(root, kind="drawing", artifact_id="DRW-9002", revision=2, digest=drawing_hash(cand))

            out_buf, err_buf = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                rc = drawing.main([
                    "amend", str(cand_path),
                    "--reason", "repair", "--of", "1", "--root", str(root), "--now", support.FIXED_AT,
                ])
            self.assertEqual(rc, 0, out_buf.getvalue() + err_buf.getvalue())
            validated = [
                ev["payload"] for ev in Ledger(root).verified_events()
                if ev.get("type") == "drawing.validated" and ev["payload"].get("drawing_id") == "DRW-9002"
            ]
            self.assertEqual([p["revision"] for p in validated], [1, 2])
            self.assertEqual(validated[1].get("reason"), "repair")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
