# C10-ARCH23 决策单：D-C8-RATCHET-BASELINE 的修法（需要操作员拍板）

> 状态：**未实施**。这是 C10 唯一剩下的债（`docs/TODO.md` 的 `D-C8-RATCHET-BASELINE`，
> 原到期：ARCH rev23 前）。①②④⑤⑥ 已完成并提交，全量 3186 tests OK。

## 1. 现状（实测）

- `arch/ratchet.json` 由 **工作区**直接读取（`src/codist/arch_ratchet.py:31`）；
- `_valid_approval` 只校验 `capability_ref` 是**非空字符串**（`:21-25`）；
- `arch_review.check_ratchet` 只要 `approval.lines >= actual` 就给
  `W_ARCH_RATCHET_APPROVED`，不核审批来源（`:286-291`）；
- 后果：候选可以在**同一次改动**里把 `lines` 抬到实测值、并自造一个非空
  `capability_ref`，从而既无 `E_ARCH_RATCHET_GROWTH` 也无 warn 的阻塞力；
  删文件同名重建也能复用旧额度。
- 当前 46 条基线、其中 5 条带 operator approval；`arch check` 的 4 条
  `W_ARCH_RATCHET_APPROVED` 就是这条通道在正常工作。

## 2. 三条路线（astra 设计意见，见 `dispatch/C10-DESIGN/astra-design.md` §B）

| 路线 | 能否真正堵住 | 改动面 | 与现有 schema 的冲突 | 测试成本 |
|---|---|---|---|---|
| A. ARCH `@5` + 顶层 `ratchet_baseline{format,sha256}` + 固定目录的基线快照 + 账本授权事件（`grant.recorded` 绑 `{arch_id,target_rev,parent_baseline_sha256,changes}`）+ 首次建锚单独验收 | **5/5** | 大（`arch_schema`/`arch_register`/`arch_snapshot`/`review_checks`/`ledger_shapes` + 测试） | 需把 `codist/arch@4` 升 `@5`；`@1–@4` 只读兼容 | 高（拒绝/重放/并发用例） |
| B. 只复核 `approval.capability_ref`（绑 `grant.recorded`） | 2/5 | 中 | 无（但“直接抬 lines”不进审批分支） | 中 |
| C. 维持现状，把本条改成显式“已接受残留债”，给 owner/到期 | 0/5 | 无 | 无 | 无 |

> astra 明确：B 单独不够，因为候选可直接抬 `lines` 而不进审批分支；A 是唯一能把
> “生效额度来自哪一版、谁有权放宽、何时退役”一起约束的路线。A 的代价是 **ARCH 契约
> 版本升 `@5`**，属于“大架构/契约调整”。

## 3. 我的建议

- **倾向 A**：它符合这条债登记时写的“两者都要动 schema，单独一轮做”，也符合
  R1（ratchet 不可自抬）与 R10（决策记录）的口径；
- 但 A 需要改 ARCH 契约版本与注册门，影响面大，按操作员“只在大架构/大功能调整时停下”
  的指示，我在这里**停住等拍板**，不自行升 `@5`。
- 若操作员同意 A：建议单独开 `dispatch/C10-ARCH23/`，先做“首次建锚”（把当前 46 条
  与 5 条额度固定下来），再实施拒绝/重放测试，最后用 rev23 注册；预计 1–2 个工作日。
- 若操作员选 C：我会把 `D-C8-RATCHET-BASELINE` 标成“已接受残留债（owner=operator，
  到期=下次 ARCH 契约修订）”，不再声称 rev23 前会清。

## 4. 需要回答

1. 是否同意 **A（ARCH `@5`）**？还是选 B/C？
2. 若选 A，是否授权我按 astra 的设计**起草 `@5` 契约并改注册门**（不改 PRD、不新增 REQ）？
3. ③ 未定时，M7 施工是否可以先开（清债只剩这一条）？

> 本文件只是决策单，没有改任何代码/契约。
