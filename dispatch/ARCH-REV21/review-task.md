# ARCH rev21 + 例外期限顺延 评审

## 背景

PRD rev34 注册后 ARCH rev20 的 pin 过期（`E_ARCH_PRD_NOT_LATEST`）。ARCH rev21 只做重钉：
`revision` 20→21、`prd.rev/hash` → rev34、`confirmation` 换新，`G-ARCH-LAYER-SCAN` 的 `from/to` 改成
「已收口 + 静态边界」。逐字核对过：`components/layers/modules/drivers/adrs/technology/target_state`
与 rev20 完全相同，正文（机器块外）逐字节相同。

重钉后 `arch check` 立刻暴露 **107 条到期例外**（46 条规模棘轮 + 12 条时钟 + 49 条越层，期限都写 rev20），
由督导把这三份例外清单的期限**从 rev20 顺延到 rev22**（owner 不变）。现在 `arch check` 退 0（6 条既有告警）。

## 对象

- `arch/ARCH-0001.md`（rev21，未注册）；`arch/ratchet.json`、`arch/clock-allowlist.json`、
  `arch/layers-allowlist.json`（`due` 20→22 / `M3`→22）。
- 收据：`dispatch/ARCH-REV21/report.md`、`dispatch/C6/receipt.md`。

## 必须逐条回答（每条写出核了什么、怎么核的、引用 文件:行号）

1. **重钉面**：工作树与 `HEAD` 的 ARCH diff 是否只有 `revision`、`prd`、`confirmation`、`gaps[G-ARCH-LAYER-SCAN]`
   的 `from/to`？其余七个对象与正文是否逐字节相同（自己复核一遍，别信收据）。
2. **期限顺延是不是「假账」**：三份清单的 `due` 全部改成 22 之后，
   - 有没有哪条例外**其实已经不需要**（源码里已没有该行/该边/该超限文件），却被顺延留着？
   - 有没有哪条例外的 `owner`/`reason` 与现状不符？
   - 顺延是否让任何「本应现在阻塞」的新问题被一并放过（例如 `E_ARCH_RATCHET_NEW`、未登记的读钟、未登记的越层边）？
   逐类给实测（可以临时改内存里的 block/文件，别写盘）。
3. **顺延的可追溯性**：这次顺延有没有留在可复核的位置（收据/TODO/记录）？`due=22` 与 R1「例外必须有 owner 和到期日」是否相容？
   如果你认为它必须由 operator 批准而不是督导代决，按 P1 记并说明依据。
4. **pin-only 前提**：按 `arch_register._pin_only_proof` 的判据，rev21 是否满足「只重钉」？给真实结论（可以只读调用）。
5. **门禁与回归**：真跑 `arch check arch/ARCH-0001.md`（应 0 阻塞、6 告警）、
   `arch check --placeholder`（应只剩评审占位那条）、`python -m unittest tests.test_arch_v4_gates tests.test_review_record_gate`
   （真实退出码）。
6. **G-ARCH-LAYER-SCAN 的措辞**：`from/to` 是否如实（已接线 + 边界），有没有把未覆盖的情形说成已覆盖。

## 结论格式

首行：`**P0：n；P1：n；P2：n。{可以/不可以}注册 ARCH-0001 rev21。**`
然后逐项复核表，最后"最小修复面"（无 P1 就写"无"）。P1 必须附可复现证据。
