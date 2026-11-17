"""Apply the rev26 findings fixes and @7 migration to drawings/DRW-0002.md."""

from __future__ import annotations

import json
from pathlib import Path

from data import (
    ARCH_HASH,
    ARCH_REV,
    CONF_AT,
    CONF_CAP,
    INFRA,
    NEW_DELIVERABLES,
    PRD_HASH,
    PRD_REV,
    STEP_META,
)

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from codist.drawing import read_document  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
MD = ROOT / "drawings" / "DRW-0002.md"


def wrapper(args: list[str], marker: str, *, any_line: bool = False) -> str:
    """CLI 命令 | 首行断言器：命令本身仍以 codist.<module> 开头，可被注册口解析。"""
    inner = "{python} " + " ".join(args)
    if any_line:
        cond = f"any(x.startswith('{marker}') for x in lines)"
    else:
        cond = f"lines and lines[0].startswith('{marker}')"
    return (
        inner
        + ' 2>&1 | {python} -c "import sys; out=sys.stdin.read(); '
        "lines=out.splitlines(); sys.exit(0 if "
        + cond
        + ' else 1)"'
    )


NEGATIVE_STEPS: dict[tuple[str, str], tuple[str, str, bool]] = {
    ("T02", "C-04"): (
        ["-m", "codist.scope_drift", "check", "--diff", "tests/fixtures/scope-drift/undeclared.diff",
         "--drawing", "drawings/DRW-0001.md", "--task", "T01"],
        "E_SCOPE_DRIFT",
        False,
    ),
    ("T02", "C-05"): (
        ["-m", "codist.scope_drift", "check", "--diff", "tests/fixtures/scope-drift/owned.diff",
         "--drawing", "tests/fixtures/owners/illegal-writes.md", "--task", "T02",
         "--baseline", "tests/fixtures/owners/head.txt"],
        "E_SCOPE_DECL_INVALID",
        False,
    ),
    ("T05", "C-03"): (
        ["-m", "codist.prd_revision", "scan", "--root", "tests/fixtures/prd-revision/stale"],
        "E_PRD_HASH_MISMATCH",
        False,
    ),
    ("T05", "C-04"): (
        ["-m", "codist.prd_revision", "scan", "--root", "tests/fixtures/prd-revision/early"],
        "E_MILESTONE_NOT_READY",
        False,
    ),
    ("T05", "C-05"): (
        ["-m", "codist.prd_revision", "scan", "--root", "tests/fixtures/prd-revision/unknown"],
        "E_MILESTONE_UNKNOWN",
        False,
    ),
    ("T06", "C-05"): (
        ["-m", "codist.portability", "check", "--paths-from",
         "tests/fixtures/portability/tracked-leaky.txt",
         "--root", "tests/fixtures/portability/leaky"],
        "E_PORT_",
        True,
    ),
    ("T07", "C-03"): (
        ["-m", "codist.drawing", "check", "--stage", "list",
         "tests/fixtures/relations/step-uses-later-entrypoint.md"],
        "E_STEP_USES_LATER_ENTRYPOINT",
        False,
    ),
    ("T07", "C-04"): (
        ["-m", "codist.drawing", "check", "--stage", "list",
         "tests/fixtures/relations/baseline-without-mustnot.md"],
        "E_BASELINE_MUST_NOT",
        False,
    ),
    ("T07", "C-05"): (
        ["-m", "codist.drawing", "check", "tests/fixtures/relations/milestone-not-ready.md"],
        "E_MILESTONE_NOT_READY",
        False,
    ),
    ("T12", "C-01"): (
        ["-m", "codist.drawing", "check", "tests/fixtures/relations/milestone-not-ready.md"],
        "E_MILESTONE_NOT_READY",
        False,
    ),
}

SKIP_GUARD = (
    "{python} -m unittest -v tests.test_install_clean_env 2>&1 | "
    '{python} -c "import sys; out=sys.stdin.read(); '
    "sys.exit(0 if 'FAILED' not in out and 'ERROR' not in out "
    "and 'skipped' not in out "
    "and 'test_editable_install_then_plan_write_and_check' in out "
    "and 'test_plan_check_is_green' in out and ' ... ok' in out else 1)\""
)

EXTERNAL_STEP_CMDS: dict[tuple[str, str], str] = {
    ("T01", "C-02"): "{python} -m unittest tests.test_plan.CommandTest.test_write_then_check_passes",
    ("T04", "C-05"): (
        "{python} -m unittest "
        "tests.test_install_clean_env.RealRepoPlanCheckTest.test_plan_check_is_green"
    ),
    ("T05", "C-08"): "{python} -m unittest tests.test_m5_gates.GatesTest.test_milestones_check",
    ("T10", "C-02"): (
        "{python} -m unittest "
        "tests.test_install_clean_env.RealRepoPlanCheckTest.test_plan_check_is_green"
    ),
    ("T10", "C-19"): "{python} -m unittest tests.test_m5_gates.GatesTest.test_milestones_check",
}

# Wiring negatives: id -> (cmd, expect_exit, error_code, negative_case)
WIRING: dict[str, tuple[str, int, str, str]] = {
    "W-01": (
        "{python} -m codist.drawing check --stage list tests/fixtures/relations/module-unreachable.md",
        2,
        "E_MODULE_UNREACHABLE",
        "模块没有 wiring 的坏图在注册口退 2，stdout 首行 E_MODULE_UNREACHABLE",
    ),
    "W-02": (
        "{python} -m codist.drawing check --stage list tests/fixtures/declarations/unknown-key.md",
        2,
        "E_DECL_UNKNOWN",
        "未登记声明键退出 2，stdout 首行 E_DECL_UNKNOWN 并点名键；与 W-08 同一条命令 shared-by-design（同一条拒绝同时证明声明闭集与码表 fix）",
    ),
    "W-03": (
        "{python} -m codist.drawing check --stage list tests/fixtures/declarations/missing-scope.md",
        2,
        "E_SCOPE_EMPTY",
        "缺 scope 的图只报结构错，退出 2、首行 E_SCOPE_EMPTY，且不写产物",
    ),
    "W-04": (
        "{python} -m codist.drawing check --stage list tests/fixtures/declarations/missing-question.md",
        2,
        "E_CHECKLIST_MISSING",
        "八问缺项退出 2，首行 E_CHECKLIST_MISSING 并点名缺的那一问",
    ),
    "W-05": (
        "{python} -m codist.drawing check --stage list tests/fixtures/declarations/decision-incomplete.md",
        2,
        "E_DECISION_INCOMPLETE",
        "五段缺一退出 2，首行 E_DECISION_INCOMPLETE 并点名缺的段",
    ),
    "W-06": (
        "{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md",
        2,
        "E_MILESTONE_NOT_READY",
        "M6 已收口走冻结分支：drawing check 坏图退出 2，首行 E_MILESTONE_NOT_READY（UNKNOWN 由 T05 的 unknown 夹具证明）",
    ),
    "W-07": (
        "{python} -m codist.drawing check --stage list tests/fixtures/relations/step-uses-later-entrypoint.md",
        2,
        "E_STEP_USES_LATER_ENTRYPOINT",
        "步骤用到后置任务创建的入口时退出 2，首行 E_STEP_USES_LATER_ENTRYPOINT",
    ),
    "W-08": (
        "{python} -m codist.drawing check --stage list tests/fixtures/declarations/unknown-key.md",
        2,
        "E_DECL_UNKNOWN",
        "拒绝时从码表取 fix 打印（首行码 + 次行 fix）；与 W-02 同一条命令 shared-by-design：同一条拒绝分别证明声明闭集与码表 fix 两个端点",
    ),
    "W-09": (
        "{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/stale",
        2,
        "E_PRD_HASH_MISMATCH",
        "有失效图退出 2，首行 E_PRD_HASH_MISMATCH；输入缺失走 3",
    ),
    "W-10": (
        "{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/unknown",
        2,
        "E_MILESTONE_UNKNOWN",
        "里程碑不在已确认划分里退出 2，首行 E_MILESTONE_UNKNOWN",
    ),
    "W-11": (
        "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/owned.diff --drawing tests/fixtures/owners/illegal-writes.md --task T02 --baseline tests/fixtures/owners/head.txt",
        2,
        "E_SCOPE_DECL_INVALID",
        "坏图夹具里 T02 声明了有主路径的 writes：退出 2 且首行 E_SCOPE_DECL_INVALID，不写任何文件",
    ),
    "W-12": (
        "{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/unknown-owner.diff --drawing drawings/DRW-0002.md --task T02 --baseline tests/fixtures/owners/head.txt",
        2,
        "E_OWNER_UNKNOWN",
        "路径不属于任何模块也不在 OWNERS 表里退出 2，首行 E_OWNER_UNKNOWN",
    ),
    "W-13": (
        "{python} -m codist.drawing check --stage list tests/fixtures/declarations/dangling-decision.md",
        2,
        "E_CHECKLIST_DANGLING",
        "八问的答案指到不存在的 DEC 号时退出 2，首行 E_CHECKLIST_DANGLING",
    ),
    "W-14": (
        "{python} -m codist.doctor --credentials tests/fixtures/dsh/credentials-no-record.yaml",
        2,
        "E_DOCTOR_MISSING",
        "缺记录的凭据文件让 doctor 退出 2，stderr 首行 E_DOCTOR_MISSING；与 W-15 同一条命令 shared-by-design（EP 边与符号边各证一次）",
    ),
    "W-15": (
        "{python} -m codist.doctor --credentials tests/fixtures/dsh/credentials-no-record.yaml",
        2,
        "E_DOCTOR_MISSING",
        "记录键不在时报 unset 并让 doctor 退出 2，stderr 首行 E_DOCTOR_MISSING；与 W-14 同一条命令 shared-by-design",
    ),
    "W-16": (
        "{python} -m codist.portability check --paths-from tests/fixtures/portability/tracked-leaky.txt --root tests/fixtures/portability/leaky",
        2,
        "E_PORT_PATH",
        "命中盘符与明文凭据时退出 2：首行是清理/冻结计数，随后 E_PORT_PATH/E_PORT_SECRET 各点名文件与行号",
    ),
    "W-17": (
        "{python} -m codist.sources check --prd prd/PRD-0001.md --baseline tests/fixtures/sources/baseline-missing.json",
        2,
        "E_ANCHOR_MISSING",
        "基线里有的锚点消失时退出 2，输出点名 E_ANCHOR_MISSING 与两条锚点",
    ),
    "W-18": (
        "{python} -m codist.ledger verify --payload-limit --root tests/fixtures/ledger-payload/oversize",
        2,
        "E_PAYLOAD_TOO_LARGE",
        "payload 超过 4 KiB 退出 2，首行 E_PAYLOAD_TOO_LARGE",
    ),
    "W-19": (
        "{python} -m codist.ledger verify --schema --root tests/fixtures/ledger-payload/bad-envelope",
        2,
        "E_LEDGER_SCHEMA",
        "封套字段缺失或 type 不在闭集时退出 2，首行 E_LEDGER_SCHEMA",
    ),
    "W-20": (
        "{python} -m codist.prd check tests/fixtures/prd/glossary-missing.md",
        2,
        "E_FIELD_MISSING",
        "坏 PRD 在入口被结构性拒绝：JSON 问题列表首条是 E_FIELD_MISSING（缺 schema）；与 W-21 同一条命令 shared-by-design",
    ),
    "W-21": (
        "{python} -m codist.prd check tests/fixtures/prd/glossary-missing.md",
        2,
        "E_TERM_UNDEFINED",
        "同一夹具的问题列表里含 E_TERM_UNDEFINED（术语 UNKNOWN_TERM 未定义）；与 W-20 同一条命令 shared-by-design",
    ),
    "W-22": (
        "{python} -m codist.drawing check --stage list tests/fixtures/owners/owner-conflict.md",
        2,
        "E_OWNER_DUPLICATE",
        "注册时属主派生失败退出 2，首行 E_OWNER_DUPLICATE（同一路径两个属主），且不写出新表",
    ),
    "W-23": (
        "{python} -m codist.ledger verify --schema --root tests/fixtures/ledger-payload/bad-envelope",
        2,
        "E_LEDGER_SCHEMA",
        "EP-09 的 plan --check 读账本时依赖 ledger_core 的封套判定：坏封套退 2 且首行 E_LEDGER_SCHEMA",
    ),
    "W-24": (
        "{python} -m codist.ledger verify --schema --root tests/fixtures/ledger-payload/bad-envelope",
        2,
        "E_LEDGER_SCHEMA",
        "EP-11 的 milestones check 读账本 pin 时同样依赖 ledger_core：坏封套退 2 且首行 E_LEDGER_SCHEMA；与 W-23 同一条命令 shared-by-design",
    ),
}


def main() -> int:
    text = MD.read_text(encoding="utf-8")
    block, _ = read_document(str(MD))
    fence_start = text.index("```codist-drawing\n") + len("```codist-drawing\n")
    fence_end = text.rindex("\n```")
    # prose excludes the fence line itself; rev26 goes before the opening fence.
    prose = text[: fence_start - len("```codist-drawing\n")]
    tail = text[fence_end:]

    # ---- pins / revision / schema
    block["schema"] = "codist/drawing@7"
    block["revision"] = 26
    block["prd"] = {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH}
    block["architecture"]["arch"] = {
        "arch_id": "ARCH-0001",
        "revision": ARCH_REV,
        "hash": ARCH_HASH,
    }
    for task in block["tasks"]:
        task["traces"]["prd"] = {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH}
        task["prerequisite"] = [
            item.replace("prd_registered(PRD-0001,17)", "prd_registered(PRD-0001,33)")
            for item in task["prerequisite"]
        ]

    # ---- F-06 layers + service layer
    for module in block["architecture"]["modules"]:
        if module["id"] in {"ownership", "scope_drift", "prd_revision"}:
            module["layer"] = "service"
        elif module["id"] == "sources":
            module["layer"] = "cli"
    block["architecture"]["layers"] = [
        {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["service", "io", "cli"]},
        {"id": "service", "may_depend_on": ["domain"], "must_not_depend_on": ["cli"]},
        {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["cli"]},
        {"id": "cli", "may_depend_on": ["domain", "service", "io"], "must_not_depend_on": []},
    ]

    # EP-10 is an exact duplicate of EP-09 (same plan --check reference); EP-09/EP-11
    # are kept as consumption references so their literal commands stay executable.
    block["architecture"]["entrypoints"] = [
        entry
        for entry in block["architecture"]["entrypoints"]
        if entry.get("id") not in {"EP-10"}
    ]
    for entry in block["architecture"]["entrypoints"]:
        if entry.get("id") == "EP-09":
            entry["resolution_by"] = ["T09"]
        elif entry.get("id") == "EP-11":
            entry["resolution_by"] = ["T09"]

    # ---- wiring negatives
    for edge in block["architecture"]["wiring"]:
        cmd, expect_exit, code, case = WIRING[edge["id"]]
        edge["negative"] = {"cmd": cmd, "expect_exit": expect_exit, "error_code": code}
        edge["negative_case"] = case
    block["architecture"]["wiring"].extend(
        [
            {
                "id": "W-23",
                "from": "entrypoint:EP-09",
                "to": "ledger_core#envelope_report",
                "negative_case": WIRING["W-23"][3],
                "e2e": {"cmd": "{python} -m codist.plan --check", "expect_exit": 0},
                "negative": {"cmd": WIRING["W-23"][0], "expect_exit": 2, "error_code": "E_LEDGER_SCHEMA"},
            },
            {
                "id": "W-24",
                "from": "entrypoint:EP-11",
                "to": "ledger_core#envelope_report",
                "negative_case": WIRING["W-24"][3],
                "e2e": {"cmd": "{python} -m codist.milestones check", "expect_exit": 0},
                "negative": {"cmd": WIRING["W-24"][0], "expect_exit": 2, "error_code": "E_LEDGER_SCHEMA"},
            },
        ]
    )

    # ---- deliverables: infrastructure index for every existing one
    for task in block["tasks"]:
        for deliverable in task["deliverables"]:
            key = (task["task_id"], deliverable["id"])
            if key in INFRA:
                deliverable["infrastructure"] = INFRA[key]
    for task_id, del_id, name, kind, shape, req_refs, owner, reason in NEW_DELIVERABLES:
        task = next(item for item in block["tasks"] if item["task_id"] == task_id)
        task["deliverables"].append(
            {
                "id": del_id,
                "kind": kind,
                "name": name,
                "shape": shape,
                "req_refs": req_refs,
                "infrastructure": {"owner": owner, "reason": reason},
            }
        )

    # ---- steps: do/intent/expect + negative wrappers
    for task in block["tasks"]:
        for step in task["steps"]:
            key = (task["task_id"], step["run"]["id"])
            do_text, intent, expect = STEP_META[key]
            step["do"] = do_text
            step["intent"] = intent
            step["expect"] = expect
            step["action"] = do_text
            if key in NEGATIVE_STEPS:
                args, marker, any_line = NEGATIVE_STEPS[key]
                step["run"]["cmd"] = wrapper(args, marker, any_line=any_line)
                step["run"]["expect_exit"] = 0
            elif key == ("T10", "C-16"):
                step["run"]["cmd"] = SKIP_GUARD
                step["run"]["expect_exit"] = 0

    # ---- F-01 / F-05 / F-02 text inside the block
    t12 = next(task for task in block["tasks"] if task["task_id"] == "T12")
    t12["title"] = "M1 证据夹具：milestone-not-ready 改指 M6（读当前根）"
    t12["deliverables"][0]["shape"] = (
        "把夹具的 milestone 从 M2 改指 M6：M6 已收口后走冻结分支，"
        "E_MILESTONE_NOT_READY 仍成立；夹具读当前根的 PRD/账本输入（不再自带副本），"
        "路径与命令不变，M1 的 C-05 因此不用改（不碰已受理任务的断言）"
    )
    t12["deliverables"][1]["shape"] = (
        "收据：改后的夹具在本仓 M1/M6 收口前后都给同一码 E_MILESTONE_NOT_READY；"
        "并记明“完全自足 root”顺延为 G-10（自带 PRD 会随 PRD 升版漂，等于制造第二个会漂的真相）"
    )
    t12["must_not"] = [
        "不得改实现（只换夹具与证据引用）",
        "不得让夹具自带 PRD/账本副本：它读当前根的已有输入，M6 未就绪只由 milestone 指向表达",
    ]
    t12["expected"][0]["assert"] = (
        "夹具的 check 退出 2、stdout 首行 E_MILESTONE_NOT_READY；M6 已收口走冻结分支，"
        "M1 收口不影响这条"
    )

    # F-03: T10 really delivers AC-65
    t10 = next(task for task in block["tasks"] if task["task_id"] == "T10")
    for key, value in (("req_refs", "REQ-49"), ("ac_refs", "AC-65")):
        if value not in t10["traces"][key]:
            t10["traces"][key].append(value)
    t10["traces"]["req_refs"] = sorted(set(t10["traces"]["req_refs"]))
    t10["traces"]["ac_refs"] = sorted(set(t10["traces"]["ac_refs"]))
    for deliverable in t10["deliverables"]:
        if deliverable["id"] == "D-03":
            deliverable["req_refs"] = ["REQ-05", "REQ-49"]

    # F-02: T10 X-05 evidence wording
    for item in t10["expected"]:
        if item["id"] == "X-05":
            item["assert"] = (
                "C-16 的外层断言退出 0：内层 unittest -v 两个目标用例都 ok、输出无 skipped；"
                "真仓库 plan --check 退 0，副本里 write→check 都退 0"
            )
            item["run"] = "C-16"

    # ---- prose fixes
    replacements = [
        (
            "十个任务：T01 建注册口与闭集；T02 做属主派生与越界判定；T03 裁决留痕；T04 八问与字段认领；T05 版本绑定与失效求交；T06 `doctor` 与可移植性；T07 关系层与干跑门禁；T08 PRD 侧契约；T09 账本封套与快照等价；T10 收口。T02…T09 只依赖 T01；T10 依赖其余全部。",
            "十二个任务：T01 建注册口与闭集；T02 做属主派生与越界判定；T03 裁决留痕；T04 八问与字段认领；T05 版本绑定与失效求交；T06 `doctor` 与可移植性；T07 关系层与干跑门禁；T08 PRD 侧契约；T09 账本封套与快照等价；T10 收口；T11 把写权移交改成注册产物里的数据；T12 把里程碑负例夹具改指 M6。T02…T09 只依赖 T01；T11 依赖 T01/T02；T12 依赖 T07；T10 依赖其余全部。",
        ),
        (
            "| C-01 | `{python} -m codist.plan --write` | 0 |",
            "| C-01 | `{python} -m unittest tests.test_plan` | 0 |",
        ),
        (
            "| C-11 | `{python} -m unittest tests.test_registration_idempotent` | 0 |",
            "| C-11 | `{python} -m unittest tests.test_registration_idempotent` | 0 |\n"
            "| C-12 | `{python} -m codist.drawing check --stage list drawings/DRW-0001.md` | 0 |",
        ),
        (
            "| C-04 | `{python} -m unittest tests.test_contract_checklist tests.test_drawing_contract` | 0 |",
            "| C-04 | `{python} -m unittest tests.test_contract_checklist tests.test_drawing_contract` | 0 |\n"
            "| C-05 | `{python} -m codist.plan --check` | 0 |",
        ),
        (
            "| C-06 | `{python} -m unittest tests.test_portability tests.test_doctor` | 0 |",
            "| C-06 | `{python} -m unittest tests.test_portability tests.test_doctor` | 0 |\n"
            "| C-07 | `{python} -m codist.doctor --json` | 0 |",
        ),
        (
            "| C-06 | `{python} -m codist.prd check prd/PRD-0001.md` | 0 |",
            "| C-06 | `{python} -m codist.prd check prd/PRD-0001.md` | 0 |\n"
            "| C-07 | `{python} -m codist.sources check` | 0 |",
        ),
        (
            "- 身份：`integration`，依赖 T01…T09。REQ-02/05/37/61；AC-03/54/77/78/79/80。",
            "- 身份：`integration`，依赖 T01…T12。REQ-02/05/37/49/61；AC-03/54/65/77/78/79/80。",
        ),
        (
            "- 步骤（C-01 是收口第一条：真仓库 `plan --write`；C-02 `plan --check` 必须在 T10 被接受之前绿）：",
            "- 步骤（C-01 是收口第一条：`tests.test_plan` 在临时根覆盖进度表生成与过期判定，不写真仓库；C-02 `plan --check` 必须在 T10 被接受之前绿）：",
        ),
        (
            "| C-01 | `{python} -m codist.plan --write` | 0 |\n",
            "| C-01 | `{python} -m unittest tests.test_plan` | 0 |\n",
        ),
        (
            "| C-16 | `{python} -m unittest tests.test_install_clean_env` | 0 |",
            "| C-16 | `{python} -m unittest -v tests.test_install_clean_env`（外层断言 skipped 缺席） | 0 |",
        ),
        (
            "| C-17 | `{python} -m unittest discover -s tests -t .` | 0 |",
            "| C-17 | `{python} -m unittest discover -s tests -t .` | 0 |\n"
            "| C-18 | `{python} -m codist.doctor --json` | 0 |\n"
            "| C-19 | `{python} -m codist.milestones check` | 0 |",
        ),
        (
            "| `ownership` | `io` | `src/codist/ownership.py` |",
            "| `ownership` | `service` | `src/codist/ownership.py` |",
        ),
        (
            "| `scope_drift` | `io` | `src/codist/scope_drift.py` |",
            "| `scope_drift` | `service` | `src/codist/scope_drift.py` |",
        ),
        (
            "| `prd_revision` | `io` | `src/codist/prd_revision.py` |",
            "| `prd_revision` | `service` | `src/codist/prd_revision.py` |",
        ),
        (
            "| `sources` | `io` | `src/codist/sources.py` |",
            "| `sources` | `cli` | `src/codist/sources.py` |",
        ),
    ]
    for old, new in replacements:
        if old not in prose:
            raise SystemExit(f"prose pattern not found: {old[:60]!r}")
        prose = prose.replace(old, new, 1)

    # F-04: T01 done_when still names plan --write
    prose = prose.replace(
        "C-02 退出 2（`plan --write` 没把进度表写新）",
        "C-02 退出 2（临时根没把进度表写新）",
        1,
    )

    # rev26 section before the machine block (idempotent: drop a previous copy)
    marker = "\n## rev26（"
    while marker in prose:
        prose = prose[: prose.rindex(marker)]
    rev26 = """
## rev26（A①-5：修 6 条 findings + 迁 `codist/drawing@7`，2026-11-17）

本轮只改本图：处置 `reviews/DRW-0002.rev25.review.json` 的 3 P1 + 3 P2，并按
`MIN_REGISTERABLE_SCHEMA = 7` 迁到 `@7`；重钉 PRD **rev33**（`133accf1…`）与 ARCH
**rev19**（`9377c816…`）。任务、步骤、traces、AC、scope 的值逐字保留，只做
findings 与真跑暴露的命令修正。

- **F-01**：T07 C-05 与 T12 C-01（以及全部 10 条 CLI 负例步骤）改成外层断言步骤：
  内层命令仍逐字保留，外层同时断言退出 2 与 stdout 首行是点名的 `E_*` 码；T12 X-01
  与 T07 X-05 的 assert 同步写成「退出 2 + 首行码」。真跑输出见 dry-run rev26。
- **F-02**：T10 C-16 改成 `unittest -v` + 外层断言：两个目标用例都出现 `ok`、
  输出无 `skipped`、退出 0；`skip` 即外层退 1。
- **F-03**：T10 的交付物 D-03 真实交付 AC-65 收据，按实际交付在 traces 补
  `REQ-49`/`AC-65`（原先只有 D-03 的 req_refs 引 REQ-05）。
- **F-04**：T10 正文与机器块对齐：C-01 是 `tests.test_plan`（临时根，不写真仓库），
  C-18/C-19 补进表；任务概览改成十二个任务。
- **F-05**：T12 的 must_not 改写为「不得让夹具自带 PRD/账本副本：它读当前根的已有
  输入」；D-01/X-01 承认 M6 已收口后走冻结分支、码仍是 `E_MILESTONE_NOT_READY`。
- **F-06**：`ownership`/`scope_drift`/`prd_revision` 的层改 `service`，`sources` 改
  `cli`，与 ARCH rev19 的模块表一致；本图 `layers` 补 `service` 一层。

`@7` 迁移按四条机械规则补齐：86 个步骤各有 `do`/`intent`/`expect`；66 个交付物各
有 `infrastructure{owner,reason}`；wiring 负例逐条绑 `error_code`；EP-09/EP-10/EP-11 不是本图创建的入口（它们是 DRW-0001/DRW-0004 入口的消费引用）：
EP-10 与 EP-09 逐字重复，按 @7 的「入口=本图创建」口径删除；EP-09/EP-11 保留为引用
入口，各补一条 out-edge 到 `ledger_core#envelope_report`（plan/milestones 读账本时的
真实依赖），命令仍由 T01/T04/T05/T10 的步骤覆盖。
真实干跑逐条记在 `dispatch/DRW-0002/dry-run.md` 的 `## rev26 干跑` 一节。
"""
    prose = prose.rstrip("\n") + "\n"

    # ---- confirmation: hash excludes confirmation, so compute then set
    block.pop("confirmation", None)
    digest = drawing_hash(block)
    block["confirmation"] = {
        "by": "supervisor",
        "at": CONF_AT,
        "capability_ref": CONF_CAP,
        "drawing_hash": digest,
    }
    body = json.dumps(block, ensure_ascii=False, indent=2)
    MD.write_text(
        prose + rev26 + "\n```codist-drawing\n" + body + tail,
        encoding="utf-8",
        newline="\n",
    )
    print("hash", digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
