# 待办（等图纸或后续里程碑处理）

> 这里只记**已确认要做、但现在不做**的项；每条写清触发时机与验收方式。
> 当前里程碑：M1（PRD + 账本），图纸尚未开始。

## 等图纸校验器落地后

- [ ] **文档样例改用保留 id**：`docs/PRD.draft.md` 与 `docs/DRAWING.draft.md` 的样例都是 `PRD-0001` / `DRW-0001`，与真实注册的 PRD-0001 冲突（`prd check docs/PRD.draft.md` 现在报 `E_REVISION_REWRITTEN`）。改为 `PRD-9001` / `DRW-9001`，并同步重算样例哈希、DRAWING 的 `traces.prd.hash` 与测试里的常量。
- [ ] **图纸 validator 的 `traces.prd.hash` 交叉核对**：图纸必须拒绝 `prd.hash` 与 registry / 账本事件不一致的 PRD，和本次 PRD 的三方核对同一口径。

## 等 M2（supervisor / dispatch）

- [ ] **跨进程锁测试**：用独立进程持锁，验证第二个写者收到 `LedgerBusy`、CLI 返回 4。当前测试只覆盖单进程与 mock。
- [ ] **剩余 28 类事件的 payload 形状校验**：`ledger.validate_payload` 目前只约束 `prd.registered`；事件生产者落地时逐类补。
- [ ] **账本 `verify` 命令**：`ledger verify --full / --schema / --payload-limit / --refs-committed`；当前只有 `verified_events()` 供 check 使用。
- [ ] **分段轮转与归档**：8 MiB / 20000 条、HEAD 段边界、归档不可变；M1 只有单段。

## 等数据量上来后

- [ ] **PRD 产物体积**：`confirmation.projection` 让 PRD 从 ~540 行涨到 ~1090 行，注册产物 ~29 KB。若后续 PRD 普遍超过 100 条 AC，再评估把投影放独立 sidecar（需改契约）。
- [ ] **snapshot 生成**：目前 `snapshot_seq` 恒为 0；归档轮转时再实现。

## 工具性小项

- [ ] **`prd confirm` 辅助命令**：自动把当前 req/ac 写入 `projection`、重算 digest，减少手改出错。
- [ ] **`register` 的 `--json` 输出**：目前成功/失败都是 JSON，但人类可读版（差异、下一步）还没做。
