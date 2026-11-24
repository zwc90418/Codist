# F01：干跑门禁假绿（REPAIR-01，最高优先）

<!-- preflight: task=REPAIR-01/F01 order=dispatch/M8/REPAIR-01/F01/order.json stage=build write=src/codist/drawing_relations.py,src/codist/drawing_audit.py,tests/test_drawing_relations.py,tests/change_support.py,tests/test_artifact_closure.py,src/codist/dry_run.py -->
你是施工 worker。按 `dispatch/M8/REPAIR-01/SPEC.md` 的 **F01** 施工。**先读 SPEC。**

## 行数硬约束（先看这条，它决定你怎么改）

`src/codist/drawing_relations.py` 现在 **397 行**，而它**不在棘轮基线里**（rev30 故意没登记）——
**400 是硬限，第 401 行直接 `E_ARCH_RATCHET_NEW`**，而**改 `arch/ratchet.json` 是禁止的**
（没有同时升 ARCH 就是 `E_ARCH_RATCHET /ratchet/baseline`）。所以本单要求 **净行数 ≤ 0**：

- 把"缺口解析 + 处置解析"（`_gaps`、`_dispositions`，以及只服务它们的正则/常量）**整体搬进
  `src/codist/drawing_audit.py`**（现在 280/400，有余量），`drawing_relations.py` 只留调用；
- 搬完再按 R1–R3 加新判据，**最终 `drawing_relations.py` ≤ 397 行**（回执要贴实测行数）；
- `drawing_audit.py` 是既有模块（不许新建 `src/codist/*.py`：新模块没进 ARCH 会让 `arch check` 报
  `E_ARCH_MODULE_UNMAPPED`，而 ARCH 升版排在五件修补**之后**）。

## 缺陷（已由督导复现，你不需要再找一遍根因）

`src/codist/drawing_relations.py` 的干跑门禁在下面两种输入上给 0 finding（假绿）：

1. **缺口在"非缺口标题"下**（`_gaps`，L262–L276）：`# 干跑结论：有缺口` 之后紧跟 `## P1（必须改）`，
   8 条 `1. ...` 全在 `## P1` 里。`_gaps` 只在标题含"缺口"/"gap"时置 `in_gap_section=True`，
   一遇 `## P1` 就置 False，于是 `numbers == []` → 逐条处置判定空转 → **门禁放行**。
   仓里真实发生过：`dispatch/DRW-0024/dry-run.md` 就是这种形状，8 条 P1 + 5 条 P2 被当成 0 缺口。
2. **新鲜度只认版本号**（L349–L354）：`fresh = revN 字样命中 or hash 前缀命中`。只要文本里出现 `rev1`，
   哪怕这是第三次重写的干跑、`drawing_hash` 早已换了两稿，也判"新鲜"。

## 本单裁定（照做，不要自行扩大）

**R1 新鲜度必须绑 hash**：`fresh` 当且仅当干跑文本含当前候选块 `drawing_hash` 的**前 8 位（大小写不敏感）
或全串**。**删掉"仅凭 `revN` 字样放行"的分支**。不满足 → `E_DRY_RUN_OPEN`（沿用既有码，不新造）。
已注册 revision 的幂等重放语义**不变**（`_registered()` 命中时仍不判新鲜度）。

**R2 缺口解析 fail-closed**：小节标题命中 `缺口|gap|P0|P1|P2`（大小写不敏感）时，该小节内的
`N. ...` 列表项都算缺口；结构化记录（`## gaps`，`dry_run.py` 产出）照常解析，且
`No gaps reported by the runner.` 表示"运行器报 0 缺口"，是**合法的 0**（不是漏解析）。

**R3 结论与解析矛盾即红**：文本出现「有缺口」「存在缺口」「未处置」等否定措辞，却解析出 0 个缺口
→ `E_DRY_RUN_OPEN`，message 必须说清是"结论说有缺口，但没有可解析的缺口清单"。

**R4 处置完整性**：沿用现有逐条判定（`_dispositions`：表头含"处置"/`disposition`，编号去重，
处置词含 `_OPEN_WORDS` 即无效）。**不要放宽** `_OPEN_WORDS`。

## 授权写集（越界先 propose）

- `src/codist/drawing_relations.py`（**净 ≤ 0**：搬走解析、只留调用与新判据）
- `src/codist/drawing_audit.py`（接收搬过来的缺口/处置解析，+行数不限但 ≤ 400）
- `tests/test_drawing_relations.py`
- `tests/change_support.py`（只许改 `write_dry_run`，让它写入 `drawing_hash:` 行）
- `tests/test_artifact_closure.py`（只许给它自己手写的那份 dry-run 文本加 `drawing_hash:` 行）

**不许**碰 `dispatch/**`（干跑记录是督导的文件）、`drawings/**`、`ledger/**`、`prd/**`、`arch/**`；
**不许**新建 `src/codist/*.py`。

## 必须的用例（类 `DryRunGate`，追加到 `tests/test_drawing_relations.py`）

1. `test_conclusion_with_gaps_under_p1_heading_is_not_silently_empty`
   —— 就是缺陷 1 的形状（`# 干跑结论：有缺口` + `## P1（必须改）` + 编号项），带正确 hash；
   断言逐条处置缺失时报 `E_DRY_RUN_OPEN`，且报的是**那几个编号**。
2. `test_stale_hash_with_revision_token_only_is_rejected`
   —— 文本只有 `rev1`、无 hash 前缀；断言 `E_DRY_RUN_OPEN`。
3. `test_hash_prefix_of_previous_revision_is_stale`
   —— 文本带的是**上一版**块的 hash 前 8 位；断言 `E_DRY_RUN_OPEN`。
4. `test_no_gap_conclusion_is_accepted`
   —— 无缺口结论 + 正确 hash + 无编号项；断言**无** `E_DRY_RUN_*`。
5. `test_open_word_in_disposition_is_rejected`
   —— 编号项有处置但处置写"待定"/"未处置"；断言 `E_DRY_RUN_OPEN`。
6. `test_structured_record_with_no_gaps_is_accepted`
   —— `drawing_hash: <满串>` + `## gaps` + `No gaps reported by the runner.`；断言无 `E_DRY_RUN_*`。

## 既有用例的红怎么处理（重要）

- `tests/test_drawing_relations.py` 的本地 helper `dry_run(root, block, text)`（L46）现在直接写文本。
  **改 helper**：写入前在文本头注入 `drawing_hash: {drawing_schema.drawing_hash(block)}\n`，
  这样既有用例按新合同继续绿。
- L417 那条 `dry_run(root, block, "# dry-run\n\nrev1\n")` 断言"无 E_DRY_RUN_OPEN"——它固化了缺陷 2。
  改成**不经 helper**、显式断言"只有 revN 没有 hash → E_DRY_RUN_OPEN"，并在回执里点名这条改动。
  这不是放宽断言，是把固化缺陷的用例换成新合同。
- 其余既有用例若因 hash 缺失变红，一律用 helper 补 hash（那是夹具迁移），不许删用例、不许放宽。

## 红→绿证据（回执必须给）

红（修之前）：
```
py -X utf8 -c "import sys;sys.path.insert(0,'src');from codist import drawing_relations as r;print(r._gaps('# 干跑结论：有缺口\n\n## P1（必须改）\n\n1. a\n2. b\n'))"
```
应打印 `[]`（这就是假绿的入口）。

绿：上面这条打印 `[1, 2]`；再跑

```
py -X utf8 -m unittest tests.test_drawing_relations
py -X utf8 -m unittest tests.test_m5b_checks tests.test_artifact_closure tests.test_alignment_flow tests.test_gate_liveness
py -X utf8 -m codist.arch check arch/ARCH-0001.md
```

## 真仓影响必须如实报

F01 会让**既有**干跑记录暴露不合规。请跑并在回执里贴退出码与码名（不要动手改它们）：

```
$env:PYTHONPATH="F:\codist\src"; py -X utf8 -m codist.drawing check drawings/DRW-0024.md --stage full
$env:PYTHONPATH="F:\codist\src"; py -X utf8 -m codist.drawing check drawings/DRW-0023.md --stage full
```

若变红，写清是哪个码、哪个文件、属于"既有记录不合规"，**由督导补记录**。

## 自评审与回执

自评审：`py scripts/review.py --prompt-file <你的评审任务书> --out dispatch/M8/REPAIR-01/F01/review-rN.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2`，P0/P1/P2 清零再写回执。

回执 `dispatch/M8/REPAIR-01/F01/report.md`：结论 → 红证据 → 改动文件与行数 → 绿证据（命令+退出码）→
6 条新用例逐条 → 既有用例迁移清单（文件:行，改了为什么不是放宽）→ 真仓两张 check 的码名 →
自评审轮次与结论 → 未做/不确定项。末行 `STATUS: done` 或 `STATUS: propose`。

## 督导裁定一（消除依赖环：解析器落 `dry_run.py`，不是 `drawing_audit.py`）

R1–R4 都指到同一件事：**`drawing_relations → drawing_audit → drawing_relations` 是生产依赖环**，
延迟导入不消除它（R2 明令禁止环）。我的写集安排有问题，改口如下：

1. **解析器落到 `src/codist/dry_run.py`**（现在 293 行，余量 107）：它本来就 import
   `drawing_parse` / `drawing_schema` / `ledger_store` / `worker_runtime`，**不** import
   `drawing_relations` 或 `drawing_audit`，所以 `drawing_relations → dry_run` 是**单向**。
   干跑记录的**生产者**与**解析者**放同一个模块也符合"一个事实一个权威"。
2. `src/codist/drawing_audit.py` 里**不要**留下解析器，也不许为了它新增对 `drawing_relations` 的引用；
   把它改回 HEAD 的行为（除非你另有在此文件内的合法改动，回执要说明）。
3. `src/codist/drawing_relations.py` 改为从 `dry_run` 导入解析器；**上限仍是 400**（现在 341），
   但**不许**把解析逻辑复制回本文件。
4. **换行按生产者的真实写法切**：`dry_run` 写记录用的是 `\n`，所以解析必须按 `"\n"` 切，
   **不许用 `splitlines()`**——它会在 U+2028 处拆行，把一条合法 JSON 元数据拆坏（R4 的 P1 就是这个）。
5. **结论与处置的边界**（R3 的三条 P2）：
   - 零缺口结论「无缺口，未处置项为 0.」**不许**判红；「存在未处置项 N」（N>0）必须判红；
     `0.5` 也要有拒绝用例（小数不是 0）。
   - `criteria_map` 这类**元数据字符串**里的"有缺口时应拒绝注册""未处置"不许被当成结论；
     按生产者的元数据边界跳过。
   - 补 producer→consumer 用例：用 `dry_run` 真实产出的记录（含 U+2028 元数据、含 0 缺口）证明不误报。

其余不变：R1 的 hash 绑定、R2 的缺口解析 fail-closed、R3 的结论与解析矛盾即红、R4 的处置完整性；
`tests.test_drawing_relations` 与 `test_m5b_checks` / `test_artifact_closure` / `test_alignment_flow` /
`test_gate_liveness` 全绿；`arch check` 无阻塞；不写 Git/账本。自评审 P0/P1/P2 清零再写 `STATUS: done`。
**最后一条聊天消息就是回执本体**。
