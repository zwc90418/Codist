# C10 理解清单（第一轮，未派工）

> 调查时间：2026-11-20 00:15–00:55（Asia/Shanghai）。
> 基线：HEAD `b21669c`（上一棒交接提交），工作区**受跟踪文件 0 改动**；本轮只新建
> `dispatch/C10-KICKOFF/**`（未跟踪），未派 worker、未建会话、未写 Git。
> 证据落盘：`dispatch/C10-KICKOFF/run/01-full-suite.out` ～ `09-portability.out`（含命令与输出）。
> 另：同目录的 `probe_session.py` 创建于 00:15:24，**不是本轮生成**，未改动、未引用。

## 一、我复核到的现状

### 1.1 实测值（全部自己跑过）

| 对象 | 实测 | 与交接是否一致 |
|---|---|---|
| 账本 | **287** 事件；seq286 `arch.registered` rev21，seq287 `milestones.confirmed` rev24；`ledger verify --full` 退出 0 | 一致 |
| PRD | `PRD-0001` **rev34**，152 REQ / 178 AC；`prd check` **退出 0**，但输出 **120 条 warn**（117 `E_PRD_CONTRACT_DEBT` + 3 `E_AC_UNREACHABLE`） | 交接只说“0”，需补一句“0 是 exit code，不是 0 findings” |
| ARCH | `ARCH-0001` **rev21**；机器块 111 模块 = **103 existing + 8 planned**；`arch check` **退出 0**，但输出 **6 条 warn**（5 `W_ARCH_RATCHET_APPROVED` + 1 `W_ARCH_BUDGET_UNCALIBRATED`） | 同上，“五道门 0”指退出码；findings 非 0 |
| 里程碑 | `milestones check` 退出 0；`docs/plan.milestones.json` 11 个里程碑（M1–M9 + M5B + M5C），M7 after M6 | 一致 |
| 影响面 | `impact check` 退出 0，`PRD-0001.rev34__ARCH-0001.rev21` 等级 **minor** | 一致 |
| 计划 | `plan --check` 退出 0（`docs/PROGRESS.md` 与派生一致） | 一致 |
| 评审债 | `review_debt check` 退出 0：25 条，未清 **0** | 一致 |
| 图纸 | `drawings/DRW-*.md` **20 张**；`drawing registry rebuild --check` 退出 0（**129** 条 revision 投影一致）；`DRW-0016 --stage full` = pass | 一致 |
| PRD pin 扫描 | `prd_revision scan --root .` 退出 0：`pass` + 1 条 historical（DRW-0007 rev3 钉 rev17） | 一致 |
| M7 收口 | `closure check --milestone M7 --json` **退出 2**；`gaps=97`；counts：13 REQ / 13 AC / 13 ac_evidence / 45 task_evidence / 67 case_evidence；`appended=false`、`closed=false` | 一致；**未追加事件**，账本仍 287 |
| 全量套件 | **3172 tests，failures=2，skipped=2，752.792s，退出 1** | **不一致：交接写“OK (skipped=2)”，实际是红的** |

### 1.2 与交接文档不一致的地方（逐条）

1. **全量套件当前是红的，不是绿的。这是最重要的偏差。**
   - 两个失败同一根因：`docs/HANDOFF-C10.md` 自己写了 8 处机器绝对路径（`F:\codist`、`C:\Users\cui\...`）。
   - `python -m codist.portability check --all` 退出 2：`清理 8 处，冻结 74 处`，
     8 条 `E_PORT_PATH` 全在 `docs/HANDOFF-C10.md` 的 L11 / L29 / L105 / L106 / L110 / L125 / L191 / L193。
   - 失败用例：`tests.test_portability.PortabilityTest.test_all_is_clean_and_frozen_count_is_not_zero`、
     `tests.test_contract_e2e.EightEntrypointsE2ETest.test_each_entrypoint_exits_expected`（EP-04）。
     后者对 EP-04 只允许三个已知评审记录出现 `E_PORT_PATH`（`tests/test_contract_e2e.py:268-272`），
     HANDOFF 不在白名单里，所以退 2 必定失败。
   - 结论：上一棒的“全绿”是在写交接文档**之前**跑出来的；交接文档提交（`b21669c`）把门打红了。
     在任何提交之前必须先复绿，否则“五道门 0 + 全量绿”的提交前置条件不成立。
2. **`dispatch/C8-D/report.md` 不存在。** `dispatch/C8-D/` 下只有 `commit-message.txt`、`codex-r1/2/3.md`、
   `run/10-full-suite.out` 和一批一次性脚本。我按 `commit-message.txt` 补读了 C8-D 的收口说明
   （其中“已知红 11 项”后来由 C9-A 修掉），并与 `dispatch/C9-A/report.md` 对照。
3. **`prd check` / `arch check` 不是 0 findings。** 见上表：PRD 120 条 warn、ARCH 6 条 warn。
   PRD 的 117 条契约债有 owner=supervisor、due=2026-11-30 / 2026-12-31（未到期，不在 7 条债里）；
   ARCH 的 5 条是“超过登记基线但有足额审批”，正好说明债③的审批通道**已经在用**。
4. **债⑥（DRW-0002 T11 reason）实测已清，不是未清。** 现 `DRW-0002` rev26（账本 seq264）的机器块里
   `T11.declarations.created[0].reason` = “REQ-61/AC-78 的数据来源…”，整块搜不到“REQ-73 的收据”；
   只有 `DRW-0002.md` rev22 的变更说明把旧文案当历史引用了一次。Git 显示是 `e92f21a`（rev25）改的，
   TODO:262 与交接都过期了。
5. **债⑦的“13 条”数量不对。** 实测 `run.cmd` 里**整仓** `unittest discover -s tests -t .` 共 **10 条**
   （DRW-0001 7、DRW-0002 2、DRW-0003 1）；另有 4 条是**限定目录**的 `discover`
   （DRW-0003 2、DRW-0004 2）；DRW-0014 的机器块里 0 条 run.cmd。不是“13 条”，且不止 0001/0002。
6. HEAD 实测是 `b21669c`（交接本身），交接 §1 写的 `051a042` 是交接前的提交——正常，记一笔。
7. 交接的其余数字全部对得上：20 图、287 事件、rev34/rev21、103 existing、393 能力项全有 `claimed_by`、
   ratchet 46 条、两个 allowlist 为空、`review_debt` 0 未清、M7 97 gaps、全量约 12.5 分钟。

## 二、7 条债的核对表

| # | 我实测的现状 | 是否逾期 | 我打算怎么清 | 工作量估计 |
|---|---|---|---|---|
| ① 5 个 service 模块直接读盘 | **属实，共 15 处**：`checklist` 7（L233/334/366/394/624/653/1150）、`drawing_relations` 2（L321/341）、`sources_model` 2（L75/118）、`review_model` 2（L166/311）、`drawing_arch_pin` 2（L91/613）。ARCH L409-412 自认；`docs/closure/M4.json` 是 `closed`。 | **是**（写“M4 收口前”，M4 已收口） | 拆两轮：A=`checklist`+`review_model`（9 处），B=`drawing_relations`+`sources_model`+`drawing_arch_pin`（6 处）。把读盘落到 io 入口（复用 `drawing_readers`/`plan_inputs`，必要时新增 reader）或经 `CheckContext`（`check_context.build()` 已存在，`root=None`）；rev21 已允许 `service → io`。 | 2 次派工 × 1–2 轮，约 1–2 天 + 复审；ARCH rev22 收口 |
| ② ARCH §2.1 编号表停在 rev18 | **属实**：表 67 行、编号 1–67；机器块 103 个 `existing`；**缺 36 行**（`__main__`、`arch_impact`、`clock`、`drawing_inputs`、`plan_inputs`、`review_*` 等，完整清单见 `run/03-debt-facts.out`）。§2.1 标题与 rev21 变更说明都自认。 | 未到期（“下一版 ARCH”，即 rev22） | 以机器块为权威补 36 行（组件/层/现状债），与 ① 的最终归层一起定稿；走“评审记录 + `arch register`”，不新增 REQ。 | 2–3 小时 + 复审/注册 |
| ③ `D-C8-RATCHET-BASELINE` | **属实**：`arch_ratchet.check_repository` 直接读工作区 `arch/ratchet.json`（`arch_ratchet.py:31`）；`_valid_approval` 只校验 `capability_ref` 是非空字符串（L21-25）；`arch_review.check_ratchet` 只要审批 `lines >= actual` 就给 `W_ARCH_RATCHET_APPROVED`（L286-291），**不核审批来源是否真实**。当前 46 条中 5 条带 approval。 | 未到期（rev23 前） | 二选一或并用：基线绑不可变锚（把已批准行数/基线哈希钉进 ARCH 机器块或账本事件）；`approval.capability_ref` 必须能在账本/评审记录里复核。补“伪 capability_ref 被拒”“同改动抬 lines 被拒”用例；由 rev23 承载。 | ~1 天 + 复审（唯一动 schema 的） |
| ④ `D-C8-NAIVE-CLOCK-STR` | **属实（库边界）**：`closure.check`/`confirm` 用 `datetime.fromisoformat(now).astimezone().date()`（`closure.py:1007`、`:1106`），naive 串会被当本地时间。CLI 已拒：实测 `check --milestone M7 --now 2026-11-20T00:00:00` **退出 3**（`clock_arg` → `is_iso_at` 要求 tz）。库内没有其它 `closure.check/confirm` 调用方。 | 未到期（rev22 前） | 在 `closure` 公共入口统一解析：要么强制带时区，要么明确“无时区按 UTC”并写进 help；补 naive / 带偏移 / `Z` 三组测试。 | 1–2 小时 + 复审 |
| ⑤ 引用依赖边取最新 md 的 handover | **属实，且比“顺手”麻烦**：`drawing_inputs.load_referenced_drawings` 把 `markdown`（当前主 md）交给 `_trusted_handover`（L312、L316-334），只核当前 md 自身注册，**不钉 `ref.revision`**。现存引用里 DRW-0005 的 EP-02/03/04 钉 `DRW-0002@21` 且**没有 `ref.reason`**，依赖边完全靠 DRW-0002 的 handover；而 `drawings/archive/` 里**没有** `DRW-0002.rev21.md`（rev21 内容在 git `10b7f00` 里可找回）。 | **按字面已过**（DRW-0005 rev5 seq116、DRW-0012 rev2 seq270 都晚于 TODO:240）；按风险“尚未显形”（被引用图 handover 还没变） | 先定形态：a) 改成按 `ref.revision` 取 handover（补 `drawings/archive/DRW-0002.rev21.md`，取不到就拒）；b) 保留现语义，只加“引用目标已升版 / handover 变了”的告警并要求重跑引用方。倾向前者，但必须先补归档快照，否则 DRW-0005 的 full check 会红。 | a) 0.5–1 天（含归档与全量回归）；b) 半天 |
| ⑥ DRW-0002 T11 reason 文案 | **已清**：rev26 机器块 reason 已是“REQ-61/AC-78 的数据来源…”，无“REQ-73 的收据”。 | 不成立（欠账已还） | 关掉 TODO:262（把 `[ ]` 改 `[x]` 并写“rev25 已改”），不改图。 | 5 分钟 |
| ⑦ 旧图整仓 discover 证据 | **数量不符**：整仓 `-s tests -t .` 10 条（0001×7、0002×2、0003×1）；限定目录 4 条（0003×2、0004×2）；0014 为 0。 | 无到期（性能，非阻塞） | 不单开轮；哪张图下次升版就顺手换成目标测试模块。 | 2–4 小时（可选） |

> 不算债但需知道：`prd check` 的 117 条 `E_PRD_CONTRACT_DEBT` 是**已登记豁免**
> （owner=supervisor，due=2026-11-30 / 12-31，未到期）；ARCH 46 条规模存量、393 能力项都符合交接口径。

## 三、我建议的顺序与理由

**第 0 步（新增，先于一切）：把交接文档写红的门复绿。**
只改 `docs/HANDOFF-C10.md` 的 8 处绝对路径（改成 `<repo>` / `<python>` 这类占位），
不动 `src/`、`tests/`、门禁与豁免。理由：现在 HEAD 的全量是红的，任何提交都过不了“全量绿”前置；
这不是“顺手修”，而是接手时的基线修复。建议由我（督导）做，因为这是文档且交接授权我更新交接文档；
证据用 `portability check --all`（0 命中）+ 全量套件（约 13 分钟）。

**然后按 ④ → ① → ②（rev22）→ ③（rev23）：**

1. **④ 先关**：最小、卡 ARCH rev22 的节奏；落地后 ARCH rev22 才允许注册。
2. **① 再开（最大）**：两轮派工（A：`checklist`+`review_model`；B：其余三个）。它是唯一逾期的债，
   而且 ② 的补表要等它的最终归层，必须先动。
3. **② 随后并入 rev22**：① 收口后，rev22 同时承载“§2.1 补到 103 行 + ① 的债条目改为已清/给真实到期”。
   这样只评一次、注册一次，避免补表两次。
4. **③ 最后用 rev23**：唯一要动 schema（`ratchet.json` 审批语义）的，单独一轮 + 单独复审。
5. **⑥ 立刻可关**（TODO 一行）；**⑦** 不单开轮；**⑤** 等操作员定形态后再排（它牵涉归档快照和
   DRW-0005 的既有注册，不适合“顺手”）。

**关于 M7 的优先级**：交接默认“先清债”。但 M7 有 97 条 gap、已施工中；如果操作员希望优先推 M7，
我建议把 ④ 和 ① 作为“与 M7 并行的清债轨”，而不是先停下来把 7 条债全清完。这一点列进疑问。

## 四、我打算怎么派工与评审（具体命令）

### 4.1 第 0 步（复绿）由我自己做

- 改 `docs/HANDOFF-C10.md` 的 8 行路径；改完跑：
  - `python -m codist.portability check --all`（期望退出 0）
  - `python -m unittest discover -s tests -t .`（期望 3172 OK / 2 skipped）
- 只提交这一个文件；提交信息 UTF-8 无 BOM。文档语义不变，不另发 astra；若操作员要求评审，再补一轮只读评审。

### 4.2 worker（每个任务一份合同）

按交接 §5.1 的 codex 直派（**通道/模型待确认，见疑问 1/2**）：

```powershell
cd F:\codist
Get-Content -Raw dispatch\C10-<任务>\prompt.md | codex exec -m gpt-6.2-sol -c model_reasoning_effort="high" -s workspace-write -C F:\codist -o dispatch\C10-<任务>\codex-worker.md - 2>&1 | Tee-Object -FilePath dispatch\C10-<任务>\console.log | Select-Object -Last 3
```

以 `run_in_background=true` 跑，拿 job id；不阻塞，同时跑门禁/读别的证据。

prompt 合同固定包含：
- 背景 + 已复现根因（带证据命令，不写“把测试修绿”）；
- **只许改**的文件清单、**不许改**的清单（明确 `src/` 可否改、`ledger/prd/arch/drawings/reviews/milestones` 一律不许手改）；
- 不写 Git、不跑全量 `discover`、不嵌套 codex；
- 每条修复留 `dispatch/C10-<任务>/run/NN-*.out`（命令 + 退出码 + 关键输出）；
- `report.md` 只在评审落盘后写，末尾 `STATUS: done|blocked`；
- 自评审会因沙箱失败，失败就停并写 `blocked.md`，不要重试超过两次。

### 4.3 reviewer（由我发，worker 不自己发）

```powershell
cd F:\codist
Get-Content -Raw dispatch\C10-<任务>\review-task-r1.md | codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch\C10-<任务>\codex-r1.md - 2>&1 | Tee-Object -FilePath dispatch\C10-<任务>\console-review-r1.log | Select-Object -Last 3
```

- `review-task-r1.md` 要主动请它挑“断言被弱化 / 门禁被放宽 / 审批来源不可核 / 归档快照缺失”；
- 评审绑定字节：评审后产物再改必须重评；
- `P0/P1/P2` 全修后只让它看“上轮问题 + 本轮 diff”复审到 `pass`。

### 4.4 我自己的验收与提交

1. 复跑 worker 的 `run/*.out` 对应命令（不信 report 里的数字）；
2. 五道门：`prd check` / `arch check` / `milestones check` / `impact check` / `plan --check`；
   再加 `review_debt check`、`ledger verify --full`、`prd_revision scan`；
3. 全量：`python -m unittest discover -s tests -t .`（约 13 分钟；只看 unittest 自己的结论）；
4. 绿了才提交：

```powershell
$msg = @"
<中文标题>

<要点>
"@
[IO.File]::WriteAllText("$env:TEMP\msg.txt", $msg, (New-Object Text.UTF8Encoding($false)))
git add <精确文件...>
git commit -F "$env:TEMP\msg.txt"
git log --oneline -3; git status --short
```

- 只 `git add` 本任务精确文件；`dispatch/DRW-0019/**` 永不 stage；
- 若动 ARCH/图纸版本：评审记录、账本、`arch rebuild` / `drawing registry rebuild` 必须一致。

## 五、疑问与需要操作员/上一棒确认的点（逐条列，别猜）

1. **派工通道到底走哪条？** `AGENTS.md` 写“施工 worker 一律走独立 DSH 会话”
   （`py scripts/dispatch_session.py new/wait`），但 `docs/HANDOFF-C10.md` §5 和 C9-A 的实际证据
   都是 `codex exec` 直派。两者冲突，我需要操作员明确哪一条是当前有效规则。
2. **codex 模型 ID 用哪个？** `HANDOFF-C10.md`、`DISPATCH-TEMPLATE.md:135`、ARCH rev21 评审记录
   都是 `gpt-6.2-sol` / `gpt-6.2-astra`；但 `DISPATCH-TEMPLATE.md:58` 和 `AGENTS.md` 写 `gpt-6-astra`。
   我倾向按更新且已被评审记录使用的 `gpt-6.2-*`，请确认。
3. **交接文档打红门这件事怎么处置？** 我建议按第 0 步由我改 `docs/HANDOFF-C10.md` 的 8 处路径后提交；
   请确认：(a) 授权我改这份文档并提交；(b) 不需要新增 portability 豁免（改文本即可 0 命中）；
   (c) 是否要我先发一轮只读评审再提交。
4. **债⑥ 已清**：确认按“关闭 TODO:262”处理，而不是保留为未清；是否要我在下一次文档提交里一并改 TODO？
5. **债⑦ 口径**：实测是 10 条整仓 + 4 条限定目录（不是 13 条），且 DRW-0004/0014 没有整仓命令。
   确认这条只作为“改图时顺手换目标模块”的长期项，不单开轮。
6. **债⑤ 的到期与修法**：按 TODO 字面，DRW-0005 rev5（seq116）和 DRW-0012 rev2（seq270）已经是
   “引用既有入口的图”，应当算逾期；但交接说“未到期”。请确认按哪种口径记账。另外如果选“钉 revision”：
   我计划从 git `10b7f00` 恢复 `drawings/archive/DRW-0002.rev21.md`（新增一个 `drawings/` 下的受跟踪文件），
   这是否需要单独的图纸/归档授权？会不会触发 REQ-39 的 reopen 预算？
7. **M7 与清债的优先级**：交接默认先清债（④→①→②→③）。但 M7 是施工中的当前里程碑（97 gaps）。
   请确认：先按交接清债，还是 ④/① 与 M7 并行？
8. **债① 的 ARCH 到期文案**：① 清完后 rev22 里要把“到期 M4 收口前”改成什么？
   我倾向直接写“已清零”（而不是再挂一个新到期日），请确认。
9. **`closure check` 没有追加事件**（`appended=false`，账本仍 287）——按红线如实记一笔，无需动作。

## 六、结论：我是否已准备好，等你确认后开第一轮

**结论：理解与复核已完成，但还不能开第一轮。** 需要先解决三件事：

1. **基线是红的**（`docs/HANDOFF-C10.md` 的 8 处绝对路径导致 2 个测试失败）——必须先复绿，
   否则后续任何提交都不满足“五道门 0 + 全量绿”；
2. **派工通道与模型 ID 有冲突**（DSH 会话 vs `codex exec`；`gpt-6.2-*` vs `gpt-6-*`）——需操作员裁定；
3. **债⑤ 的到期口径与修法**、以及 **M7 与清债的优先级**——需操作员/上一棒确认。

拿到这三项确认后，我按“第 0 步复绿 → ④ → ①（两轮）→ ②/rev22 → ③/rev23”开第一轮；
第一轮会从最小的 ④ 开始，并把 ① 作为并行启动项。

等待操作员确认后再开第一轮。

## 七、上一棒答复摘要（2026-11-20 01:0x，追加）

已收到上一棒对 9 条疑问的逐条答复：第 0 步复绿由上一棒负责（`docs/HANDOFF-C10.md` 已改，
`portability check --all` 实测 `清理 0 处` 退出 0，全量复跑中），本轮不提交、不加豁免；
债⑥按已清关 TODO:262；债⑦按实测 10 条整仓 + 4 条限定目录口径、不单开轮；派工=codex exec 直派，
模型 `gpt-6.2-sol` / `gpt-6.2-astra`（待操作员最终点头）；债⑤与 M7/清债优先级待操作员拍板。
本轮到此停住，等下一棒合同。

## 八、状态更新（2026-11-20 00:45，追加）

- 第 0 步复绿已由上一棒完成并提交：`2143625 docs: 修 HANDOFF-C10 的机器路径（portability 8 处）+ 更正债⑥/⑦与门禁口径`；
  当前 `portability check --all` = `清理 0 处，冻结 74 处` 退出 0，工作区干净；上一棒复跑全量
  **3172 tests OK (2 skipped)**（我未重复跑，避免与其复跑撞车）。`docs/HANDOFF-C10.md` 我不再动。
- 交接已更正：债⑥ 按已清、债⑦ 按“整仓 10 + 限定目录 4”、`prd/arch` 的 warn 属预期（“五道门 0”指退出码）。
- 派工通道与模型：`codex exec` 直派，worker `gpt-6.2-sol`、reviewer `gpt-6.2-astra`（操作员最终点头仍待）。
- **仍待操作员拍板**：债⑤ 的修法形态（钉 `ref.revision` + 补归档快照 / 先记账或加告警）、M7 施工与清债是否并行（上一棒建议并行）。
- 本轮按上一棒要求只做了一件可交付物：`dispatch/C10-KICKOFF/draft-D4-prompt.md`（④ 的 worker 合同草稿，含复现配方、两条候选修法六栏代价、证据与 report 格式）。
- 我另在临时夹具根上复现了 ④（证据 `run/10-naive-now-repro.out`）：本机 `+08:00`；
  naive `2026-11-18T20:00:00` 被当本地时间（日期 11-18），按 UTC 解释会是 11-19；无 grant 的夹具上
  `confirm(now=naive)` **退 0 且追加 1 条事件**（0→1），而 CLI 同值退 3——两套语义的缺口已实测钉住。
