# 待办（等图纸或后续里程碑处理）

> 这里只记**已确认要做、但现在不做**的项；每条写清触发时机与验收方式。
> 当前里程碑：M1（PRD + 账本 + 图纸校验）。图纸校验器已落地；`drawings/DRW-0001.md` 已通过 list 自检，待操作员确认后跑 full 并落产物。

## 等操作员处理

- [ ] **确认 `drawings/DRW-0001.md`**：`drawing_hash = 9627d3be06bb9edbc957f3b742b8830149656e14a853e14762b97f24b8eed4fa`；确认后加 `confirmation{by:"operator",at,drawing_hash}`，再跑 `codist.drawing check`。
- [ ] **PRD rev2：同步码表计数**：REQ-05 与 AC-11 写"24 个 reason code"，实现已补到 25（`E_REGISTRY_MISMATCH`，注册一致性）。rev2 里改成 25，并重新确认、注册；图纸 `DRW-0001` 的 `prd.hash` 与 `traces.prd.hash` 随之更新并升 revision。

## 等下一版图纸 / M2

- [ ] **文档样例改用保留 id**：`docs/PRD.draft.md` 与 `docs/DRAWING.draft.md` 的样例都是 `PRD-0001` / `DRW-0001`，与真实注册的 PRD-0001 冲突（`prd check docs/PRD.draft.md` 报 `E_REVISION_REWRITTEN`）。改为 `PRD-9001` / `DRW-9001`，并同步重算样例哈希；DRAWING 样例还要补 `milestone` / `scope` 与每个任务的 `deliverables` / `expected` / `must_not`，否则通不过现行校验。
- [ ] **图纸 registry 与账本缺事件**：若 registry 有条目但账本没有 `drawing.validated` 事件，当前会在 commit 时补事件（把账本当派生物）；这与"账本是主判据"相反。M2 前要么拒绝并给重建命令，要么明确 registry 可作为冷启动缓存。
- [ ] **跨进程锁测试**：用独立进程持锁，验证第二个写者收到 `LedgerBusy`、CLI 返回 4。当前测试只覆盖单进程与 mock。
- [ ] **剩余 28 类事件的 payload 形状校验**：`ledger.validate_payload` 目前只约束 `prd.registered` 与 `drawing.validated`；事件生产者落地时逐类补。
- [ ] **账本 `verify` 命令**：`ledger verify --full / --schema / --payload-limit / --refs-committed`；当前只有 `verified_events()` 供 check 使用。
- [ ] **分段轮转与归档**：8 MiB / 20000 条、HEAD 段边界、归档不可变；M1 只有单段。

## 等数据量上来后

- [ ] **PRD 产物体积**：`confirmation.projection` 让 PRD 从 ~540 行涨到 ~1090 行，注册产物 ~29 KB。若后续 PRD 普遍超过 100 条 AC，再评估把投影放独立 sidecar（需改契约）。
- [ ] **snapshot 生成**：目前 `snapshot_seq` 恒为 0；归档轮转时再实现。

## 工具性小项

- [ ] **`prd confirm` 辅助命令**：自动把当前 req/ac 写入 `projection`、重算 digest，减少手改出错。
- [ ] **`register` 的 `--json` 输出**：目前成功/失败都是 JSON，但人类可读版（差异、下一步）还没做。
- [ ] **写图 skill 接入 DSH**：`skills/codist-drawing/SKILL.md` 已是仓库内 agent 说明，但还没注册进 DSH 技能目录；封装时把 frontmatter 与触发条件接到技能清单。
