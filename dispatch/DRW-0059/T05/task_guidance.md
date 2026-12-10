# DRW-0059/T05 r4 累计证据收尾轮

本班职责：不改代码，只补本轮门禁证据、请求宿主复审；正式复审通过后写 done 报告、worker receipt 与 done 信封并正常退出。本轮不是验收；不得改五文件冻结字节，不得改图纸、账本、注册表、正式评审报告或 canonical bundle/diff。

## 已核事实

- 宿主已按当前 HEAD 重建 T05 五文件累计包，bundle SHA-256 `3f07ed09bea8c44b84b25f3b05c0b57337332757fdff9eb3661db6a6bfc1e2b2`，diff SHA-256 `e62db6817dd05eac35014dd27521b5ac641da2934ba915f36a140555529e938c`；declared=changed=五文件，undeclared=[]。
- 当前五文件冻结 SHA-256：D-04 `f816d8250378f15340cdf700f787d4b35df2bacec13dcc2675e9069b22d0ced3`；D-05 `93eb77ad7fb3c79a9292361903c46fefa8aee240ec30e4d64d7db1a4db139b69`；接线 A `d002178a41ddfd66dd1463541fbd4a7a721b379945310998f33fc97e3b020413`；接线 B `3d846be9dd824beaaf6b6eaf2ed725e28595d44532a1cadabf271159222c2812`；D-06 `f13666a22c5067ef864e68e75ed1321c085bcd937fa1547ea9d6f456e19ee1ac`。
- r4 轮内报告已 pass-with-notes（P0=0/P1=0/P2=1）；唯一 P2 已由督导动态复现并登记 `T05-R4-P2-CAUSAL-CLOCK`，due=M10C 开工前。本轮正式累计 @2 仍须独立判定最终字节。

## 门禁与复审

1. 运行 C-18/C-19/C-20/C-21、`tests.test_supervisor_resume tests.test_supervisor_authority tests.test_supervisor_converge tests.test_supervisor_p2_042`、`tests.test_supervisor_wake` 的 `test_three_triggers_and_risk_note_with_unrelated_control`，以及当前 ARCH、rev3 图纸、行数与 diff check，保存原始输出；五文件哈希必须与上文一致。`tests.test_plan_segments` 的 B25 既有 1 条失败（7 处引用）须如实记录，不冒充绿。
2. 在当前运行目录写 `review-request-1.json`，绑定 task/dispatch_id/run_id、round=1、type=code；外部只核验身份并原样转发。不得写 canonical 请求。
3. 有界等待 canonical `review-result-1.json`（**至少 1020 秒，每 10 秒检查一次**），核验 bound_dispatch_id、bound_run_id、round 与 request_sha256，再读正式报告。回执出现前不得写 report.md、receipt.json、done 信封或 terminal.json，不得自行退出或取消评审。
4. 若正式报告 pass/pass-with-notes 且无未解决 P0/P1：写 report.md，首行 `STATUS: done`，列门禁证据、累计报告与本轮报告哈希、范围披露；按 `codist/worker-receipt@1` 写 receipt.json，review 字段绑定正式报告 SHA-256、结论、P0/P1/P2/P3 计数，`review.handoff` 必须列正式报告所有 open P2/P3 finding id（至少 `F-01`）。随后正常生成 done 信封并以退出码 0 结束；**不要创建 terminal.json**。
5. 若 fail、回执不匹配或超时：写 `STATUS: blocked`，并创建 terminal.json，只允许 `dispatch_id/run_id/terminal_state` 三键，terminal_state=propose_pending；proposal 详情只写 report.md。
6. 不写 Git、账本、注册表、图纸、正式评审报告、源码禁止模块或 canonical bundle/diff。只写当前运行目录证据、复审信号、report.md、receipt.json、done/terminal 信封。

## 只读引用

- reviews/D-786cf1ff82774c3da522726c2033091d.json
- dispatch/DRW-0059/T05/adjudication-r4.md
- dispatch/M10/adjudication-host-review-lifecycle.md
- run/workers/0c09b0ae1d994509b36b217a235de6ea/report.md
- dispatch/DRW-0059/T05/run/host-cumulative-publish.json
- dispatch/DRW-0059/T05/run/r4-supervisor-gate-results.json
- src/codist/supervisor_resume.py
- src/codist/supervisor_wake.py
- src/codist/supervisor_authority.py
- src/codist/supervisor.py
- tests/test_supervisor_resume.py
