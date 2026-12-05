# C10-ARCH23 设计调查（astra，只读）：③ ratchet 基线的可实现方案

仓库根 `F:\codist`。当前状态：C10 已完成 ④⑤①②（提交 `2a904c9`、`f5e1b60`、`7141f8c`），
ARCH rev22 已注册（seq288），全量 3186 OK。唯一剩余债是 `D-C8-RATCHET-BASELINE`
（`docs/TODO.md` 的 C8 段；到期 rev23 前）。

上一轮你已给过方向（`dispatch/C10-DESIGN/astra-design.md` §B）：`ARCH @5` +
`ratchet_baseline` + 固定基线快照 + 账本授权事件，评分最高但改动面大。现在需要**可执行、
可验收的实施设计**，以及一个关键问题的答案：

> **能否不升 `codist/arch@5`、不动 ledger 事件 schema，仍然把基线绑到不可变锚？**
> 例如：把 `arch/ratchet.json` 的哈希锚进已注册的 `arch/ARCH-0001.rev<N>.md` 快照
> （prose 附录或 `current_state` 证据），由 `arch check` 复核该快照的 `sha256` 与
> `arch.registered` 事件的 `snapshot.sha256`。请评估这条路的可行性、可被绕过的点、
> 是否比 @5 更差；若不可行，明确说“必须 @5”。

## 背景事实（已复核）

- `src/codist/arch_ratchet.py`：直接读工作区 `arch/ratchet.json`（L31）；`_valid_approval`
  只核 `capability_ref` 非空（L21-25）。
- `src/codist/arch_review.py:275-295`：`actual > lines` 时，approval 的 `lines >= actual`
  且 `capability_ref` 非空 → 只给 `W_ARCH_RATCHET_APPROVED`；否则 `E_ARCH_RATCHET_GROWTH`。
- `src/codist/arch_register.py`：`_review_scope` 对 `layers/modules` 变化加 `REQ-94`
  （L315-335）；`_pin_only_proof`（L338-354）；注册顺序：评审门 → 写 ARCH 快照 → append 事件。
- `src/codist/arch_snapshot.py`：`write_snapshot`/`verify_payload`；`arch.registered` payload
  已有 `snapshot{path,sha256}`、`arch_hash`、`module_count` 等。
- `src/codist/ledger_shapes.py`：事件 payload 的必填/闭集规则；请判断能否加字段。
- 当前 `arch/ratchet.json` 46 条，其中 5 条有 operator approval（`lines` 上限 493/489/727/808/948）。
- 操作员授权原文：M7 之前串行清债；「只在大架构/大功能调整时停下来」。所以若必须 @5，
  需要明确写出“为什么这是架构调整、改哪些契约、回滚点”。

## 要交付的设计（写到 `dispatch/C10-ARCH23/astra-plan.md`）

1. **结论先行**：@5 是否必须？如果否，最小无 @5 方案是什么；如果是，为什么。
2. **文件级改动清单**：逐文件列函数/行号、改什么、返回/错误码、兼容策略（`@1–@4` 只读）。
3. **首次建锚**：如何把当前 46 条 + 5 条额度固定成第一份可信基线；谁签、签在哪个事件/文件、
   旧条目是否保持 warning 数不变。
4. **拒绝与重放测试**：至少覆盖
   - 同一改动抬 `lines`（无审批）→ 拒；
   - 自造 `capability_ref` / 指向不存在/过期/别的清单的授权 → 拒；
   - 删文件后同名重建（401 行）→ 拒；
   - 合法审批（含首次 5 条）→ 原有 warning 数/内容不变；
   - 注册重放/并发父版推进 → 不重复写、不丢额度。
5. **验收命令**：`arch check` / `arch register` / 全量套件 / 相关单测；预计行数与 ratchet 影响
   （改动会碰 `arch_register.py` 477/`arch_schema.py` 489 等已接近审批上限的文件吗？）。
6. **风险与回滚**：如果 @5，PRD/图纸/里程碑是否需要重钉；impact 记录怎么处理；回滚到 @4 的路径。
7. **工作量估计**：按 worker 轮次（1 轮 ≈ 20–40 分钟）给出。

只读：不要改仓库文件（除本输出），不要跑全量 discover，不要写 Git。最后一行 `PLAN: done|blocked`。
