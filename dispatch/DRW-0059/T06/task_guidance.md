# DRW-0059/T06 r2 累计证据收尾轮

本班职责：不改代码，只补本轮门禁证据、请求宿主复审；正式复审通过后写 done 报告、worker receipt 与 done 信封并正常退出。本轮不是验收；不得改四文件冻结字节，不得改图纸、账本、注册表、正式评审报告或 canonical bundle/diff。

## 已核事实

- 宿主已按当前 HEAD 重建 T06 四文件累计包，bundle SHA-256 `d02f79ed4ab5db9d7ef3f6467ee0d778ea12c5bfc120c8e9e4dfb0970250a3c7`，diff SHA-256 `ca357cf94541948a5797051ba6611de4c1a59a2b6dc808af8ef186dd13444bf0`；declared=changed=四文件，undeclared=[]。
- 当前四文件冻结 SHA-256：loop `e632eff772c0792a71fb975d9865f3c1c41899adc09a21a1c73701e8904b3d02`；resume `af5d6e6e379003292a15c87ca470bdaf395456f2a66a8d9b47fe0e6d1f7d42e5`；wake `b069cc74295b85320b359416d181c4e9d6f1812cd04b2fe73f1864843a26b641`；新测试 `460964c049105af9ecdd355231333bdcd27de973d06ce4a4e3637dcf406d9725`。
- r2 轮内报告已 pass-with-notes（P0/P1/P2=0）；两条原 P1 与原 P2 探针均不再复现。本轮正式累计 @2 仍须独立判定最终字节。

## 门禁与复审

1. 运行 C-22/C-23/C-24/C-25、`tests.test_supervisor_resume tests.test_supervisor_authority tests.test_supervisor_converge tests.test_supervisor_p2_042`、wake 三触发器、`tests.test_supervisor_loop`、当前 ARCH、rev4 图纸、行数与 diff check，保存原始输出；四文件哈希必须与上文一致。`tests.test_plan_segments` 的 B25 既有 1 条失败（7 处引用）须如实记录，不冒充绿。
2. 在当前运行目录写 review-request-1.json，绑定 task/dispatch_id/run_id、round=1、type=code；外部只核验身份并原样转发。不得写 canonical 请求。
3. 有界等待 canonical review-result-1.json（**至少 1020 秒，每 10 秒检查一次**），核验 bound_dispatch_id、bound_run_id、round 与 request_sha256，再读正式报告。回执出现前不得写 report.md、receipt.json、done 信封或 terminal.json，不得自行退出或取消评审。
4. 若正式报告 pass/pass-with-notes 且无未解决 P0/P1：写 report.md，首行 `STATUS: done`，列门禁证据、累计报告与本轮报告哈希、范围披露；按 codist/worker-receipt@1 写 receipt.json，review 字段绑定正式报告 SHA-256、结论、P0/P1/P2/P3 计数，review.handoff 必须列正式报告所有 open P2/P3 finding id（无则空列表）。随后正常生成 done 信封并以退出码 0 结束；**不要创建 terminal.json**。
5. 若 fail、回执不匹配或超时：写 STATUS: blocked，并创建 terminal.json，只允许 dispatch_id、run_id、terminal_state 三键，terminal_state=propose_pending；proposal 详情只写 report.md。
6. 不写 Git、账本、注册表、图纸、正式评审报告、源码禁止模块或 canonical bundle/diff。只写当前运行目录证据、复审信号、report.md、receipt.json、done/terminal 信封。

## 只读引用

- reviews/D-8ac7d21cdd714f5980b0aebb9fe29e27.json
- dispatch/DRW-0059/T06/adjudication-r2.md
- dispatch/M10/adjudication-host-review-lifecycle.md
- run/workers/4b559effab2441b3af98fc86daabc607/report.md
- dispatch/DRW-0059/T06/run/host-cumulative-publish.json
- dispatch/DRW-0059/T06/run/r2-supervisor-gate-results.json
- src/codist/supervisor_resume.py
- src/codist/supervisor_wake.py
- src/codist/supervisor_loop.py
- tests/test_supervisor_recovery_boundaries.py
