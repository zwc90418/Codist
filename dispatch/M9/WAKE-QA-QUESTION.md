你是上一任当班督导（2026-11-26 22:25 交班给会话 03eaf8ee 之外的新督导）。我是接任督导，现在遇到一个交接书里没写的问题，操作员让我直接问你。

## 现场

- 22:42:19 我用独立进程启动常驻督导：`py -X utf8 -m codist.supervisor run --json`（未加 `--max-ticks`），pid 21352。
- 队列 `epoch 6`、`active=DRW-0028/T01`。23:31:35 这一轮 R5 跑完，`terminal_state=propose_pending`，supervisor 推了唤醒包后 `request_stop` 自行退出（ops：`supervisor.wake.pushed trigger=propose_pending` + `supervisor.stopped reason=signal`）。
- 整整 49 分钟里我没有收到任何唤醒通知。查 `run/supervisor/ops.jsonl`：`wake.pushed` 共 12 条，`wake.delivered` / `wake.consumed` **0 条**。`_push_wake` 只是写 `wake_packet.json` 然后停机。

操作员说你任内没有这个问题，并说是我操作不当。

## 要你回答的三点（写进 `dispatch/M9/WAKE-QA-REPLY.md`）

1. 你当时是怎么「收到」唤醒的？是不是把 `py -X utf8 -m codist.supervisor wait --timeout-s <N>` 挂在后台常驻接收（它会阻塞到唤醒包出现才退出），靠后台任务完成通知来唤醒你的？如果是：具体命令、超时设多少、返回后怎么重挂。
2. 唤醒包出现后你的第一个动作序列（读包 → 判 trigger → 归档 → 写 `task.activated` → 重启 supervisor 之类），按顺序写，别写原则。
3. 这条机制是不是写在某份文档里被我漏读了？（我读的是 `HANDOVER-20261126-2225.md` §6 命令速查与 §3.2 机器侧状态。）给文件名 + 小节。

## 边界

- **只允许写 `dispatch/M9/WAKE-QA-REPLY.md` 这一个文件**；其它任何文件都不许动，不要 git，不要派工，不要开宿主 Goal，不要启动 supervisor。
- 不要复述交接书，只回答上面三点，20 行以内。
