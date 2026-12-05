# PRD-0001 rev43 → rev45 差异材料（供独立只读评审）

- 正文：`prd/PRD-0001.md`，sha256 `b6a2a63b2730f3891b389e3a7a4d211cdf6ddd0636ee01f9847eda64e152bb7d`，305978 字节
- 快照：`prd/PRD-0001.rev45.json`，sha256 `49cc73526d68db8cbb0556f50ad825eeee90c5f8cb031dbd53695534f154b19f`
- 新增 REQ（相对 rev43）：['REQ-182']
- 新增 AC（相对 rev43）：['AC-208']
- 语义被改的既有条目（rev43 → rev45）：无
- 机器块里 rev44 与 rev45 之间变化的条目：[]（应只有 revision 相关的顶层字段，条目集合不变）

> 说明：rev44 首次注册时漏写了版本记录行，rev45 只补版本记录、机器块除 `revision`/`confirmation.at`/`confirmation.digest` 外与 rev44 逐字相同；
> 因此本次评审把 rev43 → rev45 的整体差异当作「本轮改动」来评，并把「补版本记录是否合规」当作一个独立检查点。

## 新增 REQ-182

```json
{
  "acceptance": [
    "AC-208"
  ],
  "origin": "user",
  "req_id": "REQ-182",
  "source_refs": [
    "codist/2026-11-29-review-execution-bridge#02"
  ],
  "statement": "评审执行位置：worker 只触发、宿主执行。worker 投递绑定请求（task / dispatch_id / run_id / 自审轮次 / 类型，缺省 code），由宿主在 worker 执行窗口内代跑既有 codist.review run；通道组、模型与 rubric 仍由 agents.json 决定（REQ-145），报告仍只读、与制品哈希绑定；worker 不得指定组、模型、rubric 或报告路径，不得 waive；缺项、run_id 不符、轮次超限或重复投递一律拒且不启动进程；单次执行有硬超时，会话退出时残留评审被杀。"
}
```

## 新增 AC-208

```json
{
  "ac_id": "AC-208",
  "criterion": "c1 绑定校验：请求缺少 task/dispatch_id/run_id/round/type、run_id 与当前执行不符、轮次超过 max_self_review_rounds 或同一轮重复投递 → 拒（E_FIELD_OUT_OF_RANGE），不启动评审进程、不产报告；c2 选组不旁路：宿主执行的是既有 codist.review run，通道组/模型/rubric 由 agents.json 决定，worker 指定组或报告路径被忽略并记为拒绝；c3 收尾：单次执行硬超时（默认 900 秒）以可区分回执收尾，会话退出后无残留评审进程；c4 新路径在 fake 通道下离线可跑，不访问网络。",
  "verify": {
    "cases": [
      {
        "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_bad_binding_rejected",
        "expect_exit": 0,
        "id": "c1"
      },
      {
        "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_group_choice_ignored",
        "expect_exit": 0,
        "id": "c2"
      },
      {
        "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_timeout_and_no_orphan",
        "expect_exit": 0,
        "id": "c3"
      },
      {
        "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_offline_fake_channel",
        "expect_exit": 0,
        "id": "c4"
      }
    ],
    "kind": "cases"
  }
}
```

## 版本记录的新增两行

- > 版本记录：**rev45**（2026-11-29）只补 rev44 漏写的版本记录行：机器块除 `revision` 外与 rev44 逐字相同，需求正文、验收条目、confirmation 的 `authorization` 不变（同一授权 `operator@2026-11-29:prd-shape-repair#PRD44`）。
- > 版本记录：**rev44**（2026-11-29）按操作员授权（`operator@2026-11-29:prd-shape-repair#PRD44`）只做形态修复：新增 REQ-182（评审执行位置：worker 只触发、宿主执行）与 AC-208（c1 绑定校验 / c2 选组不旁路 / c3 超时收尾 / c4 fake 通道离线可跑），既有 181 REQ / 207 AC 语义逐字不变；27 条存量 manual 与只读命令类验收**不改**，按 `docs/prd-contract-baseline.json` 重新冻结 pin（条目不变）；讨论锚点见 `reqdiscuss/codist/2026-11-29-review-execution-bridge.md`（#01 背景 / #02 决策 / #03 边界）。

## 新讨论文档的判定（coverage.json / claims.json）

```json
{}
```

```json
{}
```

## 契约基线（本轮重冻）

```json
{
  "frozen_at": "2026-11-29T00:54:55+08:00",
  "prd": {
    "hash": "e5c333f1c71a7132d8bf8202c9c2c4b9dfec78c199c3ef10ce29a772da098b1c",
    "id": "PRD-0001",
    "revision": 45
  }
}
```

