# 本班职责：修好「代码评审通道拿不到三栏结构化作答」——它现在卡住了整条施工链

## 现象（可复现，不是猜测）

`DRW-0027/T01`（纯 align 任务，零代码改动）的 worker 按合同跑自评审：

```
py -X utf8 -m codist.review run --type code --task DRW-0027/T01 \
  --report reviews/D-41c1305842fe4723827cf194681ae3ed.json \
  --dispatch-id D-41c1305842fe4723827cf194681ae3ed --self-review-round 1
→ exit 1
E_FIELD_MISSING: /lenses: 通道没提供结构化作答：必须包含 biz、break、arch 三栏
```

我（督导）用探针命令复现了同一错误两次（先后排除了 provider 因素）：

```
py -X utf8 -m codist.review run --type code --task DRW-0027/T01 \
  --report reviews/CHANNEL-PROBE.json --dispatch-id CHANNEL-PROBE --self-review-round 1
→ E_FIELD_MISSING: /lenses: 通道没提供结构化作答
```

**通道本身是好的**：我直接跑

```
"ping" | codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_provider="custom" \
  -c model_reasoning_effort="high" -s read-only -C F:\codist -o .tmp-codex-probe.md -
→ 输出 pong，exit=0
```

（注：`review.code[0].provider` 原为 `openai`，而本机 `F:\_df_agent_home\codex\config.toml` 用
`model_provider = "custom"`，会 401；我已在项目级 `.codist/agents.json` 把它改成 `custom`，这一层不用你再动。）

## 根因（worker 已定位，我复核过代码不变）

1. `review_channel.review_once` 以 `read_only=True` 调用 `channel_adapter.execute`
   （codex 走 `--sandbox read-only`），同时在提示词里要求评审者把 JSON **写进**临时目录的 `lens-answer.json`。
   **只读沙盒里写不了盘**，于是读回 `b""`，报 `/lenses` 缺失。
2. `review_once` **不检查执行结果**（`ExecResult.ok` / 退出码），也不在失败时回退 `priority=2`
   的 `agy / gemini-4-carbon`，直接当「通道没答」处理。
3. 现成可用但没被读取的通道产物：codex 的 `-o/--output-last-message` 文件、agy 的终端响应文本。

## 必须达成（可执行判据）

1. 对 `read_only=True` 的通道，**不再要求评审者写盘**：从通道已有产物取回答——
   codex 取 `--output-last-message` 落盘文件或 stdout 的最后一条消息；agy 取其终端响应文本。
   `lens-answer.json` 路径保留（可写通道仍可用），但**不是唯一来源**，且顺序上优先内存/落盘文件而不是要求写盘。
2. 从取到的文本里解析出 `biz` / `break` / `arch` 三栏；解析失败要给出**可定位**的错误（哪一路、拿到多少字节、看起来像什么），
   不许再只报一句 `/lenses`。
3. 一号通道失败（非 0 退出、超时、解析不出三栏）时**回退到 priority=2**，并把这个回退写进返回值/日志；
   **全部通道都失败**才报错，且错误里要列出每路的原因。
4. 复现命令必须变绿：

```
py -X utf8 -m codist.review run --type code --task DRW-0027/T01 \
  --report reviews/CHANNEL-PROBE.json --dispatch-id CHANNEL-PROBE --self-review-round 1
```
   → 退出 0，`reviews/CHANNEL-PROBE.json` 存在且含 `biz`/`break`/`arch` 三栏与 `findings`。

## 写集与行数

- 可改：`src/codist/review_channel.py`（现 1338 行，`arch/ratchet.json` 上限 **1415** 行，余量 77）、
  `src/codist/channel_adapter.py`（仅在必须新增「读最后一条消息」的入口时；先改 `review_channel` 优先）、
  `tests/test_review_channel.py`（现 45 KB，可加用例）。
- 禁改：`dispatch/**`、`drawings/**`、`ledger/**`、`prd/**`、`arch/**`、`docs/**`、`tests/test_layers.py`、`tests/support.py`、`run/**`。
- 不许放宽任何既有断言；不许 `@skip`；新增能力必须同时有测试（M1）。

## 证据命令（落盘到 `dispatch/M9/REVIEW-LENSES/run/`）

| id | 命令 | 期望 |
|---|---|---|
| C-01 | 上面那条复现命令（CHANNEL-PROBE） | 退出 **0**；`reviews/CHANNEL-PROBE.json` 含三栏 |
| C-02 | `{python} -m unittest tests.test_review_channel` | 退出 0（含新增用例：只读通道不写盘、解析失败可定位、一号失败回退二号、全失败列出每路原因） |
| C-03 | `{python} -m unittest tests.test_channel_adapter tests.test_review tests.test_review_debt tests.test_worker_entry` | 退出 0 |
| C-04 | `{python} dispatch/M9/gates.py --milestone M8 --no-suite` | 13 条全 `exit=0`，末行 `ALL GREEN` |
| C-05 | `{python} -m unittest discover -s tests -t .` | **全绿**（当前基线 `Ran 3750 tests / OK (skipped=3)`），贴完整两行 |

## 硬约束

- 一个事实一个权威：评审结论的权威在 `reviews/*.json`，不许把三栏解析结果塞进账本或图纸。
- 不许为了变绿而把「只读」改成可写（`read_only=True` 是契约，改它等于绕过沙盒）。
- 不许把 provider/model/effort 写死进代码——配置只从 `.codist/agents.json` / 全局 `agents.json` 解析。
- 施工期间不写 Git。
- 自评审：`py -X utf8 scripts/review.py --prompt-file dispatch/M9/REVIEW-LENSES/review-task.md --out dispatch/M9/REVIEW-LENSES/review-r1.md --model gpt-6.2-astra --timeout 1800`，P0/P1/P2 清零才写报告。

## 报告

`dispatch/M9/REVIEW-LENSES/report.md`：

```
STATUS: done | partial | blocked
CHANGED: <逐文件 + 行数>
EVIDENCE: C-01..C-05（C-01 贴 reviews/CHANNEL-PROBE.json 的三栏摘要与 findings 数）
RULING: <四条判据逐条对应：现在从哪取到三栏、回退怎么证明>
REVIEW: <最终轮 P0/P1/P2/P3>
NEXT: <残留，例如 lens-answer.json 兼容路径>
```
