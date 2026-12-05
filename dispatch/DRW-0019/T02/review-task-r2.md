# DRW-0019 / T02 只读自评审 r2：r1 修复后的复审

你是**只读**评审者。工作区 `F:\codist`。只读文件、只做判断；**不要运行测试套件**，
不要对仓库根跑 `codist.closure check`，不要写任何文件。评审结论只输出 P0/P1/P2/P3
findings 与计数。

## r1 的 4 条 findings 与修复位置

1. **P1 失败记录写入可越界覆盖**：`_write_failure` 现在（a）`reviews/` 必须是
   root 内真实目录，解析后逃逸/链接/junction 即拒；（b）`_bind_directory` 记录
   `(st_dev, st_ino)`，发布前后比较；（c）临时文件用 `O_EXCL` 创建（不跟随既有
   链接），目标已有硬链接（`st_nlink > 1`）即拒。回归：
   `tests/test_review_channel.py::Negatives.test_failure_write_rejects_hardlinked_target`
   与 `test_failure_write_rejects_linked_reviews_dir`。
2. **P2 缺时钟写出不可读记录**：`probe` 全失败分支先读 `_clock(root)`；没有
   `review-clock.json`（且 `probe` 无 `at` 形参）就返回 `E_FIELD_MISSING` 且**不写**
   `at=""` 记录；`_write_failure` 自身也拒绝空时钟。回归：
   `test_missing_clock_fails_closed_without_record`。
3. **P2 幂等键文件名不含完整 artifact**：`failure_name()` 现在用
   `(config_sha256, artifact, artifact_sha256)` 的稳定摘要做文件名，`a/drawing.md`
   与 `b/drawing.md` 不再互相覆盖；回归：
   `test_same_stem_distinct_artifacts_do_not_collide`。
4. **P2 退避秒数可被记录改写**：`_failure_findings` 要求记录里的
   `retry_after` 恰好等于 `[900, 3600, 10800]`（`[0,0,0]` 即
   `E_FIELD_OUT_OF_RANGE`）；`_next_due` 取模块常量而不是记录值。回归：
   `test_failure_record_retry_after_must_be_canonical`。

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
   未到点。
3. 报告是否记录实际组与提示词哈希（解析报告正文的 c4 测试是否真断言）。
4. 时钟是否只用 `at` / `<root>/review-clock.json`，缺时钟是否 fail-closed 且不写
   不可读记录；默认传输是否有真实网络调用。
5. red 探针是否先真实调用再 `self.fail`（永远 exit 1）、是否不被 discover 收集。
6. 边界：是否碰 `review.py`、`prd/`、`arch/`、`drawings/`、`ledger/`（真实）、
   `reviews/`（真实）、`skills/`；夹具账本是否只在夹具内；是否用 Git；
   `review.failed` 未登记为账本事件是否在 `propose.md` 说清。
7. **r1 四条是否真的关掉**（逐条指到新代码/新测试；若仍成立请重新给 P 级别）。

## 输出格式

```
P0: n
P1: n
P2: n
P3: n
verdict: pass|fail
```

每条 finding：级别、文件:行、违反哪条合同、最小修法。只读评审不跑套件。
