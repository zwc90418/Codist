# M10 首图前置修复 A：PRD rev49（关 astra 11 条 P1 + 8 条 P2 中便宜的 5 条）→ ARCH rev50 / plan rev33 跟 pin

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。本轮只做**需求与架构的文本/注册修复**，不写实现、不改图纸、不 Git、不自评审。

## 事实（已由督导核过）

- 仓库 `F:\codist`，Python 3.12，统一入口 `py -X utf8`；每条命令前先设
  `$env:PYTHONPATH='F:\codist\src'; $env:PYTHONIOENCODING='utf-8'`。
- 账本 head `1292`：`prd.registered` rev48 = seq 1289（2026-11-29 22:17:34+08:00）、`arch.registered` rev49 = 1291、`milestones.confirmed` plan rev32 = 1292。
- 首轮只读评审：`dispatch/DRW-0048/astra-prd48-r1.md`，`VERDICT: fail`，`P0=0 P1=11 P2=8`。**这 11 条 P1 就是本轮的验收清单**，以该文件的 file:line 为准。
- 需要修的 19 条新需求在 `prd/PRD-0001.md` 的 ` ```codist-prd ` 机器块里：REQ-183…201、AC-209…227（其它 182 REQ / 208 AC 是已注册历史，**一字节都不许动**）。
- 现有绿色：`prd check`/`arch check`/`milestones check`/`plan --check`/`ledger verify --full`/`sources check`/`claims check --strict` 全 0 findings。你改完必须仍全 0（已有的 warning 允许保留）。

## 禁区（碰了本轮作废）

- 不碰：`drawings/**`、`dispatch/DRW-0048/**`、`src/**`、`tests/**`、`reqdiscuss/codist/**`（讨论文档的标题与正文都不改；锚点标题一改就换锚点）、`ledger/**`（只许工具追加）。
- 不 Git（不 add/commit/checkout/stash）。
- 不跑 `codex exec`（沙箱内必失败），不自评审。评审由督导在外层发起。
- 不改任何 `##`/`###`/`####` 标题文本。

## 要做的事（逐条，全部来自 astra 报告）

原则：**每条 P1 的修法是让 PRD 文本"可实现、可判、与代码不冲突"**——点名真实文件/函数/字段/命令，删掉与代码相反的宣称；需要新增 schema 字段或消费者时，就在该 REQ 里写明"在哪个模块登记哪个可选字段、由谁消费"，因为 M10 本来就是改这些模块的里程碑。细节放 `criterion`/`cases`，`statement` ≤300 字符只留判据主干（超长会被 `E_STATEMENT_TOO_LONG` 拒），`title` ≤80。

1. **REQ-187 / AC-213**（取代关系不可执行）：把生效切点写成"本条 REQ 与其配套 ARCH 注册后"（两事件已在 seq 1289/1291 发生），旧 REQ-100 只对"切点前已注册的 PRD revision"有效；AC 必须点名 `review_placeholder.py` 的优先序（同一版本同时存在合法 `review.json` 与占位时取 `review.json`）和 `prd_schema` 里如何表达取代（若写 `superseded_by`，就在 REQ 里写明"`prd_schema` 登记该可选字段并由 sources/评审门消费"，不许引用不存在的字段）；保留旧快照可读。
2. **REQ-201 / AC-227**（grant 落账形状）：明写 scope 编码——`ledger_shapes` 的 `grant.recorded` 增**可选** `scope{kind,...}`（七个必填键与 `object` 键集不变，未知键仍拒），`grant.revoked` 以 `grant_id` 关联，四类 `kind` 的权威清单与到期判据写进 AC；给 record/list/revoke 三个子命令的可执行 case，含"缺 capability_ref 拒""非 supervisor 角色拒"。T01 的写集由督导改，不用你动图。
3. **REQ-186 / AC-212**（basis 写不进 + §05 销账）：`drawing.closed` 增**可选** `basis`（七必填不变）+ 深验 + `closure` 报告消费者；§05 的"一次授权列 21 图、实落 21 条关闭事件"落成 AC：`dispatch/M9/historical-close/manifest.json` 逐个列 21 个 drawing_id 与依据，每条 `drawing.closed` 带 `basis`，收口报告核数一致；并写明这是 REQ-73/AC-92"收口任务未完成不得移交"的**窄例外**，不放开普通移交。
4. **REQ-190 / AC-216**（第 9 码 vs 恰好八码）：把码表版本化写清楚——`flow_model.BLOCKED_CODES` 的"8 码"是 `@1` 口径，新增 `block_no_route` 走 `BLOCK_CODE_TABLE@2`（或等价的版本常量），同步 task scope、每码档 4 案例、重派清单、简报；AC 给"8 码口径仍可读、9 码口径需显式版本"的判定，以及 `REQ-56` 里程碑冻结、`REQ-149` current 身份取得方式。W-05 正负例分开是图的事，你只需在 AC 里要求"负例验证 `E_FIELD_OUT_OF_RANGE`，正例单独一条"。
5. **REQ-192 / AC-218**（预检拦不住）：AC 点名派工调用点 `src/codist/worker.py`（选组/探通道**之前**）、子进程环境（TEMP 指向仓外、不探通道、不扣次数）、配置读侧（`arch.line_limit` 生效行限），并从**真实派工入口**验证（不是只测 `doctor.py`）。
6. **REQ-198 / AC-224**（Q6 时点）：明文加"M10 首图注册前完成"，并记事实："督导已于 2026-11-29 以四个提交完成（`1e07b21f`/`98178e15`/`cb5f55f8`/`9564fd39`）"，AC 给 `git log --oneline -4` 的可复核判据。
7. **REQ-183 / AC-209.c6**（fastlane 与退役）：补 Q2 结构完整性硬门（schema/哈希/覆盖/账本门 + 批量注册 + 激活 + 旧里程碑只记复验债）；退役协议**窄化**：不许把 `prd → out_of_scope` 当降级，改成"REQ/AC 增可选 `status: retired`（由 `prd_schema` 登记、`sources` 只允许 `prd → retired` 同等级转换）"，并写明督导不写 PRD/ARCH 正文（REQ-178）。
8. **REQ-184 / AC-210**（400 追溯）：分开两件事——历史基线有效性（阈值固定 400 口径不变，既有基线不按新配置重算）与新增分配额度（运行时 `arch.line_limit` 配置，R13）；`AC-210.c7` 保留下界判据并写明存量基线 grandfather，同时说明与 REQ-27 的关系（REQ-27 是"存量不得再增"，本条是"额度内可增"）。
9. **REQ-185 / AC-211**（评审≠豁免）：拆成"授权评审"与"授权豁免"两个动作；恢复完整不可豁免清单（永久负例失效/错误码不符、原证不可读、继任未承接全部义务）；`evidence.waived` 必须同步 `ledger_core.EVENT_TYPES`、角色表、`SHAPES` 与消费者（写进 AC）；审计 Q5 的摘要绑定、锁内复核、单列报告不因 Q3 取消到期而消失。
10. **REQ-188 / AC-214**（v1 兼容是假的）：二选一并写清：① `review.outcome` 的 gate 来源走 `@2` 形状（新增 `source`/`code`）并用 golden fixture 锁 v1；② 保持 `fid/verdict/reason` 必填，把 gate 码与裁决压进 `fid`/`verdict` 的合法取值。删掉"只加可选字段"的宣称；补 §07 的不可裁决码清单、待办 owner/到期、`review_wrong` 校准。
11. **P2 顺手 5 条**（同批做完）：`REQ-189` 补 adhoc 设计派工同样受预算/熔断/在途约束，并区分"到达 dispatch 阶段"与"用设计身份派 code"；`REQ-191` 统计口径写"注册表并集去重 + 别名表"，点名先拆 `E_SUPERVISOR_WAKE_INVALID`/`E_FIELD_OUT_OF_RANGE`；`REQ-193` 补容差、`channel_startup_transient`、2–3 次、`rebind --apply` 不落事件不改存量、wait 的 timeout 有界；`REQ-194` 补"持平必须说明理由"与"上期 Top-5 作本轮教学门"；`REQ-197` 四条紧急债单列判据，区分"获准顺延"与"已清偿"。

其它 P2（讨论文档措辞类）本轮不做，留给评审记录说明。

## 注册流程（严格按序，`--at` 一律取当前真实时刻，禁止倒填）

```powershell
$env:PYTHONPATH='F:\codist\src'; $env:PYTHONIOENCODING='utf-8'
# 1) 改 PRD 机器块 + 追加散文版记（revision 48 → 49）
py -X utf8 -m codist prd check prd/PRD-0001.md
# 2) 在真实墙钟上重签：confirmed_at 必须早于注册事件 at
py -X utf8 -m codist prd confirm --resign --by operator --authorized-by "operator@2026-11-29:m10-rev49" --at <now> prd/PRD-0001.md
py -X utf8 -m codist prd register prd/PRD-0001.md
# 3) 覆盖与条款门
py -X utf8 -m codist sources check
py -X utf8 -m codist claims check --strict
```

- 注意 `prd confirm` 不检查 PRD 能否通过 `prd check`，顺序别反；`confirmed_at` 与 `registered.at` 的墙钟先后必须成立（上一版就是倒填了 22:30 而注册在 22:17）。
- 若 `sources check`/`claims check` 变红：只许改 `reqdiscuss/codist/coverage.json`/`claims.json` 的**摘要重算**，不许改判定、不许改标题。

## 然后跟 pin（只改 revision/pin/快照，不改 ARCH 语义）

- **ARCH rev50**：复制 `run/m10/arch_rev49.py` → `run/m10/arch_rev50.py`，`REV=50`，父基线 `arch/ratchet-baselines/ARCH-0001.rev49.json`，prd pin 改 `49`；新快照 `arch/ratchet-baselines/ARCH-0001.rev50.json`，marker 指过去；`grant.recorded` 的 reason 必须逐字等于 `arch_ratchet._reason(marker, parent_sha, changes)`（changes 取 `arch_ratchet._changes(parent, new)`，只改 pin 时应为 `[]`）；`arch check` 0 → `arch register`。占位用 `review_placeholder.make_placeholder`（别手写 JSON）。
- **impact**：`py -X utf8 -m codist impact record --prd-rev 49 --arch-rev 50 --level minor --summary "..." --rationale "..." --at <now> --write`（按 `codist/impact.py` 的必填要求填，模块无变更就写空/无）。
- **plan rev33**：复制 `run/m10/plan_rev32.py` → `plan_rev33.py`，在 `docs/MILESTONES.draft.md` **追加** rev33 段与机器块（pins PRD rev49 + ARCH rev50，M10A/B/C 的 REQ 分配不变、scale_hint 仍 15）；`milestones check` 0 → 按 rev32 的同一方式 `confirm` 注册；`py -X utf8 -m codist plan --write` 后 `plan --check` 0。
- 三份新占位：`reviews/PRD-0001.rev49.placeholder.json`、`reviews/ARCH-0001.rev50.placeholder.json`、`reviews/MILESTONES.rev33.placeholder.json`（旧占位保留）。

## 收尾

```powershell
py -X utf8 -m codist prd check prd/PRD-0001.md
py -X utf8 -m codist arch check arch/ARCH-0001.md
py -X utf8 -m codist milestones check --now 2026-11-30T00:00:00+08:00
py -X utf8 -m codist plan --check
py -X utf8 -m codist ledger verify --full
py -X utf8 -m codist sources check
py -X utf8 -m codist claims check --strict
git -C F:\codist status --porcelain   # 自证只出现允许路径
```

写 `dispatch/M10/PRD49/report.md`：逐条 P1（1–11）→ 落在哪条 REQ/AC → 最终 `statement` 首句 → 门禁输出（命令 + exit code）；再列 seq（PRD49/ARCH50/MS33）与 `git status` 摘要。任何一条做不下去，写 `dispatch/M10/PRD49/blocked.md`（`STATUS: blocked` + 卡在哪个对象的哪条规则 + 已完成的步骤）并停，不要发明字段、不要放宽门禁、不要删 case。
