**CONCLUSION: fail**。真实 `check --pair PRD-0001.rev36__ARCH-0001.rev27` 返回 `[]`，退出码 **0**；但同一 pair 的新修订仍可把 `ledger_seq` 调早并漏掉已注册图纸，且主模块超出硬上限 82 行。本次复审只读，未改文件、未改 Git、未跑全量套件。

**P0**
- 无。

**P1**
- **新修订可显式回退 `ledger_seq`。** `src/codist/impact_cone_inputs.py:118` 只校验序号落在 `[pair_seq, max_seq]`；`src/codist/impact_cone.py:224` 选最高修订，但不与前一修订的序号比较。真实 r2 钉在 306，包含 `DRW-0022.rev1`（`arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.r2.json:236`）。只读内存复算：构造同 pair 的 r3，显式填 304 并补齐二阶答复，输入从 25 项降到 24 项，唯一漏项就是 `DRW-0022.rev1`；写前校验和 pair 校验均返回 `[]`。**最小修法：**新写时绑定本次读取的账本头；同 pair 验收新修订时拒绝低于前一 `@2` 的序号。历史记录仍按自身序号回放，并补 `r2@306 → r3@304` 拒绝用例。

**P2**
- **主模块超过派工硬上限。** `dispatch/M7B/T3-FIX2/prompt.md:36` 规定三模块 ≤300/200/350；实际为 **382/198/319**。`src/codist/impact_cone.py:382` 超 82 行，`dispatch/M7B/T3-FIX2/report.md:11` 错按 400 验收。`arch_impact.py` 为 1565 行，相对当前 HEAD 的 1768 行净减 203，满足净增 ≤0。**最小修法：**在获准写集内按职责重分配或消除重复逻辑，把主模块压到 ≤300，再按派工的三个阈值一起计数。

**P3**
- **回执没有区分历史结果与当前验收结果。** `dispatch/M7B/T3-FIX2/report.md:85` 记的是旧记录退出 2；当前 r2 的真实 CLI 退出 0，单独调用消费者 `verify_content` 也返回 `[]`。写集方面，工作树显示 T0 原 `.json` 已删除、`.r2.json` 未跟踪；`dispatch/M7B/scripts/write_impact36b.py:36` 有明确删除旧文件的路径，不能仅凭共享工作树归责 T3，也不能据此证明 T3 写集干净。**最小修法：**追加带记录修订号的验收收据，由 T0 确认旧记录处置；不要让 T3 修改 `arch/**`。

**已核通过**
- **缺省序号与快照降级：**`src/codist/impact_points.py:64` 把 `ledger_seq` 列为必填；从真实 r2 的内存副本删除该字段，得到 `E_IMPACT_SHAPE`。`src/codist/impact_cone_inputs.py:60` 按版本、哈希和 `scope` 选择旧快照；没有可用快照时，`src/codist/impact_cone.py:84` 返回 `degraded_unknown`。
- **消费者闭包：**`src/codist/impact_points.py:268` 在迭代前并入同组件模块，`src/codist/impact_points.py:289` 在循环内追踪 `consumes`。以真实 r2 的钉死输入重算，确认 T06 消费 `plan#main`，且 `DRW-0001/T06` 进入二阶任务，与 `arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.r2.json:318` 一致。
- **写前校验与旧记录保护：**`src/codist/impact_cone.py:322` 接受显式 `--milestones`；`src/codist/impact_cone.py:371` 在写入前执行与消费者共享的 `verify_content`。`src/codist/impact_cone.py:27` 只允许两个 T0 对原地升级，`src/codist/impact_cone.py:246` 拒绝非 T0 对覆盖已有 `@1/rev1`。
- **21 项差异：**`dispatch/M7B/T3/run/03-unittest-discover.out:631` 确有 `423 != 402`；`dispatch/M7B/T3-FIX2/report.md:50` 起逐项单列。独立计数为 **1 个入口 + 2 个子命令 + 18 个选项 = 21**，无重复，全部能在能力基线中匹配。

P0=0 P1=1 P2=1 P3=1