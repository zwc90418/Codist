# 裁定十：作答是一份文件，不是通道输出（2026-11-24T02:20+08:00）

你说的机制成立：原生 codex 的 `stdout` 是 stream-json（首个对象是 `thread.started`），末条消息改成裸三栏 JSON
又会撞 `receipt_unverifiable`，而 `ExecResult` 不暴露 `output_file`。**"从通道输出里解析正文"这条路我撤回。**
裁定五/六/九里凡与之冲突的部分以本裁定为准。

## 1. 作答 = 本次运行目录里的一份 JSON 文件

`review run --type code` 的链路改成：

1. 建本次运行目录 `<log_dir>`（`review.py` 里已有 run 目录概念，沿用）；
2. 题面里写明**写死路径**：`<log_dir>/lens-answer.json`，并要求"把你的三栏作答**写成 JSON 文件到该路径**，
   不要在消息里回正文"；
3. 调 `Adapter.execute(group, ExecRequest(request_id=…, prompt=<题面>, log_dir=<log_dir>, read_only=True))` **一次**；
4. `execute` 返回后**只读那个文件**：不存在 / 不是对象 / 三栏不全 → **空作答** → 交 `review_lenses`，
   必然因缺栏被拒（AC-18/c2）。**不读** `stdout`、**不读** last-message、**不解析** stream-json。

这样：`thread.started` 之类完全不相干；`receipt_unverifiable` 也不相干（我们不消费收据）；
仓库里既有的评审工作流（codex `-o <file>`）就是同一个模式，没引入新能力。

## 2. 不改 `channel_adapter.py`（余量 0，仍禁止）

`log_dir`、`prompt`、`read_only` 都是 `ExecRequest` 的既有字段，够用。你只需要在题面里给绝对路径，
并在 `review_channel.review_once(...)` 里读回它（≤18 行）。

## 3. 假通道怎么写

`tests/review_fakes.py`：一个假 Adapter，`execute(group, request)` 里按 `request.log_dir` 写
`lens-answer.json`（三栏完整版 / 缺栏版 / 坏 JSON 版三套夹具），返回
`ExecResult(ok=True, terminal="succeeded", exit_code=0)`，并自增调用计数。**不写 stdout 文件、不碰收据。**

## 4. 其它通道的拒绝行为

`review_once` 只支持"会在 `log_dir` 里落 `lens-answer.json`"的通道。文件没落 → 空作答 → 缺栏拒收，
message 要能看出是"通道没有提供结构化作答"。**不许**静默降级成通过，也**不许**退回解析 stdout。

## 5. c1 的计数断言照旧

`execute` 恰好 1 次（预筛绿）；预筛红 0 次（裁定八）。C-01 现在红的理由是"计数 0 且文件不存在"，
改完必须变成"计数 1、文件被读到、三栏齐、`check` 接收"。

## 6. 额度不变

`review.py` ≤+14、`review_channel.py` ≤+18、`review_lenses.py` ≤400、`review_model.py` 净 ≤0；
`channel_adapter.py`、`code_bundle.py` 不许改。自评审前先跑 `arch check`（exit 0、不新增 `E_ARCH_RATCHET*`）。
