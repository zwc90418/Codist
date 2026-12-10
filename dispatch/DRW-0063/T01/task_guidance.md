# DRW-0063/T01 累计证据收尾轮

本班职责：不改代码，只补本轮门禁证据、请求宿主 baseline 复审；正式复审通过后写 done 报告、worker receipt 与 done 信封并正常退出。本轮不是验收；不得改七文件冻结字节，不得改图纸、账本、注册表、正式评审报告或 canonical bundle/diff。

## 已核事实

- 宿主已按当前 HEAD 重建七文件 declared、三文件 changed 累计包，bundle SHA-256 `b24c326b09164e3baff0e115c0de500e8d9dfc09f79b15435c679d765adeffc7`，diff SHA-256 `ab913fd1497cc08ab583cf064694f0f278b098622e8d2db7028b432a04d88ba0`；undeclared=[]。
- 三文件当前 SHA-256：projection `702d6e40b782ae29df75a5308a37a81ec873633264a6a45bbb06ef3a1a5d7873`；boundaries `b6239e932e9a8cfb59004d401d0afcdc1301faa3e69e34a7007559c04f2d2ca7`；projection tests `5df5a7794a148409877242069c57d82cf8ba0cf0f50c592e0048da9db5adc234`。
- 四文件冻结 SHA-256：resume `a89fe4728892a37ce15b16cd8d7bec27b5022e9eef743e3211802a59588195be`；wake `b069cc74295b85320b359416d181c4e9d6f1812cd04b2fe73f1864843a26b641`；loop `e632eff772c0792a71fb975d9865f3c1c41899adc09a21a1c73701e8904b3d02`；resume tests `f13666a22c5067ef864e68e75ed1321c085bcd937fa1547ea9d6f456e19ee1ac`。
- worker 轮内 r1 发现并修复两条 P1；r2 因 delta 结构门返回 failed，无正式报告。本轮正式累计 baseline @2 必须独立判定最终字节，包括 r2 未能形成报告的 F-03 疑点。若出现任何新 P1，不得再开 DRW-0064 同模块补丁图，交回操作员决定是否提前 M10C 收敛地基。

## 门禁与复审

1. 运行 C-32..C-40、98 项聚焦、wake 三触发器、`tests.test_supervisor_loop`、当前 ARCH rev73、DRW-0063 rev1、行数与 diff check，保存原始输出；七文件哈希必须与上文一致。`tests.test_plan_segments` 的 B25 既有 1 条失败（7 处引用）如实记录。
2. 在当前运行目录写 review-request-1.json，绑定 task/dispatch_id/run_id、round=1、type=code；外部只核验身份并原样转发。不得写 canonical 请求。
3. 有界等待 canonical review-result-1.json（**至少 1020 秒，每 10 秒检查一次**），核验 bound_dispatch_id、bound_run_id、round 与 request_sha256，再读正式报告。回执出现前不得写 report.md、receipt.json、done 信封或 terminal.json，不得自行退出或取消评审。
4. 若正式报告 pass/pass-with-notes 且无未解决 P0/P1：写 report.md，首行 `STATUS: done`，列门禁证据、累计报告与本轮报告哈希、范围披露；按 codist/worker-receipt@1 写 receipt.json，review 字段绑定正式报告 SHA-256、结论、P0/P1/P2/P3 计数，review.handoff 必须列正式报告所有 open P2/P3 finding id（无则空列表）。随后正常生成 done 信封并以退出码 0 结束；**不要创建 terminal.json**。
5. 若 fail、回执不匹配或超时：写 STATUS: blocked，并创建 terminal.json，只允许 dispatch_id、run_id、terminal_state 三键，terminal_state=propose_pending；proposal 详情只写 report.md。
6. 不写 Git、账本、注册表、图纸、正式评审报告、源码禁止模块或 canonical bundle/diff。只写当前运行目录证据、复审信号、report.md、receipt.json、done/terminal 信封。

## 只读引用

- dispatch/DRW-0063/T01/adjudication-r1.md
- dispatch/DRW-0063/T01/run/host-cumulative-publish.json
- dispatch/DRW-0063/T01/supervisor-evidence/gate-results.json
- dispatch/DRW-0063/T01/supervisor-evidence/integrity-results.json
- dispatch/DRW-0063/T01/supervisor-evidence/original-drw0062-p1-probe.json
- reviews/D-efca8bcb31ab408ba63e4488a1d02f76.json
- src/codist/supervisor_recovery_projection.py
- src/codist/supervisor_resume.py
- src/codist/supervisor_wake.py
- src/codist/supervisor_loop.py
- tests/test_supervisor_recovery_projection.py
- tests/test_supervisor_recovery_boundaries.py
- tests/test_supervisor_resume.py
