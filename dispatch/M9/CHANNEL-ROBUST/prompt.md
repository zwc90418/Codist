<!-- preflight: task=M9-CHANNEL-ROBUST drawing=- stage=build write=src/codist/cli_entry.py,src/codist/channel_adapter.py,src/codist/channel_probe.py,scripts/review.py,tests/test_cli_entry.py,tests/test_channel_probe.py,tests/test_channel_adapter.py,docs/DISPATCH-TEMPLATE.md -->

# M9-CHANNEL-ROBUST：通道入口与探针容错（产品级治本）

设计见 `dispatch/M9/CHANNEL-ROBUST/DESIGN.md`（先读它）。这是**上线后会反复踩的缺陷**，不限于本次施工。

## 现实证据（先看，别重复调研）

1. 在 codex worker 的 shell 里直接跑 `codex` → `SecurityError: UnauthorizedAccess`，
   原因是解析到 `C:\Users\cui\AppData\Roaming\npm\codex.ps1` 被 PowerShell ExecutionPolicy 拦；
   同环境 `cmd /c codex --version` → exit 0（`codex-cli 0.169.0`）。证据：
   `dispatch/M9/channel-probe/nested-codex.md`（fail）与 `nested-codex-cmd.md`（pass）。
2. agy 一次 `Eligibility check failed: Get ".../userinfo": EOF` 就被判死并降级；同一 wrapper 随后两次成功
   （`dispatch/DRW-0025/T04/agy-out.md.log` 与 `dispatch/M9/channel-probe/*`）。

## 交付 1：统一 CLI 入口解析（新模块 `src/codist/cli_entry.py`）

```
resolve_cli(name: str, *, env_var: str) -> tuple[str, ...]
```

- 顺序：环境变量（`CODIST_CODEX`/`CODIST_AGY`）→ `shutil.which`：
  `.exe` → `(path,)`；`.cmd`/`.bat` → `("cmd","/c",path)`；
  `.ps1` **或裸名** → 同目录找 `name.cmd`，有就 `("cmd","/c",<name>.cmd)`；
  否则 `("cmd","/c",name)`。
- Windows 上**永不**直接 exec `.ps1`；错误信息写清判据。
- POSIX：`which` 命中即直接 exec。
- 消费方收敛：`channel_adapter`（codex/agy 的 argv 构造）、`scripts/review.py`（改成 import 它，删掉自己那份 `.cmd` 判断）。

## 交付 2：探针容错（`src/codist/channel_probe.py`）

- `classify_probe_error(exit_code, stderr) -> "transient" | "terminal"`：
  transient = `EOF` / 连接重置 / 超时 / DNS / 5xx / 429；terminal = 命令不存在 / 鉴权无效 / 模型不存在（4xx 非 429）/
  sandbox·ExecutionPolicy 拒绝。
- 组内重试：`probe_retries` 默认 **2**（最多 3 次），退避 `probe_backoff_s` 默认 `[1, 3]` 秒；
  **terminal 立即降级**；transient 用尽才降下一组；全组失败才交给既有 15m/1h/3h。
- 运行时覆盖（不改 `agents_config.py`，它已顶到 400 行上限）：读 `CODIST_PROBE_RETRIES` / `CODIST_PROBE_BACKOFF`
  环境变量，非法值 fail-closed 报 `E_FIELD_OUT_OF_RANGE`；缺省用上面的常量。
- 可观测：每次尝试写一行 ops 记录 `{channel, group_id, attempt, class, elapsed_ms, verdict, excerpt}`，
  `excerpt` 只留**脱敏**后前 200 字符（不得含 token/密钥/绝对家目录路径）。
- **不改**门禁强度：终态失败仍一次降级、全失败仍退避、`E_CAPABILITY` 与 `review.failed` 语义不变。

## 交付 3：worker 自评审的正式入口

`scripts/review.py` 就是正式入口（改成用 `resolve_cli`），并补一条 `--task <DRW-xxxx>/<Txx>`
的可选参数把报告落到 `dispatch/<DRW>/<T>/review-rN.md`（缺省行为不变）。
**不要**去改 `src/codist/review.py` 加 `self` 子命令——它已顶到 2102 行棘轮上限；在 `report.md` 里写明这个约束。

## 验收

```
py -X utf8 -m unittest tests.test_cli_entry tests.test_channel_probe tests.test_channel_adapter
py -X utf8 -m unittest tests.test_review_channel tests.test_review tests.test_worker_contract
```

- 单测：`resolve_cli` 四态（用临时目录造假 `x.exe`/`x.cmd`/`x.ps1` 与假 PATH）；
  `classify_probe_error` transient/terminal 各 ≥3 例；探针「transient→第2次成功」「terminal→立即降级」
  「3 次 transient→降级」「全组失败→退避 + review.failed」；ops 记录字段与脱敏。
- **真实收据**：在 codex worker 里跑一次 `py -X utf8 scripts/review.py --prompt-file … --out …` 成功，
  把 `*.done.json` 与日志存进 `dispatch/M9/CHANNEL-ROBUST/run/`。
- 不新增错误码，不改门禁强度，不跑全量套件（督导跑）。

## 交付 4（追加，D-CH19）：测试不许拿到真实的 DSH 推送栈

**已发生的真实事故**：`tests/test_supervisor_loop.py:86` 起真 `codist.supervisor run` 子进程，`_subprocess_env()`（同文件 :100）
是全量 `os.environ.copy()`，把 `DSH_WEB_URL` / `DSH_HOME` / `DSH_SESSION_ID` 原样交给被测进程；该进程建 Push 栈后
把 `trigger: stage=close` 的唤醒**真实推给了操作员本人**（四次都落在套件运行期间，见 `dispatch/M8/OPS-LOG.md` §49.3）。

要做的三件事：

1. `tests/support.py` 加 autouse 清洗：`DSH_WEB_URL` / `DSH_HOME` / `DSH_SESSION_ID` 一律置空（`patch.dict` + `clear=False`），
   并补一条断言用例：在清洗后的环境里 `supervisor_wake.dsh_transport()` 必须返回 `None`。
2. `tests/test_supervisor_loop.py::_subprocess_env()` 显式 `pop` 掉这三个键（不要只依赖 support 的 autouse，子进程 env 是复制出去的）。
3. 产品侧：`supervisor_wake.dsh_transport()` 的推送文本补上**发起方项目根**与 packet 的 `sha256`（与 R1 的 D-CH18 同一处改动，
   若 R1 已落则只补「收方比对 `pwd`，不符只留痕不动作」这条规则到交接书/派工模板）。

验收：全量套件跑完后，`run/supervisor/` 在**真仓**里不应出现任何新文件；`grep DSH_ tests/support.py` 非空；
并附一条「清洗前 transport 会返回非 None、清洗后返回 None」的对照证据。

