"""Apply codex r1 fixes to DRW-0002 rev26 (P1x4 + P2)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist.drawing import read_document  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402

MD = ROOT / "drawings" / "DRW-0002.md"
text = MD.read_text(encoding="utf-8")
block, _ = read_document(str(MD))

TEST = "{python} -m unittest tests.test_negative_cli.NegativeCliTest."
STEP_CMDS = {
    ("T02", "C-04"): TEST + "test_scope_drift_undeclared_is_coded",
    ("T02", "C-05"): TEST + "test_scope_drift_illegal_writes_is_coded",
    ("T05", "C-03"): TEST + "test_prd_revision_stale_is_coded",
    ("T05", "C-04"): TEST + "test_prd_revision_early_is_coded",
    ("T05", "C-05"): TEST + "test_prd_revision_unknown_is_coded",
    ("T06", "C-05"): TEST + "test_portability_leaky_is_coded",
    ("T07", "C-03"): TEST + "test_step_uses_later_entrypoint_is_coded",
    ("T07", "C-04"): TEST + "test_baseline_without_mustnot_is_coded",
    ("T07", "C-05"): TEST + "test_milestone_not_ready_is_coded",
    ("T12", "C-01"): TEST + "test_milestone_not_ready_is_coded",
    ("T10", "C-16"): TEST + "test_install_clean_env_has_no_skips",
}
STEP_EXPECT = {
    ("T02", "C-04"): "外层退出 0：tests.test_negative_cli.NegativeCliTest.test_scope_drift_undeclared_is_coded 全绿；该测试断言内层 scope_drift check undeclared.diff 退出 2 且 stdout 首行 E_OWNER_UNKNOWN（AC-78 负例）",
    ("T02", "C-05"): "外层退出 0：tests.test_negative_cli.NegativeCliTest.test_scope_drift_illegal_writes_is_coded 全绿；该测试断言内层退出 2 且 stdout 首行 E_SCOPE_DECL_INVALID（AC-78 负例）",
    ("T05", "C-03"): "外层退出 0：tests.test_negative_cli.NegativeCliTest.test_prd_revision_stale_is_coded 全绿；该测试断言内层 scan --root tests/fixtures/prd-revision/stale 退出 2 且 stdout 首行 E_PRD_HASH_MISMATCH（AC-54）",
    ("T05", "C-04"): "外层退出 0：tests.test_negative_cli.NegativeCliTest.test_prd_revision_early_is_coded 全绿；该测试断言内层 scan --root tests/fixtures/prd-revision/early 退出 2 且 stdout 首行 E_MILESTONE_NOT_READY（AC-30）",
    ("T05", "C-05"): "外层退出 0：tests.test_negative_cli.NegativeCliTest.test_prd_revision_unknown_is_coded 全绿；该测试断言内层 scan --root tests/fixtures/prd-revision/unknown 退出 2 且 stdout 首行 E_MILESTONE_UNKNOWN（AC-62）",
    ("T06", "C-05"): "外层退出 0：tests.test_negative_cli.NegativeCliTest.test_portability_leaky_is_coded 全绿；该测试断言内层 portability check 退出 2 且输出点名 E_PORT_*（AC-09）",
    ("T07", "C-03"): "外层退出 0：tests.test_negative_cli.NegativeCliTest.test_step_uses_later_entrypoint_is_coded 全绿；该测试断言内层 drawing check --stage list 夹具退出 2 且 stdout 首行 E_STEP_USES_LATER_ENTRYPOINT（AC-59）",
    ("T07", "C-04"): "外层退出 0：tests.test_negative_cli.NegativeCliTest.test_baseline_without_mustnot_is_coded 全绿；该测试断言内层 drawing check --stage list 夹具退出 2 且 stdout 首行 E_BASELINE_MUST_NOT（AC-61）",
    ("T07", "C-05"): "外层退出 0：tests.test_negative_cli.NegativeCliTest.test_milestone_not_ready_is_coded 全绿；该测试断言内层 drawing check 夹具退出 2 且 stdout 首行 E_MILESTONE_NOT_READY（AC-59/AC-60）",
    ("T12", "C-01"): "外层退出 0：tests.test_negative_cli.NegativeCliTest.test_milestone_not_ready_is_coded 全绿；该测试断言内层 drawing check 夹具退出 2 且 stdout 首行 E_MILESTONE_NOT_READY（M6 已收口走冻结分支，码不变；AC-59/AC-60）",
    ("T10", "C-16"): "外层退出 0：tests.test_negative_cli.NegativeCliTest.test_install_clean_env_has_no_skips 全绿；该测试断言内层 unittest -v tests.test_install_clean_env 退出 0、两个目标用例都 ok、输出无 skipped（AC-65）",
}
for task in block["tasks"]:
    for step in task["steps"]:
        key = (task["task_id"], step["run"]["id"])
        if key in STEP_CMDS:
            step["run"]["cmd"] = STEP_CMDS[key]
            step["run"]["expect_exit"] = 0
            step["expect"] = STEP_EXPECT[key]
        if key == ("T02", "C-04"):
            step["do"] = "跑 undeclared.diff 负例：由可执行测试入口断言内层退出 2 与首行拒绝码"
            step["action"] = step["do"]
        elif key == ("T10", "C-16"):
            step["do"] = "干净环境复跑（AC-65）：由可执行测试入口断言两个用例真跑、跳过即失败"
            step["action"] = step["do"]

# T02 X-08: current state has no owner for prd_checks -> E_OWNER_UNKNOWN
t02 = next(t for t in block["tasks"] if t["task_id"] == "T02")
for item in t02["expected"]:
    if item["id"] == "X-08":
        item["assert"] = (
            "undeclared.diff 退出 2 且首行 E_OWNER_UNKNOWN：与 X-03 成对；"
            "当前 prd_checks 没有属主，拒绝码是 E_OWNER_UNKNOWN 而不是 E_SCOPE_DRIFT"
        )

# W-23/W-24: real chain is verified_events -> ledger_core#verify_chain
for edge in block["architecture"]["wiring"]:
    if edge["id"] in {"W-23", "W-24"}:
        edge["to"] = "ledger_core#verify_chain"
        edge["negative"] = {
            "cmd": "{python} -m codist.milestones check --root tests/fixtures/audit/stale-prd-ledger-broken",
            "expect_exit": 2,
            "error_code": "E_SEGMENT_TAMPERED",
        }
        edge["negative_case"] = (
            "plan/milestones 读账本都经 verified_events → verify_chain；坏链夹具让 "
            "milestones check 退 2 且 stderr 首行 E_SEGMENT_TAMPERED"
        )

# T01 created + deliverable for the new executable negative receipt
t01 = next(t for t in block["tasks"] if t["task_id"] == "T01")
t01["declarations"]["created"].append(
    {
        "path": "tests/test_negative_cli.py",
        "reason": "CLI 负例收据：退出 2 + 独立 stdout 首行码，被 T02/T05/T06/T07/T10/T12 引用",
    }
)
t01["deliverables"].append(
    {
        "id": "D-09",
        "kind": "artifact",
        "name": "tests/test_negative_cli.py",
        "shape": "逐条起子进程跑 CLI 负例，断言 returncode==2 与独立 stdout 首行 E_* 码；干净安装另断言无 skipped",
        "req_refs": ["REQ-43"],
        "infrastructure": {"owner": "T01", "reason": "CLI 负例收据由本任务交付"},
    }
)

# ---- prose tables: point negative rows at the executable test commands
rows = {
    "| C-04 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/undeclared.diff --drawing drawings/DRW-0001.md --task T01` | 2 |":
        "| C-04 | `{python} -m unittest tests.test_negative_cli.NegativeCliTest.test_scope_drift_undeclared_is_coded` | 0 |",
    "| C-05 | `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/owned.diff --drawing tests/fixtures/owners/illegal-writes.md --task T02 --baseline tests/fixtures/owners/head.txt` | 2 |":
        "| C-05 | `{python} -m unittest tests.test_negative_cli.NegativeCliTest.test_scope_drift_illegal_writes_is_coded` | 0 |",
    "| C-03 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/stale` | 2 |":
        "| C-03 | `{python} -m unittest tests.test_negative_cli.NegativeCliTest.test_prd_revision_stale_is_coded` | 0 |",
    "| C-04 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/early` | 2 |":
        "| C-04 | `{python} -m unittest tests.test_negative_cli.NegativeCliTest.test_prd_revision_early_is_coded` | 0 |",
    "| C-05 | `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/unknown` | 2 |":
        "| C-05 | `{python} -m unittest tests.test_negative_cli.NegativeCliTest.test_prd_revision_unknown_is_coded` | 0 |",
    "| C-05 | `{python} -m codist.portability check --paths-from tests/fixtures/portability/tracked-leaky.txt --root tests/fixtures/portability/leaky` | 2 |":
        "| C-05 | `{python} -m unittest tests.test_negative_cli.NegativeCliTest.test_portability_leaky_is_coded` | 0 |",
    "| C-03 | `{python} -m codist.drawing check tests/fixtures/relations/step-uses-later-entrypoint.md` | 2 |":
        "| C-03 | `{python} -m unittest tests.test_negative_cli.NegativeCliTest.test_step_uses_later_entrypoint_is_coded` | 0 |",
    "| C-04 | `{python} -m codist.drawing check tests/fixtures/relations/baseline-without-mustnot.md` | 2 |":
        "| C-04 | `{python} -m unittest tests.test_negative_cli.NegativeCliTest.test_baseline_without_mustnot_is_coded` | 0 |",
    "| C-05 | `{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md` | 2 |":
        "| C-05 | `{python} -m unittest tests.test_negative_cli.NegativeCliTest.test_milestone_not_ready_is_coded` | 0 |",
    "| C-16 | `{python} -m unittest -v tests.test_install_clean_env`（外层断言 skipped 缺席） | 0 |":
        "| C-16 | `{python} -m unittest tests.test_negative_cli.NegativeCliTest.test_install_clean_env_has_no_skips` | 0 |",
}
for old, new in rows.items():
    if old not in text:
        raise SystemExit(f"row not found: {old[:80]}")
    text = text.replace(old, new, 1)

# rev26 prose: record the r1 fixes
marker = "真实干跑逐条记在"
note = (
    "r1 复审后改了一处收据形态：CLI 负例不再用 shell 管道，改由可执行测试入口\n"
    "`tests/test_negative_cli.py` 在子进程里捕获 returncode 与独立 stdout 首行；\n"
    "W-23/W-24 改接真实调用链 `ledger_core#verify_chain`，负例用坏链夹具。\n\n"
)
if marker in text and "r1 复审后改了" not in text:
    text = text.replace(marker, note + marker, 1)

block.pop("confirmation", None)
digest = drawing_hash(block)
block["confirmation"] = {
    "by": "supervisor",
    "at": "2026-11-17T23:59:00+08:00",
    "capability_ref": "operator@2026-11-17T19:25+08:00:A1-continue-DRW-0002#milestone-override",
    "drawing_hash": digest,
}
start = text.index("```codist-drawing\n") + len("```codist-drawing\n")
end = text.rindex("\n```")
MD.write_text(
    text[:start] + json.dumps(block, ensure_ascii=False, indent=2) + text[end:],
    encoding="utf-8",
    newline="\n",
)
print("digest", digest)
