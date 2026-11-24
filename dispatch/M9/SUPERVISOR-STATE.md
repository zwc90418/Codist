# M9 督导现场状态（SUPERVISOR-STATE）

> 换会话先读这里 + `dispatch/M8/OPS-LOG.md` §36–§38。授权：`operator@2026-11-25:supervisor-handover#<决定号>`。
> 放行凭据：`dispatch/M9/HANDOVER-GO.md`（01:47）。

## 一、已完成（三个提交 + 本批）

| HEAD | 内容 |
|---|---|
| `ce2c919` | 清欠账：claims 机械迁移（strict **365→0**）+ R06 绿基线（7 红→0，3660 tests OK） |
| `64f9d33` | 立项：PRD rev39（后被评审打回）、ARCH rev33（seq 419）、计划 rev29（seq 420）、impact minor |
| `99c7b23` | 放行 GO（operator） |
| `694d8df` | 钉版链：PRD rev40（seq 422）+ ARCH rev34（seq 423）+ impact@2 + 计划 rev30（seq 424）+ 债 33 |
| 本批（未提交） | **M9a 图纸 DRW-0025 注册（`drawing.validated` seq 425）**：6 任务、19 个 AC case 对齐、干跑 4 缺口全处置、债 34、impact r2 加宽、PROGRESS 重生成、全量 3663 OK |

## 二、PRD 四轮独立评审（本轮最重要的产出）

`codex gpt-6.2-astra / high / 只读`，任务书与原文在 `dispatch/M9/REVIEW-PRD39/`：

| 轮 | 对象 | 结论 | 关键 |
|---|---|---|---|
| r1 | rev39 | **fail P0=5 P1=16 P2=1** | 与 REQ-08/AC-13/REQ-142/REQ-38/REQ-72 五处硬冲突（把源文档 `#04` 判据草稿原样搬进 AC，连它自带的矛盾一起搬进权威契约） |
| r2 | rev40(草) | fail P0=2 P1=4 P2=1 | 18/22 已修；中断结清不能借 `dispatch.ended`、`review.requested` 是 reviewing 的必要事件 |
| r3 | rev41(草) | fail P0=0 P1=1 P2=1 | 只余修轮去重键（`run_id` 是 uuid4，与 `dispatch_id` 不同值） |
| r4 | rev42(草) | **pass P0=P1=P2=0** | 定稿 |
| r5 | **rev40(终)** | pass | 重编号后按当前字节重跑，`@2` 记录绑它（`input.artifact.sha256=730dea6e12dc…`） |
| r6 | rev40(LF) | **fail P0=0 P1=2** | 纯行尾刷新轮的字节等价复核（99 处 LF 还原即命中 `730dea6e…`，内容等价成立）；P1 两条是文档口径：版本记录把"修订"写成"新增"、confirmation 字段差异没交代 |
| r7 | rev40(改措辞) | **pass 0/0/0** | 只改第 3 行、`prd_hash` 未变；confirmation 差异用账本 seq=418(#PRD39)/422(#PRD42) 同授权交代 |

**行尾坑**：`prd/PRD-0001.md` 原本被 worker 写成 99 处 CRLF，而 `.gitattributes` 是 `* text=auto eol=lf` ⇒
仓库存 LF、干净签出字节变了 ⇒ 评审记录绑的文件字节作废。已规范为纯 LF 并**重跑 r6/r7 重绑**
（`input.artifact.sha256=0fbd0235…`，299250 字节，materials 11 条，exits 记满 r1–r7）。

**编号坑**：`revision` 必须 = 已注册最大 + 1；工作稿可以叫 41/42，注册必须落回 40。教训：**先定稿编号，再让 ARCH 钉**。

## 三、钉版链已完成（OPS-LOG §38 有全量实测）

`prd confirm --resign`（基线重冻 rev40）→ `prd register`(422) → ARCH rev34 纯钉版（只动 revision/title/prd pin/confirmation，
**架构内容与 rev33 逐字节相同**）→ `arch register`(423) → **impact@2**（rev39→rev40 改了 REQ/AC 正文，impact@1 明令禁止，
必须 `codist.impact_cone record` 并逐条回答 12 个 `supervisor_*` 模块的 second_order）→ `milestones confirm`(424，通道①) →
`plan --write` → `arch rebuild`(31→32)。

## 四、下一段：M9a 施工（DRW-0025 已注册，6 任务）

图纸：`drawings/DRW-0025.md`（`drawing_hash=bfc7db20…`，rev1，`drawing.validated` seq 425）。
任务顺序 `T01 → T02 → T03 → T04 → T05 → T06`（`depends_on` 无环，entry=T01）：

| 任务 | 交付 | 主证 AC |
|---|---|---|
| T01 | `supervisor.py`（CLI 骨架）+ `supervisor_config.py`（配置段）+ 码表登记 | AC-202/c1（配置面，c2–c4 归 T06） |
| T02 | `supervisor_loop.py`（单实例锁、2s tick、心跳、`ops.jsonl` 轮转） | AC-198/c1,c5 |
| T03 | `supervisor_reconcile.py`（崩溃孤儿对账、`dispatch.reconciled`） | AC-198/c2,c3,c4,c6 |
| T04 | `supervisor_queue.py`（`queue.json` 原子读写、repair 压栈/弹回） | AC-199 全部 |
| T05 | `supervisor_wake.py`（终态信箱、`wake_packet`、wait/Push、假死自愈） | AC-200 全部 |
| T06 | `supervisor_budget.py`（软预算 kill/extend、值班熔断） | AC-202/c1–c4 |

派工：`py scripts/dispatch_session.py new --title "M9a T01 …" --prompt-file dispatch/DRW-0025/T01/prompt.md --workspace-path .`
（worker 走独立 DSH 会话；合同写在 prompt 里：硬规矩、要读的文件、证据命令、自评审、`report.md` 格式）。
验收：`report.md` + 证据文件逐条核；代码评审 `codist.review run --type code` 要求 `P0/P1=0` 才 accepted。
六任务完工 → `closure check --milestone M9` → 出 M9b（`DRW-0026`：briefs/preview/authority/converge/lease+handover/adhoc）。

## 五、出门前必跑的验收（每轮提交前，全绿才提交）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m unittest discover -s tests -t .      # 基线：3663 tests OK（约 22 分钟，后段有长 stall，不是挂死）
py -X utf8 -m codist.prd check prd/PRD-0001.md
py -X utf8 -m codist.sources check --prd prd/PRD-0001.md
py -X utf8 -m codist.claims check --prd prd/PRD-0001.md --strict
py -X utf8 -m codist.arch check arch/ARCH-0001.md
py -X utf8 -m codist.milestones check docs/MILESTONES.draft.md
py -X utf8 -m codist.impact check; py -X utf8 -m codist.impact_cone check
py -X utf8 -m codist.plan --check; py -X utf8 -m codist.portability check --all
py -X utf8 -m codist.ledger verify --full; py -X utf8 -m codist.review_debt check
py -X utf8 -m codist.doctor
```

## 六、踩过的坑（都已复现过，别再踩）

1. **PowerShell 反引号 = 转义符**：`` `r `` / `` `t `` 会把长文**拆断成两行**（`reviewing`→空行+`eviewing`）。
   含反引号的文本一律先 `write` 落 `.md`，再用 python 拼接/追加（本轮修过 §37 两处、§38 全篇按此写）。
2. **占位 hash 的口径因制品而异**：`MILESTONES` → `sha256_hex(canonical_bytes(plan_document(block)))`；
   `arch` → `content_digest`（= `review_placeholder.artifact_hash('arch', …)`，两者实测相等）；`prd` → `canonical.prd_hash`。
3. **`@2` 评审记录绑"文件字节"**：改 PRD 任何字节都会让记录失效——不许改记录，必须对新字节重跑评审。
4. **`E_REVISION_NOT_MONOTONIC`**：见 §二编号坑。
5. **impact 口径分两档**：只加 REQ/AC 可用 `codist.impact record`（@1）；**改了/删了已注册 REQ/AC 正文只能用 @2**
   （`codist.impact_cone record`），且必须逐条回答 `second_order`，否则 `E_IMPACT_CONE_UNANSWERED`。
6. **计划占位进不了债务表**：债务表按账本 `{kind, id}` 认制品，`MILESTONES revN` 不是已注册制品 → `E_REVIEW_DEBT_UNKNOWN`。
   计划占位只留在 `reviews/`，不进 `REVIEW-DEBT.json`（`dispatch/M9/d3_milestone_debt_rows.py` 是这条坑的废脚本，别跑）。
7. **金标准夹具要重生成**：新增 `reviews/*.review.json` 会顶掉 `tests/fixtures/slice-digest/history-golden.json` 的
   `existing_reviews.total`，用 `py tests/test_slice_digest_backfill.py --write-golden` 重生成，并**核 diff 只动这几行**。
8. **加事件类型会打红两类测试** + `tests/` 不许 import 账本 CLI。
9. **`codist.review run` 在本仓不可用**（缺 `reviewers.json`）；评审走 `codex exec -m gpt-6.2-astra -s read-only`。
10. **`review_debt` 把 `drawings/*.md` 里带 `confirmation` 的文件当"已注册图纸"**：草稿不要放 `drawings/`。
11. **行尾就是字节**：`.gitattributes` 是 `* text=auto eol=lf`，写 PRD/图纸正文必须用纯 LF；worker 带 CRLF 进提交
   会让 `git add` 警告、让干净签出的字节与评审记录绑定值不一致。写完全文先查 `crlf` 计数（本轮 99 处踩过）。
12. **`brief` 上限 600 字**，超限即拒且"不许截断"，只能重写成完整表述。
13. **`input.artifact` 对 PRD 的绑定口径是存量错位**：检查器拿记录 sha256 比注册快照 JSON，而记录绑 md 字节，
    所以 58 条记录全在 `bind_inputs_rejected` 里（`bind_inputs_ok` 为空）——M9 收口批要处理，别当本轮回归。

## 七、给下一任的三句话

1. 立项期已收口（PRD rev40 / ARCH rev34 / 计划 rev30 全部注册且全绿）；**下一步是出图，不是改 PRD**。
2. 每个任务按 `REQ-160` 最小切片派工，验收只认 `report.md` + 证据文件；施工在途不写 Git。
3. 收口前必须把未清的 7 条占位债一次性拉 astra 销账，且**分两档**：撤销版（rev38/rev39/rev32/rev33）给"已撤回"结论，
   现行版（rev40/rev34）给 pass/fail；DRW-0023/0024/0025/0026 各自结清。
