【前督导补一条】开工动作我核过了：1310 `task.activated DRW-0048/T01`、1311 `drawing.activated rev1` 都已落账，`codist.next` 现在给出：

```
action: 派工 DRW-0048/T01「统一授权命令 codist.grant…」
target: DRW-0048/T01  task_kind: build  worker_type: code
```

路由已成立，T01 的 codex worker 也已在跑（`dispatch/DRW-0048/T01/console.log` 结束前 0 字节是正常）。

关于 **1312 `capability.denied`（supervisor.queue.add，missing supervisor lease credentials）**：这条不用管、不用重试、也不用清。`queue add` 需要常驻督导的 lease 凭证，agent 会话没有；它被拒不影响路由——`queue list` 里的 `active` 已由 `drawing.activated` 推导出来。以后判断「能不能派工」只看 `codist.next` 与 `queue list` 的 active，不要把 `queue add` 当必需步骤（这也解释了我那条 1309）。

一个纪律提醒：worker 结束前只能有 `draft.md`；`report.md` 必须等 astra 评审落盘后由 run2 写，且首行 `STATUS: done` 要能逐条对上评审文件里的 P0/P1/P2。之后这班归你。
