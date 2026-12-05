# 修复 A2：PRD rev50（关 r2 的 6 条文本 P1 + 1 条 P2 回归）→ ARCH rev51 / plan rev34 跟 pin

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。只改需求与架构文本、只注册，不写实现、不改图纸、不 Git、不自评审。

## 事实（先复核）

- 仓库 `F:\codist`；每条命令前 `$env:PYTHONPATH='F:\codist\src'; $env:PYTHONIOENCODING='utf-8'`，统一 `py -X utf8`。
- 当前已注册：`prd.registered` rev49 = seq 1294、`arch.registered` rev50 = seq 1296、`milestones.confirmed` plan rev33 = seq 1297；账本 head 更新后自己用 `py -X utf8 -m codist ledger verify --full` 复核。
- 上一份评审：`dispatch/M10/PRD49/astra-r2.md`（`VERDICT: fail`，`P0=0 P1=8 P2=1`）。其中**已关闭**的是原 9（REQ-184 历史基线/下界/REQ-27）、原 10（REQ-185）、原 11（REQ-188），**不要再改它们**。
- 原 1（首图全版评审记录）与督导有关，不在你范围；原 4 / 原 6 属图纸写集（`drawings/DRW-0048.md`），也不在你范围。
- **你要修的是原 2 / 原 3 / 原 5 / 原 7 / 原 8 与 P2 原 9 的回归，共 6 处**，全部在 `prd/PRD-0001.md` 的机器块里（外加散文版记）。

## 禁区

- 不改其它 REQ/AC（总数必须仍 **201 REQ / 227 AC**，本版只动 REQ-183/184/187/190/198/201 与 AC-209/210/213/216/224/227 六组）。
- 不改 `drawings/**`、`dispatch/DRW-0048/**`、`src/**`、`tests/**`、`reqdiscuss/**`；不改账本（只由工具追加）；不 Git；不跑 `codex exec`。
- 不声称"实现已存在"。合同写成"必须交付/必须拒绝"，点名真实文件与字段；不发明 schema 字段，除非同一句写明"在 `prd_schema` 登记该可选字段"。

## 六处修法（按 r2 的 file:line 核对原句后再改）

**F1｜原 2：REQ-187 / AC-213 的取代切点未生效**
- 把生效切点改成"**本条规则由其实现任务在 M10A 落地并注册后生效**"；切点前（含现在）注册一律按 REQ-100 的旧口径，占位可登记但不算首图放行。
- 删掉"在新 REQ 对象上记 `supersedes=REQ-100`"这类现行 `prd_schema` 不接受的字段写法；取代关系用文字表达：新规则取代 REQ-100 的"占位优先"判定，旧 REQ/AC 与旧快照只读保留。
- 明确唯一硬判据：**首个钉该 PRD 版本的图，注册前必须有覆盖当版全部 REQ/AC 且绑定正文字节的 `review@2` 记录**；占位与增量报告都不算（这条现在就要求）。

**F2｜原 3：REQ-201 / AC-227 把现状写错**
- 现状必须写对：`grant.recorded` 现有**四个**必填键 `object/reason/expires_at/authorization`，`object` 精确键集 `kind/id/revision`（未知键拒）。
- 本轮交付：在 `ledger_shapes` 为 `grant.recorded` 增**可选** `scope{kind,...}`（四类 kind 闭集），并在 `ledger_core` 的 payload 校验里同步；不要写"七个必填键"。
- 把 `grant_id` 的来源写死：`grant.revoked.grant_id` 取被撤 `grant.recorded` 事件的 `seq`（十进制字符串）或该事件 hash，二选一写明，且"一次只撤一份"的判据由它承担；旧消费者按 authorization 串 / `cause_seq` 的撤销路径保留只读兼容，不得据此撤多份。

**F3｜原 5：REQ-190 / AC-216 码名与版本来源**
- 码名统一为 **`BLOCK_NO_ROUTE`**（与讨论 §11 和首图一致），删掉 `block_no_route` 的写法。
- 指明版本从哪里读：码表版本必须是显式常量字段（如 `flow_model`/`ledger_shapes` 的 `block_code_table` 版本标识），`@1` 恰好 8 码、`@2` 才收第九码；不得从任务字段推断版本。

**F4｜原 7：REQ-198 / AC-224 的四提交内容不实**
- 督导已在首图注册前完成 Q6 的**真实四批**提交（不是 M10 注册批次）：
  - `M9 收口`：`511a7d14`
  - `账本`：`11ced7f9`
  - `src+tests`：`87e85b7c`
  - `dispatch 证据`：`542d4bb3`
- AC-224.c4 改成按这四批的实际内容可复核（用 `git show --stat <hash>` 的名称与路径），并写清"由督导完成、不由施工 worker 补做"。

**F5｜原 8：REQ-183 / AC-209 讨论来源仍可被跳过**
- 加一步硬判据：fastlane 授权必须**先在本包 `reqdiscuss/codist/` 追加讨论小节**（新锚点或明确复用同一包的既有锚点），并把该锚点判定为本次 REQ 的 `source_refs`；复用与本包无关的旧合法 `source_refs` 不算满足。
- 退役协议写清窄例外：在 `sources` 的等级表里把 `retired` 登记为**与 `prd` 同级**，只允许 `prd → retired` 的同级转换，不是全局抬高 `retired`、也不是降级路径（`sources.py:128` 的降级拒绝保持）。

**F6｜P2 原 9 回归：REQ-184 / AC-210 丢了两条可判边界**
- 恢复"默认限额 = 单文件硬限 400 的 **+50% = 200 行**"（不是现有文件行数的一半）。
- 恢复"新模块只能挂既有层并记 provisional，**禁止借临时映射新增层或换层**"。

## 注册流程（`--at` 一律取真实墙钟，禁止倒填）

```powershell
$env:PYTHONPATH='F:\codist\src'; $env:PYTHONIOENCODING='utf-8'
py -X utf8 -m codist prd check prd/PRD-0001.md
py -X utf8 -m codist prd confirm --resign --by operator --authorized-by "operator@2026-11-29:m10-rev50" --at <now> prd/PRD-0001.md
py -X utf8 -m codist prd register prd/PRD-0001.md
py -X utf8 -m codist sources check
py -X utf8 -m codist claims check --strict
```

- 然后复制 `run/m10/arch_rev49.py` → `arch_rev51.py`（`REV=51`、父基线 rev50、prd pin 50、新快照 `ARCH-0001.rev51.json`、marker、`grant.recorded` 的 reason = `arch_ratchet._reason(marker,parent_sha,_changes(parent,new))`），`arch check` 0 → `arch register`。
- 复制 `run/m10/plan_rev32.py` → `plan_rev33.py` 再改 rev34：`docs/MILESTONES.draft.md` 追加 rev34 段与机器块（pins PRD rev50 + ARCH rev51，M10A/B/C 分配不变、scale_hint 15），`milestones check` 0 → `confirm` 注册，`plan --write` 后 `plan --check` 0。
- 影响面：`py -X utf8 -m codist impact_cone record --pair PRD-0001.rev50__ARCH-0001.rev51 ...`（沿用 rev49→50 那次用的入口与参数口径，先读 `src/codist/impact_cone.py`；`impact record` 的 `@1` 不许用于既有 REQ/AC 修改）。
- 三份新占位用 `review_placeholder.make_placeholder`：`reviews/PRD-0001.rev50.placeholder.json`、`reviews/ARCH-0001.rev51.placeholder.json`、`reviews/MILESTONES.rev34.placeholder.json`（旧占位保留）。

## 收尾

全部门禁 exit 0：`prd check` / `arch check` / `milestones check --now <now>` / `plan --check` / `ledger verify --full` / `sources check` / `claims check --strict` / `impact_cone check --pair ...`。写 `dispatch/M10/PRD50/report.md`：六处逐条 → 落在哪个字段 → 门禁输出 → 新 seq 与 hash → `git status --porcelain` 只出现允许路径。做不下去写 `dispatch/M10/PRD50/blocked.md`（`STATUS: blocked` + 卡在哪条规则的哪一句）并停。
