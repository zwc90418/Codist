# DRW-0062/T01 累计证据收尾轮

本班职责：不改代码，只补本轮门禁证据、请求宿主 baseline 复审；正式复审通过后写 done 报告、worker receipt 与 done 信封并正常退出。本轮不是验收；不得改七文件冻结字节，不得改图纸、账本、注册表、正式评审报告或 canonical bundle/diff。

## 已核事实

- 宿主已按当前 HEAD 重建七文件 declared、三文件 changed 累计包，bundle SHA-256 `5cdb03cb880ae91a2c35a95a4ffbcaeebb185f5f5351f26b33669ee10fd7dda7`，diff SHA-256 `8c7475f5bcb3a3360ac390ba0d7e6b5b389137b6b09ad883b8980efd4cd35395`；undeclared=[]。
- 三文件当前 SHA-256：projection `edbac6d29c1d59f5294c38cb0a213e8067acd7272906a3610b7f03973ea1ac06`；boundaries `b6239e932e9a8cfb59004d401d0afcdc1301faa3e69e34a7007559c04f2d2ca7`；projection tests `8428d28fb7a88d4d7b28f14898035d8355b22e682377107388b1672fccb5290b`。
- 四文件冻结 SHA-256：resume `a89fe4728892a37ce15b16cd8d7bec27b5022e9eef743e3211802a59588195be`；wake `b069cc74295b85320b359416d181c4e9d6f1812cd04b2fe73f1864843a26b641`；loop `e632eff772c0792a71fb975d9865f3c1c41899adc09a21a1c73701e8904b3d02`；resume tests `f13666a22c5067ef864e68e75ed1321c085bcd937fa1547ea9d6f456e19ee1ac`。
- worker 轮内 r1/r2 各修复一条 P1；r3 因 delta 结构门返回 failed，无正式报告。本轮正式累计 baseline @2 必须独立判定最终字节，包括 r3 未能形成报告的 F-03 疑点。若出现任何新 P1，停止同模块补丁链并交回操作员决定。

## 门禁与复审

1. 运行 C-32/C-33/C-34/C-35/C-36/C-37、98 项聚焦、wake 三触发器、`tests.test_supervisor_loop`、当前 ARCH rev73、DRW-0062 rev1、行数与 diff check，保存原始输出；七文件哈希必须与上文一致。`tests.test_plan_segments` 的 B25 既有 1 条失败（7 处引用）如实记录。
2. 在当前运行目录写 review-request-1.json，绑定 task/dispatch_id/run_id、round=1、type=code；外部只核验身份并原样转发。不得写 canonical 请求。
3. 有界等待 canonical review-result-1.json（**至少 1020 秒，每 10 秒检查一次**），核验 bound_dispatch_id、bound_run_id、round 与 request_sha256，再读正式报告。回执出现前不得写 report.md、receipt.json、done 信封或 terminal.json，不得自行退出或取消评审。
4. 若正式报告 pass/pass-with-notes 且无未解决 P0/P1：写 report.md，首行 `STATUS: done`，列门禁证据、累计报告与本轮报告哈希、范围披露；按 codist/worker-receipt@1 写 receipt.json，review 字段绑定正式报告 SHA-256、结论、P0/P1/P2/P3 计数，review.handoff 必须列正式报告所有 open P2/P3 finding id（无则空列表）。随后正常生成 done 信封并以退出码 0 结束；**不要创建 terminal.json**。
5. 若 fail、回执不匹配或超时：写 STATUS: blocked，并创建 terminal.json，只允许 dispatch_id、run_id、terminal_state 三键，terminal_state=propose_pending；proposal 详情只写 report.md。
6. 不写 Git、账本、注册表、图纸、正式评审报告、源码禁止模块或 canonical bundle/diff。只写当前运行目录证据、复审信号、report.md、receipt.json、done/terminal 信封。

## 只读引用

- dispatch/DRW-0062/T01/adjudication-r1.md
- dispatch/DRW-0062/T01/run/host-cumulative-publish.json
- dispatch/DRW-0062/T01/supervisor-evidence/gate-results.json
- dispatch/DRW-0062/T01/supervisor-evidence/integrity-results.json
- dispatch/DRW-0062/T01/supervisor-evidence/original-drw0061-p1-probe.out
- reviews/D-f5e38052d2e64737bb51778975a8b8bc-r2.json
- src/codist/supervisor_recovery_projection.py
- src/codist/supervisor_resume.py
- src/codist/supervisor_wake.py
- src/codist/supervisor_loop.py
- tests/test_supervisor_recovery_projection.py
- tests/test_supervisor_recovery_boundaries.py
- tests/test_supervisor_resume.py
