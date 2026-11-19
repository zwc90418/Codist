# C9-A：剩余红灯的收口（能力基线 + 三条陈旧测试前提）

## 背景

C8-A..D 已落库（`e3f9ec2`、`3d4310e`、`6a01949`、`7068778`、`7408148`），ARCH rev21、里程碑 rev24 已注册，五道门全绿。全量套件剩下的红经督导逐条复现，**根因只有四条**（不是十几条）。你的任务是把这四条真修掉，**不许为了让测试变绿而删断言或改门禁语义**。

环境：解释器 `C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`，先 `$env:PYTHONPATH=".;src"`。仓库里 `dispatch/DRW-0019/T03/run/**` 是别人的未跟踪残渣，**不要动、不要提交**。

## 根因与要求

### R1（2 项红）能力清单 391 → 393

- 新能力：`cli:codist.portability#opt:--now`、`cli:codist.prd#opt:--now`（C8-C 把判定读钟收敛到入口注入时新增的两个 CLI 面）。
- 复现：`python -m unittest tests.test_capability_claim_binding -v` → `393 != 391`、`5 != 3`。
- 修法：在 `docs/capability-baseline.json` 按既有条目形状各加一条：
  `{"capability": "...", "claimed_by": "REQ-84", "due": "<照同类条目写法>", "kind": "cli", "owner": "supervisor"}`。
- 依据：`prd/PRD-0001.rev34.json` 的 REQ-84 原文——「时期是检查输入：today 由上下文注入，检查器不得调用系统时钟；同一输入（含时钟）两次输出必须逐字节相同」。两条 `--now` 就是这条的注入面。先在 PRD 里找有没有更贴的 AC：找到就挂 AC；找不到就挂 REQ-84，并在报告里写清"为什么 REQ 级而不是 AC 级"。
- 同步改 `tests/test_capability_claim_binding.py`：两处 `391` → `393`（含测试名 `test_real_inventory_of_391_...`，名实要一致），并按该文件现有风格补一行"追加来源"注释（C8-C）。

### R2（1 项红）EP-02 的 `historical` 断言是陈旧快照

- 复现：`python -m unittest tests.test_contract_e2e.EightEntrypointsE2ETest.test_first_line_matches_entrypoint`。EP-02（`codist.prd_revision scan`）输出 `pass` + 一行 `historical: 1 张已收口图不追溯 … DRW-0007 rev3 钉 PRD-0001 rev17`。
- 事实：`historical` 是 REQ-37 / A5 D4 **已接受**的判定（commit `21297fc`「已收口图不追溯」）；DRW-0007 rev3 是 M2 收口图，注册时 pin 就是 rev17，`scan --json` 报 historical 且退 0 是正确行为。测试里"所有已收口图都钉最新"只是 rev33 时刻的快照。
- 修法：保留强断言（首行 `pass`、无 `E_PRD_HASH_MISMATCH`），把"historical 段必须不存在"改成"historical 段必须恰好是当前已收口且 pin 为注册时 pin 的图"——现在就是 DRW-0007 那一行。断言到 `drawing_id` / `revision` / 钉住的 PRD rev / 最新 rev，注释引用 REQ-37 与 `21297fc`。
- **不要**为让断言过而去升 DRW-0007 的 revision：改图纸超出你的权限，也违背「已收口图不追溯」。

### R3（1 项红 + M6 收口门）`test_c3_historical_drawing_pin` 的前提行陈旧

- 复现：`python -m unittest tests.test_audit_fixes.UpstreamPin.test_c3_historical_drawing_pin` → 第 1188 行 `assertEqual(drawing_block["prd"]["rev"], latest)` 报 `33 != 34`。
- 这条测试同时是 DRW-0016/T05/C-01（`python -m unittest tests.test_audit_fixes.UpstreamPin`）与 AC-138/c3 的证词，所以 `MilestoneCheckOnCopyTest` 也被它拖成退 2。
- 事实：DRW-0015 rev3 是已注册历史图，pin rev33 下 `python -m codist.drawing check drawings/DRW-0015.md --stage full` 仍退 0；没有任何门要求已收口图随 PRD 升版（`prd_revision scan` 只对"受影响且未处置"报错）。
- 修法：把这条前提改成"当前 pin 是一个已注册 revision 且不早于历史样本"，**保留**本测试真正要证的东西：账本里 rev2 的 `prd.hash` 仍能从事件与 `prd/PRD-0001.rev*.json` 两侧取到、与 `prd_hash(machine)` 相等，且当前图仍退 0。注释说明这是 REQ-37 的历史 pin 语义。
- 改完跑 `python -m unittest tests.test_audit_fixes.UpstreamPin`，再跑 `python -m unittest tests.test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger`（约 2 分钟；它整树拷到 `%TEMP%` 里跑，**不许**对真实树跑不带 `--root` 副本的写命令）。
  - 该测试还断言 `counts = {reqs: 30, acs: 35, task_evidence: 84}`；督导刚实测是 30/35/84，若数字对不上，停下写进报告 propose，别改断言。

### R4（1 项红）OWNERS 测试拿单片投影比全表

- 复现：`python -m unittest tests.test_owner_handover.OwnerHandoverTest.test_materialized_table_matches_the_drawing`。在空临时 root 上 `write_owners(DRW-0002)` 得 32 条，仓库 `OWNERS.json` 33 条，多的一条是 `docs/DRAWING-CODES.md`（现属 DRW-0008/T03）。
- 事实：`OWNERS.json` 是仓库级表（DEC-20，按 path 合并、只增不减），拿单张图去比必然漏掉别的图的条目；测试的前提是"全仓条目都来自 0002"，早就过时了。
- 修法：在临时 root 里按 `ownership.registered_blocks(ROOT)` 的注册顺序逐块调 `write_owners`，再与仓库 `OWNERS.json` 逐字节比；保留 `len(owner_entries(second)) == 32` 与幂等断言。如果这样仍不相等，把差异写进报告 propose，**不要手改 `OWNERS.json`**。

## 硬规矩

1. 只许改：`tests/test_capability_claim_binding.py`、`tests/test_contract_e2e.py`、`tests/test_audit_fixes.py`、`tests/test_owner_handover.py`、`docs/capability-baseline.json`、`dispatch/C9-A/**`。
   **不许改**：`src/**`、`drawings/**`、`ledger/**`、`prd/**`、`arch/**`、`reviews/**`、`milestones/**`、`docs/PROGRESS.md`、`docs/plan.milestones.json`、`OWNERS.json`（工具自身写除外）、`.git` 索引。
   发现必须动这些文件才能修，**停下 propose**，不要自己扩权。
2. 不写 Git（不 add/commit/checkout/stash/clean）；不跑全量 `unittest discover`；不嵌套 codex（下面自评审那一步除外）。
3. 每条修完立刻把证据存到 `dispatch/C9-A/run/NN-*.out`：命令、退出码、关键输出（行数控制在可读范围）。
4. `report.md` 每节写：根因 → 改了什么 → 复现命令 → 改前/改后结果；附 `git diff --stat`（只应出现允许的文件）。

## 自评审（必须做，报告只能在评审落盘后写）

1. 写 `dispatch/C9-A/review-task-r1.md`，把四处改动逐条讲清楚，**主动请评审专挑"断言被弱化"**：哪条断言换成了哪条、为什么新断言更强或至少等价、依据是哪条 REQ/已接受判定。
2. 发起评审：
   `codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/C9-A/codex-r1.md - < dispatch/C9-A/review-task-r1.md`
3. P0/P1/P2 全部修掉后再复审（`codex-r2.md`…），直到结论 pass；评审结论里如果认为某处是"改测试凑绿"，按它的意见改，改不动再 propose。

## 验收命令（全部留 `.out`）

- `python -m unittest tests.test_capability_claim_binding tests.test_contract_e2e tests.test_owner_handover tests.test_audit_fixes tests.test_t12fix2_write_isolation`
- `python -m codist.prd_revision scan --root .`（应仍 `pass` + 恰好一行 historical）
- `python -m codist.drawing check drawings/DRW-0002.md --stage full`（证明你没碰图纸面）
- `python -m codist.drawing check drawings/DRW-0015.md --stage full`

全绿且评审 pass 后再写 `report.md`，末尾给 `STATUS: done` 或 `STATUS: blocked` + 卡点。
