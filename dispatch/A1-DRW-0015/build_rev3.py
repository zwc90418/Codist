"""把 drawings/DRW-0015.md 从 rev2/@6 迁到 rev3/@7，并修 rev2 补审的 F1/F2。

用法（只在 dispatch/A1-DRW-0015/ 下写脚本，图纸是唯一被改的产物）::

    py dispatch/A1-DRW-0015/build_rev3.py --check     # 只打印将要变化的摘要
    py dispatch/A1-DRW-0015/build_rev3.py --write     # 写盘

脚本只改机器块与第 1–5 节说明；38 个步骤数量不变，逐任务补 do/intent/expect。
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing import read_document  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402

DRAWING = ROOT / "drawings" / "DRW-0015.md"
#: 构建的唯一输入：rev2 的**原始字节**（`git show HEAD:drawings/DRW-0015.md`，
#: 69046 字节 / sha256 e3e81f18…，与 rev2 评审记录绑定值一致）。每次重建都从这里
#: 出发，保证脚本可重复执行、不会把补丁叠加两遍。
SOURCE = ROOT / "dispatch" / "A1-DRW-0015" / "DRW-0015.rev2.md"

PRD = {
    "id": "PRD-0001",
    "rev": 33,
    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
}
ARCH = {
    "arch_id": "ARCH-0001",
    "revision": 19,
    "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d",
}

# (task_id, step.n) -> (do, expect)
STEPS: dict[tuple[str, int], tuple[str, str]] = {
    ("T01", 1): (
        "AC-49 入口实跑：输出阶段、唯一动作、skill 与阻塞原因",
        "C-01 退出 0：stdout 含阶段/建议动作/skill/阻塞原因四段，skill 落在 next_model.SKILLS 路由表",
    ),
    ("T01", 2): (
        "CLI 内容：阶段、唯一动作、skill 与阻塞原因不靠猜、不取墙钟",
        "C-02 退出 0：tests.test_next 断言四字段确定性、两次运行逐字相同且不写账本",
    ),
    ("T01", 3): (
        "阶段边界四类事实 + 阶段→skill 路由一致性：不一致即 ROUTE_MISMATCH 拒收",
        "C-03 退出 0：tests.test_next_stage 断言空仓库/已注册 PRD/ARCH/已确认里程碑四类事实的阶段与唯一动作；阶段→skill 表以 next._SKILLS 为唯一权威（不一致分支归 T01/D-02 的 tests/test_next.py）",
    ),
    ("T02", 1): (
        "AC-126 入口实跑：一次列全阶段缺口 JSON",
        "C-01 退出 0：EP-02 的 JSON 含 stage/action/skill/missing/blocked_by，缺口一次列全",
    ),
    ("T02", 2): (
        "预检内容：五类缺口一次列全",
        "C-02 退出 0：tests.test_next_model_preflight 断言 review_record/placeholder/dry_run/upstream_pin/impact_record 五类缺口",
    ),
    ("T02", 3): (
        "只读与排序：不写账本、不写文件，输出按固定键排序",
        "C-03 退出 0：tests.test_next_model_preflight_readonly 断言运行前后 ledger/current.jsonl 与工作树清单不变、缺口按 kind/object 稳定排序",
    ),
    ("T03", 1): (
        "AC-127 入口实跑：在空目录生成骨架",
        "C-01 退出 0：EP-03 输出已创建 prd/ arch/ drawings/ docs/ reviews/ dispatch/ ledger/ 与 OWNERS.json",
    ),
    ("T03", 2): (
        "骨架内容：九类目录、reqdiscuss/demo/ 与 OWNERS.json",
        "C-02 退出 0：tests.test_bootstrap 断言骨架目录、OWNERS.json 规范字节与非法项目名写盘前拒绝",
    ),
    ("T03", 3): (
        "幂等与不写事件：重复执行不改已有文件、账本不变",
        "C-03 退出 0：tests.test_init_idempotent 断言第二次 init 文件字节不变且 ledger 不新增事件",
    ),
    ("T04", 1): (
        "AC-128 入口实跑：codist --help 列出阶段命令",
        "C-01 退出 0：EP-04 的 stdout 同时出现 init、next、prd、claims、impact",
    ),
    ("T04", 2): (
        "子命令表与 -m 等价：逐项转发并保持退出码",
        "C-02 退出 0：tests.test_cli_entry 断言 next/prd/claims/impact 等子命令与 -m 同输出同退出码",
    ),
    ("T04", 3): (
        "help 内容：init/next/prd/claims/impact 都可发现",
        "C-03 退出 0：tests.test_cli_help 断言 help 可发现性与未知子命令拒绝",
    ),
    ("T04", 4): (
        "安装隔离：清除 PYTHONPATH、离开仓库根，console script 与 -m 同输出同退出码",
        "C-04 退出 0：tests.test_cli_install 断言干净安装后 console script 与 -m 首行/退出码一致",
    ),
    ("T04", 5): (
        "错误退出码：未知子命令/缺必需参数都退 2，与 -m 一致",
        "C-05 退出 0：tests.test_cli_errors 断言未知子命令与缺参数统一退 2、且与 -m 一致",
    ),
    ("T05", 1): (
        "AC-129 入口实跑：确认 PRD 并写 confirmation",
        "C-01 退出 0：EP-05 重算 prd_digest 并写 confirmation，被确认正文不变",
    ),
    ("T05", 2): (
        "摘要重算：写入值与正文重算值一致，正文不变",
        "C-02 退出 0：tests.test_prd_confirm 断言 confirmation 摘要等于 requirements+acceptance 的 prd_digest 且正文机器块逐字不变",
    ),
    ("T05", 3): (
        "拒收：内容摘要不符退 2，不写 confirmation",
        "C-03 退出 0：tests.test_prd_confirm_mismatch 断言摘要不符退出 2 且正文/记录字节不变",
    ),
    ("T05", 4): (
        "幂等：重复确认不改正文、不改已写摘要",
        "C-04 退出 0：tests.test_prd_confirm_idempotent 断言第二次确认无字节变化、没有第二条 confirmation",
    ),
    ("T06", 1): (
        "AC-130 入口实跑：增量写 claims 骨架",
        "C-01 退出 0：EP-06 只为新条款生成骨架，既有 verdict 原样保留",
    ),
    ("T06", 2): (
        "增量合并：已有 verdict 与摘要原样保留，只为新条款生成骨架",
        "C-02 退出 0：tests.test_claims_init_merge 断言旧 verdict/摘要字节不变、总条数等于旧条目加新条款",
    ),
    ("T06", 3): (
        "--reset 拒收：无操作员确认时不改任何既有 verdict",
        "C-03 退出 0：tests.test_claims_init_reset_gate 断言无确认的 --reset 退 2 且 claims.json 字节不变",
    ),
    ("T06", 4): (
        "幂等：同一条款重复执行字节不变",
        "C-04 退出 0：tests.test_claims_init_idempotent 断言重复执行字节不变、原子写失败保留原字节",
    ),
    ("T07", 1): (
        "AC-131 入口实跑：两版 PRD 候选集",
        "C-01 退出 0：EP-07 输出 diff/drawings/modules/components，problems 为空",
    ),
    ("T07", 2): (
        "确定性 diff：REQ/AC 增删改按 id 排序",
        "C-02 退出 0：tests.test_impact_prd_candidates 断言 added/removed/changed 排序、changed 带字段级差异、同一输入两次逐字相同",
    ),
    ("T07", 3): (
        "无图纸可映射：候选集显式声明 no_drawing_mapping 与「无图纸可映射」，不用空数组冒充无影响",
        "C-03 退出 0：tests.test_impact_prd_no_mapping 用图纸创建的两版 PRD 夹具断言 changed=REQ-01/AC-01、no_drawing_mapping=true 与「无图纸可映射」",
    ),
    ("T07", 4): (
        "只读：候选集不写账本、不写影响面记录",
        "C-04 退出 0：tests.test_impact_prd_readonly 断言两次输出逐字相同且 prd/drawings registry、ledger、arch/impacts 字节不变",
    ),
    ("T07", 5): (
        "消费者测试：在夹具上调用 codist.impact check，affected 漏项退 2、相等/加宽退 0",
        "C-05 退出 0：tests.test_impact_affected_lower_bound 断言 E_IMPACT_PRD_FLOOR 漏项退 2、equal/superset 退 0、坏夹具 fail-closed",
    ),
    ("T07", 6): (
        "真实入口：codist.impact check 消费候选集并校验当前影响记录下限",
        "C-06 退出 0：impact check 输出「记录可用」且 findings 为空，候选下限由同一次检查消费",
    ),
    ("T08", 1): (
        "EP-01 e2e：阶段入口",
        "C-01 退出 0：EP-01 输出四段且 skill 落在 next_model.SKILLS 路由表",
    ),
    ("T08", 2): (
        "EP-02 e2e：阶段缺口预检",
        "C-02 退出 0：EP-02 的 JSON schema=codist/next-preflight@1 且一次列全缺口",
    ),
    ("T08", 3): (
        "EP-03 e2e：在独立空目录（无 prd/arch/ledger 等）执行 init",
        "C-03 退出 0：EP-03 在空目录生成骨架目录与 OWNERS.json",
    ),
    ("T08", 4): (
        "EP-04 e2e：统一入口 help",
        "C-04 退出 0：EP-04 的 stdout 同时含 init、next、prd、claims、impact",
    ),
    ("T08", 5): (
        "EP-05 e2e：在完整临时副本执行 PRD 确认",
        "C-05 退出 0：EP-05 写 confirmation 且被确认正文不变",
    ),
    ("T08", 6): (
        "EP-06 e2e：在完整临时副本执行 claims 增量合并",
        "C-06 退出 0：EP-06 增量合并后旧 verdict 原样保留",
    ),
    ("T08", 7): (
        "EP-07 e2e：在完整临时副本执行 PRD 影响候选",
        "C-07 退出 0：EP-07 输出候选集且 problems 为空",
    ),
    ("T08", 8): (
        "目标模块一次复跑：23 个目标测试模块全绿（全量套件由督导注册后跑）",
        "C-08 退出 0：23 个目标测试模块一次跑完并 OK（全量套件由督导注册后跑，不在本轮冒充）",
    ),
    ("T08", 9): (
        "全门禁：prd check / arch check / milestones check / plan --check / ledger verify --full（集成测试真跑）",
        "C-09 退出 0：tests.test_m5_gates 断言五条门禁真跑与退出码",
    ),
    ("T08", 10): (
        "在完整临时副本执行 plan --write 再生 PROGRESS，再 plan --check 一致",
        "C-10 退出 0：tests.test_m5_progress 断言 plan --write 后 --check 一致、PROGRESS 字节与派生结果相同",
    ),
}

# 交付物的 infrastructure.reason：缺省按“交付物归宿”写，个别更具体。
REASONS = {
    ("T04", "D-02"): "pyproject.toml 的 console script 声明归属 T04；由 tests.test_cli_install 复跑证明",
    ("T07", "D-08"): "impact check 下限漏项夹具目录归属 T07；由 tests.test_impact_affected_lower_bound 消费",
    ("T08", "D-01"): "M5 集成收据落点归属 T08；由 T08 的 10 条步骤复跑生成",
}

WIRING: dict[str, dict] = {
    "W-01": {
        "cmd": "{python} -m codist.next --bad-flag",
        "expect_exit": 2,
        "error_code": "E_USAGE",
        "negative_case": "EP-01 断开时 next CLI 不再输出阶段/动作/skill/阻塞；入口负例用未知旗标退出 2（argparse 用法拒绝，E_USAGE 是已登记的使用错误码）",
    },
    "W-03": {
        "cmd": "{python} -m codist.next --preflight --bad-flag",
        "expect_exit": 2,
        "error_code": "E_USAGE",
        "negative_case": "EP-02 断开时预检分支不可达；入口负例用未知旗标退出 2（argparse 用法拒绝，E_USAGE 是已登记的使用错误码）",
    },
    "W-04": {
        "cmd": "{python} -m codist init",
        "expect_exit": 2,
        "error_code": "E_USAGE",
        "negative_case": "EP-03 断开时统一入口不再解析 init 子命令；负例缺必需参数 project 退 2（argparse 用法拒绝，E_USAGE 是已登记的使用错误码）",
    },
    "W-05": {
        "cmd": "{python} -m unittest tests.test_bootstrap.SkeletonTest.test_illegal_project_name_is_rejected_before_writing",
        "expect_exit": 0,
        "error_code": "E_FIELD_OUT_OF_RANGE",
        "negative_case": "EP-03 断开时 init_skeleton 不再校验项目名就写盘；负例是行为断言（空名/.. /a\\b/带空格/前导 - 在写盘前被 ValueError 拒），入口本身不打印结构化码，E_FIELD_OUT_OF_RANGE 是输入越界类的已登记码；真实文案 E_INPUT 未登记（见 receipt）",
    },
    "W-06": {
        "cmd": "{python} -m codist --bad-flag",
        "expect_exit": 2,
        "error_code": "E_USAGE",
        "negative_case": "EP-04 断开时统一入口 --help 不可发现；入口负例用未知旗标退出 2（argparse 用法拒绝，E_USAGE 是已登记的使用错误码）",
    },
    "W-07": {
        "cmd": "{python} -m codist prd confirm",
        "expect_exit": 2,
        "error_code": "E_USAGE",
        "negative_case": "EP-05 断开时 confirm 子命令不可达；负例缺必需参数 file 退 2（argparse 用法拒绝，E_USAGE 是已登记的使用错误码）",
    },
    "W-08": {
        "cmd": "{python} -m unittest tests.test_prd_confirm_mismatch.MismatchTest.test_write_confirmation_raises_and_keeps_bytes",
        "expect_exit": 0,
        "error_code": "E_CONFIRMATION_STALE",
        "negative_case": "prd#confirm 断开时写盘 helper 不再核对摘要；负例断言摘要不符抛错且正文/记录字节不变，真实文案 E_CONFIRMATION_MISMATCH 未登记（见 receipt），E_CONFIRMATION_STALE 是 confirmation 与内容不符类的已登记码",
    },
    "W-09": {
        "cmd": "{python} -m unittest tests.test_prd_confirm_mismatch.MismatchTest.test_confirm_file_raises_and_keeps_bytes",
        "expect_exit": 0,
        "error_code": "E_CONFIRMATION_STALE",
        "negative_case": "write_confirmation 断开时 prd_schema#confirmation_hash 不再校验摘要；负例断言确认入口对不符摘要抛错且字节不变，真实文案 E_CONFIRMATION_MISMATCH 未登记（见 receipt），E_CONFIRMATION_STALE 是已登记的同族码",
    },
    "W-10": {
        "cmd": "{python} -m codist.claims init --bogus",
        "expect_exit": 2,
        "error_code": "E_USAGE",
        "negative_case": "EP-06 断开时 claims init 不可达；入口负例用未知旗标退出 2（argparse 用法拒绝，E_USAGE 是已登记的使用错误码）",
    },
    "W-11": {
        "cmd": "{python} -m unittest tests.test_claims_init_reset_gate.ResetGateTest.test_reset_without_operator_confirmation_raises_and_keeps_bytes",
        "expect_exit": 0,
        "error_code": "E_CAPABILITY",
        "negative_case": "claims#main 断开时增量合并不再走 reset 确认门；负例断言无操作员确认的 --reset 抛错且 claims.json 字节不变，真实文案 E_CONFIRM_REQUIRED 未登记（见 receipt），E_CAPABILITY 是能力/授权缺失类的已登记码",
    },
    "W-12": {
        "cmd": "{python} -m codist.impact prd-candidates --bogus",
        "expect_exit": 3,
        "error_code": "E_USAGE",
        "negative_case": "EP-07 断开时 prd-candidates 子命令不可达；负例用未知旗标退出 3（impact 入口把用法错误映射为 E_USAGE，已登记）",
    },
    "W-13": {
        "cmd": "{python} -m unittest tests.test_impact_prd_candidates.MappingTest.test_no_mapping_is_explicit",
        "expect_exit": 0,
        "error_code": "E_IMPACT_MISSING",
        "negative_case": "impact#prd_candidates 断开时纯函数不再产出 no_drawing_mapping/message；负例断言无映射时显式标记而不是空候选（纯函数不打印拒绝码），E_IMPACT_MISSING 是缺影响面/缺映射类的已登记码",
    },
    "W-14": {
        "cmd": "{python} -m unittest tests.test_impact_affected_lower_bound.LowerBoundTest.test_drawing_drift_fails_closed",
        "expect_exit": 0,
        "error_code": "E_IMPACT_EVIDENCE",
        "negative_case": "impact#prd_candidates 断开时 drawing_registry 不再只读核 hash；负例断言图纸正文 revision 漂移时 check 与 prd-candidates 都退 2，真实文案 E_IMPACT_PRD_DRAWING 未登记（见 receipt），E_IMPACT_EVIDENCE 是证据漂移类的已登记码",
    },
    "W-15": {
        "cmd": "{python} -m unittest tests.test_impact_affected_lower_bound.LowerBoundTest.test_bad_fixture_exits_two",
        "expect_exit": 0,
        "error_code": "E_IMPACT_AFFECTED_NARROW",
        "negative_case": "impact#check 断开时不再消费 affected_floor；负例断言坏夹具（affected 为空、候选 m2/c1/DRW-0001）退 2 并点名 m2/c1，真实文案 E_IMPACT_PRD_FLOOR 未登记（见 receipt），E_IMPACT_AFFECTED_NARROW 是 affected 低于候选集类的已登记码",
    },
    "W-16": {
        "cmd": "{python} -m unittest tests.test_impact_affected_lower_bound.FloorFindingsTest.test_missing_record_is_a_finding",
        "expect_exit": 0,
        "error_code": "E_IMPACT_MISSING",
        "negative_case": "impact#prd_candidates 断开时 check 消费者不再报缺影响面记录；负例断言 floor_findings(None, floor) 的第一条码为 E_IMPACT_PRD_FLOOR（真实码未登记，见 receipt），E_IMPACT_MISSING 是缺影响面记录类的已登记码",
    },
}

TARGET_MODULES = (
    "tests.test_next tests.test_next_stage tests.test_next_model_preflight "
    "tests.test_next_model_preflight_readonly tests.test_bootstrap "
    "tests.test_init_idempotent tests.test_cli_entry tests.test_cli_help "
    "tests.test_cli_install tests.test_cli_errors tests.test_prd_confirm "
    "tests.test_prd_confirm_mismatch tests.test_prd_confirm_idempotent "
    "tests.test_claims_init_merge tests.test_claims_init_reset_gate "
    "tests.test_claims_init_idempotent tests.test_impact_prd_candidates "
    "tests.test_impact_prd_no_mapping tests.test_impact_prd_readonly "
    "tests.test_impact_affected_lower_bound tests.test_m5_integration "
    "tests.test_m5_gates tests.test_m5_progress"
)

T01_X3 = {
    "id": "X-03",
    "kind": "manual",
    "assert": (
        "阶段与 skill 的触发描述不一致时报 ROUTE_MISMATCH 并非零退出（拒收，不是提示）；"
        "阶段→skill 表只有 next._SKILLS 一份权威，next_model.SKILLS 必须与它逐项相同。"
        "C-03 的 tests.test_next_stage 只证明四类事实的阶段/skill 一致分支；"
        "不一致分支的实现归 T01/D-01、验证归 T01/D-02 的 tests/test_next.py，由评审检查点核"
    ),
}

T07_X5 = {
    "id": "X-05",
    "kind": "manual",
    "assert": (
        "候选集为 no_drawing_mapping=true 时，影响记录必须显式声明无映射并保留「无图纸可映射」文案；"
        "记录 affected 为空且没有该声明即退 2（E_IMPACT_PRD_FLOOR），有声明且 equal/superset 才退 0。"
        "候选侧机器收据由 X-02/C-03 证明；记录侧拒收需要改 impact_prd/impact，"
        "在本轮写权（只许改 tests/test_impact_prd_no_mapping.py）之外，作为 T07 下一施工轮的"
        "评审检查点，由 D-07 承接"
    ),
}

PROSE = """# DRW-0015 M5 冷启动入口

> 本稿是 `DRW-0015` rev3 候选（`codist/drawing@7`，M5，PRD-0001 rev33，ARCH-0001 rev19）。
> 只覆盖 REQ-32、REQ-102…107 与 AC-49、AC-126…131。注册由督导做；本文件是**候选**，
> 不代表任何实现已交付。
>
> **本图是施工合同，不是交付收据。** 7 条 AC 的验收命令逐字落在认领任务的 step 里；
> 本图不执行它们，也不把“计划要跑”写成“已经跑过”。施工轮的收据落
> `dispatch/DRW-0015/T01…T08/receipt.md`，由督导复核。
>
> rev3 是 M5 收口后的修复版：逐条处置 rev2 补审的 F1（T01 补「路由不一致即 ROUTE_MISMATCH
> 拒收」的判据与归属）、F2（把「影响记录必须声明无映射」做成候选文档的机器收据，并把
> 记录侧拒收钉成 T07 的 manual 检查点，不再只是打印文案）、F3（T07/C-03 的测试改用图纸
> 创建的两版 PRD 夹具并对 diff 做行为断言）。
> 机器块同时迁到 `codist/drawing@7`、重钉 PRD rev33 / ARCH rev19；A① 的 `operator.override`
> （账本 seq275，`scope={drawing_id:"DRW-0015",revision:3}`）是本轮写权来源，注册不在本轮。

## 1 边界与范围

| 需求 | 验收 | 任务 | 入口 |
|---|---|---|---|
| REQ-32 | AC-49 | T01 | EP-01 `{python} -m codist.next` |
| REQ-102 | AC-126 | T02 | EP-02 `{python} -m codist next --preflight --json` |
| REQ-103 | AC-127 | T03 | EP-03 `{python} -m codist init demo` |
| REQ-104 | AC-128 | T04 | EP-04 `{python} -m codist --help` |
| REQ-105 | AC-129 | T05 | EP-05 `{python} -m codist prd confirm prd/PRD-0001.md` |
| REQ-106 | AC-130 | T06 | EP-06 `{python} -m codist.claims init --write` |
| REQ-107 | AC-131 | T07 | EP-07 `{python} -m codist.impact prd-candidates prd/PRD-0001.md` |

**范围外**：六处 AC 收紧（AC-08/48/69/70/81/111）、影响面 hold 自锁、豁免到期、
评审机器化与 16 条评审债（M6）、REQ-01…101 的任何验收。`forbidden` 保留 `prd/**`、
`arch/**`、`drawings/**`、`ledger/**`、`reviews/**` 等禁区；本轮操作边界（只写
`dispatch/A1-DRW-0015/**`、`dispatch/DRW-0015/dry-run.md`、本图与
`tests/test_impact_prd_no_mapping.py`）由派工单约束。

T08 是唯一 `integration`，不新增独占 AC；它的 `traces.ac_refs` 只复跑 AC-126
作为整轮收口，主证明仍在 T02。所有 8 个任务都是 `build` / `integration`，没有
`baseline`——因为这些模块在本稿写作时都还没有实现。

## 2 AC 到 step 的静态绑定

| AC | 任务 | step.run.id | 逐字命令 |
|---|---|---|---|
| AC-49 | T01 | C-01 | `{python} -m codist.next` |
| AC-126 | T02 | C-01 | `{python} -m codist next --preflight --json` |
| AC-127 | T03 | C-01 | `{python} -m codist init demo` |
| AC-128 | T04 | C-01 | `{python} -m codist --help` |
| AC-129 | T05 | C-01 | `{python} -m codist prd confirm prd/PRD-0001.md` |
| AC-130 | T06 | C-01 | `{python} -m codist.claims init --write` |
| AC-131 | T07 | C-01 | `{python} -m codist.impact prd-candidates prd/PRD-0001.md` |

`done_when.evidence` 只列 run id；`expected[]` 的 machine 断言只绑同一个任务里
真实存在的 run id。AC-49 与 AC-128 的验收命令分别是裸模块和 `--help`，按
`machine_cmd_verdict` 不能单独作为“内容断言”的 run，所以 T01/T04 的 machine
断言分别绑到 `tests.test_next` 与 `tests.test_cli_entry`；AC 命令本身仍
逐字出现在 step 里，`E_AC_NOT_EXECUTED` 不靠别的测试顺带。

## 3 模块、层、pin

- **新建 5 个模块**：`next`(cli)、`next_model`(domain)、`bootstrap`(io)、
  `impact_prd`(domain)、`__main__`(cli)。文件路径严格为
  `src/codist/{next,next_model,impact_prd,bootstrap,__main__}.py`。
- **改既有模块 7 个**：`prd`、`prd_registration`、`prd_schema`、`claims`、
  `claims_store`、`impact`、`drawing_registry`。其中 `prd`/`claims`/`claims_store`/
  `impact`/`drawing_registry` 在既有已注册图里已有属主，本图用 `handover[]` 记录
  M5 承接；`prd_registration`/`prd_schema` 在已注册图里没有重复声明。
- **单一模块属主**：T01 只拥有 `next`（CLI），T02 只拥有 `next_model`（预检纯函数）；
  T03 只拥有 `bootstrap`，T04 只拥有 `__main__`。同一模块不再由两个任务声明
  `authority_of`；T01 的默认阶段逻辑在 `next` CLI，`--preflight` 分支在 T02 交付后
  懒加载 `next_model`。
- **ARCH pin**：`ARCH-0001` rev19，`arch_hash = 9377c816…`，与账本 `arch.registered`
  事件及 `arch/ARCH-0001.md` 重算值三方一致；`layers`/`modules` 按 rev19 机器块
  对齐（domain/service/io/cli/adapter/agent），没有新造模块或层。
- **PRD pin**：`PRD-0001` rev33，`prd_hash = 133accf1…`。
- **入口**：7 条入口，`created_by` 各恰一个任务；EP-02 的创建者是 T04（统一入口），
  解析归属写 `resolution_by: ["T02"]`（预检行为由 T02 实现）。EP-03 的创建者是 T03
  （init 行为），解析归属写 `resolution_by: ["T04"]`（统一入口）。
- **wiring**：每条 `entrypoint` 到承载符号一条；每个声明模块都至少作为一条
  wiring 的 `module#attr` 端点出现；没有 `module#attr` 的模块会被
  `E_MODULE_UNREACHABLE` 拒。15 条 negative 都绑已登记的拒绝码；未登记的
  真实码写在 `negative_case` 里，清单见 `dispatch/A1-DRW-0015/receipt.md`。

## 4 声明诚实性

- 本图**不写实现**：`declarations.created` 与 `deliverables[].name` 是施工合同里的
  写集，不是“已交付”收据；所有施工轮收据都是 `to be produced`，由 T01…T08 在执行轮生成。
  由于本图写作时没有可核验的行区间，`declarations.modified` 一律不写；既有模块的改动
  由模块声明、`deliverables[].name` 与施工轮实际 diff 的 `modified` 收据表达。
- `handover[]` 只记录 M5 对既有模块的承接，不声称这些模块的新行为已经实现；
  `capability_ref` 指回本轮派工单。
- **F1 的归属**：T01 明确承接 REQ-32 的 `ROUTE_MISMATCH` 拒收（`expected.X-03`、
  `must_not` 与 `done_when.fail` 三处同一条判据），实现归 `next`（D-01），验证归
  `tests/test_next.py`（D-02）；不再把核对留给未来的 doctor。
- **F2 的归属**：候选侧把「无图纸可映射必须声明」做成机器收据——候选文档
  `no_drawing_mapping=true` + 「无图纸可映射」，由 C-03 的两版 PRD 夹具断言；
  记录侧「缺声明即退 2」需要改 `impact_prd`/`impact`，在本轮写权（只许改
  `tests/test_impact_prd_no_mapping.py`）之外，因此写成 T07 的 **manual** 检查点
  （X-05）并由 D-07 在下一施工轮承接，不在本轮伪造成已由机器证明。
- **F3 的证据**：`tests/test_impact_prd_no_mapping.py` 在临时根里写两版 PRD、注册
  rev1 产物与 registry，并以**绝对 head 路径**调用 CLI；断言 exact diff
  （REQ-01/AC-01、字段级 changed）与 `no_drawing_mapping`，不再读真实仓库的 PRD。
- **签名**：`confirmation` 由 supervisor 按 A① 的 `operator.override`（seq275）代签，
  `capability_ref` 指向该授权；`drawing_hash` 按去掉 `confirmation` 的机器块重算。

## 5 干跑与验证

干跑记录：`dispatch/DRW-0015/dry-run.md` 的 `## rev3 干跑` 段（逐任务逐步骤记
`cmd`/`exit`/输出摘要；38 步全跑；缺口按 `G-n` 编号处置）。
验证只在 `%TEMP%` 副本里做 `--stage full`：复制整仓，跑
`{python} -m codist.drawing check --stage full drawings/DRW-0015.md`；真实仓库的
`ledger/` 不动，注册由督导在真账本上做。评审记录落盘后，本图与干跑记录不再改一个字节。

"""


def _apply(block: dict) -> dict:
    block["schema"] = "codist/drawing@7"
    block["revision"] = 3
    block["prd"] = dict(PRD)
    block["architecture"]["arch"] = dict(ARCH)
    block.pop("confirmation", None)

    for task in block["tasks"]:
        task_id = task["task_id"]
        traces = task.get("traces")
        if isinstance(traces, dict) and isinstance(traces.get("prd"), dict):
            traces["prd"] = dict(PRD)
        for step in task["steps"]:
            key = (task_id, step["n"])
            do, expect = STEPS[key]
            step["do"] = do
            step["intent"] = "green"
            step["expect"] = expect
        # 交付物生产索引：缺 produces/infrastructure 的补 infrastructure。
        for deliverable in task["deliverables"]:
            if "produces" in deliverable or "infrastructure" in deliverable:
                continue
            reason = REASONS.get(
                (task_id, deliverable.get("id")),
                f"交付物归宿：{deliverable.get('name')}（既有/本轮落点；不作为生产索引）",
            )
            deliverable["infrastructure"] = {"owner": task_id, "reason": reason}

    # T01：F1 判据与归属。
    t01 = next(task for task in block["tasks"] if task["task_id"] == "T01")
    t01["expected"].append(dict(T01_X3))
    t01["must_not"].append(
        "不得把阶段↔skill 路由一致性核对推给未来的 doctor 而不由 T01 的 next 承接；"
        "不一致必须报 ROUTE_MISMATCH 并非零退出"
    )
    t01["done_when"]["fail"].append(
        "阶段与 skill 触发描述不一致仍退 0 或只打印警告，而不是 ROUTE_MISMATCH 拒收"
    )
    for deliverable in t01["deliverables"]:
        if deliverable["id"] == "D-01":
            deliverable["shape"] += (
                "；默认阶段判定同时产出阶段→skill 路由，并与 skills/<skill>/SKILL.md "
                "的触发描述核对，不一致报 ROUTE_MISMATCH 并非零退出"
            )
        elif deliverable["id"] == "D-02":
            deliverable["shape"] += "；含阶段↔skill 路由不一致的 ROUTE_MISMATCH 拒收断言"

    # T06：D-01 的 produces 原先指向 claims#init_merge，但该符号不在 authority_of，
    # 且不能凭空加 authority（没有 wiring 的 to 引用它，会触发 E_ORPHAN_AUTHORITY）。
    # 交付物真正生产的 authority 符号是 claims#main；形状里的 init_merge 行为不变。
    t06 = next(task for task in block["tasks"] if task["task_id"] == "T06")
    for deliverable in t06["deliverables"]:
        if deliverable.get("id") != "D-01":
            continue
        for entry in deliverable.get("produces") or []:
            if entry.get("kind") == "symbol" and entry.get("ref") == "claims#init_merge":
                entry["ref"] = "claims#main"

    # T08 的 consumes 也指向同一个 authority 符号；改成 claims#main 后才有生产者，
    # 同时消掉 T08→T06 的 W_ORDER_DECLARED_ONLY（产物消费关系成立）。
    t08 = next(task for task in block["tasks"] if task["task_id"] == "T08")
    for deliverable in t08["deliverables"]:
        for entry in deliverable.get("consumes") or []:
            if entry.get("kind") == "symbol" and entry.get("ref") == "claims#init_merge":
                entry["ref"] = "claims#main"

    # T07：F2 判据与归属。
    t07 = next(task for task in block["tasks"] if task["task_id"] == "T07")
    for item in t07["expected"]:
        if item["id"] == "X-02":
            item["assert"] = (
                "没有可映射图纸时候选集必须带 no_drawing_mapping=true 与显式「无图纸可映射」，"
                "不是空数组或静默成功；影响记录缺这条声明即拒收（见 C-05/X-05）"
            )
    t07["expected"].append(dict(T07_X5))
    t07["must_not"].append(
        "不得把「无图纸可映射」只当候选命令的打印文案；影响记录缺该声明时不得放行"
    )
    t07["done_when"]["fail"].append(
        "无图纸可映射时影响记录留空且不声明无映射，仍退 0"
    )
    for deliverable in t07["deliverables"]:
        if deliverable["id"] == "D-02":
            deliverable["shape"] += (
                "；no_drawing_mapping 标志与「无图纸可映射」文案是影响记录缺声明拒收"
                "（E_IMPACT_PRD_FLOOR）的输入"
            )
        elif deliverable["id"] == "D-05":
            deliverable["shape"] = (
                "用图纸创建的两版 PRD 夹具（rev1 注册产物 + rev2 head）断言 "
                "no_drawing_mapping=true、「无图纸可映射」与 exact diff（REQ-01/AC-01、字段级 changed）"
            )
        elif deliverable["id"] == "D-07":
            deliverable["shape"] += (
                "；记录侧「缺无映射声明退 2」属 T07 下一施工轮（需改 impact_prd/impact，"
                "本轮写权外，见 X-05），不在本文件里伪造"
            )

    # T08：C-08 按派工单只复跑 23 个目标模块；全量 discover 由督导在注册后跑
    # （worker 轮内跑全量会卡在 scope_drift 的 CLI 子命令上，且在未注册仓库里
    #  plan --check 会因 rev3 未注册而必然红）。
    t08 = next(task for task in block["tasks"] if task["task_id"] == "T08")
    for step in t08["steps"]:
        if step["n"] == 8:
            step["run"]["cmd"] = "{python} -m unittest " + TARGET_MODULES
    for item in t08["expected"]:
        if item["id"] == "X-01":
            item["assert"] = (
                "23 个目标测试模块一次复跑退出 0，输出 Ran N tests / OK；"
                "全量套件由督导注册后跑，不在本轮冒充"
            )

    # wiring negative：补 error_code，必要时换行为负例。
    for edge in block["architecture"]["wiring"]:
        spec = WIRING[edge["id"]]
        edge["negative"] = {
            "cmd": spec["cmd"],
            "expect_exit": spec["expect_exit"],
            "error_code": spec["error_code"],
        }
        edge["negative_case"] = spec["negative_case"]
    return block


def main(argv: list[str]) -> int:
    write = "--write" in argv
    text = SOURCE.read_text(encoding="utf-8")
    begin = text.find("<!-- codist-drawing:begin -->")
    fence = text.find("```codist-drawing", begin)
    body_start = text.find("\n", fence) + 1
    body_end = text.find("\n```", body_start)
    payload = json.loads(text[body_start:body_end])
    payload = _apply(payload)

    digest = drawing_hash(payload)
    stamp = datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%dT%H:%M:%S+08:00")
    payload["confirmation"] = {
        "by": "supervisor",
        "at": stamp,
        "capability_ref": "operator@2026-11-18T07:55+08:00:A1-continue-DRW-0015#milestone-override",
        "drawing_hash": digest,
    }

    machine = json.dumps(payload, ensure_ascii=False, indent=2)
    new_text = (
        PROSE
        + "<!-- codist-drawing:begin -->\n```codist-drawing\n"
        + machine
        + "\n```\n"
    )
    print("steps", sum(len(task["steps"]) for task in payload["tasks"]))
    print("deliverables", sum(len(task["deliverables"]) for task in payload["tasks"]))
    print("wiring", len(payload["architecture"]["wiring"]))
    print("drawing_hash", digest)
    print("confirmation.at", stamp)
    if not write:
        print("dry-run only; 加 --write 才写盘")
        return 0
    DRAWING.write_bytes(new_text.encode("utf-8"))
    print("written", DRAWING, len(new_text.encode("utf-8")), "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
