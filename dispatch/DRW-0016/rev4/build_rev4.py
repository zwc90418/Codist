"""Build DRW-0016 rev4 from the registered rev3 content.

Contract: dispatch/DRW-0016/rev4/prompt.md
Basis:   dispatch/DRW-0016/rev4-dryrun/report.md

Only the 14 contracted changes. Body text is replaced with exact-match
assertions; the machine block is parsed, edited structurally, and re-rendered.
Run from the repo root with PYTHONPATH=src.
"""

from __future__ import annotations

import json
import pathlib
import re

from codist.drawing_schema import drawing_hash

ROOT = pathlib.Path(r"F:\codist")
TARGET = ROOT / "drawings" / "DRW-0016.md"
BACKUP = ROOT / "dispatch" / "DRW-0016" / "rev4" / "DRW-0016.rev3-source.md"
BLOCK = re.compile(r"(```codist-drawing\n)(\{.*?\})(\n```)", re.S)

PRD_REV = 31
PRD_HASH = "f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d"
ARCH_REV = 17
ARCH_HASH = "aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c"

if BACKUP.exists():
    text = BACKUP.read_text(encoding="utf-8")  # idempotent rebuild from rev3 source
else:
    text = TARGET.read_text(encoding="utf-8")
    BACKUP.write_text(text, encoding="utf-8")


def replace_once(old: str, new: str, *, label: str) -> None:
    global text
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one match, got {count}")
    text = text.replace(old, new, 1)


# ---------------------------------------------------------------- body: header
replace_once(
    """# DRW-0016 M6：评审工具本体 + 审计缺口修复（rev3，codist/drawing@7）

> 本文件是 `DRW-0016` 的 **rev3**，机器块 `revision: 3`、`schema: codist/drawing@7`；
> 由 `py -m codist.drawing amend drawings/DRW-0016.rev3.md --reason repair --of 2` 注册
> （amend CLI 没有 `--now`，本轮用同一 `amend_file` 入口注入时钟；见 rev3 收据 §1 #6）。
> 钉 **PRD-0001 rev30**（`c2b9b9bb…`）与 **ARCH-0001 rev16**（`68dbb623…`），两个值都取自
> `prd/REGISTRY.json` 与 `arch/ARCH-0001.md` 的注册产物，不凭记忆。
>
> 本版只修 rev2 复审判出的 P1（T12 四个消费面接线）与 P3（正文里的 c8/旧说法），
> scope（22 REQ / 22 AC）与 milestone M6 未动。本图是施工合同，不是交付收据；
> 22 条 AC 全部是 `cases` 形态，每条由**唯一一个任务整条认领**。
> 本图只做静态检查，真正的逐 case 执行与留痕在收口（`codist.closure`，REQ-116）。
> 收据落 `dispatch/DRW-0016/T01…T12/receipt.md`，rev3 的注册收据在 `dispatch/DRW-0016/rev3/receipt.md`。
""",
    """# DRW-0016 M6：评审工具本体 + 审计缺口修复（rev4，codist/drawing@7）

> 本文件是 `DRW-0016` 的 **rev4**，机器块 `revision: 4`、`schema: codist/drawing@7`；
> 由 `py -m codist.drawing amend drawings/DRW-0016.md --reason scope --of 3` 注册
> （amend CLI 没有 `--now`，本轮用同一 `amend_file` 入口注入时钟；见 rev4 收据 §1）。
> 钉 **PRD-0001 rev31**（`f90f4a5e…`）与 **ARCH-0001 rev17**（`aa524085…`），两个值都取自
> `prd/REGISTRY.json` 与 `arch/ARCH-0001.md` 的注册产物，不凭记忆。
>
> 本版做四处调整：pin 换 PRD rev31 / ARCH rev17；认领 REQ-115 的第二条 AC（AC-141）；
> 删掉永不可能通过的 C-01（`closure check` 自指）并新增 C-05；T02 的 AC-132 对齐 c1…c6。
> scope 为 22 REQ / 23 AC，milestone M6 未动。本图是施工合同，不是交付收据；
> 23 条 AC 全部是 `cases` 形态，每条由**唯一一个任务整条认领**。
> 本图只做静态检查，真正的逐 case 执行与留痕在收口（`codist.closure`，REQ-116）。
> 收据落 `dispatch/DRW-0016/T01…T12/receipt.md`，rev4 的注册收据在 `dispatch/DRW-0016/rev4/receipt.md`。
""",
    label="header",
)

# ------------------------------------------------------------ body: scope counts
replace_once(
    """## 1. 范围：22 条 REQ / 22 条 AC

`req_refs` = REQ-108…REQ-116（M6 既有 9 条）+ REQ-127…REQ-139（评审工具本体 13 条），共 22 条；
`ac_refs` = AC-132…AC-140（9 条）+ AC-152…AC-164（13 条），共 22 条。
""",
    """## 1. 范围：22 条 REQ / 23 条 AC

`req_refs` = REQ-108…REQ-116（M6 既有 9 条）+ REQ-127…REQ-139（评审工具本体 13 条），共 22 条；
`ac_refs` = AC-132…AC-141（10 条）+ AC-152…AC-164（13 条），共 23 条。
""",
    label="scope counts",
)

# ------------------------------------------------------------------ body: pin table
replace_once(
    """| PRD-0001 | rev30 | `c2b9b9bbdfa1f46efc98dc698394f85736c6a842be850d9dfe85dfba4c6a9458` |
| ARCH-0001 | rev16 | `68dbb6234694166da8610796688039aba2cad3d1a8fc05123a70a0e91f1f4fcd` |

`docs/plan.milestones.json` 的 M6 pin 与这两个值一致；rev1 的 rev28/rev14 已过时，本版不再保留旧 pin 说明。
""",
    """| PRD-0001 | rev31 | `f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d` |
| ARCH-0001 | rev17 | `aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c` |

`docs/plan.milestones.json` 的 M6 pin 与这两个值一致；rev1 的 rev28/rev14 与 rev3 的 rev30/rev16 已过时，本版不再保留旧 pin 说明。
""",
    label="pin table",
)

# --------------------------------------------------------------- body: task table
replace_once(
    "| T01 | REQ-115、REQ-116 / AC-139、AC-140 | cases 契约与逐条执行（入口） |",
    "| T01 | REQ-115、REQ-116 / AC-139、AC-140、AC-141 | cases 契约 + command/manual 边界判定 + 逐条执行（入口） |",
    label="task table T01",
)

# ------------------------------------------------------------- body: known limits
replace_once(
    """## 5. 已知边界

- T01–T06 的 `expected` / `done_when` / `traces` 语义未改，只把 prd pin 与 case 范围更新到 rev30；
  @7 要求每个 step 的 `intent` 非 red 即 green，因此把 T02/T04/T05 的 4 条 CLI 负例改写成
  green 的 `-m unittest tests.<module>.<symbol>.probe` 拒绝回归（测试内部断言 CLI 退 2 与拒绝码），
  并把 EP-02/EP-06 的 invoke 换成正向注册事实，补了两条真实入口绿步；原负例语义未丢。
- AC-140/c8 在 `tests/test_audit_fixes.py` 已有真实测试（T01 的 C-01/C-02/C-04 点名），不是待补；
  AC-132/c5 的测试方法（`test_c5_pass_with_notes_registrable`）由 T02 施工轮补齐。
  本图只声明交付与覆盖，不把「测试还没写」当成已通过。
  AC-132/c5 的 PRD criterion 与 `test_c5_pass_with_notes_registrable` 的方法名不一致
  （criterion 说 @1 不得放行），这是 PRD rev30 的文本债，本图不改 `prd/`，记在收据的未证明事项里。
- rev3 相对 rev2 只修 r3 复审的 P1/P3：补 `dispatch` 模块与 `EP-09`、把 W-31/W-32/W-33 的共享门目标统一到
  `review_checks#gates`、补 W-34/W-35 两条消费者边、把 T12 的消费者改动落到模块符号；22 REQ / 22 AC、
  12 个任务与 milestone M6 均未改。
- 出图不执行任何 case；red 探针在施工轮前应保持失败，施工轮再逐组转绿。
""",
    """## 5. 已知边界

- 本版 `--reason scope` 的四处调整：pin 换 PRD-0001 rev31 / ARCH-0001 rev17；scope 与 T01 `traces.ac_refs`
  各加 AC-141；删掉 T01 的 C-01 并新增 C-05；T02 的 AC-132 对齐 c1…c6。milestone M6 与 12 个任务 id 未改。
- **C-01 已整步删除，不是改命令。** `src/codist/closure.py` 的 `_is_closure_run` 只按 argv 里是否出现
  `-m codist.closure` 判定，任何 `closure check --milestone ...` 都会被记成 `self_skipped`；换成 M5C 仍是自指，
  永远拿不到证据。AC-140 的执行面证据由 C-04（`CasesExecution` 的 c1…c8）与历史收口收据（M5C 已收口，seq229）
  承担。**不得把 `closure check` 本身写成步骤命令。**
- AC-141 由 T01 认领：REQ-115 本来就有 AC-139 与 AC-141 两条 AC，rev3 只认领了前者。C-05 用既有
  `tests/test_m5b_checks.py` 里新增的 `ManualPolicy` 类做证据（D-08），不新建测试文件；该文件由
  DRW-0017 / DRW-0018 声明过，本图只是增量，不改既有 8 个类。
- AC-132 在 rev31 是 **c1…c6**：c5 = 缺 type/mode/stage 任一轴的 `@1` 报告被拒；c6 = 合法 `@2`
  （三轴、input 绑定、coverage 齐全且未 stale）的 `pass-with-notes` 必须可注册，P2 findings 转收口债。
  T02 的 C-01 / X-01 / fail / D-04 已同步到 c1…c6；两个新方法 `test_c5_incomplete_axes_rejected` /
  `test_c6_pass_with_notes_registrable` 由 T02 施工轮补。rev30 的「c5 criterion 文本债」已由 rev31 修复，
  本图不再记这条债。
- **AC-22 / AC-26 / AC-27 / AC-28 / AC-40 / AC-41 / AC-42 / AC-43 / AC-46 / AC-47 / AC-48 / AC-73 共 12 条
  横切 AC 由新图 DRW-0019 承接**（owner=supervisor，到期=M6 收口前）；本图不认领，也不出 DRW-0019。
- EP-03 原是 `closure check --milestone M6` 的入口登记；本版把 EP-03 的 invoke/e2e 一并换成
  `tests.test_audit_fixes.CasesExecution`（C-04 执行它；`E_E2E_MISMATCH` 要求两者同签名，
  `E_WIRING_UNWALKED` 要求有步骤真正走到 invoke；而把 `closure check` 写回步骤又违反上面的自指禁令）。
  因此 `closure check --milestone M6` 不再作为入口或步骤命令出现，只在 W-07 的负例与这段说明里留痕，
  **不作为 M6 收口证据**；W-07/W-08 的 negative 同样不是收口证据。M6 收口按 PRD 逐 case 执行，
  证据由各任务的真测试与收据承担。
- **静态检查的边界**：对这里的**类级目标**，`drawing check` 只做**文件级**覆盖（显式到方法的测试目标
  仍按 AST 判）。C-05 用类级目标 `tests.test_m5b_checks.ManualPolicy`，`--stage list` pass **不证明**
  `ManualPolicy` 类存在；`ReviewRecord` 目前也只到 c1…c4，C-01 的类级命令退 0 **不证明** c5/c6 已执行。
  施工验收必须核对实际方法名与逐 case 收据（本图不写 `tests/`，也不把「测试还没写」当成已通过）。
- AC-140/c8 在 `tests/test_audit_fixes.py` 已有真实测试（T01 的 C-02/C-03/C-04 点名），不是待补。
- T07/T08 的文字跟 rev31：T07 补 REQ-127 的主体边界（评审者只读、worker 只 propose/argue、
  request/tick/argue/waive 由督导经 `codist.review` 按同一能力表落账）；T08 的「逐字节可复现」限定为
  「同一输入快照下报告本身的校验与序列化」，不承诺重新评审或跨快照。
- 出图不执行任何 case；red 探针在施工轮前应保持失败，施工轮再逐组转绿。
""",
    label="known limits",
)

# ------------------------------------------------------------ machine block parse
match = BLOCK.search(text)
if match is None:
    raise SystemExit("machine block not found")
block = json.loads(match.group(2))

block["revision"] = 4

# 1) pins: top-level + 12 tasks (check_traces requires field-by-field equality)
block["prd"] = {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH}
block["architecture"]["arch"] = {
    "arch_id": "ARCH-0001",
    "revision": ARCH_REV,
    "hash": ARCH_HASH,
}
tasks = block["tasks"]
if len(tasks) != 12:
    raise SystemExit(f"expected 12 tasks, got {len(tasks)}")
for task in tasks:
    task["traces"]["prd"] = {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH}
    prerequisites = task.get("prerequisite")
    if not isinstance(prerequisites, list):
        raise SystemExit(f"{task['task_id']}: prerequisite is not a list")
    replaced = 0
    for index, value in enumerate(prerequisites):
        if value == "prd_registered(PRD-0001,30)":
            prerequisites[index] = "prd_registered(PRD-0001,31)"
            replaced += 1
    if replaced != 1:
        raise SystemExit(f"{task['task_id']}: expected 1 old prerequisite, got {replaced}")

# 2) scope: AC-141 after AC-140
ac_refs = block["scope"]["ac_refs"]
if "AC-141" in ac_refs:
    raise SystemExit("scope already has AC-141")
position = ac_refs.index("AC-140") + 1
ac_refs.insert(position, "AC-141")
if len(ac_refs) != 23:
    raise SystemExit(f"scope.ac_refs should be 23, got {len(ac_refs)}")

# 3) module responsibilities: T01 owns cases contract *and* command/manual boundary
modules = {module["id"]: module for module in block["architecture"]["modules"]}
modules["closure_model"]["responsibility"] = (
    "cases 契约与 command/manual 边界的纯判定：编号唯一且 cN、setup 只在验收级、cmd 可移植、整条 AC 认领；"
    "一条 command 只承载单条只读判据，manual 必须写明 why/judge/due"
)
modules["prd_schema"]["responsibility"] = (
    "PRD 机器块的 cases 形状与 command/manual 边界：criterion 必须逐字点名每个 case id，缺一条即拒；"
    "一条命令两判据、manual 缺 why/judge/due 一律拒"
)

# rename T01's receipt-model authority so the declared authority names the policy too
old_authority = "closure_model#case_results"
new_authority = "closure_model#case_and_manual_policy"
for edge in block["architecture"]["wiring"]:
    if edge.get("to") == old_authority:
        edge["to"] = new_authority
        if edge.get("id") == "W-08":
            edge["negative_case"] = (
                "断开收据模型时 case 的期望退出码不符也写不出失败条目；"
                "收口与收据模型共用同一条失败运行（同一条命令，shared-by-design）"
            )

# 4) T01: boundary, deliverables, steps, evidence, expected, fail, must_not
t01 = next(task for task in tasks if task["task_id"] == "T01")
t01["title"] = "cases 契约与 command/manual 边界落地：逐条执行、逐条入收据、setup 阻断、整条认领"
t01["order_reason"] = (
    "唯一无依赖任务：cases 契约与 command/manual 边界的形状与逐条执行口径是其余全部验收认领的前提，"
    "先定判据再谈各自的 REQ"
)
t01["declarations"]["authority_of"] = [
    "closure#run_cases",
    new_authority,
    "prd_schema#check_cases_contract",
    "drawing_selfproof#check_cases_static",
]

# D-02/D-03 shapes: name the command/manual decision they own
deliverables = {item["id"]: item for item in t01["deliverables"]}
deliverables["D-02"]["shape"] = (
    "纯判定（不读盘）：case 编号唯一且为 cN、setup 只在验收级、cmd 无盘符与绝对路径、criterion 逐字点名每个 case id、"
    "一条 AC 必须整条被认领；command 只承载单条只读判据，manual 必须写 why/judge/due"
)
deliverables["D-03"]["shape"] = (
    "PRD 机器块的 cases 形状与 command/manual 边界校验：cN 形式与唯一性、setup 只能写在验收级、命令可移植、"
    "criterion 缺哪个编号就点名哪个；一条命令两判据、manual 缺 why/judge/due 一律拒；与 closure_model 共用同一份判据"
)

# D-08: existing M5B file, so infrastructure (not created) — see dry-run §3.2
t01["deliverables"].append(
    {
        "id": "D-08",
        "kind": "artifact",
        "name": "tests/test_m5b_checks.py",
        "shape": (
            "在既有 M5B 测试文件里新增 ManualPolicy 类（不改既有 8 个类）：AC-141 的 c1…c5 五条断言，"
            "覆盖一条 command 承载两判据被拒、manual 缺 why/judge/due 被拒、单条只读 command 通过、完整 manual 通过"
        ),
        "req_refs": ["REQ-115"],
        "infrastructure": {
            "owner": "T01",
            "reason": "交付物归宿：tests/test_m5b_checks.py 是 DRW-0017/DRW-0018 已声明的既有文件，T01 在文件内新增 ManualPolicy 类，不新建文件、不使用 created",
        },
    }
)

# delete C-01 (self-referential closure check), renumber remaining steps, append C-05
steps = t01["steps"]
if [step["run"]["id"] for step in steps] != ["C-01", "C-02", "C-03", "C-04"]:
    raise SystemExit("T01 steps are not C-01..C-04 as expected")
steps = [step for step in steps if step["run"]["id"] != "C-01"]
for index, step in enumerate(steps, start=1):
    step["n"] = index
steps.append(
    {
        "n": 4,
        "action": (
            "AC-141 实跑：ManualPolicy 的 c1…c5（一条 command 承载两判据被拒、manual 缺 why 被拒、"
            "manual 缺判定者/到期被拒、单条只读 command 通过、why/judge/due 齐全的 manual 通过）"
        ),
        "run": {
            "id": "C-05",
            "cmd": "{python} -m unittest tests.test_m5b_checks.ManualPolicy",
            "expect_exit": 0,
        },
        "do": (
            "跑 ManualPolicy 的 c1…c5，写清 command/manual 边界的五种形态：一条命令不得同时承载「合法通过」与"
            "「非法拒绝」两个判据（c1 被拒并点名）；manual 缺「为什么机器判不了」被拒（c2）；manual 缺判定者或到期被拒（c3）；"
            "只承载单条只读判据的 command 通过（c4）；why/judge/due 齐全的 manual 通过（c5）"
        ),
        "intent": "green",
        "expect": (
            "tests.test_m5b_checks.ManualPolicy 退出 0，五种形态各自给出结论："
            "AC-141/c1 AC-141/c2 AC-141/c3 AC-141/c4 AC-141/c5"
        ),
    }
)
t01["steps"] = steps

t01["done_when"]["evidence"] = ["C-02", "C-03", "C-04", "C-05"]
t01["done_when"]["fail"].append(
    "把「合法通过」与「非法拒绝」塞进同一条 command，或让 manual 缺 why/judge/due 仍通过：测试全绿也只是判据写丢了，不算完成"
)
t01["expected"].append(
    {
        "id": "X-03",
        "kind": "machine",
        "run": "C-05",
        "assert": (
            "ManualPolicy 的五种形态各自可判：两判据同塞一条 command 被拒并点名；manual 缺 why 被拒；"
            "manual 缺 judge/due 被拒；单条只读 command 通过；why/judge/due 齐全的 manual 通过"
        ),
    }
)
# 5 条上限：合并两条既有的“部分 case / 整条认领”语义，再各加 closure 与 AC-141 两条
t01["must_not"] = [
    "不得让多数 case 通过就把整条验收判成通过，也不得因某条 case 未执行而默认算过；一条 AC 必须由某个任务整条认领，只认领一条 case 不能宣称该验收有认领人",
    "不得在 setup 失败后继续执行任何 case，或把 setup 的结果排除在收据之外",
    "不得让出图校验执行 case（出图只判声明完整与可解析），也不得把出图退 0 当成 case 跑过",
    "不得把 `closure check` 本身写成步骤命令：closure 只按命令身份跳过自身，写成步骤永远 self_skipped，拿不到证据",
    "不得把「合法通过」与「非法拒绝」塞进同一条 command，也不得让 manual 缺 why/judge/due 仍通过",
]

t01["traces"]["ac_refs"].insert(
    t01["traces"]["ac_refs"].index("AC-140") + 1, "AC-141"
)

# 5) T02: align AC-132 to c1…c6
t02 = next(task for task in tasks if task["task_id"] == "T02")
c01 = next(step for step in t02["steps"] if step["run"]["id"] == "C-01")
c01["action"] = (
    "AC-132 实跑：ReviewRecord 的 c1…c6（四项齐全放行、stub 被拒、fail 不成放行依据、无时区被拒、"
    "缺 type/mode/stage 任一轴的 @1 被拒、合法 @2 的 pass-with-notes 可注册）"
)
c01["do"] = (
    "跑 ReviewRecord 的 c1…c6，证明四项可核、@1 缺 type/mode/stage 任一轴被拒、"
    "合法 @2（三轴、input 绑定、coverage 齐全且未 stale）的 pass-with-notes 可注册并把 P2 findings 转收口债"
)
c01["expect"] = (
    "tests.test_audit_fixes.ReviewRecord 退出 0，"
    "AC-132/c1 AC-132/c2 AC-132/c3 AC-132/c4 AC-132/c5 AC-132/c6"
)
t02["expected"][0]["assert"] = (
    "AC-132/c1…c4 的四项齐全与 conclusion 判定照旧；AC-132/c5 缺 type/mode/stage 任一轴的 @1 报告被拒并点名；"
    "AC-132/c6 合法 @2 的 pass-with-notes 可注册且 P2 findings 转收口债；stub、conclusion=fail、"
    "at 不带时区三种记录各自被拒，fail 只登记为债务"
)
t02["done_when"]["fail"].append(
    "缺 type/mode/stage 任一轴的 @1 报告仍被放行，或合法 @2 的 pass-with-notes 无 P2 债仍注册：测试退 0 也只证明了一条错误判据，不算完成"
)
t02_deliverables = {item["id"]: item for item in t02["deliverables"]}
t02_deliverables["D-04"]["shape"] = (
    "补齐 ReviewRecord（c1…c6）与 SignIdentity（c1…c5）两组断言：构造记录/PRD 夹具 → 跑命令 → 断言退出码与账本副作用，"
    "不断言文案；c5/c6 两个方法 test_c5_incomplete_axes_rejected / test_c6_pass_with_notes_registrable 由施工轮补"
)
c05_t02 = next(step for step in t02["steps"] if step["run"]["id"] == "C-05")
if "rev30" not in c05_t02["do"]:
    raise SystemExit("T02 C-05 do no longer says rev30")
c05_t02["do"] = c05_t02["do"].replace("rev30", "rev31")

# 6) T07: REQ-127 subject boundary (rev31)
t07 = next(task for task in tasks if task["task_id"] == "T07")
t07_deliverables = {item["id"]: item for item in t07["deliverables"]}
t07_deliverables["D-01"]["shape"] = (
    "run/check/status/request/tick/argue/waive 七个子命令；type 只认 prd|arch|milestones|drawing，custom 运行时明确不支持；"
    "能力表一处判定；评审者只读、不写制品/账本，worker 只 propose/argue，request/tick/argue/waive 由督导经 codist.review 按同一能力表落账"
)
t07["must_not"][1] = "不得让评审者改制品或账本：评审命令只写报告，账本写入只走督导经 codist.review 的授权路径"
t07["must_not"].append(
    "不得让 worker 绕过 propose/argue 直接写账本，也不得让 request/tick/argue/waive 不经督导经 codist.review 按同一能力表落账"
)

# 7) T08: determinism is limited to one input snapshot
t08 = next(task for task in tasks if task["task_id"] == "T08")
report_step = next(step for step in t08["steps"] if step["run"]["id"] == "C-03")
report_step["do"] = (
    "跑 ReviewReport 的 c1…c4：64 KB/40 条/brief 上限、同一输入快照下报告本身的校验与序列化逐字节可复现、@1 不得放行"
)
report_step["action"] = report_step["do"]
t08["expected"][0]["assert"] = (
    "ReviewAxes 的 c1…c4 与 ReviewReport 的 c1…c4 全绿：三轴由机器算、@2 上限成立、同一输入快照下报告本身的校验与"
    "序列化逐字节可复现、@1 只读"
)
t08_deliverables = {item["id"]: item for item in t08["deliverables"]}
t08_deliverables["D-02"]["shape"] = (
    "codist/review@2 形状：三轴必填、≤64 KB、≤40 findings、brief≤600 字、稳定排序；同一输入快照下校验与序列化逐字节可复现；@1 只读"
)
t08_deliverables["D-04"]["shape"] = "逐条命令与退出码、同一输入快照下两次生成的字节对照、三轴推导依据"

# 8) EP-03: the closure check command stays as the registered e2e only; its
#    executable invoke must be a command some step actually runs, and the
#    contract forbids writing `closure check` into a step.
ep03 = next(entry for entry in block["architecture"]["entrypoints"] if entry["id"] == "EP-03")
if ep03["invoke"] != "{python} -m codist.closure check --milestone M6":
    raise SystemExit(f"unexpected EP-03 invoke: {ep03['invoke']!r}")
ep03["invoke"] = "{python} -m unittest tests.test_audit_fixes.CasesExecution"
if ep03["e2e"]["cmd"] != "{python} -m codist.closure check --milestone M6":
    raise SystemExit("EP-03 e2e changed unexpectedly")
# E_E2E_MISMATCH requires one signature; both sides are replaced.
ep03["e2e"]["cmd"] = "{python} -m unittest tests.test_audit_fixes.CasesExecution"

# --------------------------------------------------------- confirmation (new hash)
block["confirmation"] = {
    "by": "supervisor",
    "at": "2026-11-12T23:00:00+08:00",
    "capability_ref": "arch/grants/GRANT-M5C-M6-2026-11-12.json#grant_id",
    "drawing_hash": "",
}
block["confirmation"]["drawing_hash"] = drawing_hash(block)

rendered = json.dumps(block, indent=2, ensure_ascii=False)
text = text[: match.start(2)] + rendered + text[match.end(2) :]
TARGET.write_text(text, encoding="utf-8")

print("wrote", TARGET)
print("revision", block["revision"])
print("drawing_hash", block["confirmation"]["drawing_hash"])
print("scope ac count", len(block["scope"]["ac_refs"]))
print("T01 steps", [(step["n"], step["run"]["id"]) for step in t01["steps"]])
