# DRW-0019 / T02 只读自评审 r3：r2 修复后的复审

你是**只读**评审者。工作区 `F:\codist`。只读文件、只做判断；**不要运行测试套件**，
不要对仓库根跑 `codist.closure check`，不要写任何文件。评审结论只输出 P0/P1/P2/P3
findings 与计数。

## r2 的 3 条 findings 与修复位置

1. **P1 目录替换后仍按旧路径清理 / 发布后未复检**：`_write_failure` 现在
   （a）写入后 identity 变化时**不再 `os.unlink` 任何路径**，临时文件保留给人工；
   （b）`os.replace` 前复查目标链接/硬链接；（c）`os.replace` 后再次比较
   `(st_dev, st_ino)` 与 `container.resolve()`，变化即返回 `written=True` +
   problem（结果不可信）。回归：
   `tests/test_review_channel.py::Negatives.test_failure_write_does_not_cleanup_after_directory_swap`
   与 `test_failure_write_rechecks_identity_after_publish`。
2. **P2 不同制品的 due 被 review_id 去重合并**：`review_channel.review_id(artifact,
   artifact_hash)` 现在把 `(artifact, artifact_hash)` 编进标识；`a/drawing.md` 与
   `b/drawing.md` 是两个独立任务。回归：
   `test_same_stem_distinct_artifacts_do_not_collide` 断言两条 due。
3. **P2 同一到期轮次重复 tick 会重复发起**：`backoff` 新增
   `_already_dispatched(root, record)`：同一 `review_id` 且 `review.requested`
   事件时点不早于失败记录 `at` 时，本轮放进 `payload.dispatched` 而不是
   `payload.due`；账本读不了返回 `E_SEGMENT_TAMPERED`（登记码）。
   `Backoff.test_c1` 断言连续两次 tick 只落一条请求。

## 要审的文件

- `src/codist/review_channel.py`（D-01）
- `tests/test_review_channel.py`（D-02）
- `tests/review_channel/{__init__,probe,reuse,backoff}.py`（D-05 red 探针）
- `tests/fixtures/review-channel/`（D-03）
- 对照合同：`dispatch/DRW-0016/T07/receipt.md` §4、`docs/M6-REVIEW-REQUIREMENTS.md`
  §4.3 / §11、`drawings/DRW-0019.md` T02（rev4）与 §4.1–4.2、
  `src/codist/review.py`（**只读**，不许改）

## 复审必须逐条回答

1. 接口签名/返回结构是否与 T07 合同逐字一致；`ok=false` 的码是否都在
   `code_registry.KNOWN_REJECT_CODES`；`ok=true` 时 `backoff.payload.due` 是数组、
   `retry_after` 恰好三段非负整数秒；`review.py` 是否未被修改。
2. 1–5 组、首个成功即用、全失败不放行、三段退避是否真判；全失败是否写
   `review.failed` 记录并返 `ok=false`；`backoff` 是否按 `attempt` 推进三段并拒绝
   未到点、是否避免同一轮重复派发。
3. 报告是否记录实际组与提示词哈希（解析报告正文的 c4 测试是否真断言）。
4. 时钟是否只用 `at` / `<root>/review-clock.json`，缺时钟是否 fail-closed 且不写
   不可读记录；默认传输是否有真实网络调用。
5. red 探针是否先真实调用再 `self.fail`（永远 exit 1）、是否不被 discover 收集。
6. 边界：是否碰 `review.py`、`prd/`、`arch/`、`drawings/`、`ledger/`（真实）、
   `reviews/`（真实）、`skills/`；夹具账本是否只在夹具内；是否用 Git；
   `review.failed` 未登记为账本事件是否在 `propose.md` 说清。
7. **r2 三条是否真的关掉**（逐条指到新代码/新测试；若仍成立请重新给 P 级别）。

## 输出格式

```
P0: n
P1: n
P2: n
P3: n
verdict: pass|fail
```

每条 finding：级别、文件:行、违反哪条合同、最小修法。只读评审不跑套件。
