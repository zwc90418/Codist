# 修复轮 2 复核（督导，2026-11-01）

> 对象：`dispatch/M1-CLOSE/repair-2-2026-11-01.md`（里程碑 rev 与 plan 钉版）。施工：DSH 子代理 `1c769fbf`。
> 结论：**能收**。R2-01…R2-05 全 0；全量 **850 tests OK / 0 skip**；codex 只读复评（`稳定` / `gpt-6-astra` / high）「未发现阻断」。

## 1. 修成了什么

| 项 | 改法 | 证据 |
|---|---|---|
| `object.rev` 写死 1 | `milestones.py` 新增 `next_rev(events)`：取 `milestones.confirmed` 的 `object.rev` 最大值 +1（空账本=1） | 连续 confirm 测试断言 rev `[1, 2]`；历史 12 条未改写 |
| plan 钉 rev11 | 真跑 `milestones confirm`：写 seq 64 `object.rev=2`、`payload.prd_rev=12`；`plan.milestones.json` 钉 rev12 | diff 仅 `prd.rev`/`prd.hash` 两行，61 条 REQ→M 映射逐字未变 |

## 2. 督导自验

| 检查 | 结果 |
|---|---|
| R2-01 `tests.test_milestones` | 0，14 tests |
| R2-02 `milestones check` | 0 |
| R2-03 `milestones confirm` | 0，seq 64，rev2 / prd_rev 12 |
| R2-04 `plan --check` | 0 |
| R2-05 全量 | **850 OK / 0 skip** |
| `ledger verify --full` / `prd_revision scan` | 0 / pass |
| plan 的 prd | `rev 12`、`hash 1eb25598…` |

## 3. 已知边界

- confirm **非幂等**（每次追加事件并递增 rev）；这是既有语义，本轮未改，已在收据与测试写明。
- `milestones check` 仍只校验草稿，落盘 plan 的漂移没有门禁看着（记入 `docs/M2-INPUT-GAPS.md` P-4）。
- `scope_drift` 对 `plan.milestones.json`、`ledger/current.jsonl` 这类校验器产物固定报 `E_OWNER_UNKNOWN`；属工具口径，不是本轮越界。
- 未跑干净 clone（本轮只改 `src/codist/milestones.py` 与两个派生文件）。
