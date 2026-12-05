# 独立评审任务：DRW-0057 / T03 r3（AC-223 到期债逐条对账——先绑定，再执行）

## 评审角色与边界（必须遵守）
- **只读评审**：只读仓库文件（含 `git --no-replace-objects show` 等只读命令），**不得修改任何文件，不得运行测试套件或子进程收口命令**（会挂死或越界）。
- 结论首行必须给出 `VERDICT: pass` 或 `VERDICT: fail`，次行给出 `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`。
- 发现任何 P0/P1/P2 问题必须逐条给出 `文件:行号` 与可复现的变异/漏洞路径；不要因为自述通过就放行。

## 本轮写集与行数核对
请核对以下文件的实际内容与精确行数（以及确认 `src/codist/plan_inputs.py` 未改、仍 230 行）：
1. `src/codist/closure_debt.py`（实测 430 行，上限 ≤ 450；同时因账本 `seq 1583` 的 `from=430 > anchor=400` 被 `arch_headroom` 跳过，`arch check` 实际只认 `seq 1559` 的 430 行，故严控在 430 行）
2. `tests/test_m10_debt.py`（实测 649 行，上限 ≤ 650）
3. `docs/M10A-debt-reconciliation.md`（57 行）
4. 未触碰：`src/codist/plan_inputs.py`、`ledger/`、`prd/`、`drawings/`、`arch/`、`reviews/`、`docs/closure/**`、`src/codist/evidence_waiver.py`、`src/codist/closure.py` 及其他测试。

## 必读对照材料
- `dispatch/DRW-0057/T03/investigation.md`（`R3-SCOPE` 与 `MUTATION-TESTS`）
- `dispatch/DRW-0057/T03/astra-r2.md`（上一轮 fail 的 1 P0 + 4 P1 + 1 P2）
- `src/codist/closure_debt.py`、`tests/test_m10_debt.py`、`docs/M10A-debt-reconciliation.md`
- `src/codist/closure_model.py`（`case_and_manual_policy`）、`src/codist/prd_contract_baseline.py`、`src/codist/drawing_task.py`（`machine_cmd_verdict`）、`src/codist/closure.py`（`_run_command`）、`src/codist/evidence_waiver.py`、`src/codist/gate_adjudication.py`

## 核心审计问题：凭证是真核过还是自证？
请逐条核对以下每一项，确认生产代码与测试均已真正关闭对应漏洞而非"自洽材料销账"：

### A. AC-223 四条判据（C-10…C-13）
1. **AC-223/c1（C-10）`test_prd_check_green_at_close`**：
   - 指定收口日真实执行 `prd check --now`；未清时 `E_PRD_BASELINE_OVERDUE` 退 2；修完后 `prd_check_exit == 0` 且 AC-07 经现场复核 `cleared`；缺任一必需原表（`prd`/`layers`/`clock`/`ratchet`）报 `E_FIELD_MISSING` 并拒。
2. **AC-223/c2（C-11）`test_each_due_debt_disposed`**：
   - 独立枚举 8 类普通债与 46 条历史占位；逐笔撤件均点名报缺；篡改收据字节报哈希不符；改历史占位报 `REQ-187`；冻结与活表含同一非法日期 `2026-02-30` 时不靠漂移遮挡，精确命中该占位键的日期错误。
   - 三种凭证是否真核过而非自证：
     - `cleared`：先绑定再执行；自造收据+原件+`review.received`+`task.accepted` 在缺陷未修或无独立现场绑定时仍 `blocked`（出口 `2`）；仅 PRD 契约债与已注册非空洞 `run_debt` 命令可经现场复核清偿，报告写入本次实测依据（债键、制品 pin、规则/命令、日期、退出码、摘要）。
     - `waived`（REQ-185）：经 `waive_decision` 消费已核验 `evidence.waived`（`seq` 唯一、`used_events` 防复用）+ 宿主复跑 + `evidence_waiver.decide`；拒绝 `review.waived`、未登记事件及坏 schema。
     - `adjudicated`（REQ-188）：消费已核验 `finding.adjudicated@2`（`seq` 唯一、`used_events` 防复用）+ `_live_artifact_hash` 读盘核哈希 + `gate_adjudication.decide_debt`（含 `_gate_binding`/`check_debt_binding`）并单列保留原 finding；拒绝旧版 v1、跨对象、错码/错哈希及坏 schema。
3. **AC-223/c3（C-12）`test_batch_due_shift_rejected`**：
   - 对照不可替换的 Git 冻结原状拒绝 `layers`/`clock`/`capability` 批量改期，即使改后日期未到，且逐键点名报 `"不得顺延或批量改期"`。
4. **AC-223/c4（C-13）`test_four_urgent_debts_require_separate_settlement`**：
   - `AC-40/AC-43/AC-46/AC-47` 独立分列；未修时自造收据连 `disposition_status` 也不能为 `cleared`；即使四笔均经真实 PRD 修复测得 `disposition_status == "cleared"`，因账本尚无单笔操作员授权事件契约，四笔 `status` 与总出口仍必须 `blocked` / `2`；缺授权/缺处置/缺字段/复用授权/普通裁决均逐笔拒。

### B. 上轮 `astra-r2.md` 全部 6 条 Finding 与 `MUTATION-TESTS` 逐条核销
1. **[r2 P0 / MUTATION-1]** 自造材料不销账：`self.clear` 造全套哈希与双角色事件，目标缺陷仍在时该键 `blocked`、总出口 `2`。
2. **[r2 P1-1 / PRODUCER-CONSUMER]** 删除伪 `task.accepted`/`review.received`/`cause_seq` 受理链，改为现场绑定+只读复核，不再错消费督导受理事件。
3. **[MUTATION-2]** 同一笔 PRD 债真红→真绿：`AC-07` 只修隔壁 AC、只删基线行、删掉 AC、改盘不注册新 PRD 四种捷径均红；真实修复+注册合法 pin+移出基线后仅 `AC-07` 变 `cleared` 且报告带实测依据。
4. **[MUTATION-3]** 空洞命令不销账：原 `--help` 或处置另指必退 0 命令均报缺有效检查绑定且绝不执行 `closure._run_command`；已注册非空洞命令消费 `closure._run_command(run, root, state)` 内存返回值并输出 6 要素；`actual_exit=None`（超时）、非零、`self_skipped`、`isolation_violation` 均拒。
5. **[r2 P1-2 / MUTATION-5]** 从 `_disposition` 入口打 `_gate_binding`：内存 `@2` 事件首次使用、同对象同版、`gate_wrong`、证据哈希正确、磁盘图纸存在；只改门禁码、只改制品哈希均在 `_disposition` 抛 `"REQ-188 裁决与原债的制品/版本/哈希或门禁码不符"`；另测 `used_events` 复用拒绝。
6. **[r2 P1-3 / MUTATION-4]** 锁生产锚不替换常量：`ProductionAnchorTest` 独立类不打 `FROZEN_REV` 补丁，断言完整 SHA、真实调用 `_frozen(REPO_ROOT)` 断言 `PRD-0001 rev48` + pin 哈希 + 46 条历史占位；另建临时仓用 `git replace` 验证 `--no-replace-objects` 生效；保留对象缺失不回退活表反例。
7. **[r2 P1-4 / MUTATION-6]** 出口映射与业务可达性分开测：`test_main_exit_code_mapping` 单测给已算好绿报告返回 `0`、阻断报告返回 `2`；仓库内不存在任何伪造四笔急债全绿或 mock 账本三态全绿的伪端到端正例。
8. **[r2 P2 / MUTATION-7]** 历史占位非法日期在冻结提交与活表同为 `2026-02-30`（且冻结严格 46 条占位），无 REQ-187 漂移遮挡，精确断言该占位键日期错误。
9. **只读性与时区纪律**：`closure_debt` 不改仓内文件/账本，子进程隔离临时目录在 `finally` 清理；日期断言显式带偏移，无 `date.today()`。

## 期望输出格式
1. `VERDICT: pass|fail`
2. `COUNTS: P0=... P1=... P2=... P3=...`
3. `FINDINGS`（若无写 `none`）
4. `VERIFICATION-AUDIT`（逐条核对：AC-223 c1..c4、r2 六条 finding、三种凭证是否真核过、只读性、行数与越界检查）
