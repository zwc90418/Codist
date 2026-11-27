# C10-M7 · ARCH rev24 容量与模块登记复审

## 背景

T01 已实现 `worker_config`，需要 ARCH rev24 做两件事：

1. 把 `worker_config` 从 `planned` 改为 `existing`，并补一条 `current_state` 证据；
2. 为 M7 施工中会合理增长的 7 个既有模块登记审批上限（只加 `approval.lines`，不改 `lines`）。

这不是功能设计变更；请审“是否只做了这两件事、证据是否成立、有没有借容量审批放宽实现判据”。

## 要读

- `dispatch/C10-M7/ARCH-0001.rev24.draft.md`
- `dispatch/C10-M7/ARCH-0001.rev24.baseline.json`
- `dispatch/C10-M7/rev24-meta.json`
- `arch/ARCH-0001.rev23.md`（对比基线）
- `arch/ratchet-baselines/ARCH-0001.rev23.json`（对比基线）
- `drawings/DRW-0020.md` T01-T06、`drawings/DRW-0021.md` T01-T06 的 deliverables（容量上限的依据）
- `src/codist/worker_config.py`（证据行）

## 判定点

1. 机器块相对 rev23 是否**只**改了 `revision`、`worker_config.status`、新增的 `current_state` 一条；组件/层/其他模块/`gaps`/`target_state`/`prd` 是否逐字不变。
2. `current_state` 证据是否指向真实存在的 `src/codist/worker_config.py` 行号，且该行确实是类型映射权威。
3. 候选基线相对 rev23 是否**只**给 7 个 row 增加 `approval`，`lines` 全部未变；`approval.lines` 是否高于 baseline 行数且与 `rev24-meta.json` 的 `changes` 一致。
4. 7 个上限是否都能对应到 M7 已有 drawing deliverables（doctor/ledger_shapes/dispatch/ledger_core/closure/review_checks/drawing）；若某个上限没有任务依据，点名。
5. marker path / sha256 是否等于候选基线实际字节；`rev24-meta.json` 的 `arch_hash` 是否等于 draft 机器块内容哈希；`confirmation` 是否 supervisor 代签且带 capability_ref/reason。
6. 有没有其他文件被改、有没有把 `approval` 当成“绕过 ratchet”而不绑定 grant 的迹象；grant 由督导在注册前单独写。

## 边界

只读；不跑套件；不改文件。结论落 `dispatch/C10-M7/codex-review-rev24.md`，最后 `REVIEW: pass|block`。若认为某个前瞻上限缺任务依据，按 P1/P2 点名，不要整体否决 T01。
