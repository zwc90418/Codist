# DRW-0019 / T02 只读自评审 r5：r4 修复后的复审

你是**只读**评审者。工作区 `F:\codist`。只读文件、只做判断；**不要运行测试套件**，
不要对仓库根跑 `codist.closure check`，不要写任何文件。评审结论只输出 P0/P1/P2/P3
findings 与计数。

## r4 的 2 条 findings 与修复位置

1. **P1 目录在最后检查后被换成 junction、目标不存在时仍可能在外部目录创建文件**：
   `_write_failure` 现在在 `_bind_directory` 之后额外持有 `_DirectoryLease`：
   - Windows：`CreateFileW` 打开 `reviews/`，只共享读写、**不共享删除**；持有期间
     rename/换 junction 会失败；写目标用该租约内的路径，写前/写后再比较
     `(st_dev, st_ino)` 与 `resolve()`。
   - POSIX：`O_DIRECTORY` fd + `dir_fd` 绑定 `os.open`。
   回归：`test_failure_write_blocks_external_junction_replacement`（真实尝试
   rename + mklink /J 到外部空目录，断言外部目录零新增）、
   `test_failure_write_rejects_linked_reviews_dir`、
   `test_failure_write_does_not_create_after_directory_swap`。
2. **P2 配置变化后派发 ID 重用**：`dispatch_review_id(record)` 现在包含
   `config_sha256[:12]` + `attempt`：`<review_id>.<config>.a<attempt>`；配置 A 的
   `.a1` 不会吞掉配置 B 的 `.a1`。回归：
   `Backoff.test_c1_config_change_gets_new_dispatch_id`
   （旧配置已派发 → 修配置后全失败 → 新配置 `.a1` 到期仍 due）。

## 已在前几轮移交 T07 的边界（r4 已确认“不属 T02 P 级”）

- 并发 tick 的“查—写”原子去重：`propose.md` 第二项 `propose(repair)`，T07 在
  `ledger.locked()` 内查重后追加。T02 提供 attempt/config 级幂等 id，串行重复
  不追加（`Backoff.test_c1` 第二次 tick due=0）。
- `review.failed` 未登记为账本事件：`propose.md` 第一项 `propose(repair)`。

## 要审的文件

- `src/codist/review_channel.py`（D-01）
- `tests/test_review_channel.py`（D-02）
- `tests/review_channel/{__init__,probe,reuse,backoff}.py`（D-05 red 探针）
- `tests/fixtures/review-channel/`（D-03）
- `dispatch/DRW-0019/T02/propose.md`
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
7. **r4 两条是否真的关掉**；已移交 T07 的两项是否仍应算 T02 P 级（若算，请给出
   T02 在不改 `review.py` 的前提下可执行的机制）。

## 输出格式

```
P0: n
P1: n
P2: n
P3: n
verdict: pass|fail
```

每条 finding：级别、文件:行、违反哪条合同、最小修法。只读评审不跑套件。
