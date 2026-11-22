# M7B T4-FIX1 代码静态复审任务（r3）

说明：**所有待审源码（带精确行号）、相对 `HEAD=e672b80` 的完整 diff、上一轮 r2 评审原文及行数对照已完整内联在下方。请直接基于下方内联材料做严格只读静态审查，不要调用任何 shell/文件工具，不要运行测试，不要改文件或写 Git。**

## 派工写集与授权依据

本轮派工单明确授权写集：
- `src/codist/alignment.py`（新增，≤340 行）
- `src/codist/{impact_points,arch_impact,closure,drawing_prd,drawing,drawing_schema,declarations}.py`、`docs/DRAWING-CODES.md`
- `tests/**`（只改 T4 相关夹具/断言：`tests/test_alignment_flow.py` 新增，`tests/test_impact_cone.py` L808–825 同步 P1-4）
- `dispatch/M7B/T4/**`、`dispatch/M7B/T4-FIX1/**`
- 禁区（不得修改）：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`docs/TODO.md`、`docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` 等其他文件。

## 行数对照（相对 `HEAD=e672b80`）

| 文件 | HEAD 行数 | 当前行数 |
|---|---:|---:|
| `src/codist/alignment.py` | 0 | 336 |
| `src/codist/impact_points.py` | 345 | 400 |
| `src/codist/arch_impact.py` | 1567 | 1558 |
| `src/codist/closure.py` | 1324 | 1438 |
| `src/codist/drawing_prd.py` | 267 | 356 |
| `src/codist/drawing.py` | 1473 | 1473 |
| `src/codist/drawing_schema.py` | 1011 | 1011 |
| `src/codist/declarations.py` | 395 | 397 |
| `docs/DRAWING-CODES.md` | 588 | 588 |

## 本轮（r2 → r3）逐项修复摘要

- **A1** (`alignment.py` `pending`): 若 `did in pinned_revs` 且 `pdoc` 缺失/非映射，直接 `continue`（fail-closed），绝不把缺失钉住图当空集掩盖被删义务；同时当 `head_prd_rev > 0` 且事件/文档缺失合法 `prd.rev` 时同样 fail-closed。
- **A2** (`alignment.py` `_mod_path_map`/`_task_mod_ids`/`_pdoc_ref_paths`/`pending`): 退役目标路径仅取自 `pdoc`（绝不合并最新图新增模块，并校验 `is_safe_rel_path(path_prefix)`），且对每个 `miss_r` / `miss_a` 逐项验证存在命中**该条目在 `pdoc` 对应任务/模块路径**的具体退役谓词。
- **A3** (`alignment.py` `_non_align_edit_ok`/`has_new_align_work`): 过滤装饰性键 `_COSMETIC_TASK_KEYS = {"title", "order_reason"}`，要求实质 `align` 变更（且不允许把既有非 align 任务改为 align）；对既有非 align 任务仅允许 `traces.prd` 重钉与 `req_refs`/`ac_refs` 收缩/移交，其余任何修改一律拒绝。
- **A4** (`alignment.py` `has_new_align_work`): 严格要求 `is_existing and rev >= 2 and isinstance(prior_block, Mapping)`，未注册的 rev1 新图永不可借 `reason="align"` 绕过跨图依赖门。
- **A5** (`alignment.py` `_header_exprs`/`_same_scope_walrus`/`_body_has_parts`): 在保留函数/类体词法作用域隔离的同时，扫描 `FunctionDef`/`AsyncFunctionDef`/`ClassDef`/`Lambda` 的求值头部表达式（装饰器、默认参数、注解、返回注解、基类、关键字参数、type_params）中的同作用域海象绑定。
- **A6** (`drawing_prd.py` `previous_prd_block`): 删除未验哈希的 `curr_rev - 1` 回退；仅依据账本 `prd.registered` 事件或前版 `drawing.validated.prd` pin 解析 `(prev_rev, expected_hash)`，读取产物后核验 `prd_id`、`revision` 与 `prd_hash(machine) == expected_hash`，任一不符返回 `None` 拒绝 `additive_only`。
- **A7** (`alignment.py` `pending`): 计算剩余 pending 模块时对每个 `d in rem_d` 同时取最新版与钉住版模块并集 `lm | pm`（任一缺失即保守回退全锥模块），pending 图最新版移除共享模块不会提前释放其钉住模块。
- **A8** (`alignment.py` `check_drawing_policy`): 既有图在 `pend.reqs`/`pend.acs` 非空时，`block is None or prior_block is None` 均返回 `E_ALIGNMENT_REQUIRED`（fail-closed）。
- **A9** (`closure.py` `_ac_passed`): `cases` 分支在整组层与逐 case 层均显式检查 `not self_skipped`。
- **B1** (`alignment.py` `pending`): 跟踪 `post_new`、`post_latest`、`pre_accepted`；锥前未受理的既有 `align` 任务在锥后经实质修改（`pt_map[tid]["kind"] == "align"` 且 `_subst` 变化）并在该修订之后受理，可清图。
- **B2** (`closure.py` `_retire_predicate_gap`): 先校验 `raw.parent.resolve().is_relative_to(base)` 并检 `raw.is_symlink()`；对 `absent_file` 终端链接直接返回 gap，其余解析失败捕获 `(OSError, ValueError, RuntimeError)` 统一转为 `E_ALIGN_RETIRE_REQUIRED` gap。
- **B3** (`alignment.py` `pending`): 兼容设计 §3 T4 第 194 行两参契约 `pending(cone, events, drawings=None, *, pinned_drawings=None)`：两参调用不再抛 `TypeError`，而是明确 fail-closed（返回全锥 pending）；清图须注入已核验最新与钉住快照，docstring 与回归测试均明确覆盖（注：设计文档不在 T4-FIX1 写集内）。
- **B4** (`tests/test_alignment_flow.py` `test_p1_4`): 先在同一快照正面断言 `alignment.is_cleared(cone_m, pend_cl)` 为 `True`，再断言 `milestone_close` 对 `M1` 仍因独立 major 门报 `E_IMPACT_HOLD`。
- **C1 (P3 记录)**: 仅记录在案（`drawing.py:811` 兼容旧事件契约）。

## 审查目标

逐条核对上一轮 `codex-r2.md` 的 9 P1 (`A1–A9`) / 4 P2 (`B1–B4`) 是否全部闭环，并检查新改动是否引入任何 P0/P1/P2/P3 缺陷。
末尾严格输出两行：
- `P0=n P1=n P2=n P3=n`
- `CONCLUSION: pass`（P0/P1/P2 全为 0）或 `CONCLUSION: fail`

## 上一轮评审原文 `dispatch/M7B/T4-FIX1/review/codex-r2.md`

**复审不通过。** 常规目标不再因 `major + complete` 自动放行，派工也不再相信调用方自报的 `task_kind`。但仍有可从内联代码直接推出的误放行：旧认领证据缺失时可以缩小对齐义务，新图可以借 `reason="align"` 跳过依赖检查，未绑定注册哈希的旧 PRD 可以充当退役证明。

本次仅审查内联材料；未调用工具、未运行测试、未改文件或 Git。以下将“原反例已修”与“整条规则已闭环”分开判定。

**r1 逐项复核**

| r1 项 | 判定 | 依据 |
|---|---|---|
| P1-1 `complete` 解除 major | 原缺陷已修 | `src/codist/impact_points.py:380`、`:387` 对 major 回落到原影响面门；不应把 `milestone_confirm` 加入无条件放行名单。清空后的收口回归仍有证据缺口，见 B4。 |
| P1-2 最新图缩小覆盖义务 | **未闭环** | 已读取的钉住图会参与求并集，但部分旧认领不可见、退役路径属于无关模块时仍可清图，见 A1、A2。 |
| P1-3 自报派工类型 | 已修 | `src/codist/arch_impact.py:1280` 核对任务前缀，`:1325` 无条件以注册任务覆盖提示字段。 |
| P1-4 携带历史 align 冒充本次工作 | **部分修复** | 原样携带旧 align、只新增 build，以及 `block=None` 的原例均被拒；仍可夹带既有普通任务的无关修改，见 A3。 |
| P1-5 顶层绑定漏检 | **部分修复** | `for` 目标已识别，但定义头部在外层产生的绑定仍漏检，见 A5。 |
| P1-6 `additive_only` 放过旧条款改动 | 原两例已针对修复 | `src/codist/alignment.py:273` 比较含 `source_refs` 的元信息，`:276` 要求尾增 AC 为本版新建。两条反例已有断言；`:260` 的等价快路未在材料中展开，不能把断言当作执行收据。 |
| P1-7 注册图 JSON 只验自报哈希 | 已修 | `src/codist/arch_impact.py:1258` 只在有事件 `json_hash` 时采信 JSON；Markdown 回退重算 `drawing_hash`。 |
| P1-8 缺 pending 图释放共享模块 | 原缺文档例已修；**规则未闭环** | `src/codist/alignment.py:173` 回退全锥；但 pending 图最新版可读、模块已改时仍会误释放，见 A7。 |
| P1-9 缺前版看不见删除 | 有候选图的原例已修 | `src/codist/alignment.py:207` 拒绝缺可信前版；唯一入口缺候选图时仍绕过差集证明，见 A8。 |
| P2-1 AST 跨词法作用域误冻 | 原例已修 | `src/codist/alignment.py:308` 仅为匹配的点分名称进入类体，不再把 `helper` 内局部定义或 `Other` 的成员当成顶层同名符号。 |
| P2-2 畸形锥加载时抛异常 | 原例已修 | `src/codist/arch_impact.py:1289` 在加载前检查记录状态，`:1291` 对阶次与图纸列表判型。 |
| P2-3 NUL 路径使收口异常 | NUL 原例已修 | `src/codist/alignment.py:26` 拒控制字符；`src/codist/closure.py:944` 捕获 `ValueError`。另有受支持解释器上的链接环异常，见 B2。 |
| P2-4 注册、收口选不同 PRD | 版本选择原例已修 | 两门现共用 `previous_prd_block`，跳钉 1→3 的对照已写；共用选择器不等于共用**可信内容**，见 A6。 |
| P2-5 两参数 `pending` 契约 | **部分修复** | 最新快照已改为必需参数，所示消费者已迁移；设计同步未见，见 B3。 |
| P2-6 混合修订受理正例不隔离 | 已修 | `tests/test_alignment_flow.py:932` 建立独立分支，分别只受理 build、只受理 align，并检查真实派工门。 |
| P2-7 里程碑正例不隔离 | 原例已修 | `tests/test_alignment_flow.py:1027` 在写 grant 前断言 pending 非空，再指定 `M1`；`:1042` 另证 major 拒绝确认。 |
| P2-8 写集越权 | 已闭环 | 本轮派工明确授权 `declarations.py` 和该处 T4 断言。修改后的旧测试区分两种拒绝码，不作为未变的 AC-179 c1–c5 证据。 |

**P1 — 误放行或错误收口**

- **A1｜缺钉住图时，保留一项认领即可掩盖另一项删除。** `src/codist/alignment.py:143` 把缺失的 `pdoc` 当空集；`:145` 只在交集**完全为空**时拒绝。若钉住图认领两个被改条款，最新图只保留第一个，已受理 align 也只覆盖第一个，`:159` 仍清图。`tests/test_alignment_flow.py:1203` 只测了“全部丢失”。旧侧无法核验时应保留 pending，或从其他已核验证据恢复完整义务。
- **A2｜一个无关模块的退役声明能抵消全部缺失条款。** `src/codist/alignment.py:141` 合并旧图和最新图的全部模块路径，`:159` 用一次 `any(...)` 消掉全部 `miss_r/miss_a`。旧义务属于 `alpha`，候选图新增无关模块 `gamma`；只声明删除 `gamma` 的文件，也能给已从候选图移除的 `alpha` 条款清账。应逐项绑定退役证据与钉住的旧任务或模块，不能只证明“路径属于这张图”。
- **A3｜修改 align 标题即可夹带普通任务变更。** `src/codist/alignment.py:49` 将 align 的任意字节变化算作新工作，却只排除**新 ID** 的非 align 任务。改一个未冻结 align 的标题，同时扩大既有未冻结 build 的无关工作范围，即可在 `src/codist/impact_points.py:355` 取得提前豁免。应区分实质对齐变更与描述变更，并检查既有普通任务的无关差集；不应一概禁止为对齐所必需的重钉或移交认领。
- **A4｜新图可冒充 align amend，跳过待对齐依赖。** 对未注册的 rev1 候选图，`src/codist/alignment.py:43` 只要求“存在 align”。向唯一判定入口传 `reason="align"`，即使同图还有 build，且 `depends_on` 指向 pending 图，`src/codist/impact_points.py:358` 也先返回空 hold，根本不到跨图检查。这违反 AC-181 c2。amend 豁免应绑定同一已注册图的可信前版；新图必须经过依赖门。
- **A5｜定义头部的外层绑定仍可被签为不存在。** `src/codist/alignment.py:297`、`:326` 跳过整个函数定义，而不仅是函数体。模块级 `def helper(arg=(old_fn := replacement)): pass` 会在定义 `helper` 时把 `old_fn` 绑定到模块，扫描却返回不存在，`src/codist/closure.py:956` 不报 gap。应按求值作用域扫描默认值、装饰器等定义头部，同时保留函数体隔离。
- **A6｜两门共用的“上一版已注册 PRD”没有内容绑定。** `src/codist/drawing_prd.py:117` 在无注册版本证据时退回 `curr_rev - 1`；`:120` 读文件后只检查 `machine` 是字典，不核对其 ID、revision 或注册摘要。把前版文件中的机器块替换成当前条款，两门就可能把实际修改判为等价。应按注册事件或前图的可信 PRD pin 加载并核验内容；不能核验即拒绝 `additive_only`。
- **A7｜pending 图最新版移除共享模块，会提前释放旧模块。** `src/codist/alignment.py:163`、`:169` 只从**最新**图计算剩余模块。若钉住时 A、B 共用 `m`，A 已对齐，B 尚未对齐但最新版已从 `m` 改为 `n`，`:171` 会把 `m` 从 pending 模块中删除，第三图对 `m` 的普通派工随即放行。应保留 B 的钉住模块义务，直到有 B 自己的对齐证据。
- **A8｜缺候选图的既有图注册查询仍然 fail-open。** `src/codist/alignment.py:206` 仅在 `block is not None` 时证明条款差集。对记录后新建、历史上认领锥内 REQ 的图，以其 ID、互斥模块调用 `drawing_register`，既不传候选块也没有上下文时，无法知道下一版是否删除认领，仍可得到空 hold。应返回“缺候选、不能证明差集”，而不是把查询结果当作注册许可。
- **A9｜cases 的跳过收据可被当作实跑通过。** `src/codist/closure.py:916` 对 command 明确拒绝 `self_skipped`，`:919` 的 cases 分支却只检查 `setup_failed` 和各 case 的退出值、代码。给该判据一个带 `self_skipped=True` 且退出值匹配的 case 收据，仍返回真；与 AC-181 c3 的“实跑通过”不符。应在整组和逐 case 层拒绝跳过收据。此结论针对所示收据消费者，不推断未展示的 runner 一定产生该组合。

**P2 — 误冻结、异常与证据缺口**

- **B1｜门允许修改旧 align，pending 却永不承认该工作。** `src/codist/alignment.py:49` 接受同 ID 的 align 修改；`:124` 只记录 `tids - pre_tasks`，`:139` 又要求 ID 在该记录中。锥形成前已有、尚未受理的 align，经合规 amend 增补覆盖并在新版受理，仍不能清图。受理证据应关联本次任务版本，而非要求任务 ID 首次出现。
- **B2｜链接环仍能使收口异常退出。** `src/codist/closure.py:942` 对终端链接也先调用 `resolve()`；在项目支持的 Python 3.12 上，链接环可引发 `RuntimeError`，不在 `:944` 的捕获列表中。对 `absent_file`，终端链接本身已足以判定“仍存在”；其他解析失败应统一转为 `E_ALIGN_RETIRE_REQUIRED`。
- **B3｜`pending` 破坏性签名变更未给出设计迁移证据。** `src/codist/alignment.py:93` 已要求第三参数；所示消费者已更新，但本轮写集与 diff 没有同步 r1 指出的设计第 194 行。仍按设计调用的消费者会得到 `TypeError`。应补获授权的设计修订，并明确最新快照和钉住快照各自缺失时的行为。
- **B4｜major 收口反例仍未证明走到“pending 已清空”分支。** `tests/test_alignment_flow.py:1053` 注册候选并受理任务，`:1055` 就断言 `E_IMPACT_HOLD`。若 pending 实现退化为“永不清图”，该断言照样通过。应在同一快照先断言 `alignment.is_cleared(...)` 为真，再断言具体 `M1` 被独立 major 门拒绝。

**P3 — 审计可读性**

- **C1｜提交时丢失操作员实际选择的 amend 理由。** `src/codist/drawing.py:811` 把 `reason="align"` 改传为 `"scope"` 或 `None`。不应靠理由字段授予豁免，但仅凭该提交参数也不能区分“执行了 align amend”与普通修订。若为兼容旧事件契约，应另留可复核的原始操作理由。

**规模核对。** `alignment.py` 为 338/340，余 2 行；`impact_points.py` 为 400/400；`closure.py` 为 1433/1440，余 7 行；`arch_impact.py` 从 1567 降到 1558，净减 9 行。所列规模门合规，不抵消功能缺陷。末尾计数按独立发现 A1–A9、B1–B4、C1 统计，不重复计入 r1 对照表。

P0=0 P1=9 P2=4 P3=1
CONCLUSION: fail

## 完整源码：`src/codist/alignment.py`（带行号）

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
  18: _COSMETIC_TASK_KEYS = frozenset({"title", "order_reason"})
  19: 
  20: def _str_list(items: Any) -> list[str]:
  21:     return sorted({x for x in (items or ()) if isinstance(x, str) and x.strip()})
  22: def _is_rev(value: Any) -> bool:
  23:     return isinstance(value, int) and not isinstance(value, bool) and value >= 1
  24: def is_safe_rel_path(value: Any) -> bool:
  25:     return isinstance(value, str) and bool(t := value.strip()) and t == value and not (t.startswith(("/", "\\")) or ":" in t or "\\" in t or any(ord(c) < 32 for c in t)) and all(p and p not in (".", "..") for p in t.split("/"))
  26: def _task_refs(task: Mapping[str, Any]) -> tuple[set[str], set[str]]:
  27:     tr = task.get("traces") if isinstance(task.get("traces"), Mapping) else {}
  28:     return ({r for r in (tr.get("req_refs") or ()) if isinstance(r, str) and r}, {a for a in (tr.get("ac_refs") or ()) if isinstance(a, str) and a})
  29: def _drawing_refs(doc: Mapping[str, Any]) -> tuple[set[str], set[str]]:
  30:     sc = doc.get("scope") if isinstance(doc.get("scope"), Mapping) else {}
  31:     reqs, acs = {r for r in (sc.get("req_refs") or ()) if isinstance(r, str) and r}, {a for a in (sc.get("ac_refs") or ()) if isinstance(a, str) and a}
  32:     for tr, ta in (_task_refs(t) for t in (doc.get("tasks") or ()) if isinstance(t, Mapping)):
  33:         reqs, acs = reqs | tr, acs | ta
  34:     return reqs, acs
  35: def _subst(task: Mapping[str, Any]) -> bytes:
  36:     return canonical_bytes({k: v for k, v in task.items() if k not in _COSMETIC_TASK_KEYS})
  37: def has_align_task(block: Mapping[str, Any] | None) -> bool:
  38:     return isinstance(block, Mapping) and any(isinstance(t, Mapping) and t.get("kind") == "align" for t in (block.get("tasks") or ()))
  39: 
  40: def _non_align_edit_ok(old_t: Mapping[str, Any], new_t: Mapping[str, Any]) -> bool:
  41:     if canonical_bytes({k: v for k, v in old_t.items() if k != "traces"}) != canonical_bytes({k: v for k, v in new_t.items() if k != "traces"}):
  42:         return False
  43:     (or_, oa), (nr, na) = _task_refs(old_t), _task_refs(new_t)
  44:     ot, nt = (t.get("traces") if isinstance(t.get("traces"), Mapping) else {} for t in (old_t, new_t))
  45:     return nr <= or_ and na <= oa and canonical_bytes({k: v for k, v in ot.items() if k not in ("prd", "req_refs", "ac_refs")}) == canonical_bytes({k: v for k, v in nt.items() if k not in ("prd", "req_refs", "ac_refs")})
  46: 
  47: def has_new_align_work(block: Mapping[str, Any] | None, prior_block: Mapping[str, Any] | None, *, is_existing: bool = False) -> bool:
  48:     """校验 ``--reason align`` 必绑定已注册既有图的可信前版、引入实质 align 变更且不夹带普通任务越界修改。"""
  49:     if not (is_existing and isinstance(block, Mapping) and _is_rev(block.get("revision")) and int(block["revision"]) >= 2 and isinstance(prior_block, Mapping)):
  50:         return False
  51:     pt = {t["task_id"]: t for t in (prior_block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
  52:     ct = {t["task_id"]: t for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
  53:     has_new = any(t.get("kind") == "align" and (tid not in pt or (pt[tid].get("kind") == "align" and _subst(pt[tid]) != _subst(t))) for tid, t in ct.items())
  54:     bad_other = any((tid not in pt and t.get("kind") != "align") or (tid in pt and pt[tid].get("kind") != "align" and not _non_align_edit_ok(pt[tid], t)) for tid, t in ct.items())
  55:     return has_new and not bad_other
  56: 
  57: def align_claimed_acs(block: Mapping[str, Any] | None) -> set[str]:
  58:     return {a for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and isinstance(tr := t.get("traces"), Mapping) for a in (tr.get("ac_refs") or ()) if isinstance(a, str) and a.strip()} if isinstance(block, Mapping) else set()
  59: def is_existing_drawing(drawing_id: Any, events: Iterable[Mapping[str, Any]] | None) -> bool:
  60:     return bool(isinstance(drawing_id, str) and drawing_id and any(isinstance(ev, Mapping) and ev.get("type") == "drawing.validated" and isinstance(p := ev.get("payload"), Mapping) and p.get("drawing_id") == drawing_id for ev in (events or ())))
  61: 
  62: def drawing_cross_targets(block: Mapping[str, Any] | None) -> tuple[set[str], set[str]]:
  63:     if not isinstance(block, Mapping):
  64:         return set(), set()
  65:     sid = block.get("drawing_id") if isinstance(block.get("drawing_id"), str) else None
  66:     arch = block.get("architecture") if isinstance(block.get("architecture"), Mapping) else {}
  67:     ref_d = {tid for ep in (arch.get("entrypoints") or ()) if isinstance(ep, Mapping) and isinstance(ref := ep.get("ref"), Mapping) and isinstance(tid := ref.get("drawing_id"), str) and tid and tid != sid}
  68:     deps = [p for t in (block.get("tasks") or ()) if isinstance(t, Mapping) for d in (t.get("depends_on") or ()) if (p := drawing_schema.dependency_ref(d)) is not None and p[0] is not None and p[0] != sid]
  69:     return ref_d | {p[0] for p in deps}, {f"{p[0]}/{p[1]}" for p in deps}
  70: 
  71: def _doc_modules(doc: Mapping[str, Any] | None) -> set[str] | None:
  72:     if not isinstance(doc, Mapping) or not isinstance(arch := doc.get("architecture"), Mapping) or not isinstance(mods := arch.get("modules"), list):
  73:         return None
  74:     return {m["id"] for m in mods if isinstance(m, Mapping) and isinstance(m.get("id"), str) and m["id"]}
  75: 
  76: def _mod_path_map(doc: Mapping[str, Any] | None) -> dict[str, set[str]]:
  77:     mods = doc["architecture"].get("modules") if isinstance(doc, Mapping) and isinstance(doc.get("architecture"), Mapping) else ()
  78:     out: dict[str, set[str]] = {}
  79:     for m in (m for m in (mods or ()) if isinstance(m, Mapping) and isinstance(m.get("id"), str) and m["id"].strip()):
  80:         mid, pp = m["id"].strip(), m.get("path_prefix")
  81:         out.setdefault(mid, {f"src/codist/{mid}.py"}).update({pp} if is_safe_rel_path(pp) else ())
  82:     return out
  83: 
  84: def _task_mod_ids(task: Mapping[str, Any]) -> set[str]:
  85:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
  86:     dls = [dl for dl in (task.get("deliverables") or ()) if isinstance(dl, Mapping)]
  87:     return ({i.split("#", 1)[0] for i in (decl.get("authority_of") or ()) if isinstance(i, str) and "#" in i}
  88:             | {n[11:-3] for dl in dls if (n := str(dl.get("name") or "")).startswith("src/codist/") and n.endswith(".py")}
  89:             | {p["ref"].split("#", 1)[0] for dl in dls for p in (dl.get("produces") or ()) if isinstance(p, Mapping) and isinstance(p.get("ref"), str) and "#" in p["ref"]})
  90: 
  91: def _pdoc_ref_paths(pdoc: Mapping[str, Any] | None, ref_r: set[str], ref_a: set[str]) -> set[str]:
  92:     if not isinstance(pdoc, Mapping):
  93:         return set()
  94:     pmap = _mod_path_map(pdoc)
  95:     t_mods = set().union(*(_task_mod_ids(t) for t in (pdoc.get("tasks") or ()) if isinstance(t, Mapping) and ((_task_refs(t)[0] & ref_r) or (_task_refs(t)[1] & ref_a)))) if pdoc.get("tasks") else set()
  96:     chosen = (t_mods & set(pmap)) or t_mods
  97:     return set().union(*(pmap.get(m, {f"src/codist/{m}.py"}) for m in chosen)) if chosen else (set().union(*pmap.values()) if pmap else set())
  98: 
  99: def _task_retires_target(task: Mapping[str, Any], target_paths: set[str]) -> bool:
 100:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
 101:     return bool(target_paths) and any(isinstance(i, Mapping) and i.get("kind") in ("absent_symbol", "absent_literal", "absent_file") and isinstance(p := i.get("path"), str) and (p in target_paths or any(p.startswith(tp.rstrip("/") + "/") for tp in target_paths)) for i in (decl.get("retires") if isinstance(decl.get("retires"), list) else ()))
 102: 
 103: def _changed_drawing_refs(block: Mapping[str, Any], prior_block: Mapping[str, Any]) -> tuple[set[str], set[str]]:
 104:     (cr, ca), (pr, pa) = _drawing_refs(block), _drawing_refs(prior_block)
 105:     diff_r, diff_a = cr ^ pr, ca ^ pa
 106:     pt = {t["task_id"]: t for t in (prior_block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
 107:     ct = {t["task_id"]: t for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
 108:     for p_t, c_t in ((pt.get(tid), ct.get(tid)) for tid in set(pt) | set(ct)):
 109:         if p_t is None or c_t is None or canonical_bytes(p_t) != canonical_bytes(c_t):
 110:             for tr, ta in (_task_refs(t) for t in (p_t, c_t) if isinstance(t, Mapping)):
 111:                 diff_r, diff_a = diff_r | tr, diff_a | ta
 112:     return diff_r, diff_a
 113: 
 114: def pending(cone: Mapping[str, Any], events: Iterable[Mapping[str, Any]] | None, drawings: Mapping[str, Mapping[str, Any]] | None = None, *, pinned_drawings: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, list[str]]:
 115:     """计算锥内待对齐集合；支持两参设计契约（``drawings=None`` 或任一快照缺失均 fail-closed）。"""
 116:     docs, pdocs = (drawings or {}), (pinned_drawings or {})
 117:     fo, so = (cone.get(k) if isinstance(cone.get(k), Mapping) else {} for k in ("first_order", "second_order"))
 118:     fo_d, so_d, fo_t, so_t = (set(_str_list(d.get(k))) for d, k in ((fo, "drawings"), (so, "drawings"), (fo, "tasks"), (so, "tasks")))
 119:     fo_m, so_m, fo_r, fo_a = (set(_str_list(d.get(k))) for d, k in ((fo, "modules"), (so, "modules"), (fo, "reqs"), (fo, "acs")))
 120:     cone_d, cone_t, cone_m = fo_d | so_d, fo_t | so_t, fo_m | so_m
 121:     cone_seq = cone.get("ledger_seq") if _is_rev(cone.get("ledger_seq")) else None
 122:     pinned_revs: dict[str, int] = {}
 123:     for e in (e for e in (cone.get("inputs") or ()) if isinstance(e, Mapping) and e.get("kind") == "drawing" and isinstance(e.get("id"), str) and _is_rev(e.get("rev"))):
 124:         pinned_revs[e["id"]] = max(pinned_revs.get(e["id"], 0), int(e["rev"]))
 125:     head_prd_rev = max((int(e["rev"]) for e in (cone.get("inputs") or ()) if isinstance(e, Mapping) and e.get("kind") == "prd" and _is_rev(e.get("rev"))), default=0)
 126:     pre_tasks, post_new, post_latest, latest_post_rev, accepted, pre_accepted = {}, {}, {}, {}, {}, {}
 127:     for idx, ev in enumerate(ev for ev in (events or ()) if isinstance(ev, Mapping) and isinstance(ev.get("payload"), Mapping)):
 128:         etype, p, order = ev.get("type"), ev["payload"], (int(ev["seq"]) if _is_rev(ev.get("seq")) else idx)
 129:         if etype == "drawing.validated" and isinstance(did := p.get("drawing_id"), str) and _is_rev(rev := p.get("revision")):
 130:             tids = {t for t in (p.get("task_ids") or ()) if isinstance(t, str) and t}
 131:             after = (order > cone_seq) if cone_seq is not None else (int(rev) > pinned_revs.get(did, 0))
 132:             prd_rev = p.get("prd").get("rev") if isinstance(p.get("prd"), Mapping) else None
 133:             if not after:
 134:                 pre_tasks.setdefault(did, set()).update(tids)
 135:             elif not (head_prd_rev > 0 and (not _is_rev(prd_rev) or int(prd_rev) < head_prd_rev)):
 136:                 latest_post_rev[did] = max(latest_post_rev.get(did, 0), int(rev))
 137:                 dm_new, dm_all = post_new.setdefault(did, {}), post_latest.setdefault(did, {})
 138:                 for tid in tids:
 139:                     dm_all[tid] = order
 140:                     if tid not in pre_tasks.get(did, set()):
 141:                         dm_new.setdefault(tid, order)
 142:         elif etype == "task.accepted" and isinstance(tid := p.get("task_id"), str) and tid.strip():
 143:             did = p.get("drawing_id") if isinstance(p.get("drawing_id"), str) and p.get("drawing_id") else None
 144:             if did is None and "/" in tid:
 145:                 did, tid = tid.split("/", 1)
 146:             if did is not None:
 147:                 accepted.setdefault(did, set()).add((order, tid))
 148:                 if cone_seq is not None and order <= cone_seq:
 149:                     pre_accepted.setdefault(did, set()).add(tid)
 150:     aligned_d: set[str] = set()
 151:     for did in sorted(cone_d):
 152:         doc, pdoc = docs.get(did), pdocs.get(did)
 153:         d_prd = doc.get("prd").get("rev") if isinstance(doc, Mapping) and isinstance(doc.get("prd"), Mapping) else None
 154:         if not isinstance(doc, Mapping) or doc.get("revision") != latest_post_rev.get(did) or (did in pinned_revs and not isinstance(pdoc, Mapping)) or (head_prd_rev > 0 and (not _is_rev(d_prd) or int(d_prd) < head_prd_rev)):
 155:             continue
 156:         pt_map = {t["task_id"]: t for t in (pdoc.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)} if isinstance(pdoc, Mapping) else {}
 157:         dm_new, dm_all, pa_tids = post_new.get(did, {}), post_latest.get(did, {}), pre_accepted.get(did, set())
 158:         align_orders = {tid: (dm_new[tid] if tid in dm_new else dm_all[tid]) for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and isinstance(tid := t.get("task_id"), str) and (tid in dm_new or (tid in dm_all and tid not in pa_tids and tid in pt_map and pt_map[tid].get("kind") == "align" and _subst(pt_map[tid]) != _subst(t)))}
 159:         align_tasks = [t for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") in align_orders]
 160:         doc_r, doc_a = _drawing_refs(doc)
 161:         if did in fo_d:
 162:             pr, pa = _drawing_refs(pdoc) if isinstance(pdoc, Mapping) else (set(), set())
 163:             need_r, need_a = (doc_r | pr) & fo_r, (doc_a | pa) & fo_a
 164:             if (fo_r or fo_a) and not (need_r or need_a):
 165:                 continue
 166:         else:
 167:             so_tids = {t.split("/", 1)[1] for t in so_t if t.startswith(f"{did}/")}
 168:             so_ts = [t for src in (doc, pdoc) if isinstance(src, Mapping) for t in (src.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") in so_tids]
 169:             if so_tids and not so_ts:
 170:                 continue
 171:             need_r, need_a = (set().union(*(_task_refs(t)[0] for t in so_ts)) if so_ts else set()), (set().union(*(_task_refs(t)[1] for t in so_ts)) if so_ts else set())
 172:         del_paths = _pdoc_ref_paths(pdoc, need_r - doc_r, need_a - doc_a) if ((need_r - doc_r) or (need_a - doc_a)) else set()
 173:         rel = [t for t in align_tasks if (_task_refs(t)[0] & need_r) or (_task_refs(t)[1] & need_a) or (del_paths and _task_retires_target(t, del_paths))] if (need_r or need_a) else align_tasks
 174:         acc = accepted.get(did, set())
 175:         if not (rel and all(any(o >= align_orders[t["task_id"]] and (cone_seq is None or o > cone_seq) for o, at in acc if at == t["task_id"]) for t in rel)):
 176:             continue
 177:         miss_r, miss_a = need_r - set().union(*(_task_refs(t)[0] for t in rel)), need_a - set().union(*(_task_refs(t)[1] for t in rel))
 178:         if not (miss_r or miss_a) or (not ((miss_r & doc_r) or (miss_a & doc_a)) and all(any(_task_retires_target(t, _pdoc_ref_paths(pdoc, {r}, set())) for t in rel) for r in miss_r) and all(any(_task_retires_target(t, _pdoc_ref_paths(pdoc, set(), {a})) for t in rel) for a in miss_a)):
 179:             aligned_d.add(did)
 180:     rem_d, rem_t, rem_m = cone_d - aligned_d, {t for t in cone_t if t.split("/", 1)[0] not in aligned_d}, set()
 181:     if rem_d or rem_t:
 182:         rem_pairs = [(_doc_modules(docs.get(d)), _doc_modules(pdocs.get(d)) if d in pinned_revs else set()) for d in rem_d]
 183:         if all(lm is not None and pm is not None for lm, pm in rem_pairs):
 184:             rem_m |= (fo_m if (not fo_d or (fo_d & rem_d) or (not rem_d and (fo_t & rem_t))) else set()) | (so_m if (not so_d or (so_d & rem_d) or (not rem_d and (so_t & rem_t))) else set())
 185:             al_m = set().union(*(m for d in aligned_d if (m := _doc_modules(docs.get(d))) is not None)) if aligned_d else set()
 186:             rm_m = set().union(*(lm | pm for lm, pm in rem_pairs if lm is not None and pm is not None)) if rem_pairs else set()
 187:             rem_m = (rem_m - (al_m - rm_m)) | (cone_m & rm_m)
 188:         else:
 189:             rem_m = set(cone_m)
 190:     return {"drawings": sorted(rem_d), "tasks": sorted(rem_t), "modules": sorted(rem_m), "reqs": sorted(fo_r), "acs": sorted(fo_a), "aligned_drawings": sorted(cone_d & aligned_d)}
 191: 
 192: def is_cleared(cone: Mapping[str, Any], pend: Mapping[str, Any]) -> bool:
 193:     return isinstance(cone, Mapping) and cone.get("status") == "complete" and not (pend.get("drawings") or ()) and not (pend.get("tasks") or ())
 194: 
 195: def dispatch_conflicts(pend: Mapping[str, Any], *, drawing_id: str | None = None, task: str | None = None, modules: Iterable[str] | None = ()) -> list[str]:
 196:     p_d, p_t, p_m = set(pend.get("drawings") or ()), set(pend.get("tasks") or ()), set(pend.get("modules") or ())
 197:     if not (p_d or p_t or p_m):
 198:         return []
 199:     if drawing_id is None:
 200:         return ["派工目标无法定位图纸，且存在待对齐集合（fail-closed）"]
 201:     reasons = ([f"图纸 {drawing_id} 仍在待对齐集合中，请先完成 kind:align 任务"] if drawing_id in p_d else []) + ([f"任务 {task} 仍在待对齐集合中"] if (task is not None and task in p_t) else [])
 202:     if modules is None:
 203:         reasons.append(f"读不到 {drawing_id} 声明的模块集合，无法证明与待对齐模块无交集")
 204:     elif touched := sorted(set(modules) & p_m):
 205:         reasons.append(f"目标引用了待对齐模块 {touched}")
 206:     return reasons
 207: 
 208: def check_drawing_policy(block: Mapping[str, Any] | None, cone: Mapping[str, Any], pend: Mapping[str, Any], *, reason: str | None = None, is_existing: bool = False, drawing_id: str | None = None, modules: Iterable[str] | None = (), prior_block: Mapping[str, Any] | None = None) -> list[dict[str, str]]:
 209:     """记录后图纸注册策略（设计 §3 T4 第 3 条）：区分锥内图 / 新 drawing_id / 既有图新版本。"""
 210:     del cone
 211:     did = block.get("drawing_id") if isinstance(block, Mapping) and isinstance(block.get("drawing_id"), str) else drawing_id
 212:     if reason == "align":
 213:         return [] if has_new_align_work(block, prior_block, is_existing=is_existing) else [drawing_finding(CODE_ALIGN_REQUIRED, "/tasks", "drawing amend --reason align 必绑定既有图可信前版、引入实质 align 变更且不夹带普通任务越界修改")]
 214:     p_d, p_t, p_m = set(pend.get("drawings") or ()), set(pend.get("tasks") or ()), set(pend.get("modules") or ())
 215:     if did is not None and did in p_d:
 216:         return [drawing_finding(CODE_ALIGN_REQUIRED, "/drawing_id", f"锥内图纸 {did} 的新版本只能经 drawing amend --reason align 注册")]
 217:     ref_d, ref_t = drawing_cross_targets(block)
 218:     if dep_hits := sorted((ref_d & p_d) | (ref_t & p_t)):
 219:         return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture", f"跨图依赖或入口引用指向待对齐集合 {dep_hits}，须待被依赖方对齐完成后再注册")]
 220:     if not (is_existing or (isinstance(block, Mapping) and _is_rev(block.get("revision")) and int(block["revision"]) >= 2)):
 221:         return []
 222:     if pend.get("reqs") or pend.get("acs"):
 223:         if block is None or prior_block is None:
 224:             return [drawing_finding(CODE_ALIGN_REQUIRED, "/revision" if block is not None else "/scope", f"缺少既有图纸 {did or ''} 候选块或可信上一版注册文档，无法证明未增改或删除锥覆盖条款")]
 225:         cand_r, cand_a = _changed_drawing_refs(block, prior_block)
 226:         if touched := sorted((cand_r & set(pend.get("reqs") or ())) | (cand_a & set(pend.get("acs") or ()))):
 227:             return [drawing_finding(CODE_ALIGN_REQUIRED, "/scope", f"既有图纸 {did or ''} 新版本涉及锥覆盖条款 {touched}，必须走 drawing amend --reason align 并落 impact@2")]
 228:     if p_m and (modules is None or (hit_m := sorted(set(modules) & p_m))):
 229:         msg = "读不到模块集合，无法证明与待对齐模块无交集" if modules is None else f"既有图纸 {did or ''} 涉及待对齐模块 {hit_m}，必须走 drawing amend --reason align"
 230:         return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture/modules", msg)]
 231:     return []
 232: 
 233: def validate_retires(task: Mapping[str, Any], path: str = "/declarations/retires") -> list[dict[str, str]]:
 234:     """校验 ``kind: "align"`` 的 ``declarations.retires[]`` 四谓词闭集与形状。"""
 235:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
 236:     if "retires" not in decl:
 237:         return [drawing_finding(CODE_RETIRE_REQUIRED, path, "kind:\"align\" 任务必须声明非空 declarations.retires[]")] if task.get("kind") == "align" else []
 238:     raw = decl.get("retires")
 239:     if not isinstance(raw, list) or not raw:
 240:         return [drawing_finding(CODE_RETIRE_REQUIRED, path, "declarations.retires 必须是非空对象数组")]
 241:     out: list[dict[str, str]] = []
 242:     for idx, it in enumerate(raw):
 243:         sub = f"{path}/{idx}"
 244:         if not isinstance(it, Mapping):
 245:             out.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "retires 条目必须是对象"))
 246:         elif not isinstance(k := it.get("kind"), str) or k not in RETIRE_KINDS:
 247:             out.append(drawing_finding(CODE_RETIRE_REQUIRED, f"{sub}/kind", f"retires 谓词只允许 {sorted(RETIRE_KINDS)}，实际 {it.get('kind')!r}"))
 248:         elif (k == "absent_symbol" and not (set(it) == {"kind", "path", "symbol"} and is_safe_rel_path(it.get("path")) and isinstance(it.get("symbol"), str) and _SYMBOL_RE.fullmatch(it["symbol"]) is not None)) or (k == "absent_literal" and not (set(it) == {"kind", "path", "literal"} and is_safe_rel_path(it.get("path")) and isinstance(lit := it.get("literal"), str) and len(lit) >= 3 and lit.strip())) or (k == "absent_file" and not (set(it) == {"kind", "path"} and is_safe_rel_path(it.get("path")))) or (k == "additive_only" and set(it) != {"kind"}):
 249:             out.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, f"{k} 谓词字段缺失、多余或格式非法"))
 250:     return out
 251: 
 252: def has_additive_only(task: Mapping[str, Any]) -> bool:
 253:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
 254:     return isinstance(raw := decl.get("retires"), list) and any(isinstance(i, Mapping) and i.get("kind") == "additive_only" for i in raw)
 255: 
 256: def _is_cases_append_only(old_ac: Mapping[str, Any], new_ac: Mapping[str, Any]) -> bool:
 257:     ov, nv = old_ac.get("verify"), new_ac.get("verify")
 258:     if canonical_bytes({k: v for k, v in old_ac.items() if k != "verify"}) != canonical_bytes({k: v for k, v in new_ac.items() if k != "verify"}) or not (isinstance(ov, Mapping) and isinstance(nv, Mapping) and ov.get("kind") == "cases" and nv.get("kind") == "cases") or canonical_bytes({k: v for k, v in ov.items() if k != "cases"}) != canonical_bytes({k: v for k, v in nv.items() if k != "cases"}):
 259:         return False
 260:     oc, nc = ov.get("cases"), nv.get("cases")
 261:     return isinstance(oc, list) and isinstance(nc, list) and len(nc) >= len(oc) and canonical_bytes(nc[:len(oc)]) == canonical_bytes(oc)
 262: 
 263: def is_additive_only(prev_prd: Mapping[str, Any], curr_prd: Mapping[str, Any], req_refs: Iterable[str], ac_refs: Iterable[str]) -> tuple[bool, list[str]]:
 264:     r_list, a_list = _str_list(req_refs), _str_list(ac_refs)
 265:     if not r_list and not a_list:
 266:         return False, ["align 任务未认领任何 REQ/AC，无法证明 additive_only"]
 267:     if slice_digest.verify_upstream_pin("prd", prev_prd, curr_prd, {"req_refs": r_list, "ac_refs": a_list}).equivalent:
 268:         return True, []
 269:     old_r, new_r = slice_digest._keyed(prev_prd.get("requirements"), "req_id"), slice_digest._keyed(curr_prd.get("requirements"), "req_id")
 270:     old_a, new_a = slice_digest._keyed(prev_prd.get("acceptance"), "ac_id"), slice_digest._keyed(curr_prd.get("acceptance"), "ac_id")
 271:     old_g, new_g = slice_digest._glossary_terms(prev_prd.get("glossary")), slice_digest._glossary_terms(curr_prd.get("glossary"))
 272:     reasons, check_acs = [], set(a_list)
 273:     for rid in (r for r in r_list if r in old_r):
 274:         if rid not in new_r:
 275:             reasons.append(f"既有需求 {rid} 被删除")
 276:             continue
 277:         o_req, n_req = old_r[rid], new_r[rid]
 278:         ov, nv = o_req.get("acceptance") or [], n_req.get("acceptance") or []
 279:         if canonical_bytes({k: v for k, v in o_req.items() if k != "acceptance"}) != canonical_bytes({k: v for k, v in n_req.items() if k != "acceptance"}):
 280:             reasons.append(f"既有需求 {rid} 正文或元信息被修改")
 281:         if not (isinstance(ov, list) and isinstance(nv, list) and len(nv) >= len(ov) and canonical_bytes(nv[:len(ov)]) == canonical_bytes(ov) and all(isinstance(x, str) and x not in old_a and x in new_a for x in nv[len(ov):])):
 282:             reasons.append(f"既有需求 {rid} 的 acceptance 修改/删除了既有项或关联了已存在的 AC")
 283:         stmt = o_req.get("statement") if isinstance(o_req.get("statement"), str) else ""
 284:         reasons.extend(f"既有需求 {rid} 引用的术语 {term} 被修改或删除" for term, o_val in sorted(old_g.items()) if term in stmt and new_g.get(term) != o_val)
 285:         check_acs.update(a for a in ov if isinstance(a, str))
 286:     for aid in (a for a in sorted(check_acs) if a in old_a):
 287:         if aid not in new_a:
 288:             reasons.append(f"既有验收 {aid} 被删除")
 289:         elif canonical_bytes(old_a[aid]) != canonical_bytes(new_a[aid]) and not _is_cases_append_only(old_a[aid], new_a[aid]):
 290:             reasons.append(f"既有验收 {aid} 被修改（非 cases 末尾纯追加）")
 291:     return not reasons, reasons
 292: 
 293: def _target_binds(node: ast.AST | None, name: str) -> bool:
 294:     return (isinstance(node, ast.Name) and node.id == name) or (isinstance(node, (ast.Tuple, ast.List)) and any(_target_binds(e, name) for e in node.elts)) or (isinstance(node, ast.Starred) and _target_binds(node.value, name))
 295: 
 296: def _header_exprs(node: ast.AST) -> list[ast.AST]:
 297:     if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
 298:         a = node.args
 299:         ann = [x.annotation for x in (*a.posonlyargs, *a.args, *a.kwonlyargs, *((a.vararg,) if a.vararg else ()), *((a.kwarg,) if a.kwarg else ())) if x.annotation is not None]
 300:         return [*node.decorator_list, *a.defaults, *(d for d in a.kw_defaults if d is not None), *ann, *((node.returns,) if node.returns is not None else ()), *getattr(node, "type_params", ())]
 301:     if isinstance(node, ast.Lambda):
 302:         return [*node.args.defaults, *(d for d in node.args.kw_defaults if d is not None)]
 303:     return [*node.decorator_list, *node.bases, *node.keywords, *getattr(node, "type_params", ())] if isinstance(node, ast.ClassDef) else []
 304: 
 305: def _same_scope_walrus(nodes: Sequence[ast.AST], name: str) -> bool:
 306:     stack = list(nodes)
 307:     while stack:
 308:         cur = stack.pop()
 309:         if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
 310:             stack.extend(_header_exprs(cur))
 311:         elif isinstance(cur, ast.NamedExpr) and isinstance(cur.target, ast.Name) and cur.target.id == name:
 312:             return True
 313:         else:
 314:             stack.extend(ast.iter_child_nodes(cur))
 315:     return False
 316: 
 317: def _body_has_parts(stmts: Sequence[ast.stmt], parts: Sequence[str]) -> bool:
 318:     head, rest, queue = parts[0], parts[1:], list(stmts)
 319:     while queue:
 320:         n = queue.pop(0)
 321:         if isinstance(n, ast.ClassDef) and n.name == head and (not rest or _body_has_parts(n.body, rest)):
 322:             return True
 323:         queue.extend((*n.body, *n.orelse) if isinstance(n, (ast.If, ast.While, ast.For, ast.AsyncFor)) else n.body if isinstance(n, (ast.With, ast.AsyncWith)) else (*n.body, *n.orelse, *n.finalbody, *(s for h in n.handlers for s in h.body)) if isinstance(n, (ast.Try, ast.TryStar)) else [s for c in n.cases for s in c.body] if isinstance(n, ast.Match) else ())
 324:         if not rest and ((isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == head) or (isinstance(n, ast.TypeAlias) and n.name.id == head) or (isinstance(n, (ast.For, ast.AsyncFor)) and _target_binds(n.target, head)) or (isinstance(n, (ast.With, ast.AsyncWith)) and any(_target_binds(it.optional_vars, head) for it in n.items)) or (isinstance(n, (ast.Try, ast.TryStar)) and any(h.name == head for h in n.handlers)) or (isinstance(n, ast.Match) and any((isinstance(p, (ast.MatchAs, ast.MatchStar)) and p.name == head) or (isinstance(p, ast.MatchMapping) and p.rest == head) for c in n.cases for p in ast.walk(c.pattern))) or (isinstance(n, ast.Assign) and any(_target_binds(t, head) for t in n.targets)) or (isinstance(n, (ast.AnnAssign, ast.AugAssign)) and _target_binds(n.target, head)) or (isinstance(n, (ast.Import, ast.ImportFrom)) and any((a.asname or a.name.split(".", 1)[0]) == head for a in n.names)) or _same_scope_walrus(_header_exprs(n) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else [n], head)):
 325:             return True
 326:     return False
 327: 
 328: def ast_has_symbol(source_text: str, symbol: str) -> bool:
 329:     """用 AST 检查源码中是否仍存在指定顶层或点分符号（语法错直接上抛以 fail-closed）。"""
 330:     return _body_has_parts(ast.parse(source_text).body, symbol.split("."))
 331: 
 332: __all__ = [
 333:     "CODE_ALIGN_REQUIRED", "CODE_RETIRE_REQUIRED", "RETIRE_KINDS", "align_claimed_acs", "ast_has_symbol",
 334:     "check_drawing_policy", "dispatch_conflicts", "drawing_cross_targets", "has_additive_only", "has_align_task",
 335:     "has_new_align_work", "is_additive_only", "is_cleared", "is_existing_drawing", "is_safe_rel_path", "pending", "validate_retires",
 336: ]
```

## 关键源码切片（带行号）

### `src/codist/impact_points.py` (L335–400)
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

### `src/codist/arch_impact.py` (L1240–1370)
```python
1240:     channels, grants, grant_findings = _channel_table(
1241:         root, events, value, state, target=target, now=now
1242:     )
1243:     return {
1244:         "pair": value,
1245:         "state": state,
1246:         "channels": channels,
1247:         "grants": grants,
1248:         "grant_findings": grant_findings,
1249:         "held": target,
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
1359: 
1360: def closed_drawings(events: Iterable[Mapping[str, Any]] | None) -> set[str]:
1361:     """已完工图纸：有 ``drawing.closed`` 且其后没有 ``drawing.reopened``。"""
1362:     state: dict[str, bool] = {}
1363:     for event in events or ():
1364:         if not isinstance(event, Mapping):
1365:             continue
1366:         payload = event.get("payload") if isinstance(event.get("payload"), Mapping) else {}
1367:         drawing_id = payload.get("drawing_id") if isinstance(payload, Mapping) else None
1368:         if not isinstance(drawing_id, str):
1369:             continue
1370:         if event.get("type") == "drawing.closed":
```

### `src/codist/closure.py` (L905–1025)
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
 919:     if kind == "cases" and not res.get("setup_failed") and not res.get("self_skipped"):
 920:         cmap, cases = (res.get("cases") if isinstance(res.get("cases"), Mapping) else {}), (v.get("cases") if isinstance(v.get("cases"), list) else [])
 921:         return bool(cases) and all(isinstance(c, Mapping) and isinstance(cid := c.get("id"), str) and isinstance(cr := cmap.get(cid), Mapping) and not cr.get("self_skipped") and cr.get("actual_exit") == c.get("expect_exit") and (c.get("expect_code") is None or cr.get("actual_code") == c.get("expect_code")) for c in cases)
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
 942:         if not raw.parent.resolve().is_relative_to(base):
 943:             return gap("E_ALIGN_RETIRE_REQUIRED", f"retires 路径越界：{rel}")
 944:         is_link = raw.is_symlink()
 945:         if kind == "absent_file" and is_link:
 946:             return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_file 未满足：文件仍存在 {rel}")
 947:         target = raw.resolve()
 948:         exists = is_link or target.exists()
 949:     except (OSError, ValueError, RuntimeError) as exc:
 950:         return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 路径无法解析 {rel}（{exc}）")
 951:     if not target.is_relative_to(base):
 952:         return gap("E_ALIGN_RETIRE_REQUIRED", f"retires 路径越界：{rel}")
 953:     if kind == "absent_file":
 954:         return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_file 未满足：文件仍存在 {rel}") if exists else None
 955:     if not exists:
 956:         return None
 957:     if not target.is_file():
 958:         return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 目标不是普通文件：{rel}")
 959:     try:
 960:         text = target.read_text(encoding="utf-8")
 961:         if kind == "absent_symbol" and alignment.ast_has_symbol(text, item["symbol"]):
 962:             return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_symbol 未满足：符号 {item['symbol']} 仍存在于 {rel}")
 963:         if kind == "absent_literal" and item["literal"] in text:
 964:             return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_literal 未满足：字面量 {item['literal']!r} 仍存在于 {rel}")
 965:     except (OSError, UnicodeError, SyntaxError) as exc:
 966:         return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 无法解析 {rel}（{exc}）")
 967:     return None
 968: 
 969: 
 970: def check_align_retires(
 971:     root: Path, milestone: str, prd: Mapping[str, Any], blocks: Sequence[Mapping[str, Any]],
 972:     ac_results: Mapping[str, Any], *, events: Sequence[Mapping[str, Any]] = (), strict: bool = True,
 973:     deferred_acs: Mapping[str, Any] | None = None, today: date | None = None,
 974: ) -> list[dict[str, Any]]:
 975:     """M7B T4 / REQ-155：收口时要求 ``kind:align`` 的目标 AC 实跑通过且全部 ``retires[]`` 成立。"""
 976:     gaps, base = [], Path(root).resolve()
 977:     prd_acs = {a["ac_id"]: a for a in (prd.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str)}
 978:     unreach = {i["ac_id"] for i in prd_consistency.unreachable_acs(prd, base)} if (strict and (base / "src").is_dir()) else set()
 979:     state: dict[str, Any] = {"temporary": None, "root": None}
 980:     prev_cache: dict[tuple[Any, Any], Any] = {}
 981:     try:
 982:         for block in sorted(blocks, key=lambda b: str(b.get("drawing_id") or "")):
 983:             if block.get("milestone") != milestone:
 984:                 continue
 985:             did = str(block.get("drawing_id") or "")
 986:             for task in block.get("tasks") or ():
 987:                 if not isinstance(task, Mapping) or task.get("kind") != "align":
 988:                     continue
 989:                 subj = f"{did}/{task.get('task_id') or ''}"
 990:                 if rerrs := alignment.validate_retires(task, f"{subj}/retires"):
 991:                     gaps.extend({"level": "L1", "gap": True, "code": e["code"], "subject": subj, "detail": e["message"]} for e in rerrs)
 992:                     continue
 993:                 traces = task.get("traces") if isinstance(task.get("traces"), Mapping) else {}
 994:                 for item in (task.get("declarations") or {}).get("retires") or ():
 995:                     if pgap := _retire_predicate_gap(base, subj, block, item, prd, traces, prev_cache, events):
 996:                         gaps.append(pgap)
 997:                 for ac_id in sorted({a for a in (traces.get("ac_refs") or ()) if isinstance(a, str) and a}):
 998:                     if deferred_acs and ac_id in deferred_acs:
 999:                         gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 被延期，收口要求实跑通过"})
1000:                         continue
1001:                     node = prd_acs.get(ac_id)
1002:                     if node is None or ac_id in unreach:
1003:                         gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 缺失或不可达"})
1004:                         continue
1005:                     res = ac_results.get(ac_id)
1006:                     if res is None:
1007:                         v = node.get("verify") if isinstance(node.get("verify"), Mapping) else {}
1008:                         vk = v.get("kind")
1009:                         res = _run_command(v, base, state) if vk == "command" else (_run_cases(v, base, state) if vk == "cases" else (_run_file(v, base) if vk == "file" else None))
1010:                     if not _ac_passed(node, res, root=base, milestone=milestone, today=today):
1011:                         gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 实跑未通过"})
1012:     finally:
1013:         if state.get("temporary") is not None:
1014:             state["temporary"].cleanup()
1015:     return gaps
1016: 
1017: 
1018: def _collect(
1019:     root: Path, milestone: str, *, today: date, strict: bool = True, now: str | None = None,
1020: ) -> dict[str, Any]:
1021:     plan = _load_plan(root)
1022:     prd = _load_prd(root)
1023:     blocks = _load_blocks(root)
1024:     previous = _load_projection(root, milestone)
1025:     deferred = _deferred(previous)
```

### `src/codist/drawing_prd.py` (L80–175)
```python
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
  94:     """定位与 ``block`` 对比的上一版已注册 PRD 并核验其 ID、revision 与注册摘要（注册/收口共用）。"""
  95:     prd_id, curr_rev = prd_block.get("prd_id"), prd_block.get("revision")
  96:     if not is_str(prd_id) or not isinstance(curr_rev, int) or isinstance(curr_rev, bool) or curr_rev < 2 or artifact_dir is None:
  97:         return None
  98:     ev_list = list(events) if events is not None else []
  99:     reg_prd: dict[int, str] = {
 100:         int(p["revision"]): p["prd_hash"]
 101:         for ev in ev_list
 102:         if is_dict(ev) and ev.get("type") == "prd.registered" and is_dict(p := ev.get("payload"))
 103:         and p.get("prd_id") == prd_id and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool)
 104:         and p["revision"] < curr_rev and is_str(p.get("prd_hash")) and bool(p["prd_hash"])
 105:     }
 106:     prev_rev: int | None = None
 107:     expected_hash: str | None = None
 108:     did, rev = block.get("drawing_id"), block.get("revision")
 109:     if is_str(did) and isinstance(rev, int) and not isinstance(rev, bool) and rev >= 2:
 110:         prior_drw = [
 111:             (int(p["revision"]), int(p["prd"]["rev"]), p["prd"].get("hash"))
 112:             for ev in ev_list
 113:             if is_dict(ev) and ev.get("type") == "drawing.validated" and is_dict(p := ev.get("payload"))
 114:             and p.get("drawing_id") == did and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool) and p["revision"] < rev
 115:             and is_dict(p.get("prd")) and p["prd"].get("id") == prd_id
 116:             and isinstance(p["prd"].get("rev"), int) and not isinstance(p["prd"].get("rev"), bool) and p["prd"]["rev"] < curr_rev
 117:         ]
 118:         if prior_drw:
 119:             _drev, prev_rev, pin_hash = max(prior_drw, key=lambda x: x[0])
 120:             reg_hash = reg_prd.get(prev_rev)
 121:             if reg_hash is not None and is_str(pin_hash) and pin_hash != reg_hash:
 122:                 return None
 123:             expected_hash = reg_hash or (pin_hash if is_str(pin_hash) and pin_hash else None)
 124:     if prev_rev is None:
 125:         if not reg_prd:
 126:             return None
 127:         prev_rev = max(reg_prd)
 128:         expected_hash = reg_prd[prev_rev]
 129:     if not expected_hash:
 130:         return None
 131:     path = Path(artifact_dir) / f"{prd_id}.rev{prev_rev}.json"
 132:     try:
 133:         data = json.loads(path.read_text(encoding="utf-8"))
 134:     except (OSError, UnicodeDecodeError, json.JSONDecodeError):
 135:         return None
 136:     machine = data.get("machine") if isinstance(data, dict) else None
 137:     if not is_dict(machine) or machine.get("prd_id") != prd_id or machine.get("revision") != prev_rev:
 138:         return None
 139:     return machine if prd_hash(machine) == expected_hash else None
 140: 
 141: 
 142: def check_align_tasks(
 143:     block: dict[str, Any],
 144:     prd_block: Any,
 145:     events: Iterable[dict[str, Any]] | None,
 146:     artifact_dir: str | Path | None,
 147:     findings: list[dict[str, str]],
 148: ) -> None:
 149:     """REQ-155：校验 kind:\"align\" 的 declarations.retires[] 与 additive_only 真纯增量。"""
 150:     for idx, task in enumerate(block.get("tasks") or ()):
 151:         if not is_dict(task):
 152:             continue
 153:         rpath = f"/tasks/{idx}/declarations/retires"
 154:         retire_errs = alignment.validate_retires(task, rpath)
 155:         findings.extend(retire_errs)
 156:         if retire_errs or task.get("kind") != "align" or not alignment.has_additive_only(task):
 157:             continue
 158:         if not is_dict(prd_block):
 159:             add(findings, "E_ALIGN_RETIRE_REQUIRED", rpath, "缺少当前 PRD 机器块，无法核验 additive_only")
 160:             continue
 161:         curr_rev = prd_block.get("revision")
 162:         if isinstance(curr_rev, int) and not isinstance(curr_rev, bool) and curr_rev >= 2:
 163:             prev_prd = previous_prd_block(block, prd_block, events, artifact_dir)
 164:             if prev_prd is None:
 165:                 add(findings, "E_ALIGN_RETIRE_REQUIRED", rpath, "读不到上一版 PRD 注册产物，无法证明 additive_only 纯增量")
 166:                 continue
 167:             traces = task.get("traces") if is_dict(task.get("traces")) else {}
 168:             ok, reasons = alignment.is_additive_only(prev_prd, prd_block, strings(traces.get("req_refs")), strings(traces.get("ac_refs")))
 169:             if not ok:
 170:                 add(findings, "E_ALIGN_RETIRE_REQUIRED", rpath, "伪造 additive_only：" + "；".join(reasons))
 171: 
 172: 
 173: def check_prd_consistency(
 174:     block: dict[str, Any],
 175:     prd_block: Any,
```

### `tests/test_alignment_flow.py` (L825–end)
```python
 825: 
 826:     def test_pending_requires_all_align_tasks_accepted_and_ignores_regular_accept(self) -> None:
 827:         cone = {
 828:             "ledger_seq": 5,
 829:             "status": "complete",
 830:             "inputs": [{"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64}],
 831:             "first_order": {"reqs": ["REQ-01"], "acs": ["AC-01"], "components": ["c"], "drawings": ["DRW-0001"], "tasks": ["DRW-0001/T01"], "modules": ["m1"]},
 832:             "second_order": {"drawings": ["DRW-0002"], "tasks": ["DRW-0002/T01"], "modules": ["m2"], "adrs": []},
 833:         }
 834:         drw1_rev1 = {
 835:             "drawing_id": "DRW-0001", "revision": 1,
 836:             "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
 837:             "architecture": {"modules": [{"id": "m1"}]},
 838:             "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}],
 839:         }
 840:         drw1_rev2 = {
 841:             "drawing_id": "DRW-0001", "revision": 2,
 842:             "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
 843:             "architecture": {"modules": [{"id": "m1"}]},
 844:             "tasks": [
 845:                 {"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
 846:                 {"task_id": "T02", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
 847:                 {"task_id": "T03", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
 848:             ],
 849:         }
 850:         drw2_rev1 = {
 851:             "drawing_id": "DRW-0002", "revision": 1,
 852:             "scope": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]},
 853:             "architecture": {"modules": [{"id": "m2"}]},
 854:             "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]}}],
 855:         }
 856:         events = [
 857:             {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01"]}},
 858:             {"seq": 6, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T01"}},
 859:             {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "reason": "scope", "task_ids": ["T01", "T02", "T03"]}},
 860:             {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
 861:         ]
 862:         docs = {"DRW-0001": drw1_rev2, "DRW-0002": drw2_rev1}
 863:         pdocs = {"DRW-0001": drw1_rev1}
 864:         p1 = alignment.pending(cone, events, docs, pinned_drawings=pdocs)
 865:         self.assertEqual(p1["drawings"], ["DRW-0001", "DRW-0002"])
 866:         self.assertEqual(p1["tasks"], ["DRW-0001/T01", "DRW-0002/T01"])
 867:         self.assertEqual(p1["modules"], ["m1", "m2"])
 868:         events.append({"seq": 9, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T03"}})
 869:         # 空 drawings 或缺失 pinned_drawings 必须 fail-closed
 870:         self.assertEqual(alignment.pending(cone, events, {}, pinned_drawings=pdocs)["drawings"], ["DRW-0001", "DRW-0002"])
 871:         self.assertEqual(alignment.pending(cone, events, docs)["drawings"], ["DRW-0001", "DRW-0002"])
 872:         p2 = alignment.pending(cone, events, docs, pinned_drawings=pdocs)
 873:         self.assertEqual(p2["drawings"], ["DRW-0002"])
 874:         self.assertEqual(p2["tasks"], ["DRW-0002/T01"])
 875:         self.assertEqual(p2["aligned_drawings"], ["DRW-0001"])
 876:         # P2-1：DRW-0001 已对齐，只剩 DRW-0002 pending 时不应继续冻结 m1
 877:         self.assertEqual(p2["modules"], ["m2"])
 878:         self.assertEqual(alignment.dispatch_conflicts(p2, drawing_id="DRW-0003", task="DRW-0003/T01", modules=["m1"]), [])
 879:         self.assertTrue(alignment.dispatch_conflicts(p2, drawing_id="DRW-0003", task="DRW-0003/T01", modules=["m2"]))
 880:         # r1 P1-8：若仍 pending 的 DRW-0002 文档缺失，不得错误释放 m1（回退保守全锥模块）
 881:         p2_miss = alignment.pending(cone, events, {"DRW-0001": drw1_rev2}, pinned_drawings=pdocs)
 882:         self.assertEqual(p2_miss["modules"], ["m1", "m2"])
 883:         self.assertTrue(alignment.dispatch_conflicts(p2_miss, drawing_id="DRW-0003", task="DRW-0003/T01", modules=["m1"]))
 884: 
 885:     def test_ast_has_symbol_covers_defs_classes_assigns_reexports_and_nested_scopes(self) -> None:
 886:         src = (
 887:             "from .other import reexported as alias_sym\n"
 888:             "CONST = 1\n"
 889:             "TYPED: int = 2\n"
 890:             "def top_fn():\n    pass\n"
 891:             "for loop_fn in (top_fn,):\n    pass\n"
 892:             "with ctx() as with_sym:\n    pass\n"
 893:             "try:\n    pass\nexcept Exception as exc_sym:\n    pass\n"
 894:             "if (walrus_sym := 1):\n"
 895:             "    def nested_fn():\n        return 1\n"
 896:             "    class NestedBox:\n"
 897:             "        if True:\n"
 898:             "            def nested_meth(self):\n                pass\n"
 899:             "def helper():\n    def local_only():\n        return 1\n"
 900:             "class Other:\n    def other_only(self):\n        return 1\n"
 901:             "class Box:\n    def meth(self):\n        pass\n"
 902:         )
 903:         for sym in ("alias_sym", "CONST", "TYPED", "top_fn", "loop_fn", "with_sym", "exc_sym", "walrus_sym", "Box", "Box.meth", "nested_fn", "NestedBox", "NestedBox.nested_meth", "Other.other_only"):
 904:             self.assertTrue(alignment.ast_has_symbol(src, sym), sym)
 905:         # r1 P2-1：词法作用域隔离——函数内局部函数与无关类成员不得误判为模块顶层符号
 906:         for missing in ("reexported", "gone_fn", "Box.gone", "Box.Box", "local_only", "other_only"):
 907:             self.assertFalse(alignment.ast_has_symbol(src, missing), missing)
 908:         with self.assertRaises(SyntaxError):
 909:             alignment.ast_has_symbol("def broken(:", "broken")
 910: 
 911: 
 912: class AlignmentRegressionR2Test(unittest.TestCase):
 913:     """M7B T4-FIX1：逐条覆盖 astra r2 与 r1 的全部 P1/P2 回归。"""
 914: 
 915:     def test_p1_1_and_p1_2_pending_kind_and_coverage(self) -> None:
 916:         """P1-1 & P1-2 & r1 P2-6：普通 build 升版不清图；混合修订分两支（仅 build 仍冻 / 仅 align 即解冻）；锥外 align 不清锥内项。"""
 917:         with tempfile.TemporaryDirectory() as tmp:
 918:             root = Path(tmp)
 919:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
 920:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
 921:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
 922: 
 923:             # (1a) 锥内图 DRW-0001 普通 scope 升版只新增 build 任务并受理 → 不得清掉 DRW-0001
 924:             d1_build_only = _add_task_to_drawing(
 925:                 env["d1"], env["p2"], env["pin_a5"],
 926:                 task_id="T02", kind="build", req_refs=["REQ-01"], ac_refs=["AC-01"],
 927:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
 928:                 t1_ac_refs=["AC-04"],
 929:             )
 930:             _register_drawing(root, d1_build_only, reason="scope")
 931:             _accept_task(root, "DRW-0001", "T02")
 932:             ev = support.events(root)
 933:             self.assertEqual(alignment.pending(cone, ev, {})["drawings"], ["DRW-0001"])
 934:             self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": d1_build_only}, pinned_drawings={"DRW-0001": env["d1"]})["drawings"], ["DRW-0001"])
 935:             with self.assertRaises(dispatch.DispatchError) as exc_b:
 936:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
 937:             self.assertIn("E_ALIGNMENT_REQUIRED", exc_b.exception.detail)
 938: 
 939:         # (1b) r1 P2-6：从同一未受理混合修订分两独立支：支 A 仅受理 build → 仍 pending；支 B 仅受理 align（build 未受理）→ 即解冻
 940:         for branch_accept in ("build_only", "align_only"):
 941:             with self.subTest(branch=branch_accept), tempfile.TemporaryDirectory() as tmp:
 942:                 root = Path(tmp)
 943:                 cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
 944:                 env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
 945:                 _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
 946:                 d1_mixed = _add_task_to_drawing(
 947:                     env["d1"], env["p2"], env["pin_a5"],
 948:                     task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
 949:                     ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
 950:                     retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
 951:                     new_scope={"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03", "AC-04"]},
 952:                     t1_ac_refs=["AC-04"],
 953:                 )
 954:                 t3_build = copy.deepcopy(d1_mixed["tasks"][0])
 955:                 t3_build.update({"task_id": "T03", "kind": "build", "traces": {"prd": env["pin_p2"], "req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}})
 956:                 d1_mixed["tasks"].append(t3_build)
 957:                 d1_mixed = _resign(d1_mixed)
 958:                 _register_drawing(root, d1_mixed, reason="scope")
 959:                 if branch_accept == "build_only":
 960:                     _accept_task(root, "DRW-0001", "T03")
 961:                     self.assertEqual(alignment.pending(cone, support.events(root), {"DRW-0001": d1_mixed}, pinned_drawings={"DRW-0001": env["d1"]})["drawings"], ["DRW-0001"])
 962:                     with self.assertRaises(dispatch.DispatchError) as exc_m:
 963:                         dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
 964:                     self.assertIn("E_ALIGNMENT_REQUIRED", exc_m.exception.detail)
 965:                 else:
 966:                     _accept_task(root, "DRW-0001", "T02")
 967:                     self.assertEqual(alignment.pending(cone, support.events(root), {"DRW-0001": d1_mixed}, pinned_drawings={"DRW-0001": env["d1"]})["drawings"], [])
 968:                     dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
 969: 
 970:         with tempfile.TemporaryDirectory() as tmp:
 971:             root = Path(tmp)
 972:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
 973:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
 974:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
 975: 
 976:             # (2) P1-2：DRW-0001 新增只认领锥外 REQ-03/AC-03 的 align 任务，受理后 REQ-01/DRW-0001 仍必须留在 pending
 977:             d1_wrong_cov = _add_task_to_drawing(
 978:                 env["d1"], env["p2"], env["pin_a5"],
 979:                 task_id="T02", kind="align", req_refs=["REQ-03"], ac_refs=["AC-03"],
 980:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_req3",
 981:                 retires=[{"kind": "additive_only"}],
 982:                 new_scope={"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03", "AC-04"]},
 983:             )
 984:             _register_drawing(root, d1_wrong_cov, reason="scope")
 985:             _accept_task(root, "DRW-0001", "T02")
 986:             pend = alignment.pending(cone, support.events(root), {"DRW-0001": d1_wrong_cov}, pinned_drawings={"DRW-0001": env["d1"]})
 987:             self.assertEqual(pend["drawings"], ["DRW-0001"])
 988:             self.assertEqual(pend["tasks"], ["DRW-0001/T01"])
 989:             with self.assertRaises(dispatch.DispatchError) as exc_cov:
 990:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
 991:             self.assertIn("E_ALIGNMENT_REQUIRED", exc_cov.exception.detail)
 992: 
 993:     def test_p1_3_invalid_v2_on_non_mandatory_pair_freezes_all(self) -> None:
 994:         """P1-3：不强制 @2 的版本对（仅新增 REQ）上，缺 rationale 的 complete @2 记录必须全冻结 E_ALIGNMENT_REQUIRED。"""
 995:         with tempfile.TemporaryDirectory() as tmp:
 996:             root = Path(tmp)
 997:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True)
 998:             # 再注册仅新增 REQ-04 的 PRD rev3 + ARCH rev6（无修改/删除，v2_required=False）
 999:             p3 = copy.deepcopy(env["p2"])
1000:             p3["revision"] = 3
1001:             p3["requirements"].append({"req_id": "REQ-04", "statement": "纯新增四", "origin": "user", "acceptance": ["AC-04B"], "source_refs": ["codist/d#04"]})
1002:             p3["acceptance"].append({"ac_id": "AC-04B", "criterion": "纯新增验四", "verify": {"kind": "command", "cmd": "{python} -m unittest tests.test_gamma.Gamma.test_ok", "expect_exit": 0}})
1003:             h3 = _register_prd(root, p3)
1004:             a6 = copy.deepcopy(env["a5"])
1005:             a6["revision"] = 6
1006:             a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": h3}
1007:             support.append_arch(root, a6)
1008:             hp3 = {"prd_id": "PRD-0001", "prd_rev": 3, "arch_id": "ARCH-0001", "arch_rev": 6}
1009:             rec, _cone = _write_v2_record(root, env["head_pair"], hp3, env["a5"], a6, level="minor", milestones_aff=["M2"])
1010:             # 删掉 rationale，制造 E_IMPACT_SHAPE（不在 CONE_BLOCK_CODES 且 v2_blocked=False）
1011:             rec_path = root / "arch" / "impacts" / "PRD-0001.rev3__ARCH-0001.rev6.json"
1012:             broken = dict(rec)
1013:             broken["rationale"] = ""
1014:             rec_path.write_text(json.dumps(broken, ensure_ascii=False, indent=2), encoding="utf-8")
1015:             events = support.events(root)
1016:             st = arch_impact.level_state(root, events, hp3)
1017:             self.assertFalse(st["v2_required"])
1018:             self.assertFalse(st["v2_blocked"])
1019:             self.assertIn("E_IMPACT_SHAPE", _codes(st["problems"]))
1020:             for pt, kw in (
1021:                 ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"]}),
1022:                 ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"]}),
1023:             ):
1024:                 got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
1025:                 self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))
1026: 
1027:     def test_p1_4_grant_cannot_skip_pending_alignment_and_major_not_bypassed(self) -> None:
1028:         """P1-4 & r1 P1-1 & r1 P2-7：无 grant 时 minor+complete 确认放行；major+complete 不因无对齐冲突放行；grant 不可跳过 pending。"""
1029:         with tempfile.TemporaryDirectory() as tmp:
1030:             root = Path(tmp)
1031:             env = _seed_two_pair_repo(root, unclaimed_change=False)
1032:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1033:             ev = support.events(root)
1034:             # r1 P2-7：写 grant 前且 pending 非空时，指定里程碑 M1 的 milestone_confirm 在 minor+complete 下放行
1035:             self.assertEqual(alignment.pending(cone, ev, {"DRW-0001": env["d1"]})["drawings"], ["DRW-0001"])
1036:             self.assertEqual(arch_impact.check_hold(root, "milestone_confirm", events=ev, milestone="M1", milestones=["M1"], now=NOW), [])
1037:             # 写入 grant 后，未对齐的 DRW-0001/T01 仍被 E_ALIGNMENT_REQUIRED 挡住
1038:             support.write_grant(root, task="DRW-0001/T01", drawings=["DRW-0001"], milestones=["M1"])
1039:             with self.assertRaises(dispatch.DispatchError) as exc:
1040:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
1041:             self.assertIn("E_ALIGNMENT_REQUIRED", exc.exception.detail)
1042: 
1043:         # r1 P1-1：major + complete（无 grant、未收口）不得因无对齐冲突放行锥外派工、注册、milestone_confirm 或清空后的 milestone_close
1044:         with tempfile.TemporaryDirectory() as tmp:
1045:             root = Path(tmp)
1046:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
1047:             env = _seed_two_pair_repo(root, unclaimed_change=False, new_ac_cmd=cmd_g)
1048:             _rec_m, cone_m = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="major", milestones_aff=["M1"])
1049:             ev = support.events(root)
1050:             self.assertIn("E_IMPACT_HOLD", _codes(arch_impact.check_hold(root, "milestone_confirm", events=ev, milestone="M1", milestones=["M1"], now=NOW)))
1051:             self.assertIn("E_IMPACT_HOLD", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev, drawing_id="DRW-0002", task="DRW-0002/T01", modules=["beta"], now=NOW)))
1052:             self.assertIn("E_IMPACT_HOLD", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0002", modules=["beta"], block=env["d2"], now=NOW)))
1053:             # 即便 DRW-0001 对齐完成清空 pending，major 下的 milestone_close 仍不得放行（先正面断言 is_cleared=True）
1054:             cand = _add_task_to_drawing(
1055:                 env["d1"], env["p2"], env["pin_a5"],
1056:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1057:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
1058:                 retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
1059:                 t1_ac_refs=["AC-04"],
1060:             )
1061:             _register_drawing(root, cand, reason="scope")
1062:             _accept_task(root, "DRW-0001", "T02")
1063:             ev_cl = support.events(root)
1064:             pend_cl = alignment.pending(cone_m, ev_cl, {"DRW-0001": cand}, pinned_drawings={"DRW-0001": env["d1"]})
1065:             self.assertTrue(alignment.is_cleared(cone_m, pend_cl), pend_cl)
1066:             self.assertIn("E_IMPACT_HOLD", _codes(arch_impact.check_hold(root, "milestone_close", events=ev_cl, milestone="M1", now=NOW)))
1067: 
1068:     def test_p1_5_drawing_closed_cannot_bypass_non_complete_or_missing_freeze(self) -> None:
1069:         """P1-5：drawing_closed=True 不得绕过缺记录 / 校验不过 / 非 complete 的全冻结。"""
1070:         with tempfile.TemporaryDirectory() as tmp:
1071:             root = Path(tmp)
1072:             env = _seed_two_pair_repo(root, unclaimed_change=True)
1073:             events = support.events(root)
1074:             # 1) 缺记录 + drawing_closed=True
1075:             for pt, kw in (
1076:                 ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"], "drawing_closed": True}),
1077:                 ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"], "drawing_closed": True}),
1078:             ):
1079:                 got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
1080:                 self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))
1081:             # 2) degraded_unknown + drawing_closed=True
1082:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1083:             self.assertEqual(cone["status"], "degraded_unknown")
1084:             for pt, kw in (
1085:                 ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"], "drawing_closed": True}),
1086:                 ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"], "drawing_closed": True}),
1087:             ):
1088:                 got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
1089:                 self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))
1090: 
1091:     def test_p1_7_and_p2_4_closure_nested_symbol_and_dangling_symlink(self) -> None:
1092:         """P1-7 & P2-4：收口 absent_symbol 捕获 if True 嵌套定义；absent_file 对悬空符号链接报 E_ALIGN_RETIRE_REQUIRED。"""
1093:         with tempfile.TemporaryDirectory() as tmp:
1094:             root = Path(tmp)
1095:             new_cmd = "{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new"
1096:             env = _seed_two_pair_repo(root, unclaimed_change=False, new_ac_cmd=new_cmd)
1097:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor", milestones_aff=["M1"])
1098:             (root / "tests" / "test_alpha_v2.py").write_text(
1099:                 "import unittest\nfrom codist import alpha\nclass AlphaV2(unittest.TestCase):\n"
1100:                 "    def test_new(self):\n        self.assertEqual(alpha.run(), 'NEW_V2')\n",
1101:                 encoding="utf-8",
1102:             )
1103:             # P1-7：把 old_fn 藏在模块级 if True: 内，收口必须检出 E_ALIGN_RETIRE_REQUIRED
1104:             (root / "src" / "codist" / "alpha.py").write_text(
1105:                 "if True:\n    def old_fn():\n        return 'still_bound'\n\ndef run():\n    return 'NEW_V2'\n",
1106:                 encoding="utf-8",
1107:             )
1108:             retires = [
1109:                 {"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"},
1110:                 {"kind": "absent_file", "path": "src/codist/legacy_drop.py"},
1111:             ]
1112:             cand = _add_task_to_drawing(
1113:                 env["d1"], env["p2"], env["pin_a5"],
1114:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1115:                 ac_cmd=new_cmd, test_file="tests/test_alpha_v2.py", module="alpha", symbol="run_v2",
1116:                 retires=retires, t1_ac_refs=["AC-04"],
1117:             )
1118:             _register_drawing(root, cand)
1119:             _accept_task(root, "DRW-0001", "T02")
1120:             gaps_sym = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
1121:             self.assertEqual([g["code"] for g in gaps_sym], ["E_ALIGN_RETIRE_REQUIRED"])
1122:             self.assertIn("old_fn", gaps_sym[0]["detail"])
1123: 
1124:             # P2-4：删除 old_fn 后，在 src/codist/legacy_drop.py 放置指向已删除仓内目标的悬空链接
1125:             (root / "src" / "codist" / "alpha.py").write_text("def run():\n    return 'NEW_V2'\n", encoding="utf-8")
1126:             link_path = root / "src" / "codist" / "legacy_drop.py"
1127:             missing_target = root / "src" / "codist" / "deleted_target.py"
1128:             try:
1129:                 os.symlink(missing_target, link_path)
1130:                 real_symlink = True
1131:             except OSError:
1132:                 real_symlink = False
1133:             if real_symlink:
1134:                 gaps_link = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
1135:             else:
1136:                 orig_is_symlink, orig_resolve = Path.is_symlink, Path.resolve
1137:                 raw_norm = (root.resolve() / "src" / "codist" / "legacy_drop.py")
1138:                 tgt_norm = (root.resolve() / "src" / "codist" / "deleted_target.py")
1139:                 with (
1140:                     mock.patch.object(Path, "is_symlink", lambda self: True if self == raw_norm else orig_is_symlink(self)),
1141:                     mock.patch.object(Path, "resolve", lambda self, *a, **k: tgt_norm if self == raw_norm else orig_resolve(self, *a, **k)),
1142:                 ):
1143:                     gaps_link = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
1144:             self.assertEqual([g["code"] for g in gaps_link], ["E_ALIGN_RETIRE_REQUIRED"])
1145:             self.assertIn("legacy_drop.py", gaps_link[0]["detail"])
1146: 
1147:     def test_p2_2_existing_drawing_keeps_historical_claim_and_adds_outside_req(self) -> None:
1148:         """P2-2：记录后新建 DRW-0003 认领 REQ-01，其 rev2 原样保留 REQ-01 仅新增锥外 REQ-03 必须放行；修改旧任务仍拒。"""
1149:         with tempfile.TemporaryDirectory() as tmp:
1150:             root = Path(tmp)
1151:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
1152:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
1153:             _seed_plan(root, {"REQ-01": "M1", "REQ-02": "M2", "REQ-03": "M1"}, [{"id": "M1", "after": []}, {"id": "M2", "after": []}])
1154:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1155:             d3 = _compliant_v7_drawing(
1156:                 env["p2"], "DRW-0003", 1, "M1", env["pin_a5"],
1157:                 module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"],
1158:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py",
1159:             )
1160:             _register_drawing(root, d3)
1161:             # rev2 原样保留 T01(REQ-01/AC-01)，仅新增锥外 T02(REQ-03/AC-03) → scope amend 必须放行
1162:             d3_v2_ok = _add_task_to_drawing(
1163:                 d3, env["p2"], env["pin_a5"],
1164:                 task_id="T02", kind="build", req_refs=["REQ-03"], ac_refs=["AC-03"],
1165:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="gamma", symbol="run_req3",
1166:                 new_scope={"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03"]},
1167:             )
1168:             support.write_placeholder(root, kind="drawing", artifact_id="DRW-0003", revision=2, digest=drawing_hash(d3_v2_ok))
1169:             f_ok = drawing.amend_file(_write_candidate(root, d3_v2_ok), reason="scope", of=1, root=root, today=FIXED_DAY)
1170:             self.assertEqual([i for i in f_ok if i["severity"] == "block"], [], f_ok)
1171: 
1172:             # 反例：若 rev2 改动了涉及 REQ-01 的历史任务 T01，仍必须报 E_ALIGNMENT_REQUIRED
1173:             d3_v2_mod = copy.deepcopy(d3_v2_ok)
1174:             d3_v2_mod["tasks"][0]["title"] = "改写旧 REQ-01 任务"
1175:             d3_v2_mod = _resign(d3_v2_mod)
1176:             h_mod = arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0003", modules=["gamma"], block=d3_v2_mod, now=NOW)
1177:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(h_mod))
1178: 
1179:     def test_p2_3_unhashable_retires_kind_returns_error_not_typeerror(self) -> None:
1180:         """P2-3：retires=[{"kind": []}] 等不可哈希 kind 必须返回 E_ALIGN_RETIRE_REQUIRED，不得抛 TypeError。"""
1181:         for bad_kind in ([], {}, None, 123):
1182:             with self.subTest(kind=bad_kind):
1183:                 task = {"task_id": "T02", "kind": "align", "declarations": {"retires": [{"kind": bad_kind}]}}
1184:                 self.assertEqual(_codes(alignment.validate_retires(task)), ["E_ALIGN_RETIRE_REQUIRED"])
1185: 
1186:     def test_r1_p1_2_deleted_req_requires_targeted_retirement_not_unrelated_align(self) -> None:
1187:         """r1 P1-2：最新图删掉旧认领 REQ-01 并只挂锥外 align 不得清图；只有命中旧模块退役路径的 align 才清图。"""
1188:         cone = {
1189:             "ledger_seq": 5, "status": "complete",
1190:             "inputs": [{"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64}],
1191:             "first_order": {"reqs": ["REQ-01"], "acs": ["AC-01"], "components": ["c"], "drawings": ["DRW-0001"], "tasks": ["DRW-0001/T01"], "modules": ["alpha"]},
1192:             "second_order": {"drawings": [], "tasks": [], "modules": [], "adrs": []},
1193:         }
1194:         pdoc = {
1195:             "drawing_id": "DRW-0001", "revision": 1,
1196:             "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
1197:             "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}]},
1198:             "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}],
1199:         }
1200:         events = [
1201:             {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01"]}},
1202:             {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T02"]}},
1203:             {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
1204:         ]
1205:         # 1) 丢掉旧 REQ-01，只加锥外 REQ-03 + additive_only 的 align → 不得清图
1206:         fake_doc = {
1207:             "drawing_id": "DRW-0001", "revision": 2,
1208:             "scope": {"req_refs": ["REQ-03"], "ac_refs": ["AC-03"]},
1209:             "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}]},
1210:             "tasks": [{"task_id": "T02", "kind": "align", "traces": {"req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}, "declarations": {"retires": [{"kind": "additive_only"}]}}],
1211:         }
1212:         self.assertEqual(alignment.pending(cone, events, {"DRW-0001": fake_doc}, pinned_drawings={"DRW-0001": pdoc})["drawings"], ["DRW-0001"])
1213:         # 2) 无 pdoc 且最新版丢失全部一阶引用 → fail-closed 不得清图
1214:         self.assertEqual(alignment.pending(cone, events, {"DRW-0001": fake_doc})["drawings"], ["DRW-0001"])
1215:         # 3) 真实针对旧模块 src/codist/alpha.py 声明退役并受理 → 清图
1216:         retire_doc = copy.deepcopy(fake_doc)
1217:         retire_doc["tasks"][0]["declarations"]["retires"] = [{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}]
1218:         self.assertEqual(alignment.pending(cone, events, {"DRW-0001": retire_doc}, pinned_drawings={"DRW-0001": pdoc})["drawings"], [])
1219: 
1220:     def test_r1_p1_3_p1_4_p1_7_p1_9_gate_and_doc_hardening(self) -> None:
1221:         """r1 P1-3/4/7/9：派工不信调用方 task_kind/跨图前缀；--reason align 禁复用旧 align 与夹带 build；无 json_hash 禁信篡改 JSON；缺前版文档拒既有图。"""
1222:         with tempfile.TemporaryDirectory() as tmp:
1223:             root = Path(tmp)
1224:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
1225:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
1226:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1227:             ev = support.events(root)
1228:             # P1-3: 显式传 task_kind="align" 给普通 build 任务或跨图前缀不匹配均不得放行
1229:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev, drawing_id="DRW-0001", task="DRW-0001/T01", task_kind="align", modules=["alpha"], now=NOW)))
1230:             cand_d1 = _add_task_to_drawing(
1231:                 env["d1"], env["p2"], env["pin_a5"],
1232:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1233:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
1234:                 retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
1235:                 t1_ac_refs=["AC-04"],
1236:             )
1237:             _register_drawing(root, cand_d1, reason="scope")
1238:             ev2 = support.events(root)
1239:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev2, drawing_id="DRW-0001", task="DRW-0002/T02", task_kind="align", modules=["alpha"], now=NOW)))
1240:             # P1-4: 携带旧 T02(align) 原样不动、仅新增普通 build T03 的 rev3 走 --reason align 必拒
1241:             rev3_carry = copy.deepcopy(cand_d1)
1242:             rev3_carry["revision"] = 3
1243:             t3_b = copy.deepcopy(rev3_carry["tasks"][0])
1244:             t3_b.update({"task_id": "T03", "kind": "build", "traces": {"prd": env["pin_p2"], "req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}})
1245:             rev3_carry["tasks"].append(t3_b)
1246:             rev3_carry = _resign(rev3_carry)
1247:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev2, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=rev3_carry, now=NOW)))
1248:             # P1-7: 事件无 json_hash 时，篡改 .rev2.json 保留自报 drawing_hash 不得被 _registered_drawing_doc 信任
1249:             tampered_path = root / "drawings" / "DRW-0001.rev2.json"
1250:             tampered = json.loads(tampered_path.read_text(encoding="utf-8"))
1251:             tampered["tasks"][0]["kind"] = "align"
1252:             tampered_path.write_text(json.dumps(tampered, ensure_ascii=False), encoding="utf-8")
1253:             (root / "drawings" / "DRW-0001.md").unlink()
1254:             (root / "drawings" / "archive" / "DRW-0001.rev2.md").unlink()
1255:             ev_no_jhash = copy.deepcopy(ev2)
1256:             for item in ev_no_jhash:
1257:                 if item.get("type") == "drawing.validated" and item["payload"].get("drawing_id") == "DRW-0001" and item["payload"].get("revision") == 2:
1258:                     item["payload"].pop("json_hash", None)
1259:             self.assertIsNone(arch_impact._registered_drawing_doc(root, ev_no_jhash, "DRW-0001"))
1260:             # P1-9: 既有图前版注册文档不可读时，删掉锥内认领的候选 rev2 必报 E_ALIGNMENT_REQUIRED
1261:             d3 = _compliant_v7_drawing(env["p2"], "DRW-0003", 1, "M1", env["pin_a5"], module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"], ac_cmd=cmd_g, test_file="tests/test_gamma.py")
1262:             _register_drawing(root, d3)
1263:             for p in (root / "drawings" / "DRW-0003.rev1.json", root / "drawings" / "DRW-0003.md", root / "drawings" / "archive" / "DRW-0003.rev1.md"):
1264:                 p.unlink(missing_ok=True)
1265:             d3_drop = _compliant_v7_drawing(env["p2"], "DRW-0003", 2, "M2", env["pin_a5"], module="gamma", req_refs=["REQ-03"], ac_refs=["AC-03"], ac_cmd=cmd_g, test_file="tests/test_gamma.py")
1266:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0003", modules=["gamma"], block=d3_drop, now=NOW)))
1267: 
1268:     def test_r1_p1_6_p2_2_p2_3_p2_4_additive_malformed_nul_and_shared_baseline(self) -> None:
1269:         """r1 P1-6/P2-2/P2-3/P2-4：additive_only 禁挂既有 AC/改 source_refs；畸形锥不抛异常；NUL 路径拒且收口不崩；注册与收口共用跳版基线。"""
1270:         # P1-6: 既有 REQ.acceptance 尾增已存在 AC 或改 source_refs 均非纯增量；尾增全新 AC 为纯增量
1271:         p1 = _prd_doc(
1272:             1,
1273:             [{"req_id": "REQ-01", "statement": "s1", "origin": "user", "acceptance": ["AC-01"], "source_refs": ["codist/d#01"]}],
1274:             [
1275:                 {"ac_id": "AC-01", "criterion": "c1", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
1276:                 {"ac_id": "AC-02", "criterion": "c2", "verify": {"kind": "command", "cmd": "y", "expect_exit": 0}},
1277:             ],
1278:         )
1279:         p_link_old_ac = copy.deepcopy(p1)
1280:         p_link_old_ac["revision"] = 2
1281:         p_link_old_ac["requirements"][0]["acceptance"].append("AC-02")
1282:         self.assertFalse(alignment.is_additive_only(p1, p_link_old_ac, ["REQ-01"], ["AC-01"])[0])
1283:         p_src_add = copy.deepcopy(p1)
1284:         p_src_add["revision"] = 2
1285:         p_src_add["requirements"][0]["source_refs"].append("codist/d#02")
1286:         self.assertFalse(alignment.is_additive_only(p1, p_src_add, ["REQ-01"], ["AC-01"])[0])
1287:         p_new_ac = copy.deepcopy(p1)
1288:         p_new_ac["revision"] = 2
1289:         p_new_ac["acceptance"].append({"ac_id": "AC-03", "criterion": "c3", "verify": {"kind": "command", "cmd": "z", "expect_exit": 0}})
1290:         p_new_ac["requirements"][0]["acceptance"].append("AC-03")
1291:         self.assertTrue(alignment.is_additive_only(p1, p_new_ac, ["REQ-01"], ["AC-01"])[0])
1292: 
1293:         # P2-3: NUL 路径注册拒绝且收口转为 gap（不抛 ValueError）
1294:         nul_task = {"task_id": "T02", "kind": "align", "declarations": {"retires": [{"kind": "absent_file", "path": "src/codist/a\x00.py"}]}}
1295:         self.assertEqual(_codes(alignment.validate_retires(nul_task)), ["E_ALIGN_RETIRE_REQUIRED"])
1296:         with tempfile.TemporaryDirectory() as tmp:
1297:             gap = closure._retire_predicate_gap(Path(tmp).resolve(), "DRW-0001/T02", {}, {"kind": "absent_file", "path": "src/codist/a\x00.py"}, p1, {}, {}, ())
1298:             self.assertIsNotNone(gap)
1299:             self.assertEqual(gap["code"], "E_ALIGN_RETIRE_REQUIRED")
1300: 
1301:         # P2-2: cone.first_order 为 JSON 数组时，check_hold 不抛 AttributeError 而返回约定拒绝码
1302:         with tempfile.TemporaryDirectory() as tmp:
1303:             root = Path(tmp)
1304:             env = _seed_two_pair_repo(root, unclaimed_change=False)
1305:             rec, _ = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1306:             bad_rec = copy.deepcopy(rec)
1307:             bad_rec["cone"]["first_order"] = ["not-a-dict"]
1308:             (root / "arch" / "impacts" / "PRD-0001.rev2__ARCH-0001.rev5.json").write_text(json.dumps(bad_rec, ensure_ascii=False), encoding="utf-8")
1309:             got = arch_impact.check_hold(root, "dispatch_request", events=support.events(root), drawing_id="DRW-0002", task="DRW-0002/T01", modules=["beta"], now=NOW)
1310:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got))
1311: 
1312:         # P2-4: 图从 PRD rev1 跳钉 rev3（rev2 曾改条款、rev3 恢复到 rev1）：注册与收口共用 rev1→rev3 基线，均放行 additive_only
1313:         with tempfile.TemporaryDirectory() as tmp:
1314:             root = Path(tmp)
1315:             env = _seed_two_pair_repo(root, unclaimed_change=False)
1316:             p3 = copy.deepcopy(env["p1"])
1317:             p3["revision"] = 3
1318:             h3 = _register_prd(root, p3)
1319:             a6 = copy.deepcopy(env["a5"])
1320:             a6["revision"] = 6
1321:             a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": h3}
1322:             inst_a6 = support.append_arch(root, a6)
1323:             pin_a6 = {"arch_id": "ARCH-0001", "revision": 6, "hash": inst_a6["digest"]}
1324:             cand_jump = _add_task_to_drawing(
1325:                 env["d1"], p3, pin_a6,
1326:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1327:                 ac_cmd="{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok", test_file="tests/test_alpha_v1.py",
1328:                 module="alpha", symbol="run_v3", retires=[{"kind": "additive_only"}], t1_ac_refs=["AC-04"],
1329:             )
1330:             ev3 = support.events(root)
1331:             f_reg: list[dict[str, str]] = []
1332:             drawing_prd.check_align_tasks(cand_jump, p3, ev3, root / "prd", f_reg)
1333:             self.assertEqual(f_reg, [])
1334:             gaps_cl = closure.check_align_retires(root, "M1", p3, [cand_jump], {}, events=ev3, today=FIXED_DAY)
1335:             self.assertEqual(gaps_cl, [])
1336: 
1337:     def test_r2_a1_a2_a7_b1_pending_fail_closed_retire_scope_modules_and_precone_align(self) -> None:
1338:         """r2 A1/A2/A7/B1：缺 pdoc 不掩盖删项；删除项退役必须命中 pdoc 原模块；共享 pinned 模块不误释放；既有未受理 align 修改后可清图。"""
1339:         cone = {
1340:             "ledger_seq": 5, "status": "complete",
1341:             "inputs": [
1342:                 {"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64},
1343:                 {"kind": "drawing", "id": "DRW-0002", "rev": 1, "hash": "b" * 64},
1344:             ],
1345:             "first_order": {"reqs": ["REQ-01", "REQ-02"], "acs": ["AC-01", "AC-02"], "components": ["c"], "drawings": ["DRW-0001", "DRW-0002"], "tasks": ["DRW-0001/T01", "DRW-0002/T01"], "modules": ["alpha", "beta"]},
1346:             "second_order": {"drawings": [], "tasks": [], "modules": [], "adrs": []},
1347:         }
1348:         pdoc1 = {
1349:             "drawing_id": "DRW-0001", "revision": 1,
1350:             "scope": {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]},
1351:             "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}, {"id": "beta", "path_prefix": "src/codist/beta.py"}]},
1352:             "tasks": [
1353:                 {"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "declarations": {"authority_of": ["alpha#run"]}},
1354:                 {"task_id": "T02", "kind": "align", "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]}, "declarations": {"authority_of": ["beta#run"], "retires": [{"kind": "absent_symbol", "path": "src/codist/beta.py", "symbol": "old_b"}]}},
1355:             ],
1356:         }
1357:         pdoc2 = {
1358:             "drawing_id": "DRW-0002", "revision": 1,
1359:             "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
1360:             "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}]},
1361:             "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}],
1362:         }
1363:         # A1: doc1 只留 REQ-01（删掉 REQ-02）且 align 只覆 REQ-01；缺 pinned_drawings 时必须 fail-closed 留在 pending
1364:         doc1_drop_r2 = {
1365:             "drawing_id": "DRW-0001", "revision": 2,
1366:             "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
1367:             "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/alpha.py"}, {"id": "gamma", "path_prefix": "src/codist/gamma.py"}]},
1368:             "tasks": [{"task_id": "T03", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "declarations": {"retires": [{"kind": "absent_file", "path": "src/codist/gamma.py"}]}}],
1369:         }
1370:         ev_a = [
1371:             {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01", "T02"]}},
1372:             {"seq": 2, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0002", "revision": 1, "task_ids": ["T01"]}},
1373:             {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T03"]}},
1374:             {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T03"}},
1375:         ]
1376:         # A1 & B3: 两参 pending(cone, events) 兼容设计契约且 fail-closed；doc1 只留 REQ-01（删掉 REQ-02）且 align 只覆 REQ-01，缺 pinned_drawings 时同样 fail-closed
1377:         self.assertEqual(alignment.pending(cone, ev_a)["drawings"], ["DRW-0001", "DRW-0002"])
1378:         self.assertIn("DRW-0001", alignment.pending(cone, ev_a, {"DRW-0001": doc1_drop_r2, "DRW-0002": pdoc2})["drawings"])
1379:         # A2: 即使有 pdoc1，用新版无关模块 gamma.py 退役也不能抵消 pdoc1 里属于 beta.py 的已删 REQ-02/AC-02
1380:         self.assertIn("DRW-0001", alignment.pending(cone, ev_a, {"DRW-0001": doc1_drop_r2, "DRW-0002": pdoc2}, pinned_drawings={"DRW-0001": pdoc1, "DRW-0002": pdoc2})["drawings"])
1381:         # A2 正例 + A7: 真正退役 beta.py 后 DRW-0001 清图；此时 DRW-0002 仍 pending 且最新文档已改为 gamma（离弃 alpha），但 pdoc2 仍钉 alpha，故 alpha 不得被释放！
1382:         doc1_retire_beta = copy.deepcopy(doc1_drop_r2)
1383:         doc1_retire_beta["tasks"][0]["declarations"]["retires"] = [{"kind": "absent_symbol", "path": "src/codist/beta.py", "symbol": "old_b"}]
1384:         doc2_latest_moved = copy.deepcopy(pdoc2)
1385:         doc2_latest_moved["revision"] = 2
1386:         doc2_latest_moved["architecture"]["modules"] = [{"id": "gamma", "path_prefix": "src/codist/gamma.py"}]
1387:         p_a7 = alignment.pending(cone, ev_a, {"DRW-0001": doc1_retire_beta, "DRW-0002": doc2_latest_moved}, pinned_drawings={"DRW-0001": pdoc1, "DRW-0002": pdoc2})
1388:         self.assertEqual(p_a7["drawings"], ["DRW-0002"])
1389:         self.assertIn("alpha", p_a7["modules"])
1390: 
1391:         # B1: 锥前未受理的既有 align 任务 T02，在锥后 rev2 实质修改覆盖 REQ-01+REQ-02 并于 rev2 之后受理 → 可清图
1392:         doc1_mod_t2 = copy.deepcopy(pdoc1)
1393:         doc1_mod_t2["revision"] = 2
1394:         doc1_mod_t2["tasks"][1]["traces"] = {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]}
1395:         ev_b1 = [
1396:             {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01", "T02"]}},
1397:             {"seq": 2, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0002", "revision": 1, "task_ids": ["T01"]}},
1398:             {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T01", "T02"]}},
1399:             {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
1400:         ]
1401:         p_b1 = alignment.pending(cone, ev_b1, {"DRW-0001": doc1_mod_t2, "DRW-0002": pdoc2}, pinned_drawings={"DRW-0001": pdoc1, "DRW-0002": pdoc2})
1402:         self.assertEqual(p_b1["drawings"], ["DRW-0002"])
1403: 
1404:     def test_r2_a3_a4_a5_a6_a8_a9_b2_hardening(self) -> None:
1405:         """r2 A3/A4/A5/A6/A8/A9/B2：cosmetic+夹带改旧任务拒；rev1 冒充 align 拒；函数头海象检出；篡改前版 PRD 拒；block=None 拒；cases self_skipped 拒；符号链接环转 gap。"""
1406:         # A5: 函数默认值 / 装饰器 / 类基类里的海象赋值绑定在当前作用域，必须被 ast_has_symbol 检出；函数体内局部仍隔离
1407:         src_hdr = (
1408:             "def f(x=(hdr_default := 1)):\n    inner_only = 2\n    return x\n"
1409:             "lam = lambda y=(hdr_lambda := 2): y\n"
1410:             "@(hdr_deco := (lambda fn: fn))\ndef g():\n    pass\n"
1411:             "class C((hdr_base := object)):\n    pass\n"
1412:         )
1413:         for sym in ("hdr_default", "hdr_lambda", "hdr_deco", "hdr_base"):
1414:             self.assertTrue(alignment.ast_has_symbol(src_hdr, sym), sym)
1415:         self.assertFalse(alignment.ast_has_symbol(src_hdr, "inner_only"))
1416: 
1417:         # A9: closure._ac_passed 对 cases 顶层或单 case 的 self_skipped 均判 False
1418:         ac_cases = {"ac_id": "AC-01", "verify": {"kind": "cases", "cases": [{"id": "c1", "expect_exit": 0}]}}
1419:         self.assertFalse(closure._ac_passed(ac_cases, {"self_skipped": True, "cases": {"c1": {"actual_exit": 0}}}, root=Path("."), milestone="M1", today=FIXED_DAY))
1420:         self.assertFalse(closure._ac_passed(ac_cases, {"cases": {"c1": {"actual_exit": 0, "self_skipped": True}}}, root=Path("."), milestone="M1", today=FIXED_DAY))
1421:         self.assertTrue(closure._ac_passed(ac_cases, {"cases": {"c1": {"actual_exit": 0}}}, root=Path("."), milestone="M1", today=FIXED_DAY))
1422: 
1423:         # B2: 符号链接环（Path.resolve 抛 RuntimeError）转为 E_ALIGN_RETIRE_REQUIRED gap，不崩
1424:         with tempfile.TemporaryDirectory() as tmp:
1425:             base = Path(tmp).resolve()
1426:             raw_loop = base / "src" / "codist" / "loop.py"
1427:             raw_loop.parent.mkdir(parents=True, exist_ok=True)
1428:             orig_resolve = Path.resolve
1429:             with mock.patch.object(Path, "resolve", lambda self, *a, **k: (_ for _ in ()).throw(RuntimeError("Symlink loop")) if self == raw_loop else orig_resolve(self, *a, **k)):
1430:                 gap = closure._retire_predicate_gap(base, "DRW-0001/T02", {}, {"kind": "absent_symbol", "path": "src/codist/loop.py", "symbol": "x"}, {}, {}, {}, ())
1431:             self.assertIsNotNone(gap)
1432:             self.assertEqual(gap["code"], "E_ALIGN_RETIRE_REQUIRED")
1433: 
1434:         with tempfile.TemporaryDirectory() as tmp:
1435:             root = Path(tmp)
1436:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
1437:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
1438:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1439:             cand_d1 = _add_task_to_drawing(
1440:                 env["d1"], env["p2"], env["pin_a5"],
1441:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1442:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
1443:                 retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
1444:                 t1_ac_refs=["AC-04"],
1445:             )
1446:             _register_drawing(root, cand_d1, reason="scope")
1447:             ev = support.events(root)
1448:             # A3: 仅改旧 align 任务 title 且夹带修改旧 build 任务 steps → 走 --reason align 必拒
1449:             sneaky = copy.deepcopy(cand_d1)
1450:             sneaky["revision"] = 3
1451:             sneaky["tasks"][1]["title"] = "只改标题"
1452:             sneaky["tasks"][0]["steps"][0]["do"] = "夹带修改常规 build 步骤"
1453:             sneaky = _resign(sneaky)
1454:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=sneaky, now=NOW)))
1455:             # A4: 新 rev1 图带 align 任务与指向待对齐图的 depends_on，传 reason="align" 不得绕过
1456:             d_new_rev1 = _compliant_v7_drawing(env["p2"], "DRW-0009", 1, "M1", env["pin_a5"], module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"], ac_cmd=cmd_g, test_file="tests/test_gamma.py")
1457:             d_new_rev1["tasks"][0]["kind"] = "align"
1458:             d_new_rev1["tasks"][0]["depends_on"] = ["DRW-0001/T01"]
1459:             d_new_rev1 = _resign(d_new_rev1)
1460:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0009", modules=["gamma"], reason="align", block=d_new_rev1, now=NOW)))
1461:             # A8: 既有图 DRW-0002 在 pending reqs 非空时传 block=None → 必须报 E_ALIGNMENT_REQUIRED
1462:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0002", modules=["beta"], block=None, now=NOW)))
1463:             # A6: 无注册事件时不得退回未校验的 curr_rev-1；篡改磁盘上 PRD-0001.rev1.json 的 machine → previous_prd_block 验哈希不过返回 None，注册与收口均拒 additive_only
1464:             self.assertIsNone(drawing_prd.previous_prd_block(cand_d1, env["p2"], (), root / "prd"))
1465:             prd1_path = root / "prd" / "PRD-0001.rev1.json"
1466:             tampered_p1 = json.loads(prd1_path.read_text(encoding="utf-8"))
1467:             tampered_p1["machine"]["requirements"] = copy.deepcopy(env["p2"]["requirements"])
1468:             tampered_p1["machine"]["acceptance"] = copy.deepcopy(env["p2"]["acceptance"])
1469:             prd1_path.write_text(json.dumps(tampered_p1, ensure_ascii=False), encoding="utf-8")
1470:             self.assertIsNone(drawing_prd.previous_prd_block(cand_d1, env["p2"], ev, root / "prd"))
1471:             cand_fake_add = copy.deepcopy(cand_d1)
1472:             cand_fake_add["tasks"][1]["declarations"]["retires"] = [{"kind": "additive_only"}]
1473:             f_add: list[dict[str, str]] = []
1474:             drawing_prd.check_align_tasks(cand_fake_add, env["p2"], ev, root / "prd", f_add)
1475:             self.assertIn("E_ALIGN_RETIRE_REQUIRED", _codes(f_add))
1476:             gaps_tamp = closure.check_align_retires(root, "M1", env["p2"], [cand_fake_add], {}, events=ev, today=FIXED_DAY)
1477:             self.assertIn("E_ALIGN_RETIRE_REQUIRED", {g["code"] for g in gaps_tamp})
1478: 
1479: 
1480: if __name__ == "__main__":  # pragma: no cover
1481:     unittest.main()
```

## 相对 `HEAD=e672b80` 的完整 Unified Diff（已跟踪 T4 文件）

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
 
 
 
diff --git a/src/codist/arch_impact.py b/src/codist/arch_impact.py
index 923876c..9234875 100644
--- a/src/codist/arch_impact.py
+++ b/src/codist/arch_impact.py
@@ -10,16 +10,19 @@ from __future__ import annotations
 
 import json
 import os
+from contextvars import ContextVar
 from datetime import date, datetime
 from pathlib import Path
-from typing import Any, Iterable, Mapping
+from typing import Any, Callable, Iterable, Mapping
 
 from . import arch_snapshot, impact_cone
 from .arch_schema import content_digest, parse as parse_arch
-from .canonical import content_hash
+from .canonical import content_hash, sha256_hex
 from .drawing_parse import parse_document as parse_drawing
+from .drawing_schema import drawing_hash
 from .impact_points import (
     POINTS as POINTS,
+    alignment_gate as _alignment_gate,
     channel_available as _channel_available,
     cone_block_findings as _cone_block_findings,
     gate_of as _gate_of,
@@ -28,6 +31,16 @@ from .impact_points import (
     point_hold as _point_hold,
 )
 
+_DRAWING_CTX: ContextVar[tuple[str | None, Mapping[str, Any] | None]] = ContextVar("_DRAWING_CTX", default=(None, None))
+
+
+def run_with_reason(reason: str | None, block: Mapping[str, Any] | None, fn: Callable[[], Any]) -> Any:
+    token = _DRAWING_CTX.set((reason, block))
+    try:
+        return fn()
+    finally:
+        _DRAWING_CTX.reset(token)
+
 SCHEMA = "codist/impact@1"
 SCHEMA_V2 = impact_cone.SCHEMA_V2
 READABLE_SCHEMAS = frozenset({SCHEMA, SCHEMA_V2})
@@ -1237,131 +1250,109 @@ def evaluate_state(
     }
 
 
+def _registered_drawing_doc(root: str | Path, events: Iterable[Mapping[str, Any]], drawing_id: str, *, max_rev: int | None = None) -> Mapping[str, Any] | None:
+    latest = max(((int(p["revision"]), p.get("drawing_hash"), p.get("json_hash")) for ev in events if isinstance(ev, Mapping) and ev.get("type") == "drawing.validated" and isinstance(p := ev.get("payload"), Mapping) and p.get("drawing_id") == drawing_id and _is_int(p.get("revision")) and (max_rev is None or int(p["revision"]) <= max_rev)), default=None)
+    if latest is None:
+        return None
+    rev, dhash, jhash = latest
+    if isinstance(jhash, str) and jhash:
+        try:
+            raw = (Path(root) / "drawings" / f"{drawing_id}.rev{rev}.json").read_bytes()
+            data = json.loads(raw.decode("utf-8"))
+            if isinstance(data, Mapping) and sha256_hex(raw) == jhash and (not dhash or data.get("drawing_hash") == dhash):
+                return data
+        except (OSError, ValueError, UnicodeError):
+            pass
+    if isinstance(dhash, str) and dhash:
+        for md_path in (Path(root) / "drawings" / f"{drawing_id}.md", Path(root) / "drawings" / "archive" / f"{drawing_id}.rev{rev}.md"):
+            try:
+                blk, fnd = parse_drawing(md_path.read_text(encoding="utf-8"))
+                if isinstance(blk, Mapping) and not fnd and blk.get("revision") == rev and drawing_hash(dict(blk)) == dhash:
+                    return blk
+            except (OSError, UnicodeError):
+                pass
+    return None
+
+
+def _registered_task_kind(root: str | Path, events: Iterable[Mapping[str, Any]], drawing_id: str | None, task: str | None) -> str | None:
+    if not drawing_id or not task or "/" not in task:
+        return None
+    t_did, tid = task.split("/", 1)
+    if t_did != drawing_id or (doc := _registered_drawing_doc(root, events, drawing_id)) is None:
+        return None
+    return next((t.get("kind") for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") == tid and isinstance(t.get("kind"), str)), None)
+
+
+def _cone_drawing_docs(root: str | Path, events: Iterable[Mapping[str, Any]], state: Mapping[str, Any]) -> tuple[dict[str, Mapping[str, Any]], dict[str, Mapping[str, Any]]]:
+    rec = state.get("record") if isinstance(state.get("record"), Mapping) else {}
+    cone = rec.get("cone") if rec.get("schema") == SCHEMA_V2 and isinstance(rec.get("cone"), Mapping) else {}
+    if state.get("missing") or state.get("problems") or state.get("v2_blocked") or cone.get("status") != "complete":
+        return {}, {}
+    dids = {d for sec in ("first_order", "second_order") if isinstance(sv := cone.get(sec), Mapping) and isinstance(ds := sv.get("drawings"), list) for d in ds if isinstance(d, str)}
+    pin_revs = {e["id"]: max(0, int(e["rev"])) for e in (cone.get("inputs") or ()) if isinstance(e, Mapping) and e.get("kind") == "drawing" and isinstance(e.get("id"), str) and _is_int(e.get("rev"))}
+    latest_docs = {did: doc for did in sorted(dids) if (doc := _registered_drawing_doc(root, events, did)) is not None}
+    pinned_docs = {did: pdoc for did in sorted(dids) if (pr := pin_revs.get(did)) and (pdoc := _registered_drawing_doc(root, events, did, max_rev=pr)) is not None and pdoc.get("revision") == pr}
+    return latest_docs, pinned_docs
+
+
 def point_verdict(
-    root: str | Path,
-    point: str,
-    *,
-    events: Iterable[Mapping[str, Any]] | None = None,
-    prd_id: str = _DEFAULT_PRD,
-    prd_rev: int | None = None,
-    arch_id: str = _DEFAULT_ARCH,
-    arch_rev: int | None = None,
-    modules: Iterable[str] | None = (),
-    drawing_id: str | None = None,
-    drawing_closed: bool = False,
-    milestone: str | None = None,
-    milestones: Iterable[str] | None = None,
-    task: str | None = None,
-    now: str | None = None,
+    root: str | Path, point: str, *, events: Iterable[Mapping[str, Any]] | None = None,
+    prd_id: str = _DEFAULT_PRD, prd_rev: int | None = None, arch_id: str = _DEFAULT_ARCH,
+    arch_rev: int | None = None, modules: Iterable[str] | None = (), drawing_id: str | None = None,
+    drawing_closed: bool = False, milestone: str | None = None, milestones: Iterable[str] | None = None,
+    task: str | None = None, now: str | None = None, reason: str | None = None,
+    task_kind: str | None = None, block: Mapping[str, Any] | None = None,
 ) -> dict[str, Any]:
-    """一个阻塞点的**唯一**判定：``hold``（findings）+ ``gate``（被什么放行）。
-
-    ``check_hold`` 只是它的 ``["hold"]``；里程碑确认需要把「授权命中」这件事实
-    留痕（``gate.kind == "grant"``），所以判定与展示从同一个函数派生，不各写一套。
-    """
+    """一个阻塞点的**唯一**判定：``hold``（findings）+ ``gate``（被什么放行）。"""
     if point not in POINTS:
         raise ValueError(f"未知阻塞点：{point}（闭集 {list(POINTS)}）")
     if events is None:
         from .ledger_store import Ledger as _Ledger
-        # 只验 seq 的读取面会让篡改过的 arch.registered 抹掉生效点：这里用验证过的读取面。
         events = list(_Ledger(root).verified_events())
+    else:
+        events = list(events)
     wanted = _milestone_context(milestone, milestones)
     if adoption_seq(events) is None:
-        return {"hold": [], "gate": {"kind": "bootstrap"}, "grant": None,
-                "level": None, "milestones": wanted}
-    decision = evaluate_state(
-        root, events, prd_id=prd_id, prd_rev=prd_rev,
-        arch_id=arch_id, arch_rev=arch_rev, now=now,
-    )
+        return {"hold": [], "gate": {"kind": "bootstrap"}, "grant": None, "level": None, "milestones": wanted}
+    decision = evaluate_state(root, events, prd_id=prd_id, prd_rev=prd_rev, arch_id=arch_id, arch_rev=arch_rev, now=now)
     if decision is None:
-        return {
-            "hold": [finding("E_IMPACT_HOLD", "/",
-                             "拿不到当前 (prd, arch) 对：影响面无法判定，按阻塞处理")],
-            "gate": None, "grant": None, "level": None, "milestones": wanted,
-        }
-    cone_blocks = _cone_block_findings(decision["state"], point)
-    if cone_blocks:
-        return {"hold": cone_blocks, "gate": None, "grant": None,
-                "level": decision["state"]["level"], "milestones": wanted}
-    if decision["state"].get("v2_blocked"):
-        first = (decision["state"].get("problems") or decision["state"].get("findings") or [{}])[0]
-        detail = first.get("message") or f"缺少合规 {SCHEMA_V2} 记录"
-        return {
-            "hold": [finding(
-                "E_IMPACT_HOLD", f"/{point}",
-                f"{pair_key(decision['pair'])} 存在修改/删除的 REQ/AC，必须先落合规 {SCHEMA_V2} 记录"
-                f"（通道与 grant 均不可放行）：{detail}",
-            )],
-            "gate": None, "grant": None,
-            "level": decision["state"]["level"], "milestones": wanted,
-        }
-    why = _point_hold(
-        decision, point, modules=modules, drawing_id=drawing_id,
-        drawing_closed=drawing_closed, milestone=milestone, milestones=wanted,
-        task=task, grant_lookup=grant_allows,
-    )
+        return {"hold": [finding("E_IMPACT_HOLD", "/", "拿不到当前 (prd, arch) 对：影响面无法判定，按阻塞处理")], "gate": None, "grant": None, "level": None, "milestones": wanted}
+    if point == "drawing_register" and reason is None and block is None:
+        ctx_r, ctx_b = _DRAWING_CTX.get()
+        if isinstance(ctx_b, Mapping) and (drawing_id is None or ctx_b.get("drawing_id") == drawing_id):
+            reason, block = ctx_r, ctx_b
+    if point == "dispatch_request":
+        task_kind = _registered_task_kind(root, events, drawing_id, task)
+    prior_doc = _registered_drawing_doc(root, events, drawing_id, max_rev=(int(block["revision"]) - 1 if isinstance(block, Mapping) and _is_int(block.get("revision")) else None)) if (point == "drawing_register" and drawing_id) else None
+    latest_docs, pinned_docs = _cone_drawing_docs(root, events, decision["state"])
+    if (aligned := _alignment_gate(decision, point, events, modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, reason=reason, task_kind=task_kind, block=block, prior_block=prior_doc, cone_drawings=latest_docs, pinned_drawings=pinned_docs, grant_lookup=grant_allows)) is not None:
+        a_hold, a_gate = aligned
+        grant = grant_allows(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted) if not a_hold else None
+        return {"hold": a_hold + (list(decision["grant_findings"]) if a_hold and point != "milestone_confirm" and not _cone_block_findings(decision["state"], point) and not decision["state"].get("v2_blocked") else []), "gate": a_gate, "grant": grant, "level": decision["state"]["level"], "milestones": wanted}
+    why = _point_hold(decision, point, modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, grant_lookup=grant_allows)
     level = decision["state"]["level"]
-    grant = None
-    if why is None and level != "none" and not decision["state"].get("bootstrap"):
-        grant = grant_allows(
-            decision["grants"], task=task, drawing_id=drawing_id,
-            milestone=milestone, milestones=wanted,
-        )
-    gate = _gate_of(
-        decision, point, why is None, grant=grant,
-        drawing_closed=drawing_closed, wanted=wanted,
-    )
+    grant = grant_allows(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted) if (why is None and level != "none" and not decision["state"].get("bootstrap")) else None
+    gate = _gate_of(decision, point, why is None, grant=grant, drawing_closed=drawing_closed, wanted=wanted)
     hold: list[dict[str, str]] = []
     if why is not None:
-        hold.append(finding(
-            "E_IMPACT_HOLD", f"/{point}",
-            f"{pair_key(decision['pair'])} 的影响面是 {level}：{why}",
-        ))
-        if point == "milestone_confirm":
-            # 有授权但没命中：与「没有授权」分开报，否则操作员会去重写一条已有的授权。
-            hold.extend(_grant_miss_findings(
-                root, wanted=wanted, task=task, drawing_id=drawing_id, now=now,
-            ))
-        else:
-            # 被挡住时把「授权为什么用不了」（过期/坏形状/缺时钟）一并报出：
-            # 它只解释这次 hold，不放行任何东西。
-            hold.extend(decision["grant_findings"])
-    return {"hold": hold, "gate": gate, "grant": grant, "level": level,
-            "milestones": wanted}
+        hold.append(finding("E_IMPACT_HOLD", f"/{point}", f"{pair_key(decision['pair'])} 的影响面是 {level}：{why}"))
+        hold.extend(_grant_miss_findings(root, wanted=wanted, task=task, drawing_id=drawing_id, now=now) if point == "milestone_confirm" else decision["grant_findings"])
+    return {"hold": hold, "gate": gate, "grant": grant, "level": level, "milestones": wanted}
 
 
 def check_hold(
-    root: str | Path,
-    point: str,
-    *,
-    events: Iterable[Mapping[str, Any]] | None = None,
-    prd_id: str = _DEFAULT_PRD,
-    prd_rev: int | None = None,
-    arch_id: str = _DEFAULT_ARCH,
-    arch_rev: int | None = None,
-    modules: Iterable[str] | None = (),
-    drawing_id: str | None = None,
-    drawing_closed: bool = False,
-    milestone: str | None = None,
-    milestones: Iterable[str] | None = None,
-    task: str | None = None,
-    now: str | None = None,
+    root: str | Path, point: str, *, events: Iterable[Mapping[str, Any]] | None = None,
+    prd_id: str = _DEFAULT_PRD, prd_rev: int | None = None, arch_id: str = _DEFAULT_ARCH,
+    arch_rev: int | None = None, modules: Iterable[str] | None = (), drawing_id: str | None = None,
+    drawing_closed: bool = False, milestone: str | None = None, milestones: Iterable[str] | None = None,
+    task: str | None = None, now: str | None = None, reason: str | None = None,
+    task_kind: str | None = None, block: Mapping[str, Any] | None = None,
 ) -> list[dict[str, str]]:
-    """阻塞点判定：返回 ``E_IMPACT_HOLD``（block）或空列表。
-
-    - 生效点之前（没有任何 ``@3`` 事件）整段不判；
-    - ``none`` 不挡；``minor`` 只挡受影响集合（``milestone_confirm`` 除外：
-      确认是对新对的合法响应）；``major`` 全挡（已完工图纸豁免）；
-    - 四条通道与 ``impact status`` 同源（:func:`evaluate_state`）；
-    - ``milestones`` 是里程碑上下文（``milestone_confirm`` 传被确认 plan 里的 id），
-      通道④只放行 ``scope.milestones`` 与它相交的授权；
-    - ``modules=None`` 表示"读不到本图的模块集合"：minor 且受影响集合非空时按挡住处理。
-    """
+    """阻塞点判定：返回 block findings 或空列表（与 ``impact status`` 同源）。"""
     return point_verdict(
-        root, point, events=events, prd_id=prd_id, prd_rev=prd_rev,
-        arch_id=arch_id, arch_rev=arch_rev, modules=modules,
-        drawing_id=drawing_id, drawing_closed=drawing_closed,
-        milestone=milestone, milestones=milestones, task=task, now=now,
+        root, point, events=events, prd_id=prd_id, prd_rev=prd_rev, arch_id=arch_id, arch_rev=arch_rev,
+        modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone,
+        milestones=milestones, task=task, now=now, reason=reason, task_kind=task_kind, block=block,
     )["hold"]
 
 
diff --git a/src/codist/closure.py b/src/codist/closure.py
index 11b52e4..72c5357 100644
--- a/src/codist/closure.py
+++ b/src/codist/closure.py
@@ -25,9 +25,9 @@ from pathlib import Path
 from typing import Any, Mapping, Sequence
 
 from . import (
-    arch_impact, arch_model, arch_schema, checklist, clock, closure_model, debt_due, ledger_core,
-    ledger_codes, ledger_store, ownership, plan_inputs, prd_consistency, review_debt, run_debt,
-    teaching,
+    alignment, arch_impact, arch_model, arch_schema, checklist, clock, closure_model, debt_due,
+    drawing_prd, ledger_core, ledger_codes, ledger_store, ownership, plan_inputs, prd_consistency,
+    review_debt, run_debt, teaching,
 )
 from .canonical import sha256_hex
 from .drawing_codes import DRAWING_CODES
@@ -905,6 +905,116 @@ def check_debt_tables(
     return gaps
 
 
+def _ac_passed(ac_node: Mapping[str, Any], res: Mapping[str, Any] | None, *, root: Path, milestone: str, today: date | None) -> bool:
+    v = ac_node.get("verify") if isinstance(ac_node.get("verify"), Mapping) else {}
+    kind = v.get("kind")
+    if kind == "manual":
+        return today is not None and checklist.manual_status(root, str(ac_node.get("ac_id") or ""), milestone, today=today) == "passed"
+    if not isinstance(res, Mapping):
+        return False
+    if kind == "command":
+        return not res.get("self_skipped") and res.get("actual_exit") == v.get("expect_exit") and (v.get("expect_code") is None or res.get("actual_code") == v.get("expect_code"))
+    if kind == "file":
+        return res.get("actual") is True
+    if kind == "cases" and not res.get("setup_failed") and not res.get("self_skipped"):
+        cmap, cases = (res.get("cases") if isinstance(res.get("cases"), Mapping) else {}), (v.get("cases") if isinstance(v.get("cases"), list) else [])
+        return bool(cases) and all(isinstance(c, Mapping) and isinstance(cid := c.get("id"), str) and isinstance(cr := cmap.get(cid), Mapping) and not cr.get("self_skipped") and cr.get("actual_exit") == c.get("expect_exit") and (c.get("expect_code") is None or cr.get("actual_code") == c.get("expect_code")) for c in cases)
+    return False
+
+
+def _retire_predicate_gap(base: Path, subj: str, block: Mapping[str, Any], item: Mapping[str, Any], prd: Mapping[str, Any], traces: Mapping[str, Any], prev_cache: dict[tuple[Any, Any], Any], events: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
+    kind = item["kind"]
+    gap = lambda code, detail: {"level": "L1", "gap": True, "code": code, "subject": subj, "detail": detail}
+    if kind == "additive_only":
+        if isinstance(prd.get("revision"), int) and not isinstance(prd.get("revision"), bool) and prd["revision"] >= 2:
+            key = (block.get("drawing_id"), block.get("revision"))
+            if key not in prev_cache:
+                prev_cache[key] = drawing_prd.previous_prd_block(block, prd, events, base / "prd")
+            if prev_cache[key] is None:
+                return gap("E_ALIGN_RETIRE_REQUIRED", "收口无法读取上一版 PRD，不能证明 additive_only")
+            ok, reasons = alignment.is_additive_only(prev_cache[key], prd, traces.get("req_refs") or (), traces.get("ac_refs") or ())
+            if not ok:
+                return gap("E_ALIGN_RETIRE_REQUIRED", "收口复核 additive_only 失败：" + "；".join(reasons))
+        return None
+    rel = item["path"]
+    try:
+        raw = base / rel
+        if not raw.parent.resolve().is_relative_to(base):
+            return gap("E_ALIGN_RETIRE_REQUIRED", f"retires 路径越界：{rel}")
+        is_link = raw.is_symlink()
+        if kind == "absent_file" and is_link:
+            return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_file 未满足：文件仍存在 {rel}")
+        target = raw.resolve()
+        exists = is_link or target.exists()
+    except (OSError, ValueError, RuntimeError) as exc:
+        return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 路径无法解析 {rel}（{exc}）")
+    if not target.is_relative_to(base):
+        return gap("E_ALIGN_RETIRE_REQUIRED", f"retires 路径越界：{rel}")
+    if kind == "absent_file":
+        return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_file 未满足：文件仍存在 {rel}") if exists else None
+    if not exists:
+        return None
+    if not target.is_file():
+        return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 目标不是普通文件：{rel}")
+    try:
+        text = target.read_text(encoding="utf-8")
+        if kind == "absent_symbol" and alignment.ast_has_symbol(text, item["symbol"]):
+            return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_symbol 未满足：符号 {item['symbol']} 仍存在于 {rel}")
+        if kind == "absent_literal" and item["literal"] in text:
+            return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_literal 未满足：字面量 {item['literal']!r} 仍存在于 {rel}")
+    except (OSError, UnicodeError, SyntaxError) as exc:
+        return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 无法解析 {rel}（{exc}）")
+    return None
+
+
+def check_align_retires(
+    root: Path, milestone: str, prd: Mapping[str, Any], blocks: Sequence[Mapping[str, Any]],
+    ac_results: Mapping[str, Any], *, events: Sequence[Mapping[str, Any]] = (), strict: bool = True,
+    deferred_acs: Mapping[str, Any] | None = None, today: date | None = None,
+) -> list[dict[str, Any]]:
+    """M7B T4 / REQ-155：收口时要求 ``kind:align`` 的目标 AC 实跑通过且全部 ``retires[]`` 成立。"""
+    gaps, base = [], Path(root).resolve()
+    prd_acs = {a["ac_id"]: a for a in (prd.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str)}
+    unreach = {i["ac_id"] for i in prd_consistency.unreachable_acs(prd, base)} if (strict and (base / "src").is_dir()) else set()
+    state: dict[str, Any] = {"temporary": None, "root": None}
+    prev_cache: dict[tuple[Any, Any], Any] = {}
+    try:
+        for block in sorted(blocks, key=lambda b: str(b.get("drawing_id") or "")):
+            if block.get("milestone") != milestone:
+                continue
+            did = str(block.get("drawing_id") or "")
+            for task in block.get("tasks") or ():
+                if not isinstance(task, Mapping) or task.get("kind") != "align":
+                    continue
+                subj = f"{did}/{task.get('task_id') or ''}"
+                if rerrs := alignment.validate_retires(task, f"{subj}/retires"):
+                    gaps.extend({"level": "L1", "gap": True, "code": e["code"], "subject": subj, "detail": e["message"]} for e in rerrs)
+                    continue
+                traces = task.get("traces") if isinstance(task.get("traces"), Mapping) else {}
+                for item in (task.get("declarations") or {}).get("retires") or ():
+                    if pgap := _retire_predicate_gap(base, subj, block, item, prd, traces, prev_cache, events):
+                        gaps.append(pgap)
+                for ac_id in sorted({a for a in (traces.get("ac_refs") or ()) if isinstance(a, str) and a}):
+                    if deferred_acs and ac_id in deferred_acs:
+                        gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 被延期，收口要求实跑通过"})
+                        continue
+                    node = prd_acs.get(ac_id)
+                    if node is None or ac_id in unreach:
+                        gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 缺失或不可达"})
+                        continue
+                    res = ac_results.get(ac_id)
+                    if res is None:
+                        v = node.get("verify") if isinstance(node.get("verify"), Mapping) else {}
+                        vk = v.get("kind")
+                        res = _run_command(v, base, state) if vk == "command" else (_run_cases(v, base, state) if vk == "cases" else (_run_file(v, base) if vk == "file" else None))
+                    if not _ac_passed(node, res, root=base, milestone=milestone, today=today):
+                        gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 实跑未通过"})
+    finally:
+        if state.get("temporary") is not None:
+            state["temporary"].cleanup()
+    return gaps
+
+
 def _collect(
     root: Path, milestone: str, *, today: date, strict: bool = True, now: str | None = None,
 ) -> dict[str, Any]:
@@ -932,6 +1042,10 @@ def _collect(
         closure_model.l1_closure(inputs, results)
     findings.extend(teaching.closure_gaps(root, milestone, now=now))
     findings.extend(check_debt_tables(root, milestone, events=events, today=today))
+    findings.extend(check_align_retires(
+        root, milestone, prd, blocks, results["acs"], events=events, strict=strict,
+        deferred_acs=closure_model.deferred_index(deferred, "ac_deferred", "ac_id"), today=today,
+    ))
     findings.sort(key=lambda item: (str(item.get("level")), 0 if item.get("gap") else 1,
                                     str(item.get("subject")), str(item.get("detail"))))
     self_skipped = sorted(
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
diff --git a/src/codist/drawing_prd.py b/src/codist/drawing_prd.py
index a7490ec..0b1502b 100644
--- a/src/codist/drawing_prd.py
+++ b/src/codist/drawing_prd.py
@@ -9,8 +9,9 @@ from __future__ import annotations
 
 import json
 from pathlib import Path
-from typing import Any, Iterable
+from typing import Any, Iterable, Mapping
 
+from . import alignment
 from .canonical import prd_hash
 from .drawing_codes import drawing_finding
 from .drawing_schema import add, is_dict, is_str, items, strings
@@ -74,6 +75,8 @@ def _unreachable_ac_findings(
                 for ref in strings(
                     (task.get("traces") if is_dict(task.get("traces")) else {}).get("ac_refs"))}
     declared = _declared_source_paths(block)
+    # REQ-155：仅豁免 kind:"align" 任务认领的目标 AC 可达（同图其他 AC 仍严格判）。
+    mine -= alignment.align_claimed_acs(block)
     return [
         {"code": "E_AC_UNREACHABLE", "severity": "block",
          "path": item["path"], "message": item["message"]}
@@ -82,6 +85,91 @@ def _unreachable_ac_findings(
     ]
 
 
+def previous_prd_block(
+    block: Mapping[str, Any],
+    prd_block: Mapping[str, Any],
+    events: Iterable[Mapping[str, Any]] | None,
+    artifact_dir: str | Path | None,
+) -> dict[str, Any] | None:
+    """定位与 ``block`` 对比的上一版已注册 PRD 并核验其 ID、revision 与注册摘要（注册/收口共用）。"""
+    prd_id, curr_rev = prd_block.get("prd_id"), prd_block.get("revision")
+    if not is_str(prd_id) or not isinstance(curr_rev, int) or isinstance(curr_rev, bool) or curr_rev < 2 or artifact_dir is None:
+        return None
+    ev_list = list(events) if events is not None else []
+    reg_prd: dict[int, str] = {
+        int(p["revision"]): p["prd_hash"]
+        for ev in ev_list
+        if is_dict(ev) and ev.get("type") == "prd.registered" and is_dict(p := ev.get("payload"))
+        and p.get("prd_id") == prd_id and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool)
+        and p["revision"] < curr_rev and is_str(p.get("prd_hash")) and bool(p["prd_hash"])
+    }
+    prev_rev: int | None = None
+    expected_hash: str | None = None
+    did, rev = block.get("drawing_id"), block.get("revision")
+    if is_str(did) and isinstance(rev, int) and not isinstance(rev, bool) and rev >= 2:
+        prior_drw = [
+            (int(p["revision"]), int(p["prd"]["rev"]), p["prd"].get("hash"))
+            for ev in ev_list
+            if is_dict(ev) and ev.get("type") == "drawing.validated" and is_dict(p := ev.get("payload"))
+            and p.get("drawing_id") == did and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool) and p["revision"] < rev
+            and is_dict(p.get("prd")) and p["prd"].get("id") == prd_id
+            and isinstance(p["prd"].get("rev"), int) and not isinstance(p["prd"].get("rev"), bool) and p["prd"]["rev"] < curr_rev
+        ]
+        if prior_drw:
+            _drev, prev_rev, pin_hash = max(prior_drw, key=lambda x: x[0])
+            reg_hash = reg_prd.get(prev_rev)
+            if reg_hash is not None and is_str(pin_hash) and pin_hash != reg_hash:
+                return None
+            expected_hash = reg_hash or (pin_hash if is_str(pin_hash) and pin_hash else None)
+    if prev_rev is None:
+        if not reg_prd:
+            return None
+        prev_rev = max(reg_prd)
+        expected_hash = reg_prd[prev_rev]
+    if not expected_hash:
+        return None
+    path = Path(artifact_dir) / f"{prd_id}.rev{prev_rev}.json"
+    try:
+        data = json.loads(path.read_text(encoding="utf-8"))
+    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
+        return None
+    machine = data.get("machine") if isinstance(data, dict) else None
+    if not is_dict(machine) or machine.get("prd_id") != prd_id or machine.get("revision") != prev_rev:
+        return None
+    return machine if prd_hash(machine) == expected_hash else None
+
+
+def check_align_tasks(
+    block: dict[str, Any],
+    prd_block: Any,
+    events: Iterable[dict[str, Any]] | None,
+    artifact_dir: str | Path | None,
+    findings: list[dict[str, str]],
+) -> None:
+    """REQ-155：校验 kind:\"align\" 的 declarations.retires[] 与 additive_only 真纯增量。"""
+    for idx, task in enumerate(block.get("tasks") or ()):
+        if not is_dict(task):
+            continue
+        rpath = f"/tasks/{idx}/declarations/retires"
+        retire_errs = alignment.validate_retires(task, rpath)
+        findings.extend(retire_errs)
+        if retire_errs or task.get("kind") != "align" or not alignment.has_additive_only(task):
+            continue
+        if not is_dict(prd_block):
+            add(findings, "E_ALIGN_RETIRE_REQUIRED", rpath, "缺少当前 PRD 机器块，无法核验 additive_only")
+            continue
+        curr_rev = prd_block.get("revision")
+        if isinstance(curr_rev, int) and not isinstance(curr_rev, bool) and curr_rev >= 2:
+            prev_prd = previous_prd_block(block, prd_block, events, artifact_dir)
+            if prev_prd is None:
+                add(findings, "E_ALIGN_RETIRE_REQUIRED", rpath, "读不到上一版 PRD 注册产物，无法证明 additive_only 纯增量")
+                continue
+            traces = task.get("traces") if is_dict(task.get("traces")) else {}
+            ok, reasons = alignment.is_additive_only(prev_prd, prd_block, strings(traces.get("req_refs")), strings(traces.get("ac_refs")))
+            if not ok:
+                add(findings, "E_ALIGN_RETIRE_REQUIRED", rpath, "伪造 additive_only：" + "；".join(reasons))
+
+
 def check_prd_consistency(
     block: dict[str, Any],
     prd_block: Any,
@@ -103,6 +191,7 @@ def check_prd_consistency(
         _check_prd_event(list(events), prd_id, revision, wanted, findings)
     if artifact_dir is not None:
         _check_prd_artifact(Path(artifact_dir), prd_id, revision, wanted, findings)
+    check_align_tasks(block, prd_block, events, artifact_dir, findings)
 
 
 def _check_prd_document(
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
diff --git a/src/codist/impact_points.py b/src/codist/impact_points.py
index b2973de..4d8dbb8 100644
--- a/src/codist/impact_points.py
+++ b/src/codist/impact_points.py
@@ -9,7 +9,7 @@ import re
 from datetime import datetime
 from typing import Any, Callable, Iterable, Mapping
 
-from . import impact_prd, slice_digest
+from . import alignment, impact_prd, slice_digest
 from .arch_schema import content_digest as arch_digest
 from .canonical import content_hash
 
@@ -19,6 +19,7 @@ INPUT_KINDS, INPUT_KEYS = frozenset({"prd", "arch", "drawing"}), frozenset({"kin
 CONE_STATUSES, VERDICTS = frozenset({"complete", "degraded_unknown"}), frozenset({"no_break", "align_required", "mitigated"})
 TARGET_KINDS: tuple[str, ...] = ("drawing", "task", "module", "adr")
 CODE_MISMATCH, CODE_UNANSWERED = "E_IMPACT_CONE_MISMATCH", "E_IMPACT_CONE_UNANSWERED"
+CODE_ALIGN_REQUIRED = alignment.CODE_ALIGN_REQUIRED
 CONE_BLOCK_CODES = frozenset({CODE_MISMATCH, CODE_UNANSWERED})
 _HEX64 = re.compile(r"[0-9a-f]{64}\Z")
 
@@ -335,11 +336,65 @@ def verify_contract_break(record: Mapping[str, Any], recomputed: Mapping[str, An
     return findings + [mk_finding(CODE_UNANSWERED, "/three_defenses/contract_break", f"second_order.{k}s 里的 {t} 未作答") for k, t in second_order_targets(recomputed) if (k, t) not in answered]
 
 
+def is_converging_action(point: str, *, reason: str | None = None, task_kind: str | None = None) -> bool:
+    return (point == "drawing_register" and reason == "align") or (point == "dispatch_request" and task_kind == "align")
+
+
+def alignment_gate(
+    decision: Mapping[str, Any], point: str, events: Iterable[Mapping[str, Any]] | None, *,
+    modules: Iterable[str] | None = (), drawing_id: str | None = None, drawing_closed: bool = False,
+    milestone: str | None = None, milestones: Iterable[str] | None = (), task: str | None = None,
+    reason: str | None = None, task_kind: str | None = None, block: Mapping[str, Any] | None = None,
+    prior_block: Mapping[str, Any] | None = None, cone_drawings: Mapping[str, Mapping[str, Any]] | None = None,
+    pinned_drawings: Mapping[str, Mapping[str, Any]] | None = None, grant_lookup: Callable[..., dict[str, Any] | None] = grant_allows,
+) -> tuple[list[dict[str, str]], dict[str, Any] | None] | None:
+    """M7B T4 对齐流局部隔离与收敛动作放行（纯领域判定，返回 None 表示沿用旧 @1 路径）。"""
+    state, wanted = decision["state"], milestone_context(milestone, milestones)
+    if state.get("bootstrap"):
+        return None
+    if is_converging_action(point, reason=reason, task_kind=task_kind):
+        if point == "drawing_register" and not alignment.has_new_align_work(block, prior_block, is_existing=alignment.is_existing_drawing(drawing_id, events)):
+            return [mk_finding(CODE_ALIGN_REQUIRED, "/tasks", "drawing amend --reason align 须相对可信前版新增或改动 kind:\"align\" 任务且不得夹带新非 align 任务")], None
+        return [], {"kind": "align", "impact": state["level"]}
+    if cone_blocks := cone_block_findings(state, point):
+        return cone_blocks + ([mk_finding(CODE_ALIGN_REQUIRED, f"/{point}", "影响面 impact@2 校验未通过：常规 build/fix 一律冻结")] if point in ("drawing_register", "dispatch_request") else []), None
+    rec, problems = (state.get("record") if isinstance(state.get("record"), Mapping) else {}), (state.get("problems") or ())
+    if state.get("v2_blocked") or (point in ("drawing_register", "dispatch_request") and (state.get("missing") or problems)):
+        detail = ((problems or state.get("findings") or [{}])[0]).get("message") or f"缺少合规 {SCHEMA_V2} 记录"
+        msg = f"必须先落合规 {SCHEMA_V2} 记录（通道与 grant 均不可放行）：{detail}" if state.get("v2_blocked") else detail
+        hold = [mk_finding("E_IMPACT_HOLD", f"/{point}", msg)]
+        return hold + ([mk_finding(CODE_ALIGN_REQUIRED, f"/{point}", "影响面记录缺失或不合规：常规 build/fix 一律冻结")] if point in ("drawing_register", "dispatch_request") else []), None
+    if rec.get("schema") != SCHEMA_V2:
+        return None
+    cone = rec.get("cone") if isinstance(rec.get("cone"), Mapping) else {}
+    if cone.get("status") != "complete":
+        if point in ("drawing_register", "dispatch_request"):
+            msg = f"冲击锥状态为 {cone.get('status')!r}（非 complete）：常规 build/fix 一律冻结"
+            return [mk_finding("E_IMPACT_HOLD", f"/{point}", msg), mk_finding(CODE_ALIGN_REQUIRED, f"/{point}", msg)], None
+        return None
+    pend = alignment.pending(cone, events, cone_drawings or {}, pinned_drawings=pinned_drawings)
+    grant = grant_lookup(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted)
+    if channel_available(decision, "②"):
+        return [], gate_of(decision, point, True, grant=grant, drawing_closed=drawing_closed, wanted=wanted)
+    if point == "milestone_close":
+        return ([], {"kind": "align", "impact": state["level"]}) if (state["level"] != "major" and alignment.is_cleared(cone, pend)) else None
+    if point not in ("dispatch_request", "drawing_register"):
+        return None
+    if point == "drawing_register" and drawing_closed:
+        return [], {"kind": "closed", "impact": state["level"]}
+    pol = ([mk_finding(CODE_ALIGN_REQUIRED, "/dispatch_request", "；".join(rs))] if (rs := alignment.dispatch_conflicts(pend, drawing_id=drawing_id, task=task, modules=modules)) else []) if point == "dispatch_request" else alignment.check_drawing_policy(block, cone, pend, reason=reason, is_existing=alignment.is_existing_drawing(drawing_id, events), drawing_id=drawing_id, modules=modules, prior_block=prior_block)
+    if not pol:
+        return None if state["level"] == "major" else ([], (gate_of(decision, point, True, grant=grant, drawing_closed=drawing_closed, wanted=wanted) if grant is not None else {"kind": "impact", "impact": state["level"]}))
+    why = point_hold(decision, point, modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, grant_lookup=grant_lookup)
+    return ([mk_finding("E_IMPACT_HOLD", f"/{point}", why)] if why else []) + pol, None
+
+
 __all__ = [
-    "CODE_MISMATCH", "CODE_UNANSWERED", "CONE_BLOCK_CODES", "CONE_STATUSES", "INPUT_KEYS", "INPUT_KINDS", "POINTS",
-    "SCHEMA_V1", "SCHEMA_V2", "TARGET_KINDS", "VERDICTS", "channel_available", "cone_block_findings", "cone_digest",
-    "diff_blocks", "drawing_refs", "drawings_modules_index", "gate_of", "grant_allows", "has_scope", "is_rev",
-    "milestone_context", "mk_finding", "mod_refs", "pair_blocks", "point_hold", "registered_arch", "reverse_closure",
-    "second_order_targets", "sort_inputs", "task_modules", "valid_input_entry", "validate_v2_fields",
-    "validate_v2_record_common", "verify_contract_break",
+    "CODE_ALIGN_REQUIRED", "CODE_MISMATCH", "CODE_UNANSWERED", "CONE_BLOCK_CODES", "CONE_STATUSES", "INPUT_KEYS",
+    "INPUT_KINDS", "POINTS", "SCHEMA_V1", "SCHEMA_V2", "TARGET_KINDS", "VERDICTS", "alignment_gate",
+    "channel_available", "cone_block_findings", "cone_digest", "diff_blocks", "drawing_refs",
+    "drawings_modules_index", "gate_of", "grant_allows", "has_scope", "is_converging_action", "is_rev",
+    "milestone_context", "mk_finding", "mod_refs", "pair_blocks", "point_hold", "registered_arch",
+    "reverse_closure", "second_order_targets", "sort_inputs", "task_modules", "valid_input_entry",
+    "validate_v2_fields", "validate_v2_record_common", "verify_contract_break",
 ]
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
