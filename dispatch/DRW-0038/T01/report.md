STATUS: done

# DRW-0038/T01 施工报告（Dispatch `D-43a58400253f4db6b0614cf710c586ad` / Run `2f8b64e4ba0b4e7c9153904a629ab1f0`）

## 1. 结论摘要

- **收尾状态**：**`READY_TO_ACCEPT`**（无阻断；未写 `terminal.json`）。
- **核心改动**：
  - 仅修改 `src/codist/channel_adapter.py:24` 一行 `_PROBE_PROMPT`：改为仅要求输出下方追加的单个 JSON 回执对象（`result` 填 `{"probe":true}`），不再要求裸文本 `OK`，同时保留「不要调用工具、不要写文件」。净增 `0` 行，实测总行数 **`399`** 行（上限 `<= 400`）。
  - 在 `tests/test_channel_adapter.py` 的 `ChannelAdapter` 用例类末尾新增 `test_probe_prompt_matches_receipt_contract`（未改动任何既有用例断言）。
  - 回执解析与终态判定（`_native_terminal` / `_unwrap_codex_receipt`）及 `30000` 字符 / `65534` 字节上限一行未动。
- **评审通道实测恢复**：
  - `CODIST_LIVE_PROBE=1` 下 `codex`（`gpt-6.2-astra`）第 1 次尝试即自检通过（`run/channel-probes.jsonl` 末条：`at=2026-11-27T18:39:26+00:00, attempt=1, verdict="ok", class="", latency_ms=12530`），结束了此前连续 15 次 `failed`。
- **本轮评审结论**：
  - 评审记录：`reviews/D-43a58400253f4db6b0614cf710c586ad.json`（SHA-256 `8ef51ef42ab8f7820d53c7c17c4f0d368f3ec16c68d30602c20172698329238d`）
  - `mode`：`baseline`（`round=1`，`at=2026-11-28T02:39:13+08:00`）
  - 计数：**`P0=0, P1=0, P2=0, P3=0`**（开放 P2 共 **`0`** 条）
  - 结论：**`pass-with-notes`**（三透镜 `arch=accepted / biz=accepted / break=accepted`，`trace_coverage=verified`）
  - 机器校验：`codist.review check reviews/D-43a58400253f4db6b0614cf710c586ad.json --blast --json` 退出码 **`0`**（`records="ok"`）

---

## 2. 六条注册门与实测证据

### 2.1 红步骤证据表

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_channel_adapter | 1 | run/01-C-01.out | 7d134be1f62039ef217043a7a26a853cb6d6a9538c73969bef3175cc36ccec09 |

红证说明：未改 `_PROBE_PROMPT` 时运行 `tests.test_channel_adapter`（11 tests），`test_probe_prompt_matches_receipt_contract` 因 `AssertionError: Regex matched: 'OK' matches '(?i)\\bOK\\b' in '只回 OK。不要调用工具、不要写文件。'` 失败（退出码 `1`，非导入错误）。

### 2.2 全部六条注册门汇总（`run/workers/2f8b64e4ba0b4e7c9153904a629ab1f0/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | run 目录证据文件名 | SHA-256 | 说明 |
|---|---|---|---|---|---|---|
| C-01 | red | `{python} -m unittest tests.test_channel_adapter` | `1` | `run/01-C-01.out` | `7d134be1f62039ef217043a7a26a853cb6d6a9538c73969bef3175cc36ccec09` | 改前红证：新用例命中旧提示词含裸文本 `OK`（AssertionError） |
| C-02 | green | `{python} -m unittest tests.test_channel_adapter` | `0` | `02-C-02.out` | `40b8fc42d30769102997ae79a48e35153a33c83c3c66f2e8f5e25d656673253f` | 改后全绿（11 tests OK） |
| C-03 | green | `{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_recorded_native_channel_argv_workspace_root_and_terminal_state` | `0` | `03-C-03.out` | `2c36360048ae616ba2c3ec1bb87460b2bbe885aad7a5d08dbc4bf80a56c7414c` | AC-196/c1 原样通过 |
| C-04 | green | `{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_agy_false_green_denial_stream_json_and_prompt_guard` | `0` | `04-C-04.out` | `329d4af43b22b18f8ffee4795e33accb662dee36b6cbdffa55eef726c1b8cf0f` | AC-196/c2 原样通过 |
| C-05 | green | `{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_unsafe_placeholder_and_budget_free_backoff` | `0` | `05-C-05.out` | `fbd55304261505a83e0e999dbe5a90b6d8807d2d0a82ba3f1531a2bef143cb86` | AC-196/c3 原样通过 |
| C-06 | green | `{python} -m unittest tests.test_channel_probe tests.test_review_channel` | `0` | `06-C-06.out` | `05e08643bd5a1177207d63055b456c10bbaf5c736cf6f2c4d172516b2ba4fe1a` | 相邻模块回归全绿（55 tests OK） |

### 2.3 `codist.arch check` 与模块实测行数

- 命令：`{python} -m codist.arch check arch/ARCH-0001.md --json`
- 退出码：**`0`**，`findings`: **`[]`**（证据：`run/workers/2f8b64e4ba0b4e7c9153904a629ab1f0/07-arch-check.out`，SHA-256 `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2`）
- `src/codist/channel_adapter.py` 实测行数：**`399`** 行（上限 `400` 行，净增 `0` 行）

---

## 3. 新用例断言说明

`tests/test_channel_adapter.py::ChannelAdapter.test_probe_prompt_matches_receipt_contract` 驱动真实 `ChannelAdapter(..., live_probe=True).probe(codex)` 与 `ChannelAdapter(...).execute(codex, ...)`，断言以下两件事：

1. **提示词形态**：从假 runner 实际收到的 `prompt_file` 正文中拆分出派发追加的 `\n\nFinish with a JSON receipt` 之前的自检提示词前缀，断言其**不得包含裸文本 `OK`**（`assertNotRegex(probe_prefix, r"(?i)\bOK\b")`），且明确要求返回 **`JSON`** 与 **`回执`**，与后续追加的回执契约一致。
2. **两种回执形态的判定**：
   - 干净回执（`output.json` 仅为 `{"request_hash": ..., "result": {"probe": true}}`）：`probe(codex)` 判通过（`ok=True, reason=""`）。
   - 裸文本后跟回执（`output.json` 为 `"OK\n" + receipt`）：`probe(codex)` 判失败（`ok=False`），且 `execute(codex, ...)` 返回 `(ok=False, terminal="failed", error="receipt_unverifiable", exit_code=0, session_terminal="succeeded", receipt_hash="")`，证明严格 JSON 回执判定未放宽。

---

## 4. 受审束与本轮评审记录

- **受审束与 Diff**：
  - `dispatch/DRW-0038/T01/task.diff`：`3,955` 字节，SHA-256 `e1c678feaf03a837e3cfb6493d49fa68348edaade8bf29bfb40c78e7c7a13a39`
  - `dispatch/DRW-0038/T01/code-bundle.json`：`2,465` 字节，SHA-256 `9aa8ce6c0e31e2b781792fa1497198212d7653ac2847295ceecb3403496b2c32`（`changed=declared=["src/codist/channel_adapter.py","tests/test_channel_adapter.py"]`，`undeclared=[]`）
- **本轮评审记录**：
  - 路径：`reviews/D-43a58400253f4db6b0614cf710c586ad.json`（SHA-256 `8ef51ef42ab8f7820d53c7c17c4f0d368f3ec16c68d30602c20172698329238d`）
  - 运行日志：`run/workers/2f8b64e4ba0b4e7c9153904a629ab1f0/08-review-run-1.out`（SHA-256 `d1041990586674bc6db8f6f1105019ba226fbb1a9d4f34011156aef37c977047`）
  - 校验日志：`run/workers/2f8b64e4ba0b4e7c9153904a629ab1f0/09-review-check.out`（SHA-256 `849be324e40a2ae6fabdd7f072433c9029e1c5ae289ee075144e8c08f89d7a00`，`records="ok"`）
  - `mode`：`baseline`（`round=1`，`at=2026-11-28T02:39:13+08:00`）
  - 计数：`P0=0, P1=0, P2=0, P3=0`
  - 结论：`pass-with-notes`（`arch=accepted, biz=accepted, break=accepted, trace_coverage=verified`）

---

## 5. 开放 P2 逐条清单

本轮评审开放 P2：**0 条**（`findings=[]`）。

---

## 6. 禁写集与纪律核对

- 未触碰 `src/codist/channel_probe.py`、`src/codist/review*.py`、`src/codist/supervisor_wake.py`、`.codist/agents.json`、`tests/test_channel_probe.py`、`prd/`、`arch/`、`drawings/`、`ledger/`、`run/supervisor/`、`dispatch/**/dry-run.md`；未执行任何 Git 写操作。
