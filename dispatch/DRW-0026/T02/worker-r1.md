**结论：`STATUS: blocked`（需要 ARCH 修订）** — 已按派工要求停手并恢复本轮修改的 4 个文件回 `HEAD` 基线，交付报告已落盘至 [report.md](file:///F:/codist/dispatch/DRW-0026/T02/report.md)。

### 阻塞原因与实测证据

- **卡点对象与规则**：[ledger_query.py](file:///F:/codist/src/codist/ledger_query.py) 命中 `ARCH-0001` 400 行文件硬上限（`E_ARCH_RATCHET_NEW /ratchet/src/codist/ledger_query.py: src/codist/ledger_query.py 超过 400 行且不在基线`，证据见 [arch-check-over400.out](file:///F:/codist/dispatch/DRW-0026/T02/run/arch-check-over400.out)）。
- **「先腾再增」实测结果**（完整 L4 原型已跑通红测 `C-01` [01-red.out](file:///F:/codist/dispatch/DRW-0026/T02/run/01-red.out)、绿测 `C-02` [02-c02.out](file:///F:/codist/dispatch/DRW-0026/T02/run/02-c02.out) 与 W-03 负例 `C-03` [03-c03.out](file:///F:/codist/dispatch/DRW-0026/T02/run/03-c03.out)）：

| 文件 | 恢复后实测行数 | 原型实测行数 | 上限 | 说明 |
|---|---:|---:|---:|---|
| [ledger_query.py](file:///F:/codist/src/codist/ledger_query.py) | **392** | **542**（477 非空：L3 310 + L4 228） | ≤400 | 收紧 L3 后仍超 142 行，无法单文件容纳 L3+L4 |
| [ledger_view.py](file:///F:/codist/src/codist/ledger_view.py) | **384** | **393** | ≤400 | 仅加 `TIERS`/转发/`CloseDebtProjection` 已剩 7 行，放不下 L4 七源聚合 |
| [ledger.py](file:///F:/codist/src/codist/ledger.py) | **143** | **143** | ≤400 | `cli` 层，`service -> cli` 为禁止边，不可承接投影计算 |
| [test_ledger_query.py](file:///F:/codist/tests/test_ledger_query.py) | **575** | **964** | 测试 | 已恢复基线 |

### 工作区状态（已验证干净）

- 仅恢复本任务触碰的 4 个文件，未写 Git，未碰禁写集与其他并行任务文件。
- 恢复后 `py -X utf8 -m codist.arch check arch/ARCH-0001.md` **exit=0**；`tests.test_ledger_query` + `tests.test_ledger_view` **30/30 OK**；能力基线 `486 == 486`。

### 可执行下一步（`PROPOSE: repair`）

1. **ARCH 升版（建议 rev44）**：在 `ARCH-0001` 新增 `service` 层模块 `ledger_close`（`src/codist/ledger_close.py`，`component: ledger`，≤400 行）承接 L4 `stage=close` 推导与七类欠账聚合（实测 ~228 行，余量充足）。
2. **修订 `DRW-0026` T02/T03 写集**：将 `src/codist/ledger_close.py` 纳入写白名单后重派 T02（本轮已验证 `ledger view --tier 4` 无需新增 CLI 开关、能力基线保持 `486` 不变）。
