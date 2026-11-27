# R10：本轮只做两件事 —— 刷新受审束，发起 @1 评审

## 0. 上一班已经做完了什么

上一班（run `cf29087a82824e3490e3c13c7746f98f`）把 R8 五条全部落地：注册门禁 `1/0/0/0/0`，六个指定测试模块 281 项（280 通过、1 跳过），`arch check` 退出 0，五份源文件行数达标。这些不用重做。

唯一阻塞是评审预检退出 2，报「受审束里记录的字节与当前文件不同」，卡在 `src/codist/supervisor_preview.py`。原因是受审束（派工目录下的任务 diff 与 code-bundle）由上一班中途落盘，之后代码又改了，没人重建——上一班的主进程在被判定「无进展」时掐断（`E_PROGRESS_STALE`），续跑的进程只改代码、没回头重建。

**督导裁定**：受审束由你重建。这是允许的，也是你的责任：它在你自己的派工目录里，属于证据打包，不是改代码，也不碰评审记录目录（记录仍只由评审工具写）。

## 1. 刷新受审束（本轮唯一必须做的写动作）

- 把授权写集的 12 个路径按当前工作树重新读一遍字节，重新生成任务 diff 与受审束；时间戳取**当前时刻**，不许写未来时间。
- diff 要覆盖 12 个路径当前内容与基线的差，别漏掉本轮新落地的两个读取层；受审束里 `declared` 保持这 12 条，`changed` 与磁盘实际改动一致。
- 生成后立刻自检三件事：受审束里每条路径的字节数与哈希都和磁盘一致；清单里没有写集外路径；diff 与受审束互相绑定（绑定的哈希就是这份 diff 的）。

## 2. 发起 @1 评审并收口

- 预检退出 0 之后立刻发起：`review run --dispatch-id <本轮 dispatch id> --self-review-round 1`。
- 发现按级别处理：P0/P1 必修，P2 也修（本任务至今按零 P2 放行）。
- **只要为修发现改了代码，就必须再重建一次受审束**，然后才能发下一轮；不许拿旧受审束去审新字节，也不许先发评审再补受审束。
- 评审记录不可覆写：同一轮次失败就按下一轮次号重发。

## 3. 不许做的

- 不许为了让预检过而删受审束里的条目、换 diff 基线、或把写集外文件的改动塞进清单。
- 不许改图纸、账本、注册表、注册确认、唤醒模块与既有评审记录。
- 不许把「受审束过期」登记成欠账换放行。
- 不许启用宿主 Goal 或自循环；回执写完就收尾。

## 4. 必报

- 受审束与 diff 的路径、字节数、sha256。
- 预检输出（应为退出 0），以及预检命令原文。
- @1 评审的记录路径、结论、逐条发现；若改了代码，报改动后再建的受审束 sha。
- 三个数字：本轮改了几次代码、重建了几次受审束、@1 是第几轮。

## 5. 边界

- 可写：`src/codist/supervisor_preview.py`、`src/codist/worker_prompt.py`、`src/codist/worker.py`、`src/codist/ledger_view.py`、`src/codist/drawing_inputs.py`、`src/codist/review_debt.py`、`tests/test_supervisor_preview.py`、`tests/test_ledger_view.py`、`docs/capability-baseline.json`、`tests/test_capability_claim_binding.py`、`tests/test_code_capability_trace.py`，加上本轮派工目录下的受审束与任务 diff。
- 其余一律不碰。

## 只读引用

- drawings/DRW-0028.md
- reviews/D-9e297399f882471597f8cc7b909144c0.json
- run/workers/cf29087a82824e3490e3c13c7746f98f/review-run.out
