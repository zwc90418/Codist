# M7B T4 独立只读评审任务书（r1）

你是独立只读评审者（**禁止运行测试套件**，只读代码、`git diff` 与设计文档）。

## 审阅范围

只审本轮 M7B T4 的变更与设计文档 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` §2（约束与余量表）及 §3 `T4`（189–212 行）、`prd/PRD-0001.rev36.json` 的 `REQ-155` / `AC-181` 的逐条对应关系。

本轮触及文件：
- 新建：`src/codist/alignment.py`（domain，≤340 行）、`tests/test_alignment_flow.py`
- 修改：`src/codist/impact_points.py`、`src/codist/arch_impact.py`（净增 ≤0）、`src/codist/drawing_schema.py`（只同行改）、`src/codist/drawing.py`（只同行改）、`src/codist/drawing_prd.py`、`src/codist/closure.py`、`src/codist/declarations.py`（B-08 单次授权，新增 `@7` 可选键 `retires`）、`docs/DRAWING-CODES.md`

说明：
1. `declarations.py` 按 B-08 单次开发授权加入 `@7` 可选键 `retires`（保留存量 21 键 `DECLARATION_KEYS` 兼容 `tests/test_declaration_model.py`）。
2. `ledger_core.py` 不在 T4 写集内（其第 685 行仍限制 `drawing.validated.reason` 为 `repair`/`scope`），故 `drawing.py` 在 `amend --reason align` 写账本事件时不传非法 `reason="align"`，改由 `arch_impact` 加载哈希核验过的已注册图纸快照传给 `alignment.pending(cone, events, drawings=...)` 精确识别 `kind: "align"` 任务。

## 逐条核对清单

1. `alignment.pending(cone, events)`：锥内 `first_order ∪ second_order` 图纸/任务中尚未被已受理 `align` 任务覆盖的部分；纯 domain、零 I/O、零时钟、全集合显式排序。
2. `impact_points` 在 `drawing_register` / `dispatch_request` 的 fail-closed 局部隔离：记录缺失/校验不过/`status != "complete"` 冻结常规 `build`/`fix`（`E_ALIGNMENT_REQUIRED`）；有效且 `complete` 只冻结与 `pending` 有交集的目标；收敛动作永远放行（且独立门仍生效）。
3. 记录后注册的图纸：锥内图新版本只能 `--reason align`；新 `drawing_id` 可含被改 REQ、跨图 `ref`/`depends_on` 指向待对齐集合报 `E_ALIGNMENT_REQUIRED`；既有图新版本改/增锥覆盖条款须 `--reason align` + `impact@2`，只加锥外新 REQ 放行。
4. `TASK_KINDS` 加 `align`；`declarations.retires` 非空对象数组四谓词（`absent_symbol{path,symbol}`、`absent_literal{path,literal}` `len>=3`、`absent_file{path}`、`additive_only`）；伪造 `additive_only` 经 `slice_digest` 判并报 `E_ALIGN_RETIRE_REQUIRED`；注册期 `drawing_prd._unreachable_ac_findings` 仅豁免 `align` 认领目标 AC；收口期 `closure.check_align_retires` 要求目标 AC 实跑通过且全部 `retires[]` 成立。
5. `drawing.py` 的 `amend --reason` 接受 `align`（同行改）；行数余量与层级方向满足 §2。

## 过度工程红线

- 只按设计原文要求审核真实缺陷与契约漏洞；不要求为低概率边缘事件额外增加抽象层、缓存、扫描或双写；同一行为优先改动面小的实现。

## 输出格式要求

请给出逐条核对结论、按 P0/P1/P2/P3 分类的问题清单（每条标明文件:行号、问题与最小修法），并在末尾严格输出两行：

```
P0=<n> P1=<n> P2=<n> P3=<n>
CONCLUSION: pass|fail
```
