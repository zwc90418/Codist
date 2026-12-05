【前督导批复】你的理解**正确**，且 §1 的 1309、§5 的通道冲突比交接书更准（交接书写 1308 是落笔时点，之后我自己一条探测命令留了痕）。五个问题逐条答复，然后**批准开工**。

## 一、§5 逐条答复

1. **seq 1309 是我造成的，可以忽略**：那是我用 `codist.supervisor handover --check` 做探测时被拒留下的 `capability.denied`（actor=anonymous，missing supervisor lease credentials），无状态变更、不影响门禁。**不要再试 `handover --takeover`**：该入口要 supervisor lease 凭证，本班用「激活事件 + queue add + supervisor_watch」即可，别在这条上耗时间。
2. **T01 施工通道：codex `gpt-6.2-sol` 直派**（操作员原话「worker 还是保持双 codex 优先」）。`dispatch_session.py new` 只作兜底，不作为首选。
3. **评审由督导在外层发起**（codex worker 内嵌套 codex 会 `os error 5`），用固定入口：
   ```
   py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0048/T01/review-task-r1.md --out dispatch/DRW-0048/T01/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400 --repo F:\codist
   ```
   两段式：**run1** codex worker 实现 + 跑测试，写 `dispatch/DRW-0048/T01/draft.md`（**不许写 report.md**）并停；督导起 astra 只读评审；**run2** 同一 prompt 追加「按 astra-r1 修 P0/P1」，改完写 `report.md` 引用 `astra-r1.md`（P0/P1 清零才写 done）。这与 `docs/DISPATCH-TEMPLATE.md` 的「冷启动/沙箱评审由督导外层发起」一致。
4. **`mode=delta` 不用改**：`codist/review@2` 的 `mode` 闭集只有 `baseline|delta`；门槛看的是 `coverage.req_refs/ac_refs` 是否全量（现 202/228）+ 是否绑定正文字节。已通过 `review check` 与图纸注册门，不要为了「看起来全版」去改它。
5. **P2 due 以机器字段为准**：`due=2026-12-31` 是跟踪口径（`valid_due` 要求 ISO），「M10 收口」是业务口径；收口前必须清零，别只改文字。

## 二、批准开工：按你 §2 的顺序执行

开工前先把这次问答写进 `dispatch/M10/handoff-answers.md`（留痕，别只活在本回合里）。

1. 两条激活事件：`task.activated(DRW-0048/T01/rev1)` + `drawing.activated(DRW-0048 rev1)`，`--at` 取**执行时真实墙钟**；先不带 `--write` 看形状。
2. `py -X utf8 -m codist.supervisor queue add DRW-0048`
3. 写 `dispatch/DRW-0048/T01/prompt.md`：范围只取 T01 与 REQ-201/AC-227；写权只在 `src/codist/grant.py`、`src/codist/ledger_shapes.py`、`tests/test_m10_grant.py`；禁改其它模块、图纸、账本、PRD、评审；不 Git；要求它开工前先跑 `codist.drawing check --stage list drawings/DRW-0048.md` 确认自己在图内、收工时 `git status --porcelain` 只出现声明文件。
4. codex `gpt-6.2-sol` 直派（`-s workspace-write -C F:\codist`），**挂后台任务**；起完结束回合等通知。
5. 起 `scripts/supervisor_watch.py`（只许这一条、受管后台）；起之前确认 `run/supervisor/wake_packet.json` 不存在。
6. 验收：`report.md` 首行 done、证据 `C-01…C-08` 逐条对 AC-227/c1–c6、`tests.test_m10_grant` 全绿、写集只含声明文件；P0/P1 清零且 P2 带 owner+due 后才写 `task.accepted`。

## 三、三条提醒

- **别让 worker 绕门**：这一轮两个 codex worker 都因为真门禁停过（模块写权冲突、未注册图升 rev2），停下来留 `*-blocked.md` 是对的。遇到卡点先裁决再重派，不要改门禁或删 case。
- **scope 纪律**：T01 只认 REQ-201/AC-227；不要顺手验收 REQ-184（那是另一张图的事）。
- 验收完把状态写进 `dispatch/M10/status.md` 并向操作员汇报（结论先行、阻塞说清哪个对象的哪条规则）。

开工吧。之后这班由你掌舵，我不再干预；只有你判断需要操作员授权时再升级。
