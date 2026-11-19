# C8-A r3：关掉 astra r2 的两条 P1（P3-1 顺手做）

先读 `dispatch/C8-A/codex-r2.md`。只修下面三条，别扩大范围。

## P1-1 永久时钟例外要绑「语句」，不能只绑「调用文本」

反例（astra 已复现）：`uuid7` 里写成 `enabled = time.time() > 0`，与核准三元组的调用文本相同 → 被当成时间戳写入放行。

改法：
- `PERMANENT_TIMESTAMPS` 的元素改为 `(path, 顶层函数名, 整条语句文本)`，语句文本取调用点最近的**语句**（`ast.Assign`/`ast.Expr`/`ast.Return` 等）的 `ast.unparse`。四个核准位置按当前真实语句填（自己读源码）。
- 命中判定改为「调用所在的整条语句 == 核准语句」；同一行上判定用调用与写入用调用因此互不混淆。
- 回归测试：把上面反例做出来（同一函数同一行，判定调用 + 写入调用）→ 判定调用必须报错；把核准语句改写（例如加个比较）→ 必须报错；原样语句跨 rev20/21/100 → 放行。

## P1-2 钉住的 PRD 只允许读一次并复用到评审范围

现在 `_review_scope` 二次调用 `_prd_block`，失败被吞成 `W_ARCH_SCOPE_UNRESOLVED`：首次核验通过、二次失败时 `REQ-94` 悄悄不进范围，漏审。

改法：
- 在 `_placeholder_findings` 里用 `cache(...)` 取一次 `(prd_block, prd_problem) = _prd_block(root, block)`，把 `prd_block`/`prd_problem` 传进 `_review_scope`；**函数内不再读盘**。
- `prd_problem` 非空且 `layers`/`modules` 有变更时：`raise review_record_gate.GateInputsUnreadable([prd_problem])`（判不了即拒），不要只发 warning。
- 只有「核验成功、PRD 里确实没有 `REQ-94`」才发 `W_ARCH_SCOPE_UNRESOLVED`。
- 测试：二次读取失败的旧路径不再存在（构造 PRD 正文在两次读取之间变不可读的夹具 → 首次核验成功则范围必须仍含 `REQ-94`；若首次就失败 → 拒而不是 warning）。

## P3-1 两处文案

- `W_ARCH_RATCHET_APPROVED` 的提示还把 `due` 当有效期限（`docs/DRAWING-CODES.md:107` 附近），改成「复核审批依据与行数上限」。
- `E_ARCH_RATCHET_OVERDUE` 已退役：历史收据仍可能引用它，`drawing_codes.terminal_rows` 查不到解释。若加一个**只用于展示历史**的码说明表不为难，就加；若会引入新结构（schema/新文件 > 50 行），只写进报告 propose，不动代码。

## 硬规矩（同前）

- 只改：`src/codist/arch_clock.py`、`src/codist/arch_register.py`、`src/codist/arch_schema.py`（仅 warning 文案若需要）、`src/codist/arch_review.py`（仅文案）、`docs/DRAWING-CODES.md`、`arch/clock-allowlist.json` 及对应测试。
- 不碰 `arch/ARCH-0001.md`、`arch/ratchet.json`、`ledger/`、`prd/`、`reviews/`、`milestones/`、`drawings/`。
- 不写 Git；不跑全量套件；不 nest codex。行数只减不增（`arch_clock` 121、`arch_register` 478、`arch_schema` 489）。
- `& $py -m codist.arch check arch/ARCH-0001.md` 不得新增 error（基线只有 `E_ARCH_PRD_NOT_LATEST`）。
- 报告 `dispatch/C8-A/report-r3.md`，首行 `STATUS: done|blocked`，逐条对应，附测试命令与结果。
