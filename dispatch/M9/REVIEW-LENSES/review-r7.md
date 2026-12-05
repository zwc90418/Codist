**结论：R7 不通过。P0: 0 / P1: 2 / P2: 1 / P3: 1。** R6 六项中，5 项 `resolved`，1 项 `open`；另发现 2 条 P1、1 条 P3。已只读检查源码、工作区差异和测试断言，未修改文件，未运行测试。`channel_adapter.py` 为 398/400 行，`review_channel.py` 为 1412/1415 行，均未超限。

**R6 逐条核销**

| R6 finding | 状态 | 核查结果 |
|---|---|---|
| P1-3：解包后重复花预算 | `resolved` | `src/codist/review_channel.py:1130` 直接返回递归结果，内层未命中也不会回到外层扫描。预算断言存在，但回归样本有盲点，见下方 P3。 |
| R4 P1：Codex 终态优先 | `resolved` | `src/codist/channel_adapter.py:349` 先扫 stdout，拒绝重复终态、截断和 `turn.failed`，之后才读 `output.json`。`tests/test_review_channel.py:1434` 的失败与重复终态两例都保留了合法输出文件。 |
| R5 P2-1：误把字符串值当 `lenses` 键 | `resolved` | `src/codist/review_channel.py:1101` 要求完整字面量后跟冒号。`tests/test_review_channel.py:1388` 覆盖了值为 `"lenses"`、带 600 KB 证据的 finding，并断言返回结果保留其 ID。 |
| R5 P2-2：delta 选组与正式校验一致 | `open` | 漏报 `pending` 已能触发回退，但 `src/codist/review_channel.py:1063` 传给 `_delta` 的是原始 diff 中的 `+` 行；正式评估还会按前后源码快照剔除未变行（`src/codist/review_lenses.py:366`）。若一行仍在累计 diff 中、但相对上一轮未变，首组在该行新增 P1/P2 仍会被选中，随后正式评估拒绝，跳过备组。应让选组直接复用当前 `ReviewLenses` 实例的 `evaluate` 或其 `added`，并覆盖此回退场景。 |
| R6 P2-1：只读提示保留 U+2028 | `resolved` | `src/codist/review_channel.py:1026` 只按 LF 切前两行；`tests/test_review_channel.py:1506` 从 `execute` 实收的提示中解析快照，与含 U+2028 的原对象比较。 |
| R6 P2-2：未知 finding 码触发回退 | `resolved` | `src/codist/review_channel.py:1053` 在选组前检查共享白名单；`tests/test_review_channel.py:1540` 核对了备组索引、返回正文和失败原因。 |

**新发现**

- **P1 — AGY 兼容路径会采纳明确失败的作答。** `src/codist/channel_adapter.py:369` 识别到 `result` 就提取正文，不检查 `status` 或 `is_error`。当兼容适配器返回 `ok=True`、日志终态却是 `status: "FAILED"` 且 `response` 含合法三栏答案时，`review_once` 会选中失败组。应与原生路径 `src/codist/channel_adapter.py:140` 共享失败判据，并覆盖“失败终态带合法正文仍回退”。
- **P1 — 非围栏正文里的嵌套答案可以盖掉外层 finding。** `src/codist/review_channel.py:1110` 按键出现的逆序尝试对象，不区分祖先与后代。若外层答案含 P1，末尾附有一个同样能通过校验、但 `findings: []` 的示例对象，`src/codist/review_channel.py:1150` 会先返回内层答案，静默丢掉 P1。应优先校验包含该候选的外层答案；有歧义时拒绝，而不是用后代替换外层。回归断言应核对外层 finding ID。
- **P3 — 预算用例不能检出原来的 fall-through。** `tests/test_review_channel.py:1378` 用 `json.dumps` 包装后，外层的 `"lenses"` 已被转义；即便恢复旧的 fall-through，外层也会在 `src/codist/review_channel.py:1140` 提前退出，字节总量断言仍会通过。建议在该样本中同时记录 `_brace_positions` 的实参，断言只扫描解包后的正文；另可直接断言解包成功后不再对外层调用 `_fenced_blocks`，使恢复旧控制流时测试必然失败。