STATUS: done

# R05-B 报告：生产 `agy` 通道适配器修复（`M8-AGY-ADAPTER-ARGV`）

## 1. 改动摘要
- `src/codist/channel_adapter.py`：
  - `_native_argv` agy 分支：只读走 `--mode plan --sandbox`（无 `--dangerously-skip-permissions`/`--add-dir`）；写入走 `--mode accept-edits --dangerously-skip-permissions --add-dir <root>`（无 `--sandbox`）；单参数 `--print=<完整提示词+回执要求>`；保留 `--output-format stream-json`、`--model`、`--effort`、`--json-schema <inline>`，新增 `--print-timeout <timeout>s`。
  - 提示词长度守卫：创建 `spool` 前拦截 `len(request.prompt) > 30000` 及 Windows（`_AGY_WIN32`）下 `CreateProcessW` 序列化命令行 ≥ 65534 UTF-16LE 字节，走既有 `rejected / E_FIELD_OUT_OF_RANGE`（无新增错误码）。
  - `_records` / `_has_denied` / `_native_terminal` agy 分支：兼容真实 `agy 1.5.16` `{"event":"result","result":{...}}` 与旧回放 `{"type":"result",...}`；拦截 `stderr` / 非 JSON `stdout` 中 `auto-denied` 或 `required the "command" permission`、内外层 `is_error`/`denied_actions`/`error`、`status != "SUCCESS"`（即使 exit 0 仍判 `failed / session_failed`）；超长行、过深嵌套、超限整数、截断对象、裸 NUL/UTF-16、不可读 `stderr` 均判 `terminal_state_unverifiable`；正常结构化工具输出/回复引用拒绝词不误杀。
- `tests/test_channel_adapter.py`：改掉第 308-320 行 3 处锁 `M8-AGY-ADAPTER-ARGV` 旧 bug 的断言并加注说明；新增只读/写入 argv、单 `--print=`、假绿拦截与正常引用对照、长度守卫与编码/截断反例；原有 7 组 codex 断言未弱化。

## 2. 行数对照
| 文件 | 改前 | 改后 | 净增 | 红线 |
|---|---:|---:|---:|---:|
| `src/codist/channel_adapter.py` | 400 | 400 | 0 | ≤ 400（未拆文件、未动 ARCH/棘轮） |

## 3. 验证与真机冒烟
- 单元测试：`tests.test_channel_adapter` **8/8 OK**（exit 0）；全量 `unittest discover` **3641/3641 OK（skipped=3，0 failures / 0 errors）**（exit 0）；`codist.doctor` **OK**（exit 0）。
- 真机冒烟：`channel_adapter.execute` 只读 3 行提示词 + `--print-timeout 120s` → `ok=True`, `terminal="succeeded"`, `session_terminal="succeeded"`, `exit_code=0`（原始输出见 `receipt.md`）。

## 4. 自评审计数
- Codex `gpt-6.2-astra` 只读评审 8 轮收敛（R1 `0/3/2` → R8 终审 `codex-r1.md`）：**`VERDICT: PASS` — P0: 0 / P1: 0 / P2: 0**。

## 5. 未解问题与记债（`M9-AGY-STDIN`）
- **未支持 stdin**：在 `agy 1.5.16` 实测 `--input-format stream-json --output-format stream-json` 两种 NDJSON 形状（60s 超时）均失败（exit 1）：
  1. `{"type":"user","message":{"role":"user","content":"Reply with OK only."}}` → `error: failed to start conversation: backend returned an empty conversation id`
  2. `{"type":"user","content":"Reply with OK only."}` → `error: stream input message is missing the "event" field`
- 按约定放弃 stdin、走 `--print=` 并加 30000 字符 + Windows `CreateProcessW` 守卫；>30 KB 提示词场景记债 **`M9-AGY-STDIN`**。
