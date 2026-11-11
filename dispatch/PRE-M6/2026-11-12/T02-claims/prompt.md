# 任务：`claims check --strict` 归零（M3 遗留的条款级欠账，REQ-76）

仓库 `F:\codist`，分支在 `bd9ebf8` 之后的提交上（我先提交了 M5C T03）。这是一轮**只修数据**的
任务：改的是 `reqdiscuss/codist/claims.json`，不改判据、不改 PRD、不新增需求。

## 现状（督导已实测，数字以你复跑为准）

```
py -m codist.claims check --strict
→ exit 1，171 条 finding：
   E_CLAIM_STALE   104  （摘要对不上/缺失：digest、full_digest、body_digest、section_digest）
   E_CLAIM_SHAPE    50  （kind 与切分器不一致、text 与正文不一致、anchor 不一致）
   E_REQ_NO_CLAIM   17  （REQ-106…123 里 17 条没有任何 prd 条款认领）
```

所有 finding 只落在 4 份旧讨论文档的锚点上：

- `codist/2026-11-07-coldstart-gaps`
- `codist/2026-11-08-audit-gaps`
- `codist/2026-11-08-ac-contract`
- `codist/2026-11-09-review-reqs`

督导已确认：**切分器的条款集合与 claims 完全一致**（`py -m codist.claims init` 报「新增 0 条，
保留 1303 条」），所以不需要新增/删除条款，只需要把判定与当前正文重新对齐，并补上 17 条
REQ 的认领。约 48 条条款的正文确实改过（例如 ac-contract#01 被重写成「我引错了判定路径」
这段复盘），这些必须重读正文再裁定，不能只刷摘要。

## 目标

1. `py -m codist.claims check --strict` → **exit 0**；
2. `py -m codist.claims check`（非 strict）仍 exit 0；
3. `py -m codist.claims init --project reqdiscuss/codist`（不加 `--write`）仍报「新增 0 条」；
4. 11 个 claims 相关测试与全量套件不新增失败：
   `py -m unittest tests.test_claims_strict tests.test_claims_check tests.test_claims_gate tests.test_claims_init_idempotent tests.test_claims_init_merge tests.test_claims_init_reset_gate tests.test_claims_store tests.test_claims_e2e tests.test_claims_backfill tests.test_anchor_claims tests.test_sources`
   以及 `py -m unittest discover -s tests -t .`（当前 2494 条、1 条既有失败
   `tests.test_review_record...test_real_root_with_real_record_has_zero_findings`，**那条不在本轮
   范围**，别去动它；本轮结束时仍应只有它 1 条失败）。

## 裁定规矩（这是本轮最容易做错的地方）

- **摘要可以机械刷**：当条款 `text` 与切分器给出的完全一致时，把 `digest` / `full_digest` /
  `body_digest` / `section_digest` / `kind` / `anchor` / `text` 与切分器对齐，`verdict` 与
  `target` 不动。
- **正文变了就必须重读**：`text` 不一致的条款，逐条读当前正文与它原来 `target` 的 PRD REQ：
  - 正文仍在陈述那条 REQ 的可判事实 → 保持 `prd` + 原 `target`，刷新摘要；
  - 正文已变成复盘/解释/历史叙述，不再承载需求 → 改 `out_of_scope` 并写 `reason`（一句话；
    它必须**不是**任何 REQ 的 `source_refs`，否则不许降级）；
  - 正文仍承载需求但 `target` 指错了 REQ → 改成正确的 REQ（必须在当前 PRD 的
    `requirements[].req_id` 里存在），并写理由。
- **不许新造 REQ、不许改 PRD、不许改 `prd/PRD-0001.md`、不许改 `ledger/`、不许改
  `requires`/`documents` 结构、不许放宽 `codist/claims_check.py`**。若某条 REQ 在当前正文里
  确实没有任何条款承载它，**不要硬指**：把它写进 `proposal.md`（REQ id + 它现在的
  `source_refs` + 为什么没有条款承载 + 建议怎么补 PRD），并在报告里说清还剩几条。
- **17 条 `E_REQ_NO_CLAIM`**：对每条 REQ，从 PRD 机器块读它的 `source_refs`，找到对应锚点里
  **真正陈述它**的那条 clause，判 `prd` + `target=<该 REQ>`。判定表里必须并列贴出
  「clause 正文」与「REQ statement」两段原文（各 ≤200 字），让人能一眼看出对应关系是否成立。

## 要交的东西

- 一个可复跑的刷新脚本：`dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py`
  （输入输出都用仓库相对路径；`--check` 模式只报差异不写盘）。脚本要能解释每一类改动，
  不要写成「逐个 claim_id 打补丁」。
- `dispatch/PRE-M6/2026-11-12/T02-claims/judgments.tsv`：列 `claim_id`、`old_verdict`、
  `old_target`、`new_verdict`、`new_target`、`reason`，**只列判定或 target 变了的行**；
  17 条 REQ 的认领行另加 clause 正文与 REQ statement 两列（可以另开一个
  `req-claims.md` 放对照原文）。
- `receipt.md`：结论先行；171 → 0 的逐码计数；改动前后 `claims.json` 的 verdict 统计
  （`prd` / `out_of_scope` / `to_prd` / `undecided` 各多少，变化要能逐条对上
  `judgments.tsv`）；全部证据命令 + 退出码；未能证明的事项。
- `report.md`：≤1 屏，`STATUS: done` 开头，写清楚 strict 是否归零、还剩几条 proposal、
  自评审轮次与最终 P0/P1/P2 计数。

## 自评审

codex 只读评审一轮（评审者**不许跑测试套件**）：

```bat
Get-Content <review-prompt> -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/PRE-M6/2026-11-12/T02-claims/codex-r1.md -
```

题目：① `judgments.tsv` 里每条改判是否读得出正文依据，有没有「为了让 strict 变绿」硬指
target；② 有没有把仍在承载需求的条款降成 `out_of_scope`；③ 刷新脚本是否可复跑、是否会
误伤 `verdict`/`target`；④ 17 条认领的正文与 REQ 是否真的一一对应。P0/P1/P2 修完复审
（`codex-r2.md`），P3 记下。

不要自己 `git commit`。
