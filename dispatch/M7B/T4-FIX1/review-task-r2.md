# M7B T4-FIX1 代码静态复审任务（r2）

说明：**所有待审源码（带精确行号）、完整 diff、上一轮 r1 评审原文、行数对照及派工写集授权已完整内联在下方。请直接基于下方内联材料做严格只读静态审查，不要调用任何 shell/文件工具，不要运行测试，不要改文件或写 Git。**

## 派工写集与授权依据（回答 r1 P2-8）

本轮派工单 `dispatch/M7B/T4-FIX1/prompt.md` 明确授权写集：
- `src/codist/alignment.py`（新增，≤340 行）
- `src/codist/{impact_points,arch_impact,closure,drawing_prd,drawing,drawing_schema,declarations}.py`、`docs/DRAWING-CODES.md`
- `tests/**`（只改 T4 相关夹具/断言：含 `tests/test_alignment_flow.py` 新增，及 `tests/test_impact_cone.py` L808–825 一处为落实 r2 P1-4「grant 不可跳过 pending 对齐」所做的 T4 断言同步；注意 `test_p0_four_points_old_cli_and_grants` 不属于 `AC-179 c1..c5`，且同步后仍区分验证了 grant 解除 `E_IMPACT_HOLD` 而非 `E_ALIGNMENT_REQUIRED`，未授权的 `T02` 与 `M1` 仍报 `E_IMPACT_HOLD`）
- `dispatch/M7B/T4/**`、`dispatch/M7B/T4-FIX1/**`

## 行数对照（相对 `HEAD=e672b80`）

| 文件 | HEAD 行数 | 当前行数 |
|---|---:|---:|
| `src/codist/alignment.py` | 0 | 338 |
| `src/codist/impact_points.py` | 345 | 400 |
| `src/codist/arch_impact.py` | 1567 | 1558 |
| `src/codist/closure.py` | 1324 | 1433 |
| `src/codist/drawing_prd.py` | 267 | 341 |
| `src/codist/drawing.py` | 1473 | 1473 |
| `src/codist/drawing_schema.py` | 1011 | 1011 |
| `src/codist/declarations.py` | 395 | 397 |
| `docs/DRAWING-CODES.md` | 588 | 588 |

## 审查目标

逐条核对上一轮 `dispatch/M7B/T4-FIX1/review/codex-r1.md` 的 9 P1 / 8 P2 是否全部闭环，并检查新改动是否引入任何 P0/P1/P2/P3 缺陷。
末尾严格输出两行：
- `P0=n P1=n P2=n P3=n`
- `CONCLUSION: pass`（P0/P1/P2 全为 0）或 `CONCLUSION: fail`


## 上一轮评审原文 `dispatch/M7B/T4-FIX1/review/codex-r1.md`

**复审不通过。** r2 P1-6 的 `rejected-overengineering` 归类成立：**不应把 `milestone_confirm` 加入无条件放行名单**。本轮仍有可从内联代码直接判定的误放行、误冻结和校验异常。以下仅为静态结论；未调用工具、未运行测试、未改文件或 Git。

**r2 逐项复核**

| r2 项 | 判定 | 依据 |
|---|---|---|
| P1-1 以普通受理冒充 align | 原误放行已修；两参数契约未闭环 | `src/codist/alignment.py:154` 现在只选注册图中的 `kind=align`。但无 `drawings` 时永不清图，`tests/test_alignment_flow.py:564` 已把该行为写成预期。 |
| P1-2 未核对变化覆盖 | **部分修复** | 保留旧认领时，锥外 align 不会清图；删掉旧认领后，`src/codist/alignment.py:162` 仍能把任意 align 当作覆盖证据。 |
| P1-3 无效 `@2` 未全冻 | 原例已修；畸形记录仍有异常路径 | `src/codist/impact_points.py:362` 检查 `problems`；`tests/test_alignment_flow.py:980` 确认夹具确实是非强制 `@2` 且产生 `E_IMPACT_SHAPE`。但门禁调用前仍会解析未经保护的锥字段。 |
| P1-3 之后的 P1-4：grant 跳过 pending | 原例已修 | `src/codist/impact_points.py:385` 先判冲突；命中 grant 不会消掉 `pol`。`tests/test_impact_cone.py:805` 起的改动区分了两个错误码。 |
| P1-5 已收口图跳过非 complete 冻结 | 原例已修 | `src/codist/impact_points.py:370` 对两个常规点位直接冻结，不再取决于 `drawing_closed`。 |
| P1-6 里程碑确认无条件放行 | **驳回原意见** | REQ-98 明定 major 阻塞确认；REQ-153 要求改删版本对过四点位强门；AC-181 c1 的豁免列表没有里程碑确认。设计第 198 行在这一点上不能覆盖已注册 PRD。 |
| P1-7 `if True` 内旧符号漏检 | 原例已修；符号判定未闭环 | `ast.walk` 能找到该定义，但既漏掉其他真实绑定，又把局部同名误当顶层符号。 |
| P2-1 部分对齐后仍冻结全锥模块 | 完整、模块互斥的样例已修 | `tests/test_alignment_flow.py:855` 同时断言 `m1` 放行、`m2` 冻结；缺失一张 pending 图的模块证据时仍会反向误放。 |
| P2-2 历史认领导致普通升版误冻结 | 原例已修 | `src/codist/alignment.py:87` 比较前后版本，`tests/test_alignment_flow.py:1105` 走真实 amend；但读不到前版时不能可靠判断删除。 |
| P2-3 不可哈希 `retires.kind` | 已修 | `src/codist/alignment.py:250` 先判字符串再查闭集；回归包含数组、对象、空值、数字。 |
| P2-4 悬空终端链接被当作已删 | 原例已修 | `src/codist/closure.py:955` 检查原路径的 `is_symlink()`；回归在支持的环境使用真链接，否则使用替身。 |

**P1 — 错误放行或错误收口**

1. **`complete` 被当成了解除 major 的通道。** `src/codist/impact_points.py:379` 在 pending 清空时直接放行 `milestone_close`；`src/codist/impact_points.py:386` 在 `pol` 为空时直接放行常规派工或注册。两处都不要求 `level != "major"`，也不要求命中 REQ-98 的解除通道。有效 `major + complete`、未收口的锥外图、无 grant，即可得到空 hold。**无对齐冲突只应解除对齐门，不应替独立 major 门作出放行决定。**
2. **最新图能自行缩小要证明的覆盖范围。** `src/codist/alignment.py:155` 用最新图的认领与一阶变化求交，而不是用锥钉住的旧、新认领确定义务。若该图因旧版认领一个已删除 REQ 入锥，新版去掉该认领，只新增锥外 align，则 `need_r/need_a` 可同时为空；第 162 行退回全部 align，第 165 行空集包含关系为真。受理无关任务即可清掉整图。二阶任务已不在最新图时也有同样的空集退路。应保留旧侧义务，并要求能关联到该义务的退役或对齐证据。
3. **派工豁免相信调用方的类型，而非被派任务。** `src/codist/arch_impact.py:1315` 仅在 `task_kind is None` 时查注册图；显式传 `task_kind="align"`，普通任务也会在 `src/codist/impact_points.py:355` 提前放行。即使自动查询，`src/codist/arch_impact.py:1278` 也只取 `/` 后的 ID，不核对前缀与 `drawing_id` 一致。唯一判定入口应以同一已注册任务的完整标识确定类型，不能让提示字段授予豁免。
4. **已有 align 可替无关的普通升版取得豁免。** `src/codist/impact_points.py:355` 检查的是候选图里“存在 align”，不是“本次 amend 引入或修改了对齐工作”。上版已有 align，本版原样携带、只新增普通 build 或改变其范围，仍会在缺记录检查前放行；直接传 `reason="align", block=None` 连存在性检查也会跳过。应核对本次修订差集，而不是整图的历史标签。
5. **`absent_symbol` 仍可为真实存在的顶层符号签收。** `src/codist/alignment.py:325` 不识别 `for` 目标。例如模块级 `for old_fn in (replacement,): pass` 执行后仍绑定可调用的 `old_fn`，扫描却返回不存在，`src/codist/closure.py:962` 不产生 gap。这与是否进入 `if` 是两个不同问题；收口需要按 Python 绑定语义检查。
6. **`additive_only` 接受了不在许可清单中的既有条款改动。** `src/codist/alignment.py:300` 允许既有 REQ 的 `source_refs` 任意尾增，也允许其 `acceptance` 尾增一个**早已存在**的 AC。后一例没有新增 REQ、没有新增 AC、没有追加 `cases`，却不产生拒绝理由。应验证新增关联确实对应本次新建条款，而不是把“列表前缀没变”等同于“契约纯增量”。
7. **注册图 JSON 的内容绑定有条件失效。** `src/codist/arch_impact.py:1259` 在事件无 `json_hash`、只有 `drawing_hash` 时，只比较 JSON **自报的** `drawing_hash`，不从读到的内容重算。改动任务 `kind` 或 traces 而保留这个字段，文档仍会进入任务类型和 pending 判定。相比之下，第 1268 行的 Markdown 回退确实重算哈希。对这种事件应验证内容，无法验证则不能授予豁免。
8. **缺少 pending 图文档时，可能错误释放共享模块。** `src/codist/arch_impact.py:1286` 静默略过读不到的图；`src/codist/alignment.py:175` 随后把缺文档视为空模块集。若已对齐图 A 与仍 pending 的图 B 共享 `m`，仅 A 文档可读，第 177 行会从 `rem_m` 删除 `m`，使第三张图对 `m` 的普通派工放行。**未读到 B 的模块表，不是 B 不使用 `m` 的证据。**
9. **缺失前版文档时，删除锥内认领不可见。** `src/codist/alignment.py:89` 在 `prior_block is None` 时只返回候选图现存引用。记录后新建的图曾认领 `REQ-01`，下一版删掉该认领；若前版注册文档无法读取，候选图又没有其他冲突，则第 225 行查不到本次删除，唯一影响面判定会放行。既有图无法取得可信前版时，应报告无法证明差集，而不是按新增图处理。

**P2 — 误冻结、异常和回归证据**

1. **AST 扫描跨越词法作用域。** `src/codist/alignment.py:320` 无差别进入函数和类。顶层 `old_fn` 已删，仅在 `def helper()` 内有同名局部函数，也会阻塞退役；`Other.old_fn` 同样不应证明模块顶层 `old_fn` 存在。应遍历同一作用域里的控制流，只在匹配点分名称时进入相应类体。
2. **畸形锥可在返回约定拒绝码前抛异常。** `src/codist/arch_impact.py:1285` 对 `first_order/second_order` 直接调用 `.get()`；例如 `first_order` 为非空 JSON 数组会抛 `AttributeError`。第 1318 行在调用 `alignment_gate` **之前**求值 `_cone_drawing_docs(...)`，所以已有校验 findings 也不能保护该路径。应先返回无效记录的门禁结果，再为有效 complete 锥加载图纸。
3. **合法 JSON 路径可让收口异常退出。** `src/codist/alignment.py:31` 接受含 NUL 的路径字符串；`src/codist/closure.py:951` 的 `resolve()` 在异常处理之外。该输入能通过 retires 形状检查，随后产生路径异常而非 `E_ALIGN_RETIRE_REQUIRED`。注册应拒绝 NUL，收口也应把路径解析失败转为 gap。
4. **注册和收口用不同基线复核同一个 `additive_only`。** `src/codist/drawing_prd.py:88` 优先取该图过去所钉的 PRD；`src/codist/closure.py:912` 取全局最近较低 PRD。图从 rev1 跳钉 rev3、某条款在 rev2 改动而 rev3 恢复时，注册比较 1→3 可通过，收口比较 2→3 却拒绝。两处应使用同一个可复核的版本对。
5. **两参数 `pending(cone, events)` 不再实现设计第 194 行的语义。** `src/codist/alignment.py:149` 没有 `drawings` 就不会认定任何图已对齐。保守处理比猜类型安全，但 `tests/test_alignment_flow.py:564` 明确表明：同一已受理状态，两参数结果仍 pending，三参数结果已清。应把注册快照改为必需输入并同步设计和消费者，或补足可从事件验证的类型与覆盖证据。
6. **混合任务回归没有证明“只受理 align 即解冻”。** `tests/test_alignment_flow.py:928` 先受理 build，第 930 行再受理 align，正例实际上是“两者都受理”。把实现改回“混合修订必须全部受理”，这组断言仍能通过。应从同一未受理快照分两支，分别只受理 build、只受理 align。
7. **里程碑正例没有隔离所声称的条件。** `tests/test_alignment_flow.py:997` 先写入包含 `M1` 的 grant，第 1003 行又未传 `milestone`。该断言只证明“存在 grant 且没有指定目标时返回空 hold”，不能单独证明“无 grant 的具体里程碑不因 pending 本身被挡”。应在写 grant 前指定里程碑，并断言 pending 非空；另测独立 major 门仍能拒绝。这一证据缺口**不改变**对 r2 P1-6 的 PRD 裁定。
8. **补丁越出已列写集。** 设计第 191 行未列 `src/codist/declarations.py:106` 和 `tests/test_impact_cone.py:805`，完整 diff 却修改了两者，后者还改变了既有派工预期。修改可以有技术理由，但内联材料未给出批准扩写集的记录；应补上授权及 PRD 对照，不能把修改后的旧断言算作未变的独立证据。

**行数与证据边界。** 按内联行号及所给全文件行数，`alignment.py` 为 **340/340**，`impact_points.py` 为 **400/400**，`closure.py` 为 **1439/1440**，分别余 **0、0、1** 行，三项均合规。`arch_impact.py` 只给出当前总行数，不能据此证明相对基线净增 ≤ 0。所列历史测试位置是旁证，不是本轮执行收据；P1-6 的裁定依据是已注册 PRD，而非假定测试已通过。

P0=0 P1=9 P2=8 P3=0
CONCLUSION: fail

## 权威已注册 PRD 条款（`prd/PRD-0001.rev36.json`）

```json
{
  "requirements": [
    {
      "acceptance": [
        "AC-119",
        "AC-120"
      ],
      "origin": "user",
      "req_id": "REQ-98",
      "source_refs": [
        "codist/2026-11-05-architecture-milestones#09"
      ],
      "statement": "影响面处置按等级执行：none 不阻塞、不重钉；minor 只让受影响集合调整；major 除已完工图纸（drawing.closed 且未 reopen）外全部重钉重确认，并阻塞里程碑确认、图纸注册与升版、派工请求、里程碑收口。解除只有四条通道：新 PRD 与新 ARCH 均注册且判定非 major；PRD 回滚（新 revision + revert_of）；再升版后判定非 major；operator 授权的独立任务（记录 scope 与到期，只放行该任务，不清除 hold）。受影响的已完工图纸记复验债务；阻塞状态必须可查询；PRD 与 ARCH 自身的注册不受下游阻塞影响。"
    },
    {
      "acceptance": [
        "AC-179"
      ],
      "origin": "user",
      "req_id": "REQ-153",
      "source_refs": [
        "codist/2026-11-21-m7b-impact-alignment#01"
      ],
      "statement": "凡 (prd_rev, arch_rev) 新对修改或删除 REQ/AC，必须落盘 codist/impact@2 作为四点位强门；impact@1 只读。记录必含 cone{inputs[],sha256,status,first_order,second_order}，inputs[] 钉死上下对 PRD/ARCH 与已注册图纸最新版并按 (kind,id,rev,hash) 排序算哈希，每项须有对应注册事件；后续改源码或注册无关图不得改哈希。新增不进锥；改删取旧并新认领；二阶反向闭包，three_defenses 逐项覆盖带证据，否则退 2。"
    },
    {
      "acceptance": [
        "AC-181"
      ],
      "origin": "user",
      "req_id": "REQ-155",
      "source_refs": [
        "codist/2026-11-21-m7b-impact-alignment#03"
      ],
      "statement": "四点位收敛至 impact_points 并 fail-closed：缺记录或 status 非 complete 冻结常规 build/fix；complete 只冻结与待对齐集合相交目标。hold 不阻塞补录 impact@2、align amend 与对齐收口，但仍受独立门约束。新 drawing_id 可认领被改 REQ，依赖待对齐图被拒；老图新版本改锥内条款须 amend --reason align。TASK_KINDS 加 align，retires 非空且只取四种可解析谓词（详见 AC-181）；注册豁免 align 目标 AC 可达。"
    }
  ],
  "acceptance": [
    {
      "ac_id": "AC-119",
      "criterion": "三档 × 四个阻塞点的正反例矩阵；已完工图纸豁免、重开后恢复阻塞。",
      "verify": {
        "cmd": "{python} -m unittest tests.test_arch_impact_gate",
        "expect_exit": 0,
        "kind": "command"
      }
    },
    {
      "ac_id": "AC-179",
      "criterion": "冲击锥钉死输入（由 T3 交付后生效）：c1 T0 首对 @1 升 @2 后 impact_cone check 通过且新建 @1 被拒；c2 cone.inputs 乱序重排后 sha256 稳定；c3 记录后改源码或注册无关新图 check 仍 0；c4 删除被旧图认领的 REQ 按旧并新认领不判 degraded_unknown，两侧均空才判 degraded_unknown；c5 篡改 sha256、把 inputs 换成未注册版本并重算自洽 sha256、漏答二阶或证据路径缺失均精确拒绝退 2。",
      "verify": {
        "cases": [
          {
            "cmd": "{python} -m unittest tests.test_impact_cone.ImpactCone.test_c1",
            "expect_exit": 0,
            "id": "c1"
          },
          {
            "cmd": "{python} -m unittest tests.test_impact_cone.ImpactCone.test_c2",
            "expect_exit": 0,
            "id": "c2"
          },
          {
            "cmd": "{python} -m unittest tests.test_impact_cone.ImpactCone.test_c3",
            "expect_exit": 0,
            "id": "c3"
          },
          {
            "cmd": "{python} -m unittest tests.test_impact_cone.ImpactCone.test_c4",
            "expect_exit": 0,
            "id": "c4"
          },
          {
            "cmd": "{python} -m unittest tests.test_impact_cone.ImpactCone.test_c5",
            "expect_exit": 0,
            "id": "c5"
          }
        ],
        "kind": "cases"
      }
    },
    {
      "ac_id": "AC-181",
      "criterion": "对齐流与跃迁证明（由 T4–T5 交付后生效）：c1 缺记录或 degraded_unknown 冻结常规 build/fix，complete 精准放行非冲突目标且收敛动作（补录 impact@2、align amend、对齐派工/收口）放行，但 ARCH 未注册、签名缺失、P0/P1 债务等独立门仍可拒；c2 记录后新 drawing_id 可认领被改 REQ 但依赖待对齐图被拒，既有图新版本改锥内条款须走 amend --reason align；c3 kind:align 要求 declarations.retires 非空且每项只取 absent_symbol{path,symbol}、absent_literal{path,literal}（literal 长度不少于 3）、absent_file{path}、additive_only 之一，伪造 additive_only 被拒；注册时仅豁免 align 认领的目标 AC 可达（同图其他 AC 不豁免），收口时目标 AC 实跑通过且所列项全部成立；c4 align 从注册到删旧符号收口全闭环；c5 AST 全码扫描三分类完整且 8 场景族零 override 触发并解除；c6 六处 AC 收紧在隔离根闭环通过。",
      "verify": {
        "cases": [
          {
            "cmd": "{python} -m unittest tests.test_alignment_flow.AlignmentFlow.test_c1",
            "expect_exit": 0,
            "id": "c1"
          },
          {
            "cmd": "{python} -m unittest tests.test_alignment_flow.AlignmentFlow.test_c2",
            "expect_exit": 0,
            "id": "c2"
          },
          {
            "cmd": "{python} -m unittest tests.test_alignment_flow.AlignmentFlow.test_c3",
            "expect_exit": 0,
            "id": "c3"
          },
          {
            "cmd": "{python} -m unittest tests.test_alignment_flow.AlignmentFlow.test_c4",
            "expect_exit": 0,
            "id": "c4"
          },
          {
            "cmd": "{python} -m unittest tests.test_gate_liveness.GateLiveness.test_c5",
            "expect_exit": 0,
            "id": "c5"
          },
          {
            "cmd": "{python} -m unittest tests.test_six_ac_tightening_e2e.SixAcTighteningE2E.test_c6",
            "expect_exit": 0,
            "id": "c6"
          }
        ],
        "kind": "cases"
      }
    }
  ]
}
```

## `src/codist/alignment.py`（全文件，338 行）

```python
1: """冲击锥对齐流纯领域判定（M7B T4 / REQ-155 / AC-181）。纯 domain：零 I/O、零时钟、全排序（R22）。"""
2: 
3: from __future__ import annotations
4: 
5: import ast
6: import re
7: from collections.abc import Iterable, Mapping, Sequence
8: from typing import Any
9: 
10: from . import drawing_schema, slice_digest
11: from .canonical import canonical_bytes
12: from .drawing_codes import drawing_finding
13: 
14: CODE_ALIGN_REQUIRED = "E_ALIGNMENT_REQUIRED"
15: CODE_RETIRE_REQUIRED = "E_ALIGN_RETIRE_REQUIRED"
16: RETIRE_KINDS = frozenset({"absent_symbol", "absent_literal", "absent_file", "additive_only"})
17: _SYMBOL_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*\Z")
18: 
19: def _str_list(items: Any) -> list[str]:
20:     return sorted({x for x in (items or ()) if isinstance(x, str) and x.strip()})
21: 
22: def _is_rev(value: Any) -> bool:
23:     return isinstance(value, int) and not isinstance(value, bool) and value >= 1
24: 
25: def is_safe_rel_path(value: Any) -> bool:
26:     return isinstance(value, str) and bool(t := value.strip()) and t == value and not (t.startswith(("/", "\\")) or ":" in t or "\\" in t or any(ord(c) < 32 for c in t)) and all(p and p not in (".", "..") for p in t.split("/"))
27: def _task_refs(task: Mapping[str, Any]) -> tuple[set[str], set[str]]:
28:     tr = task.get("traces") if isinstance(task.get("traces"), Mapping) else {}
29:     return ({r for r in (tr.get("req_refs") or ()) if isinstance(r, str) and r}, {a for a in (tr.get("ac_refs") or ()) if isinstance(a, str) and a})
30: def _drawing_refs(doc: Mapping[str, Any]) -> tuple[set[str], set[str]]:
31:     sc = doc.get("scope") if isinstance(doc.get("scope"), Mapping) else {}
32:     reqs, acs = {r for r in (sc.get("req_refs") or ()) if isinstance(r, str) and r}, {a for a in (sc.get("ac_refs") or ()) if isinstance(a, str) and a}
33:     for tr, ta in (_task_refs(t) for t in (doc.get("tasks") or ()) if isinstance(t, Mapping)):
34:         reqs, acs = reqs | tr, acs | ta
35:     return reqs, acs
36: def has_align_task(block: Mapping[str, Any] | None) -> bool:
37:     return isinstance(block, Mapping) and any(isinstance(t, Mapping) and t.get("kind") == "align" for t in (block.get("tasks") or ()))
38: 
39: def has_new_align_work(block: Mapping[str, Any] | None, prior_block: Mapping[str, Any] | None, *, is_existing: bool = False) -> bool:
40:     """校验 ``--reason align`` 确由本次修订新增/改动了 ``kind:align`` 工作，且未夹带新非 align 任务。"""
41:     if not isinstance(block, Mapping):
42:         return False
43:     if not (is_existing or (_is_rev(block.get("revision")) and int(block["revision"]) >= 2)):
44:         return has_align_task(block)
45:     if not isinstance(prior_block, Mapping):
46:         return False
47:     pt = {t["task_id"]: t for t in (prior_block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
48:     ct = {t["task_id"]: t for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
49:     return any(t.get("kind") == "align" and (tid not in pt or canonical_bytes(pt[tid]) != canonical_bytes(t)) for tid, t in ct.items()) and not any(tid not in pt and t.get("kind") != "align" for tid, t in ct.items())
50: 
51: def align_claimed_acs(block: Mapping[str, Any] | None) -> set[str]:
52:     """仅返回 ``kind: "align"`` 任务在 ``traces.ac_refs`` 认领的目标 AC 集合。"""
53:     return {a for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and isinstance(tr := t.get("traces"), Mapping) for a in (tr.get("ac_refs") or ()) if isinstance(a, str) and a.strip()} if isinstance(block, Mapping) else set()
54: 
55: def is_existing_drawing(drawing_id: Any, events: Iterable[Mapping[str, Any]] | None) -> bool:
56:     return bool(isinstance(drawing_id, str) and drawing_id and any(isinstance(ev, Mapping) and ev.get("type") == "drawing.validated" and isinstance(p := ev.get("payload"), Mapping) and p.get("drawing_id") == drawing_id for ev in (events or ())))
57: 
58: def drawing_cross_targets(block: Mapping[str, Any] | None) -> tuple[set[str], set[str]]:
59:     """提取本图指向其他图纸的跨图 ``ref`` 与 ``depends_on``（排除自引用）。"""
60:     if not isinstance(block, Mapping):
61:         return set(), set()
62:     sid = block.get("drawing_id") if isinstance(block.get("drawing_id"), str) else None
63:     arch = block.get("architecture") if isinstance(block.get("architecture"), Mapping) else {}
64:     ref_d = {tid for ep in (arch.get("entrypoints") or ()) if isinstance(ep, Mapping) and isinstance(ref := ep.get("ref"), Mapping) and isinstance(tid := ref.get("drawing_id"), str) and tid and tid != sid}
65:     deps = [p for t in (block.get("tasks") or ()) if isinstance(t, Mapping) for d in (t.get("depends_on") or ()) if (p := drawing_schema.dependency_ref(d)) is not None and p[0] is not None and p[0] != sid]
66:     return ref_d | {p[0] for p in deps}, {f"{p[0]}/{p[1]}" for p in deps}
67: 
68: def _doc_modules(doc: Mapping[str, Any] | None) -> set[str] | None:
69:     if not isinstance(doc, Mapping) or not isinstance(arch := doc.get("architecture"), Mapping) or not isinstance(mods := arch.get("modules"), list):
70:         return None
71:     return {m["id"] for m in mods if isinstance(m, Mapping) and isinstance(m.get("id"), str) and m["id"]}
72: 
73: def _doc_module_paths(doc: Mapping[str, Any] | None) -> set[str]:
74:     mods = doc.get("architecture").get("modules") if isinstance(doc, Mapping) and isinstance(doc.get("architecture"), Mapping) else ()
75:     return {p for m in (mods or ()) if isinstance(m, Mapping) for p in ((m["path_prefix"].strip(),) if isinstance(m.get("path_prefix"), str) and m["path_prefix"].strip() else ()) + ((f"src/codist/{m['id'].strip()}.py",) if isinstance(m.get("id"), str) and m["id"].strip() else ())}
76: 
77: def _task_retires_target(task: Mapping[str, Any], target_paths: set[str]) -> bool:
78:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
79:     return any(isinstance(i, Mapping) and i.get("kind") in ("absent_symbol", "absent_literal", "absent_file") and isinstance(p := i.get("path"), str) and (p in target_paths or any(p.startswith(tp.rstrip("/") + "/") for tp in target_paths)) for i in (decl.get("retires") if isinstance(decl.get("retires"), list) else ()))
80: 
81: def _changed_drawing_refs(block: Mapping[str, Any], prior_block: Mapping[str, Any]) -> tuple[set[str], set[str]]:
82:     (cr, ca), (pr, pa) = _drawing_refs(block), _drawing_refs(prior_block)
83:     diff_r, diff_a = cr ^ pr, ca ^ pa
84:     pt = {t["task_id"]: t for t in (prior_block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
85:     ct = {t["task_id"]: t for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
86:     for tid in set(pt) | set(ct):
87:         p_t, c_t = pt.get(tid), ct.get(tid)
88:         if p_t is None or c_t is None or canonical_bytes(p_t) != canonical_bytes(c_t):
89:             for tr, ta in (_task_refs(t) for t in (p_t, c_t) if isinstance(t, Mapping)):
90:                 diff_r, diff_a = diff_r | tr, diff_a | ta
91:     return diff_r, diff_a
92: 
93: def pending(cone: Mapping[str, Any], events: Iterable[Mapping[str, Any]] | None, drawings: Mapping[str, Mapping[str, Any]], *, pinned_drawings: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, list[str]]:
94:     """计算锥内 ``first_order ∪ second_order`` 尚未被已受理 ``align`` 任务覆盖的集合（须注入已核验图纸快照）。"""
95:     fo, so = (cone.get(k) if isinstance(cone.get(k), Mapping) else {} for k in ("first_order", "second_order"))
96:     fo_d, so_d = set(_str_list(fo.get("drawings"))), set(_str_list(so.get("drawings")))
97:     fo_t, so_t = set(_str_list(fo.get("tasks"))), set(_str_list(so.get("tasks")))
98:     fo_m, so_m = set(_str_list(fo.get("modules"))), set(_str_list(so.get("modules")))
99:     fo_r, fo_a = set(_str_list(fo.get("reqs"))), set(_str_list(fo.get("acs")))
100:     cone_d, cone_t, cone_m = fo_d | so_d, fo_t | so_t, fo_m | so_m
101:     cone_seq = cone.get("ledger_seq") if _is_rev(cone.get("ledger_seq")) else None
102:     pinned_revs, head_prd_rev = {}, 0
103:     for e in cone.get("inputs") or ():
104:         if isinstance(e, Mapping) and isinstance(e.get("id"), str) and _is_rev(e.get("rev")):
105:             if e.get("kind") == "drawing":
106:                 pinned_revs[e["id"]] = max(pinned_revs.get(e["id"], 0), int(e["rev"]))
107:             elif e.get("kind") == "prd":
108:                 head_prd_rev = max(head_prd_rev, int(e["rev"]))
109:     pre_tasks, post_orders, latest_post_rev, accepted = {}, {}, {}, {}
110:     for idx, ev in enumerate(ev for ev in (events or ()) if isinstance(ev, Mapping)):
111:         etype, p = ev.get("type"), ev.get("payload")
112:         if not isinstance(p, Mapping):
113:             continue
114:         order = int(ev["seq"]) if _is_rev(ev.get("seq")) else idx
115:         if etype == "drawing.validated" and isinstance(did := p.get("drawing_id"), str) and _is_rev(rev := p.get("revision")):
116:             tids = {t for t in (p.get("task_ids") or ()) if isinstance(t, str) and t}
117:             after = (order > cone_seq) if cone_seq is not None else (int(rev) > pinned_revs.get(did, 0))
118:             prd_rev = p.get("prd").get("rev") if isinstance(p.get("prd"), Mapping) else None
119:             if not after:
120:                 pre_tasks.setdefault(did, set()).update(tids)
121:             elif not (head_prd_rev > 0 and _is_rev(prd_rev) and int(prd_rev) < head_prd_rev):
122:                 latest_post_rev[did] = max(latest_post_rev.get(did, 0), int(rev))
123:                 dm = post_orders.setdefault(did, {})
124:                 for tid in tids - pre_tasks.get(did, set()):
125:                     dm.setdefault(tid, order)
126:         elif etype == "task.accepted" and isinstance(tid := p.get("task_id"), str) and tid.strip():
127:             did = p.get("drawing_id") if isinstance(p.get("drawing_id"), str) and p.get("drawing_id") else None
128:             if did is None and "/" in tid:
129:                 did, tid = tid.split("/", 1)
130:             if did is not None:
131:                 accepted.setdefault(did, set()).add((order, tid))
132:     aligned_d: set[str] = set()
133:     for did in sorted(cone_d):
134:         doc, pdoc = drawings.get(did), (pinned_drawings or {}).get(did)
135:         d_prd = doc.get("prd").get("rev") if isinstance(doc, Mapping) and isinstance(doc.get("prd"), Mapping) else None
136:         if not isinstance(doc, Mapping) or doc.get("revision") != latest_post_rev.get(did) or (head_prd_rev > 0 and _is_rev(d_prd) and int(d_prd) < head_prd_rev):
137:             continue
138:         dm = post_orders.get(did, {})
139:         align_tasks = [t for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and isinstance(t.get("task_id"), str) and t["task_id"] in dm]
140:         doc_r, doc_a = _drawing_refs(doc)
141:         mod_paths = _doc_module_paths(pdoc) | _doc_module_paths(doc)
142:         if did in fo_d:
143:             pr, pa = _drawing_refs(pdoc) if isinstance(pdoc, Mapping) else (set(), set())
144:             need_r, need_a = (doc_r | pr) & fo_r, (doc_a | pa) & fo_a
145:             if (fo_r or fo_a) and not (need_r or need_a):
146:                 continue
147:         else:
148:             so_tids = {t.split("/", 1)[1] for t in so_t if t.startswith(f"{did}/")}
149:             so_ts = [t for src in (doc, pdoc) if isinstance(src, Mapping) for t in (src.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") in so_tids]
150:             if so_tids and not so_ts:
151:                 continue
152:             need_r, need_a = (set().union(*(_task_refs(t)[0] for t in so_ts)) if so_ts else set()), (set().union(*(_task_refs(t)[1] for t in so_ts)) if so_ts else set())
153:         rel = [t for t in align_tasks if (_task_refs(t)[0] & need_r) or (_task_refs(t)[1] & need_a) or (((need_r - doc_r) or (need_a - doc_a)) and _task_retires_target(t, mod_paths))] if (need_r or need_a) else align_tasks
154:         acc = accepted.get(did, set())
155:         if not (rel and all(any(o >= dm[t["task_id"]] and (cone_seq is None or o > cone_seq) for o, at in acc if at == t["task_id"]) for t in rel)):
156:             continue
157:         cov_r, cov_a = set().union(*(_task_refs(t)[0] for t in rel)), set().union(*(_task_refs(t)[1] for t in rel))
158:         miss_r, miss_a = need_r - cov_r, need_a - cov_a
159:         if not (miss_r or miss_a) or (not ((miss_r & doc_r) or (miss_a & doc_a)) and any(_task_retires_target(t, mod_paths) for t in rel)):
160:             aligned_d.add(did)
161:     rem_d, rem_t, rem_m = cone_d - aligned_d, {t for t in cone_t if t.split("/", 1)[0] not in aligned_d}, set()
162:     if rem_d or rem_t:
163:         rem_ml = [_doc_modules(drawings.get(d)) for d in rem_d]
164:         if all(m is not None for m in rem_ml):
165:             if not fo_d or (fo_d & rem_d) or (not rem_d and (fo_t & rem_t)):
166:                 rem_m |= fo_m
167:             if not so_d or (so_d & rem_d) or (not rem_d and (so_t & rem_t)):
168:                 rem_m |= so_m
169:             al_m = set().union(*(m for d in aligned_d if (m := _doc_modules(drawings.get(d))) is not None)) if aligned_d else set()
170:             rm_m = set().union(*(m for m in rem_ml if m is not None)) if rem_ml else set()
171:             rem_m = (rem_m - (al_m - rm_m)) | (cone_m & rm_m)
172:         else:
173:             rem_m = set(cone_m)
174:     return {"drawings": sorted(rem_d), "tasks": sorted(rem_t), "modules": sorted(rem_m), "reqs": sorted(fo_r), "acs": sorted(fo_a), "aligned_drawings": sorted(cone_d & aligned_d)}
175: 
176: def is_cleared(cone: Mapping[str, Any], pend: Mapping[str, Any]) -> bool:
177:     return isinstance(cone, Mapping) and cone.get("status") == "complete" and not (pend.get("drawings") or ()) and not (pend.get("tasks") or ())
178: 
179: def dispatch_conflicts(pend: Mapping[str, Any], *, drawing_id: str | None = None, task: str | None = None, modules: Iterable[str] | None = ()) -> list[str]:
180:     p_d, p_t, p_m = set(pend.get("drawings") or ()), set(pend.get("tasks") or ()), set(pend.get("modules") or ())
181:     if not (p_d or p_t or p_m):
182:         return []
183:     if drawing_id is None:
184:         return ["派工目标无法定位图纸，且存在待对齐集合（fail-closed）"]
185:     reasons = ([f"图纸 {drawing_id} 仍在待对齐集合中，请先完成 kind:align 任务"] if drawing_id in p_d else []) + ([f"任务 {task} 仍在待对齐集合中"] if (task is not None and task in p_t) else [])
186:     if modules is None:
187:         reasons.append(f"读不到 {drawing_id} 声明的模块集合，无法证明与待对齐模块无交集")
188:     elif touched := sorted(set(modules) & p_m):
189:         reasons.append(f"目标引用了待对齐模块 {touched}")
190:     return reasons
191: 
192: def check_drawing_policy(block: Mapping[str, Any] | None, cone: Mapping[str, Any], pend: Mapping[str, Any], *, reason: str | None = None, is_existing: bool = False, drawing_id: str | None = None, modules: Iterable[str] | None = (), prior_block: Mapping[str, Any] | None = None) -> list[dict[str, str]]:
193:     """记录后图纸注册策略（设计 §3 T4 第 3 条）：区分锥内图 / 新 drawing_id / 既有图新版本。"""
194:     del cone
195:     did = block.get("drawing_id") if isinstance(block, Mapping) and isinstance(block.get("drawing_id"), str) else drawing_id
196:     if reason == "align":
197:         return [] if has_new_align_work(block, prior_block, is_existing=is_existing) else [drawing_finding(CODE_ALIGN_REQUIRED, "/tasks", "drawing amend --reason align 须相对可信前版新增或改动 kind:\"align\" 任务且不得夹带新非 align 任务")]
198:     p_d, p_t, p_m = set(pend.get("drawings") or ()), set(pend.get("tasks") or ()), set(pend.get("modules") or ())
199:     if did is not None and did in p_d:
200:         return [drawing_finding(CODE_ALIGN_REQUIRED, "/drawing_id", f"锥内图纸 {did} 的新版本只能经 drawing amend --reason align 注册")]
201:     ref_d, ref_t = drawing_cross_targets(block)
202:     if dep_hits := sorted((ref_d & p_d) | (ref_t & p_t)):
203:         return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture", f"跨图依赖或入口引用指向待对齐集合 {dep_hits}，须待被依赖方对齐完成后再注册")]
204:     if not (is_existing or (isinstance(block, Mapping) and _is_rev(block.get("revision")) and int(block["revision"]) >= 2)):
205:         return []
206:     if block is not None and (pend.get("reqs") or pend.get("acs")):
207:         if prior_block is None:
208:             return [drawing_finding(CODE_ALIGN_REQUIRED, "/revision", f"读不到既有图纸 {did or ''} 的可信上一版注册文档，无法证明未增改或删除锥覆盖条款")]
209:         cand_r, cand_a = _changed_drawing_refs(block, prior_block)
210:         if touched := sorted((cand_r & set(pend.get("reqs") or ())) | (cand_a & set(pend.get("acs") or ()))):
211:             return [drawing_finding(CODE_ALIGN_REQUIRED, "/scope", f"既有图纸 {did or ''} 新版本涉及锥覆盖条款 {touched}，必须走 drawing amend --reason align 并落 impact@2")]
212:     if p_m:
213:         if modules is None:
214:             return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture/modules", "读不到模块集合，无法证明与待对齐模块无交集")]
215:         if hit_m := sorted(set(modules) & p_m):
216:             return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture/modules", f"既有图纸 {did or ''} 涉及待对齐模块 {hit_m}，必须走 drawing amend --reason align")]
217:     return []
218: 
219: def validate_retires(task: Mapping[str, Any], path: str = "/declarations/retires") -> list[dict[str, str]]:
220:     """校验 ``kind: "align"`` 的 ``declarations.retires[]`` 四谓词闭集与形状。"""
221:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
222:     if "retires" not in decl:
223:         return [drawing_finding(CODE_RETIRE_REQUIRED, path, "kind:\"align\" 任务必须声明非空 declarations.retires[]")] if task.get("kind") == "align" else []
224:     raw = decl.get("retires")
225:     if not isinstance(raw, list) or not raw:
226:         return [drawing_finding(CODE_RETIRE_REQUIRED, path, "declarations.retires 必须是非空对象数组")]
227:     findings: list[dict[str, str]] = []
228:     for idx, item in enumerate(raw):
229:         sub = f"{path}/{idx}"
230:         if not isinstance(item, Mapping):
231:             findings.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "retires 条目必须是对象"))
232:         elif not isinstance(kind := item.get("kind"), str) or kind not in RETIRE_KINDS:
233:             findings.append(drawing_finding(CODE_RETIRE_REQUIRED, f"{sub}/kind", f"retires 谓词只允许 {sorted(RETIRE_KINDS)}，实际 {item.get('kind')!r}"))
234:         elif kind == "absent_symbol" and (set(item) != {"kind", "path", "symbol"} or not is_safe_rel_path(item.get("path")) or not isinstance(item.get("symbol"), str) or _SYMBOL_RE.fullmatch(item["symbol"]) is None):
235:             findings.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "absent_symbol 须写合法仓库相对 path 与 Python 符号名 symbol"))
236:         elif kind == "absent_literal" and (set(item) != {"kind", "path", "literal"} or not is_safe_rel_path(item.get("path")) or not isinstance(lit := item.get("literal"), str) or len(lit) < 3 or not lit.strip()):
237:             findings.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "absent_literal 须写合法仓库相对 path 与长度 ≥ 3 的非空白 literal"))
238:         elif kind == "absent_file" and (set(item) != {"kind", "path"} or not is_safe_rel_path(item.get("path"))):
239:             findings.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "absent_file 须写合法仓库相对 path"))
240:         elif kind == "additive_only" and set(item) != {"kind"}:
241:             findings.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "additive_only 不允许附带多余字段"))
242:     return findings
243: 
244: def has_additive_only(task: Mapping[str, Any]) -> bool:
245:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
246:     return isinstance(raw := decl.get("retires"), list) and any(isinstance(i, Mapping) and i.get("kind") == "additive_only" for i in raw)
247: 
248: def _is_cases_append_only(old_ac: Mapping[str, Any], new_ac: Mapping[str, Any]) -> bool:
249:     ov, nv = old_ac.get("verify"), new_ac.get("verify")
250:     if canonical_bytes({k: v for k, v in old_ac.items() if k != "verify"}) != canonical_bytes({k: v for k, v in new_ac.items() if k != "verify"}) or not (isinstance(ov, Mapping) and isinstance(nv, Mapping) and ov.get("kind") == "cases" and nv.get("kind") == "cases") or canonical_bytes({k: v for k, v in ov.items() if k != "cases"}) != canonical_bytes({k: v for k, v in nv.items() if k != "cases"}):
251:         return False
252:     oc, nc = ov.get("cases"), nv.get("cases")
253:     return isinstance(oc, list) and isinstance(nc, list) and len(nc) >= len(oc) and canonical_bytes(nc[:len(oc)]) == canonical_bytes(oc)
254: 
255: def is_additive_only(prev_prd: Mapping[str, Any], curr_prd: Mapping[str, Any], req_refs: Iterable[str], ac_refs: Iterable[str]) -> tuple[bool, list[str]]:
256:     """基于 ``slice_digest`` 判定任务认领的变更是否纯增量（仅新增 REQ/AC 或在既有 ``cases`` 末尾追加）。"""
257:     r_list, a_list = _str_list(req_refs), _str_list(ac_refs)
258:     if not r_list and not a_list:
259:         return False, ["align 任务未认领任何 REQ/AC，无法证明 additive_only"]
260:     if slice_digest.verify_upstream_pin("prd", prev_prd, curr_prd, {"req_refs": r_list, "ac_refs": a_list}).equivalent:
261:         return True, []
262:     old_r, new_r = slice_digest._keyed(prev_prd.get("requirements"), "req_id"), slice_digest._keyed(curr_prd.get("requirements"), "req_id")
263:     old_a, new_a = slice_digest._keyed(prev_prd.get("acceptance"), "ac_id"), slice_digest._keyed(curr_prd.get("acceptance"), "ac_id")
264:     old_g, new_g = slice_digest._glossary_terms(prev_prd.get("glossary")), slice_digest._glossary_terms(curr_prd.get("glossary"))
265:     reasons, check_acs = [], set(a_list)
266:     for rid in r_list:
267:         if rid not in old_r:
268:             continue
269:         if rid not in new_r:
270:             reasons.append(f"既有需求 {rid} 被删除")
271:             continue
272:         o_req, n_req = old_r[rid], new_r[rid]
273:         if canonical_bytes({k: v for k, v in o_req.items() if k != "acceptance"}) != canonical_bytes({k: v for k, v in n_req.items() if k != "acceptance"}):
274:             reasons.append(f"既有需求 {rid} 正文或元信息被修改")
275:         ov, nv = o_req.get("acceptance") or [], n_req.get("acceptance") or []
276:         if not (isinstance(ov, list) and isinstance(nv, list) and len(nv) >= len(ov) and canonical_bytes(nv[:len(ov)]) == canonical_bytes(ov) and all(isinstance(x, str) and x not in old_a and x in new_a for x in nv[len(ov):])):
277:             reasons.append(f"既有需求 {rid} 的 acceptance 修改/删除了既有项或关联了已存在的 AC")
278:         stmt = o_req.get("statement") if isinstance(o_req.get("statement"), str) else ""
279:         reasons.extend(f"既有需求 {rid} 引用的术语 {term} 被修改或删除" for term, o_val in sorted(old_g.items()) if term in stmt and new_g.get(term) != o_val)
280:         check_acs.update(a for a in ov if isinstance(a, str))
281:     for aid in sorted(check_acs):
282:         if aid not in old_a:
283:             continue
284:         if aid not in new_a:
285:             reasons.append(f"既有验收 {aid} 被删除")
286:         elif canonical_bytes(old_a[aid]) != canonical_bytes(new_a[aid]) and not _is_cases_append_only(old_a[aid], new_a[aid]):
287:             reasons.append(f"既有验收 {aid} 被修改（非 cases 末尾纯追加）")
288:     return not reasons, reasons
289: 
290: def _target_binds(node: ast.AST | None, name: str) -> bool:
291:     return (isinstance(node, ast.Name) and node.id == name) or (isinstance(node, (ast.Tuple, ast.List)) and any(_target_binds(e, name) for e in node.elts)) or (isinstance(node, ast.Starred) and _target_binds(node.value, name))
292: 
293: def _same_scope_walrus(node: ast.AST, name: str) -> bool:
294:     stack = [node]
295:     while stack:
296:         cur = stack.pop()
297:         if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
298:             continue
299:         if isinstance(cur, ast.NamedExpr) and isinstance(cur.target, ast.Name) and cur.target.id == name:
300:             return True
301:         stack.extend(ast.iter_child_nodes(cur))
302:     return False
303: 
304: def _body_has_parts(stmts: Sequence[ast.stmt], parts: Sequence[str]) -> bool:
305:     head, rest, queue = parts[0], parts[1:], list(stmts)
306:     while queue:
307:         node = queue.pop(0)
308:         if isinstance(node, ast.ClassDef) and node.name == head and (not rest or _body_has_parts(node.body, rest)):
309:             return True
310:         if isinstance(node, (ast.If, ast.While, ast.For, ast.AsyncFor)):
311:             if not rest and isinstance(node, (ast.For, ast.AsyncFor)) and _target_binds(node.target, head):
312:                 return True
313:             queue.extend([*node.body, *node.orelse])
314:         elif isinstance(node, (ast.With, ast.AsyncWith)):
315:             if not rest and any(_target_binds(it.optional_vars, head) for it in node.items):
316:                 return True
317:             queue.extend(node.body)
318:         elif isinstance(node, (ast.Try, ast.TryStar)):
319:             if not rest and any(h.name == head for h in node.handlers):
320:                 return True
321:             queue.extend([*node.body, *node.orelse, *node.finalbody, *(s for h in node.handlers for s in h.body)])
322:         elif isinstance(node, ast.Match):
323:             if not rest and any((isinstance(n, (ast.MatchAs, ast.MatchStar)) and n.name == head) or (isinstance(n, ast.MatchMapping) and n.rest == head) for c in node.cases for n in ast.walk(c.pattern)):
324:                 return True
325:             queue.extend(s for c in node.cases for s in c.body)
326:         if not rest and ((isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == head) or (isinstance(node, ast.TypeAlias) and node.name.id == head) or (isinstance(node, ast.Assign) and any(_target_binds(t, head) for t in node.targets)) or (isinstance(node, (ast.AnnAssign, ast.AugAssign)) and _target_binds(node.target, head)) or (isinstance(node, (ast.Import, ast.ImportFrom)) and any((a.asname or a.name.split(".", 1)[0]) == head for a in node.names)) or (not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and _same_scope_walrus(node, head))):
327:             return True
328:     return False
329: 
330: def ast_has_symbol(source_text: str, symbol: str) -> bool:
331:     """用 AST 检查源码中是否仍存在指定顶层或点分符号（语法错直接上抛以 fail-closed）。"""
332:     return _body_has_parts(ast.parse(source_text).body, symbol.split("."))
333: 
334: __all__ = [
335:     "CODE_ALIGN_REQUIRED", "CODE_RETIRE_REQUIRED", "RETIRE_KINDS", "align_claimed_acs", "ast_has_symbol",
336:     "check_drawing_policy", "dispatch_conflicts", "drawing_cross_targets", "has_additive_only", "has_align_task",
337:     "has_new_align_work", "is_additive_only", "is_cleared", "is_existing_drawing", "is_safe_rel_path", "pending", "validate_retires",
338: ]
```

## `src/codist/impact_points.py`（L335–400，全文件 400 行）

```python
335:             answered[(k, t)] = item
336:     return findings + [mk_finding(CODE_UNANSWERED, "/three_defenses/contract_break", f"second_order.{k}s 里的 {t} 未作答") for k, t in second_order_targets(recomputed) if (k, t) not in answered]
337: 
338: 
339: def is_converging_action(point: str, *, reason: str | None = None, task_kind: str | None = None) -> bool:
340:     return (point == "drawing_register" and reason == "align") or (point == "dispatch_request" and task_kind == "align")
341: 
342: 
343: def alignment_gate(
344:     decision: Mapping[str, Any], point: str, events: Iterable[Mapping[str, Any]] | None, *,
345:     modules: Iterable[str] | None = (), drawing_id: str | None = None, drawing_closed: bool = False,
346:     milestone: str | None = None, milestones: Iterable[str] | None = (), task: str | None = None,
347:     reason: str | None = None, task_kind: str | None = None, block: Mapping[str, Any] | None = None,
348:     prior_block: Mapping[str, Any] | None = None, cone_drawings: Mapping[str, Mapping[str, Any]] | None = None,
349:     pinned_drawings: Mapping[str, Mapping[str, Any]] | None = None, grant_lookup: Callable[..., dict[str, Any] | None] = grant_allows,
350: ) -> tuple[list[dict[str, str]], dict[str, Any] | None] | None:
351:     """M7B T4 对齐流局部隔离与收敛动作放行（纯领域判定，返回 None 表示沿用旧 @1 路径）。"""
352:     state, wanted = decision["state"], milestone_context(milestone, milestones)
353:     if state.get("bootstrap"):
354:         return None
355:     if is_converging_action(point, reason=reason, task_kind=task_kind):
356:         if point == "drawing_register" and not alignment.has_new_align_work(block, prior_block, is_existing=alignment.is_existing_drawing(drawing_id, events)):
357:             return [mk_finding(CODE_ALIGN_REQUIRED, "/tasks", "drawing amend --reason align 须相对可信前版新增或改动 kind:\"align\" 任务且不得夹带新非 align 任务")], None
358:         return [], {"kind": "align", "impact": state["level"]}
359:     if cone_blocks := cone_block_findings(state, point):
360:         return cone_blocks + ([mk_finding(CODE_ALIGN_REQUIRED, f"/{point}", "影响面 impact@2 校验未通过：常规 build/fix 一律冻结")] if point in ("drawing_register", "dispatch_request") else []), None
361:     rec, problems = (state.get("record") if isinstance(state.get("record"), Mapping) else {}), (state.get("problems") or ())
362:     if state.get("v2_blocked") or (point in ("drawing_register", "dispatch_request") and (state.get("missing") or problems)):
363:         detail = ((problems or state.get("findings") or [{}])[0]).get("message") or f"缺少合规 {SCHEMA_V2} 记录"
364:         msg = f"必须先落合规 {SCHEMA_V2} 记录（通道与 grant 均不可放行）：{detail}" if state.get("v2_blocked") else detail
365:         hold = [mk_finding("E_IMPACT_HOLD", f"/{point}", msg)]
366:         return hold + ([mk_finding(CODE_ALIGN_REQUIRED, f"/{point}", "影响面记录缺失或不合规：常规 build/fix 一律冻结")] if point in ("drawing_register", "dispatch_request") else []), None
367:     if rec.get("schema") != SCHEMA_V2:
368:         return None
369:     cone = rec.get("cone") if isinstance(rec.get("cone"), Mapping) else {}
370:     if cone.get("status") != "complete":
371:         if point in ("drawing_register", "dispatch_request"):
372:             msg = f"冲击锥状态为 {cone.get('status')!r}（非 complete）：常规 build/fix 一律冻结"
373:             return [mk_finding("E_IMPACT_HOLD", f"/{point}", msg), mk_finding(CODE_ALIGN_REQUIRED, f"/{point}", msg)], None
374:         return None
375:     pend = alignment.pending(cone, events, cone_drawings or {}, pinned_drawings=pinned_drawings)
376:     grant = grant_lookup(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted)
377:     if channel_available(decision, "②"):
378:         return [], gate_of(decision, point, True, grant=grant, drawing_closed=drawing_closed, wanted=wanted)
379:     if point == "milestone_close":
380:         return ([], {"kind": "align", "impact": state["level"]}) if (state["level"] != "major" and alignment.is_cleared(cone, pend)) else None
381:     if point not in ("dispatch_request", "drawing_register"):
382:         return None
383:     if point == "drawing_register" and drawing_closed:
384:         return [], {"kind": "closed", "impact": state["level"]}
385:     pol = ([mk_finding(CODE_ALIGN_REQUIRED, "/dispatch_request", "；".join(rs))] if (rs := alignment.dispatch_conflicts(pend, drawing_id=drawing_id, task=task, modules=modules)) else []) if point == "dispatch_request" else alignment.check_drawing_policy(block, cone, pend, reason=reason, is_existing=alignment.is_existing_drawing(drawing_id, events), drawing_id=drawing_id, modules=modules, prior_block=prior_block)
386:     if not pol:
387:         return None if state["level"] == "major" else ([], (gate_of(decision, point, True, grant=grant, drawing_closed=drawing_closed, wanted=wanted) if grant is not None else {"kind": "impact", "impact": state["level"]}))
388:     why = point_hold(decision, point, modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, grant_lookup=grant_lookup)
389:     return ([mk_finding("E_IMPACT_HOLD", f"/{point}", why)] if why else []) + pol, None
390: 
391: 
392: __all__ = [
393:     "CODE_ALIGN_REQUIRED", "CODE_MISMATCH", "CODE_UNANSWERED", "CONE_BLOCK_CODES", "CONE_STATUSES", "INPUT_KEYS",
394:     "INPUT_KINDS", "POINTS", "SCHEMA_V1", "SCHEMA_V2", "TARGET_KINDS", "VERDICTS", "alignment_gate",
395:     "channel_available", "cone_block_findings", "cone_digest", "diff_blocks", "drawing_refs",
396:     "drawings_modules_index", "gate_of", "grant_allows", "has_scope", "is_converging_action", "is_rev",
397:     "milestone_context", "mk_finding", "mod_refs", "pair_blocks", "point_hold", "registered_arch",
398:     "reverse_closure", "second_order_targets", "sort_inputs", "task_modules", "valid_input_entry",
399:     "validate_v2_fields", "validate_v2_record_common", "verify_contract_break",
400: ]
```

## `src/codist/arch_impact.py`（L1250–1358，全文件 1558 行，HEAD 1567 净减 9 行）

```python
1250:     }
1251: 
1252: 
1253: def _registered_drawing_doc(root: str | Path, events: Iterable[Mapping[str, Any]], drawing_id: str, *, max_rev: int | None = None) -> Mapping[str, Any] | None:
1254:     latest = max(((int(p["revision"]), p.get("drawing_hash"), p.get("json_hash")) for ev in events if isinstance(ev, Mapping) and ev.get("type") == "drawing.validated" and isinstance(p := ev.get("payload"), Mapping) and p.get("drawing_id") == drawing_id and _is_int(p.get("revision")) and (max_rev is None or int(p["revision"]) <= max_rev)), default=None)
1255:     if latest is None:
1256:         return None
1257:     rev, dhash, jhash = latest
1258:     if isinstance(jhash, str) and jhash:
1259:         try:
1260:             raw = (Path(root) / "drawings" / f"{drawing_id}.rev{rev}.json").read_bytes()
1261:             data = json.loads(raw.decode("utf-8"))
1262:             if isinstance(data, Mapping) and sha256_hex(raw) == jhash and (not dhash or data.get("drawing_hash") == dhash):
1263:                 return data
1264:         except (OSError, ValueError, UnicodeError):
1265:             pass
1266:     if isinstance(dhash, str) and dhash:
1267:         for md_path in (Path(root) / "drawings" / f"{drawing_id}.md", Path(root) / "drawings" / "archive" / f"{drawing_id}.rev{rev}.md"):
1268:             try:
1269:                 blk, fnd = parse_drawing(md_path.read_text(encoding="utf-8"))
1270:                 if isinstance(blk, Mapping) and not fnd and blk.get("revision") == rev and drawing_hash(dict(blk)) == dhash:
1271:                     return blk
1272:             except (OSError, UnicodeError):
1273:                 pass
1274:     return None
1275: 
1276: 
1277: def _registered_task_kind(root: str | Path, events: Iterable[Mapping[str, Any]], drawing_id: str | None, task: str | None) -> str | None:
1278:     if not drawing_id or not task or "/" not in task:
1279:         return None
1280:     t_did, tid = task.split("/", 1)
1281:     if t_did != drawing_id or (doc := _registered_drawing_doc(root, events, drawing_id)) is None:
1282:         return None
1283:     return next((t.get("kind") for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") == tid and isinstance(t.get("kind"), str)), None)
1284: 
1285: 
1286: def _cone_drawing_docs(root: str | Path, events: Iterable[Mapping[str, Any]], state: Mapping[str, Any]) -> tuple[dict[str, Mapping[str, Any]], dict[str, Mapping[str, Any]]]:
1287:     rec = state.get("record") if isinstance(state.get("record"), Mapping) else {}
1288:     cone = rec.get("cone") if rec.get("schema") == SCHEMA_V2 and isinstance(rec.get("cone"), Mapping) else {}
1289:     if state.get("missing") or state.get("problems") or state.get("v2_blocked") or cone.get("status") != "complete":
1290:         return {}, {}
1291:     dids = {d for sec in ("first_order", "second_order") if isinstance(sv := cone.get(sec), Mapping) and isinstance(ds := sv.get("drawings"), list) for d in ds if isinstance(d, str)}
1292:     pin_revs = {e["id"]: max(0, int(e["rev"])) for e in (cone.get("inputs") or ()) if isinstance(e, Mapping) and e.get("kind") == "drawing" and isinstance(e.get("id"), str) and _is_int(e.get("rev"))}
1293:     latest_docs = {did: doc for did in sorted(dids) if (doc := _registered_drawing_doc(root, events, did)) is not None}
1294:     pinned_docs = {did: pdoc for did in sorted(dids) if (pr := pin_revs.get(did)) and (pdoc := _registered_drawing_doc(root, events, did, max_rev=pr)) is not None and pdoc.get("revision") == pr}
1295:     return latest_docs, pinned_docs
1296: 
1297: 
1298: def point_verdict(
1299:     root: str | Path, point: str, *, events: Iterable[Mapping[str, Any]] | None = None,
1300:     prd_id: str = _DEFAULT_PRD, prd_rev: int | None = None, arch_id: str = _DEFAULT_ARCH,
1301:     arch_rev: int | None = None, modules: Iterable[str] | None = (), drawing_id: str | None = None,
1302:     drawing_closed: bool = False, milestone: str | None = None, milestones: Iterable[str] | None = None,
1303:     task: str | None = None, now: str | None = None, reason: str | None = None,
1304:     task_kind: str | None = None, block: Mapping[str, Any] | None = None,
1305: ) -> dict[str, Any]:
1306:     """一个阻塞点的**唯一**判定：``hold``（findings）+ ``gate``（被什么放行）。"""
1307:     if point not in POINTS:
1308:         raise ValueError(f"未知阻塞点：{point}（闭集 {list(POINTS)}）")
1309:     if events is None:
1310:         from .ledger_store import Ledger as _Ledger
1311:         events = list(_Ledger(root).verified_events())
1312:     else:
1313:         events = list(events)
1314:     wanted = _milestone_context(milestone, milestones)
1315:     if adoption_seq(events) is None:
1316:         return {"hold": [], "gate": {"kind": "bootstrap"}, "grant": None, "level": None, "milestones": wanted}
1317:     decision = evaluate_state(root, events, prd_id=prd_id, prd_rev=prd_rev, arch_id=arch_id, arch_rev=arch_rev, now=now)
1318:     if decision is None:
1319:         return {"hold": [finding("E_IMPACT_HOLD", "/", "拿不到当前 (prd, arch) 对：影响面无法判定，按阻塞处理")], "gate": None, "grant": None, "level": None, "milestones": wanted}
1320:     if point == "drawing_register" and reason is None and block is None:
1321:         ctx_r, ctx_b = _DRAWING_CTX.get()
1322:         if isinstance(ctx_b, Mapping) and (drawing_id is None or ctx_b.get("drawing_id") == drawing_id):
1323:             reason, block = ctx_r, ctx_b
1324:     if point == "dispatch_request":
1325:         task_kind = _registered_task_kind(root, events, drawing_id, task)
1326:     prior_doc = _registered_drawing_doc(root, events, drawing_id, max_rev=(int(block["revision"]) - 1 if isinstance(block, Mapping) and _is_int(block.get("revision")) else None)) if (point == "drawing_register" and drawing_id) else None
1327:     latest_docs, pinned_docs = _cone_drawing_docs(root, events, decision["state"])
1328:     if (aligned := _alignment_gate(decision, point, events, modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, reason=reason, task_kind=task_kind, block=block, prior_block=prior_doc, cone_drawings=latest_docs, pinned_drawings=pinned_docs, grant_lookup=grant_allows)) is not None:
1329:         a_hold, a_gate = aligned
1330:         grant = grant_allows(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted) if not a_hold else None
1331:         return {"hold": a_hold + (list(decision["grant_findings"]) if a_hold and point != "milestone_confirm" and not _cone_block_findings(decision["state"], point) and not decision["state"].get("v2_blocked") else []), "gate": a_gate, "grant": grant, "level": decision["state"]["level"], "milestones": wanted}
1332:     why = _point_hold(decision, point, modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, grant_lookup=grant_allows)
1333:     level = decision["state"]["level"]
1334:     grant = grant_allows(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted) if (why is None and level != "none" and not decision["state"].get("bootstrap")) else None
1335:     gate = _gate_of(decision, point, why is None, grant=grant, drawing_closed=drawing_closed, wanted=wanted)
1336:     hold: list[dict[str, str]] = []
1337:     if why is not None:
1338:         hold.append(finding("E_IMPACT_HOLD", f"/{point}", f"{pair_key(decision['pair'])} 的影响面是 {level}：{why}"))
1339:         hold.extend(_grant_miss_findings(root, wanted=wanted, task=task, drawing_id=drawing_id, now=now) if point == "milestone_confirm" else decision["grant_findings"])
1340:     return {"hold": hold, "gate": gate, "grant": grant, "level": level, "milestones": wanted}
1341: 
1342: 
1343: def check_hold(
1344:     root: str | Path, point: str, *, events: Iterable[Mapping[str, Any]] | None = None,
1345:     prd_id: str = _DEFAULT_PRD, prd_rev: int | None = None, arch_id: str = _DEFAULT_ARCH,
1346:     arch_rev: int | None = None, modules: Iterable[str] | None = (), drawing_id: str | None = None,
1347:     drawing_closed: bool = False, milestone: str | None = None, milestones: Iterable[str] | None = None,
1348:     task: str | None = None, now: str | None = None, reason: str | None = None,
1349:     task_kind: str | None = None, block: Mapping[str, Any] | None = None,
1350: ) -> list[dict[str, str]]:
1351:     """阻塞点判定：返回 block findings 或空列表（与 ``impact status`` 同源）。"""
1352:     return point_verdict(
1353:         root, point, events=events, prd_id=prd_id, prd_rev=prd_rev, arch_id=arch_id, arch_rev=arch_rev,
1354:         modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone,
1355:         milestones=milestones, task=task, now=now, reason=reason, task_kind=task_kind, block=block,
1356:     )["hold"]
1357: 
1358: 
```

## `src/codist/closure.py`（L905–1015，全文件 1433 行，上限 1440）

```python
905:     return gaps
906: 
907: 
908: def _ac_passed(ac_node: Mapping[str, Any], res: Mapping[str, Any] | None, *, root: Path, milestone: str, today: date | None) -> bool:
909:     v = ac_node.get("verify") if isinstance(ac_node.get("verify"), Mapping) else {}
910:     kind = v.get("kind")
911:     if kind == "manual":
912:         return today is not None and checklist.manual_status(root, str(ac_node.get("ac_id") or ""), milestone, today=today) == "passed"
913:     if not isinstance(res, Mapping):
914:         return False
915:     if kind == "command":
916:         return not res.get("self_skipped") and res.get("actual_exit") == v.get("expect_exit") and (v.get("expect_code") is None or res.get("actual_code") == v.get("expect_code"))
917:     if kind == "file":
918:         return res.get("actual") is True
919:     if kind == "cases" and not res.get("setup_failed"):
920:         cmap, cases = (res.get("cases") if isinstance(res.get("cases"), Mapping) else {}), (v.get("cases") if isinstance(v.get("cases"), list) else [])
921:         return bool(cases) and all(isinstance(c, Mapping) and isinstance(cid := c.get("id"), str) and isinstance(cr := cmap.get(cid), Mapping) and cr.get("actual_exit") == c.get("expect_exit") and (c.get("expect_code") is None or cr.get("actual_code") == c.get("expect_code")) for c in cases)
922:     return False
923: 
924: 
925: def _retire_predicate_gap(base: Path, subj: str, block: Mapping[str, Any], item: Mapping[str, Any], prd: Mapping[str, Any], traces: Mapping[str, Any], prev_cache: dict[tuple[Any, Any], Any], events: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
926:     kind = item["kind"]
927:     gap = lambda code, detail: {"level": "L1", "gap": True, "code": code, "subject": subj, "detail": detail}
928:     if kind == "additive_only":
929:         if isinstance(prd.get("revision"), int) and not isinstance(prd.get("revision"), bool) and prd["revision"] >= 2:
930:             key = (block.get("drawing_id"), block.get("revision"))
931:             if key not in prev_cache:
932:                 prev_cache[key] = drawing_prd.previous_prd_block(block, prd, events, base / "prd")
933:             if prev_cache[key] is None:
934:                 return gap("E_ALIGN_RETIRE_REQUIRED", "收口无法读取上一版 PRD，不能证明 additive_only")
935:             ok, reasons = alignment.is_additive_only(prev_cache[key], prd, traces.get("req_refs") or (), traces.get("ac_refs") or ())
936:             if not ok:
937:                 return gap("E_ALIGN_RETIRE_REQUIRED", "收口复核 additive_only 失败：" + "；".join(reasons))
938:         return None
939:     rel = item["path"]
940:     try:
941:         raw = base / rel
942:         is_link, parent_ok, target = raw.is_symlink(), raw.parent.resolve().is_relative_to(base), raw.resolve()
943:         exists = is_link or target.exists()
944:     except (OSError, ValueError) as exc:
945:         return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 路径无法解析 {rel}（{exc}）")
946:     if not parent_ok or ((kind != "absent_file" or not is_link) and not target.is_relative_to(base)):
947:         return gap("E_ALIGN_RETIRE_REQUIRED", f"retires 路径越界：{rel}")
948:     if kind == "absent_file":
949:         return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_file 未满足：文件仍存在 {rel}") if exists else None
950:     if not exists:
951:         return None
952:     if not target.is_file():
953:         return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 目标不是普通文件：{rel}")
954:     try:
955:         text = target.read_text(encoding="utf-8")
956:         if kind == "absent_symbol" and alignment.ast_has_symbol(text, item["symbol"]):
957:             return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_symbol 未满足：符号 {item['symbol']} 仍存在于 {rel}")
958:         if kind == "absent_literal" and item["literal"] in text:
959:             return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_literal 未满足：字面量 {item['literal']!r} 仍存在于 {rel}")
960:     except (OSError, UnicodeError, SyntaxError) as exc:
961:         return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 无法解析 {rel}（{exc}）")
962:     return None
963: 
964: 
965: def check_align_retires(
966:     root: Path, milestone: str, prd: Mapping[str, Any], blocks: Sequence[Mapping[str, Any]],
967:     ac_results: Mapping[str, Any], *, events: Sequence[Mapping[str, Any]] = (), strict: bool = True,
968:     deferred_acs: Mapping[str, Any] | None = None, today: date | None = None,
969: ) -> list[dict[str, Any]]:
970:     """M7B T4 / REQ-155：收口时要求 ``kind:align`` 的目标 AC 实跑通过且全部 ``retires[]`` 成立。"""
971:     gaps, base = [], Path(root).resolve()
972:     prd_acs = {a["ac_id"]: a for a in (prd.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str)}
973:     unreach = {i["ac_id"] for i in prd_consistency.unreachable_acs(prd, base)} if (strict and (base / "src").is_dir()) else set()
974:     state: dict[str, Any] = {"temporary": None, "root": None}
975:     prev_cache: dict[tuple[Any, Any], Any] = {}
976:     try:
977:         for block in sorted(blocks, key=lambda b: str(b.get("drawing_id") or "")):
978:             if block.get("milestone") != milestone:
979:                 continue
980:             did = str(block.get("drawing_id") or "")
981:             for task in block.get("tasks") or ():
982:                 if not isinstance(task, Mapping) or task.get("kind") != "align":
983:                     continue
984:                 subj = f"{did}/{task.get('task_id') or ''}"
985:                 if rerrs := alignment.validate_retires(task, f"{subj}/retires"):
986:                     gaps.extend({"level": "L1", "gap": True, "code": e["code"], "subject": subj, "detail": e["message"]} for e in rerrs)
987:                     continue
988:                 traces = task.get("traces") if isinstance(task.get("traces"), Mapping) else {}
989:                 for item in (task.get("declarations") or {}).get("retires") or ():
990:                     if pgap := _retire_predicate_gap(base, subj, block, item, prd, traces, prev_cache, events):
991:                         gaps.append(pgap)
992:                 for ac_id in sorted({a for a in (traces.get("ac_refs") or ()) if isinstance(a, str) and a}):
993:                     if deferred_acs and ac_id in deferred_acs:
994:                         gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 被延期，收口要求实跑通过"})
995:                         continue
996:                     node = prd_acs.get(ac_id)
997:                     if node is None or ac_id in unreach:
998:                         gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 缺失或不可达"})
999:                         continue
1000:                     res = ac_results.get(ac_id)
1001:                     if res is None:
1002:                         v = node.get("verify") if isinstance(node.get("verify"), Mapping) else {}
1003:                         vk = v.get("kind")
1004:                         res = _run_command(v, base, state) if vk == "command" else (_run_cases(v, base, state) if vk == "cases" else (_run_file(v, base) if vk == "file" else None))
1005:                     if not _ac_passed(node, res, root=base, milestone=milestone, today=today):
1006:                         gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 实跑未通过"})
1007:     finally:
1008:         if state.get("temporary") is not None:
1009:             state["temporary"].cleanup()
1010:     return gaps
1011: 
1012: 
1013: def _collect(
1014:     root: Path, milestone: str, *, today: date, strict: bool = True, now: str | None = None,
1015: ) -> dict[str, Any]:
```

## `src/codist/drawing_prd.py`（L70–160，全文件 341 行）

```python
70:         return []
71:     scope = block.get("scope") if is_dict(block.get("scope")) else {}
72:     mine = set(strings(scope.get("ac_refs")))
73:     if not mine:
74:         mine = {ref for task in block.get("tasks") or [] if is_dict(task)
75:                 for ref in strings(
76:                     (task.get("traces") if is_dict(task.get("traces")) else {}).get("ac_refs"))}
77:     declared = _declared_source_paths(block)
78:     # REQ-155：仅豁免 kind:"align" 任务认领的目标 AC 可达（同图其他 AC 仍严格判）。
79:     mine -= alignment.align_claimed_acs(block)
80:     return [
81:         {"code": "E_AC_UNREACHABLE", "severity": "block",
82:          "path": item["path"], "message": item["message"]}
83:         for item in unreachable_acs(prd_block, root, declared=declared)
84:         if item["ac_id"] in mine
85:     ]
86: 
87: 
88: def previous_prd_block(
89:     block: Mapping[str, Any],
90:     prd_block: Mapping[str, Any],
91:     events: Iterable[Mapping[str, Any]] | None,
92:     artifact_dir: str | Path | None,
93: ) -> dict[str, Any] | None:
94:     """定位与 ``block`` 对比的上一版已注册 PRD（注册门与收口门共用同一基线）。"""
95:     prd_id, curr_rev = prd_block.get("prd_id"), prd_block.get("revision")
96:     if not is_str(prd_id) or not isinstance(curr_rev, int) or isinstance(curr_rev, bool) or curr_rev < 2 or artifact_dir is None:
97:         return None
98:     prev_rev: int | None = None
99:     ev_list = list(events) if events is not None else []
100:     did, rev = block.get("drawing_id"), block.get("revision")
101:     if is_str(did) and isinstance(rev, int) and not isinstance(rev, bool) and rev >= 2:
102:         prior_drw = [
103:             (int(p["revision"]), int(p["prd"]["rev"]))
104:             for ev in ev_list
105:             if is_dict(ev) and ev.get("type") == "drawing.validated" and is_dict(p := ev.get("payload"))
106:             and p.get("drawing_id") == did and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool) and p["revision"] < rev
107:             and is_dict(p.get("prd")) and isinstance(p["prd"].get("rev"), int) and not isinstance(p["prd"].get("rev"), bool) and p["prd"]["rev"] < curr_rev
108:         ]
109:         if prior_drw:
110:             prev_rev = max(prior_drw, key=lambda x: x[0])[1]
111:     if prev_rev is None:
112:         prd_revs = [
113:             int(p["revision"]) for ev in ev_list
114:             if is_dict(ev) and ev.get("type") == "prd.registered" and is_dict(p := ev.get("payload"))
115:             and p.get("prd_id") == prd_id and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool) and p["revision"] < curr_rev
116:         ]
117:         prev_rev = max(prd_revs) if prd_revs else (curr_rev - 1)
118:     path = Path(artifact_dir) / f"{prd_id}.rev{prev_rev}.json"
119:     try:
120:         data = json.loads(path.read_text(encoding="utf-8"))
121:     except (OSError, UnicodeDecodeError, json.JSONDecodeError):
122:         return None
123:     machine = data.get("machine") if isinstance(data, dict) else None
124:     return machine if is_dict(machine) else None
125: 
126: 
127: def check_align_tasks(
128:     block: dict[str, Any],
129:     prd_block: Any,
130:     events: Iterable[dict[str, Any]] | None,
131:     artifact_dir: str | Path | None,
132:     findings: list[dict[str, str]],
133: ) -> None:
134:     """REQ-155：校验 kind:\"align\" 的 declarations.retires[] 与 additive_only 真纯增量。"""
135:     for idx, task in enumerate(block.get("tasks") or ()):
136:         if not is_dict(task):
137:             continue
138:         rpath = f"/tasks/{idx}/declarations/retires"
139:         retire_errs = alignment.validate_retires(task, rpath)
140:         findings.extend(retire_errs)
141:         if retire_errs or task.get("kind") != "align" or not alignment.has_additive_only(task):
142:             continue
143:         if not is_dict(prd_block):
144:             add(findings, "E_ALIGN_RETIRE_REQUIRED", rpath, "缺少当前 PRD 机器块，无法核验 additive_only")
145:             continue
146:         curr_rev = prd_block.get("revision")
147:         if isinstance(curr_rev, int) and not isinstance(curr_rev, bool) and curr_rev >= 2:
148:             prev_prd = previous_prd_block(block, prd_block, events, artifact_dir)
149:             if prev_prd is None:
150:                 add(findings, "E_ALIGN_RETIRE_REQUIRED", rpath, "读不到上一版 PRD 注册产物，无法证明 additive_only 纯增量")
151:                 continue
152:             traces = task.get("traces") if is_dict(task.get("traces")) else {}
153:             ok, reasons = alignment.is_additive_only(prev_prd, prd_block, strings(traces.get("req_refs")), strings(traces.get("ac_refs")))
154:             if not ok:
155:                 add(findings, "E_ALIGN_RETIRE_REQUIRED", rpath, "伪造 additive_only：" + "；".join(reasons))
156: 
157: 
158: def check_prd_consistency(
159:     block: dict[str, Any],
160:     prd_block: Any,
```

## 其余 T4 文件完整 diff（相对 `HEAD=e672b80`）

```diff
diff --git a/docs/DRAWING-CODES.md b/docs/DRAWING-CODES.md
index 0981590..09b2285 100644
--- a/docs/DRAWING-CODES.md
+++ b/docs/DRAWING-CODES.md
@@ -581,8 +581,8 @@ hash 最新、规模提示推导一致；影响面侧是 `impact@1` 记录与四
   重算并重写 `codist/impact@2` 记录。
 - `E_IMPACT_CONE_UNANSWERED`：`three_defenses.contract_break` 未逐项覆盖 `cone.second_order`（图纸/任务/模块/ADR），
   或 `scope_drift` / `silent_degrade` 为空，或引用的证据路径不存在/越界；补齐逐项结论与真实存在的仓库相对证据路径后复核。
-- `E_ALIGNMENT_REQUIRED`：`kind:align` 的修订/新图未认领被改 REQ，或 `retires[]` 缺失/不可解析；补认领与四谓词后再注册。
-- `E_ALIGN_RETIRE_REQUIRED`：`additive_only` 之外改/删既有条款却未写 `retires[]` 去向；补齐谓词证据后复核。
+- `E_ALIGNMENT_REQUIRED`：影响面记录缺失/校验不过/`status != "complete"` 冻结常规 `build`/`fix`，或目标与待对齐集合相交（锥内图新版本未走 `drawing amend --reason align`、记录后新图跨图 `ref`/`depends_on` 指向待对齐集合、既有图新版本改动锥覆盖条款、`align` 目标 AC 收口实跑未通过）；请先落合规 `impact@2`、走 `drawing amend --reason align` 并完成对齐任务后重试。
+- `E_ALIGN_RETIRE_REQUIRED`：`kind:"align"` 任务的 `declarations.retires[]` 缺失/为空/超出四谓词（`absent_symbol`、`absent_literal(len>=3)`、`absent_file`、`additive_only`），或伪造 `additive_only`（修改/删除了既有条款），或收口时 `retires[]` 谓词在工作树上尚未成立；补齐真实谓词并删清旧符号/字面量/文件后复核。
 
 
 
diff --git a/src/codist/declarations.py b/src/codist/declarations.py
index 205127f..6393bec 100644
--- a/src/codist/declarations.py
+++ b/src/codist/declarations.py
@@ -103,6 +103,8 @@ DECLARATION_KEYS: dict[str, DeclarationKey] = {
     "contracts": _key("REQ-61", "AC-77", 1),
     "error_taxonomy": _key("REQ-25", "AC-35", 1),
 }
+#: M7B T4（B-08）：@7 可选声明键，不改动 21 键存量闭集与旧版语义。
+V7_OPTIONAL_KEYS: dict[str, DeclarationKey] = {"retires": _key("REQ-155", "AC-181", 7, "tests/test_alignment_flow.py")}
 
 
 def drawing_hash(block: dict[str, Any]) -> str:
@@ -158,7 +160,7 @@ def check(
         if not isinstance(declarations, dict):
             continue
         for key in declarations:
-            if key not in DECLARATION_KEYS:
+            if key not in DECLARATION_KEYS and not (version >= 7 and key in V7_OPTIONAL_KEYS):
                 findings.append(
                     drawing_finding(
                         "E_DECL_UNKNOWN",
@@ -183,7 +185,7 @@ def validate_new_key(
     """
     findings: list[dict[str, str]] = []
     path = f"/declarations/{key}"
-    if key in DECLARATION_KEYS:
+    if key in DECLARATION_KEYS or key in V7_OPTIONAL_KEYS:
         findings.append(
             drawing_finding("E_DECL_NOT_REGISTERED", path, f"声明键 {key} 已在闭集里，不需要新增")
         )
diff --git a/src/codist/drawing.py b/src/codist/drawing.py
index f558514..4d0ed96 100644
--- a/src/codist/drawing.py
+++ b/src/codist/drawing.py
@@ -20,7 +20,7 @@ from pathlib import Path
 from typing import Any, Iterable, Mapping, Sequence
 
 from . import clock
-from .arch_impact import clock_arg, now_iso, verdict_day
+from .arch_impact import clock_arg, now_iso, run_with_reason, verdict_day
 from .canonical import sha256_hex
 from .code_registry import KNOWN_REJECT_CODES
 from .declarations import register_check
@@ -361,7 +361,7 @@ def check_file(
                                     "图已收口；要改先 operator 授权重开（drawing.reopened）")]
         entries = load_registry(root)
         missing: list[str] = []
-        findings = validate_machine(
+        findings = run_with_reason(None, block, lambda: validate_machine(
             block,
             stage="full",
             prd_block=prd_block,
@@ -380,7 +380,7 @@ def check_file(
             strict=strict,
             advisories=advisories,
             now=now, today=today,
-        )
+        ))
         findings = prd_findings + findings
         # 差集门只对“新 revision”判：同一 (id, rev, hash) 的重复校验是幂等重放，
         # 没有上一版可比较；先判差集，再让注册门禁报注册态缺口（两者互不掩盖）。
@@ -708,8 +708,8 @@ def _full_findings(
     return findings
 
 
-#: ``drawing amend`` 的两种理由（REQ-38）。
-AMEND_REASONS = ("repair", "scope")
+#: ``drawing amend`` 的三种理由（REQ-38 / REQ-155）。
+AMEND_REASONS = ("repair", "scope", "align")
 
 
 def amend_findings(
@@ -773,12 +773,12 @@ def amend_findings(
         # 两种理由共用冻结门：scope amend 同样不许删/改已派发、已受理任务（AC-44）。
         accepted_freeze(prior, block, frozen, findings)
         record = scope_delta(prior, block, frozen, findings)
-        if not record["added_refs"] and not record["removed_refs"]:
+        if reason == "scope" and not record["added_refs"] and not record["removed_refs"]:
             add(findings, "E_SCOPE_FROZEN", "/scope",
                 "--reason scope 必须真的增删 scope；只是修描述请用 --reason repair")
-    findings.extend(_full_findings(block, root, events, strict=strict, today=today))
+    findings.extend(run_with_reason(reason, block, lambda: _full_findings(block, root, events, strict=strict, today=today)))
     # repair 只写 reason；范围记录是 scope 变更的审计载体（REQ-35/38）。
-    return findings, (record if reason == "scope" else None)
+    return findings, (record if reason == "scope" or (reason == "align" and (record["added_refs"] or record["removed_refs"])) else None)
 
 
 def amend_file(
@@ -808,7 +808,7 @@ def amend_file(
         )
         if is_blocking(findings):
             return findings
-        _amend_commit(root, block, ledger=ledger, reason=reason, scope_change=record)
+        _amend_commit(root, block, ledger=ledger, reason=("scope" if reason == "align" and record else (None if reason == "align" else reason)), scope_change=record)
     return findings
 
 
@@ -1298,14 +1298,14 @@ def main(argv: Sequence[str] | None = None) -> int:
     reopen.add_argument("--root", default=".", help="项目根目录（账本相对它定位）")
     amend = subcommands.add_parser(
         "amend",
-        help="按差集门升一张已注册图的 revision（--reason repair / scope）",
+        help="按差集门升一张已注册图的 revision（--reason repair / scope / align）",
     )
     amend.add_argument("file", help="候选图纸路径，如 drawings/DRW-0001.md")
     amend.add_argument(
         "--reason",
         required=True,
         choices=AMEND_REASONS,
-        help="repair = 只加 repair/fix-only 任务；scope = scope 增删留痕",
+        help="repair = 只加 repair/fix-only；scope = scope 增删留痕；align = 冲击锥对齐修订",
     )
     amend.add_argument(
         "--of",
diff --git a/src/codist/drawing_schema.py b/src/codist/drawing_schema.py
index e5da97f..b896b5e 100644
--- a/src/codist/drawing_schema.py
+++ b/src/codist/drawing_schema.py
@@ -32,7 +32,7 @@ TASK_REQUIRED = (
 )
 TASK_KEYS = frozenset(TASK_REQUIRED) | {"order_reason", "tech", "legacy_schema"}
 TASK_KINDS = frozenset(
-    {"build", "fix", "integration", "baseline", "repair", "fix-only"}
+    {"build", "fix", "integration", "baseline", "repair", "fix-only", "align"}
 )
 CONFIRMERS = frozenset({"operator", "supervisor"})
 #: ``@3`` 才允许的交付物字段（REQ-71）；``@1/@2`` 出现即 E_FIELD_UNKNOWN。
@@ -596,7 +596,7 @@ def _check_task(
             findings,
             "E_TYPE_MISMATCH",
             f"{path}/kind",
-            "kind 只能是 build / fix / integration / baseline / repair / fix-only",
+            "kind 只能是 build / fix / integration / baseline / repair / fix-only / align",
         )
     if version is None or version < 3:
         # 版本门控：@3 的产物字段不许悄悄扩到 @1/@2；结构层直接拒绝。
diff --git a/tests/test_impact_cone.py b/tests/test_impact_cone.py
index 8e34846..baa4217 100644
--- a/tests/test_impact_cone.py
+++ b/tests/test_impact_cone.py
@@ -805,13 +805,18 @@ class ImpactCone(unittest.TestCase):
                 self.assertEqual(closure.main(["confirm", "--milestone", "M1", "--root", str(root), "--now", support.FIXED_AT]), 2)
             self.assertIn("E_IMPACT_HOLD", cl1_err.getvalue())
 
-            # 4) 有合法 @2 后再加局部 grant（只授权 DRW-0001 / DRW-0001/T01）：只放行 scope，不放行 M1 与 DRW-0001/T02
+            # 4) 有合法 @2 后再加局部 grant（只授权 DRW-0001 / DRW-0001/T01）：
+            #    grant 解除其 scope 内的 E_IMPACT_HOLD，但 T4 对齐流下待对齐普通 build 任务仍报 E_ALIGNMENT_REQUIRED；
+            #    未授权的 DRW-0001/T02 与 M1 仍报 E_IMPACT_HOLD。
             support.write_grant(root, task="DRW-0001/T01", drawings=["DRW-0001"], milestones=[])
             drw1_g_out, drw1_g_err = io.StringIO(), io.StringIO()
             with contextlib.redirect_stdout(drw1_g_out), contextlib.redirect_stderr(drw1_g_err):
                 drawing.main(["check", str(cand_d1), "--root", str(root), "--now", support.FIXED_AT])
             self.assertNotIn("E_IMPACT_HOLD", drw1_g_out.getvalue() + drw1_g_err.getvalue())
-            dispatch.impact_gate(root, _spec("DRW-0001/T01"), now=support.FIXED_AT)
+            with self.assertRaises(dispatch.DispatchError) as d1_t1_exc:
+                dispatch.impact_gate(root, _spec("DRW-0001/T01"), now=support.FIXED_AT)
+            self.assertIn("E_ALIGNMENT_REQUIRED", d1_t1_exc.exception.detail)
+            self.assertNotIn("E_IMPACT_HOLD", d1_t1_exc.exception.detail)
             with self.assertRaises(dispatch.DispatchError) as d1_t2_exc:
                 dispatch.impact_gate(root, _spec("DRW-0001/T02"), now=support.FIXED_AT)
             self.assertIn("E_IMPACT_HOLD", d1_t2_exc.exception.detail)

```

## `tests/test_alignment_flow.py`（L505–600 & L815–末尾）

```python
505:             with self.assertRaises(dispatch.DispatchError) as exc:
506:                 dispatch.impact_gate(root, _spec(root, "DRW-0002/T01"), now=NOW)
507:             self.assertIn("E_ALIGNMENT_REQUIRED", exc.exception.detail)
508:             reg_hold = arch_impact.check_hold(root, "drawing_register", events=events, drawing_id="DRW-0002", modules=["beta"], now=NOW)
509:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(reg_hold))
510:             # 收敛动作在 degraded_unknown 下依然放行：真实新增 kind:align 的候选块与已注册 kind:align 任务放行
511:             real_align = _add_task_to_drawing(
512:                 env["d1"], env["p2"], env["pin_a5"],
513:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
514:                 ac_cmd="{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok", test_file="tests/test_alpha_v1.py",
515:                 module="alpha", symbol="run_v2", retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
516:                 t1_ac_refs=["AC-04"],
517:             )
518:             self.assertEqual(arch_impact.check_hold(root, "drawing_register", events=events, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=real_align, now=NOW), [])
519:             _register_drawing(root, real_align, reason="scope")
520:             ev_align = support.events(root)
521:             self.assertEqual(arch_impact.check_hold(root, "dispatch_request", events=ev_align, drawing_id="DRW-0001", task="DRW-0001/T02", modules=["alpha"], now=NOW), [])
522:             # 冒充 --reason align（不含 kind:align 任务或 block=None）仍被拒
523:             fake_align = copy.deepcopy(env["d1"])
524:             fake_align["revision"] = 2
525:             self.assertIn(
526:                 "E_ALIGNMENT_REQUIRED",
527:                 _codes(arch_impact.check_hold(root, "drawing_register", events=events, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=fake_align, now=NOW)),
528:             )
529:             self.assertIn(
530:                 "E_ALIGNMENT_REQUIRED",
531:                 _codes(arch_impact.check_hold(root, "drawing_register", events=events, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=None, now=NOW)),
532:             )
533: 
534:         # 2) complete 记录：精准放行锥外目标，冻结待对齐目标；独立门（缺签名/未注册 ARCH）仍拒
535:         with tempfile.TemporaryDirectory() as tmp:
536:             root = Path(tmp)
537:             new_cmd = "{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new"
538:             env = _seed_two_pair_repo(root, unclaimed_change=False, new_ac_cmd=new_cmd)
539:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
540:             self.assertEqual(cone["status"], "complete")
541:             events = support.events(root)
542:             self.assertEqual(alignment.pending(cone, events, {"DRW-0001": env["d1"]})["drawings"], ["DRW-0001"])
543:             # 锥外 DRW-0002/T01 精准放行；锥内 DRW-0001/T01 冻结 E_ALIGNMENT_REQUIRED
544:             dispatch.impact_gate(root, _spec(root, "DRW-0002/T01"), now=NOW)
545:             with self.assertRaises(dispatch.DispatchError) as exc1:
546:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
547:             self.assertIn("E_ALIGNMENT_REQUIRED", exc1.exception.detail)
548: 
549:             cand = _add_task_to_drawing(
550:                 env["d1"], env["p2"], env["pin_a5"],
551:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
552:                 ac_cmd=new_cmd, test_file="tests/test_alpha_v2.py", module="alpha", symbol="run_v2",
553:                 retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
554:                 t1_ac_refs=["AC-04"],
555:             )
556:             # 独立门：缺 confirmation 签名或未注册 ARCH 仍拒（不因 align 放宽独立门）
557:             unsigned = copy.deepcopy(cand)
558:             unsigned.pop("confirmation", None)
559:             f_uns = drawing.amend_file(_write_candidate(root, unsigned), reason="align", of=1, root=root, today=FIXED_DAY)
560:             self.assertIn("E_CONFIRMATION_MISSING", _codes(f_uns))
561:             self.assertNotIn("E_ALIGNMENT_REQUIRED", _codes(f_uns))
562: 
563:             bad_arch = copy.deepcopy(cand)
564:             bad_arch["architecture"]["arch"] = {"arch_id": "ARCH-0001", "revision": 99, "hash": "0" * 64}
565:             f_bad = drawing.amend_file(_write_candidate(root, _resign(bad_arch)), reason="align", of=1, root=root, today=FIXED_DAY)
566:             self.assertIn("E_ARCH_PIN_UNKNOWN", _codes(f_bad))
567: 
568:             # 注册合法 align rev2：派工 T02(kind:align) 放行，常规 T01(build) 仍冻结；受理 T02 后解除
569:             support.write_placeholder(root, kind="drawing", artifact_id="DRW-0001", revision=2, digest=drawing_hash(cand))
570:             f_ok = drawing.amend_file(_write_candidate(root, cand), reason="align", of=1, root=root, today=FIXED_DAY)
571:             self.assertEqual([i for i in f_ok if i["severity"] == "block"], [], f_ok)
572:             dispatch.impact_gate(root, _spec(root, "DRW-0001/T02"), now=NOW)
573:             with self.assertRaises(dispatch.DispatchError) as exc_t1:
574:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
575:             self.assertIn("E_ALIGNMENT_REQUIRED", exc_t1.exception.detail)
576:             _accept_task(root, "DRW-0001", "T02")
577:             self.assertEqual(alignment.pending(cone, support.events(root), {})["drawings"], ["DRW-0001"])
578:             self.assertEqual(alignment.pending(cone, support.events(root), {"DRW-0001": cand}, pinned_drawings={"DRW-0001": env["d1"]})["drawings"], [])
579:             dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
580: 
581:     def test_c2(self) -> None:
582:         """c2：记录后新 drawing_id 认领被改 REQ 可注册、依赖待对齐图被拒；既有图新版本改锥内条款被拒、只加锥外新 REQ 放行。"""
583:         with tempfile.TemporaryDirectory() as tmp:
584:             root = Path(tmp)
585:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
586:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
587:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
588:             self.assertEqual(cone["status"], "complete")
589:             self.assertEqual(cone["first_order"]["drawings"], ["DRW-0001"])
590:             self.assertEqual(cone["first_order"]["reqs"], ["REQ-01"])
591: 
592:             # 1) 新 drawing_id (DRW-0003) 认领被改 REQ-01 且无跨图依赖待对齐图 → 真走 drawing.check_file 注册通过！
593:             d3 = _compliant_v7_drawing(
594:                 env["p2"], "DRW-0003", 1, "M1", env["pin_a5"],
595:                 module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"],
596:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py",
597:             )
598:             support.write_placeholder(root, kind="drawing", artifact_id="DRW-0003", revision=1, digest=drawing_hash(d3))
599:             f3 = drawing.check_file(_write_candidate(root, d3), root=root, now=NOW)
600:             self.assertEqual([i for i in f3 if i["severity"] == "block"], [], f3)
...
815:             (root / "arch" / "clock-allowlist.json").write_text("[]\n", encoding="utf-8")
816:             (root / "arch" / "ratchet.json").write_text("{}\n", encoding="utf-8")
817:             cl_out, cl_err = io.StringIO(), io.StringIO()
818:             with contextlib.redirect_stdout(cl_out), contextlib.redirect_stderr(cl_err):
819:                 cl_rc = closure.main(["check", "--milestone", "M1", "--root", str(root), "--now", NOW])
820:             self.assertEqual(cl_rc, 0, cl_out.getvalue() + cl_err.getvalue())
821: 
822: 
823: class AlignmentUnitTest(unittest.TestCase):
824:     """纯 domain 单元覆盖：pending 排序与多任务语义、ast_has_symbol 覆盖函数/类/赋值/导入与嵌套块。"""
825: 
826:     def test_pending_requires_all_align_tasks_accepted_and_ignores_regular_accept(self) -> None:
827:         cone = {
828:             "ledger_seq": 5,
829:             "status": "complete",
830:             "inputs": [{"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64}],
831:             "first_order": {"reqs": ["REQ-01"], "acs": ["AC-01"], "components": ["c"], "drawings": ["DRW-0001"], "tasks": ["DRW-0001/T01"], "modules": ["m1"]},
832:             "second_order": {"drawings": ["DRW-0002"], "tasks": ["DRW-0002/T01"], "modules": ["m2"], "adrs": []},
833:         }
834:         drw1_rev2 = {
835:             "drawing_id": "DRW-0001", "revision": 2,
836:             "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
837:             "architecture": {"modules": [{"id": "m1"}]},
838:             "tasks": [
839:                 {"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
840:                 {"task_id": "T02", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
841:                 {"task_id": "T03", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
842:             ],
843:         }
844:         drw2_rev1 = {
845:             "drawing_id": "DRW-0002", "revision": 1,
846:             "scope": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]},
847:             "architecture": {"modules": [{"id": "m2"}]},
848:             "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]}}],
849:         }
850:         events = [
851:             {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01"]}},
852:             {"seq": 6, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T01"}},
853:             {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "reason": "scope", "task_ids": ["T01", "T02", "T03"]}},
854:             {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
855:         ]
856:         docs = {"DRW-0001": drw1_rev2, "DRW-0002": drw2_rev1}
857:         p1 = alignment.pending(cone, events, docs)
858:         self.assertEqual(p1["drawings"], ["DRW-0001", "DRW-0002"])
859:         self.assertEqual(p1["tasks"], ["DRW-0001/T01", "DRW-0002/T01"])
860:         self.assertEqual(p1["modules"], ["m1", "m2"])
861:         events.append({"seq": 9, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T03"}})
862:         # 空 drawings 必须 fail-closed，不靠事件理由猜 align
863:         self.assertEqual(alignment.pending(cone, events, {})["drawings"], ["DRW-0001", "DRW-0002"])
864:         p2 = alignment.pending(cone, events, docs)
865:         self.assertEqual(p2["drawings"], ["DRW-0002"])
866:         self.assertEqual(p2["tasks"], ["DRW-0002/T01"])
867:         self.assertEqual(p2["aligned_drawings"], ["DRW-0001"])
868:         # P2-1：DRW-0001 已对齐，只剩 DRW-0002 pending 时不应继续冻结 m1
869:         self.assertEqual(p2["modules"], ["m2"])
870:         self.assertEqual(alignment.dispatch_conflicts(p2, drawing_id="DRW-0003", task="DRW-0003/T01", modules=["m1"]), [])
871:         self.assertTrue(alignment.dispatch_conflicts(p2, drawing_id="DRW-0003", task="DRW-0003/T01", modules=["m2"]))
872:         # r1 P1-8：若仍 pending 的 DRW-0002 文档缺失，不得错误释放 m1（回退保守全锥模块）
873:         p2_miss = alignment.pending(cone, events, {"DRW-0001": drw1_rev2})
874:         self.assertEqual(p2_miss["modules"], ["m1", "m2"])
875:         self.assertTrue(alignment.dispatch_conflicts(p2_miss, drawing_id="DRW-0003", task="DRW-0003/T01", modules=["m1"]))
876: 
877:     def test_ast_has_symbol_covers_defs_classes_assigns_reexports_and_nested_scopes(self) -> None:
878:         src = (
879:             "from .other import reexported as alias_sym\n"
880:             "CONST = 1\n"
881:             "TYPED: int = 2\n"
882:             "def top_fn():\n    pass\n"
883:             "for loop_fn in (top_fn,):\n    pass\n"
884:             "with ctx() as with_sym:\n    pass\n"
885:             "try:\n    pass\nexcept Exception as exc_sym:\n    pass\n"
886:             "if (walrus_sym := 1):\n"
887:             "    def nested_fn():\n        return 1\n"
888:             "    class NestedBox:\n"
889:             "        if True:\n"
890:             "            def nested_meth(self):\n                pass\n"
891:             "def helper():\n    def local_only():\n        return 1\n"
892:             "class Other:\n    def other_only(self):\n        return 1\n"
893:             "class Box:\n    def meth(self):\n        pass\n"
894:         )
895:         for sym in ("alias_sym", "CONST", "TYPED", "top_fn", "loop_fn", "with_sym", "exc_sym", "walrus_sym", "Box", "Box.meth", "nested_fn", "NestedBox", "NestedBox.nested_meth", "Other.other_only"):
896:             self.assertTrue(alignment.ast_has_symbol(src, sym), sym)
897:         # r1 P2-1：词法作用域隔离——函数内局部函数与无关类成员不得误判为模块顶层符号
898:         for missing in ("reexported", "gone_fn", "Box.gone", "Box.Box", "local_only", "other_only"):
899:             self.assertFalse(alignment.ast_has_symbol(src, missing), missing)
900:         with self.assertRaises(SyntaxError):
901:             alignment.ast_has_symbol("def broken(:", "broken")
902: 
903: 
904: class AlignmentRegressionR2Test(unittest.TestCase):
905:     """M7B T4-FIX1：逐条覆盖 astra r2 与 r1 的全部 P1/P2 回归。"""
906: 
907:     def test_p1_1_and_p1_2_pending_kind_and_coverage(self) -> None:
908:         """P1-1 & P1-2 & r1 P2-6：普通 build 升版不清图；混合修订分两支（仅 build 仍冻 / 仅 align 即解冻）；锥外 align 不清锥内项。"""
909:         with tempfile.TemporaryDirectory() as tmp:
910:             root = Path(tmp)
911:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
912:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
913:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
914: 
915:             # (1a) 锥内图 DRW-0001 普通 scope 升版只新增 build 任务并受理 → 不得清掉 DRW-0001
916:             d1_build_only = _add_task_to_drawing(
917:                 env["d1"], env["p2"], env["pin_a5"],
918:                 task_id="T02", kind="build", req_refs=["REQ-01"], ac_refs=["AC-01"],
919:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
920:                 t1_ac_refs=["AC-04"],
921:             )
922:             _register_drawing(root, d1_build_only, reason="scope")
923:             _accept_task(root, "DRW-0001", "T02")
924:             ev = support.events(root)
925:             self.assertEqual(alignment.pending(cone, ev, {})["drawings"], ["DRW-0001"])
926:             self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": d1_build_only}, pinned_drawings={"DRW-0001": env["d1"]})["drawings"], ["DRW-0001"])
927:             with self.assertRaises(dispatch.DispatchError) as exc_b:
928:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
929:             self.assertIn("E_ALIGNMENT_REQUIRED", exc_b.exception.detail)
930: 
931:         # (1b) r1 P2-6：从同一未受理混合修订分两独立支：支 A 仅受理 build → 仍 pending；支 B 仅受理 align（build 未受理）→ 即解冻
932:         for branch_accept in ("build_only", "align_only"):
933:             with self.subTest(branch=branch_accept), tempfile.TemporaryDirectory() as tmp:
934:                 root = Path(tmp)
935:                 cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
936:                 env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
937:                 _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
938:                 d1_mixed = _add_task_to_drawing(
939:                     env["d1"], env["p2"], env["pin_a5"],
940:                     task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
941:                     ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
942:                     retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
943:                     new_scope={"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03", "AC-04"]},
944:                     t1_ac_refs=["AC-04"],
945:                 )
946:                 t3_build = copy.deepcopy(d1_mixed["tasks"][0])
947:                 t3_build.update({"task_id": "T03", "kind": "build", "traces": {"prd": env["pin_p2"], "req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}})
948:                 d1_mixed["tasks"].append(t3_build)
949:                 d1_mixed = _resign(d1_mixed)
950:                 _register_drawing(root, d1_mixed, reason="scope")
951:                 if branch_accept == "build_only":
952:                     _accept_task(root, "DRW-0001", "T03")
953:                     self.assertEqual(alignment.pending(cone, support.events(root), {"DRW-0001": d1_mixed}, pinned_drawings={"DRW-0001": env["d1"]})["drawings"], ["DRW-0001"])
954:                     with self.assertRaises(dispatch.DispatchError) as exc_m:
955:                         dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
956:                     self.assertIn("E_ALIGNMENT_REQUIRED", exc_m.exception.detail)
957:                 else:
958:                     _accept_task(root, "DRW-0001", "T02")
959:                     self.assertEqual(alignment.pending(cone, support.events(root), {"DRW-0001": d1_mixed}, pinned_drawings={"DRW-0001": env["d1"]})["drawings"], [])
960:                     dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
961: 
962:         with tempfile.TemporaryDirectory() as tmp:
963:             root = Path(tmp)
964:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
965:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
966:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
967: 
968:             # (2) P1-2：DRW-0001 新增只认领锥外 REQ-03/AC-03 的 align 任务，受理后 REQ-01/DRW-0001 仍必须留在 pending
969:             d1_wrong_cov = _add_task_to_drawing(
970:                 env["d1"], env["p2"], env["pin_a5"],
971:                 task_id="T02", kind="align", req_refs=["REQ-03"], ac_refs=["AC-03"],
972:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_req3",
973:                 retires=[{"kind": "additive_only"}],
974:                 new_scope={"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03", "AC-04"]},
975:             )
976:             _register_drawing(root, d1_wrong_cov, reason="scope")
977:             _accept_task(root, "DRW-0001", "T02")
978:             pend = alignment.pending(cone, support.events(root), {"DRW-0001": d1_wrong_cov}, pinned_drawings={"DRW-0001": env["d1"]})
979:             self.assertEqual(pend["drawings"], ["DRW-0001"])
980:             self.assertEqual(pend["tasks"], ["DRW-0001/T01"])
981:             with self.assertRaises(dispatch.DispatchError) as exc_cov:
982:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
983:             self.assertIn("E_ALIGNMENT_REQUIRED", exc_cov.exception.detail)
984: 
985:     def test_p1_3_invalid_v2_on_non_mandatory_pair_freezes_all(self) -> None:
986:         """P1-3：不强制 @2 的版本对（仅新增 REQ）上，缺 rationale 的 complete @2 记录必须全冻结 E_ALIGNMENT_REQUIRED。"""
987:         with tempfile.TemporaryDirectory() as tmp:
988:             root = Path(tmp)
989:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True)
990:             # 再注册仅新增 REQ-04 的 PRD rev3 + ARCH rev6（无修改/删除，v2_required=False）
991:             p3 = copy.deepcopy(env["p2"])
992:             p3["revision"] = 3
993:             p3["requirements"].append({"req_id": "REQ-04", "statement": "纯新增四", "origin": "user", "acceptance": ["AC-04B"], "source_refs": ["codist/d#04"]})
994:             p3["acceptance"].append({"ac_id": "AC-04B", "criterion": "纯新增验四", "verify": {"kind": "command", "cmd": "{python} -m unittest tests.test_gamma.Gamma.test_ok", "expect_exit": 0}})
995:             h3 = _register_prd(root, p3)
996:             a6 = copy.deepcopy(env["a5"])
997:             a6["revision"] = 6
998:             a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": h3}
999:             support.append_arch(root, a6)
1000:             hp3 = {"prd_id": "PRD-0001", "prd_rev": 3, "arch_id": "ARCH-0001", "arch_rev": 6}
1001:             rec, _cone = _write_v2_record(root, env["head_pair"], hp3, env["a5"], a6, level="minor", milestones_aff=["M2"])
1002:             # 删掉 rationale，制造 E_IMPACT_SHAPE（不在 CONE_BLOCK_CODES 且 v2_blocked=False）
1003:             rec_path = root / "arch" / "impacts" / "PRD-0001.rev3__ARCH-0001.rev6.json"
1004:             broken = dict(rec)
1005:             broken["rationale"] = ""
1006:             rec_path.write_text(json.dumps(broken, ensure_ascii=False, indent=2), encoding="utf-8")
1007:             events = support.events(root)
1008:             st = arch_impact.level_state(root, events, hp3)
1009:             self.assertFalse(st["v2_required"])
1010:             self.assertFalse(st["v2_blocked"])
1011:             self.assertIn("E_IMPACT_SHAPE", _codes(st["problems"]))
1012:             for pt, kw in (
1013:                 ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"]}),
1014:                 ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"]}),
1015:             ):
1016:                 got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
1017:                 self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))
1018: 
1019:     def test_p1_4_grant_cannot_skip_pending_alignment_and_major_not_bypassed(self) -> None:
1020:         """P1-4 & r1 P1-1 & r1 P2-7：无 grant 时 minor+complete 确认放行；major+complete 不因无对齐冲突放行；grant 不可跳过 pending。"""
1021:         with tempfile.TemporaryDirectory() as tmp:
1022:             root = Path(tmp)
1023:             env = _seed_two_pair_repo(root, unclaimed_change=False)
1024:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1025:             ev = support.events(root)
1026:             # r1 P2-7：写 grant 前且 pending 非空时，指定里程碑 M1 的 milestone_confirm 在 minor+complete 下放行
1027:             self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": env["d1"]})["drawings"], ["DRW-0001"])
1028:             self.assertEqual(arch_impact.check_hold(root, "milestone_confirm", events=ev, milestone="M1", milestones=["M1"], now=NOW), [])
1029:             # 写入 grant 后，未对齐的 DRW-0001/T01 仍被 E_ALIGNMENT_REQUIRED 挡住
1030:             support.write_grant(root, task="DRW-0001/T01", drawings=["DRW-0001"], milestones=["M1"])
1031:             with self.assertRaises(dispatch.DispatchError) as exc:
1032:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
1033:             self.assertIn("E_ALIGNMENT_REQUIRED", exc.exception.detail)
1034: 
1035:         # r1 P1-1：major + complete（无 grant、未收口）不得因无对齐冲突放行锥外派工、注册、milestone_confirm 或清空后的 milestone_close
1036:         with tempfile.TemporaryDirectory() as tmp:
1037:             root = Path(tmp)
1038:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
1039:             env = _seed_two_pair_repo(root, unclaimed_change=False, new_ac_cmd=cmd_g)
1040:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="major", milestones_aff=["M1"])
1041:             ev = support.events(root)
1042:             self.assertIn("E_IMPACT_HOLD", _codes(arch_impact.check_hold(root, "milestone_confirm", events=ev, milestone="M1", milestones=["M1"], now=NOW)))
1043:             self.assertIn("E_IMPACT_HOLD", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev, drawing_id="DRW-0002", task="DRW-0002/T01", modules=["beta"], now=NOW)))
1044:             self.assertIn("E_IMPACT_HOLD", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0002", modules=["beta"], block=env["d2"], now=NOW)))
1045:             # 即便 DRW-0001 对齐完成清空 pending，major 下的 milestone_close 仍不得放行
1046:             cand = _add_task_to_drawing(
1047:                 env["d1"], env["p2"], env["pin_a5"],
1048:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1049:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
1050:                 retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
1051:                 t1_ac_refs=["AC-04"],
1052:             )
1053:             _register_drawing(root, cand, reason="scope")
1054:             _accept_task(root, "DRW-0001", "T02")
1055:             self.assertIn("E_IMPACT_HOLD", _codes(arch_impact.check_hold(root, "milestone_close", events=support.events(root), milestone="M1", now=NOW)))
1056: 
1057:     def test_p1_5_drawing_closed_cannot_bypass_non_complete_or_missing_freeze(self) -> None:
1058:         """P1-5：drawing_closed=True 不得绕过缺记录 / 校验不过 / 非 complete 的全冻结。"""
1059:         with tempfile.TemporaryDirectory() as tmp:
1060:             root = Path(tmp)
1061:             env = _seed_two_pair_repo(root, unclaimed_change=True)
1062:             events = support.events(root)
1063:             # 1) 缺记录 + drawing_closed=True
1064:             for pt, kw in (
1065:                 ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"], "drawing_closed": True}),
1066:                 ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"], "drawing_closed": True}),
1067:             ):
1068:                 got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
1069:                 self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))
1070:             # 2) degraded_unknown + drawing_closed=True
1071:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1072:             self.assertEqual(cone["status"], "degraded_unknown")
1073:             for pt, kw in (
1074:                 ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"], "drawing_closed": True}),
1075:                 ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"], "drawing_closed": True}),
1076:             ):
1077:                 got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
1078:                 self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))
1079: 
1080:     def test_p1_7_and_p2_4_closure_nested_symbol_and_dangling_symlink(self) -> None:
1081:         """P1-7 & P2-4：收口 absent_symbol 捕获 if True 嵌套定义；absent_file 对悬空符号链接报 E_ALIGN_RETIRE_REQUIRED。"""
1082:         with tempfile.TemporaryDirectory() as tmp:
1083:             root = Path(tmp)
1084:             new_cmd = "{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new"
1085:             env = _seed_two_pair_repo(root, unclaimed_change=False, new_ac_cmd=new_cmd)
1086:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor", milestones_aff=["M1"])
1087:             (root / "tests" / "test_alpha_v2.py").write_text(
1088:                 "import unittest\nfrom codist import alpha\nclass AlphaV2(unittest.TestCase):\n"
1089:                 "    def test_new(self):\n        self.assertEqual(alpha.run(), 'NEW_V2')\n",
1090:                 encoding="utf-8",
1091:             )
1092:             # P1-7：把 old_fn 藏在模块级 if True: 内，收口必须检出 E_ALIGN_RETIRE_REQUIRED
1093:             (root / "src" / "codist" / "alpha.py").write_text(
1094:                 "if True:\n    def old_fn():\n        return 'still_bound'\n\ndef run():\n    return 'NEW_V2'\n",
1095:                 encoding="utf-8",
1096:             )
1097:             retires = [
1098:                 {"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"},
1099:                 {"kind": "absent_file", "path": "src/codist/legacy_drop.py"},
1100:             ]
1101:             cand = _add_task_to_drawing(
1102:                 env["d1"], env["p2"], env["pin_a5"],
1103:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1104:                 ac_cmd=new_cmd, test_file="tests/test_alpha_v2.py", module="alpha", symbol="run_v2",
1105:                 retires=retires, t1_ac_refs=["AC-04"],
1106:             )
1107:             _register_drawing(root, cand)
1108:             _accept_task(root, "DRW-0001", "T02")
1109:             gaps_sym = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
1110:             self.assertEqual([g["code"] for g in gaps_sym], ["E_ALIGN_RETIRE_REQUIRED"])
1111:             self.assertIn("old_fn", gaps_sym[0]["detail"])
1112: 
1113:             # P2-4：删除 old_fn 后，在 src/codist/legacy_drop.py 放置指向已删除仓内目标的悬空链接
1114:             (root / "src" / "codist" / "alpha.py").write_text("def run():\n    return 'NEW_V2'\n", encoding="utf-8")
1115:             link_path = root / "src" / "codist" / "legacy_drop.py"
1116:             missing_target = root / "src" / "codist" / "deleted_target.py"
1117:             try:
1118:                 os.symlink(missing_target, link_path)
1119:                 real_symlink = True
1120:             except OSError:
1121:                 real_symlink = False
1122:             if real_symlink:
1123:                 gaps_link = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
1124:             else:
1125:                 orig_is_symlink, orig_resolve = Path.is_symlink, Path.resolve
1126:                 raw_norm = (root.resolve() / "src" / "codist" / "legacy_drop.py")
1127:                 tgt_norm = (root.resolve() / "src" / "codist" / "deleted_target.py")
1128:                 with (
1129:                     mock.patch.object(Path, "is_symlink", lambda self: True if self == raw_norm else orig_is_symlink(self)),
1130:                     mock.patch.object(Path, "resolve", lambda self, *a, **k: tgt_norm if self == raw_norm else orig_resolve(self, *a, **k)),
1131:                 ):
1132:                     gaps_link = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
1133:             self.assertEqual([g["code"] for g in gaps_link], ["E_ALIGN_RETIRE_REQUIRED"])
1134:             self.assertIn("legacy_drop.py", gaps_link[0]["detail"])
1135: 
1136:     def test_p2_2_existing_drawing_keeps_historical_claim_and_adds_outside_req(self) -> None:
1137:         """P2-2：记录后新建 DRW-0003 认领 REQ-01，其 rev2 原样保留 REQ-01 仅新增锥外 REQ-03 必须放行；修改旧任务仍拒。"""
1138:         with tempfile.TemporaryDirectory() as tmp:
1139:             root = Path(tmp)
1140:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
1141:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
1142:             _seed_plan(root, {"REQ-01": "M1", "REQ-02": "M2", "REQ-03": "M1"}, [{"id": "M1", "after": []}, {"id": "M2", "after": []}])
1143:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1144:             d3 = _compliant_v7_drawing(
1145:                 env["p2"], "DRW-0003", 1, "M1", env["pin_a5"],
1146:                 module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"],
1147:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py",
1148:             )
1149:             _register_drawing(root, d3)
1150:             # rev2 原样保留 T01(REQ-01/AC-01)，仅新增锥外 T02(REQ-03/AC-03) → scope amend 必须放行
1151:             d3_v2_ok = _add_task_to_drawing(
1152:                 d3, env["p2"], env["pin_a5"],
1153:                 task_id="T02", kind="build", req_refs=["REQ-03"], ac_refs=["AC-03"],
1154:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="gamma", symbol="run_req3",
1155:                 new_scope={"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03"]},
1156:             )
1157:             support.write_placeholder(root, kind="drawing", artifact_id="DRW-0003", revision=2, digest=drawing_hash(d3_v2_ok))
1158:             f_ok = drawing.amend_file(_write_candidate(root, d3_v2_ok), reason="scope", of=1, root=root, today=FIXED_DAY)
1159:             self.assertEqual([i for i in f_ok if i["severity"] == "block"], [], f_ok)
1160: 
1161:             # 反例：若 rev2 改动了涉及 REQ-01 的历史任务 T01，仍必须报 E_ALIGNMENT_REQUIRED
1162:             d3_v2_mod = copy.deepcopy(d3_v2_ok)
1163:             d3_v2_mod["tasks"][0]["title"] = "改写旧 REQ-01 任务"
1164:             d3_v2_mod = _resign(d3_v2_mod)
1165:             h_mod = arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0003", modules=["gamma"], block=d3_v2_mod, now=NOW)
1166:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(h_mod))
1167: 
1168:     def test_p2_3_unhashable_retires_kind_returns_error_not_typeerror(self) -> None:
1169:         """P2-3：retires=[{"kind": []}] 等不可哈希 kind 必须返回 E_ALIGN_RETIRE_REQUIRED，不得抛 TypeError。"""
1170:         for bad_kind in ([], {}, None, 123):
1171:             with self.subTest(kind=bad_kind):
1172:                 task = {"task_id": "T02", "kind": "align", "declarations": {"retires": [{"kind": bad_kind}]}}
1173:                 self.assertEqual(_codes(alignment.validate_retires(task)), ["E_ALIGN_RETIRE_REQUIRED"])
1174: 
1175:     def test_r1_p1_2_deleted_req_requires_targeted_retirement_not_unrelated_align(self) -> None:
1176:         """r1 P1-2：最新图删掉旧认领 REQ-01 并只挂锥外 align 不得清图；只有命中旧模块退役路径的 align 才清图。"""
1177:         cone = {
1178:             "ledger_seq": 5, "status": "complete",
1179:             "inputs": [{"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64}],
1180:             "first_order": {"reqs": ["REQ-01"], "acs": ["AC-01"], "components": ["c"], "drawings": ["DRW-0001"], "tasks": ["DRW-0001/T01"], "modules": ["alpha"]},
1181:             "second_order": {"drawings": [], "tasks": [], "modules": [], "adrs": []},
1182:         }
1183:         pdoc = {
1184:             "drawing_id": "DRW-0001", "revision": 1,
1185:             "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
1186:             "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}]},
1187:             "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}],
1188:         }
1189:         events = [
1190:             {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01"]}},
1191:             {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T02"]}},
1192:             {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
1193:         ]
1194:         # 1) 丢掉旧 REQ-01，只加锥外 REQ-03 + additive_only 的 align → 不得清图
1195:         fake_doc = {
1196:             "drawing_id": "DRW-0001", "revision": 2,
1197:             "scope": {"req_refs": ["REQ-03"], "ac_refs": ["AC-03"]},
1198:             "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}]},
1199:             "tasks": [{"task_id": "T02", "kind": "align", "traces": {"req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}, "declarations": {"retires": [{"kind": "additive_only"}]}}],
1200:         }
1201:         self.assertEqual(alignment.pending(cone, events, {"DRW-0001": fake_doc}, pinned_drawings={"DRW-0001": pdoc})["drawings"], ["DRW-0001"])
1202:         # 2) 无 pdoc 且最新版丢失全部一阶引用 → fail-closed 不得清图
1203:         self.assertEqual(alignment.pending(cone, events, {"DRW-0001": fake_doc})["drawings"], ["DRW-0001"])
1204:         # 3) 真实针对旧模块 src/codist/alpha.py 声明退役并受理 → 清图
1205:         retire_doc = copy.deepcopy(fake_doc)
1206:         retire_doc["tasks"][0]["declarations"]["retires"] = [{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}]
1207:         self.assertEqual(alignment.pending(cone, events, {"DRW-0001": retire_doc}, pinned_drawings={"DRW-0001": pdoc})["drawings"], [])
1208: 
1209:     def test_r1_p1_3_p1_4_p1_7_p1_9_gate_and_doc_hardening(self) -> None:
1210:         """r1 P1-3/4/7/9：派工不信调用方 task_kind/跨图前缀；--reason align 禁复用旧 align 与夹带 build；无 json_hash 禁信篡改 JSON；缺前版文档拒既有图。"""
1211:         with tempfile.TemporaryDirectory() as tmp:
1212:             root = Path(tmp)
1213:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
1214:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
1215:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1216:             ev = support.events(root)
1217:             # P1-3: 显式传 task_kind="align" 给普通 build 任务或跨图前缀不匹配均不得放行
1218:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev, drawing_id="DRW-0001", task="DRW-0001/T01", task_kind="align", modules=["alpha"], now=NOW)))
1219:             cand_d1 = _add_task_to_drawing(
1220:                 env["d1"], env["p2"], env["pin_a5"],
1221:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1222:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
1223:                 retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
1224:                 t1_ac_refs=["AC-04"],
1225:             )
1226:             _register_drawing(root, cand_d1, reason="scope")
1227:             ev2 = support.events(root)
1228:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev2, drawing_id="DRW-0001", task="DRW-0002/T02", task_kind="align", modules=["alpha"], now=NOW)))
1229:             # P1-4: 携带旧 T02(align) 原样不动、仅新增普通 build T03 的 rev3 走 --reason align 必拒
1230:             rev3_carry = copy.deepcopy(cand_d1)
1231:             rev3_carry["revision"] = 3
1232:             t3_b = copy.deepcopy(rev3_carry["tasks"][0])
1233:             t3_b.update({"task_id": "T03", "kind": "build", "traces": {"prd": env["pin_p2"], "req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}})
1234:             rev3_carry["tasks"].append(t3_b)
1235:             rev3_carry = _resign(rev3_carry)
1236:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev2, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=rev3_carry, now=NOW)))
1237:             # P1-7: 事件无 json_hash 时，篡改 .rev2.json 保留自报 drawing_hash 不得被 _registered_drawing_doc 信任
1238:             tampered_path = root / "drawings" / "DRW-0001.rev2.json"
1239:             tampered = json.loads(tampered_path.read_text(encoding="utf-8"))
1240:             tampered["tasks"][0]["kind"] = "align"
1241:             tampered_path.write_text(json.dumps(tampered, ensure_ascii=False), encoding="utf-8")
1242:             (root / "drawings" / "DRW-0001.md").unlink()
1243:             (root / "drawings" / "archive" / "DRW-0001.rev2.md").unlink()
1244:             ev_no_jhash = copy.deepcopy(ev2)
1245:             for item in ev_no_jhash:
1246:                 if item.get("type") == "drawing.validated" and item["payload"].get("drawing_id") == "DRW-0001" and item["payload"].get("revision") == 2:
1247:                     item["payload"].pop("json_hash", None)
1248:             self.assertIsNone(arch_impact._registered_drawing_doc(root, ev_no_jhash, "DRW-0001"))
1249:             # P1-9: 既有图前版注册文档不可读时，删掉锥内认领的候选 rev2 必报 E_ALIGNMENT_REQUIRED
1250:             d3 = _compliant_v7_drawing(env["p2"], "DRW-0003", 1, "M1", env["pin_a5"], module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"], ac_cmd=cmd_g, test_file="tests/test_gamma.py")
1251:             _register_drawing(root, d3)
1252:             for p in (root / "drawings" / "DRW-0003.rev1.json", root / "drawings" / "DRW-0003.md", root / "drawings" / "archive" / "DRW-0003.rev1.md"):
1253:                 p.unlink(missing_ok=True)
1254:             d3_drop = _compliant_v7_drawing(env["p2"], "DRW-0003", 2, "M2", env["pin_a5"], module="gamma", req_refs=["REQ-03"], ac_refs=["AC-03"], ac_cmd=cmd_g, test_file="tests/test_gamma.py")
1255:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0003", modules=["gamma"], block=d3_drop, now=NOW)))
1256: 
1257:     def test_r1_p1_6_p2_2_p2_3_p2_4_additive_malformed_nul_and_shared_baseline(self) -> None:
1258:         """r1 P1-6/P2-2/P2-3/P2-4：additive_only 禁挂既有 AC/改 source_refs；畸形锥不抛异常；NUL 路径拒且收口不崩；注册与收口共用跳版基线。"""
1259:         # P1-6: 既有 REQ.acceptance 尾增已存在 AC 或改 source_refs 均非纯增量；尾增全新 AC 为纯增量
1260:         p1 = _prd_doc(
1261:             1,
1262:             [{"req_id": "REQ-01", "statement": "s1", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]}],
1263:             [
1264:                 {"ac_id": "AC-01", "criterion": "c1", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
1265:                 {"ac_id": "AC-02", "criterion": "c2", "verify": {"kind": "command", "cmd": "y", "expect_exit": 0}},
1266:             ],
1267:         )
1268:         p_link_old_ac = copy.deepcopy(p1)
1269:         p_link_old_ac["revision"] = 2
1270:         p_link_old_ac["requirements"][0]["acceptance"].append("AC-02")
1271:         self.assertFalse(alignment.is_additive_only(p1, p_link_old_ac, ["REQ-01"], ["AC-01"])[0])
1272:         p_src_add = copy.deepcopy(p1)
1273:         p_src_add["revision"] = 2
1274:         p_src_add["requirements"][0]["source_refs"].append("codist/d#02")
1275:         self.assertFalse(alignment.is_additive_only(p1, p_src_add, ["REQ-01"], ["AC-01"])[0])
1276:         p_new_ac = copy.deepcopy(p1)
1277:         p_new_ac["revision"] = 2
1278:         p_new_ac["acceptance"].append({"ac_id": "AC-03", "criterion": "c3", "verify": {"kind": "command", "cmd": "z", "expect_exit": 0}})
1279:         p_new_ac["requirements"][0]["acceptance"].append("AC-03")
1280:         self.assertTrue(alignment.is_additive_only(p1, p_new_ac, ["REQ-01"], ["AC-01"])[0])
1281: 
1282:         # P2-3: NUL 路径注册拒绝且收口转为 gap（不抛 ValueError）
1283:         nul_task = {"task_id": "T02", "kind": "align", "declarations": {"retires": [{"kind": "absent_file", "path": "src/codist/a\x00.py"}]}}
1284:         self.assertEqual(_codes(alignment.validate_retires(nul_task)), ["E_ALIGN_RETIRE_REQUIRED"])
1285:         with tempfile.TemporaryDirectory() as tmp:
1286:             gap = closure._retire_predicate_gap(Path(tmp).resolve(), "DRW-0001/T02", {}, {"kind": "absent_file", "path": "src/codist/a\x00.py"}, p1, {}, {}, ())
1287:             self.assertIsNotNone(gap)
1288:             self.assertEqual(gap["code"], "E_ALIGN_RETIRE_REQUIRED")
1289: 
1290:         # P2-2: cone.first_order 为 JSON 数组时，check_hold 不抛 AttributeError 而返回约定拒绝码
1291:         with tempfile.TemporaryDirectory() as tmp:
1292:             root = Path(tmp)
1293:             env = _seed_two_pair_repo(root, unclaimed_change=False)
1294:             rec, _ = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1295:             bad_rec = copy.deepcopy(rec)
1296:             bad_rec["cone"]["first_order"] = ["not-a-dict"]
1297:             (root / "arch" / "impacts" / "PRD-0001.rev2__ARCH-0001.rev5.json").write_text(json.dumps(bad_rec, ensure_ascii=False), encoding="utf-8")
1298:             got = arch_impact.check_hold(root, "dispatch_request", events=support.events(root), drawing_id="DRW-0002", task="DRW-0002/T01", modules=["beta"], now=NOW)
1299:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got))
1300: 
1301:         # P2-4: 图从 PRD rev1 跳钉 rev3（rev2 曾改条款、rev3 恢复到 rev1）：注册与收口共用 rev1→rev3 基线，均放行 additive_only
1302:         with tempfile.TemporaryDirectory() as tmp:
1303:             root = Path(tmp)
1304:             env = _seed_two_pair_repo(root, unclaimed_change=False)
1305:             p3 = copy.deepcopy(env["p1"])
1306:             p3["revision"] = 3
1307:             h3 = _register_prd(root, p3)
1308:             a6 = copy.deepcopy(env["a5"])
1309:             a6["revision"] = 6
1310:             a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": h3}
1311:             inst_a6 = support.append_arch(root, a6)
1312:             pin_a6 = {"arch_id": "ARCH-0001", "revision": 6, "hash": inst_a6["digest"]}
1313:             cand_jump = _add_task_to_drawing(
1314:                 env["d1"], p3, pin_a6,
1315:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1316:                 ac_cmd="{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok", test_file="tests/test_alpha_v1.py",
1317:                 module="alpha", symbol="run_v3", retires=[{"kind": "additive_only"}], t1_ac_refs=["AC-04"],
1318:             )
1319:             ev3 = support.events(root)
1320:             f_reg: list[dict[str, str]] = []
1321:             drawing_prd.check_align_tasks(cand_jump, p3, ev3, root / "prd", f_reg)
1322:             self.assertEqual(f_reg, [])
1323:             gaps_cl = closure.check_align_retires(root, "M1", p3, [cand_jump], {}, events=ev3, today=FIXED_DAY)
1324:             self.assertEqual(gaps_cl, [])
1325: 
1326: 
1327: if __name__ == "__main__":  # pragma: no cover
1328:     unittest.main()
```
