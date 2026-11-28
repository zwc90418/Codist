# PRD-0001 rev43 → rev44 差异材料（供独立只读评审）

- 正文：`prd/PRD-0001.md`，sha256 `670a0d48ef7284f1b5a095db202ad7da4b246e9f11ebee15aaba6b825278bfbd`，305107 字节
- 快照：`prd/PRD-0001.rev44.json`，sha256 `a58b3e6262629c670032337fd1eeee0bed6b4494462e0244b44011fd7c6ce00c`
- 新增 REQ：['REQ-182']
- 新增 AC：['AC-208']
- 语义被改的既有条目：无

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

## 版本记录首行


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
  "frozen_at": "2026-11-29T00:45:22+08:00",
  "prd": {
    "hash": "8d422767bc8d23f68a43e3a18b1a901d07df7921209721178cfbaf406d632ba7",
    "id": "PRD-0001",
    "revision": 44
  }
}
```

