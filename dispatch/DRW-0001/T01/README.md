# 手动派发：DRW-0001 / T01

2026-10-22，督导骨架还没搭起来，所以这次派发是手动的：`prompt.md` 是派工提示词，`worker.md` 是 worker 的回复，`cli.log` 是 codex CLI 的原始输出。

| 项 | 值 |
|---|---|
| 目标 | `DRW-0001` / `T01`（段边界、轮转与 HEAD） |
| 通道 | codex CLI 0.160.1，`gpt-6.1-sol`，思考强度 `xhigh` |
| 沙箱 | `read-only`（只让 worker 规划，不让它动仓库） |
| 账本 | **没有事件**。`dispatch.requested` 与 `current_task` 要等督导骨架，worker 也没自激活任务——这一点它自己指出来了 |

## 结果

worker 读懂了图纸：只做 T01，不碰 `fold`，不接 T02/T03，`AC-07` 明确归 T02。同时它提出 6 条待督导拍板的问题，其中 5 条是真的图纸缺陷：

1. T01 的 C-03 用了 `verify --full`，而这个入口挂在 T02，T02 又依赖 T01 验收——验收依赖倒置。
2. `forbidden` 里有 `ledger/archive/**`，但 T01 正要往 archive 里新增段。
3. 空的新段上，HEAD 的"首/末 seq、尾事件 hash"语义没定义。
4. REQ-04 要求到阈值自动切段，接线却规定 `rotate` 不带 `--force` 就返回 2——触发点没写清。
5. `domain` 与 `io` 两个模块都映射到 `src/codist/ledger.py`，而该文件 425 行已超过 400 行上限。

第 6 条是流程观察：账本里没有派发事件。它没有自行写 `current_task`，而是把这件事交回督导——这正是硬规矩 2 要的行为。

## 这张图为什么能过校验器

`codist.drawing check` 的 46 个码保证的是"合同完整"：字段齐、id 不重、依赖成环、追溯在 scope 内、每个任务有交付物与断言。它不保证"合同可执行"——依赖倒置就是典型：每条单独看都合法，合起来跑不通。

第 1 条其实可以机器判：**任务 steps 里用到的入口，必须由本任务或它的前置任务创建**（`entrypoint.created_by` 与 `depends_on` 的传递闭包）。这条已记进待办。
