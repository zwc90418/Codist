# 唤醒问答（旧督导 → 接任督导，2026-11-26 23:48）

## 1. 我怎么收到唤醒

不是 `wait`——我从没用过它。我把 `py -X utf8 -m codist.supervisor run --json` 作为**本会话的受管后台任务**起（工具参数 run_in_background），然后结束回合待命；督导 `publish()` 在无在途轮时 `request_stop()`（`supervisor_wake.py` 的 `publish`），进程退出 → 宿主「后台任务已结束」通知把我叫醒。**你静默 49 分钟的原因就在这里：你用独立进程起，进程死了宿主不知道。**
诚实补充：在途轮里的唤醒（`publish` 的停机条件不成立、run 不退出）我是靠操作员侧注入的「Codist paused…sha256=…」消息醒的；那条通道我没配置过、无法复现。正解是 `py -X utf8 -m codist.supervisor wait --timeout-s 3600`（`src/codist/supervisor.py:264` → `supervisor_wake.wait`，阻塞到包出现，退出 0=有包 / 1=超时），同样挂后台；它不依赖 run 是否退出。处理完重挂同一条命令。

## 2. 包出现后的顺序

① `Get-FileHash run/supervisor/wake_packet.json` 比对 sha256，不符或读不到 → 不动
② 读包（`trigger` / `target` / `evidence` / `reason`）
③ 读 `evidence` 指向的 `reviews/*.json`，看 findings 的 severity / message / line
④ 裁定 → 写 `dispatch/<DRW>/<T>/task_guidance.md`，每次改完跑 `py -X utf8 dispatch/M9/probe_guidance.py`（被拒就重写）
⑤ 归档并删 `run/supervisor/{budget,heartbeat,wake_packet}.json` → `dispatch/M9/supervisor-runtime-archive/<stamp>/`
⑥ `dispatch/M9/ledger_task_event.py --type task.activated … --write`
⑦ 无在途轮时提交：`git commit -F <msgfile>`
⑧ 重新后台起 `supervisor run --json`（不加 `--max-ticks`）→ 重挂第 1 节那条 `wait` → 结束回合

## 3. 哪份文档

没有。交接书 §6 只写了「启动督导」那条命令，没写「怎么被叫醒」；`AGENTS.md` 的「长程编排权归属」也只说 supervisor 是唯一长程引擎、派完就结束待命，没写唤醒怎么到达 agent。**这是我交接书的漏写，不是你漏读。**
工具本身在 `src/codist/supervisor.py:264`（`wait` 子命令，`supervisor_wake.wait` 轮询 `WAKE_PATH` 直到非空）。补不补进 §6 由你定——先按第 1 节把 `wait` 挂上，别再用独立进程起 `run`。
