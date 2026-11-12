# 任务：PRD-0001 rev31（AC-132/c5 判据与命令对齐 + 两条措辞澄清）

你是本仓库的施工 worker。本文件是你的合同，逐条照做；越权范围外一律不动。

## 0 环境与硬规矩

- 仓库根 `F:\codist`，解释器 `py`（Python 3.12）。每条命令前设 `$env:PYTHONPATH='src'`，并用
  `$env:PYTHONIOENCODING='utf-8'` 避免中文输出乱码。PowerShell 里**不要用 heredoc / `<<<`**，
  需要多行脚本就写成临时 `.py` 文件再 `py <file>`（放 `dispatch/PRD-REV31/` 下）。
- 只允许写：`prd/`、`reviews/`、`dispatch/PRD-REV31/`、以及为跟上新事实而必须同步的 `tests/`
  夹具与断言（见 §4）。**不许**写 `drawings/`、`src/codist/`、`arch/`（除 §4 的 impact 记录）、
  `ledger/`（只能通过 CLI 追加）、`docs/`。
- **不许** `git add` / `git commit` / `git checkout` / `git reset`。本轮结束时工作区留给督导验收。
- 遇到合同缺口、判据冲突、或你无法在授权范围内完成的事：只写 `propose(repair | fix-only | continue)`
  + 理由，**不要自己改判据去迁就实现**，也不要自行决定停不停。
- 本轮必须自己发起 codex 评审（§3），评审者只读、**不许跑测试套件**（会挂死）。
- 收尾必须留 `dispatch/PRD-REV31/receipt.md` 与 `dispatch/PRD-REV31/report.md`（格式见 §6），
  并且完成时在 report 首行写 `STATUS: done`。

## 1 背景：这轮为什么存在

`prd/PRD-0001.md` 的 AC-132 有一个**判据与命令互相矛盾**的上游缺陷，codex 评审已在两轮图纸评审里
反复点名（`dispatch/DRW-0016/rev3/codex-r1.md`）：

- criterion（`prd/PRD-0001.md:3064`）：「…c5 缺 type/mode/stage 三轴的 **@1** 报告不得放行。」
- 但它绑的 case c5 命令（`:3090`）是
  `{python} -m unittest tests.test_audit_fixes.ReviewRecord.test_c5_pass_with_notes_registrable`。
- 该方法**当前不存在**（`AttributeError`），而方法名来自 rev25 之前的旧语义（pass-with-notes 可注册，
  即“放行”）。判据说“拒”，命令名说“放”。

后果：谁照旧名补一个正向测试，AC-132/c5 就会被一条**测反面**的测试标成已证明。所以只能在 PRD 层修。

同时 `reviews/PRD-0001.rev30.review.json` 里还有 6 条开放 P2（RV-11…RV-16），其中两条是纯措辞澄清，
本轮顺带清掉（§2.2、§2.3）。

## 2 本轮必改（三项，范围外一个字节都不动）

### 2.1 AC-132/c5 的对齐（核心）

把它改成**判据与命令逐条对应，且两类断言都在**：

- `c5` 改成 `{python} -m unittest tests.test_audit_fixes.ReviewRecord.test_c5_incomplete_axes_rejected`
  —— 缺 type/mode/stage 任一轴的 `@1` 报告必须被拒（测试内部断言拒绝码，测试自身退出 0）。
- 新增 `c6` = `{python} -m unittest tests.test_audit_fixes.ReviewRecord.test_c6_pass_with_notes_registrable`
  —— 合法 `@2` 报告、结论 `pass-with-notes` 时必须可注册（把 rev25 的原意保留成一条**独立**的正向 case）。

这两条测试方法由图纸 `DRW-0016` 的 T02 施工轮补齐，**本轮不写 tests/**（AC-132/c5 在本轮之后仍然
是“未证明”，这是预期的，不许把它写成已通过）。

允许你顺手把 AC-132 的 `criterion` 文字改清楚（例如把 `@1` 拒绝与 `@2` 可注册两类要求分开写），
但**不得放宽**：@1 缺轴必须拒、@2 带债必须可注册，两条都不许丢。若你实测发现现有实现只能满足
其中一条，**停下来 propose(repair)**并说明实测命令与输出，不要改 criterion 去迁就。

### 2.2 RV-11：REQ-127 的受限主体（措辞）

现文本同一条里既有 request/tick/argue/waive 的写权限，又写“评审不得改账本”，受限主体没写清。
改 REQ-127 的文本，说清**哪个主体在什么动作下**不得改账本（评审者只读、督导才写、worker 只 propose）。
只澄清语义，不新增能力、不扩范围。

### 2.3 RV-12：REQ-130 的确定性对象（措辞）

“逐字节可复现”现在被读成约束 check 输出，实际对象是**报告本身**。改 REQ-130 的文本：明确确定性
只约束「给定同一份输入快照（制品字节 + 上游 pin + rubric + 材料哈希）时的校验与序列化结果」，
不承诺跨快照的字节相同。

## 3 明确不做（登记为债，写进 report 的“未证明/残留”）

- **RV-13**（AC-151 补「RUN6 收据存在且可核验」case 与缺收据反例）、**RV-15**（AC-150 补「文件已存在
  但方法不存在仍须拒绝」的 case）、**RV-16**（AC-27 补“按优先级串行选第一个成功组”的 case）：
  这三条都要动**已收口里程碑（M5C）或尚未出图（AC-27）**的 case 集合，本轮改会牵动已注册图纸的
  逐 case 认领，故不动。写清 owner（supervisor）与 due（M6 收口前）。
- 不要碰 AC-133…AC-140、AC-152…AC-164 的任何字节，也不要改 REQ-108…REQ-139 之外的任何 REQ。

## 4 注册流程（顺序不能换）

1. 改 `prd/PRD-0001.md`：
   - 顶部“版本记录”加一条 `rev31` 的说明（只写本轮改了什么，其余同 rev30 逐字相同）；
   - 机器块 `"revision": 31`；`confirmation` 先留占位（下一步重签）。
2. **独立评审**（必须在注册之前完成，REQ-81）：复用 `dispatch/M6/` 的既有流程与形状——
   读 `dispatch/M6/reviewer-prompt.md`、`dispatch/M6/build_review_record.py`、`dispatch/M6/review-rev30.codex.json`，
   用同样的提示词结构跑一轮只读评审：

   ```powershell
   $env:PYTHONPATH='src'
   Get-Content dispatch/PRD-REV31/codex-prompt.md -Raw -Encoding UTF8 |
     codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist `
       -o dispatch/PRD-REV31/codex-r1.md -
   ```

   产出 `reviews/PRD-0001.rev31.review.json`（机器记录，形状照 rev30 那份；`at` 必须早于注册时间）。
   评审结论里 P0/P1/P2 的问题**必须改完再复审**，直到 P2 及以上清零；不许把评审结论写成“已披露”了事。
   评审者只读，不许让它跑测试套件。
3. **代签**（操作员本会话明确授权：“第一件，你代我签”）：

   ```powershell
   py -m codist.prd confirm --resign --by operator `
     --authorized-by "operator@2026-11-12T21:55+08:00:PRD rev31（AC-132/c5 判据与命令对齐、RV-11/RV-12 措辞）由督导代签（操作员本会话明确授权：第一件，你代我签）" `
     prd/PRD-0001.md
   ```

   `authorization` 字段必须**逐字**是上面这段；`by=operator` 是操作员授权后的代签事实，不是分工的
   自我授权。`--at` 用真实时间，不要编。
4. 注册：`py -m codist.prd register prd/PRD-0001.md`（先 `py -m codist.prd check prd/PRD-0001.md --stage list` 应 pass）。
5. 门禁与影响面：
   - `py -m codist.sources check`（需求覆盖门禁）与 `py -m codist.claims check --strict`（措辞改动可能
     让锚点判定 drift；按既有做法更新判定，**不许删锚点**，也不许把 `prd`/`to_prd` 降级）。
   - `py -m codist.impact check`：新对是 `PRD-0001.rev31 × ARCH-0001.rev16`。若报缺记录，用
     `py -m codist.impact record` 生成并落盘 `arch/impacts/PRD-0001.rev31__ARCH-0001.rev16.json`
     （只许这一条记录，不许改 ARCH 正文、等级、既有记录）。
   - `py -m codist.portability check --all`。
6. **全量测试**：`py -m unittest discover -s tests -t .`（约 5–6 分钟）。PRD 升版会牵动 pin/摘要夹具，
   失败的测试按“预期跟着新事实更新”修：只改断言里的版本号/摘要/时间，**不许放宽或删断言**，
   也不许改 `src/codist/` 的判据来让测试变绿。逐条写进收据 §4。

## 5 证据

`dispatch/PRD-REV31/` 下必须有：`codex-prompt.md`、`codex-r1.md`（以及 r2… 若有）、
`full-suite.log`（全量测试原始输出，用 `Tee-Object` 或重定向落盘）、`receipt.md`、`report.md`、
以及你写过的临时脚本。`reviews/PRD-0001.rev31.review.json` 与 `prd/PRD-0001.md` 就地更新。

## 6 收据与报告格式

`receipt.md` 结构（每条命令都要有退出码与一行摘要）：

1. 证据表：| # | 命令 | 退出码 | 摘要 |
2. 变更清单：`prd/PRD-0001.md` 改了哪几段（diff 摘要），`reviews/` 新增了什么
3. 注册事实：`prd.registered` 的 seq、revision、digest、confirmation 三字段原值
4. 测试同步：改了哪些测试、为什么是“跟着新事实”而不是放宽
5. 未证明/残留：RV-13/15/16 的登记（owner、due、为什么本轮不动）

`report.md` 结构：`STATUS: done`，然后 5–8 条要点（注册事实、改了什么、评审 P0/P1/P2 计数与关闭情况、
测试计数、残留），最后一行写“自评审：codex-r*.md（只读一轮/多轮，未跑测试套件）”。
