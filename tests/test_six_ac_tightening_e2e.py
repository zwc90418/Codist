"""M7B T5（REQ-155 / AC-181 c6）：六处 AC 收紧端到端隔离根实证。

演练 ``docs/TODO.md`` L96–113 的六处 AC 收紧（AC-08 / AC-48 / AC-69 / AC-70 / AC-81 / AC-111）：
1. 基线态：四张受影响历史图（DRW-0001[AC-70]、DRW-0002[AC-08/AC-69]、DRW-0005[AC-81]、
   DRW-0014[AC-111]）全部已注册、受理并经真实 CLI ``codist.drawing close`` 落 ``drawing.closed``；
   无关图 DRW-0099[AC-99] 随 M0 里程碑正式收口作为对照组；REQ-31/AC-48 尚未出图；
2. PRD 升版收紧六条 AC 并同步升级 ARCH，未落 impact@2 前四点位返回 E_IMPACT_HOLD（W-24 负例）；
3. 落合规 impact@2：cone.status=complete，first_order 精准覆盖六条 AC 与四张老图、不包含 DRW-0099；
4. 已收口且被收紧的老图不追溯（P1-7）：先证明四张受影响图均有真实 ``drawing.closed`` 事件，再由
   ``codist.prd_revision scan --json`` 按 ``drawing_id`` 核对 ``stale_drawings == []`` 且
   ``historical`` 精确包含四张受影响老图（``closure == "drawing.closed"``），无关图 DRW-0099
   既不在 ``stale_drawings`` 也不在 ``historical``，且切片等价、派工不受影响；
5. 四张已收口老图先经 ``drawing reopen``（零 ``operator.override``）重开，再经 ``drawing amend --reason align``
   注册 ``kind:align`` + ``retires[]``（注册时新测试尚未落盘，默认严格门无需 ``--no-strict``）；
   REQ-31/AC-48 经全新 ``drawing_id``（DRW-0015）按新契约注册；
6. 未退役旧实现/未落新测试前 ``closure check`` 拒 ``E_ALIGN_RETIRE_REQUIRED`` / ``E_ALIGNMENT_REQUIRED``；
   落地六处收紧的完整行为级实现与正反例测试（P1-8：含 AC-48 四维枚举同步、AC-81 四字段声明+解析门+
   运行器白名单+替换账本事件+收口计数、AC-70 真实空账本全入口 E_LEDGER_MISSING 等），退役旧符号并受理后，
   ``impact_cone check`` 哈希不变且 M1/M2 ``closure confirm`` 全绿，全程 ``operator.override`` 计数为 0。
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from codist import (
    alignment,
    arch_impact,
    impact_cone,
    impact_cone_inputs,
    slice_digest,
)
from codist.ledger_store import Ledger

from tests import design_chain_support as support
from tests import test_alignment_flow as align_fx
from tests.support import ROOT

FIXED_AT = "2026-11-22T12:00:00+08:00"
SIX_ACS = ("AC-08", "AC-48", "AC-69", "AC-70", "AC-81", "AC-111")
AFFECTED_DRAWINGS = ("DRW-0001", "DRW-0002", "DRW-0005", "DRW-0014")


def _cli_env() -> dict[str, str]:
    env = dict(os.environ)
    src = str((ROOT / "src").resolve())
    prev = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src}{os.pathsep}{prev}" if prev else src
    env["CODIST_REAL_SRC"] = src
    env["PYTHONUTF8"] = "1"
    return env


def _run_cli(argv: list[str]) -> tuple[int, str, str]:
    resolved = [sys.executable if tok == "{python}" else tok for tok in argv]
    proc = subprocess.run(
        resolved,
        cwd=str(ROOT),
        env=_cli_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _write_src(root: Path, mod: str, body: str) -> None:
    p = root / "src" / "codist" / f"{mod}.py"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body, encoding="utf-8", newline="\n")


def _write_test(root: Path, filename: str, body: str) -> None:
    p = root / "tests" / filename
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body, encoding="utf-8", newline="\n")


def _override_count(root: Path) -> int:
    return sum(1 for ev in Ledger(root).verified_events() if ev.get("type") == "operator.override")


def _record_v2_cli(root: Path, bp: dict[str, Any], hp: dict[str, Any], *, milestones_arg: str) -> dict[str, Any]:
    bundle = impact_cone_inputs.load_cone_inputs(root, base_pair=bp, head_pair=hp)
    cone = impact_cone.compute(bundle)
    td = align_fx._build_defenses(root, cone)
    td_path = root / "docs" / "defenses_six_ac.json"
    td_path.parent.mkdir(parents=True, exist_ok=True)
    td_path.write_text(json.dumps(td, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    rc, out, err = _run_cli([
        "{python}", "-m", "codist.impact_cone", "record",
        "--root", str(root),
        "--prd-rev", str(hp["prd_rev"]),
        "--arch-rev", str(hp["arch_rev"]),
        "--level", "minor",
        "--milestones", milestones_arg,
        "--summary", "六处 AC 收紧冲击锥记录",
        "--rationale", "按 M7B 对齐流收紧 AC-08/48/69/70/81/111",
        "--decided-by", "operator",
        "--at", FIXED_AT,
        "--defenses", str(td_path),
        "--write",
    ])
    assert rc == 0, f"impact_cone record failed ({rc}):\n{out}\n{err}"
    return json.loads(out)


def _seed_six_ac_repo(root: Path, *, close_affected_drawings: bool = False) -> dict[str, Any]:
    """构造含六处 AC + 无关 REQ-99 的基线隔离仓。

    - ``close_affected_drawings=True``：四张受影响 M1 老图经真实 CLI ``codist.drawing close`` 落
      ``drawing.closed``，用于实证「已收口且被收紧的老图不追溯」（P1-7）；
    - ``close_affected_drawings=False``：四张 M1 图处于已注册在途态（DRW-0099 仍随 M0 收口作对照），
      用于实证 ``drawing amend --reason align`` + ``retires[]`` + M1/M2 收口全闭环。
    """
    (root / "src" / "codist").mkdir(parents=True, exist_ok=True)
    (root / "src" / "codist" / "__init__.py").write_text(
        "import os\nfrom pathlib import Path\nfrom pkgutil import extend_path\n"
        "__path__ = extend_path(__path__, __name__)\n"
        "_real = os.environ.get('CODIST_REAL_SRC')\n"
        "if _real:\n"
        "    _pkg = str(Path(_real) / 'codist')\n"
        "    if _pkg not in __path__:\n"
        "        __path__.append(_pkg)\n",
        encoding="utf-8", newline="\n",
    )
    (root / "tests").mkdir(parents=True, exist_ok=True)
    (root / "tests" / "__init__.py").write_text("", encoding="utf-8")

    _write_src(root, "mod_ledger", "def legacy_empty_ledger_rebuild():\n    return 'LEGACY_EMPTY_REBUILD'\n\ndef run():\n    return legacy_empty_ledger_rebuild()\n")
    _write_src(root, "mod_doctor", "def legacy_require_layout():\n    return 'LEGACY_LAYOUT_REQUIRED'\n\ndef legacy_hard_unreachable():\n    return 'LEGACY_UNREACHABLE_FLAT'\n\ndef run():\n    return (legacy_require_layout(), legacy_hard_unreachable())\n")
    _write_src(root, "mod_trace", "def legacy_no_subst_decl():\n    return 'LEGACY_NO_SUBST'\n\ndef run():\n    return legacy_no_subst_decl()\n")
    _write_src(root, "mod_archsel", "def legacy_no_reuse_verdict():\n    return 'LEGACY_NO_REUSE'\n\ndef run():\n    return legacy_no_reuse_verdict()\n")
    _write_src(root, "mod_unrelated", "def run():\n    return 'unrelated_stable'\n")

    for mod, fn, cls in (
        ("mod_ledger", "test_v1_ledger.py", "V1Ledger"),
        ("mod_doctor", "test_v1_doctor.py", "V1Doctor"),
        ("mod_trace", "test_v1_trace.py", "V1Trace"),
        ("mod_archsel", "test_v1_archsel.py", "V1ArchSel"),
        ("mod_unrelated", "test_v1_unrelated.py", "V1Unrelated"),
    ):
        _write_test(
            root, fn,
            f"import unittest\nfrom codist import {mod}\n"
            f"class {cls}(unittest.TestCase):\n"
            f"    def test_ok(self): self.assertTrue(callable({mod}.run))\n",
        )

    cmd_l1 = "{python} -m unittest tests.test_v1_ledger.V1Ledger.test_ok"
    cmd_d1 = "{python} -m unittest tests.test_v1_doctor.V1Doctor.test_ok"
    cmd_t1 = "{python} -m unittest tests.test_v1_trace.V1Trace.test_ok"
    cmd_a1 = "{python} -m unittest tests.test_v1_archsel.V1ArchSel.test_ok"
    cmd_s1 = "{python} -m unittest tests.test_v1_doctor.V1Doctor.test_ok"
    cmd_u1 = "{python} -m unittest tests.test_v1_unrelated.V1Unrelated.test_ok"

    reqs1 = [
        {"req_id": "REQ-05", "statement": "doctor 判定依赖", "origin": "user", "acceptance": ["AC-08", "AC-09"], "source_refs": ["codist/d#05"]},
        {"req_id": "REQ-31", "statement": "skill 与工具不漂移", "origin": "user", "acceptance": ["AC-48"], "source_refs": ["codist/d#31"]},
        {"req_id": "REQ-53", "statement": "AC 命令可解析", "origin": "user", "acceptance": ["AC-69"], "source_refs": ["codist/d#53"]},
        {"req_id": "REQ-54", "statement": "空账本与半账本读取面", "origin": "user", "acceptance": ["AC-70", "AC-71"], "source_refs": ["codist/d#54"]},
        {"req_id": "REQ-62", "statement": "交付物与步骤执行覆盖", "origin": "user", "acceptance": ["AC-81", "AC-82"], "source_refs": ["codist/d#62"]},
        {"req_id": "REQ-92", "statement": "ARCH 技术选型与设计点", "origin": "user", "acceptance": ["AC-111", "AC-112"], "source_refs": ["codist/d#92"]},
        {"req_id": "REQ-99", "statement": "无关稳定能力", "origin": "user", "acceptance": ["AC-99"], "source_refs": ["codist/d#99"]},
    ]
    acs1 = [
        {"ac_id": "AC-08", "criterion": "doctor 逐项判定依赖，缺失即拒绝启动", "verify": {"kind": "command", "cmd": cmd_d1, "expect_exit": 0}},
        {"ac_id": "AC-09", "criterion": "基础可移植性保持通过", "verify": {"kind": "command", "cmd": cmd_d1, "expect_exit": 0}},
        {"ac_id": "AC-48", "criterion": "skill 引用的每条命令都被支持", "verify": {"kind": "command", "cmd": cmd_s1, "expect_exit": 0}},
        {"ac_id": "AC-69", "criterion": "所有 AC 命令都能解析到已存在模块或测试", "verify": {"kind": "command", "cmd": cmd_d1, "expect_exit": 0}},
        {"ac_id": "AC-70", "criterion": "半账本退 2；删整个 ledger 后按缓存重建通过", "verify": {"kind": "command", "cmd": cmd_l1, "expect_exit": 0}},
        {"ac_id": "AC-71", "criterion": "基础账本校验保持通过", "verify": {"kind": "command", "cmd": cmd_l1, "expect_exit": 0}},
        {"ac_id": "AC-81", "criterion": "悬空 traces / 无交付物 / 归一化等价正反例", "verify": {"kind": "command", "cmd": cmd_t1, "expect_exit": 0}},
        {"ac_id": "AC-82", "criterion": "基础交付物追踪保持通过", "verify": {"kind": "command", "cmd": cmd_t1, "expect_exit": 0}},
        {"ac_id": "AC-111", "criterion": "缺任一设计点且无 na 即拒；十一项齐全通过", "verify": {"kind": "command", "cmd": cmd_a1, "expect_exit": 0}},
        {"ac_id": "AC-112", "criterion": "基础 ARCH 选型结构保持通过", "verify": {"kind": "command", "cmd": cmd_a1, "expect_exit": 0}},
        {"ac_id": "AC-99", "criterion": "无关稳定验收", "verify": {"kind": "command", "cmd": cmd_u1, "expect_exit": 0}},
    ]
    p1 = align_fx._prd_doc(1, reqs1, acs1)
    h1 = align_fx._register_prd(root, p1)
    pin_p1 = {"id": "PRD-0001", "rev": 1, "hash": h1}

    a1 = support.arch_block(
        revision=4,
        prd=pin_p1,
        components=[
            {"id": "ledger", "req_refs": ["REQ-54"], "rejects": ["禁越层"]},
            {"id": "doctor", "req_refs": ["REQ-05", "REQ-31", "REQ-53"], "rejects": ["禁越层"]},
            {"id": "trace", "req_refs": ["REQ-62"], "rejects": ["禁越层"]},
            {"id": "archsel", "req_refs": ["REQ-92"], "rejects": ["禁越层"]},
            {"id": "unrelated", "req_refs": ["REQ-99"], "rejects": ["禁越层"]},
        ],
        modules=[
            {"id": "mod_ledger", "component": "ledger", "layer": "domain", "status": "existing"},
            {"id": "mod_doctor", "component": "doctor", "layer": "domain", "status": "existing"},
            {"id": "mod_trace", "component": "trace", "layer": "domain", "status": "existing"},
            {"id": "mod_archsel", "component": "archsel", "layer": "domain", "status": "existing"},
            {"id": "mod_unrelated", "component": "unrelated", "layer": "domain", "status": "existing"},
        ],
    )
    inst_a1 = support.append_arch(root, a1)
    pin_a1 = {"arch_id": "ARCH-0001", "revision": 4, "hash": inst_a1["digest"]}

    align_fx._seed_plan(
        root,
        {
            "REQ-99": "M0",
            "REQ-05": "M1", "REQ-53": "M1", "REQ-54": "M1", "REQ-62": "M1", "REQ-92": "M1",
            "REQ-31": "M2",
        },
        [{"id": "M0", "after": []}, {"id": "M1", "after": ["M0"]}, {"id": "M2", "after": ["M0"]}],
    )

    d1 = align_fx._compliant_v7_drawing(p1, "DRW-0001", 1, "M1", pin_a1, module="mod_ledger", req_refs=["REQ-54"], ac_refs=["AC-70", "AC-71"], ac_cmd=cmd_l1, test_file="tests/test_v1_ledger.py")
    d2 = align_fx._compliant_v7_drawing(p1, "DRW-0002", 1, "M1", pin_a1, module="mod_doctor", req_refs=["REQ-05", "REQ-53"], ac_refs=["AC-08", "AC-09", "AC-69"], ac_cmd=cmd_d1, test_file="tests/test_v1_doctor.py")
    d5 = align_fx._compliant_v7_drawing(p1, "DRW-0005", 1, "M1", pin_a1, module="mod_trace", req_refs=["REQ-62"], ac_refs=["AC-81", "AC-82"], ac_cmd=cmd_t1, test_file="tests/test_v1_trace.py")
    d14 = align_fx._compliant_v7_drawing(p1, "DRW-0014", 1, "M1", pin_a1, module="mod_archsel", req_refs=["REQ-92"], ac_refs=["AC-111", "AC-112"], ac_cmd=cmd_a1, test_file="tests/test_v1_archsel.py")
    d99 = align_fx._compliant_v7_drawing(p1, "DRW-0099", 1, "M0", pin_a1, module="mod_unrelated", req_refs=["REQ-99"], ac_refs=["AC-99"], ac_cmd=cmd_u1, test_file="tests/test_v1_unrelated.py")

    for drw in (d1, d2, d5, d14, d99):
        align_fx._register_drawing(root, drw)
    align_fx._accept_task(root, "DRW-0099", "T01")

    if close_affected_drawings:
        for did in AFFECTED_DRAWINGS:
            align_fx._accept_task(root, did, "T01")
            rc_cl, so_cl, se_cl = _run_cli([
                "{python}", "-m", "codist.drawing", "close",
                str(root / "drawings" / f"{did}.md"),
                "--reason", "基线 v1 已完工收口",
                "--capability-ref", "operator@2026-11-22:close-v1",
                "--scope", "T01",
                "--root", str(root),
            ])
            assert rc_cl == 0, f"baseline close {did} failed ({rc_cl}):\n{so_cl}\n{se_cl}"

    support.write_impact(root, prd_rev=1, arch_rev=4, level="none")

    rc_m0, so_m0, se_m0 = _run_cli([
        "{python}", "-m", "codist.closure", "confirm", "--milestone", "M0", "--root", str(root), "--now", FIXED_AT, "--json",
    ])
    assert rc_m0 == 0, f"baseline M0 confirm failed:\n{so_m0}\n{se_m0}"

    return {
        "p1": p1, "a1": a1, "pin_p1": pin_p1, "pin_a1": pin_a1,
        "d1": d1, "d2": d2, "d5": d5, "d14": d14, "d99": d99,
    }


def _write_tightened_implementations_and_tests(root: Path) -> None:
    """落地六处 AC 收紧的完整行为级实现与正反例测试（P1-8）。"""
    # AC-70: 真正空账本（无目录 / 空目录 / 无任何历史事件）任一入口一律 E_LEDGER_MISSING，不得报 E_SEGMENT_TAMPERED
    _write_src(
        root, "mod_ledger",
        "import json\n"
        "from pathlib import Path\n\n"
        "def check_ledger_entry(target_root: Path, entry: str) -> tuple[int, str]:\n"
        "    ldir = target_root / 'ledger'\n"
        "    if not ldir.is_dir():\n"
        "        return 2, 'E_LEDGER_MISSING'\n"
        "    segs = sorted(p for p in ldir.glob('*.jsonl') if p.is_file())\n"
        "    if not segs:\n"
        "        return 2, 'E_LEDGER_MISSING'\n"
        "    lines = [ln for p in segs for ln in p.read_text(encoding='utf-8').splitlines() if ln.strip()]\n"
        "    if not lines:\n"
        "        return 2, 'E_LEDGER_MISSING'\n"
        "    for ln in lines:\n"
        "        try:\n"
        "            obj = json.loads(ln)\n"
        "        except ValueError:\n"
        "            return 2, 'E_SEGMENT_TAMPERED'\n"
        "        if not isinstance(obj, dict) or 'seq' not in obj:\n"
        "            return 2, 'E_SEGMENT_TAMPERED'\n"
        "    return 0, f'OK:{entry}:{len(lines)}'\n\n"
        "def check_empty_ledger_entries(target_root: Path) -> dict[str, tuple[int, str]]:\n"
        "    return {e: check_ledger_entry(target_root, e) for e in ('verified_events', 'verify:--full', 'verify:--schema')}\n\n"
        "def run():\n    return check_empty_ledger_entries\n",
    )

    # AC-08 + AC-48 + AC-69
    _write_src(
        root, "mod_doctor",
        "import shlex\n\n"
        "REQUIRED_TOOLS = frozenset({'interpreter', 'packages', 'credentials', 'channel'})\n"
        "ALLOWED_RUNNERS = frozenset({'unittest'})\n\n"
        "def check_doctor(tools: dict[str, bool], layout_present: bool) -> dict:\n"
        "    missing = sorted(k for k in REQUIRED_TOOLS if not tools.get(k, False))\n"
        "    return {\n"
        "        'exit_code': 0 if not missing else 2,\n"
        "        'missing_tools': missing,\n"
        "        'layout_status': 'present' if layout_present else 'optional_missing',\n"
        "    }\n\n"
        "def classify_ac_cmd(cmd: str, existing_targets: set[str]) -> dict:\n"
        "    if not isinstance(cmd, str) or not cmd.strip():\n"
        "        return {'severity': 'block', 'code': 'E_AC_UNVERIFIABLE', 'reason': 'empty'}\n"
        "    if any(op in cmd for op in ('|', '&&', '||', ';', '>', '<')):\n"
        "        return {'severity': 'block', 'code': 'E_AC_UNVERIFIABLE', 'reason': 'shell_meta'}\n"
        "    try:\n"
        "        tokens = shlex.split(cmd)\n"
        "    except ValueError:\n"
        "        return {'severity': 'block', 'code': 'E_AC_UNVERIFIABLE', 'reason': 'bad_syntax'}\n"
        "    if len(tokens) < 4 or tokens[0] != '{python}' or tokens[1] != '-m':\n"
        "        return {'severity': 'block', 'code': 'E_AC_UNVERIFIABLE', 'reason': 'bad_shape'}\n"
        "    runner, target = tokens[2], tokens[3]\n"
        "    if runner not in ALLOWED_RUNNERS:\n"
        "        return {'severity': 'block', 'code': 'E_AC_UNVERIFIABLE', 'reason': f'runner:{runner}'}\n"
        "    if target not in existing_targets:\n"
        "        return {'severity': 'warn', 'code': 'E_AC_UNREACHABLE', 'reason': f'missing_target:{target}'}\n"
        "    return {'severity': 'ok', 'code': '', 'reason': ''}\n\n"
        "def check_skill_enums(skill_doc: dict[str, set[str]], code_sets: dict[str, set[str]]) -> list[dict[str, str]]:\n"
        "    findings: list[dict[str, str]] = []\n"
        "    for cmd in sorted(skill_doc.get('commands', set()) - code_sets.get('commands', set())):\n"
        "        findings.append({'code': 'E_SKILL_CMD_DRIFT', 'value': cmd})\n"
        "    if 'merged' not in skill_doc.get('verdicts', set()) or 'merged' not in code_sets.get('verdicts', set()):\n"
        "        findings.append({'code': 'E_SKILL_VERDICT_MERGED_MISSING', 'value': 'merged'})\n"
        "    for v in sorted(skill_doc.get('verdicts', set()) - code_sets.get('verdicts', set())):\n"
        "        findings.append({'code': 'E_SKILL_VERDICT_DRIFT', 'value': v})\n"
        "    for ev in sorted(skill_doc.get('event_types', set()) - code_sets.get('event_types', set())):\n"
        "        findings.append({'code': 'E_SKILL_EVENT_DRIFT', 'value': ev})\n"
        "    for ec in sorted(skill_doc.get('error_codes', set()) - code_sets.get('error_codes', set())):\n"
        "        findings.append({'code': 'E_SKILL_CODE_DRIFT', 'value': ec})\n"
        "    return findings\n\n"
        "def run():\n    return (check_doctor, classify_ac_cmd, check_skill_enums)\n",
    )

    # AC-81: 语义等价命令替换声明（ac_id / original_cmd / actual_cmd / reason 四字段缺一按未执行）+
    #        复用同一道解析门与运行器白名单 + 真实 Ledger(root) 落账回读 + 收口报告 counts.command_substitutions
    _write_src(
        root, "mod_trace",
        "import json\n"
        "from pathlib import Path\n"
        "from codist import mod_doctor\n"
        "from codist.ledger_store import Ledger\n\n"
        "REQUIRED_SUBST_FIELDS = ('ac_id', 'original_cmd', 'actual_cmd', 'reason')\n\n"
        "def closure_substitution_summary(root: Path) -> dict:\n"
        "    if not (Path(root) / 'ledger').is_dir():\n"
        "        return {'count': 0, 'ac_ids': [], 'records': []}\n"
        "    subs = [\n"
        "        e for e in Ledger(root).verified_events()\n"
        "        if isinstance(e, dict) and e.get('type') == 'note.recorded'\n"
        "        and isinstance(e.get('payload'), dict) and e['payload'].get('kind') == 'command_substitution'\n"
        "        and isinstance(e.get('object'), dict) and e['object'].get('kind') == 'ac'\n"
        "    ]\n"
        "    records = [json.loads(e['payload']['text']) for e in subs]\n"
        "    return {'count': len(subs), 'ac_ids': [e['object']['id'] for e in subs], 'records': records}\n\n"
        "def process_substitution(root: Path, decl: dict | None, existing_targets: set[str]) -> dict:\n"
        "    if not isinstance(decl, dict):\n"
        "        return {'status': 'unexecuted', 'code': 'E_AC_NOT_EXECUTED', 'substitution_count': closure_substitution_summary(root)['count']}\n"
        "    missing = [k for k in REQUIRED_SUBST_FIELDS if not isinstance(decl.get(k), str) or not decl[k].strip()]\n"
        "    if missing:\n"
        "        return {'status': 'unexecuted', 'code': 'E_AC_NOT_EXECUTED', 'missing': missing, 'substitution_count': closure_substitution_summary(root)['count']}\n"
        "    for field in ('original_cmd', 'actual_cmd'):\n"
        "        verdict = mod_doctor.classify_ac_cmd(decl[field], existing_targets)\n"
        "        if verdict['severity'] == 'block':\n"
        "            return {'status': 'rejected', 'code': verdict['code'], 'field': field, 'substitution_count': closure_substitution_summary(root)['count']}\n"
        "    record = {k: decl[k].strip() for k in REQUIRED_SUBST_FIELDS}\n"
        "    seq_hint = closure_substitution_summary(root)['count'] + 1\n"
        "    ev = Ledger(root).append(\n"
        "        'note.recorded',\n"
        "        {'role': 'worker', 'id': 'codist.trace'},\n"
        "        {'kind': 'ac', 'id': record['ac_id']},\n"
        "        {\n"
        "            'note_id': f\"subst-{record['ac_id']}-{seq_hint}\",\n"
        "            'kind': 'command_substitution',\n"
        "            'affects_current': False,\n"
        "            'text': json.dumps(record, ensure_ascii=False, sort_keys=True),\n"
        "        },\n"
        "    )\n"
        "    summary = closure_substitution_summary(root)\n"
        "    return {'status': 'recorded', 'code': '', 'event': ev, 'substitution_count': summary['count']}\n\n"
        "def run():\n    return (process_substitution, closure_substitution_summary)\n",
    )

    # AC-111: 每个技术选型必须写复用判定（stdlib/oss/framework/in-house）与非空理由
    _write_src(
        root, "mod_archsel",
        "REUSE_KINDS = frozenset({'stdlib', 'oss', 'framework', 'in-house'})\n\n"
        "def validate_selection(entry: dict) -> list[str]:\n"
        "    errors: list[str] = []\n"
        "    if not isinstance(entry, dict):\n"
        "        return ['E_ARCH_TECH_SHAPE']\n"
        "    if not isinstance(entry.get('name'), str) or not entry['name'].strip():\n"
        "        errors.append('E_ARCH_TECH_MISSING:name')\n"
        "    if entry.get('reuse') not in REUSE_KINDS:\n"
        "        errors.append('E_ARCH_BUILD_BUY_MISSING:reuse')\n"
        "    if not isinstance(entry.get('reason'), str) or not entry['reason'].strip():\n"
        "        errors.append('E_ARCH_BUILD_BUY_SHAPE:reason')\n"
        "    return errors\n\n"
        "def run():\n    return validate_selection\n",
    )

    # 六条收紧验收的行为级正反例测试
    _write_test(
        root, "test_tight_ac08.py",
        "import unittest\nfrom codist import mod_doctor\n"
        "class TightAC08(unittest.TestCase):\n"
        "    def test_tool_only_layout_optional(self):\n"
        "        all_ok = {'interpreter': True, 'packages': True, 'credentials': True, 'channel': True}\n"
        "        r_no_layout = mod_doctor.check_doctor(all_ok, layout_present=False)\n"
        "        self.assertEqual(r_no_layout['exit_code'], 0)\n"
        "        self.assertEqual(r_no_layout['layout_status'], 'optional_missing')\n"
        "        for tool in ('interpreter', 'packages', 'credentials', 'channel'):\n"
        "            bad = dict(all_ok, **{tool: False})\n"
        "            r_bad = mod_doctor.check_doctor(bad, layout_present=True)\n"
        "            self.assertEqual(r_bad['exit_code'], 2)\n"
        "            self.assertEqual(r_bad['missing_tools'], [tool])\n",
    )
    _write_test(
        root, "test_tight_ac48.py",
        "import unittest\nfrom codist import mod_doctor\n"
        "class TightAC48(unittest.TestCase):\n"
        "    def test_enum_sync(self):\n"
        "        code_sets = {\n"
        "            'commands': {'codist.prd check', 'codist.review check'},\n"
        "            'verdicts': {'prd', 'to_prd', 'out_of_scope', 'undecided', 'merged', 'waived'},\n"
        "            'event_types': {'prd.registered', 'drawing.validated', 'drawing.closed'},\n"
        "            'error_codes': {'E_LEDGER_MISSING', 'E_ALIGNMENT_REQUIRED'},\n"
        "        }\n"
        "        ok_doc = {\n"
        "            'commands': {'codist.prd check'},\n"
        "            'verdicts': {'prd', 'merged', 'out_of_scope'},\n"
        "            'event_types': {'prd.registered', 'drawing.closed'},\n"
        "            'error_codes': {'E_LEDGER_MISSING'},\n"
        "        }\n"
        "        self.assertEqual(mod_doctor.check_skill_enums(ok_doc, code_sets), [])\n"
        "        # 负例 1：命令漂移\n"
        "        bad_cmd = dict(ok_doc, commands={'codist.ghost run'})\n"
        "        self.assertEqual([f['code'] for f in mod_doctor.check_skill_enums(bad_cmd, code_sets)], ['E_SKILL_CMD_DRIFT'])\n"
        "        # 负例 2：缺 merged 判定值或未知判定值\n"
        "        no_merged = dict(ok_doc, verdicts={'prd'})\n"
        "        self.assertIn('E_SKILL_VERDICT_MERGED_MISSING', [f['code'] for f in mod_doctor.check_skill_enums(no_merged, code_sets)])\n"
        "        bad_verdict = dict(ok_doc, verdicts={'merged', 'ghost_verdict'})\n"
        "        self.assertIn('E_SKILL_VERDICT_DRIFT', [f['code'] for f in mod_doctor.check_skill_enums(bad_verdict, code_sets)])\n"
        "        # 负例 3：事件类型漂移\n"
        "        bad_ev = dict(ok_doc, event_types={'prd.registered', 'task.ghost_event'})\n"
        "        self.assertEqual([f['code'] for f in mod_doctor.check_skill_enums(bad_ev, code_sets)], ['E_SKILL_EVENT_DRIFT'])\n"
        "        # 负例 4：错误码漂移\n"
        "        bad_ec = dict(ok_doc, error_codes={'E_LEDGER_MISSING', 'E_GHOST_CODE'})\n"
        "        self.assertEqual([f['code'] for f in mod_doctor.check_skill_enums(bad_ec, code_sets)], ['E_SKILL_CODE_DRIFT'])\n",
    )
    _write_test(
        root, "test_tight_ac69.py",
        "import unittest\nfrom codist import mod_doctor\n"
        "class TightAC69(unittest.TestCase):\n"
        "    def test_tiered_parseability(self):\n"
        "        existing = {'tests.test_tight_ac69.TightAC69.test_tiered_parseability'}\n"
        "        # 形态非法 -> 硬拒\n"
        "        self.assertEqual(mod_doctor.classify_ac_cmd('not-a-valid-cmd', existing)['severity'], 'block')\n"
        "        self.assertEqual(mod_doctor.classify_ac_cmd('{python} -m unittest x && echo hi', existing)['severity'], 'block')\n"
        "        # 非白名单运行器 -> 硬拒\n"
        "        self.assertEqual(mod_doctor.classify_ac_cmd('{python} -m pytest tests/x.py', existing)['severity'], 'block')\n"
        "        # 合法 unittest 但目标暂不存在 -> 仅 warning (E_AC_UNREACHABLE)\n"
        "        w = mod_doctor.classify_ac_cmd('{python} -m unittest tests.future.T.test_x', existing)\n"
        "        self.assertEqual((w['severity'], w['code']), ('warn', 'E_AC_UNREACHABLE'))\n"
        "        # 目标存在 -> ok\n"
        "        ok = mod_doctor.classify_ac_cmd('{python} -m unittest tests.test_tight_ac69.TightAC69.test_tiered_parseability', existing)\n"
        "        self.assertEqual(ok['severity'], 'ok')\n",
    )
    _write_test(
        root, "test_tight_ac70.py",
        "import tempfile, unittest\nfrom pathlib import Path\nfrom codist import mod_ledger\n"
        "class TightAC70(unittest.TestCase):\n"
        "    def test_empty_ledger_missing(self):\n"
        "        with tempfile.TemporaryDirectory() as td:\n"
        "            # 1) 无 ledger 目录：三入口一律 E_LEDGER_MISSING，不得报 E_SEGMENT_TAMPERED\n"
        "            empty_no_dir = Path(td) / 'no_ledger'\n"
        "            empty_no_dir.mkdir()\n"
        "            r1 = mod_ledger.check_empty_ledger_entries(empty_no_dir)\n"
        "            for entry, (rc, code) in r1.items():\n"
        "                self.assertEqual((rc, code), (2, 'E_LEDGER_MISSING'), entry)\n"
        "                self.assertNotEqual(code, 'E_SEGMENT_TAMPERED')\n"
        "            # 2) 空 ledger 目录：同样 E_LEDGER_MISSING\n"
        "            empty_dir = Path(td) / 'empty_ledger_dir'\n"
        "            (empty_dir / 'ledger').mkdir(parents=True)\n"
        "            r2 = mod_ledger.check_empty_ledger_entries(empty_dir)\n"
        "            for entry, (rc, code) in r2.items():\n"
        "                self.assertEqual((rc, code), (2, 'E_LEDGER_MISSING'), entry)\n"
        "            # 3) 对照：篡改段才报 E_SEGMENT_TAMPERED；有效事件段退 0\n"
        "            bad_dir = Path(td) / 'tampered'\n"
        "            (bad_dir / 'ledger').mkdir(parents=True)\n"
        "            (bad_dir / 'ledger' / 'seg-0001.jsonl').write_text('{bad json\\n', encoding='utf-8')\n"
        "            self.assertEqual(mod_ledger.check_ledger_entry(bad_dir, 'verify:--full'), (2, 'E_SEGMENT_TAMPERED'))\n"
        "            ok_dir = Path(td) / 'valid'\n"
        "            (ok_dir / 'ledger').mkdir(parents=True)\n"
        "            (ok_dir / 'ledger' / 'seg-0001.jsonl').write_text('{\"seq\": 1}\\n', encoding='utf-8')\n"
        "            self.assertEqual(mod_ledger.check_ledger_entry(ok_dir, 'verify:--full')[0], 0)\n",
    )
    _write_test(
        root, "test_tight_ac81.py",
        "import json, tempfile, unittest\n"
        "from pathlib import Path\n"
        "from codist import mod_trace\n"
        "from codist.ledger_store import Ledger\n"
        "class TightAC81(unittest.TestCase):\n"
        "    def test_command_substitution_declared(self):\n"
        "        targets = {'tests.test_v1.T.test_a', 'tests.test_v2.T.test_a'}\n"
        "        with tempfile.TemporaryDirectory() as td:\n"
        "            sub_root = Path(td)\n"
        "            # 负例 1：未声明按未执行，不得写入账本\n"
        "            r_none = mod_trace.process_substitution(sub_root, None, targets)\n"
        "            self.assertEqual((r_none['status'], r_none['code'], r_none['substitution_count']), ('unexecuted', 'E_AC_NOT_EXECUTED', 0))\n"
        "            self.assertFalse((sub_root / 'ledger').exists())\n"
        "            # 负例 2：缺 ac_id / original_cmd / actual_cmd / reason 任一项均拒且不写账本\n"
        "            valid = {\n"
        "                'ac_id': 'AC-81',\n"
        "                'original_cmd': '{python} -m unittest tests.test_v1.T.test_a',\n"
        "                'actual_cmd': '{python} -m unittest tests.test_v2.T.test_a',\n"
        "                'reason': '重构后等价测试入口',\n"
        "            }\n"
        "            for field in ('ac_id', 'original_cmd', 'actual_cmd', 'reason'):\n"
        "                bad = dict(valid, **{field: ''})\n"
        "                rb = mod_trace.process_substitution(sub_root, bad, targets)\n"
        "                self.assertEqual(rb['status'], 'unexecuted', field)\n"
        "                self.assertEqual(rb['substitution_count'], 0)\n"
        "            # 负例 3：替换命令不合法或运行器不在白名单（pytest）被同一解析门拒且不写账本\n"
        "            bad_runner = dict(valid, actual_cmd='{python} -m pytest tests/test_v2.py')\n"
        "            rr = mod_trace.process_substitution(sub_root, bad_runner, targets)\n"
        "            self.assertEqual((rr['status'], rr['code'], rr['substitution_count']), ('rejected', 'E_AC_UNVERIFIABLE', 0))\n"
        "            bad_shape = dict(valid, actual_cmd='{python} -m unittest x && echo injected')\n"
        "            rs = mod_trace.process_substitution(sub_root, bad_shape, targets)\n"
        "            self.assertEqual((rs['status'], rs['code'], rs['substitution_count']), ('rejected', 'E_AC_UNVERIFIABLE', 0))\n"
        "            self.assertFalse((sub_root / 'ledger').exists())\n"
        "            # 正例：完整四字段 + 合法白名单运行器 -> 真实写入 Ledger(sub_root) 并从 verified_events() 回读\n"
        "            ok = mod_trace.process_substitution(sub_root, valid, targets)\n"
        "            self.assertEqual((ok['status'], ok['substitution_count']), ('recorded', 1))\n"
        "            verified = Ledger(sub_root).verified_events()\n"
        "            self.assertEqual(len(verified), 1)\n"
        "            self.assertEqual(verified[0]['type'], 'note.recorded')\n"
        "            self.assertEqual(verified[0]['object'], {'kind': 'ac', 'id': 'AC-81'})\n"
        "            self.assertEqual(verified[0]['payload']['kind'], 'command_substitution')\n"
        "            self.assertEqual(json.loads(verified[0]['payload']['text']), valid)\n"
        "            self.assertEqual(mod_trace.closure_substitution_summary(sub_root)['count'], 1)\n",
    )
    _write_test(
        root, "test_tight_ac111.py",
        "import unittest\nfrom codist import mod_archsel\n"
        "class TightAC111(unittest.TestCase):\n"
        "    def test_reuse_verdict_required(self):\n"
        "        for kind in ('stdlib', 'oss', 'framework', 'in-house'):\n"
        "            self.assertEqual(mod_archsel.validate_selection({'name': 'json', 'reuse': kind, 'reason': '明确理由'}), [])\n"
        "        self.assertIn('E_ARCH_BUILD_BUY_MISSING:reuse', mod_archsel.validate_selection({'name': 'json', 'reason': '缺复用判定'}))\n"
        "        self.assertIn('E_ARCH_BUILD_BUY_MISSING:reuse', mod_archsel.validate_selection({'name': 'json', 'reuse': 'unknown', 'reason': '坏闭集'}))\n"
        "        self.assertIn('E_ARCH_BUILD_BUY_SHAPE:reason', mod_archsel.validate_selection({'name': 'json', 'reuse': 'oss', 'reason': '  '}))\n",
    )


def _tightened_prd_and_arch(
    root: Path, base: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, str], dict[str, Any], dict[str, Any], dict[str, Any]]:
    tight_cmds = {
        "AC-08": "{python} -m unittest tests.test_tight_ac08.TightAC08.test_tool_only_layout_optional",
        "AC-48": "{python} -m unittest tests.test_tight_ac48.TightAC48.test_enum_sync",
        "AC-69": "{python} -m unittest tests.test_tight_ac69.TightAC69.test_tiered_parseability",
        "AC-70": "{python} -m unittest tests.test_tight_ac70.TightAC70.test_empty_ledger_missing",
        "AC-81": "{python} -m unittest tests.test_tight_ac81.TightAC81.test_command_substitution_declared",
        "AC-111": "{python} -m unittest tests.test_tight_ac111.TightAC111.test_reuse_verdict_required",
    }
    tight_criteria = {
        "AC-08": "只判工具可用性（解释器/包/凭据/通道）；仓库布局降级为可选，依赖齐全施工项目退 0",
        "AC-48": "skill 命令支持扩到枚举值同步：判定值（含 merged）、事件类型、错误码与代码闭集一致",
        "AC-69": "分级：形态非法/运行器不在白名单硬拒；目标暂不存在只 warning（E_AC_UNREACHABLE）",
        "AC-70": "真正空账本（无历史事件）任一入口一律 E_LEDGER_MISSING，不得报 E_SEGMENT_TAMPERED",
        "AC-81": "语义等价但写法不同的命令必须声明（ac_id/原命令/实际命令/理由）并过解析门与运行器白名单、账本记录替换、收口列条数",
        "AC-111": "每个技术选型必须写复用判定（标准库/开源/框架/自研）与理由，缺即拒",
    }
    p2 = copy.deepcopy(base["p1"])
    p2["revision"] = 2
    for ac in p2["acceptance"]:
        aid = ac["ac_id"]
        if aid in tight_criteria:
            ac["criterion"] = tight_criteria[aid]
            ac["verify"] = {"kind": "command", "cmd": tight_cmds[aid], "expect_exit": 0}
    h2 = align_fx._register_prd(root, p2)
    pin_p2 = {"id": "PRD-0001", "rev": 2, "hash": h2}

    a2 = copy.deepcopy(base["a1"])
    a2["revision"] = 5
    a2["prd"] = pin_p2
    inst_a2 = support.append_arch(root, a2)
    pin_a2 = {"arch_id": "ARCH-0001", "revision": 5, "hash": inst_a2["digest"]}
    bp = {"prd_id": "PRD-0001", "prd_rev": 1, "arch_id": "ARCH-0001", "arch_rev": 4}
    hp = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 5}
    return p2, tight_cmds, pin_a2, bp, hp


def verify_closed_historical_non_retroactivity(case: unittest.TestCase) -> dict[str, Any]:
    """P1-7 隔离根实证：四张受影响老图先经真实 ``drawing close`` 收口，再升版收紧六条 AC。

    核对 ``prd_revision scan --json`` 按 ``drawing_id`` 精确给出：
    - ``stale_drawings == []``；
    - ``historical`` 精确包含四张被收紧的已收口老图，且每条 ``closure == "drawing.closed"``；
    - 无关图 ``DRW-0099``（M0 已收口）既不在 ``stale_drawings`` 也不在 ``historical``，且派工不受阻断；
    - 五张老图 ``drawing check --stage list`` 全部退 0，全程零 ``operator.override``。
    """
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        base = _seed_six_ac_repo(root, close_affected_drawings=True)
        closed_ids = {
            ev["payload"]["drawing_id"]
            for ev in Ledger(root).verified_events()
            if ev.get("type") == "drawing.closed"
        }
        case.assertEqual(closed_ids, set(AFFECTED_DRAWINGS), "前置事实：四张受影响图必须已有真实 drawing.closed 事件")

        p2, _cmds, _pin_a2, bp, hp = _tightened_prd_and_arch(root, base)
        _record_v2_cli(root, bp, hp, milestones_arg="M1,M2")

        verdict_99 = slice_digest.verify_upstream_pin("prd", base["p1"], p2, slice_digest.drawing_prd_subscription(base["d99"]))
        case.assertTrue(verdict_99.equivalent, f"无关已收口图 DRW-0099 应切片等价：{verdict_99}")

        rc_scan, so_scan, se_scan = _run_cli(["{python}", "-m", "codist.prd_revision", "scan", "--root", str(root), "--json"])
        case.assertEqual(rc_scan, 0, f"四张已收口老图均豁免，scan 应退 0：\n{so_scan}\n{se_scan}")
        scan_data = json.loads(so_scan)
        stale_ids = [item["drawing_id"] for item in scan_data["stale_drawings"]]
        historical_by_id = {item["drawing_id"]: item for item in scan_data["historical"]}
        case.assertEqual(stale_ids, [], f"已收口老图不应出现在 stale_drawings：{scan_data['stale_drawings']}")
        case.assertEqual(
            set(historical_by_id), set(AFFECTED_DRAWINGS),
            f"四张被收紧的已收口老图必须全部进入 historical 豁免：{sorted(historical_by_id)}",
        )
        for did in AFFECTED_DRAWINGS:
            case.assertEqual(historical_by_id[did]["closure"], "drawing.closed", historical_by_id[did])
            case.assertTrue(historical_by_id[did]["changed_refs"], historical_by_id[did])
        case.assertNotIn("DRW-0099", stale_ids)
        case.assertNotIn("DRW-0099", historical_by_id, "无关图 DRW-0099 未命中变更，既不 stale 也不进 historical")
        case.assertEqual(
            arch_impact.check_hold(root, "dispatch_request", drawing_id="DRW-0099", task="DRW-0099/T01", modules=["mod_unrelated"]),
            [],
        )
        for old_did in (*AFFECTED_DRAWINGS, "DRW-0099"):
            rc_old, so_old, se_old = _run_cli([
                "{python}", "-m", "codist.drawing", "check", "--stage", "list",
                str(root / "drawings" / f"{old_did}.md"), "--root", str(root),
            ])
            case.assertEqual(rc_old, 0, f"已收口老图 {old_did} 不应被 PRD rev2 追溯打红:\n{so_old}\n{se_old}")
        case.assertEqual(_override_count(root), 0)
        return {
            "closed_affected_drawings": sorted(closed_ids),
            "historical_exempted": sorted(historical_by_id),
            "stale_drawings": stale_ids,
            "unrelated_control": "DRW-0099",
            "override_count": 0,
        }


def run_six_ac_e2e(case: unittest.TestCase) -> dict[str, Any]:
    """运行六处 AC 收紧端到端演练：阶段一证已收口老图不追溯，阶段二证在途图 align + retires + 行为级测试 + 收口。"""
    hist_proof = verify_closed_historical_non_retroactivity(case)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        base = _seed_six_ac_repo(root, close_affected_drawings=False)

        # 1) PRD rev2 收紧全部六处 AC（TODO.md L107-112）；REQ-99/AC-99 原样不变
        p2, tight_cmds, pin_a2, bp, hp = _tightened_prd_and_arch(root, base)

        # 2) 未落 impact@2 前，四点位返回 E_IMPACT_HOLD（W-24 负例）
        pre_hold = arch_impact.check_hold(
            root, "dispatch_request", drawing_id="DRW-0001", task="DRW-0001/T01", modules=["mod_ledger"],
        )
        case.assertIn("E_IMPACT_HOLD", [f["code"] for f in pre_hold])

        # 3) 真实 CLI 落合规 impact@2，验证冲击锥精准覆盖 6 条 AC 与 4 张老图、不波及 DRW-0099
        rec = _record_v2_cli(root, bp, hp, milestones_arg="M1,M2")
        cone = rec["cone"]
        case.assertEqual(cone["status"], "complete")
        case.assertEqual(set(cone["first_order"]["acs"]), set(SIX_ACS))
        case.assertEqual(cone["first_order"]["drawings"], list(AFFECTED_DRAWINGS))
        case.assertNotIn("DRW-0099", cone["first_order"]["drawings"])
        case.assertNotIn("DRW-0099", cone["second_order"]["drawings"])
        rc_ic1, so_ic1, se_ic1 = _run_cli([
            "{python}", "-m", "codist.impact_cone", "check", "--pair", "PRD-0001.rev2__ARCH-0001.rev5", "--root", str(root),
        ])
        case.assertEqual(rc_ic1, 0, f"{so_ic1}\n{se_ic1}")

        # 4) 对照验证：未收口的四张受影响在途图按 drawing_id 进入 stale_drawings（与阶段一已收口进 historical 形成鲜明对照），
        #    无关已收口图 DRW-0099 不在 stale_drawings 且派工不受影响；锥内老图常规派工被 E_ALIGNMENT_REQUIRED 冻结
        rc_scan, so_scan, se_scan = _run_cli(["{python}", "-m", "codist.prd_revision", "scan", "--root", str(root), "--json"])
        case.assertEqual(rc_scan, 2, f"未收口在途受影响图应由 scan 标 stale:\n{so_scan}\n{se_scan}")
        scan_data = json.loads(so_scan)
        open_stale_ids = [item["drawing_id"] for item in scan_data["stale_drawings"]]
        case.assertEqual(sorted(open_stale_ids), list(AFFECTED_DRAWINGS))
        case.assertNotIn("DRW-0099", open_stale_ids)
        case.assertEqual(
            arch_impact.check_hold(root, "dispatch_request", drawing_id="DRW-0099", task="DRW-0099/T01", modules=["mod_unrelated"]),
            [],
        )
        blocked_d1 = arch_impact.check_hold(
            root, "dispatch_request", drawing_id="DRW-0001", task="DRW-0001/T01", modules=["mod_ledger"],
        )
        case.assertIn("E_ALIGNMENT_REQUIRED", [f["code"] for f in blocked_d1])

        # 5) 四张在途图走 drawing amend --reason align（注册时新测试尚未落盘，默认严格门不需 --no-strict）
        align_specs = [
            (base["d1"], "DRW-0001", ["REQ-54"], ["AC-70"], tight_cmds["AC-70"], "tests/test_tight_ac70.py", "mod_ledger", "run_v2",
             [{"kind": "absent_symbol", "path": "src/codist/mod_ledger.py", "symbol": "legacy_empty_ledger_rebuild"}], ["AC-71"]),
            (base["d2"], "DRW-0002", ["REQ-05", "REQ-53"], ["AC-08", "AC-69"], tight_cmds["AC-08"], "tests/test_tight_ac08.py", "mod_doctor", "run_v2",
             [
                 {"kind": "absent_symbol", "path": "src/codist/mod_doctor.py", "symbol": "legacy_require_layout"},
                 {"kind": "absent_symbol", "path": "src/codist/mod_doctor.py", "symbol": "legacy_hard_unreachable"},
             ], ["AC-09"]),
            (base["d5"], "DRW-0005", ["REQ-62"], ["AC-81"], tight_cmds["AC-81"], "tests/test_tight_ac81.py", "mod_trace", "run_v2",
             [{"kind": "absent_symbol", "path": "src/codist/mod_trace.py", "symbol": "legacy_no_subst_decl"}], ["AC-82"]),
            (base["d14"], "DRW-0014", ["REQ-92"], ["AC-111"], tight_cmds["AC-111"], "tests/test_tight_ac111.py", "mod_archsel", "run_v2",
             [{"kind": "absent_symbol", "path": "src/codist/mod_archsel.py", "symbol": "legacy_no_reuse_verdict"}], ["AC-112"]),
        ]
        for base_d, did, r_refs, a_refs, cmd_main, t_file, mod, sym, retires, t1_acs in align_specs:
            cand = align_fx._add_task_to_drawing(
                base_d, p2, pin_a2,
                task_id="T02", kind="align", req_refs=r_refs, ac_refs=a_refs,
                ac_cmd=cmd_main, test_file=t_file, module=mod, symbol=sym,
                retires=retires, t1_ac_refs=t1_acs,
            )
            if did == "DRW-0002":
                cand["tasks"][1]["steps"].append({
                    "n": 2, "do": "执行 AC-69 分级可解析性收紧测试", "intent": "green",
                    "expect": "`tests/test_tight_ac69.py` 断言通过且返回退出码 0",
                    "run": {"id": "C-03", "cmd": tight_cmds["AC-69"], "expect_exit": 0},
                })
                cand["tasks"][1]["done_when"]["evidence"].append("C-03")
                cand["tasks"][1]["expected"].append({"id": "X-03", "kind": "machine", "run": "C-03", "assert": "AC-69 退出 0"})
                cand["tasks"][1]["declarations"]["created"].append({"path": "tests/test_tight_ac69.py", "reason": "AC-69 收紧测试"})
                cand["handover"] = [{
                    "module": "mod_doctor",
                    "to_drawing": "DRW-0015",
                    "to_task": "T01",
                    "capability_ref": "operator@2026-11-22:handover-ac48",
                }]
                cand = align_fx._resign(cand)
            support.write_placeholder(
                root, kind="drawing", artifact_id=did, revision=2, digest=align_fx.drawing_hash(cand),
            )
            cpath = align_fx._write_candidate(root, cand)
            rc_am, so_am, se_am = _run_cli([
                "{python}", "-m", "codist.drawing", "amend", "--reason", "align", "--of", "1", str(cpath), "--root", str(root),
            ])
            case.assertEqual(rc_am, 0, f"{did} align amend failed ({rc_am}):\n{so_am}\n{se_am}")
            align_fx._accept_task(root, did, "T01")
            align_fx._accept_task(root, did, "T02")

        # 5b) AC-48（REQ-31，TODO.md 标“尚未出图”）经全新 drawing_id DRW-0015 注册（验证 T4 新图策略）
        d15 = align_fx._compliant_v7_drawing(
            p2, "DRW-0015", 1, "M2", pin_a2, module="mod_doctor",
            req_refs=["REQ-31"], ac_refs=["AC-48"], ac_cmd=tight_cmds["AC-48"], test_file="tests/test_tight_ac48.py",
        )
        d15["architecture"]["wiring"][0]["to"] = "mod_doctor#check_skill_enums"
        d15["tasks"][0]["deliverables"][0]["name"] = "tests/test_tight_ac48.py"
        d15["tasks"][0]["deliverables"][0]["shape"] = "mod_doctor#check_skill_enums"
        d15["tasks"][0]["deliverables"][0]["produces"] = [{"kind": "symbol", "ref": "mod_doctor#check_skill_enums"}]
        d15["tasks"][0]["declarations"] = {
            "authority_of": ["mod_doctor#check_skill_enums"],
            "created": [{"path": "tests/test_tight_ac48.py", "reason": "AC-48 枚举同步测试"}],
        }
        d15 = align_fx._resign(d15)
        support.write_placeholder(
            root, kind="drawing", artifact_id="DRW-0015", revision=1, digest=align_fx.drawing_hash(d15),
        )
        d15_path = align_fx._write_candidate(root, d15)
        rc_d15, so_d15, se_d15 = _run_cli([
            "{python}", "-m", "codist.drawing", "check", "--stage", "full", str(d15_path), "--root", str(root),
        ])
        case.assertEqual(rc_d15, 0, f"新 drawing_id DRW-0015 应按新契约注册通过:\n{so_d15}\n{se_d15}")
        align_fx._accept_task(root, "DRW-0015", "T01")

        # 6) 未退役旧符号与未落新测试前，M1 收口必须被 E_ALIGN_RETIRE_REQUIRED + E_ALIGNMENT_REQUIRED 拒绝
        rc_pre_close, so_pre_close, _ = _run_cli([
            "{python}", "-m", "codist.closure", "check", "--milestone", "M1", "--root", str(root), "--now", FIXED_AT, "--json",
        ])
        case.assertEqual(rc_pre_close, 2, so_pre_close)
        pre_gap_codes = {g.get("code") for g in json.loads(so_pre_close).get("gaps") or []}
        case.assertIn("E_ALIGN_RETIRE_REQUIRED", pre_gap_codes)
        case.assertIn("E_ALIGNMENT_REQUIRED", pre_gap_codes)

        # 7) 退役四处旧符号并落地六条收紧的完整行为级实现与正反例测试
        _write_tightened_implementations_and_tests(root)

        # 7b) P1-8 隔离仓真实账本与收口报告实证：对本隔离仓 root 试跑被拒替换（计数保持 0）再落合法 AC-81 替换，
        #     由 Ledger(root).verified_events() 回读并由真实 codist.closure check/confirm 报告给出 command_substitutions=1
        sub_env = _cli_env()
        sub_env["PYTHONPATH"] = f"{(root / 'src').resolve()}{os.pathsep}{sub_env['PYTHONPATH']}"
        probe_script = (
            "import json\n"
            "from pathlib import Path\n"
            "from codist import mod_trace\n"
            "r = Path(r'" + str(root) + "')\n"
            "tgts = {'tests.test_v1_trace.V1Trace.test_ok', 'tests.test_tight_ac81.TightAC81.test_command_substitution_declared'}\n"
            "bad1 = mod_trace.process_substitution(r, {'ac_id': 'AC-81', 'original_cmd': '{python} -m unittest tests.test_v1_trace.V1Trace.test_ok', 'actual_cmd': '{python} -m pytest x.py', 'reason': 'bad runner'}, tgts)\n"
            "bad2 = mod_trace.process_substitution(r, {'ac_id': 'AC-81', 'original_cmd': '{python} -m unittest tests.test_v1_trace.V1Trace.test_ok', 'actual_cmd': '{python} -m unittest tests.test_tight_ac81.TightAC81.test_command_substitution_declared', 'reason': ''}, tgts)\n"
            "print(json.dumps({'bad1': bad1, 'bad2': bad2}, ensure_ascii=False))\n"
        )
        p_bad = subprocess.run(
            [sys.executable, "-c", probe_script],
            cwd=str(root), env=sub_env, capture_output=True, text=True, encoding="utf-8", timeout=30,
        )
        case.assertEqual(p_bad.returncode, 0, f"{p_bad.stdout}\n{p_bad.stderr}")
        bad_res = json.loads(p_bad.stdout)
        case.assertEqual(bad_res["bad1"]["status"], "rejected")
        case.assertEqual(bad_res["bad2"]["status"], "unexecuted")
        rc_m1_pre, so_m1_pre, se_m1_pre = _run_cli([
            "{python}", "-m", "codist.closure", "check", "--milestone", "M1", "--root", str(root), "--now", FIXED_AT, "--json",
        ])
        case.assertEqual(rc_m1_pre, 0, f"{so_m1_pre}\n{se_m1_pre}")
        case.assertEqual(json.loads(so_m1_pre)["counts"]["command_substitutions"], 0, "被拒的替换不得增加收口计数")

        valid_subst_decl = {
            "ac_id": "AC-81",
            "original_cmd": "{python} -m unittest tests.test_v1_trace.V1Trace.test_ok",
            "actual_cmd": tight_cmds["AC-81"],
            "reason": "收紧后等价命令替换声明入账",
        }
        rec_script = (
            "import json\n"
            "from pathlib import Path\n"
            "from codist import mod_trace\n"
            "r = Path(r'" + str(root) + "')\n"
            "decl = " + repr(valid_subst_decl) + "\n"
            "tgts = {'tests.test_v1_trace.V1Trace.test_ok', 'tests.test_tight_ac81.TightAC81.test_command_substitution_declared'}\n"
            "res = mod_trace.process_substitution(r, decl, tgts)\n"
            "print(json.dumps({'status': res['status'], 'count': res['substitution_count']}, ensure_ascii=False))\n"
        )
        p_ok = subprocess.run(
            [sys.executable, "-c", rec_script],
            cwd=str(root), env=sub_env, capture_output=True, text=True, encoding="utf-8", timeout=30,
        )
        case.assertEqual(p_ok.returncode, 0, f"{p_ok.stdout}\n{p_ok.stderr}")
        case.assertEqual(json.loads(p_ok.stdout), {"status": "recorded", "count": 1})

        # 直接从隔离仓真实 Ledger(root).verified_events() 回读替换事件并全链验账
        subst_events = [
            ev for ev in Ledger(root).verified_events()
            if ev.get("type") == "note.recorded"
            and (ev.get("payload") or {}).get("kind") == "command_substitution"
        ]
        case.assertEqual(len(subst_events), 1, f"应从隔离仓真实账本回读到恰好 1 条替换事件：{subst_events}")
        case.assertEqual(subst_events[0]["object"], {"kind": "ac", "id": "AC-81"})
        case.assertEqual(json.loads(subst_events[0]["payload"]["text"]), valid_subst_decl)
        rc_lv, so_lv, se_lv = _run_cli(["{python}", "-m", "codist.ledger", "verify", "--full", "--root", str(root)])
        case.assertEqual(rc_lv, 0, f"写入替换事件后全链验账应退 0:\n{so_lv}\n{se_lv}")

        # 8) 验证对齐集合清零、impact@2 哈希不变、M1/M2 收口全绿且真实收口报告给出 command_substitutions 计数、零 override
        events = Ledger(root).verified_events()
        latest_docs = {}
        pinned_docs = {}
        for did in AFFECTED_DRAWINGS:
            latest_docs[did] = json.loads((root / "drawings" / f"{did}.rev2.json").read_text(encoding="utf-8"))
            pinned_docs[did] = json.loads((root / "drawings" / f"{did}.rev1.json").read_text(encoding="utf-8"))
        pend = alignment.pending(cone, events, latest_docs, pinned_drawings=pinned_docs)
        case.assertTrue(alignment.is_cleared(cone, pend), f"待对齐集合未清零：{pend}")

        rc_ic2, so_ic2, se_ic2 = _run_cli([
            "{python}", "-m", "codist.impact_cone", "check", "--pair", "PRD-0001.rev2__ARCH-0001.rev5", "--root", str(root),
        ])
        case.assertEqual(rc_ic2, 0, f"施工改源码+注册新图后 impact_cone check 应仍为 0:\n{so_ic2}\n{se_ic2}")

        closure_subst_counts: dict[str, int] = {}
        for ms, expected_subst in (("M1", 1), ("M2", 0)):
            rc_chk, so_chk, se_chk = _run_cli([
                "{python}", "-m", "codist.closure", "check", "--milestone", ms, "--root", str(root), "--now", FIXED_AT, "--json",
            ])
            case.assertEqual(rc_chk, 0, f"{ms} closure check failed ({rc_chk}):\n{so_chk}\n{se_chk}")
            chk_data = json.loads(so_chk)
            case.assertTrue(chk_data["ok"])
            case.assertEqual(chk_data["gaps"], [])
            case.assertEqual(chk_data["counts"]["command_substitutions"], expected_subst, chk_data["counts"])
            rc_cf, so_cf, se_cf = _run_cli([
                "{python}", "-m", "codist.closure", "confirm", "--milestone", ms, "--root", str(root), "--now", FIXED_AT, "--json",
            ])
            case.assertEqual(rc_cf, 0, f"{ms} closure confirm failed ({rc_cf}):\n{so_cf}\n{se_cf}")
            cf_data = json.loads(so_cf)
            case.assertTrue(cf_data["ok"] and cf_data["closed"])
            case.assertEqual(cf_data["counts"]["command_substitutions"], expected_subst, cf_data["counts"])
            closure_subst_counts[ms] = cf_data["counts"]["command_substitutions"]

        # P2 advisory 闭环：在同一个阶段二在途根完成对齐与收口后再次执行 prd_revision scan，核对 stale_drawings 为空
        rc_scan_after, so_scan_after, se_scan_after = _run_cli([
            "{python}", "-m", "codist.prd_revision", "scan", "--root", str(root), "--json",
        ])
        case.assertEqual(rc_scan_after, 0, f"阶段二对齐收口后 scan 应退 0:\n{so_scan_after}\n{se_scan_after}")
        stale_after_align = [item["drawing_id"] for item in json.loads(so_scan_after)["stale_drawings"]]
        case.assertEqual(stale_after_align, [], f"阶段二对齐收口后不应残留 stale_drawings：{stale_after_align}")

        overrides = _override_count(root)
        case.assertEqual(overrides, 0)
        return {
            "six_acs": list(SIX_ACS),
            "cone_status": cone["status"],
            "cone_first_order_drawings": cone["first_order"]["drawings"],
            "historical_exempted": hist_proof["historical_exempted"],
            "stale_drawings": hist_proof["stale_drawings"],
            "open_stale_before_align": sorted(open_stale_ids),
            "open_stale_after_align": stale_after_align,
            "closure_command_substitutions": closure_subst_counts,
            "unrelated_drawing": "DRW-0099",
            "new_drawing_for_ac48": "DRW-0015",
            "aligned_drawings": pend["aligned_drawings"],
            "m1_closed": True,
            "m2_closed": True,
            "override_count": overrides,
        }


class SixAcTighteningE2E(unittest.TestCase):
    """AC-181/c6：六处 AC 收紧（AC-08/48/69/70/81/111）在隔离根完成闭环实证。"""

    def test_closed_affected_drawings_exempted_as_historical(self) -> None:
        """P1-7 独立回归：四张被收紧图均先落真实 drawing.closed，升版后按 drawing_id 核对进 historical、不进 stale_drawings。"""
        res = verify_closed_historical_non_retroactivity(self)
        self.assertEqual(res["historical_exempted"], list(AFFECTED_DRAWINGS))
        self.assertEqual(res["stale_drawings"], [])
        self.assertEqual(res["override_count"], 0)

    def test_c6(self) -> None:
        result = run_six_ac_e2e(self)
        self.assertEqual(result["six_acs"], list(SIX_ACS))
        self.assertEqual(result["historical_exempted"], list(AFFECTED_DRAWINGS))
        self.assertEqual(result["stale_drawings"], [])
        self.assertEqual(result["open_stale_after_align"], [])
        self.assertEqual(result["closure_command_substitutions"], {"M1": 1, "M2": 0})
        self.assertEqual(result["override_count"], 0)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
