# DRW-0019 / T02 只读自评审 r6：r5 修复后的复审

你是**只读**评审者。工作区 `F:\codist`。只读文件、只做判断；**不要运行测试套件**，
不要对仓库根跑 `codist.closure check`，不要写任何文件。评审结论只输出 P0/P1/P2/P3
findings 与计数。

## r5 的 2 条 findings 与修复位置

1. **P1 POSIX 租约未绑定已验证目录身份**：`_lease_directory` 的 POSIX 分支改为
   `os.open(..., O_DIRECTORY | O_NOFOLLOW)`，并对 fd 做 `os.fstat` 得到
   `(st_dev, st_ino)` 存进 `_DirectoryLease.identity`；`_write_failure` 在租约后先
   核对 `lease.identity == _bind_directory` 的 identity，不一致即拒。后续写入用
   `dir_fd` 绑定该 fd。回归：`Negatives.test_directory_lease_holds_identity`
   （Windows 断句柄；POSIX 断 fstat identity）；Windows 侧另有
   `test_failure_write_blocks_external_junction_replacement`（真实 rename + mklink /J
   到外部空目录，断言外部零新增）。
2. **P2 选择最新失败记录时又丢了 config 身份**：`backoff` 的 `latest` 键改为
   `(review_id, artifact, artifact_sha256, config_sha256)`；配置 A、B 的失败链
   各自选最新，旧配置已派发的 `.a1` 不会覆盖新配置的 `.a1`。回归：
   `Backoff.test_c1_config_change_gets_new_dispatch_id` 现在让 A、B **同一 at**，
   断言新配置仍出现在 due。

## 已移交 T07 的边界（前几轮已确认“不属 T02 P 级”）

- 并发 tick 的“查—写”原子去重：`propose.md` 第二项 `propose(repair)`。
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
7. **r5 两条是否真的关掉**；已移交 T07 的两项是否仍应算 T02 P 级（若算，请给出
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
