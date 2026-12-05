# M7B T4-FIX1 代码静态评审任务（r1）

说明：**所有待审源码（带精确行号）、完整 diff、上一轮 r2 原文、设计 T4 段落及权威 PRD 条款已完整内联在下方。请直接基于下方内联材料逐行做严格只读静态审查，不要调用任何 shell/文件工具，不要运行测试，不要改文件或写 Git。**

## 审查目标

1. 逐条核对上一轮 dispatch/M7B/T4/review/codex-r2.md 的 7 P1 / 4 P2 是否真实闭环，并排查新引入的任何 P0/P1/P2/P3 缺陷（边界条件、绕过路径、回归断言可靠性、行数约束：lignment.py<=340、impact_points.py<=400、closure.py<=1440）。
2. 关于上一轮 **r2 P1-6（milestone_confirm 进 converging action）**：请结合下方权威已注册 PRD（REQ-98/REQ-153/REQ-155、AC-119/AC-179/AC-181）核验我们将其归入 
ejected-overengineering 是否成立：
   - 现有 8 个必过测试锁死缺记录/校验不过/major 时 milestone_confirm 必报 E_IMPACT_HOLD / E_IMPACT_CONE_MISMATCH / E_IMPACT_CONE_UNANSWERED：	est_arch_impact_gate.py:74,105,215、	est_milestone_hold.py:141,209、	est_impact_cone.py:530,544,558,732-743,1332；
   - REQ-155 / AC-181 c1 仅豁免补录 impact@2、lign amend、对齐派工/收口；且 impact_cone record 不依赖 milestone_confirm（无死锁），落合规 minor + complete 后 milestone_confirm 在存在 pending 时已放行。
3. 末尾必须严格输出两行汇总：
   - P0=n P1=n P2=n P3=n
   - CONCLUSION: pass（P0/P1/P2 全为 0）或 CONCLUSION: fail


## 上一轮评审原文 dispatch/M7B/T4/review/codex-r2.md

复审不通过。已确认 `HEAD=e672b80`，仅静态核对指定文件；未运行测试、未改文件、未写 Git。以下给出触发条件和实际判定，便于逐项复核。

**P1：冻结或收口判据失效**
- `src/codist/alignment.py:130`：`pending(cone, events)` 把“钉住当前 PRD 且理由不是 `repair`”当成 `align` 证据。锥内图普通 `scope` 升版只新增一个 `build` 任务时，受理该任务就会清掉整张图。反过来，同版新增一个 `align` 和一个 `build` 时，只受理真正的 `align` 又不会解冻。`src/codist/drawing.py:811` 确实把 `align` 落账为 `scope` 或无理由，因此两参数接口不能从该事件可靠区分任务种类。
- `src/codist/alignment.py:157`：即使提供已注册图纸，也只核对 `align` 任务 ID 是否受理，不核对它覆盖哪项变化。沿用 `test_c2` 的对象，给 `DRW-0001` 新增只认领锥外 `REQ-03/AC-03` 的 `align` 任务；受理后，尚未对齐的 `REQ-01` 所在图及其全部锥内任务都会从 pending 消失。
- `src/codist/impact_points.py:359`：校验失败未必全冻结。对于不强制 `impact@2` 的版本对，一份 `status=complete` 的 `impact@2` 记录若缺少 `rationale`，会产生 `E_IMPACT_SHAPE`，但 `v2_blocked` 为假，且该码不在 `CONE_BLOCK_CODES`。门禁随后按 pending 判定，锥外普通派工可获放行，而非返回 `E_ALIGNMENT_REQUIRED`。
- `src/codist/impact_points.py:377`：`complete` 分支在检查 pending 交集**之前**放行命中的 grant。以 `test_c1` 尚未对齐的 `DRW-0001/T01` 为目标，只要授权命中该普通 `build` 任务，派工就返回空 hold，无须先受理对齐任务。
- `src/codist/impact_points.py:371`：`drawing_closed=True` 绕过非 `complete` 的全冻结。把 `test_c1` 的 `degraded_unknown` 派工判定改为已收口图，代码回落到旧 `point_hold`；其 `major` 分支明确放行已收口图，不返回 `E_ALIGNMENT_REQUIRED`。
- `src/codist/impact_points.py:339`：收敛动作未包括 `milestone_confirm`。在 `test_c1` 已有 PRD 改动但尚无影响面记录的状态请求确认，`v2_blocked` 分支会返回 `E_IMPACT_HOLD`；操作员被挡在硬要求明确应放行的动作上。
- `src/codist/alignment.py:307`：`absent_symbol` 会把仍可调用的旧符号判为已退役。将 `test_c4` 的 `old_fn` 定义保留在模块级 `if True:` 内，Python 仍会绑定该函数，但扫描只检查直接函数、类、赋值和导入，不进入 `ast.If`；该收口谓词会误通过。

**P2：误冻结或校验异常**
- `src/codist/alignment.py:165`：只要还有一张图 pending，就保留全锥模块。用 `tests/test_alignment_flow.py:828` 已有的部分对齐状态：只剩 `DRW-0002/T01`，但已对齐图的 `m1` 仍在 pending；只涉及 `m1` 的普通派工因此继续被冻结。
- `src/codist/alignment.py:214`：既有图升版检查候选图的**全部** REQ/AC，而非本次增改。`test_c2` 允许记录后新建 `DRW-0003` 认领 `REQ-01`；它下一版原样保留该认领、只新增锥外 `REQ-03`，仍会因旧 `REQ-01` 报 `E_ALIGNMENT_REQUIRED`。
- `src/codist/alignment.py:240`：`retires=[{"kind":[]}]` 会在 `frozenset` 成员检查处抛 `TypeError`，而不是返回 `E_ALIGN_RETIRE_REQUIRED`。这是合法 JSON 输入，注册校验不能给出约定的拒绝码。
- `src/codist/closure.py:951`：`absent_file` 先 `resolve()` 再检查 `is_symlink()`。若声明退役的路径仍是指向仓库内已删除目标的悬空链接，检查的是解析后的目标；原路径明明还在，谓词却通过。

P0=0 P1=7 P2=4 P3=0
CONCLUSION: fail

## 设计稿 §3 T4（L189–212）

`markdown
189: ### 任务 `T4`：对齐流与可解析 `kind: align`
190: 
191: - **写集**：`src/codist/alignment.py`（**新建**，domain，`≤ 340` 行）、`src/codist/impact_points.py`、`src/codist/arch_impact.py`（净增 ≤ 0）、`src/codist/drawing_schema.py`（只同行改）、`src/codist/drawing.py`（只同行改）、`src/codist/drawing_prd.py`、`src/codist/closure.py`、`src/codist/drawing_codes.py`（用 T1 腾出的余量）、`docs/DRAWING-CODES.md`、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_alignment_flow.py`（**新建**）。
192: - **禁区**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`src/codist/next.py`、`src/codist/next_model.py`、`src/codist/closure_model.py`。
193: - **实施**：
194:   1. **待对齐集合**：`alignment.pending(cone, events)` = 锥内 `first_order ∪ second_order` 的图纸/任务中，尚无已受理 `align` 任务覆盖的部分。
195:   2. **局部隔离（fail-closed）**：`impact_points` 在 `drawing_register` / `dispatch_request` 判定：
196:      - 记录缺失、校验不过、或 `status != "complete"` → 常规 `build` / `fix` 一律冻结（`E_ALIGNMENT_REQUIRED`）；
197:      - 记录有效且 `complete` 时，只冻结与待对齐集合有交集的目标。
198:      - 收敛动作永远放行：`impact_cone record`、`arch register`、`milestones confirm`、`drawing amend --reason align`、`kind: "align"` 任务的派工与评审。
199:   3. **记录之后才注册的图纸**（不在 `cone.inputs[]` 里，不影响哈希）：
200:      - 若是锥内图纸的新版本：只能经 `drawing amend --reason align`；
201:      - **新 `drawing_id`**（不含任何既有图的新版本）：必须钉当前对的 PRD/ARCH（既有“新版本钉最新”规则）；**自身 `scope` 可以包含被改的 REQ**（它是按新契约写的）；但其跨图 `depends_on` / `ref` 指向待对齐集合时报 `E_ALIGNMENT_REQUIRED`，直到被依赖方对齐完成。
202:      - **既有图纸的新版本**：不得借“新版本”豁免新增/修改被锥覆盖的 REQ/AC；只新增**不在锥内**的新 REQ/AC 可正常 amend；若 scope/ac_refs 新增或修改了锥覆盖条款，必须 `drawing amend --reason align` 并落 `impact@2`，否则 `E_ALIGNMENT_REQUIRED`。
203:   4. **`kind: "align"` 与可解析 `retires[]`**：`TASK_KINDS` 加 `align`。`declarations.retires` 必须是非空对象数组，只允许四种谓词：
204:      - `absent_symbol {path, symbol}`：收口时 AST 确认符号已删；
205:      - `absent_literal {path, literal}`（`literal` 长度 ≥ 3）：收口时确认文本已不含；
206:      - `absent_file {path}`：收口时确认文件已删；
207:      - `additive_only`：注册时由 `slice_digest` 判定本任务认领的变更是否纯增量（只新增 REQ/AC 或在既有 `cases` 末尾追加），只要改或删了既有条款就报 `E_ALIGN_RETIRE_REQUIRED`。
208:      - 注册时：`drawing_prd._unreachable_ac_findings` 对 `align` 任务认领的目标 AC 豁免“目标已可达”（免 `--no-strict`）；收口时：`closure.py` 要求目标 AC 实跑通过且全部 `retires[]` 成立。
209: - **不做（本轮裁掉）**：接入 `codist.next`（`next.py` / `next_model.py` 余量为 0，顺延 M8 与督导运行时一起做；现阶段 `next` 已按 REQ-102 报告缺失的影响面记录）。
210: - **测试（`tests/test_alignment_flow.py`）**：`degraded_unknown` 全冻结 vs `complete` 精准放行；记录后**新 `drawing_id`** 认领被改 REQ 可注册、依赖待对齐图则被拒；**既有图纸新版本**新增被锥覆盖的 REQ 被拒，只新增锥外新 REQ 放行；伪造 `additive_only` 被拒；`align` 从“注册时新 AC 未通过”到“删旧符号、改实现后收口通过”全闭环。
211: - **验收**：`unittest tests.test_alignment_flow tests.test_arch_impact_gate tests.test_milestone_hold tests.test_drawing_amend tests.test_layers -v` → 0；`arch check` → 0；全量全绿。
212: 
`

## 权威已注册 PRD 条款（prd/PRD-0001.rev36.json）

`json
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
`

## src/codist/alignment.py（全文件，340 行）

`python
1: """冲击锥对齐流纯领域判定（M7B T4 / REQ-155 / AC-181）。
2: 
3: 纯领域层（``domain``）：零 I/O、零时钟、全集合显式排序（R22）。
4: """
5: 
6: from __future__ import annotations
7: 
8: import ast
9: import re
10: from collections.abc import Iterable, Mapping, Sequence
11: from typing import Any
12: 
13: from . import drawing_schema, slice_digest
14: from .canonical import canonical_bytes
15: from .drawing_codes import drawing_finding
16: 
17: CODE_ALIGN_REQUIRED = "E_ALIGNMENT_REQUIRED"
18: CODE_RETIRE_REQUIRED = "E_ALIGN_RETIRE_REQUIRED"
19: RETIRE_KINDS = frozenset({"absent_symbol", "absent_literal", "absent_file", "additive_only"})
20: _SYMBOL_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*\Z")
21: 
22: 
23: def _str_list(items: Any) -> list[str]:
24:     return sorted({x for x in (items or ()) if isinstance(x, str) and x.strip()})
25: 
26: 
27: def _is_rev(value: Any) -> bool:
28:     return isinstance(value, int) and not isinstance(value, bool) and value >= 1
29: 
30: 
31: def is_safe_rel_path(value: Any) -> bool:
32:     return isinstance(value, str) and bool(text := value.strip()) and text == value and not (text.startswith(("/", "\\")) or ":" in text or "\\" in text) and all(part and part not in (".", "..") for part in text.split("/"))
33: 
34: 
35: def _task_refs(task: Mapping[str, Any]) -> tuple[set[str], set[str]]:
36:     tr = task.get("traces") if isinstance(task.get("traces"), Mapping) else {}
37:     return ({r for r in (tr.get("req_refs") or ()) if isinstance(r, str) and r}, {a for a in (tr.get("ac_refs") or ()) if isinstance(a, str) and a})
38: 
39: 
40: def _drawing_refs(doc: Mapping[str, Any]) -> tuple[set[str], set[str]]:
41:     sc = doc.get("scope") if isinstance(doc.get("scope"), Mapping) else {}
42:     reqs, acs = {r for r in (sc.get("req_refs") or ()) if isinstance(r, str) and r}, {a for a in (sc.get("ac_refs") or ()) if isinstance(a, str) and a}
43:     for task in doc.get("tasks") or ():
44:         if isinstance(task, Mapping):
45:             tr, ta = _task_refs(task)
46:             reqs |= tr
47:             acs |= ta
48:     return reqs, acs
49: 
50: 
51: def has_align_task(block: Mapping[str, Any] | None) -> bool:
52:     return isinstance(block, Mapping) and any(isinstance(t, Mapping) and t.get("kind") == "align" for t in (block.get("tasks") or ()))
53: 
54: 
55: def align_claimed_acs(block: Mapping[str, Any] | None) -> set[str]:
56:     """仅返回 ``kind: "align"`` 任务在 ``traces.ac_refs`` 认领的目标 AC 集合。"""
57:     return {a for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and isinstance(tr := t.get("traces"), Mapping) for a in (tr.get("ac_refs") or ()) if isinstance(a, str) and a.strip()} if isinstance(block, Mapping) else set()
58: 
59: 
60: def is_existing_drawing(drawing_id: Any, events: Iterable[Mapping[str, Any]] | None) -> bool:
61:     return bool(isinstance(drawing_id, str) and drawing_id and any(isinstance(ev, Mapping) and ev.get("type") == "drawing.validated" and isinstance(p := ev.get("payload"), Mapping) and p.get("drawing_id") == drawing_id for ev in (events or ())))
62: 
63: 
64: def drawing_cross_targets(block: Mapping[str, Any] | None) -> tuple[set[str], set[str]]:
65:     """提取本图指向其他图纸的跨图 ``ref`` 与 ``depends_on``（排除自引用）。"""
66:     if not isinstance(block, Mapping):
67:         return set(), set()
68:     self_id, ref_d, ref_t = (block.get("drawing_id") if isinstance(block.get("drawing_id"), str) else None), set(), set()
69:     arch = block.get("architecture") if isinstance(block.get("architecture"), Mapping) else {}
70:     for ep in arch.get("entrypoints") or ():
71:         if isinstance(ep, Mapping) and isinstance(ref := ep.get("ref"), Mapping) and isinstance(tid := ref.get("drawing_id"), str) and tid and tid != self_id:
72:             ref_d.add(tid)
73:     for task in block.get("tasks") or ():
74:         if isinstance(task, Mapping):
75:             for dep in task.get("depends_on") or ():
76:                 if (parsed := drawing_schema.dependency_ref(dep)) is not None and parsed[0] is not None and parsed[0] != self_id:
77:                     ref_d.add(parsed[0])
78:                     ref_t.add(f"{parsed[0]}/{parsed[1]}")
79:     return ref_d, ref_t
80: 
81: 
82: def _doc_modules(doc: Mapping[str, Any] | None) -> set[str]:
83:     arch = doc.get("architecture") if isinstance(doc, Mapping) and isinstance(doc.get("architecture"), Mapping) else {}
84:     return {m["id"] for m in (arch.get("modules") or ()) if isinstance(m, Mapping) and isinstance(m.get("id"), str) and m["id"]}
85: 
86: 
87: def _changed_drawing_refs(block: Mapping[str, Any], prior_block: Mapping[str, Any] | None) -> tuple[set[str], set[str]]:
88:     cand_r, cand_a = _drawing_refs(block)
89:     if prior_block is None:
90:         return cand_r, cand_a
91:     prev_r, prev_a = _drawing_refs(prior_block)
92:     diff_r, diff_a = cand_r ^ prev_r, cand_a ^ prev_a
93:     pt_map = {t["task_id"]: t for t in (prior_block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
94:     ct_map = {t["task_id"]: t for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
95:     for tid in set(pt_map) | set(ct_map):
96:         pt, ct = pt_map.get(tid), ct_map.get(tid)
97:         if pt is None or ct is None or canonical_bytes(pt) != canonical_bytes(ct):
98:             for t in (pt, ct):
99:                 if isinstance(t, Mapping):
100:                     tr, ta = _task_refs(t)
101:                     diff_r |= tr
102:                     diff_a |= ta
103:     return diff_r, diff_a
104: 
105: 
106: def pending(cone: Mapping[str, Any], events: Iterable[Mapping[str, Any]] | None, *, drawings: Mapping[str, Mapping[str, Any]] | None = None) -> dict[str, list[str]]:
107:     """计算锥内 ``first_order ∪ second_order`` 尚未被已受理 ``align`` 任务覆盖的集合。"""
108:     fo, so = (cone.get(k) if isinstance(cone.get(k), Mapping) else {} for k in ("first_order", "second_order"))
109:     fo_d, so_d = set(_str_list(fo.get("drawings"))), set(_str_list(so.get("drawings")))
110:     fo_t, so_t = set(_str_list(fo.get("tasks"))), set(_str_list(so.get("tasks")))
111:     fo_m, so_m = set(_str_list(fo.get("modules"))), set(_str_list(so.get("modules")))
112:     fo_r, fo_a = set(_str_list(fo.get("reqs"))), set(_str_list(fo.get("acs")))
113:     cone_d, cone_t, cone_m = fo_d | so_d, fo_t | so_t, fo_m | so_m
114:     cone_seq = cone.get("ledger_seq") if _is_rev(cone.get("ledger_seq")) else None
115:     pinned_revs, head_prd_rev = {}, 0
116:     for entry in cone.get("inputs") or ():
117:         if isinstance(entry, Mapping) and isinstance(entry.get("id"), str) and _is_rev(entry.get("rev")):
118:             if entry.get("kind") == "drawing":
119:                 pinned_revs[entry["id"]] = max(pinned_revs.get(entry["id"], 0), int(entry["rev"]))
120:             elif entry.get("kind") == "prd":
121:                 head_prd_rev = max(head_prd_rev, int(entry["rev"]))
122: 
123:     pre_tasks, post_orders, latest_post_rev, accepted = {}, {}, {}, {}
124:     for idx, ev in enumerate(ev for ev in (events or ()) if isinstance(ev, Mapping)):
125:         etype, p = ev.get("type"), ev.get("payload")
126:         if not isinstance(p, Mapping):
127:             continue
128:         order = int(ev["seq"]) if _is_rev(ev.get("seq")) else idx
129:         if etype == "drawing.validated" and isinstance(did := p.get("drawing_id"), str) and _is_rev(rev := p.get("revision")):
130:             tids = {t for t in (p.get("task_ids") or ()) if isinstance(t, str) and t}
131:             after = (order > cone_seq) if cone_seq is not None else (int(rev) > pinned_revs.get(did, 0))
132:             prd_rev = p.get("prd").get("rev") if isinstance(p.get("prd"), Mapping) else None
133:             if not after:
134:                 pre_tasks.setdefault(did, set()).update(tids)
135:             elif not (head_prd_rev > 0 and _is_rev(prd_rev) and int(prd_rev) < head_prd_rev):
136:                 latest_post_rev[did] = max(latest_post_rev.get(did, 0), int(rev))
137:                 dm = post_orders.setdefault(did, {})
138:                 for tid in tids - pre_tasks.get(did, set()):
139:                     dm.setdefault(tid, order)
140:         elif etype == "task.accepted" and isinstance(tid := p.get("task_id"), str) and tid.strip():
141:             did = p.get("drawing_id") if isinstance(p.get("drawing_id"), str) and p.get("drawing_id") else None
142:             if did is None and "/" in tid:
143:                 did, tid = tid.split("/", 1)
144:             if did is not None:
145:                 accepted.setdefault(did, set()).add((order, tid))
146: 
147:     aligned_d: set[str] = set()
148:     for did in sorted(cone_d):
149:         doc = (drawings or {}).get(did)
150:         d_prd = doc.get("prd").get("rev") if isinstance(doc, Mapping) and isinstance(doc.get("prd"), Mapping) else None
151:         if not isinstance(doc, Mapping) or doc.get("revision") != latest_post_rev.get(did) or (head_prd_rev > 0 and _is_rev(d_prd) and int(d_prd) < head_prd_rev):
152:             continue
153:         dm = post_orders.get(did, {})
154:         align_tasks = [t for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and isinstance(t.get("task_id"), str) and t["task_id"] in dm]
155:         if did in fo_d:
156:             dr, da = _drawing_refs(doc)
157:             need_r, need_a = dr & fo_r, da & fo_a
158:         else:
159:             so_tids = {t.split("/", 1)[1] for t in so_t if t.startswith(f"{did}/")}
160:             so_ts = [t for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") in so_tids]
161:             need_r, need_a = (set().union(*(_task_refs(t)[0] for t in so_ts)) if so_ts else set()), (set().union(*(_task_refs(t)[1] for t in so_ts)) if so_ts else set())
162:         rel = [t for t in align_tasks if (_task_refs(t)[0] & need_r) or (_task_refs(t)[1] & need_a)] if (need_r or need_a) else align_tasks
163:         acc = accepted.get(did, set())
164:         if rel and all(any(o >= dm[t["task_id"]] and (cone_seq is None or o > cone_seq) for o, at in acc if at == t["task_id"]) for t in rel):
165:             if need_r <= set().union(*(_task_refs(t)[0] for t in rel)) and need_a <= set().union(*(_task_refs(t)[1] for t in rel)):
166:                 aligned_d.add(did)
167: 
168:     rem_d, rem_t, rem_m = cone_d - aligned_d, {t for t in cone_t if t.split("/", 1)[0] not in aligned_d}, set()
169:     if rem_d or rem_t:
170:         if not fo_d or (fo_d & rem_d) or (not rem_d and (fo_t & rem_t)):
171:             rem_m |= fo_m
172:         if not so_d or (so_d & rem_d) or (not rem_d and (so_t & rem_t)):
173:             rem_m |= so_m
174:         if drawings:
175:             al_m = set().union(*(_doc_modules(drawings.get(d)) for d in aligned_d)) if aligned_d else set()
176:             rm_m = set().union(*(_doc_modules(drawings.get(d)) for d in rem_d)) if rem_d else set()
177:             rem_m = (rem_m - (al_m - rm_m)) | (cone_m & rm_m)
178:     return {"drawings": sorted(rem_d), "tasks": sorted(rem_t), "modules": sorted(rem_m), "reqs": sorted(fo_r), "acs": sorted(fo_a), "aligned_drawings": sorted(cone_d & aligned_d)}
179: 
180: 
181: def is_cleared(cone: Mapping[str, Any], pend: Mapping[str, Any]) -> bool:
182:     return isinstance(cone, Mapping) and cone.get("status") == "complete" and not (pend.get("drawings") or ()) and not (pend.get("tasks") or ())
183: 
184: 
185: def dispatch_conflicts(
186:     pend: Mapping[str, Any], *, drawing_id: str | None = None, task: str | None = None, modules: Iterable[str] | None = (),
187: ) -> list[str]:
188:     p_d, p_t, p_m = set(pend.get("drawings") or ()), set(pend.get("tasks") or ()), set(pend.get("modules") or ())
189:     if not (p_d or p_t or p_m):
190:         return []
191:     if drawing_id is None:
192:         return ["派工目标无法定位图纸，且存在待对齐集合（fail-closed）"]
193:     reasons: list[str] = []
194:     if drawing_id in p_d:
195:         reasons.append(f"图纸 {drawing_id} 仍在待对齐集合中，请先完成 kind:align 任务")
196:     if task is not None and task in p_t:
197:         reasons.append(f"任务 {task} 仍在待对齐集合中")
198:     if modules is None:
199:         reasons.append(f"读不到 {drawing_id} 声明的模块集合，无法证明与待对齐模块无交集")
200:     elif touched := sorted(set(modules) & p_m):
201:         reasons.append(f"目标引用了待对齐模块 {touched}")
202:     return reasons
203: 
204: 
205: def check_drawing_policy(
206:     block: Mapping[str, Any] | None, cone: Mapping[str, Any], pend: Mapping[str, Any], *,
207:     reason: str | None = None, is_existing: bool = False, drawing_id: str | None = None,
208:     modules: Iterable[str] | None = (), prior_block: Mapping[str, Any] | None = None,
209: ) -> list[dict[str, str]]:
210:     """记录后图纸注册策略（设计 §3 T4 第 3 条）：区分锥内图 / 新 drawing_id / 既有图新版本。"""
211:     del cone
212:     did = block.get("drawing_id") if isinstance(block, Mapping) and isinstance(block.get("drawing_id"), str) else drawing_id
213:     if reason == "align":
214:         return [drawing_finding(CODE_ALIGN_REQUIRED, "/tasks", "drawing amend --reason align 必须包含至少一个 kind:\"align\" 任务")] if (block is not None and not has_align_task(block)) else []
215:     p_d, p_t, p_m = set(pend.get("drawings") or ()), set(pend.get("tasks") or ()), set(pend.get("modules") or ())
216:     if did is not None and did in p_d:
217:         return [drawing_finding(CODE_ALIGN_REQUIRED, "/drawing_id", f"锥内图纸 {did} 的新版本只能经 drawing amend --reason align 注册")]
218:     ref_d, ref_t = drawing_cross_targets(block)
219:     if dep_hits := sorted((ref_d & p_d) | (ref_t & p_t)):
220:         return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture", f"跨图依赖或入口引用指向待对齐集合 {dep_hits}，须待被依赖方对齐完成后再注册")]
221:     if not (is_existing or (isinstance(block, Mapping) and _is_rev(block.get("revision")) and int(block["revision"]) >= 2)):
222:         return []
223:     if block is not None:
224:         cand_r, cand_a = _changed_drawing_refs(block, prior_block)
225:         if touched := sorted((cand_r & set(pend.get("reqs") or ())) | (cand_a & set(pend.get("acs") or ()))):
226:             return [drawing_finding(CODE_ALIGN_REQUIRED, "/scope", f"既有图纸 {did or ''} 新版本涉及锥覆盖条款 {touched}，必须走 drawing amend --reason align 并落 impact@2")]
227:     if p_m:
228:         if modules is None:
229:             return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture/modules", "读不到模块集合，无法证明与待对齐模块无交集")]
230:         if hit_m := sorted(set(modules) & p_m):
231:             return [drawing_finding(CODE_ALIGN_REQUIRED, "/architecture/modules", f"既有图纸 {did or ''} 涉及待对齐模块 {hit_m}，必须走 drawing amend --reason align")]
232:     return []
233: 
234: 
235: def validate_retires(task: Mapping[str, Any], path: str = "/declarations/retires") -> list[dict[str, str]]:
236:     """校验 ``kind: "align"`` 的 ``declarations.retires[]`` 四谓词闭集与形状。"""
237:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
238:     if "retires" not in decl:
239:         return [drawing_finding(CODE_RETIRE_REQUIRED, path, "kind:\"align\" 任务必须声明非空 declarations.retires[]")] if task.get("kind") == "align" else []
240:     raw = decl.get("retires")
241:     if not isinstance(raw, list) or not raw:
242:         return [drawing_finding(CODE_RETIRE_REQUIRED, path, "declarations.retires 必须是非空对象数组")]
243:     findings: list[dict[str, str]] = []
244:     for idx, item in enumerate(raw):
245:         sub = f"{path}/{idx}"
246:         if not isinstance(item, Mapping):
247:             findings.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "retires 条目必须是对象"))
248:             continue
249:         kind = item.get("kind")
250:         if not isinstance(kind, str) or kind not in RETIRE_KINDS:
251:             findings.append(drawing_finding(CODE_RETIRE_REQUIRED, f"{sub}/kind", f"retires 谓词只允许 {sorted(RETIRE_KINDS)}，实际 {kind!r}"))
252:         elif kind == "absent_symbol" and (set(item) != {"kind", "path", "symbol"} or not is_safe_rel_path(item.get("path")) or not isinstance(item.get("symbol"), str) or _SYMBOL_RE.fullmatch(item["symbol"]) is None):
253:             findings.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "absent_symbol 须写合法仓库相对 path 与 Python 符号名 symbol"))
254:         elif kind == "absent_literal" and (set(item) != {"kind", "path", "literal"} or not is_safe_rel_path(item.get("path")) or not isinstance(lit := item.get("literal"), str) or len(lit) < 3 or not lit.strip()):
255:             findings.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "absent_literal 须写合法仓库相对 path 与长度 ≥ 3 的非空白 literal"))
256:         elif kind == "absent_file" and (set(item) != {"kind", "path"} or not is_safe_rel_path(item.get("path"))):
257:             findings.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "absent_file 须写合法仓库相对 path"))
258:         elif kind == "additive_only" and set(item) != {"kind"}:
259:             findings.append(drawing_finding(CODE_RETIRE_REQUIRED, sub, "additive_only 不允许附带多余字段"))
260:     return findings
261: 
262: 
263: def has_additive_only(task: Mapping[str, Any]) -> bool:
264:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
265:     return isinstance(raw := decl.get("retires"), list) and any(isinstance(i, Mapping) and i.get("kind") == "additive_only" for i in raw)
266: 
267: 
268: def _is_cases_append_only(old_ac: Mapping[str, Any], new_ac: Mapping[str, Any]) -> bool:
269:     if canonical_bytes({k: v for k, v in old_ac.items() if k != "verify"}) != canonical_bytes({k: v for k, v in new_ac.items() if k != "verify"}):
270:         return False
271:     ov, nv = old_ac.get("verify"), new_ac.get("verify")
272:     if not (isinstance(ov, Mapping) and isinstance(nv, Mapping) and ov.get("kind") == "cases" and nv.get("kind") == "cases"):
273:         return False
274:     if canonical_bytes({k: v for k, v in ov.items() if k != "cases"}) != canonical_bytes({k: v for k, v in nv.items() if k != "cases"}):
275:         return False
276:     oc, nc = ov.get("cases"), nv.get("cases")
277:     return isinstance(oc, list) and isinstance(nc, list) and len(nc) >= len(oc) and canonical_bytes(nc[:len(oc)]) == canonical_bytes(oc)
278: 
279: 
280: def is_additive_only(prev_prd: Mapping[str, Any], curr_prd: Mapping[str, Any], req_refs: Iterable[str], ac_refs: Iterable[str]) -> tuple[bool, list[str]]:
281:     """基于 ``slice_digest`` 判定任务认领的变更是否纯增量（仅新增 REQ/AC 或在既有 ``cases`` 末尾追加）。"""
282:     r_list, a_list = _str_list(req_refs), _str_list(ac_refs)
283:     if not r_list and not a_list:
284:         return False, ["align 任务未认领任何 REQ/AC，无法证明 additive_only"]
285:     if slice_digest.verify_upstream_pin("prd", prev_prd, curr_prd, {"req_refs": r_list, "ac_refs": a_list}).equivalent:
286:         return True, []
287:     old_r, new_r = slice_digest._keyed(prev_prd.get("requirements"), "req_id"), slice_digest._keyed(curr_prd.get("requirements"), "req_id")
288:     old_a, new_a = slice_digest._keyed(prev_prd.get("acceptance"), "ac_id"), slice_digest._keyed(curr_prd.get("acceptance"), "ac_id")
289:     old_g, new_g = slice_digest._glossary_terms(prev_prd.get("glossary")), slice_digest._glossary_terms(curr_prd.get("glossary"))
290:     reasons, check_acs = [], set(a_list)
291:     for rid in r_list:
292:         if rid not in old_r:
293:             continue
294:         if rid not in new_r:
295:             reasons.append(f"既有需求 {rid} 被删除")
296:             continue
297:         o_req, n_req = old_r[rid], new_r[rid]
298:         if canonical_bytes({k: v for k, v in o_req.items() if k not in ("acceptance", "source_refs")}) != canonical_bytes({k: v for k, v in n_req.items() if k not in ("acceptance", "source_refs")}):
299:             reasons.append(f"既有需求 {rid} 正文或元信息被修改")
300:         for lk in ("acceptance", "source_refs"):
301:             ov, nv = o_req.get(lk) or [], n_req.get(lk) or []
302:             if not (isinstance(ov, list) and isinstance(nv, list) and len(nv) >= len(ov) and canonical_bytes(nv[:len(ov)]) == canonical_bytes(ov)):
303:                 reasons.append(f"既有需求 {rid} 的 {lk} 修改或删除了既有项")
304:         stmt = o_req.get("statement") if isinstance(o_req.get("statement"), str) else ""
305:         reasons.extend(f"既有需求 {rid} 引用的术语 {term} 被修改或删除" for term, o_val in sorted(old_g.items()) if term in stmt and new_g.get(term) != o_val)
306:         check_acs.update(a for a in (o_req.get("acceptance") or ()) if isinstance(a, str))
307:     for aid in sorted(check_acs):
308:         if aid not in old_a:
309:             continue
310:         if aid not in new_a:
311:             reasons.append(f"既有验收 {aid} 被删除")
312:         elif canonical_bytes(old_a[aid]) != canonical_bytes(new_a[aid]) and not _is_cases_append_only(old_a[aid], new_a[aid]):
313:             reasons.append(f"既有验收 {aid} 被修改（非 cases 末尾纯追加）")
314:     return not reasons, reasons
315: 
316: 
317: def _body_has_parts(stmts: Sequence[ast.stmt], parts: Sequence[str]) -> bool:
318:     head, rest = parts[0], parts[1:]
319:     for stmt in stmts:
320:         for node in ast.walk(stmt):
321:             if isinstance(node, ast.ClassDef) and node.name == head and (not rest or _body_has_parts(node.body, rest)):
322:                 return True
323:             if rest:
324:                 continue
325:             if (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == head) or (isinstance(node, ast.Assign) and any(isinstance(s, ast.Name) and s.id == head for tgt in node.targets for s in ast.walk(tgt))) or (isinstance(node, (ast.AnnAssign, ast.NamedExpr)) and isinstance(node.target, ast.Name) and node.target.id == head) or (isinstance(node, (ast.Import, ast.ImportFrom)) and any((a.asname or a.name.split(".", 1)[0]) == head for a in node.names)):
326:                 return True
327:     return False
328: 
329: 
330: def ast_has_symbol(source_text: str, symbol: str) -> bool:
331:     """用 AST 检查源码中是否仍存在指定顶层或点分符号（语法错直接上抛以 fail-closed）。"""
332:     return _body_has_parts(ast.parse(source_text).body, symbol.split("."))
333: 
334: 
335: __all__ = [
336:     "CODE_ALIGN_REQUIRED", "CODE_RETIRE_REQUIRED", "RETIRE_KINDS", "align_claimed_acs",
337:     "ast_has_symbol", "check_drawing_policy", "dispatch_conflicts", "drawing_cross_targets",
338:     "has_additive_only", "has_align_task", "is_additive_only", "is_cleared",
339:     "is_existing_drawing", "is_safe_rel_path", "pending", "validate_retires",
340: ]
`

## src/codist/impact_points.py（L335–400，全文件 400 行）

`python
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
349:     grant_lookup: Callable[..., dict[str, Any] | None] = grant_allows,
350: ) -> tuple[list[dict[str, str]], dict[str, Any] | None] | None:
351:     """M7B T4 对齐流局部隔离与收敛动作放行（纯领域判定，返回 None 表示沿用旧 @1 路径）。"""
352:     state, wanted = decision["state"], milestone_context(milestone, milestones)
353:     if state.get("bootstrap"):
354:         return None
355:     if is_converging_action(point, reason=reason, task_kind=task_kind):
356:         if point == "drawing_register" and block is not None and not alignment.has_align_task(block):
357:             return [mk_finding(CODE_ALIGN_REQUIRED, "/tasks", "drawing amend --reason align 必须包含至少一个 kind:\"align\" 任务")], None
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
375:     pend = alignment.pending(cone, events, drawings=cone_drawings)
376:     grant = grant_lookup(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted)
377:     if channel_available(decision, "②"):
378:         return [], gate_of(decision, point, True, grant=grant, drawing_closed=drawing_closed, wanted=wanted)
379:     if point == "milestone_close":
380:         return ([], {"kind": "align", "impact": state["level"]}) if alignment.is_cleared(cone, pend) else None
381:     if point not in ("dispatch_request", "drawing_register"):
382:         return None
383:     if point == "drawing_register" and drawing_closed:
384:         return [], {"kind": "closed", "impact": state["level"]}
385:     pol = ([mk_finding(CODE_ALIGN_REQUIRED, "/dispatch_request", "；".join(rs))] if (rs := alignment.dispatch_conflicts(pend, drawing_id=drawing_id, task=task, modules=modules)) else []) if point == "dispatch_request" else alignment.check_drawing_policy(block, cone, pend, reason=reason, is_existing=alignment.is_existing_drawing(drawing_id, events), drawing_id=drawing_id, modules=modules, prior_block=prior_block)
386:     if not pol:
387:         return [], (gate_of(decision, point, True, grant=grant, drawing_closed=drawing_closed, wanted=wanted) if grant is not None else {"kind": "impact", "impact": state["level"]})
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
`

## src/codist/arch_impact.py（L1250–1348，全文件 1548 行）

`python
1250:     }
1251: 
1252: 
1253: def _registered_drawing_doc(root: str | Path, events: Iterable[Mapping[str, Any]], drawing_id: str, *, max_rev: int | None = None) -> Mapping[str, Any] | None:
1254:     latest = max(((int(p["revision"]), p.get("drawing_hash"), p.get("json_hash")) for ev in events if isinstance(ev, Mapping) and ev.get("type") == "drawing.validated" and isinstance(p := ev.get("payload"), Mapping) and p.get("drawing_id") == drawing_id and _is_int(p.get("revision")) and (max_rev is None or int(p["revision"]) <= max_rev)), default=None)
1255:     if latest is None:
1256:         return None
1257:     rev, dhash, jhash = latest
1258:     try:
1259:         raw = (Path(root) / "drawings" / f"{drawing_id}.rev{rev}.json").read_bytes()
1260:         data = json.loads(raw.decode("utf-8"))
1261:         if isinstance(data, Mapping) and (not jhash or sha256_hex(raw) == jhash) and (not dhash or data.get("drawing_hash") == dhash):
1262:             return data
1263:     except (OSError, ValueError, UnicodeError):
1264:         pass
1265:     for md_path in (Path(root) / "drawings" / f"{drawing_id}.md", Path(root) / "drawings" / "archive" / f"{drawing_id}.rev{rev}.md"):
1266:         try:
1267:             blk, fnd = parse_drawing(md_path.read_text(encoding="utf-8"))
1268:             if isinstance(blk, Mapping) and not fnd and blk.get("revision") == rev and (not dhash or drawing_hash(dict(blk)) == dhash):
1269:                 return blk
1270:         except (OSError, UnicodeError):
1271:             pass
1272:     return None
1273: 
1274: 
1275: def _registered_task_kind(root: str | Path, events: Iterable[Mapping[str, Any]], drawing_id: str | None, task: str | None) -> str | None:
1276:     if not drawing_id or not task or "/" not in task or (doc := _registered_drawing_doc(root, events, drawing_id)) is None:
1277:         return None
1278:     tid = task.split("/", 1)[1]
1279:     return next((t.get("kind") for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") == tid and isinstance(t.get("kind"), str)), None)
1280: 
1281: 
1282: def _cone_drawing_docs(root: str | Path, events: Iterable[Mapping[str, Any]], state: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
1283:     rec = state.get("record") if isinstance(state.get("record"), Mapping) else {}
1284:     cone = rec.get("cone") if rec.get("schema") == SCHEMA_V2 and isinstance(rec.get("cone"), Mapping) else {}
1285:     dids = {d for sec in ("first_order", "second_order") for d in ((cone.get(sec) or {}).get("drawings") or ()) if isinstance(d, str)}
1286:     return {did: doc for did in sorted(dids) if (doc := _registered_drawing_doc(root, events, did)) is not None}
1287: 
1288: 
1289: def point_verdict(
1290:     root: str | Path, point: str, *, events: Iterable[Mapping[str, Any]] | None = None,
1291:     prd_id: str = _DEFAULT_PRD, prd_rev: int | None = None, arch_id: str = _DEFAULT_ARCH,
1292:     arch_rev: int | None = None, modules: Iterable[str] | None = (), drawing_id: str | None = None,
1293:     drawing_closed: bool = False, milestone: str | None = None, milestones: Iterable[str] | None = None,
1294:     task: str | None = None, now: str | None = None, reason: str | None = None,
1295:     task_kind: str | None = None, block: Mapping[str, Any] | None = None,
1296: ) -> dict[str, Any]:
1297:     """一个阻塞点的**唯一**判定：``hold``（findings）+ ``gate``（被什么放行）。"""
1298:     if point not in POINTS:
1299:         raise ValueError(f"未知阻塞点：{point}（闭集 {list(POINTS)}）")
1300:     if events is None:
1301:         from .ledger_store import Ledger as _Ledger
1302:         events = list(_Ledger(root).verified_events())
1303:     else:
1304:         events = list(events)
1305:     wanted = _milestone_context(milestone, milestones)
1306:     if adoption_seq(events) is None:
1307:         return {"hold": [], "gate": {"kind": "bootstrap"}, "grant": None, "level": None, "milestones": wanted}
1308:     decision = evaluate_state(root, events, prd_id=prd_id, prd_rev=prd_rev, arch_id=arch_id, arch_rev=arch_rev, now=now)
1309:     if decision is None:
1310:         return {"hold": [finding("E_IMPACT_HOLD", "/", "拿不到当前 (prd, arch) 对：影响面无法判定，按阻塞处理")], "gate": None, "grant": None, "level": None, "milestones": wanted}
1311:     if point == "drawing_register" and reason is None and block is None:
1312:         ctx_r, ctx_b = _DRAWING_CTX.get()
1313:         if isinstance(ctx_b, Mapping) and (drawing_id is None or ctx_b.get("drawing_id") == drawing_id):
1314:             reason, block = ctx_r, ctx_b
1315:     if point == "dispatch_request" and task_kind is None:
1316:         task_kind = _registered_task_kind(root, events, drawing_id, task)
1317:     prior_doc = _registered_drawing_doc(root, events, drawing_id, max_rev=(int(block["revision"]) - 1 if isinstance(block, Mapping) and _is_int(block.get("revision")) else None)) if (point == "drawing_register" and drawing_id) else None
1318:     if (aligned := _alignment_gate(decision, point, events, modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, reason=reason, task_kind=task_kind, block=block, prior_block=prior_doc, cone_drawings=_cone_drawing_docs(root, events, decision["state"]), grant_lookup=grant_allows)) is not None:
1319:         a_hold, a_gate = aligned
1320:         grant = grant_allows(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted) if not a_hold else None
1321:         return {"hold": a_hold + (list(decision["grant_findings"]) if a_hold and point != "milestone_confirm" and not _cone_block_findings(decision["state"], point) and not decision["state"].get("v2_blocked") else []), "gate": a_gate, "grant": grant, "level": decision["state"]["level"], "milestones": wanted}
1322:     why = _point_hold(decision, point, modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, grant_lookup=grant_allows)
1323:     level = decision["state"]["level"]
1324:     grant = grant_allows(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted) if (why is None and level != "none" and not decision["state"].get("bootstrap")) else None
1325:     gate = _gate_of(decision, point, why is None, grant=grant, drawing_closed=drawing_closed, wanted=wanted)
1326:     hold: list[dict[str, str]] = []
1327:     if why is not None:
1328:         hold.append(finding("E_IMPACT_HOLD", f"/{point}", f"{pair_key(decision['pair'])} 的影响面是 {level}：{why}"))
1329:         hold.extend(_grant_miss_findings(root, wanted=wanted, task=task, drawing_id=drawing_id, now=now) if point == "milestone_confirm" else decision["grant_findings"])
1330:     return {"hold": hold, "gate": gate, "grant": grant, "level": level, "milestones": wanted}
1331: 
1332: 
1333: def check_hold(
1334:     root: str | Path, point: str, *, events: Iterable[Mapping[str, Any]] | None = None,
1335:     prd_id: str = _DEFAULT_PRD, prd_rev: int | None = None, arch_id: str = _DEFAULT_ARCH,
1336:     arch_rev: int | None = None, modules: Iterable[str] | None = (), drawing_id: str | None = None,
1337:     drawing_closed: bool = False, milestone: str | None = None, milestones: Iterable[str] | None = None,
1338:     task: str | None = None, now: str | None = None, reason: str | None = None,
1339:     task_kind: str | None = None, block: Mapping[str, Any] | None = None,
1340: ) -> list[dict[str, str]]:
1341:     """阻塞点判定：返回 block findings 或空列表（与 ``impact status`` 同源）。"""
1342:     return point_verdict(
1343:         root, point, events=events, prd_id=prd_id, prd_rev=prd_rev, arch_id=arch_id, arch_rev=arch_rev,
1344:         modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone,
1345:         milestones=milestones, task=task, now=now, reason=reason, task_kind=task_kind, block=block,
1346:     )["hold"]
1347: 
1348: 
`

## src/codist/closure.py（L908–1017，全文件 1439 行）

`python
908: def _prev_prd_for_closure(root: Path, prd: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
909:     prd_id, curr_rev = prd.get("prd_id"), prd.get("revision")
910:     if not isinstance(prd_id, str) or not isinstance(curr_rev, int) or isinstance(curr_rev, bool) or curr_rev < 2:
911:         return None
912:     revs = [int(p["revision"]) for ev in events if isinstance(ev, Mapping) and ev.get("type") == "prd.registered" and isinstance(p := ev.get("payload"), Mapping) and p.get("prd_id") == prd_id and isinstance(p.get("revision"), int) and p["revision"] < curr_rev]
913:     try:
914:         data = json.loads((root / "prd" / f"{prd_id}.rev{max(revs) if revs else (curr_rev - 1)}.json").read_text(encoding="utf-8"))
915:     except (OSError, ValueError, UnicodeError):
916:         return None
917:     return data.get("machine") if isinstance(data, dict) and isinstance(data.get("machine"), dict) else None
918: 
919: 
920: def _ac_passed(ac_node: Mapping[str, Any], res: Mapping[str, Any] | None, *, root: Path, milestone: str, today: date | None) -> bool:
921:     v = ac_node.get("verify") if isinstance(ac_node.get("verify"), Mapping) else {}
922:     kind = v.get("kind")
923:     if kind == "manual":
924:         return today is not None and checklist.manual_status(root, str(ac_node.get("ac_id") or ""), milestone, today=today) == "passed"
925:     if not isinstance(res, Mapping):
926:         return False
927:     if kind == "command":
928:         return not res.get("self_skipped") and res.get("actual_exit") == v.get("expect_exit") and (v.get("expect_code") is None or res.get("actual_code") == v.get("expect_code"))
929:     if kind == "file":
930:         return res.get("actual") is True
931:     if kind == "cases" and not res.get("setup_failed"):
932:         cmap, cases = (res.get("cases") if isinstance(res.get("cases"), Mapping) else {}), (v.get("cases") if isinstance(v.get("cases"), list) else [])
933:         return bool(cases) and all(isinstance(c, Mapping) and isinstance(cid := c.get("id"), str) and isinstance(cr := cmap.get(cid), Mapping) and cr.get("actual_exit") == c.get("expect_exit") and (c.get("expect_code") is None or cr.get("actual_code") == c.get("expect_code")) for c in cases)
934:     return False
935: 
936: 
937: def _retire_predicate_gap(base: Path, subj: str, item: Mapping[str, Any], prd: Mapping[str, Any], traces: Mapping[str, Any], prev_box: list[Any], events: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
938:     kind = item["kind"]
939:     gap = lambda code, detail: {"level": "L1", "gap": True, "code": code, "subject": subj, "detail": detail}
940:     if kind == "additive_only":
941:         if isinstance(prd.get("revision"), int) and prd["revision"] >= 2:
942:             if not prev_box[0]:
943:                 prev_box[0], prev_box[1] = True, _prev_prd_for_closure(base, prd, events)
944:             if prev_box[1] is None:
945:                 return gap("E_ALIGN_RETIRE_REQUIRED", "收口无法读取上一版 PRD，不能证明 additive_only")
946:             ok, reasons = alignment.is_additive_only(prev_box[1], prd, traces.get("req_refs") or (), traces.get("ac_refs") or ())
947:             if not ok:
948:                 return gap("E_ALIGN_RETIRE_REQUIRED", "收口复核 additive_only 失败：" + "；".join(reasons))
949:         return None
950:     rel, raw = item["path"], base / item["path"]
951:     target = raw.resolve()
952:     if not raw.parent.resolve().is_relative_to(base) or ((kind != "absent_file" or not raw.is_symlink()) and not target.is_relative_to(base)):
953:         return gap("E_ALIGN_RETIRE_REQUIRED", f"retires 路径越界：{rel}")
954:     if kind == "absent_file":
955:         return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_file 未满足：文件仍存在 {rel}") if (raw.is_symlink() or target.exists()) else None
956:     if not (raw.is_symlink() or target.exists()):
957:         return None
958:     if not target.is_file():
959:         return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 目标不是普通文件：{rel}")
960:     try:
961:         text = target.read_text(encoding="utf-8")
962:         if kind == "absent_symbol" and alignment.ast_has_symbol(text, item["symbol"]):
963:             return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_symbol 未满足：符号 {item['symbol']} 仍存在于 {rel}")
964:         if kind == "absent_literal" and item["literal"] in text:
965:             return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_literal 未满足：字面量 {item['literal']!r} 仍存在于 {rel}")
966:     except (OSError, UnicodeError, SyntaxError) as exc:
967:         return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 无法解析 {rel}（{exc}）")
968:     return None
969: 
970: 
971: def check_align_retires(
972:     root: Path, milestone: str, prd: Mapping[str, Any], blocks: Sequence[Mapping[str, Any]],
973:     ac_results: Mapping[str, Any], *, events: Sequence[Mapping[str, Any]] = (), strict: bool = True,
974:     deferred_acs: Mapping[str, Any] | None = None, today: date | None = None,
975: ) -> list[dict[str, Any]]:
976:     """M7B T4 / REQ-155：收口时要求 ``kind:align`` 的目标 AC 实跑通过且全部 ``retires[]`` 成立。"""
977:     gaps, base = [], Path(root).resolve()
978:     prd_acs = {a["ac_id"]: a for a in (prd.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str)}
979:     unreach = {i["ac_id"] for i in prd_consistency.unreachable_acs(prd, base)} if (strict and (base / "src").is_dir()) else set()
980:     state: dict[str, Any] = {"temporary": None, "root": None}
981:     prev_box: list[Any] = [False, None]
982:     try:
983:         for block in sorted(blocks, key=lambda b: str(b.get("drawing_id") or "")):
984:             if block.get("milestone") != milestone:
985:                 continue
986:             did = str(block.get("drawing_id") or "")
987:             for task in block.get("tasks") or ():
988:                 if not isinstance(task, Mapping) or task.get("kind") != "align":
989:                     continue
990:                 subj = f"{did}/{task.get('task_id') or ''}"
991:                 if rerrs := alignment.validate_retires(task, f"{subj}/retires"):
992:                     gaps.extend({"level": "L1", "gap": True, "code": e["code"], "subject": subj, "detail": e["message"]} for e in rerrs)
993:                     continue
994:                 traces = task.get("traces") if isinstance(task.get("traces"), Mapping) else {}
995:                 for item in (task.get("declarations") or {}).get("retires") or ():
996:                     if pgap := _retire_predicate_gap(base, subj, item, prd, traces, prev_box, events):
997:                         gaps.append(pgap)
998:                 for ac_id in sorted({a for a in (traces.get("ac_refs") or ()) if isinstance(a, str) and a}):
999:                     if deferred_acs and ac_id in deferred_acs:
1000:                         gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 被延期，收口要求实跑通过"})
1001:                         continue
1002:                     node = prd_acs.get(ac_id)
1003:                     if node is None or ac_id in unreach:
1004:                         gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 缺失或不可达"})
1005:                         continue
1006:                     res = ac_results.get(ac_id)
1007:                     if res is None:
1008:                         v = node.get("verify") if isinstance(node.get("verify"), Mapping) else {}
1009:                         vk = v.get("kind")
1010:                         res = _run_command(v, base, state) if vk == "command" else (_run_cases(v, base, state) if vk == "cases" else (_run_file(v, base) if vk == "file" else None))
1011:                     if not _ac_passed(node, res, root=base, milestone=milestone, today=today):
1012:                         gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 实跑未通过"})
1013:     finally:
1014:         if state.get("temporary") is not None:
1015:             state["temporary"].cleanup()
1016:     return gaps
1017: 
`

## 其余 T4 文件完整 diff（相对 HEAD=e672b80）

`diff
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
diff --git a/src/codist/drawing_prd.py b/src/codist/drawing_prd.py
index a7490ec..589558e 100644
--- a/src/codist/drawing_prd.py
+++ b/src/codist/drawing_prd.py
@@ -11,6 +11,7 @@ import json
 from pathlib import Path
 from typing import Any, Iterable
 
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
@@ -82,6 +85,75 @@ def _unreachable_ac_findings(
     ]
 
 
+def _previous_prd_block(
+    block: dict[str, Any],
+    prd_block: dict[str, Any],
+    events: Iterable[dict[str, Any]] | None,
+    artifact_dir: str | Path | None,
+) -> dict[str, Any] | None:
+    prd_id, curr_rev = prd_block.get("prd_id"), prd_block.get("revision")
+    if not is_str(prd_id) or not isinstance(curr_rev, int) or isinstance(curr_rev, bool) or curr_rev < 2 or artifact_dir is None:
+        return None
+    prev_rev: int | None = None
+    ev_list = list(events) if events is not None else []
+    did, rev = block.get("drawing_id"), block.get("revision")
+    if is_str(did) and isinstance(rev, int) and not isinstance(rev, bool) and rev >= 2:
+        prior_drw = [
+            (int(p["revision"]), int(p["prd"]["rev"]))
+            for ev in ev_list
+            if is_dict(ev) and ev.get("type") == "drawing.validated" and is_dict(p := ev.get("payload"))
+            and p.get("drawing_id") == did and isinstance(p.get("revision"), int) and p["revision"] < rev
+            and is_dict(p.get("prd")) and isinstance(p["prd"].get("rev"), int) and p["prd"]["rev"] < curr_rev
+        ]
+        if prior_drw:
+            prev_rev = max(prior_drw, key=lambda x: x[0])[1]
+    if prev_rev is None:
+        prd_revs = [
+            int(p["revision"]) for ev in ev_list
+            if is_dict(ev) and ev.get("type") == "prd.registered" and is_dict(p := ev.get("payload"))
+            and p.get("prd_id") == prd_id and isinstance(p.get("revision"), int) and p["revision"] < curr_rev
+        ]
+        prev_rev = max(prd_revs) if prd_revs else (curr_rev - 1)
+    path = Path(artifact_dir) / f"{prd_id}.rev{prev_rev}.json"
+    try:
+        data = json.loads(path.read_text(encoding="utf-8"))
+    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
+        return None
+    machine = data.get("machine") if isinstance(data, dict) else None
+    return machine if is_dict(machine) else None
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
+            prev_prd = _previous_prd_block(block, prd_block, events, artifact_dir)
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
@@ -103,6 +175,7 @@ def check_prd_consistency(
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

`

## 	ests/test_alignment_flow.py（回归测试段 L520–645 & L805–末尾）

`python
520: 
521:         # 2) complete 记录：精准放行锥外目标，冻结待对齐目标；独立门（缺签名/未注册 ARCH）仍拒
522:         with tempfile.TemporaryDirectory() as tmp:
523:             root = Path(tmp)
524:             new_cmd = "{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new"
525:             env = _seed_two_pair_repo(root, unclaimed_change=False, new_ac_cmd=new_cmd)
526:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
527:             self.assertEqual(cone["status"], "complete")
528:             events = support.events(root)
529:             self.assertEqual(alignment.pending(cone, events)["drawings"], ["DRW-0001"])
530:             # 锥外 DRW-0002/T01 精准放行；锥内 DRW-0001/T01 冻结 E_ALIGNMENT_REQUIRED
531:             dispatch.impact_gate(root, _spec(root, "DRW-0002/T01"), now=NOW)
532:             with self.assertRaises(dispatch.DispatchError) as exc1:
533:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
534:             self.assertIn("E_ALIGNMENT_REQUIRED", exc1.exception.detail)
535: 
536:             cand = _add_task_to_drawing(
537:                 env["d1"], env["p2"], env["pin_a5"],
538:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
539:                 ac_cmd=new_cmd, test_file="tests/test_alpha_v2.py", module="alpha", symbol="run_v2",
540:                 retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
541:                 t1_ac_refs=["AC-04"],
542:             )
543:             # 独立门：缺 confirmation 签名或未注册 ARCH 仍拒（不因 align 放宽独立门）
544:             unsigned = copy.deepcopy(cand)
545:             unsigned.pop("confirmation", None)
546:             f_uns = drawing.amend_file(_write_candidate(root, unsigned), reason="align", of=1, root=root, today=FIXED_DAY)
547:             self.assertIn("E_CONFIRMATION_MISSING", _codes(f_uns))
548:             self.assertNotIn("E_ALIGNMENT_REQUIRED", _codes(f_uns))
549: 
550:             bad_arch = copy.deepcopy(cand)
551:             bad_arch["architecture"]["arch"] = {"arch_id": "ARCH-0001", "revision": 99, "hash": "0" * 64}
552:             f_bad = drawing.amend_file(_write_candidate(root, _resign(bad_arch)), reason="align", of=1, root=root, today=FIXED_DAY)
553:             self.assertIn("E_ARCH_PIN_UNKNOWN", _codes(f_bad))
554: 
555:             # 注册合法 align rev2：派工 T02(kind:align) 放行，常规 T01(build) 仍冻结；受理 T02 后解除
556:             support.write_placeholder(root, kind="drawing", artifact_id="DRW-0001", revision=2, digest=drawing_hash(cand))
557:             f_ok = drawing.amend_file(_write_candidate(root, cand), reason="align", of=1, root=root, today=FIXED_DAY)
558:             self.assertEqual([i for i in f_ok if i["severity"] == "block"], [], f_ok)
559:             dispatch.impact_gate(root, _spec(root, "DRW-0001/T02"), now=NOW)
560:             with self.assertRaises(dispatch.DispatchError) as exc_t1:
561:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
562:             self.assertIn("E_ALIGNMENT_REQUIRED", exc_t1.exception.detail)
563:             _accept_task(root, "DRW-0001", "T02")
564:             self.assertEqual(alignment.pending(cone, support.events(root))["drawings"], ["DRW-0001"])
565:             self.assertEqual(alignment.pending(cone, support.events(root), drawings={"DRW-0001": cand})["drawings"], [])
566:             dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
567: 
568:     def test_c2(self) -> None:
569:         """c2：记录后新 drawing_id 认领被改 REQ 可注册、依赖待对齐图被拒；既有图新版本改锥内条款被拒、只加锥外新 REQ 放行。"""
570:         with tempfile.TemporaryDirectory() as tmp:
571:             root = Path(tmp)
572:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
573:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
574:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
575:             self.assertEqual(cone["status"], "complete")
576:             self.assertEqual(cone["first_order"]["drawings"], ["DRW-0001"])
577:             self.assertEqual(cone["first_order"]["reqs"], ["REQ-01"])
578: 
579:             # 1) 新 drawing_id (DRW-0003) 认领被改 REQ-01 且无跨图依赖待对齐图 → 真走 drawing.check_file 注册通过！
580:             d3 = _compliant_v7_drawing(
581:                 env["p2"], "DRW-0003", 1, "M1", env["pin_a5"],
582:                 module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"],
583:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py",
584:             )
585:             support.write_placeholder(root, kind="drawing", artifact_id="DRW-0003", revision=1, digest=drawing_hash(d3))
586:             f3 = drawing.check_file(_write_candidate(root, d3), root=root, now=NOW)
587:             self.assertEqual([i for i in f3 if i["severity"] == "block"], [], f3)
588: 
589:             # 2) 新 drawing_id 跨图 depends_on / ref 指向待对齐图 DRW-0001 → E_ALIGNMENT_REQUIRED
590:             d4_dep = copy.deepcopy(d3)
591:             d4_dep["drawing_id"] = "DRW-0004"
592:             d4_dep["tasks"][0]["depends_on"] = ["DRW-0001/T01"]
593:             d4_dep = _resign(d4_dep)
594:             h4_dep = arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0004", modules=["gamma"], block=d4_dep, now=NOW)
595:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(h4_dep))
596: 
597:             d5_ref = copy.deepcopy(d3)
598:             d5_ref["drawing_id"] = "DRW-0005"
599:             d5_ref["architecture"]["entrypoints"] = [{"id": "EP-01", "kind": "api", "ref": {"drawing_id": "DRW-0001", "revision": 1, "entrypoint": "EP-01"}, "auth": "none", "limits": {"timeout_s": 30}}]
600:             d5_ref = _resign(d5_ref)
601:             h5_ref = arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0005", modules=["gamma"], block=d5_ref, now=NOW)
602:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(h5_ref))
603: 
604:             # 3) 既有图纸 DRW-0002 新版本：新增锥覆盖 REQ-01（非 --reason align）→ E_ALIGNMENT_REQUIRED
605:             d2_bad = _add_task_to_drawing(
606:                 env["d2"], env["p2"], env["pin_a5"],
607:                 task_id="T02", kind="build", req_refs=["REQ-01"], ac_refs=["AC-01"],
608:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="beta", symbol="run_bad",
609:                 new_scope={"req_refs": ["REQ-02", "REQ-01"], "ac_refs": ["AC-02", "AC-01"]},
610:             )
611:             support.write_placeholder(root, kind="drawing", artifact_id="DRW-0002", revision=2, digest=drawing_hash(d2_bad))
612:             f2_bad = drawing.amend_file(_write_candidate(root, d2_bad), reason="scope", of=1, root=root, today=FIXED_DAY)
613:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(f2_bad), f2_bad)
614: 
615:             # 4) 既有图纸 DRW-0002 新版本：只新增锥外新 REQ-03/AC-03 → 正常 scope amend 放行！
616:             d2_ok = _add_task_to_drawing(
617:                 env["d2"], env["p2"], env["pin_a5"],
618:                 task_id="T02", kind="build", req_refs=["REQ-03"], ac_refs=["AC-03"],
619:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="beta", symbol="run_req3",
620:                 new_scope={"req_refs": ["REQ-02", "REQ-03"], "ac_refs": ["AC-02", "AC-03"]},
621:             )
622:             support.write_placeholder(root, kind="drawing", artifact_id="DRW-0002", revision=2, digest=drawing_hash(d2_ok))
623:             f2_ok = drawing.amend_file(_write_candidate(root, d2_ok), reason="scope", of=1, root=root, today=FIXED_DAY)
624:             self.assertEqual([i for i in f2_ok if i["severity"] == "block"], [], f2_ok)
625: 
626:             # 5) 锥内图 DRW-0001 普通升版被拒；经 align amend 并受理后，DRW-0004 依赖解除放行
627:             d1_normal = copy.deepcopy(env["d1"])
628:             d1_normal["revision"] = 2
629:             d1_normal["prd"] = env["pin_p2"]
630:             d1_normal["architecture"]["arch"] = env["pin_a5"]
631:             h1_norm = arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0001", modules=["alpha"], block=_resign(d1_normal), now=NOW)
632:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(h1_norm))
633: 
634:             cand_d1 = _add_task_to_drawing(
635:                 env["d1"], env["p2"], env["pin_a5"],
636:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
637:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
638:                 retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
639:                 t1_ac_refs=["AC-04"],
640:             )
641:             _register_drawing(root, cand_d1)
642:             _accept_task(root, "DRW-0001", "T02")
643:             self.assertEqual(arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0004", modules=["gamma"], block=d4_dep, now=NOW), [])
644: 
645:     def test_c3(self) -> None:
...
805:             with contextlib.redirect_stdout(cl_out), contextlib.redirect_stderr(cl_err):
806:                 cl_rc = closure.main(["check", "--milestone", "M1", "--root", str(root), "--now", NOW])
807:             self.assertEqual(cl_rc, 0, cl_out.getvalue() + cl_err.getvalue())
808: 
809: 
810: class AlignmentUnitTest(unittest.TestCase):
811:     """纯 domain 单元覆盖：pending 排序与多任务语义、ast_has_symbol 覆盖函数/类/赋值/导入与嵌套块。"""
812: 
813:     def test_pending_requires_all_align_tasks_accepted_and_ignores_regular_accept(self) -> None:
814:         cone = {
815:             "ledger_seq": 5,
816:             "status": "complete",
817:             "inputs": [{"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "a" * 64}],
818:             "first_order": {"reqs": ["REQ-01"], "acs": ["AC-01"], "components": ["c"], "drawings": ["DRW-0001"], "tasks": ["DRW-0001/T01"], "modules": ["m1"]},
819:             "second_order": {"drawings": ["DRW-0002"], "tasks": ["DRW-0002/T01"], "modules": ["m2"], "adrs": []},
820:         }
821:         drw1_rev2 = {
822:             "drawing_id": "DRW-0001", "revision": 2,
823:             "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
824:             "architecture": {"modules": [{"id": "m1"}]},
825:             "tasks": [
826:                 {"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
827:                 {"task_id": "T02", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
828:                 {"task_id": "T03", "kind": "align", "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
829:             ],
830:         }
831:         drw2_rev1 = {
832:             "drawing_id": "DRW-0002", "revision": 1,
833:             "scope": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]},
834:             "architecture": {"modules": [{"id": "m2"}]},
835:             "tasks": [{"task_id": "T01", "kind": "build", "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]}}],
836:         }
837:         events = [
838:             {"seq": 1, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 1, "task_ids": ["T01"]}},
839:             {"seq": 6, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T01"}},
840:             {"seq": 7, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "reason": "scope", "task_ids": ["T01", "T02", "T03"]}},
841:             {"seq": 8, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T02"}},
842:         ]
843:         docs = {"DRW-0001": drw1_rev2, "DRW-0002": drw2_rev1}
844:         p1 = alignment.pending(cone, events, drawings=docs)
845:         self.assertEqual(p1["drawings"], ["DRW-0001", "DRW-0002"])
846:         self.assertEqual(p1["tasks"], ["DRW-0001/T01", "DRW-0002/T01"])
847:         self.assertEqual(p1["modules"], ["m1", "m2"])
848:         events.append({"seq": 9, "type": "task.accepted", "payload": {"drawing_id": "DRW-0001", "task_id": "T03"}})
849:         # 两参数无 drawings 必须 fail-closed，不靠事件理由猜 align
850:         self.assertEqual(alignment.pending(cone, events)["drawings"], ["DRW-0001", "DRW-0002"])
851:         p2 = alignment.pending(cone, events, drawings=docs)
852:         self.assertEqual(p2["drawings"], ["DRW-0002"])
853:         self.assertEqual(p2["tasks"], ["DRW-0002/T01"])
854:         self.assertEqual(p2["aligned_drawings"], ["DRW-0001"])
855:         # P2-1：DRW-0001 已对齐，只剩 DRW-0002 pending 时不应继续冻结 m1
856:         self.assertEqual(p2["modules"], ["m2"])
857:         self.assertEqual(alignment.dispatch_conflicts(p2, drawing_id="DRW-0003", task="DRW-0003/T01", modules=["m1"]), [])
858:         self.assertTrue(alignment.dispatch_conflicts(p2, drawing_id="DRW-0003", task="DRW-0003/T01", modules=["m2"]))
859: 
860:     def test_ast_has_symbol_covers_defs_classes_assigns_reexports_and_nested_scopes(self) -> None:
861:         src = (
862:             "from .other import reexported as alias_sym\n"
863:             "CONST = 1\n"
864:             "TYPED: int = 2\n"
865:             "def top_fn():\n    pass\n"
866:             "if True:\n"
867:             "    def nested_fn():\n        return 1\n"
868:             "    class NestedBox:\n"
869:             "        if True:\n"
870:             "            def nested_meth(self):\n                pass\n"
871:             "class Box:\n    def meth(self):\n        pass\n"
872:         )
873:         for sym in ("alias_sym", "CONST", "TYPED", "top_fn", "Box", "Box.meth", "nested_fn", "NestedBox", "NestedBox.nested_meth"):
874:             self.assertTrue(alignment.ast_has_symbol(src, sym), sym)
875:         for missing in ("reexported", "gone_fn", "Box.gone", "Box.Box"):
876:             self.assertFalse(alignment.ast_has_symbol(src, missing), missing)
877:         with self.assertRaises(SyntaxError):
878:             alignment.ast_has_symbol("def broken(:", "broken")
879: 
880: 
881: class AlignmentRegressionR2Test(unittest.TestCase):
882:     """M7B T4-FIX1：逐条覆盖 astra r2 的 P1-1..5/7 与 P2-1..4 回归。"""
883: 
884:     def test_p1_1_and_p1_2_pending_kind_and_coverage(self) -> None:
885:         """P1-1 & P1-2：普通 build 升版不清图；align+build 互不干扰；只认领锥外 REQ/AC 的 align 不清锥内项。"""
886:         with tempfile.TemporaryDirectory() as tmp:
887:             root = Path(tmp)
888:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
889:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
890:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
891: 
892:             # (1a) 锥内图 DRW-0001 普通 scope 升版只新增 build 任务并受理 → 不得清掉 DRW-0001
893:             d1_build_only = _add_task_to_drawing(
894:                 env["d1"], env["p2"], env["pin_a5"],
895:                 task_id="T02", kind="build", req_refs=["REQ-01"], ac_refs=["AC-01"],
896:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
897:                 t1_ac_refs=["AC-04"],
898:             )
899:             _register_drawing(root, d1_build_only, reason="scope")
900:             _accept_task(root, "DRW-0001", "T02")
901:             ev = support.events(root)
902:             self.assertEqual(alignment.pending(cone, ev)["drawings"], ["DRW-0001"])
903:             self.assertEqual(alignment.pending(cone, ev, drawings={"DRW-0001": d1_build_only})["drawings"], ["DRW-0001"])
904:             with self.assertRaises(dispatch.DispatchError) as exc_b:
905:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
906:             self.assertIn("E_ALIGNMENT_REQUIRED", exc_b.exception.detail)
907: 
908:         with tempfile.TemporaryDirectory() as tmp:
909:             root = Path(tmp)
910:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
911:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
912:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
913: 
914:             # (1b) 同版新增 align(REQ-01/AC-01) + build(REQ-03/AC-03)：只受理 build 不清图；只受理 align 即解冻
915:             d1_mixed = _add_task_to_drawing(
916:                 env["d1"], env["p2"], env["pin_a5"],
917:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
918:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_v2",
919:                 retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
920:                 new_scope={"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03", "AC-04"]},
921:                 t1_ac_refs=["AC-04"],
922:             )
923:             t3_build = copy.deepcopy(d1_mixed["tasks"][0])
924:             t3_build.update({"task_id": "T03", "kind": "build", "traces": {"prd": env["pin_p2"], "req_refs": ["REQ-03"], "ac_refs": ["AC-03"]}})
925:             d1_mixed["tasks"].append(t3_build)
926:             d1_mixed = _resign(d1_mixed)
927:             _register_drawing(root, d1_mixed, reason="scope")
928:             _accept_task(root, "DRW-0001", "T03")
929:             self.assertEqual(alignment.pending(cone, support.events(root), drawings={"DRW-0001": d1_mixed})["drawings"], ["DRW-0001"])
930:             _accept_task(root, "DRW-0001", "T02")
931:             self.assertEqual(alignment.pending(cone, support.events(root), drawings={"DRW-0001": d1_mixed})["drawings"], [])
932:             dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
933: 
934:         with tempfile.TemporaryDirectory() as tmp:
935:             root = Path(tmp)
936:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
937:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
938:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
939: 
940:             # (2) P1-2：DRW-0001 新增只认领锥外 REQ-03/AC-03 的 align 任务，受理后 REQ-01/DRW-0001 仍必须留在 pending
941:             d1_wrong_cov = _add_task_to_drawing(
942:                 env["d1"], env["p2"], env["pin_a5"],
943:                 task_id="T02", kind="align", req_refs=["REQ-03"], ac_refs=["AC-03"],
944:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="alpha", symbol="run_req3",
945:                 retires=[{"kind": "additive_only"}],
946:                 new_scope={"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03", "AC-04"]},
947:             )
948:             _register_drawing(root, d1_wrong_cov, reason="scope")
949:             _accept_task(root, "DRW-0001", "T02")
950:             pend = alignment.pending(cone, support.events(root), drawings={"DRW-0001": d1_wrong_cov})
951:             self.assertEqual(pend["drawings"], ["DRW-0001"])
952:             self.assertEqual(pend["tasks"], ["DRW-0001/T01"])
953:             with self.assertRaises(dispatch.DispatchError) as exc_cov:
954:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
955:             self.assertIn("E_ALIGNMENT_REQUIRED", exc_cov.exception.detail)
956: 
957:     def test_p1_3_invalid_v2_on_non_mandatory_pair_freezes_all(self) -> None:
958:         """P1-3：不强制 @2 的版本对（仅新增 REQ）上，缺 rationale 的 complete @2 记录必须全冻结 E_ALIGNMENT_REQUIRED。"""
959:         with tempfile.TemporaryDirectory() as tmp:
960:             root = Path(tmp)
961:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True)
962:             # 再注册仅新增 REQ-04 的 PRD rev3 + ARCH rev6（无修改/删除，v2_required=False）
963:             p3 = copy.deepcopy(env["p2"])
964:             p3["revision"] = 3
965:             p3["requirements"].append({"req_id": "REQ-04", "statement": "纯新增四", "origin": "user", "acceptance": ["AC-04B"], "source_refs": ["codist/d#04"]})
966:             p3["acceptance"].append({"ac_id": "AC-04B", "criterion": "纯新增验四", "verify": {"kind": "command", "cmd": "{python} -m unittest tests.test_gamma.Gamma.test_ok", "expect_exit": 0}})
967:             h3 = _register_prd(root, p3)
968:             a6 = copy.deepcopy(env["a5"])
969:             a6["revision"] = 6
970:             a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": h3}
971:             support.append_arch(root, a6)
972:             hp3 = {"prd_id": "PRD-0001", "prd_rev": 3, "arch_id": "ARCH-0001", "arch_rev": 6}
973:             rec, _cone = _write_v2_record(root, env["head_pair"], hp3, env["a5"], a6, level="minor", milestones_aff=["M2"])
974:             # 删掉 rationale，制造 E_IMPACT_SHAPE（不在 CONE_BLOCK_CODES 且 v2_blocked=False）
975:             rec_path = root / "arch" / "impacts" / "PRD-0001.rev3__ARCH-0001.rev6.json"
976:             broken = dict(rec)
977:             broken["rationale"] = ""
978:             rec_path.write_text(json.dumps(broken, ensure_ascii=False, indent=2), encoding="utf-8")
979:             events = support.events(root)
980:             st = arch_impact.level_state(root, events, hp3)
981:             self.assertFalse(st["v2_required"])
982:             self.assertFalse(st["v2_blocked"])
983:             self.assertIn("E_IMPACT_SHAPE", _codes(st["problems"]))
984:             for pt, kw in (
985:                 ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"]}),
986:                 ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"]}),
987:             ):
988:                 got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
989:                 self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))
990: 
991:     def test_p1_4_grant_cannot_skip_pending_alignment(self) -> None:
992:         """P1-4：complete 分支下命中未对齐普通 build 任务的 grant 不得跳过对齐（仍报 E_ALIGNMENT_REQUIRED）。"""
993:         with tempfile.TemporaryDirectory() as tmp:
994:             root = Path(tmp)
995:             env = _seed_two_pair_repo(root, unclaimed_change=False)
996:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
997:             support.write_grant(root, task="DRW-0001/T01", drawings=["DRW-0001"], milestones=["M1"])
998:             # 即使存在有效 grant，未对齐的 DRW-0001/T01 仍被 E_ALIGNMENT_REQUIRED 挡住
999:             with self.assertRaises(dispatch.DispatchError) as exc:
1000:                 dispatch.impact_gate(root, _spec(root, "DRW-0001/T01"), now=NOW)
1001:             self.assertIn("E_ALIGNMENT_REQUIRED", exc.exception.detail)
1002:             # 且确认 minor + complete 下 milestone_confirm 在仍存在 pending 时放行
1003:             self.assertEqual(arch_impact.check_hold(root, "milestone_confirm", events=support.events(root), now=NOW), [])
1004: 
1005:     def test_p1_5_drawing_closed_cannot_bypass_non_complete_or_missing_freeze(self) -> None:
1006:         """P1-5：drawing_closed=True 不得绕过缺记录 / 校验不过 / 非 complete 的全冻结。"""
1007:         with tempfile.TemporaryDirectory() as tmp:
1008:             root = Path(tmp)
1009:             env = _seed_two_pair_repo(root, unclaimed_change=True)
1010:             events = support.events(root)
1011:             # 1) 缺记录 + drawing_closed=True
1012:             for pt, kw in (
1013:                 ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"], "drawing_closed": True}),
1014:                 ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"], "drawing_closed": True}),
1015:             ):
1016:                 got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
1017:                 self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))
1018:             # 2) degraded_unknown + drawing_closed=True
1019:             _rec, cone = _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1020:             self.assertEqual(cone["status"], "degraded_unknown")
1021:             for pt, kw in (
1022:                 ("dispatch_request", {"drawing_id": "DRW-0002", "task": "DRW-0002/T01", "modules": ["beta"], "drawing_closed": True}),
1023:                 ("drawing_register", {"drawing_id": "DRW-0002", "modules": ["beta"], "drawing_closed": True}),
1024:             ):
1025:                 got = arch_impact.check_hold(root, pt, events=events, now=NOW, **kw)
1026:                 self.assertIn("E_ALIGNMENT_REQUIRED", _codes(got), (pt, got))
1027: 
1028:     def test_p1_7_and_p2_4_closure_nested_symbol_and_dangling_symlink(self) -> None:
1029:         """P1-7 & P2-4：收口 absent_symbol 捕获 if True 嵌套定义；absent_file 对悬空符号链接报 E_ALIGN_RETIRE_REQUIRED。"""
1030:         with tempfile.TemporaryDirectory() as tmp:
1031:             root = Path(tmp)
1032:             new_cmd = "{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new"
1033:             env = _seed_two_pair_repo(root, unclaimed_change=False, new_ac_cmd=new_cmd)
1034:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor", milestones_aff=["M1"])
1035:             (root / "tests" / "test_alpha_v2.py").write_text(
1036:                 "import unittest\nfrom codist import alpha\nclass AlphaV2(unittest.TestCase):\n"
1037:                 "    def test_new(self):\n        self.assertEqual(alpha.run(), 'NEW_V2')\n",
1038:                 encoding="utf-8",
1039:             )
1040:             # P1-7：把 old_fn 藏在模块级 if True: 内，收口必须检出 E_ALIGN_RETIRE_REQUIRED
1041:             (root / "src" / "codist" / "alpha.py").write_text(
1042:                 "if True:\n    def old_fn():\n        return 'still_bound'\n\ndef run():\n    return 'NEW_V2'\n",
1043:                 encoding="utf-8",
1044:             )
1045:             retires = [
1046:                 {"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"},
1047:                 {"kind": "absent_file", "path": "src/codist/legacy_drop.py"},
1048:             ]
1049:             cand = _add_task_to_drawing(
1050:                 env["d1"], env["p2"], env["pin_a5"],
1051:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1052:                 ac_cmd=new_cmd, test_file="tests/test_alpha_v2.py", module="alpha", symbol="run_v2",
1053:                 retires=retires, t1_ac_refs=["AC-04"],
1054:             )
1055:             _register_drawing(root, cand)
1056:             _accept_task(root, "DRW-0001", "T02")
1057:             gaps_sym = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
1058:             self.assertEqual([g["code"] for g in gaps_sym], ["E_ALIGN_RETIRE_REQUIRED"])
1059:             self.assertIn("old_fn", gaps_sym[0]["detail"])
1060: 
1061:             # P2-4：删除 old_fn 后，在 src/codist/legacy_drop.py 放置指向已删除仓内目标的悬空链接
1062:             (root / "src" / "codist" / "alpha.py").write_text("def run():\n    return 'NEW_V2'\n", encoding="utf-8")
1063:             link_path = root / "src" / "codist" / "legacy_drop.py"
1064:             missing_target = root / "src" / "codist" / "deleted_target.py"
1065:             try:
1066:                 os.symlink(missing_target, link_path)
1067:                 real_symlink = True
1068:             except OSError:
1069:                 real_symlink = False
1070:             if real_symlink:
1071:                 gaps_link = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
1072:             else:
1073:                 orig_is_symlink, orig_resolve = Path.is_symlink, Path.resolve
1074:                 raw_norm = (root.resolve() / "src" / "codist" / "legacy_drop.py")
1075:                 tgt_norm = (root.resolve() / "src" / "codist" / "deleted_target.py")
1076:                 with (
1077:                     mock.patch.object(Path, "is_symlink", lambda self: True if self == raw_norm else orig_is_symlink(self)),
1078:                     mock.patch.object(Path, "resolve", lambda self, *a, **k: tgt_norm if self == raw_norm else orig_resolve(self, *a, **k)),
1079:                 ):
1080:                     gaps_link = closure.check_align_retires(root, "M1", env["p2"], [cand], {}, events=support.events(root), today=FIXED_DAY)
1081:             self.assertEqual([g["code"] for g in gaps_link], ["E_ALIGN_RETIRE_REQUIRED"])
1082:             self.assertIn("legacy_drop.py", gaps_link[0]["detail"])
1083: 
1084:     def test_p2_2_existing_drawing_keeps_historical_claim_and_adds_outside_req(self) -> None:
1085:         """P2-2：记录后新建 DRW-0003 认领 REQ-01，其 rev2 原样保留 REQ-01 仅新增锥外 REQ-03 必须放行；修改旧任务仍拒。"""
1086:         with tempfile.TemporaryDirectory() as tmp:
1087:             root = Path(tmp)
1088:             cmd_g = "{python} -m unittest tests.test_gamma.Gamma.test_ok"
1089:             env = _seed_two_pair_repo(root, unclaimed_change=False, add_req3=True, new_ac_cmd=cmd_g)
1090:             _seed_plan(root, {"REQ-01": "M1", "REQ-02": "M2", "REQ-03": "M1"}, [{"id": "M1", "after": []}, {"id": "M2", "after": []}])
1091:             _write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"], level="minor")
1092:             d3 = _compliant_v7_drawing(
1093:                 env["p2"], "DRW-0003", 1, "M1", env["pin_a5"],
1094:                 module="gamma", req_refs=["REQ-01"], ac_refs=["AC-01"],
1095:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py",
1096:             )
1097:             _register_drawing(root, d3)
1098:             # rev2 原样保留 T01(REQ-01/AC-01)，仅新增锥外 T02(REQ-03/AC-03) → scope amend 必须放行
1099:             d3_v2_ok = _add_task_to_drawing(
1100:                 d3, env["p2"], env["pin_a5"],
1101:                 task_id="T02", kind="build", req_refs=["REQ-03"], ac_refs=["AC-03"],
1102:                 ac_cmd=cmd_g, test_file="tests/test_gamma.py", module="gamma", symbol="run_req3",
1103:                 new_scope={"req_refs": ["REQ-01", "REQ-03"], "ac_refs": ["AC-01", "AC-03"]},
1104:             )
1105:             support.write_placeholder(root, kind="drawing", artifact_id="DRW-0003", revision=2, digest=drawing_hash(d3_v2_ok))
1106:             f_ok = drawing.amend_file(_write_candidate(root, d3_v2_ok), reason="scope", of=1, root=root, today=FIXED_DAY)
1107:             self.assertEqual([i for i in f_ok if i["severity"] == "block"], [], f_ok)
1108: 
1109:             # 反例：若 rev2 改动了涉及 REQ-01 的历史任务 T01，仍必须报 E_ALIGNMENT_REQUIRED
1110:             d3_v2_mod = copy.deepcopy(d3_v2_ok)
1111:             d3_v2_mod["tasks"][0]["title"] = "改写旧 REQ-01 任务"
1112:             d3_v2_mod = _resign(d3_v2_mod)
1113:             h_mod = arch_impact.check_hold(root, "drawing_register", events=support.events(root), drawing_id="DRW-0003", modules=["gamma"], block=d3_v2_mod, now=NOW)
1114:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(h_mod))
1115: 
1116:     def test_p2_3_unhashable_retires_kind_returns_error_not_typeerror(self) -> None:
1117:         """P2-3：retires=[{"kind": []}] 等不可哈希 kind 必须返回 E_ALIGN_RETIRE_REQUIRED，不得抛 TypeError。"""
1118:         for bad_kind in ([], {}, None, 123):
1119:             with self.subTest(kind=bad_kind):
1120:                 task = {"task_id": "T02", "kind": "align", "declarations": {"retires": [{"kind": bad_kind}]}}
1121:                 self.assertEqual(_codes(alignment.validate_retires(task)), ["E_ALIGN_RETIRE_REQUIRED"])
1122: 
1123: 
1124: if __name__ == "__main__":  # pragma: no cover
1125:     unittest.main()
`
