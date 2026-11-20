# 独立复审：ARCH-0001 rev25（r2）

只读复审。先读 `codex-review-rev25.md`，核对 1 条 P1 与 2 条 P2 是否修复。**只报**会阻止 ARCH rev25 注册的 P0/P1；纯加固列 P2。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `arch/ARCH-0001.md`（已应用 rev25 草案）、`arch/ratchet.json`、`arch/ratchet-baselines/ARCH-0001.rev25.json`
- `dispatch/C10-M7/ARCH-0001.rev25.draft.md`、`rev25-meta.json`
- 授权事件 `ledger/current.jsonl` seq294（rev25）

## 核对

1. `teaching.layer` 从 domain→service 是否在 `confirmation.reason` 里明确写出；其余组件/层定义是否与 rev24 逐字一致。
2. `current_state` 是否只新增 7 条（13→20），没有重复 7 条。
3. `drawing_relations.py` 已从基线移除（实测 400）；`dispatch.py` 791/800、`ledger_store.py` 499/800、`submit.py` 690/800 的额度是否只覆盖增长。
4. `arch check` 是否 0 error（允许 1 条预算未校准 warning）；grant seq294 是否绑定 rev25 的父锚、目标基线摘要与额度变化。
5. 是否还有未交付模块被写成 existing、或扫描到的其他放行旁路。
