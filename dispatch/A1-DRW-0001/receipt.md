# DRW-0001 rev30 回执（A①-4b 事故修复轮）

**STATUS: done**。本轮回执与 `report.md` 一一对应；证据原始输出在 `dispatch/A1-DRW-0001/run/rev30/`。
**没注册 / 没 Git / 没碰账本 / 没跑 `plan --write`。**

## 1. 五处修正逐条 before/after

| # | 位置 | before | after |
|---|---|---|---|
| 1 | `drawings/DRW-0001.md:54` | `rev33（133accf1…）：61 REQ / 80 AC` | `rev33（133accf1…）：152 REQ / 178 AC` |
| 2a | `:3457` X-07 | `C-13 退出 0：里程碑提案与当前 PRD rev11 一致，6 个里程碑覆盖 61 条需求；…` | `C-13（py -m codist.milestones check docs/MILESTONES.draft.md）退出 0 且无 finding 输出：…docs/MILESTONES.draft.md 的 11 个里程碑覆盖 PRD rev33 的 152 条 REQ（正文里 rev20 的「六个里程碑 / 61 条」是标明保留的历史快照，不是现行计数）；…` |
| 2b | `:3487` X-12 | `输出同时含 rev11 与 61 条需求（两次包含断言）；…` | ``输出同时含 `rev33` 与 `152 条需求`（两次包含断言；值由 tests/test_milestones_propose_prd.py 的 current_prd() 现算，不是写死）；…`` |
| 2c | `:3656` C-13 expect | `milestones check 退出 0：提案与当前 PRD rev33 一致（EP-09）` | `milestones check 退出 0 且无 finding 输出：docs/MILESTONES.draft.md 钉 PRD rev33（133accf1）一致，该文件 11 个里程碑覆盖 PRD rev33 的 152 条 REQ（EP-09）` |
| 2d | `:3716` C-20 expect | `…输出含 rev33 与 61 条需求…` | `…输出含 rev33 与 152 条需求…` |
| 3 | `:3812` C-28 expect | `milestones propose 退出 0 且 docs/plan.milestones.json 的 sha256 不变，AC-29` | ``milestones propose 退出 0：首行 `PRD PRD-0001 rev33：152 条需求`，且 docs/plan.milestones.json 的 sha256 不变，AC-29`` |
| 4 | `:4009-4014` `handover` | `ledger → DRW-0014/T08`（`capability_ref=dispatch/M4/A4/prompt.md#3`） | 删除。依据：M4/A4 派工 §3 只要求 T08 集成复跑；DRW-0014 的 `handover[]` 17 条无 ledger；`owner_of` 仍是 DRW-0002/T09 |
| 5 | `:4010-4015` `confirmation` | `at=2026-11-17T23:30:00+08:00`、`capability_ref=…A1-continue-DRW-0001#milestone-override`、`drawing_hash=82aad9cf…` | `at=2026-11-17T20:41:03+08:00`、`capability_ref=operator@2026-11-17T20:35+08:00:A1-DRW-0001-rev30#milestone-override`（seq262）、`drawing_hash=058659a3…` |

附：`revision` 29 → 30。没有加删任务/步骤/交付物/断言。

## 2. rev29 评审记录改写

| 项 | 值 |
|---|---|
| 文件 | `reviews/DRW-0001.rev29.review.json`（7295 字节，SHA256 `1675694adbe93d210f626e926fe49499c7712c1911fea586dd63061f82144656`） |
| conclusion | `fail` |
| findings | 7 条：1 P1（预填 pass）+ 5 P2（full-copy 收据不可复核、干跑 expect 与实际不符、注册前提被推翻、材料哈希过期、61/152）+ 1 P3（新增 ledger 移交无说明）；去掉只在「记录未落」时成立的 r1 P1 |
| exits | 2 条（r1、r2 的 codex 调用，均 exit 0） |
| at | `2026-11-17T20:54:30+08:00`（非未来） |
| brief | 含「rev29 由施工会话越权注册（账本 seq260）；记录曾预填 pass（r2 抓到），本轮据实改写为 fail，是纠错不是新评审」 |

## 3. rev30 制品

| 项 | 值 |
|---|---|
| `drawing_hash` | `058659a318d160753a85252a7223a092a75a43043545c26b4862aba8625e191f` |
| md SHA256 | `db18e0b31de776f37f36dd10b5a420be2609833196b34c63d3f18a0d34a4f611` |
| 字节数 | `195143` |
| 评审记录 | `reviews/DRW-0001.rev30.review.json`，`pass-with-notes`，0 findings，2 exits，materials 含 `dispatch/DRW-0001/dry-run.md` 终值 `6b054b10…` |

重算命令：

```text
py -c "from codist.drawing import read_document; from codist.drawing_schema import drawing_hash; b,_=read_document('drawings/DRW-0001.md'); print(drawing_hash(b))"
→ 058659a318d160753a85252a7223a092a75a43043545c26b4862aba8625e191f
```

## 4. 干跑（受影响步骤）

| 步骤 | cmd | exit | 输出（原文摘要） |
|---|---|---:|---|
| T03 C-13 | `py -m codist.milestones check docs/MILESTONES.draft.md` | 0 | （空） |
| T03 C-20 | `py -m unittest tests.test_milestones_propose_prd` | 0 | `....` / `Ran 4 tests in 0.011s` / `OK` |
| T03 C-28 | `py -m codist.milestones propose --prd prd/PRD-0001.md` | 0 | `PRD PRD-0001 rev33：152 条需求` |
| T04 C-04 / T03 C-05 | `py -m codist.plan --check` | 2 | `E_PROGRESS_STALE: docs\PROGRESS.md 与派生结果不一致（逐字节比对）；跑 --write 重新生成`（rev30 未注册的预期后果；改前同一命令退 0） |
| T04 C-02 / T03 C-04 | `py -m codist.plan --write` | 未跑 | 授权禁止；等价判据是上一条 `--check` |

原始输出：`dispatch/A1-DRW-0001/run/rev30/01-C-13.out`、`02-C-20.out`、`03-C-28.out`、`04-plan-check.out`。

## 5. 评审

| 轮 | 命令 | exit | 结论 |
|---|---|---:|---|
| r1 | `codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\codist -o dispatch/A1-DRW-0001/rev30-codex-r1.md -`（stdin=`rev30-review-task.md`） | 0 | fail：2 P2，均指向评审期间被并发会话改写的 rev29 记录 |
| r2 | 同命令，`-o dispatch/A1-DRW-0001/rev30-codex-r2.md` | 0 | **pass-with-notes**：P0/P1/P2=0，P3 notes 非阻断 |

## 6. 自检

```text
py -m codist.drawing check --stage list drawings/DRW-0001.md
→ exit 0；只剩 2 条 W_ORDER_DECLARED_ONLY（/tasks/3、/tasks/5）

py -m codist.review check --type drawing --root .
→ review check: type=drawing root=. records=ok （exit 0）
```

`%TEMP%` 全仓副本（含 `.git`）的注册门：

```text
cd <temp copy>; set PYTHONPATH=<temp>\src; py -m codist.drawing check --stage full drawings/DRW-0001.md
→ exit 0（只剩 2 条 W_ORDER_DECLARED_ONLY）
```

命令 + 退出码 + 尾部见 `dispatch/A1-DRW-0001/run/rev30-full-copy.out`。副本已删除。

## 7. 没做什么（明确）

- **没注册**：`ledger/current.jsonl` 末条仍为 seq262 `operator.override`；`drawings/REGISTRY.json`
  的 DRW-0001 最新仍是 rev29；无 `drawings/DRW-0001.rev30.json`。
- **没 Git**：未执行任何 git 命令。
- **没碰账本**：只读，没有 append/rotate/recover。
- **没跑 `plan --write`**：`docs/PROGRESS.md` 未改。
- **没跑全量套件**。
