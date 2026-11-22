# M7B T4-FIX1 代码静态复审任务（r4）

说明：**所有待审源码（带精确行号）、相对 `HEAD=e672b80` 的完整 diff、上一轮 r3 评审原文及行数对照已完整内联在下方。请直接基于下方内联材料做严格只读静态审查，不要调用任何 shell/文件工具，不要运行测试，不要改文件或写 Git。**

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
| `src/codist/alignment.py` | 0 | 339 |
| `src/codist/impact_points.py` | 345 | 400 |
| `src/codist/arch_impact.py` | 1567 | 1564 |
| `src/codist/closure.py` | 1324 | 1438 |
| `src/codist/drawing_prd.py` | 267 | 357 |
| `src/codist/drawing.py` | 1473 | 1473 |
| `src/codist/drawing_schema.py` | 1011 | 1011 |
| `src/codist/declarations.py` | 395 | 397 |
| `docs/DRAWING-CODES.md` | 588 | 588 |

## 本轮（r3 → r4）逐项修复摘要

- **r3 P1-1** (`alignment.py` `_mod_path_map`/`_pdoc_ref_paths`): 模块声明了 `path_prefix` 时仅采纳经路径安全校验的 `path_prefix`、不再猜测 `src/codist/{mid}.py`；旧图条目无任务模块归属时仅在单模块图（`len(pmap) == 1`）回退，多模块归属不明返回空集保留 pending。
- **r3 P1-2** (`alignment.py` `_path_matches_target`/`_task_retires_target`): 具体文件目标（非 `/` 结尾且末段含 `.`）只允许精确相等匹配，仅显式目录前缀允许后代路径匹配。
- **r3 P1-3** (`alignment.py` `has_new_align_work`): 遍历 `set(pt) | set(ct)` 新旧任务并集；禁止删除既有任务、禁止旧 `align` 转为非 align、禁止新增或越界修改非 align 任务。
- **r3 P1-4** (`alignment.py` `has_new_align_work`、`impact_points.py:356`、`arch_impact.py:1335`): 绑定参数 `drawing_id`、候选块 `drawing_id` 与当前注册头 `prior_block["drawing_id"]` 三者一致，且在 `reason=="align"` 时加载当前注册头（`max_rev=None`），验证 `block["revision"] == prior_block["revision"] + 1`。
- **r3 P1-5 & P2-1** (`alignment.py` `pending`、`impact_points.py:375`、`arch_impact.py` `_cone_drawing_docs`): 锥后按修订顺序比对每个经哈希核验的修订快照 `drawing_revs[(did, rev)]`，记录各 align 任务实质内容 `_subst` 的**最后变更顺序** `changed_at[tid]`（若中间修订快照缺失则保守回退至最新修订顺序）。由此：rev2 受理后 rev3 改写该任务必须重新受理（P1-5）；rev3 原样携带已受理旧 align 仅增无关任务不会重复冻结（P2-1）。
- **r3 P1-6** (`alignment.py` `check_drawing_policy`): 只要 `p_d` 或 `p_t` 非空，新图缺候选块（`block is None`）一律拒绝并返回 `E_ALIGNMENT_REQUIRED`。
- **r3 P1-7** (`alignment.py` `_attr_chain`/`_target_binds`/`_body_has_parts`): 同词法作用域内识别显式点分赋值目标（`Box.old_fn = ...`、`AnnAssign`、`AugAssign`、`for`/`with` 目标），同时保留函数体与无关类体隔离。
- **r3 P1-8** (`closure.py` `_ac_passed`): 对全部机器收据（`command`/`file`/`cases`）在入口统一先拒绝 `self_skipped`（同时保留逐 case 拒 `self_skipped`）。
- **r3 P1-9** (`arch_impact.py` `_UNSET`/`point_verdict`/`check_hold`): 用 `_UNSET` 区分调用方未传 `modules` 与显式传 `()`；`@2` 路径下 `dispatch_request` 漏传时从已核验注册图恢复模块集合（不可恢复则传 `None` fail-closed）；`drawing_register` 漏传时从候选块恢复（否则 `None`）；旧 `@1` 路径保持原默认 `()`。
- **r3 P1-10** (`drawing_prd.py` `previous_prd_block`): 先收集全部 `revision < curr_rev` 的 `prd.registered` 版本（含缺摘要事件），再选定最大目标版本 `prev_rev`，若该版本无有效摘要直接返回 `None`、绝不回退更早版本。
- **r3 P2-2** (`alignment.py` `pending`): `al_m` 同时并入已对齐图的最新与钉住模块集合，只属于已对齐图旧版的模块不再多冻；回归测试改为完整集合相等断言 `["alpha"]`。
- **r3 P2-3** (`drawing_prd.py` `check_prd_consistency`/`check_align_tasks`): 入口一次性物化 `ev_list = list(events)` 并在 `_check_prd_event` 与所有 `align` 任务复核间共享，不耗尽一次性迭代器。
- **r3 P2-4** (`alignment.py` `pending`/`is_cleared`): 纯模块锥（无图无任务但有 `cone_m`）两参调用保留 `rem_m = set(cone_m)` 且 `is_cleared` 同步要求 `pend["modules"]` 为空。
- **C1 (P3 记录)**: 沿用兼容旧事件契约并记在案。

## 审查目标

逐条核对上一轮 `codex-r3.md` 的 10 P1 / 4 P2 是否全部闭环，并检查新改动是否引入任何 P0/P1/P2/P3 缺陷。
末尾严格输出两行：
- `P0=n P1=n P2=n P3=n`
- `CONCLUSION: pass`（P0/P1/P2 全为 0）或 `CONCLUSION: fail`

## 上一轮评审原文 `dispatch/M7B/T4-FIX1/review/codex-r3.md`

**复审不通过。** r3 修掉了“缺钉住图仍清图”“rev1 新图直接冒充 align amend”和“跳过的 case 算通过”等原反例，但仍有三处直接影响主流程：无归属证据的退役声明可以清账，普通任务变更可以夹带进 align 豁免，受理事件没有稳定绑定到被受理的任务内容。

仅审查所给源码、diff 和断言；未调用工具、未运行测试、未改文件或 Git。下文区分“唯一判定入口返回空 hold”与“完整 CLI 已成功提交”，不把前者当作后者。

**r2 逐项复核**

| 项 | 判定 | 静态依据 |
|---|---|---|
| A1 | 原项闭环 | `src/codist/alignment.py:154` 对有 pin 但无旧图直接保留 pending；事件和文档缺少所需 PRD revision 分别在第 135、154 行被拒。 |
| A2 | 未闭环 | 已改为逐条核对，也不再合并新版 `gamma`；但无法定位旧条目时仍扩大路径集合，且文件路径可被当成目录。见 P1-1、P1-2。 |
| A3 | 未闭环 | 标题不再单独算新工作；现有普通任务的直接步骤修改也会被拒。但任务删除、旧 align 改普通任务仍漏检。见 P1-3。 |
| A4 | rev1 原例已修；身份绑定未闭环 | `src/codist/alignment.py:49` 拒 rev1，但未证明候选块与查得的前版属于同一图。见 P1-4。 |
| A5 | 定义头部原项闭环 | `src/codist/alignment.py:296` 扫描定义头部；第 309 行仍隔离函数、类与 lambda 的体。另有独立的点分符号漏检，见 P1-7。 |
| A6 | 内容验哈希已修；基线选择未闭环 | `src/codist/drawing_prd.py:137` 核对所选机器块，但选择器可能先跳过真正应比较的版本。见 P1-10。 |
| A7 | 原误释放已修 | `src/codist/alignment.py:186` 保留 pending 图新旧模块并集；反方向仍会误冻只属于已对齐图的旧模块。见 P2-2。 |
| A8 | 既有图原项闭环 | `src/codist/alignment.py:223` 拒绝既有图缺候选或前版；新图缺候选时仍不能证明跨图依赖安全，见 P1-6。 |
| A9 | cases 原项闭环 | `src/codist/closure.py:919`、`src/codist/closure.py:921` 分别拒绝整组和单 case 的跳过收据。`file` 分支仍有同类问题，见 P1-8。 |
| B1 | 单次修改正例已修；版本关联未闭环 | `tests/test_alignment_flow.py:1393` 覆盖修改旧 align 后立即受理，但未覆盖之后再注册一版。见 P1-5、P2-1。 |
| B2 | 原项闭环 | `src/codist/closure.py:945` 对 `absent_file` 终端链接直接报 gap；第 949 行将解析产生的 `RuntimeError` 转为 gap。 |
| B3 | 两参兼容已修；“返回全锥 pending”仍有例外 | `src/codist/alignment.py:114` 不再要求第三参，但只有模块、没有图和任务时会丢掉模块。见 P2-4。 |
| B4 | 所要求的断言已补 | `tests/test_alignment_flow.py:1063` 取一次事件快照，先正断言 `is_cleared`，再断言具体 `M1` 被 major 门拒绝。前者注入图文档，后者经正式加载器；这是静态断言核对，不是运行收据。 |

**P1 — 误放行或错误收口**

1. **无法定位条目时，退役目标扩大为全图。** `src/codist/alignment.py:97` 在 `chosen` 为空时返回旧图所有模块路径。旧图同时含 `alpha`、`beta`，某旧 REQ 的任务没有 `_task_mod_ids` 能识别的归属时，单凭 `beta` 的退役声明就能通过第 178 行；这不能证明该 REQ 属于 `beta`。此外，第 81 行即使已有明确 `path_prefix`，也会加入猜测的 `src/codist/{mid}.py`。应只接受有旧侧证据支持的路径；多模块归属不明时保留 pending。
2. **具体文件的“子路径”也算命中退役目标。** `src/codist/alignment.py:101` 对所有目标都允许前缀匹配。旧目标明确为 `src/codist/beta.py` 时，声明 `absent_file` 为 `src/codist/beta.py/unused` 即可命中；这个子路径不存在与 `beta.py` 是否已退役无关。文件目标必须精确匹配，仅对明确的目录前缀允许后代路径。
3. **align 修订的任务差集只遍历候选侧。** `src/codist/alignment.py:54` 看不到被删除的旧普通任务；旧任务原为 align 时，也不检查它在候选中是否变成 build。两种情况只要另有一个新增 align，第 55 行就返回真，`src/codist/impact_points.py:358` 给出空 hold。已受理任务冻结门不能保护未冻结任务。应遍历新旧 ID 并集，并核对允许的类型迁移、删除及认领移交。
4. **可以用图 A 的注册身份为图 B 的候选取得豁免。** `src/codist/arch_impact.py:1326` 按参数 `drawing_id` 取前版，`src/codist/impact_points.py:356` 也按该参数判断是否已注册；`src/codist/alignment.py:49` 却不比较两个块的 `drawing_id`。传已注册 A 的 ID，候选使用未注册 B 的 ID、rev2、保留 A 的任务并新增 align，唯一入口即可返回 align gate。应绑定参数 ID、候选 ID、前版 ID，并验证候选是当前注册头的合法后继。
5. **锥后新 ID 使用首次出现时间，不是当前任务内容的受理时间。** `src/codist/alignment.py:141` 用 `setdefault` 保存首次注册顺序，第 158 行对新 ID 永远优先用这个顺序。给 `pending` 的历史若为“rev2 加入 T02 → 受理 T02 → rev3 扩大 T02 的认领”，第 175 行会用旧受理证明 rev3 新增的义务。这个反例针对收据消费者，不断言正常 amend 能修改冻结任务。应将受理绑定到任务实质摘要或可核验的任务版本。
6. **新图缺候选块时，跨图依赖仍被当成空集。** `src/codist/alignment.py:63` 对 `block=None` 返回空引用，第 220 行又对非既有图直接放行。因此 minor、complete、仍有 pending 图时，查询一个新 ID 而不提供候选块，可以得到空 hold；门没有证据证明新图不依赖 pending 图。应在存在待检查跨图目标时拒绝缺候选的注册查询。
7. **显式点分赋值可被签为符号已不存在。** `src/codist/alignment.py:321` 对 `Box.old_fn` 只进入 `Box` 类体查 `old_fn`。若源码先定义 `class Box: pass`，随后在模块级执行 `Box.old_fn = replacement`，这是源码中可静态定位的绑定，但第 324 行不处理该属性赋值，`src/codist/closure.py:961` 不报 gap。应识别明确的点分赋值目标；不需要执行被审源码。
8. **跳过的 file 收据仍可通过“实跑”门。** `src/codist/closure.py:917` 只看 `actual is True`。传入同时含 `self_skipped=True` 和 `actual=True` 的 file 收据，第 1010 行不会报 gap。与 A9 一样，这是消费者确定可接受的输入，不推断 runner 一定生成它。应对所有机器收据先统一拒绝跳过，再判各类型结果。
9. **派工查询漏传模块，被解释为已证明不触及 pending 模块。** `src/codist/arch_impact.py:1301` 默认 `modules=()`；第 1325 行从注册图恢复任务类型，却不恢复模块。若第三张图的普通任务使用正在冻结的共享模块，只传正确图 ID 和任务 ID，第 204 行的模块交集就是空，minor 门可放行。未提供应与“已核验确实为空”区分；优先从注册图恢复，恢复不了则传 `None`。
10. **先过滤缺摘要事件、再取最大版本，会退到错误但哈希正确的旧 PRD。** `src/codist/drawing_prd.py:99` 构建 `reg_prd` 时丢弃缺哈希事件，第 127 行才取 `max`。无可用前图 pin 时，若 rev1 有摘要、rev2 已注册但缺可用摘要、rev3 恢复为 rev1 的内容，就会用可信的 rev1 证明 rev3“等价”，掩盖 rev2→rev3 的实际修改。应先确定应比较的版本，再为**该版本**找可信摘要；摘要缺失不能改选更早版本。

**P2 — 误冻结、异常与契约缺口**

1. **未变的旧 align 被要求重复受理。** `src/codist/alignment.py:139` 在每次注册时更新所有携带任务的 `dm_all`。锥前旧 T02 在 rev2 实质修改并受理，rev3 只增加无关任务、原样携带 T02；第 158 行却将门槛推到 rev3，原本已清的图重新 pending。与 P1-5 相反：应更新的是**实质内容变化时间**，不是每次出现时间。
2. **只属于已对齐图的旧模块可能永久多冻一个。** `src/codist/alignment.py:185` 对已对齐图只取最新模块。直接代入 `tests/test_alignment_flow.py:1382` 的夹具：初始 `rem_m={alpha,beta}`，`al_m={alpha,gamma}`，`rm_m={alpha,gamma}`，第 187 行结果仍是 `{alpha,beta}`。`alpha` 应保留，但 `beta` 只属于已对齐图的旧版。现有断言只检查 `alpha` 在集合中。应两侧都计算新旧归属，并断言完整剩余集合。
3. **注册校验可耗尽合法的一次性事件迭代器。** `src/codist/drawing_prd.py:191` 先把 `events` 转成列表供 `_check_prd_event` 使用，随后把原迭代器传给 `check_align_tasks`；`src/codist/drawing_prd.py:98` 再转列表时已为空。相同事件用列表能验证，用生成器却会误报缺前版。应在入口只物化一次，并让两项校验及所有 align 任务共享同一快照。
4. **两参查询对纯模块锥不保守。** `src/codist/alignment.py:180` 将 `rem_m` 初始化为空；若锥有模块但无图、无任务，第 181 行不执行，返回空模块，第 193 行还判 cleared。这与“两参返回全锥 pending”的说明不符。若这种形状非法，应明确拒绝；否则无快照时应保留其模块，不得静默清空。

**P3 — 审计记录**
- **C1 仍在。** `src/codist/drawing.py:811` 继续将操作员的 `align` 理由折成 `scope` 或 `None`。兼容旧事件格式可以保留，但该提交参数不能复核操作员实际选择；按上一轮口径计一项 P3。

所示改动路径均在授权写集内；按给定行数，`alignment.py` 为 336/340，`impact_points.py` 为 400/400，`closure.py` 为 1438/1440。计数按独立发现，不重复计入逐项复核表。

P0=0 P1=10 P2=4 P3=1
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
  47: def has_new_align_work(block: Mapping[str, Any] | None, prior_block: Mapping[str, Any] | None, *, is_existing: bool = False, drawing_id: str | None = None) -> bool:
  48:     """校验 ``--reason align`` 必绑定同一已注册图当前注册头、为合法后继版本、引入实质 align 变更且不夹带普通任务增删改或类型切换。"""
  49:     if not (is_existing and isinstance(block, Mapping) and isinstance(prior_block, Mapping)):
  50:         return False
  51:     bid, pid, brev, prev = block.get("drawing_id"), prior_block.get("drawing_id"), block.get("revision"), prior_block.get("revision")
  52:     if not (isinstance(bid, str) and bid and bid == pid and (drawing_id is None or bid == drawing_id) and _is_rev(prev) and _is_rev(brev) and int(brev) == int(prev) + 1):
  53:         return False
  54:     pt = {t["task_id"]: t for t in (prior_block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
  55:     ct = {t["task_id"]: t for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
  56:     has_new = False
  57:     for ot, nt in ((pt.get(tid), ct.get(tid)) for tid in set(pt) | set(ct)):
  58:         if nt is None or (ot is None and nt.get("kind") != "align") or (ot is not None and ot.get("kind") == "align" and nt.get("kind") != "align") or (ot is not None and ot.get("kind") != "align" and not _non_align_edit_ok(ot, nt)):
  59:             return False
  60:         has_new = has_new or (ot is None) or (ot.get("kind") == "align" and _subst(ot) != _subst(nt))
  61:     return has_new
  62: 
  63: def align_claimed_acs(block: Mapping[str, Any] | None) -> set[str]:
  64:     return {a for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and isinstance(tr := t.get("traces"), Mapping) for a in (tr.get("ac_refs") or ()) if isinstance(a, str) and a.strip()} if isinstance(block, Mapping) else set()
  65: def is_existing_drawing(drawing_id: Any, events: Iterable[Mapping[str, Any]] | None) -> bool:
  66:     return bool(isinstance(drawing_id, str) and drawing_id and any(isinstance(ev, Mapping) and ev.get("type") == "drawing.validated" and isinstance(p := ev.get("payload"), Mapping) and p.get("drawing_id") == drawing_id for ev in (events or ())))
  67: 
  68: def drawing_cross_targets(block: Mapping[str, Any] | None) -> tuple[set[str], set[str]]:
  69:     if not isinstance(block, Mapping):
  70:         return set(), set()
  71:     sid = block.get("drawing_id") if isinstance(block.get("drawing_id"), str) else None
  72:     arch = block.get("architecture") if isinstance(block.get("architecture"), Mapping) else {}
  73:     ref_d = {tid for ep in (arch.get("entrypoints") or ()) if isinstance(ep, Mapping) and isinstance(ref := ep.get("ref"), Mapping) and isinstance(tid := ref.get("drawing_id"), str) and tid and tid != sid}
  74:     deps = [p for t in (block.get("tasks") or ()) if isinstance(t, Mapping) for d in (t.get("depends_on") or ()) if (p := drawing_schema.dependency_ref(d)) is not None and p[0] is not None and p[0] != sid]
  75:     return ref_d | {p[0] for p in deps}, {f"{p[0]}/{p[1]}" for p in deps}
  76: 
  77: def _doc_modules(doc: Mapping[str, Any] | None) -> set[str] | None:
  78:     return {m["id"] for m in mods if isinstance(m, Mapping) and isinstance(m.get("id"), str) and m["id"]} if isinstance(doc, Mapping) and isinstance(arch := doc.get("architecture"), Mapping) and isinstance(mods := arch.get("modules"), list) else None
  79: def _mod_path_map(doc: Mapping[str, Any] | None) -> dict[str, set[str]]:
  80:     mods = doc["architecture"].get("modules") if isinstance(doc, Mapping) and isinstance(doc.get("architecture"), Mapping) else ()
  81:     out: dict[str, set[str]] = {}
  82:     for m in (m for m in (mods or ()) if isinstance(m, Mapping) and isinstance(m.get("id"), str) and m["id"].strip()):
  83:         mid, pp = m["id"].strip(), m.get("path_prefix")
  84:         out.setdefault(mid, set()).update({f"src/codist/{mid}.py"} if pp is None else ({pp} if (is_safe_rel_path(pp) or (isinstance(pp, str) and pp.endswith("/") and is_safe_rel_path(pp[:-1]))) else ()))
  85:     return out
  86: def _task_mod_ids(task: Mapping[str, Any]) -> set[str]:
  87:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
  88:     dls = [dl for dl in (task.get("deliverables") or ()) if isinstance(dl, Mapping)]
  89:     return ({i.split("#", 1)[0] for i in (decl.get("authority_of") or ()) if isinstance(i, str) and "#" in i} | {n[11:-3] for dl in dls if (n := str(dl.get("name") or "")).startswith("src/codist/") and n.endswith(".py")} | {p["ref"].split("#", 1)[0] for dl in dls for p in (dl.get("produces") or ()) if isinstance(p, Mapping) and isinstance(p.get("ref"), str) and "#" in p["ref"]})
  90: def _pdoc_ref_paths(pdoc: Mapping[str, Any] | None, ref_r: set[str], ref_a: set[str]) -> set[str]:
  91:     if not isinstance(pdoc, Mapping):
  92:         return set()
  93:     pmap = _mod_path_map(pdoc)
  94:     t_mods = set().union(*(_task_mod_ids(t) for t in (pdoc.get("tasks") or ()) if isinstance(t, Mapping) and ((_task_refs(t)[0] & ref_r) or (_task_refs(t)[1] & ref_a)))) if pdoc.get("tasks") else set()
  95:     chosen = (t_mods & set(pmap)) or t_mods
  96:     return set().union(*(pmap[m] if m in pmap else {f"src/codist/{m}.py"} for m in chosen)) if chosen else (set(next(iter(pmap.values()))) if len(pmap) == 1 else set())
  97: def _path_matches_target(p: str, tp: str) -> bool:
  98:     return p.startswith(tp) if tp.endswith("/") else (p == tp or ("." not in tp.rsplit("/", 1)[-1] and p.startswith(tp + "/")))
  99: def _task_retires_target(task: Mapping[str, Any], target_paths: set[str]) -> bool:
 100:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
 101:     return bool(target_paths) and any(isinstance(i, Mapping) and i.get("kind") in ("absent_symbol", "absent_literal", "absent_file") and isinstance(p := i.get("path"), str) and any(_path_matches_target(p, tp) for tp in target_paths) for i in (decl.get("retires") if isinstance(decl.get("retires"), list) else ()))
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
 114: def pending(cone: Mapping[str, Any], events: Iterable[Mapping[str, Any]] | None, drawings: Mapping[str, Mapping[str, Any]] | None = None, *, pinned_drawings: Mapping[str, Mapping[str, Any]] | None = None, drawing_revs: Mapping[tuple[str, int], Mapping[str, Any]] | None = None) -> dict[str, list[str]]:
 115:     """计算锥内待对齐集合；支持两参设计契约（无快照或任一快照缺失均 fail-closed），受理门槛绑定任务实质内容最后变更时间。"""
 116:     docs, pdocs, rev_docs = (drawings or {}), (pinned_drawings or {}), (drawing_revs or {})
 117:     fo, so = (cone.get(k) if isinstance(cone.get(k), Mapping) else {} for k in ("first_order", "second_order"))
 118:     fo_d, so_d, fo_t, so_t = (set(_str_list(d.get(k))) for d, k in ((fo, "drawings"), (so, "drawings"), (fo, "tasks"), (so, "tasks")))
 119:     fo_m, so_m, fo_r, fo_a = (set(_str_list(d.get(k))) for d, k in ((fo, "modules"), (so, "modules"), (fo, "reqs"), (fo, "acs")))
 120:     cone_d, cone_t, cone_m = fo_d | so_d, fo_t | so_t, fo_m | so_m
 121:     cone_seq = cone.get("ledger_seq") if _is_rev(cone.get("ledger_seq")) else None
 122:     pinned_revs: dict[str, int] = {}
 123:     for e in (e for e in (cone.get("inputs") or ()) if isinstance(e, Mapping) and e.get("kind") == "drawing" and isinstance(e.get("id"), str) and _is_rev(e.get("rev"))):
 124:         pinned_revs[e["id"]] = max(pinned_revs.get(e["id"], 0), int(e["rev"]))
 125:     head_prd_rev = max((int(e["rev"]) for e in (cone.get("inputs") or ()) if isinstance(e, Mapping) and e.get("kind") == "prd" and _is_rev(e.get("rev"))), default=0)
 126:     post_revs, latest_post_rev, accepted = {}, {}, {}
 127:     for idx, ev in enumerate(ev for ev in (events or ()) if isinstance(ev, Mapping) and isinstance(ev.get("payload"), Mapping)):
 128:         etype, p, order = ev.get("type"), ev["payload"], (int(ev["seq"]) if _is_rev(ev.get("seq")) else idx)
 129:         if etype == "drawing.validated" and isinstance(did := p.get("drawing_id"), str) and _is_rev(rev := p.get("revision")):
 130:             after = (order > cone_seq) if cone_seq is not None else (int(rev) > pinned_revs.get(did, 0))
 131:             prd_rev = p.get("prd").get("rev") if isinstance(p.get("prd"), Mapping) else None
 132:             if after and not (head_prd_rev > 0 and (not _is_rev(prd_rev) or int(prd_rev) < head_prd_rev)):
 133:                 latest_post_rev[did] = max(latest_post_rev.get(did, 0), int(rev))
 134:                 post_revs.setdefault(did, []).append((order, int(rev)))
 135:         elif etype == "task.accepted" and isinstance(tid := p.get("task_id"), str) and tid.strip():
 136:             did = p.get("drawing_id") if isinstance(p.get("drawing_id"), str) and p.get("drawing_id") else None
 137:             if did is None and "/" in tid:
 138:                 did, tid = tid.split("/", 1)
 139:             if did is not None:
 140:                 accepted.setdefault(did, set()).add((order, tid))
 141:     aligned_d: set[str] = set()
 142:     for did in sorted(cone_d):
 143:         doc, pdoc = docs.get(did), pdocs.get(did)
 144:         d_prd = doc.get("prd").get("rev") if isinstance(doc, Mapping) and isinstance(doc.get("prd"), Mapping) else None
 145:         if not isinstance(doc, Mapping) or doc.get("revision") != latest_post_rev.get(did) or (did in pinned_revs and not isinstance(pdoc, Mapping)) or (head_prd_rev > 0 and (not _is_rev(d_prd) or int(d_prd) < head_prd_rev)):
 146:             continue
 147:         base_t = {t["task_id"]: t for t in (pdoc.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)} if isinstance(pdoc, Mapping) else {}
 148:         prev_sub, changed_at, missing_hist, revs_seq = {tid: _subst(t) for tid, t in base_t.items() if t.get("kind") == "align"}, {}, False, sorted(post_revs.get(did, ()))
 149:         for ord_k, rev_k in revs_seq:
 150:             rdoc = doc if rev_k == doc.get("revision") else rev_docs.get((did, rev_k))
 151:             if not isinstance(rdoc, Mapping):
 152:                 missing_hist = True
 153:                 continue
 154:             for t in (t for t in (rdoc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and isinstance(t.get("task_id"), str)):
 155:                 tid, s = t["task_id"], _subst(t)
 156:                 if not (tid in base_t and base_t[tid].get("kind") != "align") and prev_sub.get(tid) != s:
 157:                     changed_at[tid], prev_sub[tid] = ord_k, s
 158:         if missing_hist and revs_seq:
 159:             changed_at = {tid: revs_seq[-1][0] for tid in changed_at}
 160:         align_tasks = [t for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and t.get("task_id") in changed_at]
 161:         doc_r, doc_a = _drawing_refs(doc)
 162:         if did in fo_d:
 163:             pr, pa = _drawing_refs(pdoc) if isinstance(pdoc, Mapping) else (set(), set())
 164:             need_r, need_a = (doc_r | pr) & fo_r, (doc_a | pa) & fo_a
 165:             if (fo_r or fo_a) and not (need_r or need_a):
 166:                 continue
 167:         else:
 168:             so_tids = {t.split("/", 1)[1] for t in so_t if t.startswith(f"{did}/")}
 169:             so_ts = [t for src in (doc, pdoc) if isinstance(src, Mapping) for t in (src.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") in so_tids]
 170:             if so_tids and not so_ts:
 171:                 continue
 172:             need_r, need_a = (set().union(*(_task_refs(t)[0] for t in so_ts)) if so_ts else set()), (set().union(*(_task_refs(t)[1] for t in so_ts)) if so_ts else set())
 173:         del_paths = _pdoc_ref_paths(pdoc, need_r - doc_r, need_a - doc_a) if ((need_r - doc_r) or (need_a - doc_a)) else set()
 174:         rel = [t for t in align_tasks if (_task_refs(t)[0] & need_r) or (_task_refs(t)[1] & need_a) or (del_paths and _task_retires_target(t, del_paths))] if (need_r or need_a) else align_tasks
 175:         acc = accepted.get(did, set())
 176:         if not (rel and all(any(o >= changed_at[t["task_id"]] and (cone_seq is None or o > cone_seq) for o, at in acc if at == t["task_id"]) for t in rel)):
 177:             continue
 178:         miss_r, miss_a = need_r - set().union(*(_task_refs(t)[0] for t in rel)), need_a - set().union(*(_task_refs(t)[1] for t in rel))
 179:         if not (miss_r or miss_a) or (not ((miss_r & doc_r) or (miss_a & doc_a)) and all(any(_task_retires_target(t, _pdoc_ref_paths(pdoc, {r}, set())) for t in rel) for r in miss_r) and all(any(_task_retires_target(t, _pdoc_ref_paths(pdoc, set(), {a})) for t in rel) for a in miss_a)):
 180:             aligned_d.add(did)
 181:     rem_d, rem_t, rem_m = cone_d - aligned_d, {t for t in cone_t if t.split("/", 1)[0] not in aligned_d}, set()
 182:     if rem_d or rem_t:
 183:         rem_pairs = [(_doc_modules(docs.get(d)), _doc_modules(pdocs.get(d)) if d in pinned_revs else set()) for d in rem_d]
 184:         if all(lm is not None and pm is not None for lm, pm in rem_pairs):
 185:             rem_m |= (fo_m if (not fo_d or (fo_d & rem_d) or (not rem_d and (fo_t & rem_t))) else set()) | (so_m if (not so_d or (so_d & rem_d) or (not rem_d and (so_t & rem_t))) else set())
 186:             al_m = set().union(*(m for d in aligned_d for m in (_doc_modules(docs.get(d)), _doc_modules(pdocs.get(d))) if m is not None)) if aligned_d else set()
 187:             rm_m = set().union(*(lm | pm for lm, pm in rem_pairs if lm is not None and pm is not None)) if rem_pairs else set()
 188:             rem_m = (rem_m - (al_m - rm_m)) | (cone_m & rm_m)
 189:         else:
 190:             rem_m = set(cone_m)
 191:     elif cone_m and not aligned_d:
 192:         rem_m = set(cone_m)
 193:     return {"drawings": sorted(rem_d), "tasks": sorted(rem_t), "modules": sorted(rem_m), "reqs": sorted(fo_r), "acs": sorted(fo_a), "aligned_drawings": sorted(cone_d & aligned_d)}
 194: 
 195: def is_cleared(cone: Mapping[str, Any], pend: Mapping[str, Any]) -> bool:
 196:     return isinstance(cone, Mapping) and cone.get("status") == "complete" and not (pend.get("drawings") or ()) and not (pend.get("tasks") or ()) and not (pend.get("modules") or ())
 197: def dispatch_conflicts(pend: Mapping[str, Any], *, drawing_id: str | None = None, task: str | None = None, modules: Iterable[str] | None = ()) -> list[str]:
 198:     p_d, p_t, p_m = set(pend.get("drawings") or ()), set(pend.get("tasks") or ()), set(pend.get("modules") or ())
 199:     if not (p_d or p_t or p_m):
 200:         return []
 201:     if drawing_id is None:
 202:         return ["派工目标无法定位图纸，且存在待对齐集合（fail-closed）"]
 203:     reasons = ([f"图纸 {drawing_id} 仍在待对齐集合中，请先完成 kind:align 任务"] if drawing_id in p_d else []) + ([f"任务 {task} 仍在待对齐集合中"] if (task is not None and task in p_t) else [])
 204:     if modules is None:
 205:         reasons.append(f"读不到 {drawing_id} 声明的模块集合，无法证明与待对齐模块无交集")
 206:     elif touched := sorted(set(modules) & p_m):
 207:         reasons.append(f"目标引用了待对齐模块 {touched}")
 208:     return reasons
 209: 
 210: def check_drawing_policy(block: Mapping[str, Any] | None, cone: Mapping[str, Any], pend: Mapping[str, Any], *, reason: str | None = None, is_existing: bool = False, drawing_id: str | None = None, modules: Iterable[str] | None = (), prior_block: Mapping[str, Any] | None = None) -> list[dict[str, str]]:
 211:     """记录后图纸注册策略（设计 §3 T4 第 3 条）：区分锥内图 / 新 drawing_id / 既有图新版本。"""
 212:     del cone
 213:     did = block.get("drawing_id") if isinstance(block, Mapping) and isinstance(block.get("drawing_id"), str) else drawing_id
 214:     if reason == "align":
 215:         return [] if has_new_align_work(block, prior_block, is_existing=is_existing, drawing_id=drawing_id) else [drawing_finding(CODE_ALIGN_REQUIRED, "/tasks", "drawing amend --reason align 必绑定同一已注册图当前注册头、引入实质 align 变更且不夹带普通任务增删改")]
 216:     p_d, p_t, p_m = set(pend.get("drawings") or ()), set(pend.get("tasks") or ()), set(pend.get("modules") or ())
 217:     if did is not None and did in p_d:
 218:         return [drawing_finding(CODE_ALIGN_REQUIRED, "/drawing_id", f"锥内图纸 {did} 的新版本只能经 drawing amend --reason align 注册")]
 219:     if block is None and (p_d or p_t):
 220:         return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture", f"缺少候选图纸 {did or ''} 内容，无法证明不跨图依赖或引用待对齐集合")]
 221:     ref_d, ref_t = drawing_cross_targets(block)
 222:     if dep_hits := sorted((ref_d & p_d) | (ref_t & p_t)):
 223:         return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture", f"跨图依赖或入口引用指向待对齐集合 {dep_hits}，须待被依赖方对齐完成后再注册")]
 224:     if not (is_existing or (isinstance(block, Mapping) and _is_rev(block.get("revision")) and int(block["revision"]) >= 2)):
 225:         return []
 226:     if pend.get("reqs") or pend.get("acs"):
 227:         if block is None or prior_block is None:
 228:             return [drawing_finding(CODE_ALIGN_REQUIRED, "/revision" if block is not None else "/scope", f"缺少既有图纸 {did or ''} 候选块或可信上一版注册文档，无法证明未增改或删除锥覆盖条款")]
 229:         cand_r, cand_a = _changed_drawing_refs(block, prior_block)
 230:         if touched := sorted((cand_r & set(pend.get("reqs") or ())) | (cand_a & set(pend.get("acs") or ()))):
 231:             return [drawing_finding(CODE_ALIGN_REQUIRED, "/scope", f"既有图纸 {did or ''} 新版本涉及锥覆盖条款 {touched}，必须走 drawing amend --reason align 并落 impact@2")]
 232:     if p_m and (modules is None or (hit_m := sorted(set(modules) & p_m))):
 233:         return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture/modules", "读不到模块集合，无法证明与待对齐模块无交集" if modules is None else f"既有图纸 {did or ''} 涉及待对齐模块 {hit_m}，必须走 drawing amend --reason align")]
 234:     return []
 235: 
 236: def validate_retires(task: Mapping[str, Any], path: str = "/declarations/retires") -> list[dict[str, str]]:
 237:     """校验 ``kind: "align"`` 的 ``declarations.retires[]`` 四谓词闭集与形状。"""
 238:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
 239:     if "retires" not in decl:
 240:         return [drawing_finding(CODE_RETIRE_REQUIRED, path, "kind:\"align\" 任务必须声明非空 declarations.retires[]")] if task.get("kind") == "align" else []
 241:     raw = decl.get("retires")
 242:     if not isinstance(raw, list) or not raw:
 243:         return [drawing_finding(CODE_RETIRE_REQUIRED, path, "declarations.retires 必须是非空对象数组")]
 244:     out: list[dict[str, str]] = []
 245:     for idx, it in enumerate(raw):
 246:         sub = f"{path}/{idx}"
 247:         if not isinstance(it, Mapping):
 248:             out.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "retires 条目必须是对象"))
 249:         elif not isinstance(k := it.get("kind"), str) or k not in RETIRE_KINDS:
 250:             out.append(drawing_finding(CODE_RETIRE_REQUIRED, f"{sub}/kind", f"retires 谓词只允许 {sorted(RETIRE_KINDS)}，实际 {it.get('kind')!r}"))
 251:         elif (k == "absent_symbol" and not (set(it) == {"kind", "path", "symbol"} and is_safe_rel_path(it.get("path")) and isinstance(it.get("symbol"), str) and _SYMBOL_RE.fullmatch(it["symbol"]) is not None)) or (k == "absent_literal" and not (set(it) == {"kind", "path", "literal"} and is_safe_rel_path(it.get("path")) and isinstance(lit := it.get("literal"), str) and len(lit) >= 3 and lit.strip())) or (k == "absent_file" and not (set(it) == {"kind", "path"} and is_safe_rel_path(it.get("path")))) or (k == "additive_only" and set(it) != {"kind"}):
 252:             out.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, f"{k} 谓词字段缺失、多余或格式非法"))
 253:     return out
 254: 
 255: def has_additive_only(task: Mapping[str, Any]) -> bool:
 256:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
 257:     return isinstance(raw := decl.get("retires"), list) and any(isinstance(i, Mapping) and i.get("kind") == "additive_only" for i in raw)
 258: def _is_cases_append_only(old_ac: Mapping[str, Any], new_ac: Mapping[str, Any]) -> bool:
 259:     ov, nv = old_ac.get("verify"), new_ac.get("verify")
 260:     if canonical_bytes({k: v for k, v in old_ac.items() if k != "verify"}) != canonical_bytes({k: v for k, v in new_ac.items() if k != "verify"}) or not (isinstance(ov, Mapping) and isinstance(nv, Mapping) and ov.get("kind") == "cases" and nv.get("kind") == "cases") or canonical_bytes({k: v for k, v in ov.items() if k != "cases"}) != canonical_bytes({k: v for k, v in nv.items() if k != "cases"}):
 261:         return False
 262:     oc, nc = ov.get("cases"), nv.get("cases")
 263:     return isinstance(oc, list) and isinstance(nc, list) and len(nc) >= len(oc) and canonical_bytes(nc[:len(oc)]) == canonical_bytes(oc)
 264: 
 265: def is_additive_only(prev_prd: Mapping[str, Any], curr_prd: Mapping[str, Any], req_refs: Iterable[str], ac_refs: Iterable[str]) -> tuple[bool, list[str]]:
 266:     r_list, a_list = _str_list(req_refs), _str_list(ac_refs)
 267:     if not r_list and not a_list:
 268:         return False, ["align 任务未认领任何 REQ/AC，无法证明 additive_only"]
 269:     if slice_digest.verify_upstream_pin("prd", prev_prd, curr_prd, {"req_refs": r_list, "ac_refs": a_list}).equivalent:
 270:         return True, []
 271:     old_r, new_r = slice_digest._keyed(prev_prd.get("requirements"), "req_id"), slice_digest._keyed(curr_prd.get("requirements"), "req_id")
 272:     old_a, new_a = slice_digest._keyed(prev_prd.get("acceptance"), "ac_id"), slice_digest._keyed(curr_prd.get("acceptance"), "ac_id")
 273:     old_g, new_g = slice_digest._glossary_terms(prev_prd.get("glossary")), slice_digest._glossary_terms(curr_prd.get("glossary"))
 274:     reasons, check_acs = [], set(a_list)
 275:     for rid in (r for r in r_list if r in old_r):
 276:         if rid not in new_r:
 277:             reasons.append(f"既有需求 {rid} 被删除")
 278:             continue
 279:         o_req, n_req = old_r[rid], new_r[rid]
 280:         ov, nv = o_req.get("acceptance") or [], n_req.get("acceptance") or []
 281:         if canonical_bytes({k: v for k, v in o_req.items() if k != "acceptance"}) != canonical_bytes({k: v for k, v in n_req.items() if k != "acceptance"}):
 282:             reasons.append(f"既有需求 {rid} 正文或元信息被修改")
 283:         if not (isinstance(ov, list) and isinstance(nv, list) and len(nv) >= len(ov) and canonical_bytes(nv[:len(ov)]) == canonical_bytes(ov) and all(isinstance(x, str) and x not in old_a and x in new_a for x in nv[len(ov):])):
 284:             reasons.append(f"既有需求 {rid} 的 acceptance 修改/删除了既有项或关联了已存在的 AC")
 285:         stmt = o_req.get("statement") if isinstance(o_req.get("statement"), str) else ""
 286:         reasons.extend(f"既有需求 {rid} 引用的术语 {term} 被修改或删除" for term, o_val in sorted(old_g.items()) if term in stmt and new_g.get(term) != o_val)
 287:         check_acs.update(a for a in ov if isinstance(a, str))
 288:     for aid in (a for a in sorted(check_acs) if a in old_a):
 289:         if aid not in new_a:
 290:             reasons.append(f"既有验收 {aid} 被删除")
 291:         elif canonical_bytes(old_a[aid]) != canonical_bytes(new_a[aid]) and not _is_cases_append_only(old_a[aid], new_a[aid]):
 292:             reasons.append(f"既有验收 {aid} 被修改（非 cases 末尾纯追加）")
 293:     return not reasons, reasons
 294: 
 295: def _attr_chain(node: ast.AST | None) -> tuple[str, ...] | None:
 296:     return (node.id,) if isinstance(node, ast.Name) else ((*base, node.attr) if isinstance(node, ast.Attribute) and (base := _attr_chain(node.value)) is not None else None)
 297: def _target_binds(node: ast.AST | None, parts: tuple[str, ...]) -> bool:
 298:     return _attr_chain(node) == parts or (isinstance(node, (ast.Tuple, ast.List)) and any(_target_binds(e, parts) for e in node.elts)) or (isinstance(node, ast.Starred) and _target_binds(node.value, parts))
 299: def _header_exprs(node: ast.AST) -> list[ast.AST]:
 300:     if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
 301:         a = node.args
 302:         ann = [x.annotation for x in (*a.posonlyargs, *a.args, *a.kwonlyargs, *((a.vararg,) if a.vararg else ()), *((a.kwarg,) if a.kwarg else ())) if x.annotation is not None]
 303:         return [*node.decorator_list, *a.defaults, *(d for d in a.kw_defaults if d is not None), *ann, *((node.returns,) if node.returns is not None else ()), *getattr(node, "type_params", ())]
 304:     return [*node.args.defaults, *(d for d in node.args.kw_defaults if d is not None)] if isinstance(node, ast.Lambda) else ([*node.decorator_list, *node.bases, *node.keywords, *getattr(node, "type_params", ())] if isinstance(node, ast.ClassDef) else [])
 305: 
 306: def _same_scope_walrus(nodes: Sequence[ast.AST], name: str) -> bool:
 307:     stack = list(nodes)
 308:     while stack:
 309:         cur = stack.pop()
 310:         if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
 311:             stack.extend(_header_exprs(cur))
 312:         elif isinstance(cur, ast.NamedExpr) and isinstance(cur.target, ast.Name) and cur.target.id == name:
 313:             return True
 314:         else:
 315:             stack.extend(ast.iter_child_nodes(cur))
 316:     return False
 317: 
 318: def _body_has_parts(stmts: Sequence[ast.stmt], parts: tuple[str, ...]) -> bool:
 319:     head, rest, queue = parts[0], parts[1:], list(stmts)
 320:     while queue:
 321:         n = queue.pop(0)
 322:         if isinstance(n, ast.ClassDef) and n.name == head and (not rest or _body_has_parts(n.body, rest)):
 323:             return True
 324:         queue.extend((*n.body, *n.orelse) if isinstance(n, (ast.If, ast.While, ast.For, ast.AsyncFor)) else n.body if isinstance(n, (ast.With, ast.AsyncWith)) else (*n.body, *n.orelse, *n.finalbody, *(s for h in n.handlers for s in h.body)) if isinstance(n, (ast.Try, ast.TryStar)) else [s for c in n.cases for s in c.body] if isinstance(n, ast.Match) else ())
 325:         if (isinstance(n, (ast.For, ast.AsyncFor)) and _target_binds(n.target, parts)) or (isinstance(n, (ast.With, ast.AsyncWith)) and any(_target_binds(it.optional_vars, parts) for it in n.items)) or (isinstance(n, ast.Assign) and any(_target_binds(t, parts) for t in n.targets)) or (isinstance(n, (ast.AnnAssign, ast.AugAssign)) and _target_binds(n.target, parts)):
 326:             return True
 327:         if not rest and ((isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == head) or (isinstance(n, ast.TypeAlias) and n.name.id == head) or (isinstance(n, (ast.Try, ast.TryStar)) and any(h.name == head for h in n.handlers)) or (isinstance(n, ast.Match) and any((isinstance(p, (ast.MatchAs, ast.MatchStar)) and p.name == head) or (isinstance(p, ast.MatchMapping) and p.rest == head) for c in n.cases for p in ast.walk(c.pattern))) or (isinstance(n, (ast.Import, ast.ImportFrom)) and any((a.asname or a.name.split(".", 1)[0]) == head for a in n.names)) or _same_scope_walrus(_header_exprs(n) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else [n], head)):
 328:             return True
 329:     return False
 330: 
 331: def ast_has_symbol(source_text: str, symbol: str) -> bool:
 332:     """用 AST 检查源码中是否仍存在指定顶层或点分符号（语法错直接上抛以 fail-closed）。"""
 333:     return _body_has_parts(ast.parse(source_text).body, tuple(symbol.split(".")))
 334: 
 335: __all__ = [
 336:     "CODE_ALIGN_REQUIRED", "CODE_RETIRE_REQUIRED", "RETIRE_KINDS", "align_claimed_acs", "ast_has_symbol",
 337:     "check_drawing_policy", "dispatch_conflicts", "drawing_cross_targets", "has_additive_only", "has_align_task",
 338:     "has_new_align_work", "is_additive_only", "is_cleared", "is_existing_drawing", "is_safe_rel_path", "pending", "validate_retires",
 339: ]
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
 349:     pinned_drawings: Mapping[str, Mapping[str, Any]] | None = None, drawing_revs: Mapping[tuple[str, int], Mapping[str, Any]] | None = None, grant_lookup: Callable[..., dict[str, Any] | None] = grant_allows,
 350: ) -> tuple[list[dict[str, str]], dict[str, Any] | None] | None:
 351:     """M7B T4 对齐流局部隔离与收敛动作放行（纯领域判定，返回 None 表示沿用旧 @1 路径）。"""
 352:     state, wanted = decision["state"], milestone_context(milestone, milestones)
 353:     if state.get("bootstrap"):
 354:         return None
 355:     if is_converging_action(point, reason=reason, task_kind=task_kind):
 356:         if point == "drawing_register" and not alignment.has_new_align_work(block, prior_block, is_existing=alignment.is_existing_drawing(drawing_id, events), drawing_id=drawing_id):
 357:             return [mk_finding(CODE_ALIGN_REQUIRED, "/tasks", "drawing amend --reason align 须绑定同一已注册图当前注册头、引入实质 align 变更且不夹带普通任务增删改")], None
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
 375:     pend = alignment.pending(cone, events, cone_drawings or {}, pinned_drawings=pinned_drawings, drawing_revs=drawing_revs)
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

### `src/codist/arch_impact.py` (L1250–1370)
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
1277: _UNSET: Any = object()
1278: 
1279: 
1280: def _registered_task_kind(doc: Mapping[str, Any] | None, drawing_id: str | None, task: str | None) -> str | None:
1281:     if doc is None or not drawing_id or not task or "/" not in task or task.split("/", 1)[0] != drawing_id:
1282:         return None
1283:     tid = task.split("/", 1)[1]
1284:     return next((t.get("kind") for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") == tid and isinstance(t.get("kind"), str)), None)
1285: 
1286: 
1287: def _cone_drawing_docs(root: str | Path, events: Iterable[Mapping[str, Any]], state: Mapping[str, Any]) -> tuple[dict[str, Mapping[str, Any]], dict[str, Mapping[str, Any]], dict[tuple[str, int], Mapping[str, Any]]]:
1288:     rec = state.get("record") if isinstance(state.get("record"), Mapping) else {}
1289:     cone = rec.get("cone") if rec.get("schema") == SCHEMA_V2 and isinstance(rec.get("cone"), Mapping) else {}
1290:     if state.get("missing") or state.get("problems") or state.get("v2_blocked") or cone.get("status") != "complete":
1291:         return {}, {}, {}
1292:     dids = {d for sec in ("first_order", "second_order") if isinstance(sv := cone.get(sec), Mapping) and isinstance(ds := sv.get("drawings"), list) for d in ds if isinstance(d, str)}
1293:     pin_revs = {e["id"]: max(0, int(e["rev"])) for e in (cone.get("inputs") or ()) if isinstance(e, Mapping) and e.get("kind") == "drawing" and isinstance(e.get("id"), str) and _is_int(e.get("rev"))}
1294:     latest_docs = {did: doc for did in sorted(dids) if (doc := _registered_drawing_doc(root, events, did)) is not None}
1295:     pinned_docs = {did: pdoc for did in sorted(dids) if (pr := pin_revs.get(did)) and (pdoc := _registered_drawing_doc(root, events, did, max_rev=pr)) is not None and pdoc.get("revision") == pr}
1296:     all_revs = {(p["drawing_id"], int(p["revision"])) for ev in events if isinstance(ev, Mapping) and ev.get("type") == "drawing.validated" and isinstance(p := ev.get("payload"), Mapping) and p.get("drawing_id") in dids and _is_int(p.get("revision"))}
1297:     rev_docs = {(did, rev): rdoc for did, rev in sorted(all_revs) if (rdoc := _registered_drawing_doc(root, events, did, max_rev=rev)) is not None and rdoc.get("revision") == rev}
1298:     return latest_docs, pinned_docs, rev_docs
1299: 
1300: 
1301: def point_verdict(
1302:     root: str | Path, point: str, *, events: Iterable[Mapping[str, Any]] | None = None,
1303:     prd_id: str = _DEFAULT_PRD, prd_rev: int | None = None, arch_id: str = _DEFAULT_ARCH,
1304:     arch_rev: int | None = None, modules: Any = _UNSET, drawing_id: str | None = None,
1305:     drawing_closed: bool = False, milestone: str | None = None, milestones: Iterable[str] | None = None,
1306:     task: str | None = None, now: str | None = None, reason: str | None = None,
1307:     task_kind: str | None = None, block: Mapping[str, Any] | None = None,
1308: ) -> dict[str, Any]:
1309:     """一个阻塞点的**唯一**判定：``hold``（findings）+ ``gate``（被什么放行）。"""
1310:     if point not in POINTS:
1311:         raise ValueError(f"未知阻塞点：{point}（闭集 {list(POINTS)}）")
1312:     if events is None:
1313:         from .ledger_store import Ledger as _Ledger
1314:         events = list(_Ledger(root).verified_events())
1315:     else:
1316:         events = list(events)
1317:     wanted = _milestone_context(milestone, milestones)
1318:     if adoption_seq(events) is None:
1319:         return {"hold": [], "gate": {"kind": "bootstrap"}, "grant": None, "level": None, "milestones": wanted}
1320:     decision = evaluate_state(root, events, prd_id=prd_id, prd_rev=prd_rev, arch_id=arch_id, arch_rev=arch_rev, now=now)
1321:     if decision is None:
1322:         return {"hold": [finding("E_IMPACT_HOLD", "/", "拿不到当前 (prd, arch) 对：影响面无法判定，按阻塞处理")], "gate": None, "grant": None, "level": None, "milestones": wanted}
1323:     if point == "drawing_register" and reason is None and block is None:
1324:         ctx_r, ctx_b = _DRAWING_CTX.get()
1325:         if isinstance(ctx_b, Mapping) and (drawing_id is None or ctx_b.get("drawing_id") == drawing_id):
1326:             reason, block = ctx_r, ctx_b
1327:     align_mods = () if modules is _UNSET else modules
1328:     if point == "dispatch_request":
1329:         reg_doc = _registered_drawing_doc(root, events, drawing_id) if drawing_id else None
1330:         task_kind = _registered_task_kind(reg_doc, drawing_id, task)
1331:         if modules is _UNSET:
1332:             align_mods = sorted(reg_m) if (reg_m := _alignment._doc_modules(reg_doc)) is not None else None
1333:     elif point == "drawing_register" and modules is _UNSET:
1334:         align_mods = sorted(blk_m) if (blk_m := _alignment._doc_modules(block)) is not None else None
1335:     prior_max = None if reason == "align" else (int(block["revision"]) - 1 if isinstance(block, Mapping) and _is_int(block.get("revision")) else None)
1336:     prior_doc = _registered_drawing_doc(root, events, drawing_id, max_rev=prior_max) if (point == "drawing_register" and drawing_id) else None
1337:     latest_docs, pinned_docs, rev_docs = _cone_drawing_docs(root, events, decision["state"])
1338:     if (aligned := _alignment_gate(decision, point, events, modules=align_mods, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, reason=reason, task_kind=task_kind, block=block, prior_block=prior_doc, cone_drawings=latest_docs, pinned_drawings=pinned_docs, drawing_revs=rev_docs, grant_lookup=grant_allows)) is not None:
1339:         a_hold, a_gate = aligned
1340:         grant = grant_allows(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted) if not a_hold else None
1341:         return {"hold": a_hold + (list(decision["grant_findings"]) if a_hold and point != "milestone_confirm" and not _cone_block_findings(decision["state"], point) and not decision["state"].get("v2_blocked") else []), "gate": a_gate, "grant": grant, "level": decision["state"]["level"], "milestones": wanted}
1342:     why = _point_hold(decision, point, modules=() if modules is _UNSET else modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, grant_lookup=grant_allows)
1343:     level = decision["state"]["level"]
1344:     grant = grant_allows(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted) if (why is None and level != "none" and not decision["state"].get("bootstrap")) else None
1345:     gate = _gate_of(decision, point, why is None, grant=grant, drawing_closed=drawing_closed, wanted=wanted)
1346:     hold: list[dict[str, str]] = []
1347:     if why is not None:
1348:         hold.append(finding("E_IMPACT_HOLD", f"/{point}", f"{pair_key(decision['pair'])} 的影响面是 {level}：{why}"))
1349:         hold.extend(_grant_miss_findings(root, wanted=wanted, task=task, drawing_id=drawing_id, now=now) if point == "milestone_confirm" else decision["grant_findings"])
1350:     return {"hold": hold, "gate": gate, "grant": grant, "level": level, "milestones": wanted}
1351: 
1352: 
1353: def check_hold(
1354:     root: str | Path, point: str, *, events: Iterable[Mapping[str, Any]] | None = None,
1355:     prd_id: str = _DEFAULT_PRD, prd_rev: int | None = None, arch_id: str = _DEFAULT_ARCH,
1356:     arch_rev: int | None = None, modules: Any = _UNSET, drawing_id: str | None = None,
1357:     drawing_closed: bool = False, milestone: str | None = None, milestones: Iterable[str] | None = None,
1358:     task: str | None = None, now: str | None = None, reason: str | None = None,
1359:     task_kind: str | None = None, block: Mapping[str, Any] | None = None,
1360: ) -> list[dict[str, str]]:
1361:     """阻塞点判定：返回 block findings 或空列表（与 ``impact status`` 同源）。"""
1362:     return point_verdict(root, point, events=events, prd_id=prd_id, prd_rev=prd_rev, arch_id=arch_id, arch_rev=arch_rev, modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=milestones, task=task, now=now, reason=reason, task_kind=task_kind, block=block)["hold"]
1363: 
1364: 
1365: 
1366: def closed_drawings(events: Iterable[Mapping[str, Any]] | None) -> set[str]:
1367:     """已完工图纸：有 ``drawing.closed`` 且其后没有 ``drawing.reopened``。"""
1368:     state: dict[str, bool] = {}
1369:     for event in events or ():
1370:         if not isinstance(event, Mapping):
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
 913:     if not isinstance(res, Mapping) or res.get("self_skipped"):
 914:         return False
 915:     if kind == "command":
 916:         return res.get("actual_exit") == v.get("expect_exit") and (v.get("expect_code") is None or res.get("actual_code") == v.get("expect_code"))
 917:     if kind == "file":
 918:         return res.get("actual") is True
 919:     if kind == "cases" and not res.get("setup_failed"):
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

### `src/codist/drawing_prd.py` (L80–200)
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
  99:     reg_prd: dict[int, str | None] = {}
 100:     for ev in ev_list:
 101:         if is_dict(ev) and ev.get("type") == "prd.registered" and is_dict(p := ev.get("payload")) and p.get("prd_id") == prd_id and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool) and p["revision"] < curr_rev:
 102:             r = int(p["revision"])
 103:             h = p.get("prd_hash") if is_str(p.get("prd_hash")) and p["prd_hash"] else None
 104:             reg_prd[r] = h if h is not None else reg_prd.get(r)
 105:     prev_rev: int | None = None
 106:     expected_hash: str | None = None
 107:     did, rev = block.get("drawing_id"), block.get("revision")
 108:     if is_str(did) and isinstance(rev, int) and not isinstance(rev, bool) and rev >= 2:
 109:         prior_drw = [
 110:             (int(p["revision"]), int(p["prd"]["rev"]), p["prd"].get("hash"))
 111:             for ev in ev_list
 112:             if is_dict(ev) and ev.get("type") == "drawing.validated" and is_dict(p := ev.get("payload"))
 113:             and p.get("drawing_id") == did and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool) and p["revision"] < rev
 114:             and is_dict(p.get("prd")) and p["prd"].get("id") == prd_id
 115:             and isinstance(p["prd"].get("rev"), int) and not isinstance(p["prd"].get("rev"), bool) and p["prd"]["rev"] < curr_rev
 116:         ]
 117:         if prior_drw:
 118:             _drev, prev_rev, pin_hash = max(prior_drw, key=lambda x: x[0])
 119:             reg_hash = reg_prd.get(prev_rev)
 120:             if reg_hash is not None and is_str(pin_hash) and pin_hash != reg_hash:
 121:                 return None
 122:             expected_hash = reg_hash or (pin_hash if is_str(pin_hash) and pin_hash else None)
 123:     if prev_rev is None:
 124:         if not reg_prd:
 125:             return None
 126:         prev_rev = max(reg_prd)
 127:         expected_hash = reg_prd[prev_rev]
 128:     if not expected_hash:
 129:         return None
 130:     path = Path(artifact_dir) / f"{prd_id}.rev{prev_rev}.json"
 131:     try:
 132:         data = json.loads(path.read_text(encoding="utf-8"))
 133:     except (OSError, UnicodeDecodeError, json.JSONDecodeError):
 134:         return None
 135:     machine = data.get("machine") if isinstance(data, dict) else None
 136:     if not is_dict(machine) or machine.get("prd_id") != prd_id or machine.get("revision") != prev_rev:
 137:         return None
 138:     return machine if prd_hash(machine) == expected_hash else None
 139: 
 140: 
 141: def check_align_tasks(
 142:     block: dict[str, Any],
 143:     prd_block: Any,
 144:     events: Iterable[dict[str, Any]] | None,
 145:     artifact_dir: str | Path | None,
 146:     findings: list[dict[str, str]],
 147: ) -> None:
 148:     """REQ-155：校验 kind:\"align\" 的 declarations.retires[] 与 additive_only 真纯增量。"""
 149:     ev_list = list(events) if events is not None else None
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
 163:             prev_prd = previous_prd_block(block, prd_block, ev_list, artifact_dir)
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
 176:     events: Iterable[dict[str, Any]] | None,
 177:     artifact_dir: str | Path | None,
 178:     prd_entries: Iterable[dict[str, Any]] | None,
 179:     findings: list[dict[str, str]],
 180: ) -> None:
 181:     """PRD 正文 / registry / 账本 / 产物四方交叉核对。"""
 182:     prd = block["prd"]
 183:     prd_id = prd.get("id")
 184:     revision = prd.get("rev")
 185:     wanted = prd.get("hash")
 186:     ev_list = list(events) if events is not None else None
 187:     if is_dict(prd_block):
 188:         _check_prd_document(prd_block, prd_id, revision, wanted, findings)
 189:     if prd_entries is not None:
 190:         _check_prd_registry(list(prd_entries), prd_id, revision, wanted, findings)
 191:     if ev_list is not None:
 192:         _check_prd_event(ev_list, prd_id, revision, wanted, findings)
 193:     if artifact_dir is not None:
 194:         _check_prd_artifact(Path(artifact_dir), prd_id, revision, wanted, findings)
 195:     check_align_tasks(block, prd_block, ev_list, artifact_dir, findings)
 196: 
 197: 
 198: def _check_prd_document(
 199:     prd_block: dict[str, Any],
 200:     prd_id: Any,
```

### `tests/test_alignment_flow.py` (L1330–end)
```python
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
1389:         # r3 P2-2: alpha 归属 pending 的 DRW-0002 须保留，但只属于已对齐图 DRW-0001 旧版的 beta 须释放
1390:         self.assertEqual(p_a7["modules"], ["alpha"])
1391: 
1392:         # B1: 锥前未受理的既有 align 任务 T02，在锥后 rev2 实质修改覆盖 REQ-01+REQ-02 并于 rev2 之后受理 → 可清图
1393:         doc1_mod_t2 = copy.deepcopy(pdoc1)
1394:         doc1_mod_t2["revision"] = 2
1395:         doc1_mod_t2["tasks"][1]["traces"] = {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]}
1396:         ev_b1 = [
1397:             {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01", "T02"]}},
1398:             {"seq": 2, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0002", "revision": 1, "task_ids": ["T01"]}},
1399:             {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T01", "T02"]}},
1400:             {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
1401:         ]
1402:         p_b1 = alignment.pending(cone, ev_b1, {"DRW-0001": doc1_mod_t2, "DRW-0002": pdoc2}, pinned_drawings={"DRW-0001": pdoc1, "DRW-0002": pdoc2})
1403:         self.assertEqual(p_b1["drawings"], ["DRW-0002"])
1404: 
1405:     def test_r2_a3_a4_a5_a6_a8_a9_b2_hardening(self) -> None:
1406:         """r2 A3/A4/A5/A6/A8/A9/B2：cosmetic+夹带改旧任务拒；rev1 冒充 align 拒；函数头海象检出；篡改前版 PRD 拒；block=None 拒；cases self_skipped 拒；符号链接环转 gap。"""
1407:         # A5: 函数默认值 / 装饰器 / 类基类里的海象赋值绑定在当前作用域，必须被 ast_has_symbol 检出；函数体内局部仍隔离
1408:         src_hdr = (
1409:             "def f(x=(hdr_default := 1)):\n    inner_only = 2\n    return x\n"
1410:             "lam = lambda y=(hdr_lambda := 2): y\n"
1411:             "@(hdr_deco := (lambda fn: fn))\ndef g():\n    pass\n"
1412:             "class C((hdr_base := object)):\n    pass\n"
1413:         )
1414:         for sym in ("hdr_default", "hdr_lambda", "hdr_deco", "hdr_base"):
1415:             self.assertTrue(alignment.ast_has_symbol(src_hdr, sym), sym)
1416:         self.assertFalse(alignment.ast_has_symbol(src_hdr, "inner_only"))
1417: 
1418:         # A9: closure._ac_passed 对 cases 顶层或单 case 的 self_skipped 均判 False
1419:         ac_cases = {"ac_id": "AC-01", "verify": {"kind": "cases", "cases": [{"id": "c1", "expect_exit": 0}]}}
1420:         self.assertFalse(closure._ac_passed(ac_cases, {"self_skipped": True, "cases": {"c1": {"actual_exit": 0}}}, root=Path("."), milestone="M1", today=FIXED_DAY))
1421:         self.assertFalse(closure._ac_passed(ac_cases, {"cases": {"c1": {"actual_exit": 0, "self_skipped": True}}}, root=Path("."), milestone="M1", today=FIXED_DAY))
1422:         self.assertTrue(closure._ac_passed(ac_cases, {"cases": {"c1": {"actual_exit": 0}}}, root=Path("."), milestone="M1", today=FIXED_DAY))
1423: 
1424:         # B2: 符号链接环（Path.resolve 抛 RuntimeError）转为 E_ALIGN_RETIRE_REQUIRED gap，不崩
1425:         with tempfile.TemporaryDirectory() as tmp:
1426:             base = Path(tmp).resolve()
1427:             raw_loop = base / "src" / "codist" / "loop.py"
1428:             raw_loop.parent.mkdir(parents=True, exist_ok=True)
1429:             orig_resolve = Path.resolve
1430:             with mock.patch.object(Path, "resolve", lambda self, *a, **k: (_ for _ in ()).throw(RuntimeError("Symlink loop")) if self == raw_loop else orig_resolve(self, *a, **k)):
1431:                 gap = closure._retire_predicate_gap(base, "DRW-0001/T02", {}, {"kind": "absent_symbol", "path": "src/codist/loop.py", "symbol": "x"}, {}, {}, {}, ())
1432:             self.assertIsNotNone(gap)
1433:             self.assertEqual(gap["code"], "E_ALIGN_RETIRE_REQUIRED")
1434: 
1435:         with tempfile.TemporaryDirectory() as tmp:
1436:             root = Path(tmp)
1437:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
1438:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
1439:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1440:             cand_d1 = _add_task_to_drawing(
1441:                 env["d1"], env["p2"], env["pin_a5"],
1442:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1443:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
1444:                 retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
1445:                 t1_ac_refs=["AC-04"],
1446:             )
1447:             _register_drawing(root, cand_d1, reason="scope")
1448:             ev = support.events(root)
1449:             # A3: 仅改旧 align 任务 title 且夹带修改旧 build 任务 steps → 走 --reason align 必拒
1450:             sneaky = copy.deepcopy(cand_d1)
1451:             sneaky["revision"] = 3
1452:             sneaky["tasks"][1]["title"] = "只改标题"
1453:             sneaky["tasks"][0]["steps"][0]["do"] = "夹带修改常规 build 步骤"
1454:             sneaky = _resign(sneaky)
1455:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=sneaky, now=NOW)))
1456:             # A4: 新 rev1 图带 align 任务与指向待对齐图的 depends_on，传 reason="align" 不得绕过
1457:             d_new_rev1 = _compliant_v7_drawing(env["p2"], "DRW-0009", 1, "M1", env["pin_a5"], module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"], ac_cmd=cmd_g, test_file="tests/test_gamma.py")
1458:             d_new_rev1["tasks"][0]["kind"] = "align"
1459:             d_new_rev1["tasks"][0]["depends_on"] = ["DRW-0001/T01"]
1460:             d_new_rev1 = _resign(d_new_rev1)
1461:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0009", modules=["gamma"], reason="align", block=d_new_rev1, now=NOW)))
1462:             # A8: 既有图 DRW-0002 在 pending reqs 非空时传 block=None → 必须报 E_ALIGNMENT_REQUIRED
1463:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0002", modules=["beta"], block=None, now=NOW)))
1464:             # A6: 无注册事件时不得退回未校验的 curr_rev-1；篡改磁盘上 PRD-0001.rev1.json 的 machine → previous_prd_block 验哈希不过返回 None，注册与收口均拒 additive_only
1465:             self.assertIsNone(drawing_prd.previous_prd_block(cand_d1, env["p2"], (), root / "prd"))
1466:             prd1_path = root / "prd" / "PRD-0001.rev1.json"
1467:             tampered_p1 = json.loads(prd1_path.read_text(encoding="utf-8"))
1468:             tampered_p1["machine"]["requirements"] = copy.deepcopy(env["p2"]["requirements"])
1469:             tampered_p1["machine"]["acceptance"] = copy.deepcopy(env["p2"]["acceptance"])
1470:             prd1_path.write_text(json.dumps(tampered_p1, ensure_ascii=False), encoding="utf-8")
1471:             self.assertIsNone(drawing_prd.previous_prd_block(cand_d1, env["p2"], ev, root / "prd"))
1472:             cand_fake_add = copy.deepcopy(cand_d1)
1473:             cand_fake_add["tasks"][1]["declarations"]["retires"] = [{"kind": "additive_only"}]
1474:             f_add: list[dict[str, str]] = []
1475:             drawing_prd.check_align_tasks(cand_fake_add, env["p2"], ev, root / "prd", f_add)
1476:             self.assertIn("E_ALIGN_RETIRE_REQUIRED", _codes(f_add))
1477:             gaps_tamp = closure.check_align_retires(root, "M1", env["p2"], [cand_fake_add], {}, events=ev, today=FIXED_DAY)
1478:             self.assertIn("E_ALIGN_RETIRE_REQUIRED", {g["code"] for g in gaps_tamp})
1479: 
1480:     def test_r3_p1_and_p2_full_regression(self) -> None:
1481:         """r3 全部 10 P1 + 4 P2 回归：多模块归属/文件精确匹配/任务删除与转类/跨图身份与头版本/内容变更受理时间/新图缺块/点分赋值/file跳过/漏传模块/缺摘要PRD/一次性事件迭代器/纯模块锥。"""
1482:         # r3 P1-1 & P1-2: 多模块旧图归属不明不扩全图；显式 path_prefix 不猜默认路径；具体文件不接受子路径；目录前缀接受后代
1483:         cone = {
1484:             "ledger_seq": 5, "status": "complete",
1485:             "inputs": [{"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64}],
1486:             "first_order": {"reqs": ["REQ-01"], "acs": ["AC-01"], "components": ["c"], "drawings": ["DRW-0001"], "tasks": ["DRW-0001/T01"], "modules": ["alpha", "beta"]},
1487:             "second_order": {"drawings": [], "tasks": [], "modules": [], "adrs": []},
1488:         }
1489:         ev_r = [
1490:             {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01"]}},
1491:             {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T02"]}},
1492:             {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
1493:         ]
1494:         pdoc_ambig = {
1495:             "drawing_id": "DRW-0001", "revision": 1,
1496:             "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
1497:             "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/custom_a.py"}, {"id": "beta", "path_prefix": "src/codist/beta.py"}]},
1498:             "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}}],
1499:         }
1500:         doc_ret_beta = {
1501:             "drawing_id": "DRW-0001", "revision": 2, "scope": {"req_refs": [], "ac_refs": []},
1502:             "architecture": {"modules": [{"id": "alpha", "path_prefix": "src/codist/custom_a.py"}]},
1503:             "tasks": [{"task_id": "T02", "kind": "align", "traces": {"req_refs": [], "ac_refs": []}, "declarations": {"retires": [{"kind": "absent_file", "path": "src/codist/beta.py"}]}}],
1504:         }
1505:         self.assertEqual(alignment.pending(cone, ev_r, {"DRW-0001": doc_ret_beta}, pinned_drawings={"DRW-0001": pdoc_ambig})["drawings"], ["DRW-0001"])
1506:         # 显式 path_prefix=custom_a.py 时，退役猜测路径 src/codist/alpha.py 不清图；具体文件子路径 custom_a.py/unused 不清图；精确匹配清图
1507:         pdoc_custom = copy.deepcopy(pdoc_ambig)
1508:         pdoc_custom["tasks"][0]["declarations"] = {"authority_of": ["alpha#run"]}
1509:         for bad_path in ("src/codist/alpha.py", "src/codist/custom_a.py/unused"):
1510:             d_bad = copy.deepcopy(doc_ret_beta)
1511:             d_bad["tasks"][0]["declarations"]["retires"] = [{"kind": "absent_file", "path": bad_path}]
1512:             self.assertEqual(alignment.pending(cone, ev_r, {"DRW-0001": d_bad}, pinned_drawings={"DRW-0001": pdoc_custom})["drawings"], ["DRW-0001"], bad_path)
1513:         d_exact = copy.deepcopy(doc_ret_beta)
1514:         d_exact["tasks"][0]["declarations"]["retires"] = [{"kind": "absent_file", "path": "src/codist/custom_a.py"}]
1515:         self.assertEqual(alignment.pending(cone, ev_r, {"DRW-0001": d_exact}, pinned_drawings={"DRW-0001": pdoc_custom})["drawings"], [])
1516:         # 目录前缀允许后代路径
1517:         pdoc_dir = copy.deepcopy(pdoc_custom)
1518:         pdoc_dir["architecture"]["modules"][0]["path_prefix"] = "src/codist/pkg/"
1519:         d_dir = copy.deepcopy(doc_ret_beta)
1520:         d_dir["tasks"][0]["declarations"]["retires"] = [{"kind": "absent_file", "path": "src/codist/pkg/old.py"}]
1521:         self.assertEqual(alignment.pending(cone, ev_r, {"DRW-0001": d_dir}, pinned_drawings={"DRW-0001": pdoc_dir})["drawings"], [])
1522: 
1523:         # r3 P1-5 & P2-1: rev2 加入/修改 T02 并受理后，rev3 若改 T02 须重新受理（P1-5）；rev3 原样携带 T02 加无关 T03 仍保持已清（P2-1）
1524:         cone_12 = copy.deepcopy(cone)
1525:         cone_12["first_order"]["reqs"], cone_12["first_order"]["acs"] = ["REQ-01", "REQ-02"], ["AC-01", "AC-02"]
1526:         pdoc_pre = {
1527:             "drawing_id": "DRW-0001", "revision": 1,
1528:             "scope": {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]},
1529:             "architecture": {"modules": [{"id": "alpha"}]},
1530:             "tasks": [
1531:                 {"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
1532:                 {"task_id": "T02", "kind": "align", "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]}},
1533:             ],
1534:         }
1535:         rev2_mod = copy.deepcopy(pdoc_pre)
1536:         rev2_mod["revision"] = 2
1537:         rev2_mod["tasks"][1]["traces"] = {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01", "AC-02"]}
1538:         rev3_same = copy.deepcopy(rev2_mod)
1539:         rev3_same["revision"] = 3
1540:         rev3_same["tasks"].append({"task_id": "T03", "kind": "build", "traces": {"req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}})
1541:         rev3_changed = copy.deepcopy(rev2_mod)
1542:         rev3_changed["revision"] = 3
1543:         rev3_changed["tasks"][1]["declarations"] = {"retires": [{"kind": "absent_file", "path": "src/codist/legacy.py"}]}
1544:         ev_hist = [
1545:             {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01", "T02"]}},
1546:             {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "task_ids": ["T01", "T02"]}},
1547:             {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
1548:             {"seq": 9, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 3, "task_ids": ["T01", "T02", "T03"]}},
1549:         ]
1550:         # P2-1: rev3 未改 T02，凭 rev2 受理应仍已清
1551:         self.assertEqual(alignment.pending(cone_12, ev_hist, {"DRW-0001": rev3_same}, pinned_drawings={"DRW-0001": pdoc_pre}, drawing_revs={("DRW-0001", 2): rev2_mod, ("DRW-0001", 3): rev3_same})["drawings"], [])
1552:         # P1-5: rev3 改了 T02（且 rev2 受理在其前），不得凭旧受理清图
1553:         self.assertEqual(alignment.pending(cone_12, ev_hist, {"DRW-0001": rev3_changed}, pinned_drawings={"DRW-0001": pdoc_pre}, drawing_revs={("DRW-0001", 2): rev2_mod, ("DRW-0001", 3): rev3_changed})["drawings"], ["DRW-0001"])
1554: 
1555:         # r3 P1-7: 显式点分赋值 Box.old_fn = replacement 必须被 ast_has_symbol 检出
1556:         src_dot = "class Box:\n    pass\nBox.old_fn = lambda: 1\n"
1557:         self.assertTrue(alignment.ast_has_symbol(src_dot, "Box.old_fn"))
1558:         self.assertFalse(alignment.ast_has_symbol(src_dot, "Box.gone"))
1559: 
1560:         # r3 P1-8: file 收据带 self_skipped=True 必须判 False
1561:         ac_file = {"ac_id": "AC-F", "verify": {"kind": "file", "path": "docs/a.md"}}
1562:         self.assertFalse(closure._ac_passed(ac_file, {"actual": True, "self_skipped": True}, root=Path("."), milestone="M1", today=FIXED_DAY))
1563:         self.assertTrue(closure._ac_passed(ac_file, {"actual": True}, root=Path("."), milestone="M1", today=FIXED_DAY))
1564: 
1565:         # r3 P2-4: 纯模块锥（无图无任务只有模块）两参 pending 保留模块且 is_cleared 为 False
1566:         mod_cone = {"status": "complete", "first_order": {"reqs": [], "acs": [], "drawings": [], "tasks": [], "modules": ["m1"]}, "second_order": {"drawings": [], "tasks": [], "modules": [], "adrs": []}}
1567:         mp = alignment.pending(mod_cone, [])
1568:         self.assertEqual(mp["modules"], ["m1"])
1569:         self.assertFalse(alignment.is_cleared(mod_cone, mp))
1570: 
1571:         # r3 P1-3 / P1-4 / P1-6 / P1-9 / P1-10 / P2-3
1572:         with tempfile.TemporaryDirectory() as tmp:
1573:             root = Path(tmp)
1574:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
1575:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
1576:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1577:             cand_d1 = _add_task_to_drawing(
1578:                 env["d1"], env["p2"], env["pin_a5"],
1579:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1580:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
1581:                 retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
1582:                 t1_ac_refs=["AC-04"],
1583:             )
1584:             _register_drawing(root, cand_d1, reason="scope")
1585:             ev = support.events(root)
1586:             # P1-3a: 删除旧普通任务 T01 并新增 align T03 → 拒
1587:             del_old = copy.deepcopy(cand_d1)
1588:             del_old["revision"] = 3
1589:             del_old["tasks"] = [del_old["tasks"][1], {**copy.deepcopy(del_old["tasks"][1]), "task_id": "T03"}]
1590:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=_resign(del_old), now=NOW)))
1591:             # P1-3b: 旧 align T02 改为 build 并新增 align T03 → 拒
1592:             flip_old = copy.deepcopy(cand_d1)
1593:             flip_old["revision"] = 3
1594:             flip_old["tasks"][1]["kind"] = "build"
1595:             flip_old["tasks"].append({**copy.deepcopy(cand_d1["tasks"][1]), "task_id": "T03"})
1596:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=_resign(flip_old), now=NOW)))
1597:             # P1-4a: 用已注册 DRW-0001 的参数身份提交 drawing_id="DRW-0099" 的候选 → 拒
1598:             spoof_id = copy.deepcopy(cand_d1)
1599:             spoof_id["drawing_id"], spoof_id["revision"] = "DRW-0099", 3
1600:             spoof_id["tasks"].append({**copy.deepcopy(cand_d1["tasks"][1]), "task_id": "T03"})
1601:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=_resign(spoof_id), now=NOW)))
1602:             # P1-4b: DRW-0001 当前注册头已是 rev2，重放 revision=2 冒充后继 → 拒
1603:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=cand_d1, now=NOW)))
1604:             # P1-6: 新图 DRW-0099 缺候选块 block=None 且存在 pending 图 → 拒
1605:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0099", modules=["gamma"], block=None, now=NOW)))
1606:             # P1-9: 派工漏传 modules 时从注册图恢复模块（DRW-0003 用 pending 模块 alpha → 拒；未注册图漏传 → None 同样拒）
1607:             d3_alpha = _compliant_v7_drawing(env["p2"], "DRW-0003", 1, "M1", env["pin_a5"], module="alpha", req_refs=["REQ-03"], ac_refs=["AC-03"], ac_cmd=cmd_g, test_file="tests/test_gamma.py")
1608:             _register_drawing(root, d3_alpha)
1609:             ev3 = support.events(root)
1610:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev3, drawing_id="DRW-0003", task="DRW-0003/T01", now=NOW)))
1611:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "dispatch_request", events=ev3, drawing_id="DRW-0098", task="DRW-0098/T01", now=NOW)))
1612:             # P1-10: rev2 注册事件缺 prd_hash 时，rev3 不得静默回退到 rev1；P2-3: 传一次性生成器不耗尽
1613:             p3_rev = copy.deepcopy(env["p1"])
1614:             p3_rev["revision"] = 3
1615:             _register_prd(root, p3_rev)
1616:             ev_bad_r2 = copy.deepcopy(support.events(root))
1617:             for item in ev_bad_r2:
1618:                 if item.get("type") == "prd.registered" and item["payload"].get("revision") == 2:
1619:                     item["payload"]["prd_hash"] = ""
1620:             # 无前图 pin（rev1 新图视角）时，选到 rev2 但缺摘要必须返回 None
1621:             self.assertIsNone(drawing_prd.previous_prd_block({"drawing_id": "DRW-NEW", "revision": 1}, p3_rev, ev_bad_r2, root / "prd"))
1622:             # P2-3: 一次性事件生成器传给 check_prd_consistency，既有合法 additive_only 不应因耗尽误报
1623:             a6 = copy.deepcopy(env["a5"])
1624:             a6["revision"] = 6
1625:             a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": prd_hash(p3_rev)}
1626:             inst_a6 = support.append_arch(root, a6)
1627:             cand_gen = _add_task_to_drawing(
1628:                 env["d1"], p3_rev, {"arch_id": "ARCH-0001", "revision": 6, "hash": inst_a6["digest"]},
1629:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1630:                 ac_cmd="{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok", test_file="tests/test_alpha_v1.py",
1631:                 module="alpha", symbol="run_v3", retires=[{"kind": "additive_only"}], t1_ac_refs=["AC-04"],
1632:             )
1633:             ev_good = support.events(root)
1634:             f_gen: list[dict[str, str]] = []
1635:             drawing_prd.check_prd_consistency(cand_gen, p3_rev, (e for e in ev_good), root / "prd", None, f_gen)
1636:             self.assertEqual(f_gen, [])
1637: 
1638: 
1639: if __name__ == "__main__":  # pragma: no cover
1640:     unittest.main()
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
index 923876c..6b9d64e 100644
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
 
-from . import arch_snapshot, impact_cone
+from . import alignment as _alignment, arch_snapshot, impact_cone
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
@@ -1237,132 +1250,116 @@ def evaluate_state(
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
+_UNSET: Any = object()
+
+
+def _registered_task_kind(doc: Mapping[str, Any] | None, drawing_id: str | None, task: str | None) -> str | None:
+    if doc is None or not drawing_id or not task or "/" not in task or task.split("/", 1)[0] != drawing_id:
+        return None
+    tid = task.split("/", 1)[1]
+    return next((t.get("kind") for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") == tid and isinstance(t.get("kind"), str)), None)
+
+
+def _cone_drawing_docs(root: str | Path, events: Iterable[Mapping[str, Any]], state: Mapping[str, Any]) -> tuple[dict[str, Mapping[str, Any]], dict[str, Mapping[str, Any]], dict[tuple[str, int], Mapping[str, Any]]]:
+    rec = state.get("record") if isinstance(state.get("record"), Mapping) else {}
+    cone = rec.get("cone") if rec.get("schema") == SCHEMA_V2 and isinstance(rec.get("cone"), Mapping) else {}
+    if state.get("missing") or state.get("problems") or state.get("v2_blocked") or cone.get("status") != "complete":
+        return {}, {}, {}
+    dids = {d for sec in ("first_order", "second_order") if isinstance(sv := cone.get(sec), Mapping) and isinstance(ds := sv.get("drawings"), list) for d in ds if isinstance(d, str)}
+    pin_revs = {e["id"]: max(0, int(e["rev"])) for e in (cone.get("inputs") or ()) if isinstance(e, Mapping) and e.get("kind") == "drawing" and isinstance(e.get("id"), str) and _is_int(e.get("rev"))}
+    latest_docs = {did: doc for did in sorted(dids) if (doc := _registered_drawing_doc(root, events, did)) is not None}
+    pinned_docs = {did: pdoc for did in sorted(dids) if (pr := pin_revs.get(did)) and (pdoc := _registered_drawing_doc(root, events, did, max_rev=pr)) is not None and pdoc.get("revision") == pr}
+    all_revs = {(p["drawing_id"], int(p["revision"])) for ev in events if isinstance(ev, Mapping) and ev.get("type") == "drawing.validated" and isinstance(p := ev.get("payload"), Mapping) and p.get("drawing_id") in dids and _is_int(p.get("revision"))}
+    rev_docs = {(did, rev): rdoc for did, rev in sorted(all_revs) if (rdoc := _registered_drawing_doc(root, events, did, max_rev=rev)) is not None and rdoc.get("revision") == rev}
+    return latest_docs, pinned_docs, rev_docs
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
+    arch_rev: int | None = None, modules: Any = _UNSET, drawing_id: str | None = None,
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
+    align_mods = () if modules is _UNSET else modules
+    if point == "dispatch_request":
+        reg_doc = _registered_drawing_doc(root, events, drawing_id) if drawing_id else None
+        task_kind = _registered_task_kind(reg_doc, drawing_id, task)
+        if modules is _UNSET:
+            align_mods = sorted(reg_m) if (reg_m := _alignment._doc_modules(reg_doc)) is not None else None
+    elif point == "drawing_register" and modules is _UNSET:
+        align_mods = sorted(blk_m) if (blk_m := _alignment._doc_modules(block)) is not None else None
+    prior_max = None if reason == "align" else (int(block["revision"]) - 1 if isinstance(block, Mapping) and _is_int(block.get("revision")) else None)
+    prior_doc = _registered_drawing_doc(root, events, drawing_id, max_rev=prior_max) if (point == "drawing_register" and drawing_id) else None
+    latest_docs, pinned_docs, rev_docs = _cone_drawing_docs(root, events, decision["state"])
+    if (aligned := _alignment_gate(decision, point, events, modules=align_mods, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, reason=reason, task_kind=task_kind, block=block, prior_block=prior_doc, cone_drawings=latest_docs, pinned_drawings=pinned_docs, drawing_revs=rev_docs, grant_lookup=grant_allows)) is not None:
+        a_hold, a_gate = aligned
+        grant = grant_allows(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted) if not a_hold else None
+        return {"hold": a_hold + (list(decision["grant_findings"]) if a_hold and point != "milestone_confirm" and not _cone_block_findings(decision["state"], point) and not decision["state"].get("v2_blocked") else []), "gate": a_gate, "grant": grant, "level": decision["state"]["level"], "milestones": wanted}
+    why = _point_hold(decision, point, modules=() if modules is _UNSET else modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, grant_lookup=grant_allows)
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
+    arch_rev: int | None = None, modules: Any = _UNSET, drawing_id: str | None = None,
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
-    return point_verdict(
-        root, point, events=events, prd_id=prd_id, prd_rev=prd_rev,
-        arch_id=arch_id, arch_rev=arch_rev, modules=modules,
-        drawing_id=drawing_id, drawing_closed=drawing_closed,
-        milestone=milestone, milestones=milestones, task=task, now=now,
-    )["hold"]
+    """阻塞点判定：返回 block findings 或空列表（与 ``impact status`` 同源）。"""
+    return point_verdict(root, point, events=events, prd_id=prd_id, prd_rev=prd_rev, arch_id=arch_id, arch_rev=arch_rev, modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=milestones, task=task, now=now, reason=reason, task_kind=task_kind, block=block)["hold"]
 
 
 
diff --git a/src/codist/closure.py b/src/codist/closure.py
index 11b52e4..0daac6c 100644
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
+    if not isinstance(res, Mapping) or res.get("self_skipped"):
+        return False
+    if kind == "command":
+        return res.get("actual_exit") == v.get("expect_exit") and (v.get("expect_code") is None or res.get("actual_code") == v.get("expect_code"))
+    if kind == "file":
+        return res.get("actual") is True
+    if kind == "cases" and not res.get("setup_failed"):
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
index a7490ec..2683fb4 100644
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
+    reg_prd: dict[int, str | None] = {}
+    for ev in ev_list:
+        if is_dict(ev) and ev.get("type") == "prd.registered" and is_dict(p := ev.get("payload")) and p.get("prd_id") == prd_id and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool) and p["revision"] < curr_rev:
+            r = int(p["revision"])
+            h = p.get("prd_hash") if is_str(p.get("prd_hash")) and p["prd_hash"] else None
+            reg_prd[r] = h if h is not None else reg_prd.get(r)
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
+    ev_list = list(events) if events is not None else None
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
+            prev_prd = previous_prd_block(block, prd_block, ev_list, artifact_dir)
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
@@ -95,14 +183,16 @@ def check_prd_consistency(
     prd_id = prd.get("id")
     revision = prd.get("rev")
     wanted = prd.get("hash")
+    ev_list = list(events) if events is not None else None
     if is_dict(prd_block):
         _check_prd_document(prd_block, prd_id, revision, wanted, findings)
     if prd_entries is not None:
         _check_prd_registry(list(prd_entries), prd_id, revision, wanted, findings)
-    if events is not None:
-        _check_prd_event(list(events), prd_id, revision, wanted, findings)
+    if ev_list is not None:
+        _check_prd_event(ev_list, prd_id, revision, wanted, findings)
     if artifact_dir is not None:
         _check_prd_artifact(Path(artifact_dir), prd_id, revision, wanted, findings)
+    check_align_tasks(block, prd_block, ev_list, artifact_dir, findings)
 
 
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
index b2973de..e1a09ef 100644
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
+    pinned_drawings: Mapping[str, Mapping[str, Any]] | None = None, drawing_revs: Mapping[tuple[str, int], Mapping[str, Any]] | None = None, grant_lookup: Callable[..., dict[str, Any] | None] = grant_allows,
+) -> tuple[list[dict[str, str]], dict[str, Any] | None] | None:
+    """M7B T4 对齐流局部隔离与收敛动作放行（纯领域判定，返回 None 表示沿用旧 @1 路径）。"""
+    state, wanted = decision["state"], milestone_context(milestone, milestones)
+    if state.get("bootstrap"):
+        return None
+    if is_converging_action(point, reason=reason, task_kind=task_kind):
+        if point == "drawing_register" and not alignment.has_new_align_work(block, prior_block, is_existing=alignment.is_existing_drawing(drawing_id, events), drawing_id=drawing_id):
+            return [mk_finding(CODE_ALIGN_REQUIRED, "/tasks", "drawing amend --reason align 须绑定同一已注册图当前注册头、引入实质 align 变更且不夹带普通任务增删改")], None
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
+    pend = alignment.pending(cone, events, cone_drawings or {}, pinned_drawings=pinned_drawings, drawing_revs=drawing_revs)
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
