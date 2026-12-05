只读评审 `F:\codist\drawings\DRW-0002.md` rev26（`codist/drawing@7`）。不要跑测试、不要写盘。
先读 `reviews/DRW-0002.rev25.review.json` 的 6 条 finding，再核对本图：
- F-01：T07 C-05/T12 C-01 等 CLI 负例步骤是否同时断言「退出 2 + stdout 首行 `E_*` 码」。
- F-02：T10 C-16 是否 `skip` 即失败（`unittest -v` 外层断言无 `skipped`）。
- F-03：T10 traces 是否补 `REQ-49`/`AC-65`，D-03 是否回指 REQ-49。
- F-04：正文与机器块是否对齐（T10 C-01=`tests.test_plan`、C-18/C-19、十二个任务、T01 表行）。
- F-05：T12 旧约束「禁止读本仓账本/PRD」是否改写，D-01/X-01 是否与 M6 冻结分支自洽。
- F-06：ownership/scope_drift/prd_revision=`service`、sources=`cli`，layers 含 service。
再查：任务/步骤/traces/AC/scope 是否被无故改写；66 个交付物是否都有 infrastructure；
EP-09/EP-11 引用入口各有一条到 `ledger_core#envelope_report` 的出边、EP-10 已删；
`confirmation` 四键与 `drawing_hash` 是否自洽。可读 `src/codist/drawing_checks.py` 等判定实现。
输出首行 `VERDICT: pass|pass-with-notes|changes-requested; P0=n P1=n P2=n P3=n`，随后 P0–P3
逐条写 `文件:行号` + 问题 + 修法；没有写 `P0/P1/P2/P3: none`。
