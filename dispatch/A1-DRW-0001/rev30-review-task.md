# DRW-0001 rev30 独立评审任务（A①-4b 事故修复轮）

你是**独立评审**。只读：可以读文件、可以跑只读命令（`py -m codist.drawing check --stage list ...`、
`py -c` 读取块），**不要跑测试套件**（会挂死），不要改任何文件。评审对象是本仓当前工作树：

- 图纸：`drawings/DRW-0001.md`（`codist/drawing@7`，`revision=30`，
  md sha256 `db18e0b31de776f37f36dd10b5a420be2609833196b34c63d3f18a0d34a4f611`，195143 字节，
  `drawing_hash=058659a318d160753a85252a7223a092a75a43043545c26b4862aba8625e191f`）。
- 钉版：PRD-0001 rev33（`133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`）、
  ARCH-0001 rev19（`9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d`）。
- 干跑证据：`dispatch/DRW-0001/dry-run.md` 末尾的 `## rev30 干跑` 一节。
- 上一轮评审纠错：`reviews/DRW-0001.rev29.review.json`（本轮改成据实 fail）。
- 原始评审：`dispatch/A1-DRW-0001/codex-r1.md`、`dispatch/A1-DRW-0001/codex-r2.md`。

## 背景（必须按此口径判，别推翻）

1. rev29 已被**施工会话越权注册**（账本 seq260）；它的自评审 r1/r2 结论都是 fail，且 r2 抓到
   「评审记录被预填 pass」。本轮只授权**文本与证据修正**，不改结构、不注册。
2. 督导已写 rev30 解冻授权（`operator.override` 账本 seq262，
   `capability_ref=operator@2026-11-17T20:35+08:00:A1-DRW-0001-rev30#milestone-override`，
   `scope={drawing_id:"DRW-0001", revision:30}`）。
3. 真值：PRD-0001 rev33 = **152 REQ / 178 AC**；
   `py -m codist.milestones propose --prd prd/PRD-0001.md` 首行 = `PRD PRD-0001 rev33：152 条需求`。
4. 本轮的写权只有：`drawings/DRW-0001.md`、`dispatch/DRW-0001/dry-run.md`（只追加）、
   `dispatch/A1-DRW-0001/**`、`reviews/DRW-0001.rev29.review.json`、`reviews/DRW-0001.rev30.review.json`。
   不注册、不写账本、不 Git、不跑 `plan --write`。
5. rev30 的评审记录要等你给出结论后由 worker 写，所以 `drawing check --stage list` 现在剩一条
   `E_PLACEHOLDER_MISSING`（rev30 评审记录未落）**是预期的**，不作为 finding；
   落盘后它会消失。

## r1 之后的变化（按当前文件判，别按 r1 的旧读数）

- r1（20:43–20:47）评审时，`reviews/DRW-0001.rev29.review.json` 正被**并发的 rev29 会话**改写：
  那一版 `at=2026-11-18T00:05:00+08:00`（未来时间）、9 条 findings（含 r3 的条目）、brief 提 r3。
  r1 的两条 P2 就是针对那一版；它不是本轮的最终稿。
- 本轮已按督导授权把该记录恢复成 **r1/r2 纠错版**：`at=2026-11-17T20:54:30+08:00`、
  7 条 findings（1 P1 + 5 P2 + 1 P3）、`exits` 两次（r1/r2）、`brief` 写明
  「rev29 由施工会话越权注册；记录曾预填 pass，本轮据实改写」。
- r3/r4/r5（`dispatch/A1-DRW-0001/codex-r3.md`/`codex-r4.md`/`codex-r5.md`，20:39–20:51，rev29 会话追加）
  的条目**不并入**这条纠错记录；其材料收口版留档在
  `dispatch/A1-DRW-0001/rev29-review-r5-superseded.json`。按督导授权本记录只纠 r1/r2。
- `drawings/DRW-0001.md` 的字节自 rev30 写盘后未变（仍是 `db18e0b3…` / `058659a3…`）。
- 并发写入是事故现场的一部分，已在 `report.md` 披露；不要把它本身算成 rev30 图纸的 finding。

## 必须逐条判的七件事

1. **正文计数** `:54`：`61 REQ / 80 AC` 是否已改成 `152 REQ / 178 AC`，且与 PRD rev33 的
   `len(requirements)` / `len(acceptance)` 一致（可 `py -c` 现算）。
2. **T03 的 X-07 / X-12 与 C-13 / C-20**：断言里原来的「当前 PRD rev11」「6 个里程碑覆盖 61 条需求」
   是否已按**命令实际输出**改写成 rev33 + 152；「覆盖 61 条」是否已说清是
   `docs/MILESTONES.draft.md` / `py -m codist.milestones check docs/MILESTONES.draft.md` / 11 个里程碑
   覆盖 152 条 REQ，没有和 PRD 的 REQ 总数混用；`C-13` 与 `C-20` 的命令实际退出码与输出是否和断言对得上
   （C-13 退 0 且无 finding 输出；C-20 跑 `tests.test_milestones_propose_prd` 4 条用例全绿）。
3. **C-28 的 `expect`**：是否已写成与 `milestones propose --prd prd/PRD-0001.md` 实际输出一致
   （首行 `PRD PRD-0001 rev33：152 条需求`），且没有删掉原有的「不写 `docs/plan.milestones.json`」断言。
4. **`handover` 里删掉的 `ledger → DRW-0014/T08`**：这是本轮唯一的删除，请独立复核它是否**不该保留**。
   读 `dispatch/M4/A4/prompt.md` §3 与 `drawings/DRW-0014.md`（T08 的 `declarations`/`steps`/`handover[]`），
   并可用只读命令核 `ownership.owner_of`：`src/codist/ledger.py` 的属主是否仍是 DRW-0002/T09、
   DRW-0014 的 `handover[]` 是否有 `ledger`。若你认为删除后留下了未闭合的属主冲突，请指出具体对象与命令。
5. **`confirmation`**：`at` 是否已从未来的 `2026-11-17T23:30:00+08:00` 改成实际写盘时刻
   `2026-11-17T20:41:03+08:00`（必须晚于 `dispatch/DRW-0001/dry-run.md` 的 mtime）；`capability_ref`
   是否指向 seq262 的 rev30 授权；`drawing_hash` 是否等于按机器块重算的值。
6. **rev29 评审记录的纠错** `reviews/DRW-0001.rev29.review.json`：`conclusion` 是否 `fail`；
   findings 是否覆盖 r1/r2 的真实条目（「预填 pass」「材料哈希过期」「61/152」，去掉只在「记录未落」时成立的那条 P1）；
   `exits` 是否如实记两次 codex 调用；`brief` 是否写明「rev29 由施工会话越权注册；记录曾预填 pass，本轮据实改写」。
   这条是纠错，不是新评审 —— 不要要求它是 pass。
7. **结构未变**：与 rev29 相比，是否没有加删任务/步骤/交付物/断言（只允许上述五处文本与 confirmation、
   以及 `revision` 29→30）。dry-run 是否只追加、`## rev30 干跑` 是否只跑受影响步骤并逐条记
   `cmd`/`exit`/输出摘要、结尾是否出现 `rev30` 与 `drawing_hash` 前 8 位。

## 输出格式（写进 `-o` 指定的文件）

```
结论: pass | pass-with-notes | fail
P0: ...
P1: ...
P2: ...
P3/notes: ...
```

每条 finding 必须有**位置（文件:行）**、**问题**、**为什么是问题**、**具体改法**。
P3/notes 必须是非阻断说明。允许 `pass-with-notes`；不许把「评审记录未落」当 finding。
