# C10 交接：新督导接手须知（2026-11-20）

> 写这份交接的人：上一棒督导（会话轮次已很多，操作员要求交接）。
> 读这份的人：**新一棒督导**。你的第一轮**不派工**：先把本文、`docs/TODO.md` 的 C8/C9 段、`dispatch/C9-A/report.md`
> 读完，用下面的「验收电池」自己复跑一遍事实，然后向操作员回报「我的理解 + 与本文的差异」，等操作员确认再开工。

---

## 0. 一句话现状

`<仓库根>` 的工具链已全绿：**五道门 0、全量 3205 tests OK（2 skipped）、`review_debt` 未清 0**；
PRD rev34 / ARCH rev23 / 里程碑计划 rev24 已注册并互钉；账本 **290** 条事件；20 张图纸。
**M7 已在施工中**（不是"待开"）：13 REQ / 13 AC，`closure check --milestone M7` 报 **97 条未完成判据**。
C10 交接时剩下 7 条债；执行到目前：**①④⑤⑥ 已清，② 随 ARCH rev22 关闭，③ 随 ARCH rev23 关闭**。
（C10 的提交：`2a904c9` ④、`f5e1b60` ⑤、`7141f8c` ①② + ARCH rev22、本轮 ③ + ARCH rev23。）

---

## 1. 权威坐标（以命令复核，不以本文/记忆为准）

| 对象 | 当前值 | 复核命令（先 `$env:PYTHONPATH=".;src"`） |
|---|---|---|
| 账本 | **290** 事件；seq288 `arch.registered` rev22，seq289 bootstrap `grant.recorded`，seq290 `arch.registered` rev23 | `python -m codist.ledger verify --full` |
| PRD | `PRD-0001` **rev34**（152 REQ），钉在 `prd/PRD-0001.rev34.json` | `python -m codist.prd check prd/PRD-0001.md` |
| ARCH | `ARCH-0001` **rev23**，`arch_hash=941e1a78…`，107 个 `existing` 模块（115 总） | `python -m codist.arch check arch/ARCH-0001.md` |
| 里程碑计划 | rev24（11 个里程碑），`docs/plan.milestones.json` | `python -m codist.milestones check docs/MILESTONES.draft.md` |
| 影响面 | `arch/impacts/PRD-0001.rev34__ARCH-0001.rev23.json`，level **minor** | `python -m codist.impact check` |
| 图纸 | 20 张，`drawings/REGISTRY.json` 由账本重建 | `python -m codist.drawing registry rebuild --check` |
| 提交 | C10 收口：④ `2a904c9`、⑤ `f5e1b60`、①② `7141f8c`、③ `539d95c`（此前交接 `2143625`） | `git log --oneline -8` |
| 解释器 | `{python}` | DSH 自带 python 缺 setuptools，**不要用** |

**工作区纪律**：`dispatch/DRW-0019/T03/run/**` 是别人的未跟踪残渣，**永远不要 stage**。
其余未跟踪文件若出现，先 `git status` 判定归属再动。

---

## 2. 债的当前状态（7 条；C10 已全部收口：①④⑤⑥ 已清，②随 ARCH rev22 关闭，③随 ARCH rev23 关闭）

> 判定口径：**机器门/账本是权威**。"债"= 有 owner/到期但未还，或登记为存量例外而仍需收敛。
> 例外：46 条超规模文件（11-19 操作员裁定后不再是违规，增长仍拒）、能力基线 393 条（全有 `claimed_by`）**都不是债**。

| # | 债 | 登记处 | 到期 | 复核方式 / 现状 |
|---|---|---|---|---|
| ① | ~~**5 个 `service` 模块仍直接读盘**（V5 存量）~~ | ARCH rev21 正文「仍欠的直接读盘」 | 原写"M4 收口前"→**已过** | **已清（C10-A1/A2 + ARCH rev22）**：15 处读盘全部迁到 io（新增 `checklist_inputs`/`review_inputs`/`sources_inputs`），rev22 §4 已写清零；差分收据 `dispatch/C10-A1`、`dispatch/C10-B1` |
| ② | ~~**ARCH §2.1 编号表停在 rev18**（67 行）~~ | ARCH rev21 变更说明「仍欠」 | 下一版 ARCH | **已清（ARCH rev22）**：§2.1 补齐到 106 行，与机器块 `existing` 一一对应；`arch check` 退 0 |
| ③ | ~~`D-C8-RATCHET-BASELINE`：`arch/ratchet.json` 可在同一次改动里抬 `lines`，绕过增长门~~ | `docs/TODO.md` C8 段 | **ARCH rev23 前** | **已清（ARCH rev23 seq290）**：基线绑已注册 ARCH 快照的 marker + 固定基线快照；新增/改变基线核验一次性 supervisor `grant.recorded`（seq289 bootstrap）。按操作员裁定删除注册后重验与逐条 ref 绑定，避免审批到期追溯锁死；不升 @5、不改 ledger schema。定向 85 tests、两版 `arch check` 退 0、impact minor、astra r4 pass |
| ④ | ~~`D-C8-NAIVE-CLOCK-STR`~~ | `docs/TODO.md` C8 段 | **ARCH rev22 前** | **已清（C10-D4 2a904c9）**：`closure.check/confirm` 在门禁前拒绝 naive/非字符串（`ValueError`），日期统一走 `arch_impact.verdict_day`；CLI 仍退 3 |
| ⑤ | ~~引用依赖边取"被引用图最新已注册 md 的 handover"，未钉 revision~~ | `docs/TODO.md:240` | 下一个引用既有入口的图注册前 | **已清（C10-D5 f5e1b60）**：handover 改取 `ref.revision` 的已注册 md（主 md/归档），并恢复 `drawings/archive/DRW-0002.rev21.md`（与账本 seq99 一致）；DRW-0005 三条无 `ref.reason` 引用仍通过 |
| ⑥ | ~~`DRW-0002` T11 `declarations.created[0].reason` 仍写"REQ-73 的收据"~~ | `docs/TODO.md:262` | — | **已清**：rev26 的 T11 reason 是"REQ-61/AC-78 …"，整块 `REQ-73` 出现 0 次（C10 复核）；TODO:262 改 `[x]` 即可 |
| ⑦ | 旧图证据仍跑整仓 `unittest discover` | `docs/TODO.md:226` | 无 | 实测**整仓 10 条**（0001 7、0002 2、0003 1）+ **限定目录 4 条**（0003 2、0004 2）；不是 13 条，0014 为 0。性能项，改图时顺手换 |

**明确不算债**：`review_debt` 25 条已全清；`arch/layers-allowlist.json` 与 `arch/clock-allowlist.json` 为空；
46 条规模存量无到期日（增长仍拒、新文件 >400 行仍拒）；能力基线 393 条全部有 `claimed_by`。
**M7 的 97 条 gap 是施工项，不是债**。

> 「五道门 0」指**退出码** 0，不是 0 finding：`prd check` 120 条 warn（117 条 `E_PRD_CONTRACT_DEBT` + 3 条 AC
> 不可达）、`arch check` 5 条 warn（4 条已审批的规模超限 + 1 条预算未校准），都是预期状态，不要当红项。

---

## 3. C10 实际执行顺序（④⑤①②③ 全部完成）

1. **④ 先关**（已完成，`2a904c9`）：`closure` 公共边界强制带时区，naive/非字符串 → `ValueError`；CLI 仍退 3。
2. **⑤ 其次**（已完成，`f5e1b60`）：引用依赖边钉 `ref.revision`，恢复 `DRW-0002.rev21` 归档；DRW-0005 仍通过。
3. **① 再开**（已完成，与 ARCH rev22 同批）：5 个模块的直接读盘迁到 io，新增 3 个 io 模块；
   两轮派工证据见 `dispatch/C10-A1`、`dispatch/C10-B1`。
4. **② 随 rev22**（已完成）：§2.1 补到 106 行、§2 组件计数重算、§4 债务段改“已清零”。
5. **③ 最后**（已完成，ARCH rev23）：`ratchet.json` 绑已注册 ARCH 快照的 marker + 固定基线；
   新增/改变基线核验一次性 `grant.recorded`。未升 `codist/arch@5`、未改 ledger schema；
   收敛掉注册后重验后，astra r4 pass。
6. **⑤⑥⑦** 塞进下一次任意图纸/ARCH 升版顺手清；⑦ 只在有人抱怨测试慢时做。

理由：④ 最小、能立刻把"逾期债"从 1 条降下来；① 体量最大，必须最早启动；② 依赖 ① 定稿的归层结果，避免补表两次；③ 是唯一要改 schema 的，放最后单独一轮。

---

## 4. 工作方式（比债务更重要）

### 4.1 角色

- **你（督导）**：只做三件事——派工、独立验收、签字/提交。**不写生产代码**（`src/**`、测试、图纸正文都不要自己动手）。
- **worker**（codex 独立会话）：写代码/测试/文档，自己先跑证据，按合同交付 `report.md` + `run/*.out`。
- **reviewer**（astra，只读）：逐轮挑毛病，必须给 P0/P1/P2 或 `pass`。**评审由你发**（worker 里嵌套 codex 会失败，见 §5.4）。
- **操作员**：只在"放宽门禁、改需求、延期、扩大范围"这类决定上出现；你负责把选项和后果说清楚。

### 4.2 节奏（不要 sleep 空等）

一轮派工 = 发出 → **不等**，同时跑独立的事（门禁、全量套件、读别的报告、准备下一轮 prompt）→ 用 `job_output(wait=true)` 只在"真被卡住"时收结果。

具体建议：
- 派工立刻用 `run_in_background=true`，然后去跑 5 道门（秒级）或 `ldger verify`。
- worker 通常 10–20 分钟一轮；astra 2–6 分钟；全量套件 ~13 分钟；`closure check --milestone M6` ~2 分钟。
- **能并行就并行**：worker 在跑时跑全量套件（两者都只读工作区，除 worker 自己改文件——所以全量最好在 worker 落盘后再跑，或明确它只改 `tests/`）。
- 收结果后**立刻**发起 astra review，别写好 report 再回头补；评审没过就派 r2，r2 只让改评审点到的地方。
- 每次派工都在 `dispatch/<任务>/` 下落盘：`prompt.md`、`console.log`、`codex-worker.md`、`run/NN-*.out`、`codex-rN.md`、`review-task-rN.md`、`report.md`。这些是下一棒和操作员复核的唯一凭据。

### 4.3 一轮的完整闭环（照抄）

1. 复现红项 → 定位到"根因几条"，写进 prompt（不要写"把测试修绿"，写"这条断言为什么过时、改成什么更强的东西"）。
2. 派 worker（§5.1），合同里写清：允许改哪些文件、禁止改哪些、证据落盘要求、review 期望。
3. worker 回来 → 你**自己复跑**它的证据命令（不要信 report 里的数字）。
4. 你发 astra review（§5.2）→ P0/P1/P2 全修 → 复审到 pass。
5. 跑全量套件 + 五道门 → 绿了才提交（§5.5）；红灯就派下一轮，别改断言凑绿。
6. 更新 `docs/TODO.md` 的对应段落（结案/新债），再提交。

---

## 5. 派工与评审操作手册（最关键的一节）

### 5.1 派 codex worker

```powershell
cd <仓库根>
Get-Content -Raw dispatch\C9-A\prompt.md | codex exec -m gpt-6.2-sol -c model_reasoning_effort="high" -s workspace-write -C <仓库根> -o dispatch\C9-A\codex-worker.md - 2>&1 | Tee-Object -FilePath dispatch\C9-A\console.log | Select-Object -Last 3
```

- 跑成 **managed background job**（工具参数 `run_in_background: true`），拿 job id，不要阻塞。
- 模型固定 `gpt-6.2-sol`、effort `high`、`-s workspace-write`、`-C <仓库根>`；`-` 表示 prompt 从 stdin 读。
- 输出 `codex-worker.md` 是 worker 的最终回话（多半以 `STATUS: done|blocked` 结尾）。
- 出现 "Model metadata for gpt-6.2-sol not found" 是**无害警告**，不用换模型。

**prompt 合同必须包含**（模板见 `dispatch/C9-A/prompt.md`）：
- 背景与已复现的根因（附证据命令）；
- **只许改**的文件清单 和 **不许改**的清单（`src/` 是否可改要明说）；
- 不写 Git、不跑全量 `discover`、不嵌套 codex（评审除外）；
- 每条修复留 `dispatch/<任务>/run/NN-*.out`（命令 + 退出码 + 关键输出）；
- 自评审：写 `review-task-rN.md`，然后跑 astra（它会失败，见 5.4——失败后停下，别重试超过两次）；
- `report.md` 只在评审落盘后写，末尾 `STATUS: done|blocked` + 卡点。

### 5.2 发 astra review

```powershell
Get-Content -Raw dispatch\C9-A\review-task-r1.md | codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch\C9-A\codex-r1.md - 2>&1 | Tee-Object -FilePath dispatch\C9-A\console-review-r1.log | Select-Object -Last 3
```

- 模型 `gpt-6.2-astra`，`read-only`，输出 `codex-rN.md`；结论自己读（P0/P1/P2 或 pass）。
- review-task 要**主动请它挑"断言被弱化/门禁被放宽"**，否则它容易只看表面。
- 评审绑定字节：如果评审后又改了产物，**必须重评**（C8 里出现过"一字之差"重评一次的先例）。
- 复审只让它看"上轮问题 + 本轮 diff"，避免它重新发散。

### 5.3 证据与验收

- worker 的 `run/*.out` 只证明"它跑过"；**你要自己复跑**关键命令，再写进自己的结论。
- 全量套件由**你**跑，不交给 worker（会超时/挂死）：
  ```powershell
  python -m unittest discover -s tests -t . 2>&1 | Tee-Object -FilePath dispatch\<任务>\run\NN-full-suite.out
  ```
  全量约 13 分钟；`OK (skipped=2)` 是基线。若 wrapper 报 `[exit code: 1]` 但输出是 `OK`，多半是 pwsh 的 stderr 重定向，**以 unittest 自己的结论为准**。

### 5.4 已知失败模式

- **worker 里嵌套 `codex exec` 一定失败**：`Access denied (os error 5)`，因为沙箱不允许它再起子进程。所以评审永远由你在外层发。worker 的 prompt 里要写明"被拒就停，把命令记进 `blocked.md`"。
- astra 有时会以 `pass` 收尾但正文指出一个小洞——**全文读**，别只看最后一行。
- `codex exec` 长时间无输出是正常的（它先思考再落盘）；用 `console.log` 的大小增长判断是否还活着。

### 5.5 提交

```powershell
$msg = @"
<中文提交信息，一行标题 + 空行 + 要点>
"@
[IO.File]::WriteAllText("$env:TEMP\msg.txt", $msg, (New-Object Text.UTF8Encoding($false)))
git add <精确文件...>
git commit -F "$env:TEMP\msg.txt"
git log --oneline -3; git status --short
```

- **必须用 UTF8 无 BOM**（`git commit -m` 走 PowerShell 也会带 BOM，产生 `﻿` 前缀）。
- 只 `git add` 本任务精确文件；`dispatch/DRW-0019/**` 永不 stage。
- 提交前必须：五道门 0 + 全量绿 + （如动文档版本）评审记录与账本一致。
- 提交后更新 `docs/TODO.md` 对应段落（结案就写结案，留债就写 owner/到期）。

---

## 6. 授权与红线

**操作员已授权（可直接做）**：
- 派 codex worker / astra reviewer，按上面的固定命令；
- 签图纸、里程碑、ARCH 等文档（"我一次性授权你可以签图纸、里程碑、架构等文档"）；
- 在验证通过后提交、更新 TODO/交接文档。

**必须先问操作员**：
- 放宽/删除任何门禁或测试断言（除非是"陈旧前提改强"，且 astra 判 pass）；
- 延期任何已登记债务的到期日、扩大范围、新增 REQ；
- 重启 DSH、切模型/供应商、动账本历史事件；
- 任何会给已收口图强行升 revision 的操作（要 reopen 预算，REQ-39）。

**硬红线**：
- 不写生产代码；不改 `ledger/`、`prd/`、`arch/ARCH-0001.md`、`reviews/`、`milestones/`、`drawings/` 的机器块（只能走工具）；
- 不写 Git 历史（不 reset/checkout/clean/rebase）；
- 不伪造事件（缺 `task.dispatched` 就如实缺着，别补）；
- 图纸机器块只有校验器能写；`review` 记录必须钉产物 sha256。

---

## 7. 验收电池（接手第一轮就跑一遍，别信本文）

```powershell
cd <仓库根>
$env:PYTHONPATH=".;src"
$py="{python}"
& $py -m codist.prd check prd/PRD-0001.md
& $py -m codist.arch check arch/ARCH-0001.md
& $py -m codist.milestones check docs/MILESTONES.draft.md
& $py -m codist.impact check
& $py -m codist.plan --check
& $py -m codist.review_debt check
& $py -m codist.ledger verify --full
& $py -m codist.drawing check drawings/DRW-0016.md --stage full
& $py -m codist.prd_revision scan --root .
& $py -m codist.closure check --milestone M7 --json      # 预期 code 2 + 97 gaps（M7 在施工）
& $py -m unittest discover -s tests -t .                # 预期 OK (skipped=2)，约 13 分钟
```

预期：前 9 条全 0（`scan` 输出 `pass` + 一行 DRW-0007 historical），M7 报 97 gaps，全量绿。

---

## 8. 已知坑（省你一轮返工）

- **PowerShell**：here-string `@"..."@` 后面别直接接 `|`；`@` 和内联 python 的引号容易冲突——要把 python 存成临时 `.py` 再跑。
- **控制台中文乱码**是代码页问题，不代表文件坏；用 `read` 工具或 `-Encoding utf8` 读。
- **BOM**：`Set-Content`/`git commit -m` 会带 BOM，统一用 `[IO.File]::WriteAllText(..., UTF8Encoding($false))`。
- **行数棘轮**用 `splitlines()` 计数；`Get-Content | Measure-Object -Line` 结果不同，别用。
- **`arch check` 要位置参数**：`python -m codist.arch check arch/ARCH-0001.md`（漏了会 usage error）。
- **registry 重建**：ARCH 注册后 `python -m codist.arch rebuild`；图纸注册后 `python -m codist.drawing registry rebuild`；`--check` 只校验。
- **里程碑占位记录**必须用 `review_placeholder.make_placeholder(...)` 生成（含 `plan_document` 的 digest），手写 `prompt` 会被 `E_PLACEHOLDER_SHAPE` 拒。
- **ARCH 改版三件套**：产物 → `review_checks` 绑 `artifact.sha256` → `arch register`；改完一个字要重评重注册。
- **impact**：`impact record` 要求 affected 集合与证据一致；`E_IMPACT_PRD_FLOOR` 只放宽不收紧；改 `layers`/`modules` 必须点名里程碑。

---

## 9. 第一轮任务（不派工）

1. 读：本文 → `docs/TODO.md` 的「C8 进度 / C9 收口」两段 → `dispatch/C9-A/report.md` → `dispatch/C8-D/report.md`。
2. 跑 §7 验收电池，记录与本文不符的地方。
3. 向操作员回报一份**理解清单**，至少包含：
   - 我理解的现状三行（版本/门禁/测试）；
   - 7 条债里哪条真逾期、哪条卡版本节奏；
   - 我建议的顺序（④→①→②→③）与理由；
   - 我打算怎么派工与评审（命令、模型、证据、review 由我发）；
   - 我与本文/操作员不一致或不确定的点（**列出来问**，不要猜）。
4. 等操作员确认理解无误，再开第一轮派工。
