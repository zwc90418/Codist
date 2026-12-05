# DRW-0019 / T02 只读自评审 r1：reviewer 通道

你是**只读**评审者。工作区 `F:\codist`。只读文件、只做判断；**不要运行测试套件**
（会挂死/会写夹具），不要对仓库根跑 `codist.closure check`，不要写任何文件。
评审结论只输出 P0/P1/P2/P3 findings 与计数。

## 要审的文件

- `src/codist/review_channel.py`（D-01：`probe` / `reuse` / `backoff`）
- `tests/test_review_channel.py`（D-02）
- `tests/review_channel/{__init__,probe,reuse,backoff}.py`（D-05 red 探针）
- `tests/fixtures/review-channel/`（D-03；含 `ok` / `retry-due` / `retry-missing` /
  `all-failed` / `reuse-config` / `reuse-drift` / `zero-groups` / `six-groups` /
  `config-type`）
- 对照合同：`dispatch/DRW-0016/T07/receipt.md` §4、`docs/M6-REVIEW-REQUIREMENTS.md`
  §4.3 / §11、`drawings/DRW-0019.md` T02（rev4）与 §4.1–4.2、
  `src/codist/review.py`（**只读**，不许改）

## 必须逐条回答的六问

1. **接口签名/返回结构**是否与 T07 合同逐字一致：
   `probe(*, root: str, type: str, artifact: str, artifact_hash: str) -> dict`、
   `reuse(...)` 同形、`backoff(*, root: str, at: str = "") -> dict`；
   返回是否恒有 `ok/code/message/payload` 四键；`ok=false` 的码是否都在
   `codist.code_registry.KNOWN_REJECT_CODES`；`ok=true` 时 `backoff.payload.due`
   是数组、`retry_after` 是恰好三段非负整数秒。`review.py` 是否**未被修改**。
2. **1–5 组、首个成功即用、全失败不放行、三段退避**是否真判：
   `probe` 是否在探针前拒 0/6 组；是否按 priority 串行、首个成功即停；
   全失败是否写 `review.failed` 记录并返回 `ok=false`（CLI 退 2、不写报告）；
   `RETRY_AFTER` 是否 15m/1h/3h，`backoff` 是否按 `attempt` 真正推进三段并拒绝
   未到点；`tick` 的 `due` 是否只来自到期记录。
3. **报告是否记录实际组与提示词哈希**：`probe.payload.actual_group` /
   `actual_group_index` / `attempts` / `prompt_sha256` 是否进 `review.py` 的报告；
   c4 测试是否解析报告正文断言，而不是只断言返回码。
4. **时钟可注入、无真实网络**：`backoff` 是否只用 `at` 或 `<root>/review-clock.json`，
   不读墙钟；`probe` 在没有 `at` 形参时如何取得时点（是否 fail-closed）；默认探针
   传输是否有任何 socket/HTTP/subprocess 网络调用；测试是否 patch 了 socket。
5. **red 探针是红色收据**：`tests/review_channel/{probe,reuse,backoff}.py` 是否先真实
   调用被测对象、再做断言、最后 `self.fail("…尚未实现…")`，从而**永远 exit 1**；
   有没有被写成“实现后转绿”的回归测试；是否被 `unittest discover` 误收集。
6. **边界**：是否碰了 `src/codist/review.py`、`prd/`、`arch/`、`drawings/`、
   `ledger/`（真实账本）、`reviews/`（真实仓库）、`skills/`；夹具账本是否只在
   `tests/fixtures/review-channel/` 内；是否用了 Git；是否把 `review.failed`
   未登记成账本事件这件事说清楚（`review_channel` 只落 reviews 侧记录 + propose）。

## 额外核对（可判则判）

- `reuse` 的 W-04：`priority` 字符串是否由 **reuse** 报 `E_TYPE_MISMATCH`（而不是
  probe 先拒，导致边没被走到）。
- `review.failed` 记录的 `released: false` 是否被 `backoff` 校验（翻成 true 即拒）。
- 幂等：同一 `(config, artifact, artifact_hash)` 是否只有一份失败记录；重试是否只
  推进 `attempt` 而不追加第二条。
- 夹具 `ok` / `all-failed` / `retry-due` 的账本是否合法可读（不是手写坏链）。

## 输出格式

```
P0: n
P1: n
P2: n
P3: n
verdict: pass|fail
```

每条 finding 给出：级别、文件:行、为什么违反哪条合同、最小修法。只读评审不跑套件；
不要用“我没跑所以不确定”当 finding。
