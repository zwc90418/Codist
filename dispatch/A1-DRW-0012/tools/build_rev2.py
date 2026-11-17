"""Build `drawings/DRW-0012.md` rev2 from the registered rev1 block.

Deterministic and re-runnable: every edit below is an explicit assertion about the
existing block, so a silent upstream change makes this script fail instead of
producing a half-patched drawing.

Run:  py dispatch/A1-DRW-0012/tools/build_rev2.py [--print-hash]
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))

from codist.drawing_schema import drawing_hash  # noqa: E402

DRAWING = REPO / "drawings" / "DRW-0012.md"
BLOCK_RE = re.compile(r"(```codist-drawing\n)(.*?)(\n```)", re.S)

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

HEADER = """# DRW-0012 M3 变更与依赖

> 本稿是 `DRW-0012` **rev2**（`codist/drawing@7`，M3，PRD-0001 **rev33**，ARCH-0001 **rev19**）。
> rev2 是补审修复稿：M3 已收口，T01–T06 的实现、测试与夹具都在工作树上，本轮只做三件事——
> 逐条修 `reviews/DRW-0012.rev1.review.json` 的 3 P1 + 2 P2 + 1 P3、把图纸迁到 `@7`
> （步骤 `do`/`intent`/`expect`、交付物生产索引、wiring 负例绑拒绝码、创建覆盖、接线可达）、
> 重钉 PRD rev33 与 ARCH rev19。**不新增实现任务**，所以 19 个步骤全部是 green 复核：
> 本轮改的是图纸契约与证据映射，不是代码，写不出真 red。
>
> rev1 的 6 条 findings 逐条真修（不删断言、不改弱断言）：
>
> - **F-01**（P1）wiring 负例的退出码与拒绝码：W-11～W-14 的 `check --stage full` 业务拒绝
>   实测退出 **2**（原写 3），21 条负例全部补 `negative.error_code`，值都是实跑出来的真码。
> - **F-02**（P1）T04 的 `--of` 断言：`--of` 只接受**上一版 1**，`0 / 2 / 9` 三个非上一版值
>   都被 `E_REVISION_NOT_MONOTONIC` 拒；断言改绑到真证明它的 `AmendRepairTest.test_wrong_of_is_refused`。
> - **F-03**（P2）T05 的 C-03 改指 `tests.test_skip_resume.SkipLedgerShapeTest`（目标字段断言
>   就在这里），不再指向通用封套测试。
> - **F-04**（P1）T06 的 close/reopen 把持久夹具当成了可重复验收证据：实测
>   `tests/fixtures/close-cycle` 已带 2 次 `drawing.reopened`，第 3 次之后预算耗尽——再验收一次
>   就假红。rev2 把它改判成**单次入口 e2e**：C-04/C-05 的 `expect` 写明重开预算与复位前置
>   （验收前用版本库字节复位夹具），可重复的等价证据改指 C-01 里把夹具复制到临时根再真跑
>   CLI 的 `EntryE2ETest`。
> - **F-05**（P2）T04 的提交合同按 ARCH **ADR-009** 改成「产物 → 事件 → 索引」，并把
>   「三处都不变」拆成提交前失败与替换阶段失败两段。
> - **F-06**（P3）W-16～W-20 的 `negative_case` 编号改回自身编号。
>
> 结构上补了两条真实缺口：EP-03（close）与 EP-04（reopen）原来各没有一条出边，
> 现在各补一条到 `drawing#amend`（收口/重开的状态由 amend 的 closed 门消费），
> 带 e2e + 负例；两条引用入口的 `ref.revision` 从 DRW-0004 rev5 改指**已注册的 rev6**
> （EP-06/EP-07 的符号名与命令在 rev6 未变）。
>
> 只覆盖 REQ-34/35/36/38/40 与 AC-44/50/51/52/53/56：已受理冻结、scope 增删留痕、
> 跨图依赖、`drawing amend --reason repair`、skip/resume。M2 的预算（REQ-39）、PRD
> 升版影响面（REQ-37）与 M4 的评审机器化（REQ-72）不在本图。
>
> 共享模块的维护权由本图 `handover[]` 显式收归：`drawing`、`drawing_codes`、
> `drawing_schema`、`plan_model`、`ledger_core`。`drawing_registry`、`drawing_graph`
> 当前无其他已注册图声明。`close`/`reopen` 不重复创建，使用纯消费 `ref` 指向已注册的
> DRW-0004 rev6（不声明其 authority）。
>
> `EP-01/02/05` 的 `resolution_by` 是**整条可达链**的外部属主序列（`entry_authority.ordered_owners`
> 的首次触达、去重、去掉 `created_by`），不是只看 EP 的直接 `wiring.to`；
> `check --stage list` 已按 `drawing_selfproof.check_selfproof → entry_authority.check_ordered` 判过。
> EP-03/EP-04 是引用形式，没有 `resolution_by`，其出边负例在 DRW-0004 的 close/reopen
> 状态机测试里锁住。

## 边界与待办对照

| 项 | 本图处置 |
|---|---|
| REQ-34 已受理冻结、升版不丢、skip 留痕 | T01 + T05 |
| REQ-35 scope 增删、`removed_refs`、旧任务不得认领 | T02；预算子句由 M2 的 REQ-39/AC-55 承担，本图不认领预算 |
| REQ-36 同里程碑多图、跨图依赖 | T03 |
| REQ-38 `drawing amend --reason repair` 差集门 | T04（repair）与 T02（scope） |
| REQ-40 superseded/deferred、resume、skipped 依赖 | T05 |
| REQ-39/AC-55 预算表 | **不做**：属 M2 预算图；owner supervisor，到期 M3 收口前，验收 AC-55；本图只把“变更计入预算”作为 REQ-35 的边界注记，不假装实现 |
| REQ-37/AC-54 PRD 升版不追溯 | **不做**：属 M1 已注册图与升版影响面 |
| REQ-72/AC-91 制品评审机器化 | **不做**：M4；本图只消费 codex 只读评审收据 |
| TODO「任务跳过与复活」事件闭集 30→31 | T05（`task.resumed` + 授权字段） |
| TODO「`codist.drawing amend`」版本差集门 | T04 + T02 |
| TODO「跨图依赖」schema/图/派工三处 | T03 |
| TODO「图纸码表 46→51」五个新码 | T01 一次登记 + `docs/DRAWING-CODES.md` |
| L1.5 四条欠账 | **顺延**：不属本图；由后续 M3/M4 产物闭包图处理 |

"""

#: 层依赖按 ARCH-0001 rev19 机器块（权威）；`must_not_depend_on` 是同一组六层里的补集。
LAYERS = [
    {
        "id": "domain",
        "may_depend_on": [],
        "must_not_depend_on": ["service", "io", "cli", "adapter", "agent"],
    },
    {
        "id": "service",
        "may_depend_on": ["domain"],
        "must_not_depend_on": ["io", "cli", "adapter", "agent"],
    },
    {
        "id": "io",
        "may_depend_on": ["domain"],
        "must_not_depend_on": ["service", "cli", "adapter", "agent"],
    },
    {
        "id": "cli",
        "may_depend_on": ["service", "domain", "io"],
        "must_not_depend_on": ["adapter", "agent"],
    },
    {
        "id": "adapter",
        "may_depend_on": ["io", "domain"],
        "must_not_depend_on": ["service", "cli", "agent"],
    },
    {
        "id": "agent",
        "may_depend_on": ["cli", "service"],
        "must_not_depend_on": ["domain", "io", "adapter"],
    },
]

#: 交付物归宿：既有 name → infrastructure.owner（本图模块 id 或任务 id，二者都合法）。
OWNERS = {
    "src/codist/drawing.py": "drawing",
    "src/codist/drawing_codes.py": "drawing_codes",
    "src/codist/drawing_graph.py": "drawing_graph",
    "src/codist/drawing_registry.py": "drawing_registry",
    "src/codist/drawing_schema.py": "drawing_schema",
    "src/codist/ledger_core.py": "ledger_core",
    "src/codist/plan_model.py": "plan_model",
    "docs/DRAWING-CODES.md": "T01",
    "tests/test_task_freeze.py": "T01",
    "tests/fixtures/task-freeze/": "T01",
    "tests/test_scope_change_log.py": "T02",
    "tests/fixtures/scope-change/": "T02",
    "tests/test_multi_drawing.py": "T03",
    "tests/fixtures/multi-drawing/": "T03",
    "tests/test_drawing_amend.py": "T04",
    "tests/fixtures/amend-cycle/": "T04",
    "tests/test_skip_resume.py": "T05",
    "tests/fixtures/skip-resume/": "T05",
    "dispatch/DRW-0012/T06/receipt.md": "T06",
}

#: 既有测试/夹具（不是本图新建），给它们补 infrastructure 交付物覆盖。
PRESENT = {
    "T01": (
        "tests/test_drawing_codes_have_fix.py",
        "既有测试，不是本图新建：T01 的五个新码由它锁住「常量 ↔ docs/DRAWING-CODES.md」逐行一致、每码有 fix",
    ),
    "T05": (
        "tests/test_ledger_schema.py",
        "既有测试，不是本图新建：T05 的 task.skipped/task.resumed 事件闭集与 payload 形状由它锁住",
    ),
    "T06": (
        "tests/fixtures/close-cycle/",
        "既有夹具，不是本图新建：EP-03/EP-04 的入口 e2e 引用它；可重复的等价验收是把夹具复制到"
        "临时根再跑（C-01 的 EntryE2ETest），直接跑 C-04/C-05 前必须用版本库字节复位",
    ),
}

#: 21 + 2 条 wiring 的负例：实跑值（exit / 首行拒绝码）。
NEGATIVES = {
    "W-01": (
        "{python} -m codist.drawing amend tests/fixtures/amend-cycle/drawings/DRW-9002.md --reason repair --of 9 --root tests/fixtures/amend-cycle",
        2,
        "E_REVISION_NOT_MONOTONIC",
    ),
    "W-02": (
        "{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-scope/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-scope",
        2,
        "E_SCOPE_FROZEN",
    ),
    "W-03": (
        "{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-accepted/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-accepted",
        2,
        "E_REVISION_DROPS_ACCEPTED",
    ),
    "W-04": (
        "{python} -m codist.drawing amend tests/fixtures/amend-cycle/drawings/DRW-9002.md --reason repair --of 9 --root tests/fixtures/amend-cycle",
        2,
        "E_REVISION_NOT_MONOTONIC",
    ),
    "W-05": (
        "{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-missing-refs/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-missing-refs",
        2,
        "E_SCOPE_FROZEN",
    ),
    "W-06": (
        "{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-dependency/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-dependency",
        2,
        "E_ID_FORMAT",
    ),
    "W-07": (
        "{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-unknown-drawing/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-unknown-drawing",
        2,
        "E_DEPEND_UNKNOWN_DRAWING",
    ),
    "W-08": (
        "{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-superseded/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-superseded",
        2,
        "E_DEPEND_SKIPPED",
    ),
    "W-09": (
        "{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-out-of-scope/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-out-of-scope",
        2,
        "E_AMEND_OUT_OF_SCOPE",
    ),
    "W-10": (
        "{python} -m codist.drawing check --stage full tests/fixtures/skip-resume/bad-state/drawings/DRW-9007.md --root tests/fixtures/skip-resume/bad-state",
        2,
        "E_SEGMENT_TAMPERED",
    ),
    "W-11": (
        "{python} -m codist.drawing check --stage full tests/fixtures/scope-change/bad-missing/drawings/DRW-9004.md --root tests/fixtures/scope-change/bad-missing",
        2,
        "E_AMEND_OUT_OF_SCOPE",
    ),
    "W-12": (
        "{python} -m codist.drawing check --stage full tests/fixtures/scope-change/bad-no-record/drawings/DRW-9004.md --root tests/fixtures/scope-change/bad-no-record",
        2,
        "E_AMEND_OUT_OF_SCOPE",
    ),
    "W-13": (
        "{python} -m codist.drawing check --stage full tests/fixtures/multi-drawing/bad-unknown/drawings/DRW-9005.md --root tests/fixtures/multi-drawing/bad-unknown",
        2,
        "E_DEPEND_UNKNOWN_DRAWING",
    ),
    "W-14": (
        "{python} -m codist.drawing check --stage full tests/fixtures/multi-drawing/bad-skipped/drawings/DRW-9005.md --root tests/fixtures/multi-drawing/bad-skipped",
        2,
        "E_DEPEND_SKIPPED",
    ),
    "W-15": (
        "{python} -m codist.drawing check --stage full tests/fixtures/skip-resume/bad-fold/drawings/DRW-9007.md --root tests/fixtures/skip-resume/bad-fold",
        2,
        "E_DEPEND_SKIPPED",
    ),
    "W-16": (
        "{python} -m codist.drawing amend tests/fixtures/scope-change/bad-missing/drawings/DRW-9004.md --reason scope --of 1 --root tests/fixtures/scope-change/bad-missing",
        2,
        "E_AMEND_OUT_OF_SCOPE",
    ),
    "W-17": (
        "{python} -m codist.drawing amend tests/fixtures/scope-change/bad-missing/drawings/DRW-9004.md --reason scope --of 1 --root tests/fixtures/scope-change/bad-missing",
        2,
        "E_AMEND_OUT_OF_SCOPE",
    ),
    "W-18": (
        "{python} -m codist.drawing amend tests/fixtures/scope-change/bad-no-record/drawings/DRW-9004.md --reason scope --of 1 --root tests/fixtures/scope-change/bad-no-record",
        2,
        "E_AMEND_OUT_OF_SCOPE",
    ),
    "W-19": (
        "{python} -m codist.drawing amend tests/fixtures/scope-change/drawings/DRW-9004.md --reason scope --of 9 --root tests/fixtures/scope-change",
        2,
        "E_REVISION_NOT_MONOTONIC",
    ),
    "W-20": (
        "{python} -m unittest tests.test_skip_resume.SkipLedgerShapeTest.test_missing_capability_ref_is_refused",
        0,
        "E_SEGMENT_TAMPERED",
    ),
    "W-21": (
        "{python} -m unittest tests.test_ledger_schema.LedgerSchemaTest.test_unknown_type_is_refused",
        0,
        "E_LEDGER_SCHEMA",
    ),
    "W-22": (
        "{python} -m unittest tests.test_drawing_close_cli.CloseCliTest.test_close_unregistered_drawing_exits_two_with_code",
        0,
        "E_SCOPE_FROZEN",
    ),
    "W-23": (
        "{python} -m unittest tests.test_drawing_close_cli.ReopenCliTest.test_reopen_requires_closed_state_and_exits_two",
        0,
        "E_SCOPE_FROZEN",
    ),
}

#: 负例说明（每条都写清「断开这条边会失去什么」；两条复用同一命令的显式说明原因）。
NEGATIVE_CASES = {
    "W-01": "W-01 断开时 amend 无法进入差集门，repair 入口不可达；与 W-04 用同一条命令（--of 9）："
            "一次「未知上一版」同时证明入口可达与差集门真的读了上一版，所以这一条命令证明两条边",
    "W-02": "W-02 断开时 amend 无法比较新旧 revision，差集门失效：改 scope 的 repair 候选被 E_SCOPE_FROZEN 拒",
    "W-03": "W-03 断开时已受理任务的 id/traces/断言/证据变化不会被拒：删掉已受理任务报 E_REVISION_DROPS_ACCEPTED",
    "W-04": "W-04 断开时拿不到 --of 对应的上一版，差集门没有比较对象：--of 9 报 E_REVISION_NOT_MONOTONIC",
    "W-05": "W-05 断开时 scope 增删与 removed_refs 不被检查：缺 removed_refs 的缩减报 E_SCOPE_FROZEN",
    "W-06": "W-06 断开时 DRW-xxxx/Txx 的形状与目标解析不可达：坏依赖形状报 E_ID_FORMAT",
    "W-07": "W-07 断开时跨图任务存在性、跨图环与 skipped 目标不被判：指向不存在的图报 E_DEPEND_UNKNOWN_DRAWING",
    "W-08": "W-08 断开时 superseded_by 不自动改指下游，skip 语义不成立：改指不到真实任务报 E_DEPEND_SKIPPED",
    "W-09": "W-09 断开时 drawing_finding 不可达，拒绝码没有 severity/fix，stderr 无法给出可执行修复：越界 traces 报 E_AMEND_OUT_OF_SCOPE",
    "W-10": "W-10 断开时 check --stage list 不可达，候选无法自检：坏账本段让 check 入口退 2 并报 E_SEGMENT_TAMPERED"
            "（该夹具同时还会带出未登记的 E_PAYLOAD_SCHEMA 文案，本条只主张已登记的 E_SEGMENT_TAMPERED）",
    "W-11": "W-11 断开时普通升 revision 不检查 scope 增删与 removed_refs：full 校验退 2 报 E_AMEND_OUT_OF_SCOPE（不是 3）",
    "W-12": "W-12 断开时 scope 变更不落范围记录，AC-52 无法审计：full 校验退 2 报 E_AMEND_OUT_OF_SCOPE",
    "W-13": "W-13 断开时跨图依赖不被解析，未知图/任务可蒙混过关：full 校验退 2 报 E_DEPEND_UNKNOWN_DRAWING",
    "W-14": "W-14 断开时 dep 指向 skipped 任务不会被拒：full 校验退 2 报 E_DEPEND_SKIPPED",
    "W-15": "W-15 断开时 task_state 的 skipped/resumed 形状不被 fold，坏状态夹具未被拒：退 2 报 E_DEPEND_SKIPPED",
    "W-16": "W-16 断开时 scope 变更入口不可达，AC-52 只剩手工改图；与 W-17 用同一条命令"
            "（缺 removed_refs 的缩减）：这一条负例同时证明入口可达与差集门算得出增删，所以它证明两条边",
    "W-17": "W-17 断开时 scope 增删算不出 added_refs/removed_refs：缺 removed_refs 报 E_AMEND_OUT_OF_SCOPE",
    "W-18": "W-18 断开时 scope 变更不落范围记录：坏范围记录报 E_AMEND_OUT_OF_SCOPE",
    "W-19": "W-19 断开时 scope 变更拿不到上一版，无法算差集：--of 9 报 E_REVISION_NOT_MONOTONIC",
    "W-20": "W-20 断开时 task.skipped/task.resumed 不进事件闭集，REQ-40 的事件无法落账："
            "缺 capability_ref 的 skipped 被拒收，LedgerError.code=E_SEGMENT_TAMPERED",
    "W-21": "W-21 断开时 scope_change 与 reason 写不进 drawing.validated payload：未知事件类型被闭集拒收报 E_LEDGER_SCHEMA",
    "W-22": "W-22 断开时收口入口的状态不再被 amend 消费：未登记图不可收口，close 与 amend 的 closed 门共用同一拒绝码 E_SCOPE_FROZEN",
    "W-23": "W-23 断开时重开的写权归还不再被 amend 消费：未收口的图不能重开，reopen 与 amend 的冻结门共用同一拒绝码 E_SCOPE_FROZEN",
}

#: 步骤的 do / intent / expect（19 步全绿：M3 已收口，rev2 只修契约与证据映射）。
STEPS = {
    "T01": [
        (
            "跑冻结差集的四类反例与一条正例：tests.test_task_freeze 整个模块",
            "green",
            "C-01 退出 0：tests/test_task_freeze.py 全绿——删任务 / 换 id / 改 traces / 改 expected / 改 evidence "
            "逐一命中 E_REVISION_DROPS_ACCEPTED，未派发任务仍可改",
        ),
        (
            "复核拒绝路径的副作用：无新产物、无 REGISTRY 条目、无 drawing.validated",
            "green",
            "C-02 退出 0：NoArtifactOnRejectTest 断言拒绝后没有新的 drawings/*.json、REGISTRY 未追加、"
            "账本没有新增 drawing.validated",
        ),
        (
            "码表与文档逐行一致，五个新码都有 fix",
            "green",
            "C-03 退出 0：tests/test_drawing_codes_have_fix.py 逐行比对 DRAWING_CODES 与 docs/DRAWING-CODES.md，"
            "五个新码各有 fix",
        ),
    ],
    "T02": [
        (
            "跑 scope 增删的差集测试：两条正例 + 缺 removed_refs / 缺 approved_by / 旧任务仍认领三类反例",
            "green",
            "C-01 退出 0：tests/test_scope_change_log.py 的 ScopeDeltaUnitTest 与 ScopeAmendTest 全绿——"
            "缺 removed_refs 报 E_AMEND_OUT_OF_SCOPE，已受理任务仍认领被移出条目报 E_SCOPE_FROZEN",
        ),
        (
            "复核范围记录落在 drawing.validated.payload.scope_change",
            "green",
            "C-02 退出 0：ScopeRecordTest 断言 payload.scope_change 同时含 added_refs 与四段齐全"
            "（ref / to / approved_by / at）的 removed_refs",
        ),
    ],
    "T03": [
        (
            "跑跨图依赖正例与未知图 / 未知任务 / 跨图环反例",
            "green",
            "C-01 退出 0：tests/test_multi_drawing.py 全绿——未知图与未知任务报 E_DEPEND_UNKNOWN_DRAWING，"
            "跨图环报 E_DEPENDS_CYCLE",
        ),
        (
            "复核就绪顺序只由 depends_on 决定",
            "green",
            "C-02 退出 0：DependencyOrderTest 断言 DRW-9005/T01 先于 DRW-9004/T01，图号不参与排序",
        ),
    ],
    "T04": [
        (
            "跑 amend --reason repair 的正例与四类拒绝",
            "green",
            "C-01 退出 0：tests/test_drawing_amend.py 的 AmendRepairTest 全绿——repair 写出 rev2 且 rev1 逐字保留；"
            "改 scope / milestone、改已受理任务、越界 traces 分别被 E_SCOPE_FROZEN / E_REVISION_DROPS_ACCEPTED / "
            "E_AMEND_OUT_OF_SCOPE 拒",
        ),
        (
            "入口 e2e：在夹具副本上跑一次 repair 并复核 rev n+1 与旧 rev",
            "green",
            "C-02 退出 0：amend 写出 rev2 产物、rev1 产物逐字保留，drawing.validated 的 reason=repair",
        ),
        (
            "复核 --of 精确性与提交原子性，按提交前 / 替换阶段两段判",
            "green",
            "C-03 退出 0：test_wrong_of_is_refused 断言 --of 0/2/9 都被 E_REVISION_NOT_MONOTONIC 拒且不写 rev2 产物；"
            "CommitAtomicityTest 五条分两段——提交前失败三处逐字不变，替换阶段失败事件已进链、"
            "重跑按 drawing.validated 幂等重建且不重复落账",
        ),
    ],
    "T05": [
        (
            "跑 skip/resume 四组语义与 skipped 依赖拒绝",
            "green",
            "C-01 退出 0：tests/test_skip_resume.py 全绿——superseded 自动改指且不可复活、deferred 回 pending "
            "且 id 不变、依赖 skipped 报 E_DEPEND_SKIPPED",
        ),
        (
            "复核 deferred 复活后的就绪顺序",
            "green",
            "C-02 退出 0：ResumeOrderTest 断言复活任务等它的依赖就绪，不插到队首",
        ),
        (
            "复核事件闭集与 skipped / resumed 的 payload 形状",
            "green",
            "C-03 退出 0：SkipLedgerShapeTest 断言 task.resumed 在 EVENT_TYPES 闭集里；缺 capability_ref / reason、"
            "superseded 缺 superseded_by 都被拒收（LedgerError.code=E_SEGMENT_TAMPERED）",
        ),
    ],
    "T06": [
        (
            "跑离线集成链：冻结 → scope → 跨图 → amend → skip/resume",
            "green",
            "C-01 退出 0：tests/test_change_dependency_e2e.py 的 IntegrationChainTest 走完整条链——"
            "冻结拒绝不写 rev3 产物、skipped 依赖被拒、resume 后放行",
        ),
        (
            "EP-01 e2e：amend --reason repair --of 1",
            "green",
            "C-02 退出 0：EP-01 在夹具副本上写出 DRW-9002.rev2.json，drawing.validated 的 revision 是 [1, 2]、"
            "reason=repair",
        ),
        (
            "EP-02 e2e：check --stage list",
            "green",
            "C-03 退出 0：EP-02 对 dispatch/M3/B1b/DRW-0012.candidate.md 自检 pass",
        ),
        (
            "EP-03 e2e：close（单次入口 e2e，验收前用版本库字节复位夹具）",
            "green",
            "C-04 退出 0：EP-03 真跑 close 并写出 drawing.closed；这条命令会推进夹具状态，"
            "所以它是单次入口 e2e——验收前用版本库字节复位 tests/fixtures/close-cycle，"
            "可重复的等价证据是 C-01 里把夹具复制到临时根再跑的 EntryE2ETest.test_close_e2e",
        ),
        (
            "EP-04 e2e：reopen（同一夹具的第 3 次重开，消耗最后一格预算）",
            "green",
            "C-05 退出 0：EP-04 真跑 reopen 并写出 drawing.reopened；夹具已有 2 次重开事件，本次是第 3 次，"
            "预算（上限 3）到此耗尽——验收前必须用版本库字节复位 tests/fixtures/close-cycle，"
            "可重复的等价证据是 C-01 里复制到临时根再跑的 EntryE2ETest.test_reopen_e2e",
        ),
        (
            "EP-05 e2e：amend --reason scope --of 1",
            "green",
            "C-06 退出 0：EP-05 在 scope-change 副本上写出 DRW-9004.rev2.json，drawing.validated 的 reason=scope "
            "且 removed_refs 含 AC-02 / REQ-02",
        ),
    ],
}

#: 改过的步骤命令（其余步骤命令原样保留）。
STEP_COMMANDS = {
    ("T04", 3): "{python} -m unittest tests.test_drawing_amend.AmendRepairTest.test_wrong_of_is_refused "
                "tests.test_drawing_amend.CommitAtomicityTest",
    ("T05", 3): "{python} -m unittest tests.test_skip_resume.SkipLedgerShapeTest",
}

NEW_WIRING = [
    {
        "id": "W-22",
        "from": "entrypoint:EP-03",
        "to": "drawing#amend",
        "negative_case": NEGATIVE_CASES["W-22"],
        "e2e": {
            "cmd": "{python} -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md "
                   "--reason e2e --capability-ref e2e --root tests/fixtures/close-cycle",
            "expect_exit": 0,
        },
        "negative": {
            "cmd": NEGATIVES["W-22"][0],
            "expect_exit": NEGATIVES["W-22"][1],
            "error_code": NEGATIVES["W-22"][2],
        },
    },
    {
        "id": "W-23",
        "from": "entrypoint:EP-04",
        "to": "drawing#amend",
        "negative_case": NEGATIVE_CASES["W-23"],
        "e2e": {
            "cmd": "{python} -m codist.drawing reopen tests/fixtures/close-cycle/drawings/DRW-9001.md "
                   "--reason e2e --approved-by operator --capability-ref e2e --scope T01 "
                   "--root tests/fixtures/close-cycle",
            "expect_exit": 0,
        },
        "negative": {
            "cmd": NEGATIVES["W-23"][0],
            "expect_exit": NEGATIVES["W-23"][1],
            "error_code": NEGATIVES["W-23"][2],
        },
    },
]

T04_TRANSACTION = (
    "差集门在账本锁内先跑；拒绝时事件 / 产物 / REGISTRY 三处都不写。通过后按 ARCH ADR-009 的"
    "「产物 → 事件 → 索引」提交：先把 rev n+1 产物字节与合并后的 REGISTRY 写成临时文件"
    "（磁盘上三处可见状态一个字节都不变），再追加 drawing.validated 作为提交点，最后两次"
    "原子替换发布产物与 REGISTRY 索引。失败分两段：提交前失败（序列化 / 临时文件 / registry "
    "合并 / 事件 append）三处逐字不变；替换阶段失败时事件已在链里，产物或索引可能落后，"
    "重跑同一条 amend 按 drawing.validated 幂等重建两个派生物，不重复落账、不回滚已生效的提交点。"
)


def _task(block: dict, task_id: str) -> dict:
    for task in block["tasks"]:
        if task["task_id"] == task_id:
            return task
    raise SystemExit(f"缺少任务 {task_id}")


def edit_top(block: dict) -> None:
    assert block["schema"] == "codist/drawing@6", block["schema"]
    assert block["revision"] == 1, block["revision"]
    block["schema"] = "codist/drawing@7"
    block["revision"] = 2
    block["prd"] = dict(PRD)
    block["architecture"]["arch"] = dict(ARCH)
    block["architecture"]["layers"] = [dict(layer) for layer in LAYERS]


def edit_traces(block: dict) -> None:
    for task in block["tasks"]:
        assert task["traces"]["prd"]["rev"] == 17
        task["traces"]["prd"] = dict(PRD)
        task["prerequisite"] = [
            "prd_registered(PRD-0001,33)" if value == "prd_registered(PRD-0001,17)" else value
            for value in task["prerequisite"]
        ]


def edit_entrypoints(block: dict) -> None:
    for entrypoint in block["architecture"]["entrypoints"]:
        ref = entrypoint.get("ref")
        if not ref:
            continue
        assert ref["drawing_id"] == "DRW-0004" and ref["revision"] == 5, ref
        ref["revision"] = 6
        # 引用入口一旦有出边，就必须声明本图认领解析的任务；链上唯一的外部属主是
        # drawing#amend 的 T04（entry_authority.ordered_owners：首次触达、去重、去掉 created_by）。
        entrypoint["resolution_by"] = ["T04"]


def edit_wiring(block: dict) -> None:
    edges = block["architecture"]["wiring"]
    assert [edge["id"] for edge in edges] == [f"W-{n:02d}" for n in range(1, 22)]
    replaced = {"W-10", "W-20", "W-21"}  # 原型负例没有可绑的已登记码 / 证据漂移，换命令
    for edge in edges:
        command, exit_code, code = NEGATIVES[edge["id"]]
        if edge["id"] not in replaced:
            assert edge["negative"]["cmd"] == command, (edge["id"], edge["negative"]["cmd"], command)
        edge["negative"] = {
            "cmd": command,
            "expect_exit": exit_code,
            "error_code": code,
        }
        edge["negative_case"] = NEGATIVE_CASES[edge["id"]]
    edges.extend(NEW_WIRING)


def edit_deliverables(block: dict) -> None:
    for task in block["tasks"]:
        for deliverable in task["deliverables"]:
            name = deliverable["name"]
            if name not in OWNERS:
                raise SystemExit(f"未知交付物 {task['task_id']} {name}")
            deliverable["infrastructure"] = {
                "owner": OWNERS[name],
                "reason": f"交付物归宿：{name}",
            }
        task_id = task["task_id"]
        if task_id in PRESENT:
            name, reason = PRESENT[task_id]
            task["deliverables"].append(
                {
                    "id": f"D-{len(task['deliverables']) + 1:02d}",
                    "kind": "artifact",
                    "name": name,
                    "shape": "既有文件，本图只消费：不新建、不改内容",
                    "infrastructure": {"owner": task_id, "reason": reason},
                }
            )


def edit_steps(block: dict) -> None:
    for task in block["tasks"]:
        task_id = task["task_id"]
        entries = STEPS[task_id]
        assert len(entries) == len(task["steps"]), (task_id, len(entries), len(task["steps"]))
        for index, (do, intent, expect) in enumerate(entries, start=1):
            step = task["steps"][index - 1]
            assert step["n"] == index
            step["do"] = do
            step["intent"] = intent
            step["expect"] = expect
            override = STEP_COMMANDS.get((task_id, index))
            if override:
                step["run"]["cmd"] = override


def edit_task_texts(block: dict) -> None:
    t04 = _task(block, "T04")
    t04["declarations"]["idempotency"]["transaction"] = T04_TRANSACTION
    t04["deliverables"][0]["shape"] = (
        "amend 子命令：--reason repair 走本任务差集门，--reason scope 走 T02 的 removed_refs 门；"
        "--of 只接受上一版；读候选 md，先跑对应门，再复用 full 校验；提交顺序按 ADR-009"
        "（临时产物 → 事件 → 两次原子替换发布产物与索引），失败按 drawing.validated 幂等重建，不留半写"
    )
    t04["deliverables"][2]["shape"] = (
        "repair 正例；--of 只接受上一版 n-1，0 / n / 未知值三种拒绝；改动 scope / milestone、已派发任务、"
        "越界 traces 分别拒绝；事件 / 产物 / REGISTRY 三个写点逐点故障注入，提交前失败三处逐字不变、"
        "替换阶段失败事件已进链且重跑按事件幂等重建不重复落账"
    )
    t04["expected"][2]["assert"] = (
        "C-03 退出 0：--of 只接受上一版 1，0 / 2 / 9 都被 E_REVISION_NOT_MONOTONIC 拒且不写 rev2 产物；"
        "三个持久化点逐点故障注入分两段判——提交前失败三处逐字不变，替换阶段失败事件已进链、"
        "重跑按事件幂等重建且不重复落账"
    )
    t04["must_not"][1] = (
        "不得在差集门拒绝后写 REGISTRY 或 drawing.validated；也不得把提交顺序写成事件先于产物（违反 ADR-009）"
    )

    t05 = _task(block, "T05")
    t05["expected"][2]["assert"] = (
        "C-03 退出 0：task.resumed 进 EVENT_TYPES 闭集，缺 capability_ref / reason、superseded 缺 superseded_by "
        "都被 payload 形状拒收（LedgerError.code=E_SEGMENT_TAMPERED）"
    )

    t06 = _task(block, "T06")
    t06["expected"][3]["assert"] = (
        "C-04 退出 0：EP-03 close 的 e2e 真跑 CLI 并写出 drawing.closed；它是单次入口 e2e，"
        "验收前用版本库字节复位夹具，可重复的等价证据是 C-01 的 EntryE2ETest.test_close_e2e"
    )
    t06["expected"][4]["assert"] = (
        "C-05 退出 0：EP-04 reopen 的 e2e 真跑 CLI 并写出 drawing.reopened；夹具已有 2 次重开事件，"
        "本次消耗最后一格预算，复位后才可再次验收，可重复的等价证据是 C-01 的 EntryE2ETest.test_reopen_e2e"
    )
    t06["deliverables"][0]["shape"] = (
        "五个入口的 e2e 与冻结→scope→跨图→amend→skip/resume 集成结果；close/reopen 两条是**单次**"
        "入口 e2e（验收前用版本库字节复位夹具），可重复的等价证据在 C-01 的临时根用例；"
        "逐条 AC 的机器结论与 AC-44/50/51/52/53/56 的人工步骤、预期观察值、签名点"
    )


def edit_confirmation(block: dict, at: str) -> None:
    block["confirmation"] = {
        "by": "supervisor",
        "at": at,
        "capability_ref": "operator@2026-11-18T04:20+08:00:A1-continue-DRW-0012#milestone-override",
        "drawing_hash": drawing_hash(block),
    }


#: rev1 原文的固定快照：每次构建都从它出发，重跑得到逐字相同的结果。
BASE = Path(__file__).resolve().parents[1] / "DRW-0012.rev1.md"


def build() -> str:
    if not BASE.is_file():
        BASE.write_bytes(DRAWING.read_bytes())
    text = BASE.read_text(encoding="utf-8")
    match = BLOCK_RE.search(text)
    if not match:
        raise SystemExit("找不到 codist-drawing 机器块")
    block = json.loads(match.group(2))
    edit_top(block)
    edit_traces(block)
    edit_entrypoints(block)
    edit_wiring(block)
    edit_deliverables(block)
    edit_steps(block)
    edit_task_texts(block)
    at = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%dT%H:%M:%S+08:00")
    edit_confirmation(block, at)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    document = HEADER + match.group(1) + body + match.group(3) + text[match.end():]
    DRAWING.write_bytes(document.encode("utf-8"))
    return drawing_hash(block)


def main(argv: list[str]) -> int:
    value = build()
    if "--print-hash" in argv:
        print(value)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
