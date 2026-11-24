# R05-B 派工：生产 `agy` 通道适配器修复（债务 `M8-AGY-ADAPTER-ARGV`）

你是施工 worker。工作区 `F:\codist`。只做这一件事：把 `src/codist/channel_adapter.py` 的 agy 通道修成真能用，并把锁住旧 bug 的测试一起改对。

**开工先读**：`src/codist/channel_adapter.py`（尤其 `_native_argv` 219-234、`_native_terminal`、`execute` 316-360）、`tests/test_channel_adapter.py:267-345`、`dispatch/M8/tools/run_worker_agy.py`（**只读参考，不许改**：它是已被验证可用的场外派工脚本）。

## 已实测的四处失灵（不是猜测）

1. `_native_argv` 把 `--print` 当**无值开关**放在 `--output-format` 之前；agy 的 `--print` 是带值标志（help：`--print  Run a single prompt non-interactively and print the response`），于是它把 `--output-format` 当提示词吞掉，**真提示词根本没传**。
2. `*(("--sandbox",) if not request.read_only else ())` **极性写反**：agy 的 `--sandbox` 是 `Run in a sandbox with terminal restrictions enabled`（更受限），只读才该加，写入不该加。
3. 写入路径没传 `--dangerously-skip-permissions`，非交互下工具权限被自动拒绝，进程可能**退 0 但什么也没执行**（假绿）。
4. `tests/test_channel_adapter.py:308-320` 把这些错误行为写成了断言（`--print` 裸开关、写入模式 `--sandbox`、只读无 `--sandbox`）——旧断言锁的是 bug，必须改，并在测试注释里注明原因。

## 要做的事

### 1. `_native_argv` agy 分支
- `request.read_only is True`：`--mode plan --sandbox`，**不传** `--dangerously-skip-permissions`；
- `read_only is False`：`--mode accept-edits --dangerously-skip-permissions --add-dir <root>`，**不传** `--sandbox`；
- 提示词：**默认用 `--print=<完整提示词>` 单参数**（场外脚本实测可用），保留 `--output-format stream-json`、`--model`、`--effort`、`--json-schema <inline>`，并按配置加 `--print-timeout <timeout>s`。

### 2. stdin 实验（最多 10 分钟，可选加分，不许猜）
先试着用 `--input-format stream-json` 从 stdin 读一条 NDJSON（help 原文：`stream-json reads one NDJSON message per line from stdin`）。**两种消息形状各试一次、每次 60 s 超时**；都失败就放弃 stdin、走 `--print=`，并在 report 里写清试了什么、原始报错、记债 `M9-AGY-STDIN`（>30 KB 提示词会撞 Windows argv 上限）。**没跑通就不许在代码或报告里写"已支持 stdin"。**

### 3. 提示词长度守卫
若最终走 `--print=`：prompt 超过 30000 字符时报错退出（走既有失败路径，**不新增错误码**），不许静默截断或让系统抛原生超长错误。

### 4. 假绿拦截（`_native_terminal` 的 agy 分支）
输出或 stderr 里出现 `auto-denied` 或 `required the "command" permission` → 判**失败**（`terminal_state_unverifiable` 或既有失败终态），**即使进程 exit 0**；`request_hash` 绑定校验保持现状。

### 5. 行数红线
`src/codist/channel_adapter.py` 现 **400/400**，改后必须 **≤400（净增 ≤0）**：合并重复分支、压注释，不许新增棘轮豁免、不许拆文件（拆文件要动 ARCH）。做不到就 `STATUS: blocked`，不许偷偷超。

### 6. 测试（`tests/test_channel_adapter.py`）
- 改掉锁 bug 的三处旧断言（第 308-320 行），并在注释里写"旧断言锁的是 `M8-AGY-ADAPTER-ARGV`"；
- 新增：只读 argv 含 `--mode plan`/`--sandbox`、不含 `--dangerously-skip-permissions`；写入 argv 含 `--mode accept-edits`/`--dangerously-skip-permissions`/`--add-dir <root>`、不含 `--sandbox`；
- 新增：提示词必须完整出现在 argv（`--print=<prompt>` 单参数，且 argv 里没有第二个 `--print`）；
- 新增：`auto-denied` + exit 0 → `ok is False` 且终态失败；
- 既有的 7 组 codex 断言**不许弱化**。

### 7. 真机冒烟（必须做一次）
用修好的 `channel_adapter` 跑一个 3 行提示词（只读、`--print-timeout 120s`），要求 `ok is True` 且 `session_terminal == "succeeded"`。原始输出贴进 receipt。**跑不通就报 blocked、贴原始报错，不许伪造。** 不要动 `run_worker_agy.py`。

## 硬规矩

1. **写集**：`src/codist/channel_adapter.py`、`tests/test_channel_adapter.py`、`dispatch/M8/REPAIR-03/R05B/{report.md,receipt.md,codex-r1.md,review-task-r1.md}`。**禁写**其它一切（`worker.py`、`review_channel.py`、`agents_config.py`、`docs/**`、`prd/**`、`arch/**`、`ledger/**`、`drawings/**`、`dispatch/M8/OPS-LOG.md`）。要动别的文件就停下写 blocked。
2. **不新增错误码、不新增 CLI、不改其他通道的 argv 语义**。
3. 证据命令（PYTHONPATH 用绝对路径）：
   ```powershell
   $env:PYTHONPATH="F:\codist\src"
   py -X utf8 -m unittest tests.test_channel_adapter -q
   py -X utf8 -m unittest discover -s tests -t . -q
   py -X utf8 -m codist.doctor
   ```
   全量必须 **0 failures / 0 errors**；不许改无关测试求绿。
4. 不做 Git 提交、不 `git reset/checkout/clean`。
5. 自评审：`codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o F:\codist\dispatch\M8\REPAIR-03\R05B\codex-r1.md -`，题目写 `review-task-r1.md`：① argv 是否真的把 prompt 传进去、极性是否对；② 假绿拦截会不会误杀正常成功；③ 行数是否守住 400；④ 有没有偷偷改别的通道/加错误码。P0/P1 清零再复审。
6. 完工写 `report.md`（首行 `STATUS: done|blocked`，≤1 屏：改了什么、行数对照、测试与冒烟结果、自评审计数、未解问题）与 `receipt.md`（逐条命令 + 退出码 + 关键输出）。
