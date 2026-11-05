# DRW-0014 干跑记录（rev1）

- 图纸：`dispatch/M4/A4/DRW-0014.candidate.md`（`codist/drawing@6`，DRW-0014 rev1，M4）。
- 本稿标识：`rev1`；`drawing_hash` 见候选文件 `confirmation.drawing_hash`（本文件按 `rev1`
  绑定，重建候选后无需改写；哈希前 8 位随候选变化，最终值记在 `dispatch/M4/A4/report.md`）。
- 干跑方式：两轮。
  1. **机器干跑**：`%TEMP%` 副本里把候选复制成 `drawings/DRW-0014.md`，补上
     `reviews/DRW-0014.rev1.placeholder.json`，跑 `drawing check --stage list` /
     `--stage full`；同时跑 12 张存量图的 `--stage list`（见
     `dispatch/M4/A4/logs/rehearse-*.txt`）。真实账本不动。
  2. **只读评审**：codex（`gpt-6-astra` / `high` / read-only）按“任务边界 → AC 认领 →
     声明诚实性 → expected 内容断言 → pin/模块/层子集 → T08 集成命令”逐条核，
     结论见 `dispatch/M4/A4/codex.md`。

## 1 机器干跑现状

`--stage list` 与 `--stage full` 在副本里都还剩 **1 条** finding：

```text
E_DECISION_MISSING /prd: REQ-78/79/80/81：PRD-0001 rev19 还没有任何已注册图钉它，
但没有独立评审记录 reviews/PRD-0001.rev19.review.json；缺记录不得注册
```

这条不是图纸缺陷，而是 M4 链上的一个**前置缺口**：rev19 是 M4.2 才注册的 PRD 版本，
此前没有任何已注册图钉它；`prd_revision.review_gate` 对“首图”要求一份
`reviews/PRD-0001.rev19.review.json`，而该记录的 `blind_extraction.at` 必须早于 rev19
的注册时刻（2026-11-05T23:50+08:00）——本轮无法在事后诚实地补出这份记录。
详见 `dispatch/M4/A4/blocked.md`。其余图纸级判据（pin/模块/层/入口/wiring/声明/追溯/
AC 执行/自证/属主/干跑）全部 0。

## 2 缺口

1. **PRD rev19 首图评审记录缺失**：`reviews/PRD-0001.rev19.review.json` 不存在，
   `prd_revision.review_gate` 按 REQ-78/79/80/81 拒绝首图注册。
2. **本图评审占位未落在真实 `reviews/`**：本轮只写到
   `dispatch/M4/A4/registration/reviews/DRW-0014.rev1.placeholder.json`，注册时需复制。
3. **`drawing_arch_pin.py` 不在 ARCH rev4 的 `modules[]`**：T05 是它的真实交付物，
   但图纸 `architecture.modules[]` 不能声明它（否则 `E_ARCH_MODULE_UNKNOWN`）。
4. **`confirmation.reason` 不被 `drawing@6` 接受**：`confirmation` 是键闭集
   `{by,at,drawing_hash,capability_ref}`，`reason` 是 `arch@3` 的字段。
5. **注册后 `review_debt` 覆盖会先红**：`REVIEW-DEBT.json` 还没有 DRW-0014 条目，
   `tests/test_review_debt.py` 的“12 张图”计数也还是 12。
6. **T08 复跑 AC-125 与 T07 重叠**：集成任务不新增独占 AC，矩阵命令复跑是覆盖性收口。

## 3 处置

| # | 处置 |
|---|---|
| 1 | **升级为阻塞**：写 `dispatch/M4/A4/blocked.md`，请督导在三条路径里选一条（补记录 / 扩生效点豁免 / operator 授权 rev20 前先评审）。本图不伪造 `blind_extraction.at`，也不改 `prd_revision` 判据 |
| 2 | 生成器 `dispatch/M4/A4/tools/make_placeholder.py` 已产出可复制的占位；督导注册时 `Copy-Item` 到 `reviews/`。图内把占位列为注册前置，不写成图纸产物 |
| 3 | T05 的交付物保留 `src/codist/drawing_arch_pin.py`，但 `architecture.modules[]` 不声明它；正文 §2 与报告 §4 明确这是 ARCH rev4 的缺口，交 M5 / ARCH rev5 处理 |
| 4 | `confirmation` 只写键闭集内的字段：`capability_ref` 带授权串，理由写在正文与报告；不改 `drawing_schema` 去接受 `reason` |
| 5 | 记进报告 §5 的“注册前置动作”：`REVIEW-DEBT.json` 新增 DRW-0014 rev1 一条、`tests/test_review_debt.py` 计数 12 → 13；由督导在注册时改（本图不改 A2 的测试） |
| 6 | 正文 §3 写明 T08 只复跑 AC-125、主证明在 T07；`must_not` 里禁止把复跑写成新增认领 |
