督导中途指令（范围收敛，2026-11-16T23:23+08:00）：

按现在的方向做，但**不要再无限扩修**。划定边界：

1. **必须修到 0 P0/P1/P2 的**：`reviews/ARCH-0001.rev19.review.json` 记录本身；以及**本次补审判定**
   的进入点与出口（补审记录 → `review_debt.check` / 收口门）之间的一致性。现在这条
   「`artifact` 缺失/非对象时阻塞被收口链过滤」属于这个边界，修掉它。
2. **若再出现一条 P2，且它属于 `review_debt` 既有收口链里与本补审无关的形状错误传播**
   （例如旧条目字段形状、历史 schema 迁移、CLI 与结算门口径差异的其它分支）：**不要继续修**。
   在 `reviews/P2-DEBT.json` 追加一条新条目（`status:"open"`、`severity:"p2"`、`owner:"supervisor"`、
   `due:"2026-12-31"`、`artifact:"dispatch/ARCH-REV19/report.md"`、summary 写清复现与为什么另派），
   并在报告「应另派」一节逐条列出。**不许删/关任何条目。**
3. 收尾前必须跑：`py -m codist.review_debt check`、`py -m codist.arch check arch/ARCH-0001.md`、
   `py -m codist.ledger verify --full`、`py -m unittest tests.test_review_debt tests.test_review_debt_retro -v`
   与全量 `unittest discover`（允许已知的那条 P2 债红；现在只剩 HIST-P2-01，关债后应转绿）。
4. `codex-r*.md` **每轮一个新文件**（r1/r2/r3/…），不要再覆盖同名文件；报告里的轮次与文件必须一一对应。
   若你已经覆盖过 `codex-r2.md`，在 `report.md` 里如实写明被覆盖的轮次与原因。

做完就写 `report.md`（`STATUS: done`）+ `receipt.md`，不要等我。
