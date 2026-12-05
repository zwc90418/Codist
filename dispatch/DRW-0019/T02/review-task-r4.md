# DRW-0019 / T02 只读自评审 r4：r3 修复后的复审

你是**只读**评审者。工作区 `F:\codist`。只读文件、只做判断；**不要运行测试套件**，
不要对仓库根跑 `codist.closure check`，不要写任何文件。评审结论只输出 P0/P1/P2/P3
findings 与计数。

## r3 的 4 条 findings 与修复位置

1. **P1 目录替换期间仍可能经可替换路径发布**：`_write_failure` 现在是
   **每轮一份新文件 + `O_EXCL` 直接创建**（文件名含 attempt），不再 `os.replace`、
   不再创建/清理临时文件；目标已存在只接受同字节，不同字节一律拒。写入前/后比较
   `(st_dev, st_ino)` 与 `container.resolve()`；目录被替换只报 problem，不删/不覆盖。
   回归：
   `tests/test_review_channel.py::Negatives.test_failure_write_does_not_create_after_directory_swap`
   `test_failure_write_does_not_overwrite_on_real_directory_swap`（**真实**替换
   reviews/ 并放入同名受害者，断言 O_EXCL 拒绝且受害者字节不变）
   `test_failure_write_rechecks_identity_after_publish`。
2. **P2 旧 `review.requested` 吞掉下一轮**：请求标识改为
   `dispatch_review_id(record) = <review_id>.a<attempt>`；`backoff` 只按这个精确 id
   查已派发，不再用事件时点比较。回归：
   `Backoff.test_c1_next_attempt_not_swallowed_by_previous_tick`
   （10:15 派发 attempt 1 → 同一时点失败 attempt 2 → 11:15 仍得到 `<id>.a2`）。
3. **P2 并发 tick 重复派发**：T02 侧已提供 attempt 级幂等 id，`backoff` 串行重复
   不追加（`Backoff.test_c1` 第二次 tick due=0）。**并发“查—写”原子性在
   `review.py:command_tick`**：`backoff` 返回后、`tick` 追加前没有锁。T02 无权改
   `review.py`，Windows 也没有可跨返回持有的 dir_fd；已在
   `dispatch/DRW-0019/T02/propose.md` 写第二项 `propose(repair)`：T07 在
   `ledger.locked()` 内按 `(event, payload.review_id)` 查重后追加。请把这一项判为
   **T07 repair 边界**，而不是 T02 可单独关闭的实现缺陷；若认为 T02 可以不改
   `review.py` 关闭它，请给出具体机制。
4. **P2 red 探针陈旧断言**：`tests/review_channel/backoff.py` 现在使用 temp 副本
   （去掉 ledger 事件）、断言 `review_channel.review_id(...) + ".a1"`，再执行指定
   `self.fail`；不再因陈旧 `drawing` 断言提前失败。

## 要审的文件

- `src/codist/review_channel.py`（D-01）
- `tests/test_review_channel.py`（D-02）
- `tests/review_channel/{__init__,probe,reuse,backoff}.py`（D-05 red 探针）
- `tests/fixtures/review-channel/`（D-03）
- `dispatch/DRW-0019/T02/propose.md`（两项 repair）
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
7. **r3 四条是否真的关掉**（逐条指到新代码/新测试）；第 3 条若判为 T07 repair，
   请明确写“已移交 T07 / 不属 T02 P 级”。

## 输出格式

```
P0: n
P1: n
P2: n
P3: n
verdict: pass|fail
```

每条 finding：级别、文件:行、违反哪条合同、最小修法。只读评审不跑套件。
