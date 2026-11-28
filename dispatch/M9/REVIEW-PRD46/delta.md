# PRD-0001 rev43 → rev46 差异材料（r2 复审）

- 正文：`prd/PRD-0001.md`，sha256 `b9e47bb8bda07d8ff1f0d89abb077f0e4041d1048bdf06d044d933a04ebfe6ca`，307343 字节
- 快照：`prd/PRD-0001.rev46.json`，sha256 `da9d90d5056cd272d766b67f958127577901d9cc49b0205b1aa253fd66c35c3b`
- 新增 REQ（相对 rev43）：['REQ-182']；新增 AC：['AC-208']
- 既有条目被改（rev43 → rev46）：无
- rev45 → rev46 变化的条目：['REQ-182', 'AC-208']（应只有 REQ-182 与 AC-208）

## r1 的四条 P1 与本次修订（逐条）

1. **P1-1 交接契约未写全** → `REQ-182` 现在写明：请求落 `dispatch/<TASK>/review-request-<N>.json`（字段 task/dispatch_id/run_id/round/type，type 缺省 code），回执落 `review-result-<N>.json`，执行体是既有 `codist.review run`，报告仍落 `reviews/<dispatch>.json`（第 N 轮 `-rN`）。
2. **P1-2 c1 与 type 缺省冲突、c2 语义不明** → `AC-208/c1` 的必拒项只剩缺 task/dispatch_id/run_id/round（`type` 可省略，省略即 code，缺省发生在宿主读取时）；`c2` 写明：worker 携带的组/模型/rubric/报告路径字段被忽略、在回执里记 `ignored_fields`，**不拒绝整次请求**，也不采用其值。
3. **P1-3 判定缺绑定字段** → 删掉手写骨架，按 `codist.claims init --write` 重建（20 条，带 kind/basis/full_digest/section_digest），再逐条判定；`codist.claims check` 现在零 finding。
4. **P1-4 拒绝的跳过态未落记录** → 新增 `#04 拒绝的选项：新增「忽略 codist 规则的跳过态」`（`out_of_scope`，写明全局放宽门禁 / 自证利益冲突 / 必须自带 REQ+用例+图纸三条理由，并写明替代路径）。

## 新增/改动的机器块

### REQ-182

```json
{
  "req": {
    "acceptance": [
      "AC-208"
    ],
    "origin": "user",
    "req_id": "REQ-182",
    "source_refs": [
      "codist/2026-11-29-review-execution-bridge#02"
    ],
    "statement": "评审执行位置：worker 触发、宿主执行。worker 写 dispatch/<TASK>/review-request-<N>.json（task/dispatch_id/run_id/round/type，缺省 code），宿主在执行窗口代跑既有 codist.review run，回执写 review-result-<N>.json；通道/模型/rubric 仍由 agents.json 决定，报告只读、绑制品哈希；worker 不得指定组/模型/rubric/报告路径，不得 waive；缺项、run_id 不符、超轮次或重复投递一律拒且不起进程；单次执行有硬超时，退出时杀残留评审。"
  }
}
```

### AC-208

```json
{
  "ac": {
    "ac_id": "AC-208",
    "criterion": "c1 绑定校验：请求缺少 task/dispatch_id/run_id/round，或 run_id 与当前执行不符、轮次超过 max_self_review_rounds、同一轮重复投递 → 拒（E_FIELD_OUT_OF_RANGE），不启动评审进程、不产报告；type 可省略（省略即按 code 处理，缺省发生在宿主读取时，因此不算缺项）。c2 选组不旁路：宿主执行的是既有 codist.review run，通道组/模型/rubric 由 agents.json 决定；worker 若携带组/模型/rubric/报告路径字段，宿主忽略该字段、照常按配置启动评审并在回执里记 ignored_fields（不因这些字段拒绝整次请求，也不采用它们的值）。c3 收尾：单次执行硬超时（默认 900 秒）以可区分回执收尾，会话退出后无残留评审进程。c4 新路径在 fake 通道下离线可跑，不访问网络。四个用例由 DRW-0045/T01 交付，交付前 tests/test_review_bridge.py 尚不存在，本条的用例目标只作待交付登记（注册门对不可达目标只报警告）。",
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
}
```

## 版本记录（rev44/rev45/rev46 三行）

- > 版本记录：**rev46**（2026-11-29）按独立只读评审 r1（`dispatch/M9/REVIEW-PRD45/astra-r1-rev45.md`，`gpt-6.2-astra`，fail：4 条 P1 + 3 条 P2）改：① P1-1 `REQ-182` 补请求/回执路径与 `type` 缺省口径；② P1-2 `AC-208/c1` 把「缺 type」移出必拒项、`c2` 写明「忽略字段并记 `ignored_fields`、不拒整次请求」；③ P1-3 讨论文档 12 条判定缺绑定字段 → 按 `codist.claims init` 重建骨架后重判（20 条）；④ P1-4 新增 `#04` 锚点，把操作员拒绝的「忽略规则的跳过态」记为 `out_of_scope` 并写明三条理由；⑤ P2 修版本记录的两处不实表述（「逐字相同」漏了 `confirmation`、「27 条」应为 53 条）；⑥ P2-8 `AC-208` 写明四个用例由 DRW-0045/T01 交付、交付前只作待交付登记。既有 181 REQ / 207 AC 仍逐字不变。
- > 版本记录：**rev45**（2026-11-29）只补 rev44 漏写的版本记录行：机器块除 `revision` / `confirmation.at` / `confirmation.digest` 外与 rev44 逐字相同，需求正文、验收条目、confirmation 的 `authorization` 不变（同一授权 `operator@2026-11-29:prd-shape-repair#PRD44`）。
- > 版本记录：**rev44**（2026-11-29）按操作员授权（`operator@2026-11-29:prd-shape-repair#PRD44`）只做形态修复：新增 REQ-182（评审执行位置：worker 只触发、宿主执行）与 AC-208（c1 绑定校验 / c2 选组不旁路 / c3 超时收尾 / c4 fake 通道离线可跑），既有 181 REQ / 207 AC 语义逐字不变；存量验收债 53 条（28 `manual_fields` / 13 `readonly_command` / 12 `two_criteria`）**不改**，按 `docs/prd-contract-baseline.json` 重新冻结 pin（条目不变）；讨论锚点见 `reqdiscuss/codist/2026-11-29-review-execution-bridge.md`（#01 背景 / #02 决策 / #03 边界）。

## 讨论文档的锚点判定

```json
{
  "codist/2026-11-29-review-execution-bridge#01": {
    "reason": "背景叙述：记录实测证据与调查结论，不是可执行需求",
    "title": "01 背景与实测",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#02": {
    "group": "G182",
    "target": "REQ-182",
    "title": "02 决策：执行位置移到宿主",
    "verdict": "prd"
  },
  "codist/2026-11-29-review-execution-bridge#03": {
    "reason": "边界叙述：明确不做的事与 M10 顺延，不构成新需求",
    "title": "03 边界与顺延",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#04": {
    "reason": "取舍记录：操作员拒绝为 manual 验收新增「忽略 codist 规则的跳过态」，理由（全局放宽门禁、自证利益冲突、需自带 REQ/用例/图纸）已冻结，不再重议；不构成新需求",
    "title": "04 拒绝的选项：新增「忽略 codist 规则的跳过态」",
    "verdict": "out_of_scope"
  }
}
```

## 讨论文档的条款判定（20 条，带绑定字段）

```json
{
  "codist/2026-11-29-review-execution-bridge#01#c01": {
    "anchor": "codist/2026-11-29-review-execution-bridge#01",
    "digest": "cb88ef44c656e633",
    "reason": "背景叙述：记录实测证据与调查结论，不是可执行需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#01#c02": {
    "anchor": "codist/2026-11-29-review-execution-bridge#01",
    "digest": "7067f749e21687c5",
    "reason": "背景叙述：记录实测证据与调查结论，不是可执行需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#01#c03": {
    "anchor": "codist/2026-11-29-review-execution-bridge#01",
    "digest": "1d50e24c946057e1",
    "reason": "背景叙述：记录实测证据与调查结论，不是可执行需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#01#c04": {
    "anchor": "codist/2026-11-29-review-execution-bridge#01",
    "digest": "0542f0862b5de10a",
    "reason": "背景叙述：记录实测证据与调查结论，不是可执行需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#02#c01": {
    "anchor": "codist/2026-11-29-review-execution-bridge#02",
    "digest": "956cd000a56919b9",
    "reason": "决策条款：评审执行位置移到宿主，落成 REQ-182",
    "target": "REQ-182",
    "verdict": "prd"
  },
  "codist/2026-11-29-review-execution-bridge#02#c02": {
    "anchor": "codist/2026-11-29-review-execution-bridge#02",
    "digest": "f8cb9cde2bcc1f6b",
    "reason": "决策条款：评审执行位置移到宿主，落成 REQ-182",
    "target": "REQ-182",
    "verdict": "prd"
  },
  "codist/2026-11-29-review-execution-bridge#02#c03": {
    "anchor": "codist/2026-11-29-review-execution-bridge#02",
    "digest": "4d5edb0ecbac2b4e",
    "reason": "决策条款：评审执行位置移到宿主，落成 REQ-182",
    "target": "REQ-182",
    "verdict": "prd"
  },
  "codist/2026-11-29-review-execution-bridge#02#c04": {
    "anchor": "codist/2026-11-29-review-execution-bridge#02",
    "digest": "b419190def64dbe0",
    "reason": "决策条款：评审执行位置移到宿主，落成 REQ-182",
    "target": "REQ-182",
    "verdict": "prd"
  },
  "codist/2026-11-29-review-execution-bridge#02#c05": {
    "anchor": "codist/2026-11-29-review-execution-bridge#02",
    "digest": "22ff7be0981ee757",
    "reason": "决策条款：评审执行位置移到宿主，落成 REQ-182",
    "target": "REQ-182",
    "verdict": "prd"
  },
  "codist/2026-11-29-review-execution-bridge#03#c01": {
    "anchor": "codist/2026-11-29-review-execution-bridge#03",
    "digest": "fe9712881a3891a2",
    "reason": "边界叙述：明确不做的事与 M10 顺延，不构成新需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#03#c02": {
    "anchor": "codist/2026-11-29-review-execution-bridge#03",
    "digest": "c5938379a79f2310",
    "reason": "边界叙述：明确不做的事与 M10 顺延，不构成新需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#03#c03": {
    "anchor": "codist/2026-11-29-review-execution-bridge#03",
    "digest": "3cc69820cf5cadac",
    "reason": "边界叙述：明确不做的事与 M10 顺延，不构成新需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#04#c01": {
    "anchor": "codist/2026-11-29-review-execution-bridge#04",
    "digest": "e3a237046864c17e",
    "reason": "取舍记录：操作员拒绝「忽略规则的跳过态」，理由已冻结，不构成新需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#04#c02": {
    "anchor": "codist/2026-11-29-review-execution-bridge#04",
    "digest": "f81653b6f1e61dc1",
    "reason": "取舍记录：操作员拒绝「忽略规则的跳过态」，理由已冻结，不构成新需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#04#c03": {
    "anchor": "codist/2026-11-29-review-execution-bridge#04",
    "digest": "c5bb57e5131ef295",
    "reason": "取舍记录：操作员拒绝「忽略规则的跳过态」，理由已冻结，不构成新需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#04#c04": {
    "anchor": "codist/2026-11-29-review-execution-bridge#04",
    "digest": "f626ae391528731c",
    "reason": "取舍记录：操作员拒绝「忽略规则的跳过态」，理由已冻结，不构成新需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#04#c05": {
    "anchor": "codist/2026-11-29-review-execution-bridge#04",
    "digest": "3d7c0e0639d589a1",
    "reason": "取舍记录：操作员拒绝「忽略规则的跳过态」，理由已冻结，不构成新需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#04#c06": {
    "anchor": "codist/2026-11-29-review-execution-bridge#04",
    "digest": "6b3492e1695117d3",
    "reason": "取舍记录：操作员拒绝「忽略规则的跳过态」，理由已冻结，不构成新需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#04#c07": {
    "anchor": "codist/2026-11-29-review-execution-bridge#04",
    "digest": "c6a26b73e4668ac1",
    "reason": "取舍记录：操作员拒绝「忽略规则的跳过态」，理由已冻结，不构成新需求",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#04#c08": {
    "anchor": "codist/2026-11-29-review-execution-bridge#04",
    "digest": "d4f4985bc977515e",
    "reason": "取舍记录：操作员拒绝「忽略规则的跳过态」，理由已冻结，不构成新需求",
    "verdict": "out_of_scope"
  }
}
```

## 契约基线（pin 已移到 rev46）

```json
{
  "frozen_at": "2026-11-29T00:59:34+08:00",
  "prd": {
    "hash": "99f3b41156e3904d496f90f7698420e63baff7dbf6eff6f9a30b87b832c61e35",
    "id": "PRD-0001",
    "revision": 46
  }
}
基线条目数：53，按 kind：{None: 53}
```

