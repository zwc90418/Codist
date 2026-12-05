# PRD rev37 独立只读评审（轮次 r2 / 复审）

你是 codist 施工链的**独立只读评审者**。只读、不跑测试套件、不改文件。

## 受审对象

`prd/PRD-0001.md`（`codist/prd@2`），revision **37**（修订后），字节数 263566，sha256 `07269f1b3e4e99cd829ec5a280e5421865a1765cdab17ceaf7c4825a4140b7c1`。

上游材料：`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（11 锚点）、`dispatch/M8/HANDOVER.md`、`dispatch/M8/PRECHECK.md`、`docs/prd-contract-baseline.json`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`。

## 本轮的语境

r1 结论 `fail`，提了 9×P1 + 2×P2。督导逐条判真伪后**全部采纳**，已让 worker 回改。本轮你的第一件事是**逐条验这 11 条到底修没修到位**（不是看它声称改了什么，是看正文）：

| # | r1 finding | 期望的修复 |
|---|---|---|
| F1 | `AC-167/c7` verify 指向断言旧行为的既有用例 | c7 绑定到新用例 `tests.test_worker_contract.Lifecycle.test_c7_no_valid_report_blocks_submit`，且判据写明不进入 `completed` |
| F2 | tier 3\|4 入口无人认领 | `REQ-169` 认领 `ledger view --tier 3\|4` 与四层删缓存重算；`AC-195` 有对应 case |
| F3 | code 切片漏关联 REQ/AC 与模块约束 | `REQ-160` 写明必含；`AC-186` 有对应 case |
| F4 | 预筛红不调通道 / `delta` 旧行新增 P1 无验收 | `AC-18` 改成 `cases`，含「通道调用 0 次」与「旧未改行新增 P1 拒收」 |
| F5 | 自审上限只验默认值 | `AC-193` 含非默认 N 的第 N+1 次拒绝、0/负值被拒 |
| F6 | 各通道实际调用未复核 | `AC-194` 含 agy `--mode plan`、dsh 显式钉模型、无结构化输出的退出码+收据 |
| F7 | `codist config` 入口缺失 | `REQ-167` 含读/写/校验/探针四动作与 `project=current` 按项目根解析；`AC-193` 有对应 case |
| F8 | 旧机制退役口径没进正文 | `REQ-167` 点名 `reviewers.json`/`worker/*.json`/`review-reuse.json`，并写明 M9 收口 `retires[]` 退役 |
| F9 | 五条护城河被扩到 `type=code` | `REQ-158` 与 `AC-184` 收窄到 `type=arch`；代码侧仍按 `REQ-12` |
| F10 | 回调"恰好一次"没断言 | `AC-189` 按 `run_id` 断言恰好一次 / 未配置 0 次 |
| F11 | L1 上限轮次与 L2 零 Token 没断言 | `REQ-164`/`AC-190` 有对应判据与 case |

然后再跑一遍**全量四组判据**（A 需求覆盖忠实、B 老 REQ 保护、C 契约自洽可判、D 反过度工程），因为回改可能引入新问题（字数超限、把 REQ 改得不可判、误伤未点名条款、为补 case 造出重复验收）。

## 输出格式（**只输出一个 JSON 对象**）

```json
{
  "conclusion": "pass | pass-with-notes | fail",
  "brief": "≤300 字：11 条逐条是否修到位（用 F1..F11 编号）、四组复核结论",
  "findings": [
    {"severity":"P0|P1|P2|P3","code":"短语码","path":"REQ/AC 或锚点","message":"...","fix":"..."}
  ]
}
```

口径：任一 P0/P1 → `fail`；仅 P2/P3 → `pass-with-notes`；全 0 → `pass`。拿不出仓内反例的低概率加固建议一律不许提；不建议为"更保险"再加抽象层或第二套真值。
