# M7B T4：对齐流与可解析 `kind: align`

仓库 `F:\codist`。先读 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` 的 §2（硬约束、余量表）与 §3 任务 `T4`（189–212 行）——那是本任务的唯一需求源；再读 T3 已落地的 `src/codist/impact_cone.py`、`impact_points.py`、`slice_digest.py`、`drawing_schema.py`、`declarations.py`、`drawing_prd.py`、`closure.py`。开工前先确认 `git log -1` 是 T2+T3 的提交且工作树干净；不干净就停手写回执，不要覆盖别人的改动。

## 写集与禁区

写集：`src/codist/alignment.py`（**新建**，domain，≤340 行）、`src/codist/impact_points.py`、`src/codist/arch_impact.py`（净增 ≤0）、`src/codist/drawing_schema.py`（只同行改）、`src/codist/drawing.py`（只同行改）、`src/codist/drawing_prd.py`、`src/codist/closure.py`、`src/codist/drawing_codes.py`（用 T1 余量）、`src/codist/declarations.py`（见下）、`docs/DRAWING-CODES.md`、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_alignment_flow.py`（**新建**）、`dispatch/M7B/T4/**`。

另允许 `tests/test_m6_review.py` **只修夹具播种**（T2-FIX5 记录的四条：`_seed_registries` 骨架缺 PRD schema / ARCH 必需结构 / 图纸依赖字段）。不得放宽断言、不得删用例、不得改门禁；若判断四条不是夹具问题而是真实缺陷，如实写进回执并停下等督导，不要改产品语义迁就测试。

**设计写集外的唯一例外**：`declarations.py` 需加 `retires` 声明键（现 21 键闭集无此键，98 行余量足够）。按设计原文 `declarations.retires` 落地；`since_schema` 取当前 `@7`，只增可选键，不改既有键语义。在回执里记 `B-08`（设计优先、单次开发授权），不要改成复用 `retire` 或另造字段名。

禁区：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`src/codist/next.py`、`next_model.py`、`closure_model.py`、`docs/TODO.md`、`drawings/DRW-0016.md`、其他 `dispatch/` 目录。

## 过度工程红线

只实现设计原文写明的行为与它的可复现测试。评审提出的"为低概率事件再加一层抽象/缓存/扫描/双写"一律不采纳，记 `rejected-overengineering` 与理由；同一行为有两种写法选改动面小的。不要顺手重构无关模块。

## 必须交付的行为（设计 §3 T4 逐条）

1. `alignment.pending(cone, events)`：锥内 `first_order ∪ second_order` 的图纸/任务里，尚未被"已受理 `align` 任务"覆盖的部分；纯 domain、零 I/O、全集合显式排序。
2. `impact_points` 在 `drawing_register` / `dispatch_request` 的 fail-closed：
   - 影响面记录缺失/校验不过/`status != "complete"` → 常规 `build`/`fix` 冻结 `E_ALIGNMENT_REQUIRED`；
   - 记录有效且 `complete` → 只冻结与 `pending` 有交集的目标；
   - 收敛动作永远放行：`impact_cone record`、`arch register`、`milestones confirm`、`drawing amend --reason align`、`kind:"align"` 的派工与评审。
3. 记录之后注册的图纸：
   - 锥内图的新版本：只能 `drawing amend --reason align`；
   - 新 `drawing_id`：钉当前对 PRD/ARCH；自身 `scope` 可含被改 REQ；跨图 `ref`/`depends_on` 指向待对齐集合时报 `E_ALIGNMENT_REQUIRED`；
   - 既有图新版本：不得借新版本豁免锥覆盖条款的新增/修改；只新增锥外 REQ/AC 放行；改锥覆盖条款必须 `--reason align` + `impact@2`。
4. `TASK_KINDS` 加 `align`；`declarations.retires` 非空对象数组，四谓词：`absent_symbol{path,symbol}`、`absent_literal{path,literal}`（`literal` ≥3）、`absent_file{path}`、`additive_only`。
   - 注册时：`drawing_prd._unreachable_ac_findings` 对 `align` 任务认领目标 AC 豁免"目标已可达"；伪造 `additive_only`（改/删既有条款）报 `E_ALIGN_RETIRE_REQUIRED`。
   - 收口时：`closure.py` 要求目标 AC 实跑通过且全部 `retires[]` 成立（AST 确认符号/文件已删、文本不含字面量）。
5. `drawing.py` 的 `amend --reason` 接受 `align`（同行改）。`docs/DRAWING-CODES.md` 与能力基线同步。

## 测试（`tests/test_alignment_flow.py`，全部离线）

至少覆盖设计 210 行列出的 5 组：`degraded_unknown` 全冻结 vs `complete` 精准放行；记录后新 `drawing_id` 认领被改 REQ 可注册、依赖待对齐图被拒；既有图新版本新增锥覆盖 REQ 被拒、只加锥外新 REQ 放行；伪造 `additive_only` 被拒；`align` 任务从"注册时新 AC 未通过"到"删旧符号、改实现后收口通过"全闭环。

## 验收（实跑，贴命令与退出码）

仓库根 `F:\codist`，PowerShell 用 `py -3.12`，`$env:PYTHONPATH='src'`：

- `py -3.12 -m unittest tests.test_alignment_flow tests.test_arch_impact_gate tests.test_milestone_hold tests.test_drawing_amend tests.test_layers -v`
- `py -3.12 -m codist.arch check`
- `py -3.12 -m codist.impact_cone check`
- `py -3.12 -m unittest tests.test_code_capability_trace`
- 最后跑一次全量：`py -3.12 -m unittest discover -s tests -t .`（必须全绿；失败先判断是否本轮引入）

## 独立评审（自己发起）

```
codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M7B/T4/review/codex-r1.md - < dispatch/M7B/T4/review-task-r1.md
```

评审任务书要求：只审本轮 diff 与设计 T4 逐条对应；给 `P0=n P1=n P2=n P3=n` 与 `CONCLUSION:`；按过度工程红线判断。P0/P1/P2 修完复审（r2…），最多 4 轮；只剩拒绝项时列"评审分歧"继续。P3 记录不阻塞。

## 提交（评审 P0/P1/P2=0 或仅剩分歧）

只暂存本任务精确路径（上面的写集，加 `src/codist/declarations.py`），一次提交；不得 `git add -A`，不得动 `docs/TODO.md`、`drawings/DRW-0016.md`、其他 `dispatch/`。提交信息：

`M7B T4：对齐流、kind:align 与 retires 谓词（astra P0/P1/P2=0）`

## 回执

`dispatch/M7B/T4/report.md`：`STATUS: fixed|partial`；设计 5 条逐条落点与测试名；实跑命令/退出码/全量结果；触及文件改前改后行数（对照 §2.3）；`B-08`；评审结论行；提交哈希；`rejected-overengineering` 与"评审分歧"；未决项。
