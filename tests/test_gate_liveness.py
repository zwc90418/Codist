"""M7B T5（REQ-155 / AC-181 c5）：AST 全码扫描、三分类冻结与 F1–F9 零 override 可执行跃迁证明。

- AST 全码扫描为唯一权威（遍历 ``src/codist/*.py`` 全部独立码常量及消息开头 ``CODE:`` 前缀）；
- 断言 ``scanned == STATE_GATES | CORRUPT_ENV | EDIT_CANDIDATE`` 且两两不相交（纯集合运算，不写死数字）；
- F1–F9 全部在隔离 ``TemporaryDirectory`` 中执行真实 CLI 与真实门禁，绝不写真实账本：
  (a) 真实触发声明的每个 ``STATE_GATES`` 码，触发入口实时记录为 ``blocked_points``（不手填）；
  (b) 探针严格解析输出与退出码，解析失败或 ``E_INPUT`` 等错误出口一律抛 :class:`ProbeError`，不静默判空集；
  (c) 显式区分 ``state_change`` / ``remedy_cli`` / ``verify_cli``，逐码渲染并实跑表内全部命令（退出 0）；
  (d) 每步之后活跃状态码集合单调不增，序列结束为空；全程账本 ``operator.override`` 计数为 0；
- 覆盖断言：``STATE_GATES`` 中每个非 ``human_decision_only`` 的码至少被其声明的场景族真实触发、
  且其声明的全部 ``state_changes`` / ``remedy`` / ``verify`` 均被实际执行并核对通过。
"""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Callable
from unittest import mock

from codist import (
    activation,
    arch_clock,
    arch_impact,
    arch_layers,
    arch_review,
    arch_schema,
    code_registry,
    impact_cone,
    impact_cone_inputs,
    milestones,
    prd_registry,
    review_checks,
)
from codist.canonical import content_hash, prd_digest, prd_hash, sha256_hex
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger

from tests import change_support as c_support
from tests import design_chain_support as support
from tests import gate_remedies as gr
from tests import test_alignment_flow as align_fx
from tests.gate_remedies import (
    CORRUPT_ENV,
    EMITTED_CODES_FIXTURE,
    STATE_GATES,
    load_edit_candidate,
    scan_emitted_codes,
)
from tests.support import ROOT
from tests.test_arch_register import SAMPLE as ARCH_SAMPLE

FIXED_AT = "2026-11-22T12:00:00+08:00"
FIXED_DAY = date(2026, 11, 22)
CLOCK_SRC = ROOT / "src" / "codist" / "clock.py"
_CODE_TOKEN_RE = re.compile(r"\b(?:(?:E|W)_[A-Z0-9_]+|BLOCK_[A-Z0-9_]+)\b")


class ProbeError(AssertionError):
    """探针执行或输出解析失败（与“未触发任何状态码的空集”严格区分）。"""


@dataclass(frozen=True)
class TransitionStep:
    """跃迁证明单步：显式区分非 CLI 状态变更、变更 CLI、复验 CLI，并绑定归属码与声明序号。"""

    kind: str  # "state_change" | "remedy_cli" | "verify_cli"
    label: str
    action: list[str] | Callable[[], None]
    codes: tuple[str, ...]
    cmd_refs: tuple[tuple[str, str, int], ...] = ()  # (code, "remedy"|"verify", index)
    state_refs: tuple[tuple[str, str], ...] = ()  # (code, state_change_name)
    cwd: Path | None = None


def _cli_env() -> dict[str, str]:
    env = dict(os.environ)
    src = str((ROOT / "src").resolve())
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src}{os.pathsep}{prev}" if prev else src
    env["PYTHONUTF8"] = "1"
    return env


def _format_cmd(cmd: list[str], params: dict[str, str]) -> list[str]:
    return [tok.format(**params) if ("{" in tok and tok != "{python}") else tok for tok in cmd]


def _render_section(
    table: dict[str, dict[str, Any]],
    code: str,
    section: str,
    params: dict[str, str],
) -> list[list[str]]:
    """直接从分类表的 ``remedy`` 或 ``verify`` 段渲染真实 CLI argv 序列。"""
    return [_format_cmd(cmd, params) for cmd in table[code][section]]


def _render_remedy(table: dict[str, dict[str, Any]], code: str, params: dict[str, str]) -> list[list[str]]:
    return _render_section(table, code, "remedy", params)


def _render_verify(table: dict[str, dict[str, Any]], code: str, params: dict[str, str]) -> list[list[str]]:
    return _render_section(table, code, "verify", params)


def _run_cli(argv: list[str], *, cwd: Path | None = None) -> tuple[int, str, str]:
    """以真实子进程执行 ``{python} -m codist.<mod> ...`` CLI。"""
    resolved = [sys.executable if tok == "{python}" else tok for tok in argv]
    proc = subprocess.run(
        resolved,
        cwd=str(cwd or ROOT),
        env=_cli_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=45,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _parse_json_codes(raw: str, *, point: str = "cli") -> set[str]:
    """严格解析 JSON 门禁输出中的码集合；空输出、非 JSON 或非 list/dict 一律抛 :class:`ProbeError`。"""
    text = raw.strip()
    if not text:
        raise ProbeError(f"{point}: 探针 stdout 为空，不能当作活跃集为空")
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ProbeError(f"{point}: 探针 stdout 不是合法 JSON（{exc}）：{text[:200]!r}") from exc
    if not isinstance(data, (list, dict)):
        raise ProbeError(f"{point}: 探针 JSON 根类型非法：{type(data).__name__}")
    codes: set[str] = set()
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict) and isinstance(item.get("code"), str):
                codes.add(item["code"])
    else:
        for key in ("findings", "gaps", "problems"):
            rows = data.get(key)
            if isinstance(rows, list):
                for item in rows:
                    if isinstance(item, dict) and isinstance(item.get("code"), str):
                        codes.add(item["code"])
        if isinstance(data.get("code"), str):
            codes.add(data["code"])
    return codes


def _extract_codes_from_text(text: str) -> set[str]:
    return set(_CODE_TOKEN_RE.findall(text))


def _probe_cli_json_result(
    rc: int,
    stdout: str,
    stderr: str,
    *,
    point: str,
    allowed_exit_codes: tuple[int, ...] = (0, 2),
) -> set[str]:
    """对 JSON CLI 探针结果做严格判定：非预期退出码（如 3/E_INPUT）、空 stdout 或坏 JSON 立即失败。"""
    if rc not in allowed_exit_codes:
        raise ProbeError(
            f"{point}: 探针退出码 {rc} 不在允许集合 {allowed_exit_codes}；"
            f"stdout={stdout[:200]!r} stderr={stderr[:200]!r}"
        )
    codes = _parse_json_codes(stdout, point=point)
    if rc != 0 and not codes:
        raise ProbeError(
            f"{point}: 探针退出码 {rc} 但 JSON 中未解析到任何码；"
            f"stdout={stdout[:200]!r} stderr={stderr[:200]!r}"
        )
    return codes


def _probe_cli_json(
    argv: list[str],
    *,
    point: str,
    cwd: Path | None = None,
    allowed_exit_codes: tuple[int, ...] = (0, 2),
) -> set[str]:
    rc, so, se = _run_cli(argv, cwd=cwd)
    return _probe_cli_json_result(rc, so, se, point=point, allowed_exit_codes=allowed_exit_codes)


def _probe_cli_text_result(
    rc: int,
    stdout: str,
    stderr: str,
    *,
    point: str,
    allowed_exit_codes: tuple[int, ...] = (0, 2),
    exit_code_requires: dict[int, set[str]] | None = None,
) -> set[str]:
    """对文本 CLI 探针结果做严格判定：非预期退出码、非 0 无码或退出码与解析码不匹配一律抛 ProbeError。"""
    if rc not in allowed_exit_codes:
        raise ProbeError(
            f"{point}: 探针退出码 {rc} 不在允许集合 {allowed_exit_codes}；"
            f"stdout={stdout[:200]!r} stderr={stderr[:200]!r}"
        )
    if rc == 0:
        return set()
    codes = _extract_codes_from_text(stdout + "\n" + stderr)
    if not codes:
        raise ProbeError(
            f"{point}: 探针退出码 {rc} 但 stdout/stderr 未解析到任何码；"
            f"stdout={stdout[:200]!r} stderr={stderr[:200]!r}"
        )
    if exit_code_requires and rc in exit_code_requires:
        expected = exit_code_requires[rc]
        if not (codes & expected):
            raise ProbeError(
                f"{point}: 探针退出码 {rc} 解析到 {sorted(codes)}，未命中该退出码允许的预期码 {sorted(expected)}"
            )
    return codes


def _probe_cli_text(
    argv: list[str],
    *,
    point: str,
    cwd: Path | None = None,
    allowed_exit_codes: tuple[int, ...] = (0, 2),
    exit_code_requires: dict[int, set[str]] | None = None,
) -> set[str]:
    rc, so, se = _run_cli(argv, cwd=cwd)
    return _probe_cli_text_result(
        rc, so, se, point=point, allowed_exit_codes=allowed_exit_codes, exit_code_requires=exit_code_requires,
    )


def _override_count(root: Path) -> int:
    if not (root / "ledger").is_dir():
        return 0
    return sum(1 for ev in Ledger(root).verified_events() if ev.get("type") == "operator.override")


def _install_clock(root: Path) -> None:
    dst = root / "src" / "codist" / "clock.py"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(CLOCK_SRC, dst)


def _write_v4_arch_md(root: Path, block: dict[str, Any]) -> Path:
    path = root / "arch" / f"{block['arch_id']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "# ARCH\n\n```codist-arch\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def _build_minimal_v4_arch(
    root: Path,
    *,
    revision: int,
    prd_pin: dict[str, Any],
    components: list[dict[str, Any]],
    modules: list[dict[str, Any]],
    adrs: list[dict[str, Any]] | None = None,
    target_state: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    _install_clock(root)
    mod_ids = {m["id"] for m in modules}
    full_mods = list(modules)
    if "clock" not in mod_ids:
        full_mods.append({"id": "clock", "component": components[0]["id"], "layer": "domain", "status": "existing"})
    for m in full_mods:
        if m.get("status") == "existing" and m["id"] != "clock":
            p = root / "src" / "codist" / f"{m['id']}.py"
            if not p.exists():
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("def run():\n    return 1\n", encoding="utf-8", newline="\n")
    blk = copy.deepcopy(ARCH_SAMPLE)
    blk["revision"] = revision
    blk["prd"] = dict(prd_pin)
    blk["components"] = copy.deepcopy(components)
    blk["modules"] = full_mods
    if adrs is not None:
        blk["adrs"] = copy.deepcopy(adrs)
    if target_state is not None:
        blk["target_state"] = copy.deepcopy(target_state)
    else:
        blk["target_state"] = [
            {
                "id": "TS-01",
                "statement": "核心域收口",
                "modules": [full_mods[0]["id"]],
                "req_refs": [components[0]["req_refs"][0]],
            }
        ]
    ev_path = f"src/codist/{full_mods[0]['id']}.py"
    blk["current_state"] = [
        {
            "claim": f"{full_mods[0]['id']} 已落地",
            "evidence": [{"kind": "code", "path": ev_path, "line": 1}],
        }
    ]
    blk["confirmation"] = {"by": "operator", "at": FIXED_AT}
    return blk


def _register_v4_arch_cli(root: Path, block: dict[str, Any]) -> dict[str, Any]:
    path = _write_v4_arch_md(root, block)
    rc, out, err = _run_cli(
        ["{python}", "-m", "codist.arch", "register", str(path), "--no-placeholder", "--root", str(root)]
    )
    assert rc == 0, f"arch register failed ({rc}):\nSTDOUT:\n{out}\nSTDERR:\n{err}"
    return {"arch_id": block["arch_id"], "revision": block["revision"], "hash": arch_schema.content_digest(block)}


def _write_defenses_file(
    root: Path,
    base_pair: dict[str, Any],
    head_pair: dict[str, Any],
    *,
    drop_second_order: bool = False,
) -> Path:
    bundle = impact_cone_inputs.load_cone_inputs(root, base_pair=base_pair, head_pair=head_pair)
    cone = impact_cone.compute(bundle)
    td = align_fx._build_defenses(root, cone)
    if drop_second_order:
        td["contract_break"] = []
    path = root / "docs" / f"defenses_{head_pair['prd_rev']}_{head_pair['arch_rev']}_{int(drop_second_order)}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(td, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return path


def _write_milestones_draft(
    root: Path,
    prd: dict[str, Any],
    arch_pin: dict[str, Any],
    req_ms: dict[str, str],
    *,
    placeholder_rev: int | None = None,
) -> Path:
    m1_reqs = sorted(r for r, m in req_ms.items() if m == "M1")
    m2_reqs = sorted(r for r, m in req_ms.items() if m == "M2")
    draft = {
        "schema": "codist/milestones@2",
        "prd": {"id": prd["prd_id"], "rev": prd["revision"], "hash": prd_hash(prd)},
        "arch": {"id": arch_pin["arch_id"], "rev": arch_pin["revision"], "hash": arch_pin["hash"]},
        "scale_hint": {"mode": "target_count", "target": 2, "derived_count": 2, "rationale": "最小双里程碑隔离仓"},
        "milestones": [
            {"id": "M1", "title": "基础", "from_state": "空仓", "to_state": "M1 就绪", "after": [], "req_refs": m1_reqs},
            {"id": "M2", "title": "扩展", "from_state": "M1 就绪", "to_state": "M2 就绪", "after": ["M1"], "req_refs": m2_reqs},
        ],
    }
    path = root / "docs" / "MILESTONES.draft.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "# 里程碑草案\n\n```codist-milestones\n" + json.dumps(draft, ensure_ascii=False, indent=2) + "\n```\n",
        encoding="utf-8",
        newline="\n",
    )
    if placeholder_rev is not None:
        support.write_placeholder(
            root, kind="milestones", artifact_id="MILESTONES", revision=placeholder_rev,
            digest=content_hash(milestones.plan_document(draft)),
        )
    return path


def _new_coverage_tracker() -> dict[str, dict[str, set[Any]]]:
    return {
        "remedy": defaultdict(set),
        "verify": defaultdict(set),
        "alt_remedy": defaultdict(set),
        "state_changes": defaultdict(set),
        "alt_state_changes": defaultdict(set),
    }


def _prove_transition(
    case: unittest.TestCase,
    *,
    family: str,
    root: Path,
    expected_codes: set[str],
    probe: Callable[[], dict[str, set[str]]],
    steps: list[TransitionStep],
    blocked_points: dict[str, set[str]],
    coverage: dict[str, dict[str, set[Any]]],
) -> dict[str, Any]:
    """通用跃迁证明器：断言 (a) 触发全覆盖 (b) 每步必须显式绑定声明并退 0 (c) 单调不增终态为空 (d) 零 override。"""
    before_overrides = _override_count(root)
    case.assertEqual(before_overrides, 0, f"{family} 初始账本不应含 operator.override")

    initial_map = probe()
    active = set(initial_map)
    for code, points in initial_map.items():
        blocked_points[code].update(points)

    case.assertTrue(
        expected_codes <= active,
        f"{family} 未真实触发全部声明码：expected={sorted(expected_codes)}, got={sorted(active)}",
    )
    history: list[list[str]] = [sorted(active)]
    executed_steps: list[dict[str, Any]] = []

    for step in steps:
        before_set = sorted(active)
        if step.kind in ("remedy_cli", "verify_cli"):
            case.assertIsInstance(step.action, list, f"{family} {step.label} 必须是 CLI argv")
            case.assertTrue(
                step.cmd_refs,
                f"{family} [{step.kind}:{step.label}] 缺少 cmd_refs 声明绑定（不得执行未登记的手写 CLI）",
            )
            assert isinstance(step.action, list)
            rc, out, err = _run_cli(step.action, cwd=step.cwd)
            case.assertEqual(
                rc, 0,
                f"{family} [{step.kind}:{step.label}] exit={rc} != 0\nCMD: {step.action}\nSTDOUT:\n{out}\nSTDERR:\n{err}",
            )
            for code, section, idx in step.cmd_refs:
                case.assertIn(section, ("remedy", "verify", "alt_remedy"), f"{family}: 非法命令段 {section!r}")
                case.assertTrue(
                    0 <= idx < len(gr.STATE_GATES[code][section]),
                    f"{family}: {code}.{section}[{idx}] 越界",
                )
                coverage[section][code].add(idx)
            step_rec: dict[str, Any] = {
                "kind": step.kind, "step": step.label, "codes": list(step.codes),
                "cmd_refs": [[c, s, i] for c, s, i in step.cmd_refs],
                "argv": step.action, "exit": rc,
            }
        elif step.kind == "state_change":
            case.assertTrue(callable(step.action), f"{family} {step.label} 必须是可调用状态变更")
            case.assertTrue(
                step.state_refs,
                f"{family} [state_change:{step.label}] 缺少 state_refs 声明绑定（不得执行未声明的状态变更）",
            )
            assert callable(step.action)
            step.action()
            for code, change_name in step.state_refs:
                if change_name in gr.STATE_GATES[code]["state_changes"]:
                    coverage["state_changes"][code].add(change_name)
                elif change_name in gr.STATE_GATES[code]["alt_state_changes"]:
                    coverage["alt_state_changes"][code].add(change_name)
                else:
                    case.fail(
                        f"{family}: 未在 STATE_GATES[{code}] 的 state_changes/alt_state_changes 中声明的状态变更 {change_name!r}"
                    )
            step_rec = {
                "kind": step.kind, "step": step.label, "codes": list(step.codes),
                "state_changes": [name for _, name in step.state_refs], "exit": 0,
            }
        else:  # pragma: no cover
            raise AssertionError(f"未知步骤类型: {step.kind!r}")

        nxt = set(probe())
        case.assertTrue(
            nxt <= active,
            f"{family} 步骤 [{step.kind}:{step.label}] 后活跃状态码集合增长：before={sorted(active)}, after={sorted(nxt)}",
        )
        step_rec["cleared"] = sorted(active - nxt)
        step_rec["remaining"] = sorted(nxt)
        step_rec["before"] = before_set
        executed_steps.append(step_rec)
        active = nxt
        history.append(sorted(active))

    case.assertEqual(active, set(), f"{family} 结束时活跃状态码未清零：{sorted(active)}")
    after_overrides = _override_count(root)
    case.assertEqual(after_overrides, 0, f"{family} 期间出现了 operator.override={after_overrides}")
    return {
        "family": family,
        "triggered": sorted(initial_map),
        "blocked_points": {k: sorted(v) for k, v in sorted(initial_map.items())},
        "steps": executed_steps,
        "active_history": history,
        "final_active": sorted(active),
        "override_count": after_overrides,
    }


def _run_f1(
    case: unittest.TestCase,
    blocked_points: dict[str, set[str]],
    coverage: dict[str, dict[str, set[Any]]],
) -> dict[str, Any]:
    """F1：PRD 改无关条款（out_of_scope + 未引用术语 + 无关新增 REQ）→ 0 状态码触发。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "tests").mkdir(parents=True, exist_ok=True)
        (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
        (root / "tests" / "test_alpha.py").write_text(
            "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n",
            encoding="utf-8",
        )
        cmd_a = "{python} -m unittest tests.test_alpha.T.test_ok"
        p1 = {
            "schema": "codist/prd@2",
            "prd_id": "PRD-0001",
            "revision": 1,
            "title": "F1 PRD v1",
            "glossary": [
                {
                    "term": "孤立术语", "definition": "旧说明", "writer": "doc",
                    "when": "never", "fields": "none", "empty_state": "none",
                    "source_refs": ["codist/d#01"],
                }
            ],
            "out_of_scope": [{"item": "不做 GUI", "reason": "CLI 工具"}],
            "requirements": [
                {"req_id": "REQ-01", "statement": "基础功能一", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]},
            ],
            "acceptance": [
                {"ac_id": "AC-01", "criterion": "基础验一", "verify": {"kind": "command", "cmd": cmd_a, "expect_exit": 0}},
            ],
        }
        h1 = align_fx._register_prd(root, p1)
        pin_p1 = {"id": "PRD-0001", "rev": 1, "hash": h1}
        a1 = _build_minimal_v4_arch(
            root, revision=1, prd_pin=pin_p1,
            components=[{"id": "core", "req_refs": ["REQ-01"], "rejects": ["禁越层"]}],
            modules=[{"id": "alpha", "component": "core", "layer": "domain", "status": "existing"}],
        )
        pin_a1 = _register_v4_arch_cli(root, a1)
        align_fx._seed_plan(root, {"REQ-01": "M1"}, [{"id": "M1", "after": []}])
        d1 = align_fx._compliant_v7_drawing(
            p1, "DRW-0001", 1, "M1", pin_a1, module="alpha",
            req_refs=["REQ-01"], ac_refs=["AC-01"], ac_cmd=cmd_a, test_file="tests/test_alpha.py",
        )
        align_fx._register_drawing(root, d1)

        p2 = copy.deepcopy(p1)
        p2["revision"] = 2
        p2["out_of_scope"].append({"item": "不做移动端", "reason": "阶段裁剪"})
        p2["glossary"][0]["definition"] = "更新后的未引用术语说明"
        p2["requirements"].append(
            {"req_id": "REQ-02", "statement": "未来里程碑无关需求", "origin": "user", "acceptance": ["AC-02"], "source_refs": ["codist/d#02"]}
        )
        p2["acceptance"].append(
            {"ac_id": "AC-02", "criterion": "无关验二", "verify": {"kind": "command", "cmd": cmd_a, "expect_exit": 0}}
        )
        align_fx._register_prd(root, p2)
        events = Ledger(root).verified_events()
        case.assertFalse(
            impact_cone.pair_requires_v2(root, events, {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 1}),
            "改无关条款与新增 REQ 不得要求 impact@2",
        )
        support.write_impact(root, prd_rev=2, arch_rev=1, level="none")

        def probe() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            for c in _probe_cli_json(
                ["{python}", "-m", "codist.arch", "check", str(root / "arch" / "ARCH-0001.md"), "--root", str(root), "--json"],
                point="codist.arch check",
            ):
                if c in gr.STATE_GATES:
                    out[c].add("codist.arch check")
            for c in _probe_cli_json(
                ["{python}", "-m", "codist.drawing", "check", "--stage", "list", str(root / "drawings" / "DRW-0001.md"), "--root", str(root), "--json"],
                point="codist.drawing check",
            ):
                if c in gr.STATE_GATES:
                    out[c].add("codist.drawing check")
            for c in _probe_cli_json(
                ["{python}", "-m", "codist.prd_revision", "scan", "--root", str(root), "--json"],
                point="codist.prd_revision scan",
            ):
                if c in gr.STATE_GATES:
                    out[c].add("codist.prd_revision scan")
            pin_fs: list[dict[str, str]] = []
            review_checks._check_pins(
                root, [{"kind": "prd", "id": "PRD-0001", "rev": 1, "hash": h1}], pin_fs,
                artifact={"kind": "drawing", "id": "DRW-0001", "rev": 1},
            )
            for item in pin_fs:
                if item["code"] in gr.STATE_GATES:
                    out[item["code"]].add("review_checks._check_pins")
            for f in arch_impact.check_hold(root, "dispatch_request", drawing_id="DRW-0001", task="DRW-0001/T01", modules=["alpha"]):
                if f["code"] in gr.STATE_GATES:
                    out[f["code"]].add("arch_impact.check_hold:dispatch_request")
            return out

        res = _prove_transition(
            case, family="F1", root=root, expected_codes=set(),
            probe=probe, steps=[], blocked_points=blocked_points, coverage=coverage,
        )
        rc_a, so_a, _ = _run_cli(["{python}", "-m", "codist.arch", "check", str(root / "arch" / "ARCH-0001.md"), "--root", str(root), "--json"])
        case.assertEqual(rc_a, 0, so_a)
        arch_data = json.loads(so_a)
        case.assertEqual([w["code"] for w in arch_data["warnings"]], ["W_ARCH_PRD_BEHIND_CLEAN"])
        return res


def _run_f2(
    case: unittest.TestCase,
    blocked_points: dict[str, set[str]],
    coverage: dict[str, dict[str, set[Any]]],
) -> dict[str, Any]:
    """F2：PRD 改已认领 REQ → 缺 impact@2 → 记录（清 E_IMPACT_MISSING/E_IMPACT_HOLD）→ align 修订 + 受理（清 E_ALIGNMENT_REQUIRED）。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        new_ac_cmd = "{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new"
        env = align_fx._seed_two_pair_repo(root, new_ac_cmd=new_ac_cmd, accept_d1_t1=False)
        defenses_path = _write_defenses_file(root, env["base_pair"], env["head_pair"])
        align_drw = align_fx._add_task_to_drawing(
            env["d1"], env["p2"], env["pin_a5"],
            task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
            ac_cmd=new_ac_cmd, test_file="tests/test_alpha_v2.py",
            module="alpha", symbol="run_v2",
            retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
            t1_ac_refs=["AC-04"],
        )
        support.write_placeholder(root, kind="drawing", artifact_id="DRW-0001", revision=2, digest=drawing_hash(align_drw))
        align_path = align_fx._write_candidate(root, align_drw)

        def probe() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            for c in _probe_cli_json(
                [
                    "{python}", "-m", "codist.impact_cone", "check",
                    "--pair", "PRD-0001.rev2__ARCH-0001.rev5", "--root", str(root), "--json",
                ],
                point="codist.impact_cone check",
            ):
                if c in gr.STATE_GATES:
                    out[c].add("codist.impact_cone check")
            for f in arch_impact.check_hold(
                root, "dispatch_request", drawing_id="DRW-0001", task="DRW-0001/T01", modules=["alpha"],
            ):
                if f["code"] in gr.STATE_GATES:
                    out[f["code"]].add("arch_impact.check_hold:dispatch_request")
            return out

        def accept_align_task() -> None:
            case.assertEqual(
                arch_impact.check_hold(root, "dispatch_request", drawing_id="DRW-0002", task="DRW-0002/T01", modules=["beta"]),
                [],
            )
            align_fx._accept_task(root, "DRW-0001", "T02")

        f2_params = {
            "root": str(root), "prd_rev": "2", "arch_rev": "5", "milestone": "M1",
            "summary": "F2 冲击锥记录", "rationale": "REQ-01 收紧对齐",
            "at": FIXED_AT, "defenses": str(defenses_path),
            "of_rev": "1", "align_drawing": str(align_path),
        }
        rem_missing = _render_remedy(gr.STATE_GATES, "E_IMPACT_MISSING", f2_params)
        rem_hold = _render_remedy(gr.STATE_GATES, "E_IMPACT_HOLD", f2_params)
        rem_align = _render_remedy(gr.STATE_GATES, "E_ALIGNMENT_REQUIRED", f2_params)
        ver_missing = _render_verify(gr.STATE_GATES, "E_IMPACT_MISSING", f2_params)
        ver_hold = _render_verify(gr.STATE_GATES, "E_IMPACT_HOLD", f2_params)
        ver_align = _render_verify(gr.STATE_GATES, "E_ALIGNMENT_REQUIRED", f2_params)

        steps = [
            TransitionStep(
                kind="remedy_cli", label="impact_cone record (E_IMPACT_MISSING/E_IMPACT_HOLD/E_ALIGNMENT_REQUIRED)",
                action=rem_missing[0], codes=("E_IMPACT_MISSING", "E_IMPACT_HOLD", "E_ALIGNMENT_REQUIRED"),
                cmd_refs=(("E_IMPACT_MISSING", "remedy", 0), ("E_IMPACT_HOLD", "remedy", 0), ("E_ALIGNMENT_REQUIRED", "remedy", 0)),
            ),
            TransitionStep(
                kind="verify_cli", label="impact_cone check (verify E_IMPACT_MISSING)",
                action=ver_missing[0], codes=("E_IMPACT_MISSING",),
                cmd_refs=(("E_IMPACT_MISSING", "verify", 0),),
            ),
            TransitionStep(
                kind="verify_cli", label="impact_cone check (verify E_IMPACT_HOLD)",
                action=ver_hold[0], codes=("E_IMPACT_HOLD",),
                cmd_refs=(("E_IMPACT_HOLD", "verify", 0),),
            ),
            TransitionStep(
                kind="remedy_cli", label="drawing amend --reason align (E_ALIGNMENT_REQUIRED)",
                action=rem_align[1], codes=("E_ALIGNMENT_REQUIRED",),
                cmd_refs=(("E_ALIGNMENT_REQUIRED", "remedy", 1),),
            ),
            TransitionStep(
                kind="state_change", label="supervisor_accept_align_task:task.accepted",
                action=accept_align_task, codes=("E_ALIGNMENT_REQUIRED",),
                state_refs=(("E_ALIGNMENT_REQUIRED", "supervisor_accept_align_task:task.accepted"),),
            ),
            TransitionStep(
                kind="verify_cli", label="impact_cone check (verify E_ALIGNMENT_REQUIRED)",
                action=ver_align[0], codes=("E_ALIGNMENT_REQUIRED",),
                cmd_refs=(("E_ALIGNMENT_REQUIRED", "verify", 0),),
            ),
        ]
        # 逐条核对 E_IMPACT_HOLD 与 E_ALIGNMENT_REQUIRED 的首步命令与 E_IMPACT_MISSING 一致，避免漏测任一条的 argv
        case.assertEqual(rem_hold[0], rem_missing[0])
        case.assertEqual(rem_align[0], rem_missing[0])
        res = _prove_transition(
            case, family="F2", root=root,
            expected_codes={"E_IMPACT_MISSING", "E_IMPACT_HOLD", "E_ALIGNMENT_REQUIRED"},
            probe=probe, steps=steps, blocked_points=blocked_points, coverage=coverage,
        )
        # 明确核验哪一步清除了哪些码：record 清 E_IMPACT_MISSING/E_IMPACT_HOLD，task.accepted 清 E_ALIGNMENT_REQUIRED
        case.assertIn("E_IMPACT_MISSING", res["steps"][0]["cleared"])
        case.assertIn("E_IMPACT_HOLD", res["steps"][0]["cleared"])
        case.assertIn("E_ALIGNMENT_REQUIRED", res["steps"][4]["cleared"])
        return res


def _run_f3(
    case: unittest.TestCase,
    blocked_points: dict[str, set[str]],
    coverage: dict[str, dict[str, set[Any]]],
) -> dict[str, Any]:
    """F3：impact@2 被篡改 sha256 或漏答 second_order → 重新记录 → 解除。"""
    sub_results: list[dict[str, Any]] = []
    for sub_id, mode in (("F3a_mismatch", "mismatch"), ("F3b_unanswered", "unanswered")):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = align_fx._seed_two_pair_repo(root)
            if mode == "unanswered":
                d2_dep = copy.deepcopy(env["d2"])
                d2_dep["revision"] = 2
                d2_dep["prd"] = env["pin_p1"]
                d2_dep["architecture"]["arch"] = env["pin_a4"]
                d2_dep["tasks"][0]["depends_on"] = ["DRW-0001/T01"]
                align_fx._register_drawing(root, d2_dep)
                p3 = copy.deepcopy(env["p2"])
                p3["revision"] = 3
                p3["requirements"][0]["statement"] = "二阶测试再收紧"
                h3 = align_fx._register_prd(root, p3)
                a6 = copy.deepcopy(env["a5"])
                a6["revision"] = 6
                a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": h3}
                support.append_arch(root, a6)
                bp = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 5}
                hp = {"prd_id": "PRD-0001", "prd_rev": 3, "arch_id": "ARCH-0001", "arch_rev": 6}
                pair_str = "PRD-0001.rev3__ARCH-0001.rev6"
                prd_rev_s, arch_rev_s = "3", "6"
                a_prev, a_head = env["a5"], a6
            else:
                bp, hp = env["base_pair"], env["head_pair"]
                pair_str = "PRD-0001.rev2__ARCH-0001.rev5"
                prd_rev_s, arch_rev_s = "2", "5"
                a_prev, a_head = env["a4"], env["a5"]

            rec, cone = align_fx._write_v2_record(root, bp, hp, a_prev, a_head)
            rec_path = root / "arch" / "impacts" / f"{pair_str}.json"
            broken = copy.deepcopy(rec)
            if mode == "mismatch":
                broken["cone"]["sha256"] = "0" * 64
                exp_code = "E_IMPACT_CONE_MISMATCH"
            else:
                case.assertTrue(impact_cone.second_order_targets(cone), "F3b 需要非空 second_order 目标")
                broken["three_defenses"]["contract_break"] = []
                exp_code = "E_IMPACT_CONE_UNANSWERED"
            rec_path.write_text(json.dumps(broken, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            defenses_path = _write_defenses_file(root, bp, hp)

            def probe(p_str: str = pair_str, r: Path = root) -> dict[str, set[str]]:
                out: dict[str, set[str]] = defaultdict(set)
                for c in _probe_cli_json(
                    ["{python}", "-m", "codist.impact_cone", "check", "--pair", p_str, "--root", str(r), "--json"],
                    point="codist.impact_cone check",
                ):
                    if c in gr.STATE_GATES:
                        out[c].add("codist.impact_cone check")
                return out

            f3_params = {
                "root": str(root), "prd_rev": prd_rev_s, "arch_rev": arch_rev_s, "milestone": "M1",
                "summary": "F3 重新记录合规 impact@2", "rationale": "修复篡改或漏答",
                "at": FIXED_AT, "defenses": str(defenses_path),
            }
            sub_results.append(
                _prove_transition(
                    case, family=sub_id, root=root, expected_codes={exp_code},
                    probe=probe,
                    steps=[
                        TransitionStep(
                            kind="remedy_cli", label=f"impact_cone record ({exp_code})",
                            action=_render_remedy(gr.STATE_GATES, exp_code, f3_params)[0],
                            codes=(exp_code,), cmd_refs=((exp_code, "remedy", 0),),
                        ),
                        TransitionStep(
                            kind="verify_cli", label=f"impact_cone check ({exp_code})",
                            action=_render_verify(gr.STATE_GATES, exp_code, f3_params)[0],
                            codes=(exp_code,), cmd_refs=((exp_code, "verify", 0),),
                        ),
                    ],
                    blocked_points=blocked_points, coverage=coverage,
                )
            )
    return {
        "family": "F3",
        "triggered": sorted({c for s in sub_results for c in s["triggered"]}),
        "sub_transitions": sub_results,
        "final_active": [],
        "override_count": sum(s["override_count"] for s in sub_results),
    }


def _run_f4(
    case: unittest.TestCase,
    blocked_points: dict[str, set[str]],
    coverage: dict[str, dict[str, set[Any]]],
) -> dict[str, Any]:
    """F4：已注册 ARCH 订阅 REQ 真变化 → E_ARCH_PRD_NOT_LATEST → 注册新 ARCH；图纸 E_ARCH_STALE → align 修订。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "tests").mkdir(parents=True, exist_ok=True)
        (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
        (root / "tests" / "test_alpha.py").write_text(
            "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n",
            encoding="utf-8",
        )
        cmd_a = "{python} -m unittest tests.test_alpha.T.test_ok"
        p1 = align_fx._prd_doc(
            1,
            [{"req_id": "REQ-01", "statement": "旧条款一", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]}],
            [{"ac_id": "AC-01", "criterion": "旧验一", "verify": {"kind": "command", "cmd": cmd_a, "expect_exit": 0}}],
        )
        h1 = align_fx._register_prd(root, p1)
        pin_p1 = {"id": "PRD-0001", "rev": 1, "hash": h1}
        a1 = _build_minimal_v4_arch(
            root, revision=1, prd_pin=pin_p1,
            components=[{"id": "core", "req_refs": ["REQ-01"], "rejects": ["禁越层"]}],
            modules=[{"id": "alpha", "component": "core", "layer": "domain", "status": "existing"}],
            adrs=[{"id": "ADR-001", "gap": "旧缺口", "options": "A/B", "decision": "旧决定", "owner": "op", "revisit": "M8", "modules": ["alpha"]}],
        )
        pin_a1 = _register_v4_arch_cli(root, a1)
        align_fx._seed_plan(root, {"REQ-01": "M1"}, [{"id": "M1", "after": []}])
        d1 = align_fx._compliant_v7_drawing(
            p1, "DRW-0001", 1, "M1", pin_a1, module="alpha",
            req_refs=["REQ-01"], ac_refs=["AC-01"], ac_cmd=cmd_a, test_file="tests/test_alpha.py",
        )
        align_fx._register_drawing(root, d1)

        p2 = align_fx._prd_doc(
            2,
            [{"req_id": "REQ-01", "statement": "新条款一：实质修改", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]}],
            [{"ac_id": "AC-01", "criterion": "新验一", "verify": {"kind": "command", "cmd": cmd_a, "expect_exit": 0}}],
        )
        h2 = align_fx._register_prd(root, p2)
        pin_p2 = {"id": "PRD-0001", "rev": 2, "hash": h2}

        a2 = copy.deepcopy(a1)
        a2["revision"] = 2
        a2["prd"] = pin_p2
        a2["adrs"][0]["decision"] = "新决定：切到对齐实现"
        arch_file = root / "arch" / "ARCH-0001.md"

        def probe_f4a() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            for c in _probe_cli_json(
                ["{python}", "-m", "codist.arch", "check", str(arch_file), "--root", str(root), "--json"],
                point="codist.arch check",
            ):
                if c in gr.STATE_GATES:
                    out[c].add("codist.arch check")
            return out

        f4a_params = {"root": str(root), "arch_file": str(arch_file)}
        res_a = _prove_transition(
            case, family="F4a_arch_prd", root=root, expected_codes={"E_ARCH_PRD_NOT_LATEST"},
            probe=probe_f4a,
            steps=[
                TransitionStep(
                    kind="state_change", label="prepare_arch_rev2_file",
                    action=lambda: _write_v4_arch_md(root, a2), codes=("E_ARCH_PRD_NOT_LATEST",),
                    state_refs=(("E_ARCH_PRD_NOT_LATEST", "prepare_arch_rev2_file"),),
                ),
                TransitionStep(
                    kind="remedy_cli", label="arch register rev2",
                    action=_render_remedy(gr.STATE_GATES, "E_ARCH_PRD_NOT_LATEST", f4a_params)[0],
                    codes=("E_ARCH_PRD_NOT_LATEST",), cmd_refs=(("E_ARCH_PRD_NOT_LATEST", "remedy", 0),),
                ),
                TransitionStep(
                    kind="verify_cli", label="arch check rev2",
                    action=_render_verify(gr.STATE_GATES, "E_ARCH_PRD_NOT_LATEST", f4a_params)[0],
                    codes=("E_ARCH_PRD_NOT_LATEST",), cmd_refs=(("E_ARCH_PRD_NOT_LATEST", "verify", 0),),
                ),
            ],
            blocked_points=blocked_points, coverage=coverage,
        )

        # F4b: E_ARCH_STALE → align amend → 解除
        pin_a2 = {"arch_id": "ARCH-0001", "revision": 2, "hash": arch_schema.content_digest(a2)}
        bp = {"prd_id": "PRD-0001", "prd_rev": 1, "arch_id": "ARCH-0001", "arch_rev": 1}
        hp = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 2}
        defenses_path = _write_defenses_file(root, bp, hp)
        rc_rec, so_rec, se_rec = _run_cli([
            "{python}", "-m", "codist.impact_cone", "record",
            "--root", str(root), "--prd-rev", "2", "--arch-rev", "2",
            "--level", "minor", "--milestones", "M1",
            "--summary", "F4 冲击锥", "--rationale", "REQ-01 与 ADR-001 变更",
            "--decided-by", "operator", "--at", FIXED_AT,
            "--defenses", str(defenses_path), "--write",
        ])
        case.assertEqual(rc_rec, 0, f"{so_rec}\n{se_rec}")

        d1_align = align_fx._add_task_to_drawing(
            d1, p2, pin_a2, task_id="T02", kind="align",
            req_refs=["REQ-01"], ac_refs=["AC-01"], ac_cmd=cmd_a,
            test_file="tests/test_alpha.py", module="alpha", symbol="run",
            retires=[{"kind": "absent_literal", "path": "src/codist/alpha.py", "literal": "LEGACY_GONE"}],
        )
        support.write_placeholder(root, kind="drawing", artifact_id="DRW-0001", revision=2, digest=drawing_hash(d1_align))
        d1_cand = root / "drawings" / "DRW-0001.align.md"
        c_support.write_dry_run(root, d1_align)
        d1_cand.write_text(
            "# DRW-0001\n\n```codist-drawing\n" + json.dumps(d1_align, ensure_ascii=False, indent=2) + "\n```\n",
            encoding="utf-8", newline="\n",
        )

        d1_stale = copy.deepcopy(d1_align)
        d1_stale["architecture"]["arch"] = pin_a1
        d1_stale = align_fx._resign(d1_stale)
        stale_work = root / "drawings" / "DRW-0001.md"
        stale_work.write_text(
            "# DRW-0001\n\n```codist-drawing\n" + json.dumps(d1_stale, ensure_ascii=False, indent=2) + "\n```\n",
            encoding="utf-8", newline="\n",
        )

        def probe_f4b() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            for c in _probe_cli_json(
                ["{python}", "-m", "codist.drawing", "check", "--stage", "list", str(stale_work), "--root", str(root), "--json"],
                point="codist.drawing check",
            ):
                if c in gr.STATE_GATES:
                    out[c].add("codist.drawing check")
            return out

        f4b_params = {
            "root": str(root), "of_rev": "1",
            "align_drawing": str(d1_cand), "working_drawing": str(stale_work),
        }
        res_b = _prove_transition(
            case, family="F4b_drawing_arch_stale", root=root, expected_codes={"E_ARCH_STALE"},
            probe=probe_f4b,
            steps=[
                TransitionStep(
                    kind="remedy_cli", label="drawing amend --reason align",
                    action=_render_remedy(gr.STATE_GATES, "E_ARCH_STALE", f4b_params)[0],
                    codes=("E_ARCH_STALE",), cmd_refs=(("E_ARCH_STALE", "remedy", 0),),
                ),
                TransitionStep(
                    kind="state_change", label="sync_working_drawing_to_aligned_rev",
                    action=lambda: stale_work.write_text(d1_cand.read_text(encoding="utf-8"), encoding="utf-8", newline="\n"),
                    codes=("E_ARCH_STALE",), state_refs=(("E_ARCH_STALE", "sync_working_drawing_to_aligned_rev"),),
                ),
                TransitionStep(
                    kind="verify_cli", label="drawing check --stage list",
                    action=_render_verify(gr.STATE_GATES, "E_ARCH_STALE", f4b_params)[0],
                    codes=("E_ARCH_STALE",), cmd_refs=(("E_ARCH_STALE", "verify", 0),),
                ),
            ],
            blocked_points=blocked_points, coverage=coverage,
        )
    return {
        "family": "F4",
        "triggered": sorted(set(res_a["triggered"]) | set(res_b["triggered"])),
        "sub_transitions": [res_a, res_b],
        "final_active": [],
        "override_count": res_a["override_count"] + res_b["override_count"],
    }


def _make_v2_review(
    *,
    artifact_type: str,
    artifact_id: str,
    rev: int,
    artifact_path: str,
    raw_bytes: bytes,
    pins: list[dict[str, Any]],
    req_refs: list[str],
) -> dict[str, Any]:
    return {
        "schema": "codist/review@2",
        "type": artifact_type,
        "mode": "baseline",
        "stage": "无架构",
        "input": {
            "artifact": {
                "kind": artifact_type, "id": artifact_id, "rev": rev, "label": artifact_path,
                "sha256": sha256_hex(raw_bytes), "bytes_len": len(raw_bytes), "path": artifact_path,
            },
            "pins": pins,
            "rubric": "codist-review/v2",
            "materials": {"channel": "0" * 64},
        },
        "coverage": {"anchors": [], "req_refs": sorted(req_refs), "ac_refs": [], "tasks": []},
        "findings": [],
        "exits": [],
        "conclusion": "pass",
        "reviewer": {"by": "offline-reviewer", "role": "reviewer", "independence_declared": True},
        "at": FIXED_AT,
        "brief": "F5 离线评审结论",
    }


def _run_f5(
    case: unittest.TestCase,
    blocked_points: dict[str, set[str]],
    coverage: dict[str, dict[str, set[Any]]],
) -> dict[str, Any]:
    """F5：(a) E_REVIEW_RECORD_STALE 重评解除；(b) E_PLACEHOLDER_MISSING 不改候选、落匹配占位后注册放行。"""
    sub_results: list[dict[str, Any]] = []
    # F5a: E_REVIEW_RECORD_STALE
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "tests").mkdir(parents=True, exist_ok=True)
        (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
        (root / "tests" / "test_alpha.py").write_text(
            "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n",
            encoding="utf-8",
        )
        cmd_a = "{python} -m unittest tests.test_alpha.T.test_ok"
        p1 = align_fx._prd_doc(
            1,
            [{"req_id": "REQ-01", "statement": "旧条款一", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]}],
            [{"ac_id": "AC-01", "criterion": "旧验一", "verify": {"kind": "command", "cmd": cmd_a, "expect_exit": 0}}],
        )
        h1 = align_fx._register_prd(root, p1)
        pin_p1 = {"id": "PRD-0001", "rev": 1, "hash": h1}
        a1 = _build_minimal_v4_arch(
            root, revision=1, prd_pin=pin_p1,
            components=[{"id": "core", "req_refs": ["REQ-01"], "rejects": ["禁越层"]}],
            modules=[{"id": "alpha", "component": "core", "layer": "domain", "status": "existing"}],
        )
        _register_v4_arch_cli(root, a1)
        arch_path = root / "arch" / "ARCH-0001.md"
        raw_arch = arch_path.read_bytes()

        rev_dir = root / "reviews"
        rev_dir.mkdir(parents=True, exist_ok=True)
        rev_file = rev_dir / "ARCH-0001.rev1.review.json"
        stale_review = _make_v2_review(
            artifact_type="arch", artifact_id="ARCH-0001", rev=1,
            artifact_path="arch/ARCH-0001.md", raw_bytes=raw_arch,
            pins=[{"kind": "prd", "id": "PRD-0001", "rev": 1, "hash": h1}],
            req_refs=["REQ-01"],
        )
        rev_file.write_text(json.dumps(stale_review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

        p2 = align_fx._prd_doc(
            2,
            [{"req_id": "REQ-01", "statement": "新条款一：切片变化触发评审作废", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]}],
            [{"ac_id": "AC-01", "criterion": "新验一", "verify": {"kind": "command", "cmd": cmd_a, "expect_exit": 0}}],
        )
        h2 = align_fx._register_prd(root, p2)

        def probe_f5a() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            report = json.loads(rev_file.read_text(encoding="utf-8"))
            fs: list[dict[str, str]] = []
            review_checks._check_pins(
                root, report["input"]["pins"], fs,
                artifact={"kind": "arch", "id": "ARCH-0001", "rev": 1},
            )
            for item in fs:
                if item["code"] in gr.STATE_GATES:
                    out[item["code"]].add("review_checks._check_pins")
            return out

        def write_fresh_review() -> None:
            fresh = _make_v2_review(
                artifact_type="arch", artifact_id="ARCH-0001", rev=1,
                artifact_path="arch/ARCH-0001.md", raw_bytes=raw_arch,
                pins=[{"kind": "prd", "id": "PRD-0001", "rev": 2, "hash": h2}],
                req_refs=["REQ-01"],
            )
            rev_file.write_text(json.dumps(fresh, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

        f5a_params = {"root": str(root), "artifact": "arch/ARCH-0001.md", "at": FIXED_AT}
        sub_results.append(
            _prove_transition(
                case, family="F5a_review_stale", root=root, expected_codes={"E_REVIEW_RECORD_STALE"},
                probe=probe_f5a,
                steps=[
                    TransitionStep(
                        kind="remedy_cli", label="review request",
                        action=_render_remedy(gr.STATE_GATES, "E_REVIEW_RECORD_STALE", f5a_params)[0],
                        codes=("E_REVIEW_RECORD_STALE",), cmd_refs=(("E_REVIEW_RECORD_STALE", "remedy", 0),),
                        cwd=root,
                    ),
                    TransitionStep(
                        kind="state_change", label="write_refreshed_review_pinned_to_latest_prd",
                        action=write_fresh_review, codes=("E_REVIEW_RECORD_STALE",),
                        state_refs=(("E_REVIEW_RECORD_STALE", "write_refreshed_review_pinned_to_latest_prd"),),
                    ),
                    TransitionStep(
                        kind="verify_cli", label="review check",
                        action=_render_verify(gr.STATE_GATES, "E_REVIEW_RECORD_STALE", f5a_params)[0],
                        codes=("E_REVIEW_RECORD_STALE",), cmd_refs=(("E_REVIEW_RECORD_STALE", "verify", 0),),
                        cwd=root,
                    ),
                ],
                blocked_points=blocked_points, coverage=coverage,
            )
        )

    # F5b: E_PLACEHOLDER_MISSING（P1-2：不修改候选文件一个字节，只落匹配摘要的独立评审占位即可解除）
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "tests").mkdir(parents=True, exist_ok=True)
        (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
        (root / "tests" / "test_alpha.py").write_text(
            "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n",
            encoding="utf-8",
        )
        cmd_a = "{python} -m unittest tests.test_alpha.T.test_ok"
        p1 = align_fx._prd_doc(
            1,
            [{"req_id": "REQ-01", "statement": "占位门基线", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]}],
            [{"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "command", "cmd": cmd_a, "expect_exit": 0}}],
        )
        h1 = align_fx._register_prd(root, p1)
        a1 = _build_minimal_v4_arch(
            root, revision=1, prd_pin={"id": "PRD-0001", "rev": 1, "hash": h1},
            components=[{"id": "core", "req_refs": ["REQ-01"], "rejects": ["禁越层"]}],
            modules=[{"id": "alpha", "component": "core", "layer": "domain", "status": "existing"}],
        )
        arch_path = _write_v4_arch_md(root, a1)
        candidate_bytes_before = arch_path.read_bytes()
        placeholder_path = root / "reviews" / "ARCH-0001.rev1.placeholder.json"

        def probe_f5b() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            for c in _probe_cli_json(
                ["{python}", "-m", "codist.arch", "check", str(arch_path), "--root", str(root), "--placeholder", "--json"],
                point="codist.arch check --placeholder",
            ):
                if c in gr.STATE_GATES:
                    out[c].add("codist.arch check --placeholder")
            return out

        def write_matching_placeholder() -> None:
            support.write_placeholder(
                root, kind="arch", artifact_id="ARCH-0001", revision=1,
                digest=arch_schema.content_digest(a1),
            )
            case.assertEqual(arch_path.read_bytes(), candidate_bytes_before, "解除 E_PLACEHOLDER_MISSING 不得改动候选制品")

        f5b_params = {
            "root": str(root),
            "artifact": "arch/ARCH-0001.md",
            "arch_file": str(arch_path),
            "placeholder_file": str(placeholder_path),
            "at": FIXED_AT,
        }
        rem_ph = _render_remedy(gr.STATE_GATES, "E_PLACEHOLDER_MISSING", f5b_params)
        ver_ph = _render_verify(gr.STATE_GATES, "E_PLACEHOLDER_MISSING", f5b_params)
        sub_results.append(
            _prove_transition(
                case, family="F5b_placeholder_missing", root=root, expected_codes={"E_PLACEHOLDER_MISSING"},
                probe=probe_f5b,
                steps=[
                    TransitionStep(
                        kind="remedy_cli", label="review request (E_PLACEHOLDER_MISSING)",
                        action=rem_ph[0], codes=("E_PLACEHOLDER_MISSING",),
                        cmd_refs=(("E_PLACEHOLDER_MISSING", "remedy", 0),), cwd=root,
                    ),
                    TransitionStep(
                        kind="state_change", label="write_matching_review_placeholder",
                        action=write_matching_placeholder, codes=("E_PLACEHOLDER_MISSING",),
                        state_refs=(("E_PLACEHOLDER_MISSING", "write_matching_review_placeholder"),),
                    ),
                    TransitionStep(
                        kind="verify_cli", label="review_placeholder check",
                        action=ver_ph[0], codes=("E_PLACEHOLDER_MISSING",),
                        cmd_refs=(("E_PLACEHOLDER_MISSING", "verify", 0),),
                    ),
                    TransitionStep(
                        kind="remedy_cli", label="arch register (with placeholder gate)",
                        action=rem_ph[1], codes=("E_PLACEHOLDER_MISSING",),
                        cmd_refs=(("E_PLACEHOLDER_MISSING", "remedy", 1),),
                    ),
                    TransitionStep(
                        kind="verify_cli", label="arch check --placeholder",
                        action=ver_ph[1], codes=("E_PLACEHOLDER_MISSING",),
                        cmd_refs=(("E_PLACEHOLDER_MISSING", "verify", 1),),
                    ),
                ],
                blocked_points=blocked_points, coverage=coverage,
            )
        )
        case.assertEqual(arch_path.read_bytes(), candidate_bytes_before)

    return {
        "family": "F5",
        "triggered": sorted({c for s in sub_results for c in s["triggered"]}),
        "sub_transitions": sub_results,
        "final_active": [],
        "override_count": sum(s["override_count"] for s in sub_results),
    }


def _run_f6(
    case: unittest.TestCase,
    blocked_points: dict[str, set[str]],
    coverage: dict[str, dict[str, set[Any]]],
) -> dict[str, Any]:
    """F6：双锚/到期例外三态（未到期放行 / 里程碑收口阻断 / 过日期阻断）→ 逐码清例外 + 逐码实跑 verify CLI。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        env = align_fx._seed_two_pair_repo(root, accept_d1_t1=True)
        a_blk = _build_minimal_v4_arch(
            root, revision=6, prd_pin=env["pin_p2"],
            components=[{"id": "core", "req_refs": ["REQ-01", "REQ-02"], "rejects": ["禁越层"]}],
            modules=[
                {"id": "alpha", "component": "core", "layer": "domain", "status": "existing"},
                {"id": "beta", "component": "core", "layer": "cli", "status": "existing"},
                {"id": "gamma", "component": "core", "layer": "domain", "status": "existing"},
            ],
        )
        _register_v4_arch_cli(root, a_blk)
        arch_file = root / "arch" / "ARCH-0001.md"
        (root / "src" / "codist" / "alpha.py").write_text("from . import beta\ndef run(): return 1\n", encoding="utf-8", newline="\n")
        (root / "src" / "codist" / "beta.py").write_text("from datetime import date\nX = date.today()\n", encoding="utf-8", newline="\n")
        (root / "arch" / "layers-allowlist.json").write_text(
            json.dumps([{"from": "alpha", "to": "beta", "owner": "supervisor", "due": "M7B@2026-12-31", "reason": "F6"}], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n",
        )
        (root / "arch" / "clock-allowlist.json").write_text(
            json.dumps([{"path": "src/codist/beta.py", "line": 2, "owner": "supervisor", "due": "M7B@2026-12-31", "reason": "F6"}], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n",
        )
        (root / "arch" / "ratchet.json").write_text(
            json.dumps({"src/codist/beta.py": {"lines": 410, "owner": "supervisor", "due": "M7B@2026-12-31"}}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n",
        )

        # (1) 未到期 + 升 ARCH rev 均不阻断
        for rev in (1, 2, 99):
            b_rev = copy.deepcopy(a_blk)
            b_rev["revision"] = rev
            case.assertEqual(arch_layers.check_imports(b_rev, root, closed_milestones=(), today=FIXED_DAY), [])
            case.assertEqual(arch_clock.check_allowlist(root, rev, closed_milestones=(), today=FIXED_DAY), [])
            case.assertEqual(
                arch_review.check_ratchet(
                    [{"path": "src/codist/beta.py", "lines": 410, "owner": "supervisor", "due": "M7B@2026-12-31"}],
                    {"src/codist/beta.py": 405}, rev, closed_milestones=(), today=FIXED_DAY,
                ),
                [],
            )
        # (2) 过日期（2027-01-01）即使里程碑未收口也阻断
        over_day = date(2027, 1, 1)
        case.assertIn("E_ARCH_LAYER_IMPORT_OVERDUE", {f["code"] for f in arch_layers.check_imports(a_blk, root, closed_milestones=(), today=over_day)})
        case.assertIn("E_ARCH_CLOCK_READ", {f["code"] for f in arch_clock.check_allowlist(root, 1, closed_milestones=(), today=over_day)})
        case.assertIn("E_ARCH_RATCHET", {
            f["code"] for f in arch_review.check_ratchet(
                [{"path": "src/codist/beta.py", "lines": 410, "owner": "supervisor", "due": "M7B@2026-12-31"}],
                {"src/codist/beta.py": 405}, 1, closed_milestones=(), today=over_day,
            )
        })

        # (3) 里程碑 M7B 收口 + RUN-DEBT 过期 + PORTABILITY-EXEMPTIONS 过期 → 真实 CLI 全部触发
        Ledger(root).append(
            "milestone.closed",
            {"role": "validator", "id": "codist.closure"},
            {"kind": "milestone", "id": "M7B"},
            {"milestone_id": "M7B", "evidence_digest": "0" * 64},
        )
        run_debt_path = root / "drawings" / "RUN-DEBT.json"
        run_debt_path.write_text(
            json.dumps({
                "schema": "codist/run-debt@1", "owner": "supervisor", "due": "2026-10-01",
                "items": [{
                    "drawing": "DRW-0001", "rev": 1, "task": "T01", "run": "C-01", "expected": "X-01",
                    "cmd": "{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok",
                    "reason": "F6 expired run debt", "target_milestone": "M1",
                }],
            }, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n",
        )
        (root / "docs").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "sample.txt").write_text("clean content\n", encoding="utf-8", newline="\n")
        paths_list = root / "docs" / "port-paths.txt"
        paths_list.write_text("docs/sample.txt\n", encoding="utf-8", newline="\n")
        port_exempt = root / "docs" / "PORTABILITY-EXEMPTIONS.json"
        port_exempt.write_text(
            json.dumps({
                "schema": "codist/portability-exemptions@1",
                "entries": [{"path": "docs/sample.txt", "due": "2026-10-01", "reason": "F6 expired"}],
            }, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n",
        )
        diff56 = arch_impact.diff_blocks(env["a5"], a_blk, drawings=arch_impact.drawings_index(root))
        support.write_impact(
            root, prd_rev=2, arch_rev=6, level="minor", diff=diff56,
            affected={
                "components": sorted(set(diff56["components"]["added"]) | set(diff56["components"]["removed"])),
                "modules": sorted(set(diff56["modules"]["added"]) | set(diff56["modules"]["removed"]) | {i["id"] for i in diff56["modules"]["relayered"]}),
                "drawings": sorted(diff56["drawings"]["affected"]),
                "milestones": ["M1"],
            },
        )

        def probe() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            for c in _probe_cli_json(
                ["{python}", "-m", "codist.arch", "check", str(arch_file), "--root", str(root), "--json"],
                point="codist.arch check",
            ):
                if c in {"E_ARCH_LAYER_IMPORT_OVERDUE", "E_ARCH_CLOCK_READ"}:
                    out[c].add("codist.arch check")
            for c in _probe_cli_json(
                ["{python}", "-m", "codist.closure", "check", "--milestone", "M2", "--root", str(root), "--now", FIXED_AT, "--json"],
                point="codist.closure check",
            ):
                if c in {"E_ARCH_RATCHET", "E_RUN_DEBT_EXPIRED"}:
                    out[c].add("codist.closure check")
            for c in _probe_cli_text(
                ["{python}", "-m", "codist.portability", "check", "--paths-from", str(paths_list), "--root", str(root), "--now", FIXED_AT],
                point="codist.portability check",
            ):
                if c == "E_PORT_EXEMPTION_EXPIRED":
                    out[c].add("codist.portability check")
            return out

        def fix_layer_allowlist() -> None:
            (root / "src" / "codist" / "alpha.py").write_text("def run():\n    return 1\n", encoding="utf-8", newline="\n")
            (root / "arch" / "layers-allowlist.json").write_text("[]\n", encoding="utf-8", newline="\n")

        def fix_clock_allowlist() -> None:
            (root / "src" / "codist" / "beta.py").write_text("def run():\n    return 'beta'\n", encoding="utf-8", newline="\n")
            (root / "arch" / "clock-allowlist.json").write_text("[]\n", encoding="utf-8", newline="\n")

        def fix_ratchet_allowlist() -> None:
            (root / "arch" / "ratchet.json").write_text("{}\n", encoding="utf-8", newline="\n")

        def fix_run_debt() -> None:
            run_debt_path.unlink()

        def fix_portability_exemptions() -> None:
            port_exempt.write_text(
                json.dumps({"schema": "codist/portability-exemptions@1", "entries": []}, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8", newline="\n",
            )

        f6_params = {"root": str(root), "arch_file": str(arch_file), "milestone": "M2", "now": FIXED_AT, "paths_from": str(paths_list)}
        steps = [
            TransitionStep(
                kind="state_change", label="remove_layer_violation_and_clear_layers_allowlist",
                action=fix_layer_allowlist, codes=("E_ARCH_LAYER_IMPORT_OVERDUE",),
                state_refs=(("E_ARCH_LAYER_IMPORT_OVERDUE", "remove_layer_violation_and_clear_layers_allowlist"),),
            ),
            TransitionStep(
                kind="state_change", label="inject_clock_and_clear_clock_allowlist",
                action=fix_clock_allowlist, codes=("E_ARCH_CLOCK_READ",),
                state_refs=(("E_ARCH_CLOCK_READ", "inject_clock_and_clear_clock_allowlist"),),
            ),
            TransitionStep(
                kind="state_change", label="clear_ratchet_allowlist",
                action=fix_ratchet_allowlist, codes=("E_ARCH_RATCHET",),
                state_refs=(("E_ARCH_RATCHET", "clear_ratchet_allowlist"),),
            ),
            TransitionStep(
                kind="verify_cli", label="verify E_ARCH_LAYER_IMPORT_OVERDUE",
                action=_render_verify(gr.STATE_GATES, "E_ARCH_LAYER_IMPORT_OVERDUE", f6_params)[0],
                codes=("E_ARCH_LAYER_IMPORT_OVERDUE",), cmd_refs=(("E_ARCH_LAYER_IMPORT_OVERDUE", "verify", 0),),
            ),
            TransitionStep(
                kind="verify_cli", label="verify E_ARCH_CLOCK_READ",
                action=_render_verify(gr.STATE_GATES, "E_ARCH_CLOCK_READ", f6_params)[0],
                codes=("E_ARCH_CLOCK_READ",), cmd_refs=(("E_ARCH_CLOCK_READ", "verify", 0),),
            ),
            TransitionStep(
                kind="state_change", label="remove_expired_run_debt",
                action=fix_run_debt, codes=("E_RUN_DEBT_EXPIRED",),
                state_refs=(("E_RUN_DEBT_EXPIRED", "remove_expired_run_debt"),),
            ),
            TransitionStep(
                kind="verify_cli", label="verify E_ARCH_RATCHET",
                action=_render_verify(gr.STATE_GATES, "E_ARCH_RATCHET", f6_params)[0],
                codes=("E_ARCH_RATCHET",), cmd_refs=(("E_ARCH_RATCHET", "verify", 0),),
            ),
            TransitionStep(
                kind="verify_cli", label="verify E_RUN_DEBT_EXPIRED",
                action=_render_verify(gr.STATE_GATES, "E_RUN_DEBT_EXPIRED", f6_params)[0],
                codes=("E_RUN_DEBT_EXPIRED",), cmd_refs=(("E_RUN_DEBT_EXPIRED", "verify", 0),),
            ),
            TransitionStep(
                kind="state_change", label="clear_expired_portability_exemptions",
                action=fix_portability_exemptions, codes=("E_PORT_EXEMPTION_EXPIRED",),
                state_refs=(("E_PORT_EXEMPTION_EXPIRED", "clear_expired_portability_exemptions"),),
            ),
            TransitionStep(
                kind="verify_cli", label="verify E_PORT_EXEMPTION_EXPIRED",
                action=_render_verify(gr.STATE_GATES, "E_PORT_EXEMPTION_EXPIRED", f6_params)[0],
                codes=("E_PORT_EXEMPTION_EXPIRED",), cmd_refs=(("E_PORT_EXEMPTION_EXPIRED", "verify", 0),),
            ),
        ]
        res = _prove_transition(
            case, family="F6", root=root,
            expected_codes={
                "E_ARCH_LAYER_IMPORT_OVERDUE",
                "E_ARCH_CLOCK_READ",
                "E_ARCH_RATCHET",
                "E_RUN_DEBT_EXPIRED",
                "E_PORT_EXEMPTION_EXPIRED",
            },
            probe=probe, steps=steps, blocked_points=blocked_points, coverage=coverage,
        )
        # 逐项核验每步 state_change 精准清除对应单个状态码（5 → 4 → 3 → 2 → 1 → 0）
        case.assertEqual(res["steps"][0]["cleared"], ["E_ARCH_LAYER_IMPORT_OVERDUE"])
        case.assertEqual(res["steps"][1]["cleared"], ["E_ARCH_CLOCK_READ"])
        case.assertEqual(res["steps"][2]["cleared"], ["E_ARCH_RATCHET"])
        case.assertEqual(res["steps"][5]["cleared"], ["E_RUN_DEBT_EXPIRED"])
        case.assertEqual(res["steps"][8]["cleared"], ["E_PORT_EXEMPTION_EXPIRED"])
        return res


def _run_f7(
    case: unittest.TestCase,
    blocked_points: dict[str, set[str]],
    coverage: dict[str, dict[str, set[Any]]],
) -> dict[str, Any]:
    """F7：(a) degraded_unknown → 注册认领它的 ARCH + 重新记录 impact@2 → 解除；(b) 真实快照缺失/篡改等 CORRUPT_ENV 恢复实证。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "tests").mkdir(parents=True, exist_ok=True)
        (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
        (root / "tests" / "test_alpha.py").write_text(
            "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n",
            encoding="utf-8",
        )
        cmd_a = "{python} -m unittest tests.test_alpha.T.test_ok"
        p1 = align_fx._prd_doc(
            1,
            [
                {"req_id": "REQ-01", "statement": "已认领条款", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]},
                {"req_id": "REQ-99", "statement": "无人认领旧条款", "origin": "user", "acceptance": ["AC-99"], "source_refs": ["codist/d#99"]},
            ],
            [
                {"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "command", "cmd": cmd_a, "expect_exit": 0}},
                {"ac_id": "AC-99", "criterion": "验九十九", "verify": {"kind": "command", "cmd": cmd_a, "expect_exit": 0}},
            ],
        )
        h1 = align_fx._register_prd(root, p1)
        pin_p1 = {"id": "PRD-0001", "rev": 1, "hash": h1}
        a1 = _build_minimal_v4_arch(
            root, revision=1, prd_pin=pin_p1,
            components=[{"id": "core", "req_refs": ["REQ-01"], "rejects": ["禁越层"]}],
            modules=[{"id": "alpha", "component": "core", "layer": "domain", "status": "existing"}],
        )
        pin_a1 = _register_v4_arch_cli(root, a1)
        align_fx._seed_plan(root, {"REQ-01": "M1", "REQ-99": "M2"}, [{"id": "M1", "after": []}, {"id": "M2", "after": []}])
        d1 = align_fx._compliant_v7_drawing(
            p1, "DRW-0001", 1, "M1", pin_a1, module="alpha",
            req_refs=["REQ-01"], ac_refs=["AC-01"], ac_cmd=cmd_a, test_file="tests/test_alpha.py",
        )
        align_fx._register_drawing(root, d1)

        p2 = copy.deepcopy(p1)
        p2["revision"] = 2
        p2["requirements"][1]["statement"] = "无人认领新条款（触发 degraded_unknown）"
        h2 = align_fx._register_prd(root, p2)
        pin_p2 = {"id": "PRD-0001", "rev": 2, "hash": h2}
        a2 = copy.deepcopy(a1)
        a2["revision"] = 2
        a2["prd"] = pin_p2
        _register_v4_arch_cli(root, a2)
        bp12 = {"prd_id": "PRD-0001", "prd_rev": 1, "arch_id": "ARCH-0001", "arch_rev": 1}
        hp22 = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 2}
        defenses_deg = _write_defenses_file(root, bp12, hp22)
        rc_d, so_d, se_d = _run_cli([
            "{python}", "-m", "codist.impact_cone", "record",
            "--root", str(root), "--prd-rev", "2", "--arch-rev", "2",
            "--level", "minor", "--milestones", "M2",
            "--summary", "F7 degraded_unknown", "--rationale", "REQ-99 尚无认领方",
            "--decided-by", "operator", "--at", FIXED_AT,
            "--defenses", str(defenses_deg), "--write",
        ])
        case.assertEqual(rc_d, 0, f"{so_d}\n{se_d}")
        rec_deg = json.loads((root / "arch" / "impacts" / "PRD-0001.rev2__ARCH-0001.rev2.json").read_text(encoding="utf-8"))
        case.assertEqual(rec_deg["cone"]["status"], "degraded_unknown")

        a3 = copy.deepcopy(a2)
        a3["revision"] = 3
        a3["components"].append({"id": "aux", "req_refs": ["REQ-99"], "rejects": ["禁越层"]})
        a3["modules"].append({"id": "beta", "component": "aux", "layer": "domain", "status": "existing"})
        (root / "src" / "codist" / "beta.py").write_text("def run():\n    return 2\n", encoding="utf-8", newline="\n")
        defenses_fix = root / "docs" / "defenses_f7_fix.json"
        (root / "docs" / "ev_f7.md").write_text("f7 evidence\n", encoding="utf-8", newline="\n")
        defenses_fix.write_text(
            json.dumps({
                "contract_break": [
                    {"kind": "module", "target": "beta", "verdict": "no_break", "rationale": "新认领模块无旧契约破坏", "evidence": "docs/ev_f7.md"},
                ],
                "scope_drift": "仅新增 REQ-99 认领",
                "silent_degrade": "complete 态已核验",
            }, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8", newline="\n",
        )

        def probe_f7a() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            for f in arch_impact.check_hold(
                root, "dispatch_request", drawing_id="DRW-0001", task="DRW-0001/T01", modules=["alpha"],
            ):
                if f["code"] in gr.STATE_GATES:
                    out[f["code"]].add("arch_impact.check_hold:dispatch_request")
            return out

        f7_params = {
            "root": str(root),
            "arch_file": str(root / "arch" / "ARCH-0001.md"),
            "prd_rev": "2",
            "arch_rev": "3",
            "milestone": "M2",
            "summary": "F7 认领 REQ-99 解除 degraded_unknown",
            "rationale": "ARCH rev3 已认领 REQ-99",
            "at": FIXED_AT,
            "defenses": str(defenses_fix),
        }
        f7_alt_cmds = _render_section(gr.STATE_GATES, "E_IMPACT_HOLD", "alt_remedy", f7_params)
        res_a = _prove_transition(
            case, family="F7a_degraded_unknown", root=root,
            expected_codes={"E_IMPACT_HOLD", "E_ALIGNMENT_REQUIRED"},
            probe=probe_f7a,
            steps=[
                TransitionStep(
                    kind="state_change", label="prepare_claiming_arch_file",
                    action=lambda: _write_v4_arch_md(root, a3), codes=("E_IMPACT_HOLD",),
                    state_refs=(("E_IMPACT_HOLD", "prepare_claiming_arch_file"),),
                ),
                TransitionStep(
                    kind="remedy_cli", label="arch register rev3 (E_IMPACT_HOLD alt_remedy[0])",
                    action=f7_alt_cmds[0],
                    codes=("E_IMPACT_HOLD", "E_ALIGNMENT_REQUIRED"),
                    cmd_refs=(("E_IMPACT_HOLD", "alt_remedy", 0),),
                ),
                TransitionStep(
                    kind="remedy_cli", label="impact_cone record rev2/rev3 (E_IMPACT_HOLD alt_remedy[1])",
                    action=f7_alt_cmds[1],
                    codes=("E_IMPACT_HOLD", "E_ALIGNMENT_REQUIRED"),
                    cmd_refs=(("E_IMPACT_HOLD", "alt_remedy", 1),),
                ),
            ],
            blocked_points=blocked_points, coverage=coverage,
        )

        # F7b: CORRUPT_ENV 实跑恢复路径（HEAD 篡改、真实 ARCH 快照缺失、真实 ARCH 快照篡改、drawings REGISTRY 漂移）
        # 1) E_HEAD_MISMATCH
        head_path = root / "ledger" / "HEAD.json"
        head_data = json.loads(head_path.read_text(encoding="utf-8"))
        head_data["last_hash"] = "0" * 64
        head_path.write_text(json.dumps(head_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        rc_v1, so_v1, se_v1 = _run_cli(["{python}", "-m", "codist.ledger", "verify", "--full", "--root", str(root)])
        case.assertNotEqual(rc_v1, 0)
        case.assertIn("E_HEAD_MISMATCH", so_v1 + se_v1)
        rc_rec, so_rec, se_rec = _run_cli(_render_remedy(CORRUPT_ENV, "E_HEAD_MISMATCH", {"root": str(root)})[0])
        case.assertEqual(rc_rec, 0, f"{so_rec}\n{se_rec}")
        rc_v2, so_v2, se_v2 = _run_cli(_render_verify(CORRUPT_ENV, "E_HEAD_MISMATCH", {"root": str(root)})[0])
        case.assertEqual(rc_v2, 0, f"{so_v2}\n{se_v2}")

        # 2) E_ARCH_SNAPSHOT_MISSING（P1-6：删除真实已注册快照 arch/ARCH-0001.rev3.md 触发拒绝，恢复原始字节后 rebuild 通过）
        snap_path = root / "arch" / "ARCH-0001.rev3.md"
        case.assertTrue(snap_path.is_file(), f"缺少已注册快照 {snap_path}")
        original_snap_bytes = snap_path.read_bytes()
        arch_reg_path = root / "arch" / "REGISTRY.json"
        arch_reg_path.unlink(missing_ok=True)
        snap_path.unlink()
        rc_sm1, so_sm1, se_sm1 = _run_cli(_render_remedy(CORRUPT_ENV, "E_ARCH_SNAPSHOT_MISSING", {"root": str(root)})[0])
        case.assertNotEqual(rc_sm1, 0, "删除真实快照后 arch rebuild 必须拒绝")
        case.assertIn("E_ARCH_SNAPSHOT_MISSING", so_sm1 + se_sm1)
        case.assertFalse(arch_reg_path.exists(), "快照缺失被拒时不得写入 arch/REGISTRY.json")
        snap_path.write_bytes(original_snap_bytes)
        rc_sm2, so_sm2, se_sm2 = _run_cli(_render_remedy(CORRUPT_ENV, "E_ARCH_SNAPSHOT_MISSING", {"root": str(root)})[0])
        case.assertEqual(rc_sm2, 0, f"恢复原始快照字节后 arch rebuild 应通过:\n{so_sm2}\n{se_sm2}")
        case.assertTrue(arch_reg_path.is_file())

        # 3) E_ARCH_SNAPSHOT_HASH（P1-6：篡改真实快照字节触发拒绝，恢复原始字节后 rebuild 通过）
        arch_reg_path.unlink(missing_ok=True)
        snap_path.write_bytes(original_snap_bytes + b"\n<!-- tampered -->\n")
        rc_sh1, so_sh1, se_sh1 = _run_cli(_render_remedy(CORRUPT_ENV, "E_ARCH_SNAPSHOT_HASH", {"root": str(root)})[0])
        case.assertNotEqual(rc_sh1, 0, "篡改真实快照后 arch rebuild 必须拒绝")
        case.assertIn("E_ARCH_SNAPSHOT_HASH", so_sh1 + se_sh1)
        case.assertFalse(arch_reg_path.exists(), "快照篡改被拒时不得写入 arch/REGISTRY.json")
        snap_path.write_bytes(original_snap_bytes)
        rc_sh2, so_sh2, se_sh2 = _run_cli(_render_remedy(CORRUPT_ENV, "E_ARCH_SNAPSHOT_HASH", {"root": str(root)})[0])
        case.assertEqual(rc_sh2, 0, f"恢复原始快照字节后 arch rebuild 应通过:\n{so_sh2}\n{se_sh2}")
        case.assertTrue(arch_reg_path.is_file())

        # 4) E_REGISTRY_DRIFT
        (root / "drawings" / "REGISTRY.json").write_text('{"schema": "codist/drawing-registry@1", "entries": []}\n', encoding="utf-8")
        rc_dr1, so_dr1, se_dr1 = _run_cli(["{python}", "-m", "codist.drawing", "registry", "rebuild", "--check", "--root", str(root), "--json"])
        case.assertNotEqual(rc_dr1, 0)
        case.assertIn("E_REGISTRY_DRIFT", so_dr1 + se_dr1)
        rc_dr2, so_dr2, se_dr2 = _run_cli(_render_remedy(CORRUPT_ENV, "E_REGISTRY_DRIFT", {"root": str(root)})[0])
        case.assertEqual(rc_dr2, 0, f"{so_dr2}\n{se_dr2}")
        rc_dr3, so_dr3, se_dr3 = _run_cli(_render_verify(CORRUPT_ENV, "E_REGISTRY_DRIFT", {"root": str(root)})[0])
        case.assertEqual(rc_dr3, 0, f"{so_dr3}\n{se_dr3}")
        case.assertEqual(_override_count(root), 0)

    return {
        "family": "F7",
        "triggered": res_a["triggered"],
        "corrupt_env_verified": [
            "E_HEAD_MISMATCH",
            "E_ARCH_SNAPSHOT_MISSING",
            "E_ARCH_SNAPSHOT_HASH",
            "E_REGISTRY_DRIFT",
        ],
        "sub_transitions": [res_a],
        "final_active": [],
        "override_count": res_a["override_count"],
    }


def _run_f8(
    case: unittest.TestCase,
    blocked_points: dict[str, set[str]],
    coverage: dict[str, dict[str, set[Any]]],
) -> dict[str, Any]:
    """F8：收口被未完成的 align / retires / 证据未就绪挡住 → 退役旧符号并落实现 → 复验并收口通过。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        new_ac_cmd = "{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new"
        env = align_fx._seed_two_pair_repo(root, new_ac_cmd=new_ac_cmd, accept_d1_t1=False)
        align_fx._write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], milestones_aff=[])
        align_drw = align_fx._add_task_to_drawing(
            env["d1"], env["p2"], env["pin_a5"],
            task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
            ac_cmd=new_ac_cmd, test_file="tests/test_alpha_v2.py",
            module="alpha", symbol="run_v2",
            retires=[
                {"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"},
                {"kind": "absent_literal", "path": "src/codist/alpha.py", "literal": "LEGACY_TOKEN_OLD"},
            ],
            t1_ac_refs=["AC-04"],
        )
        support.write_placeholder(root, kind="drawing", artifact_id="DRW-0001", revision=2, digest=drawing_hash(align_drw))
        align_path = align_fx._write_candidate(root, align_drw)
        rc_am, so_am, se_am = _run_cli([
            "{python}", "-m", "codist.drawing", "amend", "--reason", "align", "--of", "1", str(align_path), "--root", str(root),
        ])
        case.assertEqual(rc_am, 0, f"{so_am}\n{se_am}")
        align_fx._accept_task(root, "DRW-0001", "T01")
        align_fx._accept_task(root, "DRW-0001", "T02")

        def probe() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            for c in _probe_cli_json(
                ["{python}", "-m", "codist.closure", "check", "--milestone", "M1", "--root", str(root), "--now", FIXED_AT, "--json"],
                point="codist.closure check",
            ):
                if c in gr.STATE_GATES:
                    out[c].add("codist.closure check")
            return out

        def land_align_implementation() -> None:
            (root / "src" / "codist" / "alpha.py").write_text(
                "def run_v2():\n    return 'v2_clean'\n\ndef run():\n    return run_v2()\n",
                encoding="utf-8", newline="\n",
            )
            (root / "tests" / "test_alpha_v2.py").write_text(
                "import unittest\nfrom codist import alpha\n"
                "class AlphaV2(unittest.TestCase):\n"
                "    def test_new(self):\n"
                "        self.assertEqual(alpha.run_v2(), 'v2_clean')\n",
                encoding="utf-8", newline="\n",
            )

        f8_params = {"milestone": "M1", "root": str(root), "now": FIXED_AT}
        ver_retire = _render_verify(gr.STATE_GATES, "E_ALIGN_RETIRE_REQUIRED", f8_params)[0]
        ver_ready = _render_verify(gr.STATE_GATES, "E_MILESTONE_NOT_READY", f8_params)[0]
        rem_retire = _render_remedy(gr.STATE_GATES, "E_ALIGN_RETIRE_REQUIRED", f8_params)[0]
        rem_ready = _render_remedy(gr.STATE_GATES, "E_MILESTONE_NOT_READY", f8_params)[0]
        case.assertEqual(rem_retire, rem_ready)
        steps = [
            TransitionStep(
                kind="state_change", label="retire_old_symbols_and_land_tests",
                action=land_align_implementation, codes=("E_ALIGN_RETIRE_REQUIRED", "E_MILESTONE_NOT_READY"),
                state_refs=(
                    ("E_ALIGN_RETIRE_REQUIRED", "retire_old_symbols_and_land_tests"),
                    ("E_MILESTONE_NOT_READY", "retire_old_symbols_and_land_tests"),
                ),
            ),
            TransitionStep(
                kind="verify_cli", label="closure check (verify E_ALIGN_RETIRE_REQUIRED)",
                action=ver_retire, codes=("E_ALIGN_RETIRE_REQUIRED",),
                cmd_refs=(("E_ALIGN_RETIRE_REQUIRED", "verify", 0),),
            ),
            TransitionStep(
                kind="verify_cli", label="closure check (verify E_MILESTONE_NOT_READY)",
                action=ver_ready, codes=("E_MILESTONE_NOT_READY",),
                cmd_refs=(("E_MILESTONE_NOT_READY", "verify", 0),),
            ),
            TransitionStep(
                kind="remedy_cli", label="closure confirm (E_ALIGN_RETIRE_REQUIRED / E_MILESTONE_NOT_READY)",
                action=rem_retire, codes=("E_ALIGN_RETIRE_REQUIRED", "E_MILESTONE_NOT_READY"),
                cmd_refs=(("E_ALIGN_RETIRE_REQUIRED", "remedy", 0), ("E_MILESTONE_NOT_READY", "remedy", 0)),
            ),
        ]
        return _prove_transition(
            case, family="F8", root=root,
            expected_codes={"E_ALIGN_RETIRE_REQUIRED", "E_ALIGNMENT_REQUIRED", "E_MILESTONE_NOT_READY"},
            probe=probe, steps=steps, blocked_points=blocked_points, coverage=coverage,
        )


def _run_f9(
    case: unittest.TestCase,
    blocked_points: dict[str, set[str]],
    coverage: dict[str, dict[str, set[Any]]],
) -> dict[str, Any]:
    """F9：空账本初始注册门、图纸激活门、派生进度门与里程碑 ARCH pin/hold 门。"""
    sub_results: list[dict[str, Any]] = []

    # F9_ledger_empty: E_LEDGER_EMPTY → arch register 落首条账本事件 → 解除
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "tests").mkdir(parents=True, exist_ok=True)
        (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
        (root / "tests" / "test_alpha.py").write_text(
            "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n",
            encoding="utf-8",
        )
        cmd_a = "{python} -m unittest tests.test_alpha.T.test_ok"
        p1 = align_fx._prd_doc(
            1,
            [{"req_id": "REQ-01", "statement": "空账本门", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]}],
            [{"ac_id": "AC-01", "criterion": "验一", "verify": {"kind": "command", "cmd": cmd_a, "expect_exit": 0}}],
        )
        h1 = prd_hash(p1)
        d1 = prd_digest(p1.get("requirements"), p1.get("acceptance"))
        support.write_prd_block(root, p1)
        prd_registry.write_artifact(root, p1, h1, d1)
        prd_registry.append_registry(root, {
            "prd_id": "PRD-0001", "revision": 1, "prd_hash": h1, "digest": d1, "at": FIXED_AT,
        })
        align_fx._seed_plan(root, {"REQ-01": "M1"}, [{"id": "M1", "after": []}])
        a1 = _build_minimal_v4_arch(
            root, revision=1, prd_pin={"id": "PRD-0001", "rev": 1, "hash": h1},
            components=[{"id": "core", "req_refs": ["REQ-01"], "rejects": ["禁越层"]}],
            modules=[{"id": "alpha", "component": "core", "layer": "domain", "status": "existing"}],
        )
        arch_path = _write_v4_arch_md(root, a1)
        case.assertFalse((root / "ledger").exists(), "F9_ledger_empty 初始态不应存在 ledger 目录")

        def probe_ledger_empty() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            for c in _probe_cli_text(
                ["{python}", "-m", "codist.plan", "--check", "--root", str(root)],
                point="codist.plan --check",
                allowed_exit_codes=(0, 2, 3),
                exit_code_requires={3: {"E_LEDGER_EMPTY"}, 2: {"E_PROGRESS_MISSING", "E_PROGRESS_STALE"}},
            ):
                if c == "E_LEDGER_EMPTY":
                    out[c].add("codist.plan --check")
            return out

        sub_results.append(
            _prove_transition(
                case, family="F9_ledger_empty", root=root, expected_codes={"E_LEDGER_EMPTY"},
                probe=probe_ledger_empty,
                steps=[
                    TransitionStep(
                        kind="remedy_cli", label="arch register (seed first ledger event)",
                        action=_render_remedy(gr.STATE_GATES, "E_LEDGER_EMPTY", {"root": str(root), "arch_file": str(arch_path)})[0],
                        codes=("E_LEDGER_EMPTY",), cmd_refs=(("E_LEDGER_EMPTY", "remedy", 0),),
                    ),
                ],
                blocked_points=blocked_points, coverage=coverage,
            )
        )

    # F9a/b/c: E_DRAWING_NOT_ACTIVE + E_PROGRESS_MISSING + E_PROGRESS_STALE
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        align_fx._seed_two_pair_repo(root)

        def probe_act() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            try:
                activation.require_active(root, "DRW-0001", 1)
            except activation.ActivationError as exc:
                if exc.code in gr.STATE_GATES:
                    out[exc.code].add("activation.require_active")
            return out

        sub_results.append(
            _prove_transition(
                case, family="F9a_activate", root=root, expected_codes={"E_DRAWING_NOT_ACTIVE"},
                probe=probe_act,
                steps=[
                    TransitionStep(
                        kind="remedy_cli", label="dispatch activate",
                        action=_render_remedy(
                            gr.STATE_GATES, "E_DRAWING_NOT_ACTIVE",
                            {"drawing_id": "DRW-0001", "drawing_rev": "1", "at": FIXED_AT, "root": str(root)},
                        )[0],
                        codes=("E_DRAWING_NOT_ACTIVE",), cmd_refs=(("E_DRAWING_NOT_ACTIVE", "remedy", 0),),
                    ),
                ],
                blocked_points=blocked_points, coverage=coverage,
            )
        )

        def probe_prog() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            for c in _probe_cli_text(
                ["{python}", "-m", "codist.plan", "--check", "--root", str(root)],
                point="codist.plan --check",
            ):
                if c in gr.STATE_GATES:
                    out[c].add("codist.plan --check")
            return out

        sub_results.append(
            _prove_transition(
                case, family="F9b_progress_missing", root=root, expected_codes={"E_PROGRESS_MISSING"},
                probe=probe_prog,
                steps=[
                    TransitionStep(
                        kind="remedy_cli", label="plan --write",
                        action=_render_remedy(gr.STATE_GATES, "E_PROGRESS_MISSING", {"root": str(root)})[0],
                        codes=("E_PROGRESS_MISSING",), cmd_refs=(("E_PROGRESS_MISSING", "remedy", 0),),
                    ),
                    TransitionStep(
                        kind="verify_cli", label="plan --check (E_PROGRESS_MISSING)",
                        action=_render_verify(gr.STATE_GATES, "E_PROGRESS_MISSING", {"root": str(root)})[0],
                        codes=("E_PROGRESS_MISSING",), cmd_refs=(("E_PROGRESS_MISSING", "verify", 0),),
                    ),
                ],
                blocked_points=blocked_points, coverage=coverage,
            )
        )

        align_fx._accept_task(root, "DRW-0001", "T01")
        sub_results.append(
            _prove_transition(
                case, family="F9c_progress_stale", root=root, expected_codes={"E_PROGRESS_STALE"},
                probe=probe_prog,
                steps=[
                    TransitionStep(
                        kind="remedy_cli", label="plan --write (refresh)",
                        action=_render_remedy(gr.STATE_GATES, "E_PROGRESS_STALE", {"root": str(root)})[0],
                        codes=("E_PROGRESS_STALE",), cmd_refs=(("E_PROGRESS_STALE", "remedy", 0),),
                    ),
                    TransitionStep(
                        kind="verify_cli", label="plan --check (E_PROGRESS_STALE)",
                        action=_render_verify(gr.STATE_GATES, "E_PROGRESS_STALE", {"root": str(root)})[0],
                        codes=("E_PROGRESS_STALE",), cmd_refs=(("E_PROGRESS_STALE", "verify", 0),),
                    ),
                ],
                blocked_points=blocked_points, coverage=coverage,
            )
        )

    # F9d/F9e: E_MS_ARCH_HOLD & E_MS_ARCH_STALE（P2-1：阻塞态显式跑真实 CLI confirm 并同时准确标注函数点位）
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        env = align_fx._seed_two_pair_repo(root)
        ms_draft = _write_milestones_draft(root, env["p2"], env["pin_a5"], {"REQ-01": "M1", "REQ-02": "M2"}, placeholder_rev=1)
        defenses_path = _write_defenses_file(root, env["base_pair"], env["head_pair"])

        def probe_ms() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            block, _f = milestones.parse_document(ms_draft.read_text(encoding="utf-8"))
            if not isinstance(block, dict):
                raise ProbeError("milestones draft 解析失败")
            ev_now = Ledger(root).verified_events()
            arch_fs, _gate = milestones.arch_gate_report(block, root, ev_now, now=FIXED_AT)
            for item in arch_fs:
                if item.get("code") in gr.STATE_GATES:
                    out[item["code"]].add("milestones.arch_gate_report")
            return out

        # P2-1：F9d 阻塞态真实 CLI 观测
        blk_codes_d = _probe_cli_json(
            ["{python}", "-m", "codist.milestones", "--root", str(root), "confirm", str(ms_draft), "--now", FIXED_AT, "--json"],
            point="codist.milestones confirm",
            allowed_exit_codes=(2,),
        )
        case.assertIn("E_MS_ARCH_HOLD", blk_codes_d)
        blocked_points["E_MS_ARCH_HOLD"].add("codist.milestones confirm")

        f9d_cmds = _render_remedy(
            gr.STATE_GATES, "E_MS_ARCH_HOLD",
            {
                "root": str(root), "prd_rev": "2", "arch_rev": "5", "milestone": "M1",
                "summary": "F9 里程碑确认前补录 impact@2", "rationale": "minor 不自锁 confirm",
                "at": FIXED_AT, "now": FIXED_AT, "defenses": str(defenses_path), "milestones_file": str(ms_draft),
            },
        )
        sub_results.append(
            _prove_transition(
                case, family="F9d_ms_arch_hold", root=root, expected_codes={"E_MS_ARCH_HOLD"},
                probe=probe_ms,
                steps=[
                    TransitionStep(
                        kind="remedy_cli", label="impact_cone record (minor)",
                        action=f9d_cmds[0], codes=("E_MS_ARCH_HOLD",), cmd_refs=(("E_MS_ARCH_HOLD", "remedy", 0),),
                    ),
                    TransitionStep(
                        kind="remedy_cli", label="milestones confirm (rev5)",
                        action=f9d_cmds[1], codes=("E_MS_ARCH_HOLD",), cmd_refs=(("E_MS_ARCH_HOLD", "remedy", 1),),
                    ),
                ],
                blocked_points=blocked_points, coverage=coverage,
            )
        )

        # F9e: E_MS_ARCH_STALE
        a6 = copy.deepcopy(env["a5"])
        a6["revision"] = 6
        inst_a6 = support.append_arch(root, a6)
        pin_a6 = {"arch_id": "ARCH-0001", "revision": 6, "hash": inst_a6["digest"]}
        support.write_impact(root, prd_rev=2, arch_rev=6, level="none")

        # P2-1：F9e 阻塞态真实 CLI 观测
        blk_codes_e = _probe_cli_json(
            ["{python}", "-m", "codist.milestones", "--root", str(root), "confirm", str(ms_draft), "--now", FIXED_AT, "--json"],
            point="codist.milestones confirm",
            allowed_exit_codes=(2,),
        )
        case.assertIn("E_MS_ARCH_STALE", blk_codes_e)
        blocked_points["E_MS_ARCH_STALE"].add("codist.milestones confirm")

        sub_results.append(
            _prove_transition(
                case, family="F9e_ms_arch_stale", root=root, expected_codes={"E_MS_ARCH_STALE"},
                probe=probe_ms,
                steps=[
                    TransitionStep(
                        kind="state_change", label="repin_milestones_draft_to_latest_arch",
                        action=lambda: _write_milestones_draft(root, env["p2"], pin_a6, {"REQ-01": "M1", "REQ-02": "M2"}, placeholder_rev=2),
                        codes=("E_MS_ARCH_STALE",),
                        state_refs=(("E_MS_ARCH_STALE", "repin_milestones_draft_to_latest_arch"),),
                    ),
                    TransitionStep(
                        kind="remedy_cli", label="milestones confirm (rev6)",
                        action=_render_remedy(
                            gr.STATE_GATES, "E_MS_ARCH_STALE",
                            {"root": str(root), "milestones_file": str(ms_draft), "now": FIXED_AT},
                        )[0],
                        codes=("E_MS_ARCH_STALE",), cmd_refs=(("E_MS_ARCH_STALE", "remedy", 0),),
                    ),
                ],
                blocked_points=blocked_points, coverage=coverage,
            )
        )

    return {
        "family": "F9",
        "triggered": sorted({c for s in sub_results for c in s["triggered"]}),
        "sub_transitions": sub_results,
        "final_active": [],
        "override_count": sum(s["override_count"] for s in sub_results),
    }


def run_liveness_report(case: unittest.TestCase) -> dict[str, Any]:
    """执行完整全码扫描、三分类核验与 F1–F9 跃迁证明，返回可复核结构化报告。"""
    scanned = scan_emitted_codes()
    state_set = set(gr.STATE_GATES)
    corrupt_set = set(gr.CORRUPT_ENV)
    edit_list = load_edit_candidate()
    edit_set = set(edit_list)

    # 1) AST 全码扫描不以 KNOWN_REJECT_CODES 为全集，且覆盖消息前缀拒绝码
    case.assertIn("E_ARCH_PRD_NOT_LATEST", scanned)
    case.assertNotIn("E_ARCH_PRD_NOT_LATEST", code_registry.KNOWN_REJECT_CODES)
    case.assertIn("E_FAIL_ON_UNKNOWN", scanned)
    case.assertIn("E_FAIL_ON_EMPTY", scanned)
    case.assertIn("E_PLACEHOLDER_MISSING", state_set)
    case.assertTrue(any(c.startswith("BLOCK_") for c in scanned))

    # 2) 三分类严格互斥且并集等于 AST 扫描全集（纯集合运算，不写死数字）
    case.assertEqual(edit_list, sorted(edit_set), f"{EMITTED_CODES_FIXTURE.name} 必须严格排序且无重复")
    case.assertTrue(state_set.isdisjoint(corrupt_set), f"STATE_GATES 与 CORRUPT_ENV 重叠：{sorted(state_set & corrupt_set)}")
    case.assertTrue(state_set.isdisjoint(edit_set), f"STATE_GATES 与 EDIT_CANDIDATE 重叠：{sorted(state_set & edit_set)}")
    case.assertTrue(corrupt_set.isdisjoint(edit_set), f"CORRUPT_ENV 与 EDIT_CANDIDATE 重叠：{sorted(corrupt_set & edit_set)}")
    union = state_set | corrupt_set | edit_set
    case.assertEqual(
        scanned, union,
        f"未分类码：{sorted(scanned - union)}；多余码：{sorted(union - scanned)}",
    )

    # 校验分类表条目形状
    for code, meta in gr.STATE_GATES.items():
        case.assertIsInstance(meta.get("scenario"), str)
        case.assertTrue(meta["scenario"].strip(), code)
        case.assertIsInstance(meta.get("human_decision_only"), bool, code)
        case.assertIsInstance(meta.get("state_changes"), list, code)
        case.assertIsInstance(meta.get("remedy"), list, code)
        case.assertIsInstance(meta.get("verify"), list, code)
        if code.startswith("BLOCK_"):
            case.assertTrue(meta["human_decision_only"], f"{code} 必须标 human_decision_only=True")
            case.assertTrue(meta["remedy"], f"{code} 人工裁决条目必须声明可执行的操作员决定命令")
        case.assertTrue(
            bool(meta["remedy"]) or bool(meta["verify"]),
            f"{code} 必须声明至少一条可执行 CLI（remedy 或 verify）",
        )
        for cmd in meta["remedy"] + meta["verify"]:
            case.assertTrue(isinstance(cmd, list) and cmd, code)
    for code, meta in gr.CORRUPT_ENV.items():
        case.assertIsInstance(meta.get("remedy"), list, code)
        case.assertIsInstance(meta.get("verify"), list, code)
        case.assertTrue(bool(meta["remedy"]) or bool(meta["verify"]), code)

    # 3) F1–F9 可执行跃迁证明
    blocked_points: dict[str, set[str]] = defaultdict(set)
    coverage = _new_coverage_tracker()
    families = [
        _run_f1(case, blocked_points, coverage),
        _run_f2(case, blocked_points, coverage),
        _run_f3(case, blocked_points, coverage),
        _run_f4(case, blocked_points, coverage),
        _run_f5(case, blocked_points, coverage),
        _run_f6(case, blocked_points, coverage),
        _run_f7(case, blocked_points, coverage),
        _run_f8(case, blocked_points, coverage),
        _run_f9(case, blocked_points, coverage),
    ]

    # 4) 覆盖断言：每个非 human_decision_only 码都被触发、且其声明的每条 remedy / verify / state_change 均已实跑
    by_family = {f["family"]: set(f["triggered"]) for f in families}
    expected_exec = {c for c, m in gr.STATE_GATES.items() if not m["human_decision_only"]}
    triggered_exec = set(blocked_points) & expected_exec
    case.assertEqual(
        triggered_exec, expected_exec,
        f"以下非 human_decision_only 状态码未被任何场景族真实触发：{sorted(expected_exec - triggered_exec)}",
    )
    for code in sorted(expected_exec):
        case.assertTrue(blocked_points[code], f"{code} 缺少运行时记录的 blocked_points")
        declared_fam = gr.STATE_GATES[code]["scenario"]
        case.assertIn(
            code, by_family.get(declared_fam, set()),
            f"{code} 声明归属场景族 {declared_fam}，但该族未真实触发它（实际：{sorted(by_family.get(declared_fam, set()))}）",
        )
        expected_rem = set(range(len(gr.STATE_GATES[code]["remedy"])))
        expected_ver = set(range(len(gr.STATE_GATES[code]["verify"])))
        expected_alt_rem = set(range(len(gr.STATE_GATES[code]["alt_remedy"])))
        expected_chg = set(gr.STATE_GATES[code]["state_changes"])
        expected_alt_chg = set(gr.STATE_GATES[code]["alt_state_changes"])
        case.assertEqual(
            coverage["remedy"][code], expected_rem,
            f"{code} 的 remedy 命令未逐条实跑：expected={sorted(expected_rem)} actual={sorted(coverage['remedy'][code])}",
        )
        case.assertEqual(
            coverage["verify"][code], expected_ver,
            f"{code} 的 verify 命令未逐条实跑：expected={sorted(expected_ver)} actual={sorted(coverage['verify'][code])}",
        )
        case.assertEqual(
            coverage["alt_remedy"][code], expected_alt_rem,
            f"{code} 的 alt_remedy 命令未逐条实跑：expected={sorted(expected_alt_rem)} actual={sorted(coverage['alt_remedy'][code])}",
        )
        case.assertEqual(
            coverage["state_changes"][code], expected_chg,
            f"{code} 的 state_changes 未逐条核对：expected={sorted(expected_chg)} actual={sorted(coverage['state_changes'][code])}",
        )
        case.assertEqual(
            coverage["alt_state_changes"][code], expected_alt_chg,
            f"{code} 的 alt_state_changes 未逐条核对：expected={sorted(expected_alt_chg)} actual={sorted(coverage['alt_state_changes'][code])}",
        )

    return {
        "counts": {
            "scanned": len(scanned),
            "state_gates": len(state_set),
            "state_gates_human_only": sum(1 for m in gr.STATE_GATES.values() if m["human_decision_only"]),
            "state_gates_executable": len(expected_exec),
            "corrupt_env": len(corrupt_set),
            "edit_candidate": len(edit_set),
        },
        "blocked_points": {k: sorted(v) for k, v in sorted(blocked_points.items())},
        "families": families,
    }


class GateLiveness(unittest.TestCase):
    """AC-181/c5：全码 AST 扫描、三分类冻结与 F1–F9 零 override 跃迁证明。"""

    def test_c5(self) -> None:
        report = run_liveness_report(self)
        self.assertEqual(sum(f["override_count"] for f in report["families"]), 0)

    def test_scanner_catches_unclassified_fake_code(self) -> None:
        """终验抽检回归：临时注入未分类 finding('E_FAKE', ...) 或条件表达式码必被扫描捕获且破坏三分类。"""
        with tempfile.TemporaryDirectory() as tmp:
            fake_src = Path(tmp) / "fake_mod.py"
            fake_src.write_text(
                'def probe(flag):\n'
                '    c = "E_FAKE_COND" if flag else "W_FAKE_WARN"\n'
                '    return finding("E_FAKE", "/x", c), "BLOCK_FAKE_CAP", "E_RUBRIC_"\n',
                encoding="utf-8",
                newline="\n",
            )
            scanned = scan_emitted_codes(Path(tmp))
            self.assertEqual(scanned, {"E_FAKE", "E_FAKE_COND", "W_FAKE_WARN", "BLOCK_FAKE_CAP"})
            classified = set(STATE_GATES) | set(CORRUPT_ENV) | set(load_edit_candidate())
            self.assertTrue(scanned - classified, "注入未分类码必须与三分类并集产生非空差集")

    def test_scanner_catches_message_prefixed_codes(self) -> None:
        """P1-1 回归：消息开头 ``CODE:`` 与 f-string 前缀拒绝码必被扫描捕获，且真实 CLI 拒码在全集内。"""
        with tempfile.TemporaryDirectory() as tmp:
            fake_src = Path(tmp) / "prefix_mod.py"
            fake_src.write_text(
                '"""E_DOC_ONLY: docstring 不应被误报"""\n'
                'def reject(x):\n'
                '    a = "E_FAKE_PREFIX: static error"\n'
                '    b = f"E_FAKE_FSTR: bad {x}"\n'
                '    return a, b\n',
                encoding="utf-8",
                newline="\n",
            )
            scanned = scan_emitted_codes(Path(tmp))
            self.assertEqual(scanned, {"E_FAKE_PREFIX", "E_FAKE_FSTR"})

        real_scanned = scan_emitted_codes()
        for code in ("E_FAIL_ON_UNKNOWN", "E_FAIL_ON_EMPTY", "E_INPUT", "E_LEDGER_EMPTY", "BLOCK_ROUTE_MISMATCH"):
            self.assertIn(code, real_scanned)
        # 实跑 P1-1 反例 CLI：codist.prd check --fail-on E_MADE_UP 产出 E_FAIL_ON_UNKNOWN
        rc, _so, se = _run_cli(["{python}", "-m", "codist.prd", "check", "prd/PRD-0001.md", "--fail-on", "E_MADE_UP"])
        self.assertEqual(rc, 2)
        self.assertTrue(se.splitlines()[0].startswith("E_FAIL_ON_UNKNOWN:"), se)
        self.assertIn("E_FAIL_ON_UNKNOWN", real_scanned)

    def test_probe_rejects_unparseable_or_input_error_output(self) -> None:
        """P1-5 回归：E_INPUT(exit 3)、空 stdout、坏 JSON 必须抛 ProbeError，绝不静默返回空集。"""
        with self.assertRaises(ProbeError):
            _probe_cli_json_result(3, "", "E_INPUT: missing file", point="codist.drawing check")
        with self.assertRaises(ProbeError):
            _probe_cli_json_result(2, "", "", point="codist.drawing check")
        with self.assertRaises(ProbeError):
            _probe_cli_json_result(2, "{invalid json", "", point="codist.drawing check")
        with self.assertRaises(ProbeError):
            _probe_cli_json_result(0, "", "", point="codist.drawing check")
        with self.assertRaises(ProbeError):
            _probe_cli_json_result(0, "not-json", "", point="codist.drawing check")
        with self.assertRaises(ProbeError):
            _probe_cli_text_result(3, "", "E_INPUT: bad path", point="codist.portability check")
        with self.assertRaises(ProbeError):
            _probe_cli_text_result(2, "failed without code", "", point="codist.portability check")
        # P1-5 r2 精确反例：F9 空账本探针允许退出码 3 时，3 + E_INPUT 必须抛 ProbeError，仅 3 + E_LEDGER_EMPTY 放行
        f9_req = {3: {"E_LEDGER_EMPTY"}, 2: {"E_PROGRESS_MISSING", "E_PROGRESS_STALE"}}
        with self.assertRaises(ProbeError):
            _probe_cli_text_result(
                3, "", "E_INPUT: missing file", point="codist.plan --check",
                allowed_exit_codes=(0, 2, 3), exit_code_requires=f9_req,
            )
        self.assertEqual(
            _probe_cli_text_result(
                3, "", "E_LEDGER_EMPTY: 生成进度所需的输入还没就位：账本没有事件",
                point="codist.plan --check", allowed_exit_codes=(0, 2, 3), exit_code_requires=f9_req,
            ),
            {"E_LEDGER_EMPTY"},
        )

    def test_corrupted_remedy_argv_is_detected(self) -> None:
        """P1-4 回归：无效 argv 与未绑定声明的步骤（空 state_refs / 空 cmd_refs）均必须直接失败。"""
        for target_code in ("E_ARCH_CLOCK_READ", "E_RUN_DEBT_EXPIRED"):
            with self.subTest(code=target_code):
                tampered = copy.deepcopy(STATE_GATES)
                tampered[target_code]["verify"][0].append("--bogus-p1-4-flag")
                with mock.patch.object(gr, "STATE_GATES", tampered):
                    with self.assertRaises(AssertionError):
                        _run_f6(self, defaultdict(set), _new_coverage_tracker())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(AssertionError):
                _prove_transition(
                    self, family="unbound_state_test", root=root, expected_codes=set(),
                    probe=lambda: {},
                    steps=[TransitionStep(kind="state_change", label="unbound", action=lambda: None, codes=("E_IMPACT_HOLD",), state_refs=())],
                    blocked_points=defaultdict(set), coverage=_new_coverage_tracker(),
                )
            with self.assertRaises(AssertionError):
                _prove_transition(
                    self, family="unbound_cli_test", root=root, expected_codes=set(),
                    probe=lambda: {},
                    steps=[TransitionStep(kind="remedy_cli", label="unbound", action=["{python}", "-c", "pass"], codes=("E_IMPACT_HOLD",), cmd_refs=())],
                    blocked_points=defaultdict(set), coverage=_new_coverage_tracker(),
                )

    def test_human_decision_remedies_are_executable_not_readonly_diagnostics(self) -> None:
        """9 条 human_decision_only 人工裁决条目全部声明真实可执行操作员命令且实跑退 0。"""
        human_codes = sorted(c for c, m in STATE_GATES.items() if m["human_decision_only"])
        self.assertEqual(len(human_codes), 9)
        for code in human_codes:
            for cmd in STATE_GATES[code]["remedy"]:
                joined = " ".join(cmd)
                self.assertNotIn("codist.flow check", joined, f"{code} 不得把只读诊断当 remedy")
                self.assertNotIn("codist.ledger verify", joined, f"{code} remedy 必须是可执行变更命令而非只读 verify")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = align_fx._seed_two_pair_repo(root, accept_d1_t1=True)
            # 1) BLOCK_CONFIRM_REQUIRED: doctor --rules --confirmed
            (root / "AGENTS.md").write_text("# temp repo\n", encoding="utf-8", newline="\n")
            rc, so, se = _run_cli(_render_remedy(STATE_GATES, "BLOCK_CONFIRM_REQUIRED", {"root": str(root)})[0])
            self.assertEqual(rc, 0, f"BLOCK_CONFIRM_REQUIRED:\n{so}\n{se}")

            # 2) BLOCK_REVIEW_WAIVER & BLOCK_VERDICT_CONFLICT: review waive（全部必填参数）
            waive_params = {
                "root": str(root), "artifact_type": "arch", "artifact_id": "ARCH-0001", "revision": "5",
                "expires_at": "2026-12-31T23:59:59+08:00",
                "authorization": "operator@2026-11-22:waive-p1-3",
                "reason": "操作员裁决豁免", "at": FIXED_AT,
            }
            for code in ("BLOCK_REVIEW_WAIVER", "BLOCK_VERDICT_CONFLICT"):
                rc, so, se = _run_cli(_render_remedy(STATE_GATES, code, waive_params)[0])
                self.assertEqual(rc, 0, f"{code}:\n{so}\n{se}")
            waived_evs = [ev for ev in Ledger(root).verified_events() if ev.get("type") == "review.waived"]
            self.assertTrue(waived_evs, "BLOCK_REVIEW_WAIVER 必须真实写入 review.waived 事件")

            # 3) BLOCK_AMEND_BUDGET: drawing close；4) BLOCK_AUTH_REQUIRED: drawing reopen
            d1_md = root / "drawings" / "DRW-0001.md"
            close_params = {
                "drawing_file": str(d1_md), "reason": "预算到顶收口旧图",
                "capability_ref": "operator@2026-11-22:close-budget", "scope": "T01", "root": str(root),
            }
            rc, so, se = _run_cli(_render_remedy(STATE_GATES, "BLOCK_AMEND_BUDGET", close_params)[0])
            self.assertEqual(rc, 0, f"BLOCK_AMEND_BUDGET:\n{so}\n{se}")
            reopen_params = {
                "drawing_file": str(d1_md), "reason": "操作员授权重开",
                "capability_ref": "operator@2026-11-22:reopen-auth", "scope": "T01", "root": str(root),
            }
            rc, so, se = _run_cli(_render_remedy(STATE_GATES, "BLOCK_AUTH_REQUIRED", reopen_params)[0])
            self.assertEqual(rc, 0, f"BLOCK_AUTH_REQUIRED:\n{so}\n{se}")

            # 5) BLOCK_SCOPE_CHANGE: drawing amend --reason scope（在已记录合规 impact@2 后扩 scope）
            align_fx._write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], milestones_aff=[])
            p3_extra = copy.deepcopy(env["p2"])
            p3_extra["revision"] = 3
            p3_extra["requirements"].append(
                {"req_id": "REQ-03", "statement": "扩范围新条款", "origin": "user", "acceptance": ["AC-03"], "source_refs": ["codist/d#03"]}
            )
            p3_extra["acceptance"].append(
                {"ac_id": "AC-03", "criterion": "扩范围验三", "verify": {"kind": "command", "cmd": "{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok", "expect_exit": 0}}
            )
            align_fx._register_prd(root, p3_extra)
            a6 = copy.deepcopy(env["a5"])
            a6["revision"] = 6
            a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": prd_hash(p3_extra)}
            a6["components"][0]["req_refs"] = sorted(set(a6["components"][0]["req_refs"]) | {"REQ-03"})
            inst_a6 = support.append_arch(root, a6)
            pin_a6 = {"arch_id": "ARCH-0001", "revision": 6, "hash": inst_a6["digest"]}
            support.write_impact(root, prd_rev=3, arch_rev=6, level="none")
            d2_scope = align_fx._add_task_to_drawing(
                env["d2"], p3_extra, pin_a6, task_id="T02", kind="build",
                req_refs=["REQ-03"], ac_refs=["AC-03"],
                ac_cmd="{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok",
                test_file="tests/test_alpha_v1.py", module="beta", symbol="run_extra",
            )
            d2_scope["scope"]["req_refs"] = sorted(set(d2_scope["scope"]["req_refs"]) | {"REQ-03"})
            d2_scope["scope"]["ac_refs"] = sorted(set(d2_scope["scope"]["ac_refs"]) | {"AC-03"})
            d2_scope = align_fx._resign(d2_scope)
            support.write_placeholder(root, kind="drawing", artifact_id="DRW-0002", revision=2, digest=drawing_hash(d2_scope))
            d2_cand = align_fx._write_candidate(root, d2_scope)
            rc, so, se = _run_cli(_render_remedy(STATE_GATES, "BLOCK_SCOPE_CHANGE", {"of_rev": "1", "drawing_file": str(d2_cand), "root": str(root)})[0])
            self.assertEqual(rc, 0, f"BLOCK_SCOPE_CHANGE:\n{so}\n{se}")

            # 6) BLOCK_REQUIREMENT_CONFLICT: 独立隔离根中已有旧 confirmation 后冲突解决重签 prd confirm --by operator --authorized-by ... --resign
            with tempfile.TemporaryDirectory() as prd_tmp:
                prd_root = Path(prd_tmp)
                (prd_root / "tests").mkdir(parents=True, exist_ok=True)
                (prd_root / "tests" / "__init__.py").write_text("", encoding="utf-8")
                (prd_root / "tests" / "test_alpha_v1.py").write_text(
                    "import unittest\nclass AlphaV1(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n",
                    encoding="utf-8",
                )
                prd_doc = copy.deepcopy(p3_extra)
                prd_doc["goal"] = "解决需求冲突后重签"
                prd_doc["out_of_scope"] = [{"item": "不做 GUI", "reason": "CLI 工具"}]
                support.write_prd_block(prd_root, prd_doc)
                prd_file = prd_root / "prd" / "PRD-0001.md"
                rc_init_cf, so_icf, se_icf = _run_cli(["{python}", "-m", "codist.prd", "confirm", str(prd_file), "--at", FIXED_AT, "--root", str(prd_root)])
                self.assertEqual(rc_init_cf, 0, f"seed initial prd confirm:\n{so_icf}\n{se_icf}")
                req_conflict_params = {
                    "prd_file": str(prd_file),
                    "authorization": "operator@2026-11-22:resolve-conflict",
                    "at": FIXED_AT, "root": str(prd_root),
                }
                rc, so, se = _run_cli(_render_remedy(STATE_GATES, "BLOCK_REQUIREMENT_CONFLICT", req_conflict_params)[0])
                self.assertEqual(rc, 0, f"BLOCK_REQUIREMENT_CONFLICT remedy:\n{so}\n{se}")
                rc, so, se = _run_cli(_render_verify(STATE_GATES, "BLOCK_REQUIREMENT_CONFLICT", req_conflict_params)[0])
                self.assertEqual(rc, 0, f"BLOCK_REQUIREMENT_CONFLICT verify:\n{so}\n{se}")

            # 7) BLOCK_LEDGER_UNRECOVERABLE: ledger recover + verify --full
            rc, so, se = _run_cli(_render_remedy(STATE_GATES, "BLOCK_LEDGER_UNRECOVERABLE", {"root": str(root)})[0])
            self.assertEqual(rc, 0, f"BLOCK_LEDGER_UNRECOVERABLE remedy:\n{so}\n{se}")
            rc, so, se = _run_cli(_render_verify(STATE_GATES, "BLOCK_LEDGER_UNRECOVERABLE", {"root": str(root)})[0])
            self.assertEqual(rc, 0, f"BLOCK_LEDGER_UNRECOVERABLE verify:\n{so}\n{se}")


        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            candidate = c_support.repair_candidate(c_support.build_root(root))
            Ledger(root).append(
                "task.accepted", {"role": "supervisor", "id": "sup"},
                {"kind": "task", "id": "DRW-9002/T01", "rev": 1},
                {"drawing_id": "DRW-9002", "task_id": "T01"},
            )
            accepted = next(task for task in candidate["tasks"] if task["task_id"] == "T01")
            accepted["deliverables"][0]["shape"] += "；明确返回值约束"
            path = c_support.write_candidate(root, c_support.resign(candidate))
            code = "E_AMEND_DROPS_ACCEPTED"
            [remedy] = _render_remedy(STATE_GATES, code, {
                "drawing_file": str(path), "of_rev": "1", "reason": "repair", "root": str(root),
            })
            rc, so, se = _run_cli([arg for arg in remedy if arg != "--ack-drop-accepted"] + ["--json"])
            self.assertEqual(rc, 2, (code, so, se))
            self.assertEqual(_parse_json_codes(so), {code})
            rc, so, se = _run_cli(remedy)
            self.assertEqual(rc, 0, (code, so, se))
            self.assertEqual(so.splitlines(), ["dropped=T01"])
            self.assertTrue((root / "drawings" / "DRW-9002.rev2.json").is_file())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
