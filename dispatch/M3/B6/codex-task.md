# B6 codex 只读复核：M3 收口的证据自洽性

你是独立评审者。仓库 `F:\codist`。只读：**不要运行会改工作树的命令**（不要跑 `closure check/confirm`、
不要跑 amend/close/reopen、不要跑完整套件），不要改文件、不写账本、不写 Git。
用 `git show`/读文件/`py -m codist.ledger verify --full`/`py -m codist.drawing audit <id> --root .`
这类只读命令即可。

## 背景

- M3 的三张图：`drawings/DRW-0011.md`（施工主链）、`DRW-0012.md`（变更与依赖）、`DRW-0013.md`
  （治理/评估/评审），均 `@6`、PRD-0001 rev17、ARCH-0001 rev3。
- 账本：`ledger/current.jsonl` 共 165 条；M3 有两条 `milestone.closed`：
  - seq164（第一次收口，digest `3df2dc6a…`）
  - seq165（修掉证据非确定性后重收口，digest `eb628d84…`）
  这是 append-only 重收口；`check` 只认最新一条。
- `docs/closure/M3.json` 是投影；`dispatch/M3/manual.jsonl` 是 9 条 M3 人工 AC 记录。
- 收据：`dispatch/DRW-0011/T05/receipt.md`、`dispatch/DRW-0012/T06/receipt.md`、
  `dispatch/DRW-0013/T07/receipt.md` + 各自 codex 收据；三张图各自的 codex 复审记录在
  `dispatch/M3/B1a|B1b|B1c|B1c-fix|B3|B4|B5b/`。

## 判据（逐条给结论）

1. **账本与投影一致**：seq164/165 的 payload（milestone_id、evidence_digest、counts）与
   `docs/closure/M3.json` 是否一致；`ledger verify --full` 是否 0；两条 M3 收口事件是否可解释
   （第一条的 digest 与当前证据不一致的原因是否是 note 输出随机 id，修复后 seq165 与当前一致）。
2. **M3 scope 覆盖**：`docs/plan.milestones.json` 里 M3 的 17 条 REQ 是否都被三张图的 `scope.req_refs`
   覆盖；每张图的 AC 是否都有自己的验收证据（command 型有测试/入口，manual 型有 manual.jsonl）。
3. **证据不自证**：三份 receipt 的命令是否真的对应图纸 `steps[].run`；退出码是否与 `done_when` 一致；
   有没有“用测试证明测试”“用候选文件证明已注册图”的循环；`reviews/PRD-0001.rev17.review.json`
   的 90 条 verdict/86 条原子性候选/能力清单是否来自真实 PRD 与已注册图（不是记录自身）。
4. **B3/B4 实现与图纸一致**：`dispatch.py`/`note.py`/`drawing amend`/skip-resume 的入口、事件字段、
   幂等与四档是否与图纸 T03/T04/T05、T01–T06 的 expected 一致；有无放宽检查或跳过证据。
5. **M3 收口后状态**：M1/M2 仍 `ok:true`（可读 `docs/closure/M1.json`/`M2.json` 与账本，不要重跑）；
   `prd_revision scan` 是否 0；`arch check arch/ARCH-0001.md` 是否 0；三张图 audit 是否 0。
6. **文档与已知缺口**：`docs/TODO.md`、`docs/HANDOFF_TWO_MACHINES.md`、`dispatch/M3/ROADMAP-2026-11-04.md`
   是否把 M3 收口、review 机器化留 M4、M1/M2 event_digest 漂移等写成已知事实，而不是“已完成”。

## 输出

第一行 `P0=n / P1=n / P2=n`；逐条 `[P0/P1/P2] 文件:行 问题 → 建议`；
最后写“未发现未处置 P0/P1”或列出阻断。不要泛泛评论，不要重复背景。
