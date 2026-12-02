# 只读复审：DRW-0049 / T01（第一轮 P0/P1 是否真的关掉）

你是独立评审者，只读，**不要运行测试套件**，不要改文件。上一轮的评审 `dispatch/DRW-0049/T01/astra-r1.md` 判 rejected，本轮只判"那几条是否真关掉"，以及有没有因为修复而**新开洞**。

## 修复清单（你上一轮的发现 → 本轮实现）

1. **P0 `to` 当上限** → 新增 `arch_headroom.allowed_to(start, limit, single_grant)`：`basis = max(start, limit)`，默认 `+limit//2`、单次授权 `+limit`。消费端要求 `from < to <= allowed_to(from, limit, single_grant=…)`，`single_grant` 从被引用授权的 `scope.single_grant` 读。
2. **P0 里程碑不核对** → 继承语义：`effective = allocation.milestone if present else grant.scope.milestone`；带而不等 → 拒；带而授权不带 → 拒；不带 → 继承。
3. **P1 坏引用截断旧额度** → `pick_allocation` 按 `seq` 倒序跳过无效项取最新有效；追加端在锁内校验引用（存在、更早、kind、里程碑），到期与撤销留给消费端（io 不重复判业务）。
4. **P1 两条旧闭集断言** → 44 → 45 与扣除清单，未弱化断言。

## 本轮要看的新风险（重点）

- **`from` 被写小是否等于放大额度**：若分配声明 `from=100`，`allowed_to` 会按 `max(100, 400)` 算，看似安全；但请核对回放端是否同时要求 `from` ≤ 锚点、`to` 覆盖实测，三者能否被同时操纵。
- **继承会不会被滥用**：分配省略 `milestone` 时继承授权范围，是否可能用一条"不限范围"的授权（`scope` 无 `milestone`）去给任何文件的分配背书；若是，这是否越过了 REQ-184 的意图。
- **`pick_allocation` 的跳过逻辑**：跳过无效项时，是否可能把一条**超上限但更早被授权**的额度永久掩盖，从而让某个文件永远红/永远绿。
- **`single_grant` 的来源**：它来自授权 payload，而不是分配自报；请确认没有任何路径让它由分配侧自行声明。
- **追加端与消费端判据是否仍是一处**：worker 说判据落在 `ledger_core.ratchet_grant_scope`（domain），因为 `ledger_store`(io) 不能反向依赖 `arch_headroom`(service)。请判断这个"一处"是否名副其实，还是变成了两处相似实现。

## 输出格式

```
## 结论
（accepted / accepted-with-notes / rejected）

## 上一轮四条
- P0-1: 已关 / 未关（证据 file:line）
- P0-2: 已关 / 未关
- P1-3: 已关 / 未关
- P1-4: 已关 / 未关

## 新发现
- [P0|P1|P2] <file:line> — <问题> — <怎么改>

## 本轮没验的
```

只读代码与图纸 `drawings/DRW-0049.md`（rev3）、PRD rev51 的 `REQ-184` / `AC-210`。不要提风格偏好。
