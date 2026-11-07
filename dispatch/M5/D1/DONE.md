# DONE — BLOCKED

DRW-0015 rev1 候选与干跑已落盘，候选**不写 `confirmation`**，机器语义通过
（`audit --no-strict` **pass / 0 findings**；`drawing_hash = 2b5041d9939467cc…`）；
严格 `--stage list` 仍被两个图外前置阻断，真实账本仍 **183**、未注册、无 seq。

未决项：

1. **待督导签名（drawing_hash 前 8 位 `2b5041d9`）**：候选不写 confirmation；督导在真实仓库签完后跑 full，`E_CONFIRMATION_MISSING` 是预期。
2. `reviews/PRD-0001.rev21.review.json` 缺失：PRD rev21 首图评审门 `E_DECISION_MISSING`；
   需督导补正式评审记录或裁定注册路径，不得倒填时间。
3. `src/codist/next.py` 未实现：AC-49 严格门 `E_AC_UNREACHABLE`；需督导决定真实实现与
   严格注册门的合法执行顺序，不得写 stub、关 strict、改 AC。
4. 派工单要求 T01 同时拥有 `next` + `next_model` 且纯函数在 `next_model`，与当前
   “单一模块属主”冲突；本图按 T01 `next` / T02 `next_model` 收窄并标 P1-1，codex r4
   结论 BLOCKED，需督导/操作员裁决。
5. codex 四轮：r1 0/7/2、r2 0/5/1、r3 0/2/1、r4 0/1/1（BLOCKED）；r4 唯一 P1 即第 4 项，
   r4 的 W-15 同步 P2 已在 r4 后修正但未再送审。

DONE（阻塞收口，未注册）
