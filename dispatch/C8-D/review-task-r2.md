# 评审任务：ARCH-0001 rev21 复审（r1 的 P1-1/P2-1/P2-2/P2-3/P2-4/P3-1）

先读 `dispatch/C8-D/codex-r1.md` 与 `dispatch/C8-B/report-r5.md`。只读；可跑单个测试模块；不跑全量。

本轮做了两件事：
A. 代码侧（C8-B r5）：`load_checker` 从 `drawing_inputs`(io) 移到 `drawing_audit`(service)，六个检查器改成 `match` 分支里的显式 import；`drawing_inputs.load_milestone_after` 只返回直接 `after` 边，全序/闭包判定移到纯函数 `plan_model.milestone_ancestors`。
B. 文档侧：rev21 注记按你的 P2-2/P2-4/P3-1 改了（49 = 32 + 10 + 7；增长判据写明「超过登记基线且无覆盖审批才拒」；§2.1 范围句改成分快照口径；confirmation 理由列全 4 个新模块）；并按 P2-1 如实登记「5 个模块归 service 后仍直接读盘」的存量债与「静态门只覆盖 Import/ImportFrom」的边界。

## 请确认

1. P1-1 是否关掉：`drawing_inputs` 里是否确实没有动态加载/无 service 依赖；`drawing_audit` 的显式 import 是否让 `checklist`/`drawing_relations`/`prd_revision`/`ownership` 这些依赖在静态扫描里可见；`arch check` 0 error 是否意味着静态边真的干净。
2. P2-3 是否关掉：并行里程碑但目标可排序 → 不误报；计划不可读/环/未知前置 → 各自的码与文案仍区分得开；`E_ENTRY_REF_NO_DEPENDENCY` 的语义有没有被悄悄放宽。
3. P2-2/P2-4/P3-1 的文案是否已与事实一致（49 的三段去向、增长判据、§2.1 口径、confirmation 四模块）。
4. P2-1 的登记是否诚实：五个模块仍直接读盘这件事写在 ARCH 里而不是只在报告里；有没有把「没搬的读盘」写成「已搬」。
5. 有没有**新**的 P0/P1（例如 `load_checker` 移走后 `drawing_inputs` 的装载职责是否被抽空、`milestone_ancestors` 的闭包在环/自引用上的行为）。

P2/P3 合并 ≤5 行。最后一行 `REVIEW: pass` 或 `REVIEW: blocked`（只有 P0/P1 才 blocked）。
