# M8 交接书（前任督导 → 接班督导）

交接时间：2026-11-23T01:30+08:00。交接人：负责 M7B 全程值守的督导会话。接班人：你（新 DSH 会话）。

---

## 0. 一句话现状

`M7B` 已正式收口（账本 `milestone.closed` seq=310），全量 3455 tests 全绿，12 道门禁里 **11 道 exit 0**；**唯一红的是 `codist.sources`**——因为刚写完的 M8 需求讨论文档还没有 `coverage.json` 判定。M8 的需求边界已经由操作员拍板并经两轮纠正，**下一步第一件事是给那份文档写判定，不是写代码**。

---

## 1. 这个仓库是什么

`F:\codist` 是**施工链工具仓**（需求 → PRD → 架构 → 里程碑 → 图纸 → 账本 → 督导 → 派工 → 评审 → 收口），**不是产品业务代码仓**。它服务任意主项目；主项目用自己的仓库和 Git。

三条硬规矩必须记住：
1. **一个事实一个权威**：`current_task` 只有督导能写；图纸 JSON 只有校验器能写；状态只从事件流水派生。
2. **worker 只申请、不自裁**：缺口只 `propose(repair | fix-only | continue)` + 理由，不得改图纸、不得自行判断停不停。
3. **异步结果不进同步判据**：收口判据只能是轮内可确证的事实；评审结论归下一 tick。

---

## 2. 当前真实状态（可直接复核）

| 项 | 值 | 复核方式 |
|---|---|---|
| HEAD | `1ed8eea`（M7B 收口闭环） | `git log --oneline -6` |
| M7B | **closed**，`milestone.closed` seq=310，`evidence_digest=b736082c…` | `docs/closure/M7B.json` 的 `status` |
| 全量套件 | 3455 tests / OK (skipped=3) / 1202.5s | `dispatch/M7B/T6C/gates/01-full-suite.out` |
| 12 门禁 | 11 道 0，**`sources check` exit 2**（新文档未判定） | 见 §3 |
| 工作区 | 只有 `drawings/DRW-0016.md` 是**历史脏文件**（不是本轮改动） | `git status` |
| 历史噪音 | `dispatch/C10-*`、`dispatch/DRW-0019/T03/run/*`、`dispatch/FIX-*` 等大量未跟踪文件 | 与本轮无关，**不要提交、不要清理** |

**绝对不要碰**：`prd/**`（除工具写入）、`ledger/current.jsonl` 与 `ledger/HEAD.json`（只许工具写）、`arch/REGISTRY.json` 与 `drawings/REGISTRY.json`（只许工具写）、`drawings/DRW-0016.md`（历史脏文件）、`dispatch/M7B/OPS-LOG.md`（前任督导的日志，可追加不可改写）。

---

## 3. 前任做过什么（M7B 全链，已闭环）

M7B 落地了 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` Rev5 的 T0–T6，核心是「需求变更冲击锥 + 无自锁对齐流」：`debt_due`、`slice_digest`、`impact_cone_inputs`、`impact_cone`、`impact_points`、`alignment` 六个模块从 `planned` 转 `existing`（`ARCH rev28`，`arch register` seq=307）。

收口轮的三个坑与处置（这些经验对 M8 评审直接有用）：

1. **证据超时**：`EVIDENCE_TIMEOUT` 原 30s < `GateLiveness` 实测 68.7s → 4 条缺口；`SUITE_TIMEOUT` 原 600s < 全量实测 1202.5s → 1 条。现为 `120` / `1800`（`src/codist/closure.py:38–41`，注释已区分历史测量与本轮终验）。
2. **自指证据**：图纸把「本里程碑 `closure check`」写成自己的证据 → 永远收不了口。`DRW-0022` rev2 把 C-19 换成非自指单测 `tests.test_gate_decoupling.DebtDue.test_c3`（`drawing amend --reason repair --of 1`，seq=309）。
3. **评审两轮**：收口后派了**唯一一次**独立评审（`disptach/M7B/T6C-REVIEW/astra-r1.md`），得 `P0=0 / P1=2 / P2=1`；两条 P1 被裁定驳回（附仓内 `file:line` 依据，见 `adjudication.md`），P2（注释数字失真）修掉；第二轮回执 `astra-r2.md` 全 0 PASS。**这条经验要沿用：finding 必须先判真伪，不能照单全收。**

顺延债已落 `docs/TODO.md` 的「M8 前瞻与 M7B 顺延债」段：`M8-RATCHET-BASELINE`、`M8-CHANNEL-ADAPTER`、`M8-NEXT-ALIGN`、`M8-SUITE-RUNTIME`、`M7B-DRW0022-PROSE`。

---

## 4. M8 的既定方向（操作员拍板 + 两轮纠正，已成文）

需求源文件：`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（**rev2，今天凌晨按操作员 A1–A5 裁决改定**，共 11 个 `##` 小节）。要点：

- **拍板 1（里程碑对调）**：原 M8 的督导自动 tick（`REQ-08`/`REQ-11`）→ **M9**；M8 变成「Worker 标准工具化 + 架构/代码评审收口 + 四层账本投影 + 统一配置与薄通道适配器（含 `agy`）+ 低代价进度监听与完工通知占位」。**注意这是双向对调**：现行 M9 的「代码三遍评审」（`REQ-12/13/14/16/17`）并入 M8，M9 的旧 scope 作废、要重写。
- **拍板 2**：`max_self_review_rounds` 持久化，默认 `3`，达上限或 `argue` 即停手转交督导。
- **拍板 3**：全局配置 `~/.codist/agents.json`（`CODIST_HOME` 可覆盖），项目内 `.codist/agents.json` 局部覆盖。
- **三条「明确不做」**：不做允许写集（只守禁止写集）、不做四份可写账本真值、不做插件框架/消息总线。
- **A1–A5 纠正（必须照此执行，不要回到旧写法）**：
  1. 老里程碑 REQ **一律不改**（`REQ-47/40/134/19/145/140/141/147/152`），兼容增量全部立新 REQ（草案 `REQ-158…168`）；只有 `REQ-06`(M3)、`REQ-142/143`(M7) 与 `REQ-12/14/17`(现 M9) 原地修订，走 `kind:align` + `retires[]`。
  2. **AC-17 属于 `REQ-11` 督导会话交接，不得退役**。要改的是 `AC-18/19`（三遍）与 `AC-20/21/24/25`（`review.jsonl`），且这四份当前挂在未出图的 M9，**原地改写比删号退役干净**。
  3. 评审题面用 `rubric.lenses`（`review@2` 的**可选题面段**），**不升 `@3`、不改 `coverage` 四面**，45 份既有 `@2` 报告零改动。
  4. `code` 的 `delta` 不建注册表：同一任务本次派发内上一份已落盘报告即前序，`rev=k / mode=delta`（k≥2），`input.materials` 绑 `prior_report` 与 `delta_diff` 的 sha256。
  5. 签名统一为 `codist.review run --type code --artifact dispatch/<图>/<任务>/code-bundle.json`，`--task` 只是便捷定位。

---

## 5. 我实测确认的事实（不要重复踩）

| 事实 | 位置 |
|---|---|
| `rubric` 是 `review@2` 的可选题面段，容器级校验、未知键不拒 → 加 `rubric.lenses` 是 additive | `src/codist/review_schema.py:620–650` |
| `TYPES` 已含 `code`；`MODES` 已含 `baseline/delta` | `src/codist/review_schema.py:48`、`:290` |
| 现行「代码 `mode` 恒为 `baseline`」的表述要改掉 | `src/codist/review_schema.py:340` |
| `review run` 现有签名只有 `--type` + `--artifact`，没有 `--task` | `src/codist/review.py:203–205` |
| `reviews/` 共 119 份 JSON：45 份 `review@2`、9 份 `@1`、6 份 `prd-review@1`、55 份 placeholder；**`review.jsonl` 实际 0 份** | `reviews/` |
| `note(affects_current)` 已实现，`#08` 不用加字段 | `src/codist/flow.py:135` |
| `channel_probe.CHANNELS = {dsh, claude, codex, local}`，读 `worker/<type>.json` → `worker/default.json`；**没有 `agy`/`custom-cli`/`fake`** | `src/codist/channel_probe.py:15`、`:62` |
| `worker/*.md` 现在是 4 行占位 | `worker/{requirements,arch,management,code}.md` |
| `plan.milestones.json`：M8=督导运行时、M9=代码三遍评审；`REQ-12 -> M9`、`REQ-08/11 -> M8` | `docs/plan.milestones.json` |
| `agy` 支持 `--print / --output-format stream-json / --json-schema / --mode plan|accept-edits / --sandbox / --project / --print-timeout` | `agy --help`（实测）|
| `review-reuse.json` 机制在代码里被注明「服务制品评审与 M8 的代码评审」 | `src/codist/review_channel.py:1156` |

---

## 6. 下一步施工顺序（建议，按此推进）

1. **给 `reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md` 写 `coverage.json` 判定**（每个 `#NN#cM` 判 `prd`/`to_prd`/`out_of_scope` 并回指 REQ）。目标：`codist.sources check` exit 0。**这一步现在把仓库卡红了，必须先做。**
2. **PRD rev37**：按 `#11` 的 3 组原地修订 + `REQ-158…168` 新增；注册后 `impact@2` 会重算 PRD×ARCH 影响面；改 `REQ-06`(M3) 与 `REQ-142/143`(M7) 会触发 `kind:align` 对齐任务（这是正常成本，按 `alignment.pending` 走）。
3. **`plan.milestones.json` 里程碑对调**：M8/M9 双向置换 + `requirement_milestone` 全量重映射 + 两个 `scope/from_state/to_state` 重写，走 `codist.milestones` 校验确认。
4. **出 M8 图纸**。建议拆两张：**M8a**=通道适配 + 全局配置 + `codist.worker` 入口 + 进度监听/通知；**M8b**=评审三段改造 + `code-bundle` 报告契约 + 自审上限 + 教学卡/骨架。是否拆由操作员定，别自作主张。
5. 按图纸派 `agy` worker 施工；每轮终验 12 门全 0 再提交；收口前跑一次独立只读评审。

---

## 7. 工具与操作配方（照做，别自己发明）

- **Python**：`C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`，`PYTHONPATH=src`，`PYTHONIOENCODING=utf-8`。
- **派 worker（agy）**：prompt 写在 `dispatch/<任务>/prompt.md`，然后
  ```
  $env:HTTP_PROXY='http://127.0.0.1:7897'; $env:HTTPS_PROXY='http://127.0.0.1:7897'; $env:NO_PROXY='localhost,127.0.0.1'
  Get-Content 'dispatch\<任务>\prompt.md' -Raw -Encoding UTF8 | & 'C:\Users\cui\AppData\Local\agy\bin\agy.exe' --add-dir 'F:\codist' --mode accept-edits --dangerously-skip-permissions --model gemini-4-neon --effort high --output-format json --print-timeout 0 *> 'dispatch\<任务>\console.log'
  ```
  后台跑（`run_in_background`），**判断活着看文件 mtime + 进程 CPU，不要看 token**（agy 走 Gemini 配额、突发式，`console.log` 可能长期 0 字节）。
- **派评审**：一律 `python scripts/review.py --prompt-file <P.md> --out <out.md> --timeout 900 --retries 2`。它关 stdin、把 stdout 落文件、超时杀整棵进程树。**不要手写 `codex exec | ...`**：codex 单次可打 300KB 级 stdout，用管道会假死（T5 的 323KB 事故）。
- **DSH 通道**（需要 worker 具备再派工能力时）：`python scripts/dispatch_session.py new --title T --prompt-file P --workspace-path .`，再 `wait --session-id S --until-file F`。
- **PowerShell 坑**：`Set-Content -Encoding UTF8` 会写 BOM（JSON 解析失败）→ 用 Python 写文件；`Select-Object -First N` 会截断管道并伪造 `$LASTEXITCODE=-1` → 先落文件再读退出码；`Measure-Object -Line` 数行不可靠 → 用 `python -c "print(sum(1 for _ in open(...)))"`。
- **提交**：小提交、只暂存本任务精确文件、不 `reset/checkout/clean`；施工轮期间督导不在同一工作区写 Git。

---

## 8. 反过度工程红线

评审 findings 一律先判真伪再动手。判据：**拿不出仓内反例的低概率加固建议，一律驳回**，记 `rejected-overengineering` 并留 owner 与到期。M7B 期间用这条驳回过：
- 「为 `arch_impact` 每次判门重扫锥内历史版本加缓存」（无耗时实测、账本 300 级）；
- 「X-06 的 assert 恢复成真实 M7B 收口门」（X-06 是 `kind:machine`+`run:C-19` 绑定项，恢复会让声明与命令不一致）；
- 「把 `dispatch/**` 里的本机路径脱敏」（`portability.py:29` 明确排除 `dispatch/`，改归档等于伪造证据）。

---

## 9. 本轮（第一轮）你只做一件事

**读完这本交接书 + §4 的需求文档，然后写 `dispatch/M8/ROUND1-ACK.md` 向我确认你的理解。** 不要改任何代码、不要提交、不要开始写 coverage 判定（那是第二轮以后的事，且要先跟我对齐口径）。

确认件必须回答五个问题：

1. **现状三点**：当前 HEAD、M7B 的账本状态、当前唯一红门禁及其原因。
2. **A1–A5 每条一句话复述**，特别是「哪些老 REQ 不能动」和「AC-17 为什么不能退役」。
3. **M8↔M9 置换**：换完之后 M8 和 M9 各自的 scope 各是什么，`REQ-08/11` 与 `REQ-12/13/14/16/17` 各去哪。
4. **第一步要做什么、为什么现在必须先做它**，以及你打算用什么命令验它变绿。
5. **你在这本交接书里发现的矛盾、缺口或风险**（至少认真找一处；如果真没有，写清你查了哪些地方）。
