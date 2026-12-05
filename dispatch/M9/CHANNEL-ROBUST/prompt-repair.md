<!-- preflight: task=M9-CHANNEL-ROBUST drawing=- stage=repair write=src/codist/channel_adapter.py,tests/test_channel_adapter.py,tests/test_channel_probe.py,dispatch/M9/CHANNEL-ROBUST/report.md -->

# M9-CHANNEL-ROBUST 返修：撤回 agy stdin 那一项，探针排除 agy

上一版由 `dispatch/M9/CHANNEL-ROBUST/prompt.md` 派工，报告在 `dispatch/M9/CHANNEL-ROBUST/report.md`。督导复核发现**交付一建在一个错误前提上**，必须撤回；交付二（codex 对象 `result`）与交付三的骨架保留。本次只做下面四件事，别扩面。

## 1. 证据：`--print=-` 根本不读 stdin

督导在真实环境里跑了四次（同一台机、同一 agy）：

1. `agy --model gemini-4-neon-high --mode plan --sandbox --print=-` + stdin 喂一句话 → 回的是「已进入规划模式，请问本次需要规划什么任务或阶段？」，即**当成交互式 plan 会话**，没读 stdin。
2. `agy --model gemini-4-neon-high --print=- --print-timeout 90s` + stdin 喂「请只回复这个暗号：PONG-42」→ `jetski: no output produced — a tool required the "command" permission … auto-denied`，exit 0 但**没有回答**，说明它去跑工具而不是读 stdin。
3. `agy --model gemini-4-neon-high --print=请只回复这个暗号：PONG-42`（内联，即改造前的写法）→ 回 **`PONG-42`**，exit 0。这条证明 agy 本身健康、内联提示词可用。
4. `agy --input-format text --print=-` + stdin → 回「你好，我在 F:\codist 就绪」，同样**没读 stdin**。

结论：agy 没有可用的 stdin 传提示词通路。上一版报告 §1 把「exit 0 + 起了一轮 + 0 次 `E_FIELD_OUT_OF_RANGE`」当成 stdin 可用的证据，这个推断不成立（那只是 plan 会话的通用开场与命令权限拒绝）；上一轮的真实收据 A（76,541 B 提示词）也不构成有效证据。**如实承认这条推断错误**，不要辩解。

## 2. 要做的四件事

1. **完整撤回交付一**：`_native_argv` 的 agy 分支恢复成 `f"--print={text}"`，`text` 参数回到签名里；恢复 `len(request.prompt) > _AGY_MAX_PROMPT` 的长度判据与 `_AGY_MAX_PROMPT` 常量（与改造前逐字等价）。目标是 agy 施工通道行为与上一版派工前**完全一致**。
2. **探针排除 agy**：`run/channel-probes.jsonl` 里 agy 三次尝试全是 `auto-denied`（只读模式下它要跑命令，headless 必拒），agent 无法用只读模式做探针。改成：`live_probe=True` 时只有 `codex` 与 `custom-cli` 发真请求，`agy`/`fake`/`dsh`/`local` 仍走原来的可执行文件可用性判据。写清理由（只读模式不可探测），不要写成「agy 不可用」。
3. **改测试**：上一版新增的那条断言「agy 也走 live probe」的用例按新口径改掉（agy 不跑 runner、不写探测记录）；补一条「agy 仍按可执行文件判可用」的用例。其余用例不动。
4. **改报告**：`dispatch/M9/CHANNEL-ROBUST/report.md` 里 §1 与收据 A 的结论改成「agy 无 stdin 通路，已撤回；agy 施工仍走内联 argv，长度上限保留」，并在 §8 风险里记一条「agy 无法做只读探针，`review` 的 agy 通道实际不可用（只读模式必被命令权限拒）」——评审通道由督导另行处理，你不用改配置。

## 3. 收尾

- `py -X utf8 -m unittest tests.test_channel_adapter tests.test_channel_probe tests.test_review_channel tests.test_worker_entry tests.test_supervisor_budget tests.test_supervisor_wake` 全绿，存 `dispatch/M9/CHANNEL-ROBUST/run/targeted2.out`。
- `py -X utf8 -m unittest discover -s tests -t .` 全绿，存 `dispatch/M9/CHANNEL-ROBUST/run/full2.out`。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md --json` 的 `findings` 必须为空；`src/codist/channel_adapter.py` 仍 ≤400 行。
- 一行真实验证：`agy --model gemini-4-neon-high --print=请只回复这个暗号：PONG-42` 必须回 `PONG-42`（把输出存 `run/agy-inline.check.txt`）。

## 4. 不许做的

- 不许碰 `worker.py`、`.codist/agents.json`、`src/codist/review_lenses.py`、`src/codist/supervisor_wake.py`、图纸、账本、`reviews/`。
- 不许动 Git；不许删既有用例；不许放宽判据；不许把「撤回」做成「保留但加开关」这种双路径。
- 报告写完就收尾，不开宿主 Goal、不自循环。
