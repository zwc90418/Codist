# DRW-0056/T02 · R36 施工合同（一次操作一份已验视图）

本班职责：让下面 **4 项**文档测试转绿，其余 8 项**冻结不许动**（它们属于下一班的前驱链语义）。
图纸：`DRW-0056` rev4（`drawing_hash=309720e6…`）。仓库根：`F:\codist`。

## 0. 环境（必须照抄，先设 TEMP）

```powershell
cd F:\codist
New-Item -ItemType Directory -Force -Path F:\codist\.tmp | Out-Null
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='src'
```

**为什么必须设 TEMP**：你的运行沙箱只许写工作区，系统临时目录会抛
`PermissionError [WinError 5] ...\Packages\sandbox.{…}\AC\Temp\…`，一跑就是 80 多个假错误。
上一班已经踩过，别把它当产品缺陷。

测试命令：

```powershell
E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run     # 目标 4 项转绿，其余 8 项原样
E:\python\python.exe -X utf8 -m unittest tests.test_m6_review          # 必须保持 66 项 OK
E:\python\python.exe -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm   # 必须 93 项 OK
git diff --check -- src/codist tests
```

基线文件：
- 本班要清的 4 项：`dispatch/DRW-0056/T02/baseline-r36-target.txt`
- 必须保持不变的 8 项：`dispatch/DRW-0056/T02/baseline-r36-frozen.txt`

## 1. 这 4 项各自在说什么（已复现的判据原文）

### 1.1 `test_axes_and_registry_share_operation_view` —— 一次操作读了两次账本

判据：`AssertionError: 2 != 1 : 一次操作只许一份已验事件视图，实际 2`。
测试 patch 了 `Ledger.verified_events` 来数调用次数：`document_receipt_inputs` 一次调用里
只允许出现 1 次。现在有 2 次 —— 说明“已验视图”没有真正成为操作级单例，
某处（大概率是 `axes`/`stage_from_events` 的入参构造、或 `arch_candidates` 的独立入口）又新建了 `Ledger(root)`。

要求：**一次操作 = 一份已验事件视图**。把 `Ledger(root).verified_events()` 收进 `open_operation()` 产出的
操作对象（`Operation`/`SnapshotSession`）里，所有消费者（三轴计数、`stage_from_events`、机器事实、
注册事实）都读同一份 list。不许用“模块级缓存”糊过去（会跨操作串味），必须挂在操作对象上。

### 1.2 `test_operation_reads_with_provisional_history` —— 账本完整性读次翻倍

判据：`AssertionError: Lists differ: [1, 1, 1, 1] != [1, 1]`。
测试 patch `ratchet_inputs._registered_arch_snapshot` 记录每次读的 revision，断言
**两条 provisional 事件各读一次 ARCH 快照**（`integrity == [1, 1]`），且
`ARCH 作为评审材料只读一次`（`counts[arch] - len(integrity) == 1`），总量 `max(counts) <= 3`。

现在读到 4 次 = 每条 provisional 事件被重复计入两轮（可能是“先算一遍再看一遍”，
或同一 payload 的 `_registered_arch_snapshot` 没有按 `(revision, hash)` 记忆化）。
要求：同一操作内，同一个 `(arch_id, revision, arch_hash)` 的完整性读取**只发生一次**；
计数必须诚实（该读几次就几次），**不许**改 `ratchet_inputs` 的读路径去少读，
也不许把 ARCH 从计数器里摘掉。测试是账本边界的裁定：`seq 1664/1665` 这类
provisional 事件就是“每条事件一次完整性读”的合法来源。

### 1.3 `test_merged_prior_outcomes_are_cached` —— 非法 prior_chain 键被“先归并后校验”

判据：`AssertionError: True is not false : 非法 prior_chain 键 3 必须在验证前拒绝`。
`prior_chain` 里出现非法键（例：非 `(kind, id, rev)` 三元组、或 `3` 这种裸整数）时，
必须在**进入归并/缓存之前**拒绝，不能先归并出结果再报错、更不能默默丢弃。
要求：`merge_prior_chain` 入口先做键形状校验并返回结构化 finding（沿用现有错误码体系），
校验失败时不写入 `node_cache`（缓存不得被污染）；正常键路径与现在一致。

### 1.4 `test_verified_machine_facts_on_all_entries` —— ARCH 影响面被算空

判据：`AssertionError: [] == [] : {'level': '仅架构完成', 'impact': {'arch': [], 'milestones': ['M1'], 'drawings': [], 'implemented_code': False, ...}}`
测试要求：PRD 候选里改了 REQ-02（`core` 组件覆盖它），`machine_facts.impact.arch` 必须是 `["core"]`。
现在恒为 `[]` —— 说明 ARCH 影响面要么没读 ARCH 组件、要么按错误的 pin 去读。
注意测试后面还有一条：**磁盘正文被篡改（删掉组件的 `req_refs`）时必须阻断**，
且错误码要收敛为 `E_REVIEW_RECORD_STALE`（现在报的是 `E_RUBRIC_FACTS_UNREADABLE`）。
所以顺序是：先按注册事实（账本/注册表）取 ARCH 机器块算影响面；正文与注册内容哈希不符 →
`E_REVIEW_RECORD_STALE`（结论作废），不是“读不到事实”。

## 2. 硬规矩

1. 不动账本、图纸、ARCH、`reviews/`；不 append 事件；不跑 `codist.arch register`。不 commit。
2. 不碰 0058/T03 在途文件：`src/codist/cross_dispatch_prior.py`、`dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`。
3. **不许削弱判据**：不改测试断言、不把精确列表断言改成子集、不把 block 降 warning、不调整
   `max(counts) <= 3` 这类上界。若你认为某条断言本身写错了，停下写 `blocked-r36.md` 说明理由，
   由督导裁定 —— 不要自己改测试迁就实现。
4. 那 8 项冻结测试必须保持同样的失败名字与顺序；改实现时若顺带修好了其中某项，先停下报告（说明连带影响），别继续往下改。
5. 每项最多试 2 次；不绿就写 `blocked-r36.md`（卡在哪个函数哪条规则、试过什么、下一步），不要空转。
6. 不开宿主 Goal / Stop-Hook。做完写报告即结束。

## 3. 收口判据

| 判据 | 要求 |
|---|---|
| 4 项目标 | 全部 OK |
| `tests.test_doc_review_run` | 剩 8 失败、0 错误，名字与 `baseline-r36-frozen.txt` 逐行相同 |
| `tests.test_m6_review` | 66 项 OK |
| 5 组关联回归 | 93 项 OK |
| `git diff --check -- src/codist tests` | exit 0 |

## 4. 报告（`dispatch/DRW-0056/T02/report-r36.md`）

1. 结论一行：4 项是否全绿、8 项冻结点是否原样。
2. 逐项：`测试 → 根因 → 改法（文件:行）→ 证据`。
3. 记账式说明“视图/读次”是怎么变成单例的（这是本班唯一的结构改动）。
4. 明确：未改账本/图纸/ARCH/reviews、未 commit、未碰 0058/0059、未改任何测试断言。
