# DRW-0048/T01：统一授权命令 `codist.grant`（record/list/revoke + 四类 scope.kind）

你是本仓施工 worker（codex，`gpt-6.2-sol`，effort high，`-s workspace-write`）。本班职责：只做 **T01**，范围 **REQ-201 / AC-227**；不碰其它任务、不改图纸/账本/PRD/评审、不 Git、不自评审。

## 事实（开工先复核）

- `drawings/DRW-0048.md` 机器块：`drawing_id=DRW-0048`、`revision=1`、`milestone=M10A`、`entry=T01`；T01 交付 `src/codist/grant.py`（新建）、`tests/test_m10_grant.py`（新建）、`src/codist/ledger_shapes.py`（修改）。
- 账本：`PRD-0001 rev51`（`prd.registered` seq 1304）、`ARCH-0001 rev52`（seq 1306）、plan rev35（seq 1307）、`drawing.validated DRW-0048 rev1`（seq 1308）；本任务已于 2026-11-30T00:06:42+08:00 激活（`task.activated` seq 1310，`drawing.activated` seq 1311）。
- `REQ-201` 正文：`prd/PRD-0001.md:2464`；`AC-227` 六条 case：`prd/PRD-0001.md:6808`。T01 的 C-01…C-08 在 `drawings/DRW-0048.md` 的 T01 `steps`/`deliverables`。

## 要做的事

1. **实现 `src/codist/grant.py`**（service，≤400 行）：
   - 三个子命令 `record` / `list` / `revoke`；入口用 `python -m codist.grant …`。
   - 唯一写入口是 `ledger_store.Ledger.append`，事件只允许 `grant.recorded` / `grant.revoked`；写者角色只允许 supervisor。
   - `grant.recorded` 保持四个必填键 `object`/`reason`/`expires_at`/`authorization`，`object` 精确 `kind`/`id`/`revision` 三键；不增事件类型、不改历史必填键。
   - `scope.kind` 闭集：`fastlane@1` / `ratchet_headroom@1` / `historical_close@1` / `evidence_waiver@1`；缺 `capability_ref`（`operator@…`）即拒；未知键/kind 拒。
   - `list` 只读：标记过期（`now >= expires_at`）、撤销状态，并按 kind、时效、目标筛选。
   - `grant.revoked.grant_id` 只取目标 `grant.recorded` 事件 `seq` 的十进制字符串；撤该 seq 只撤一份，即使其它授权复用同一 `authorization` 也不受影响；旧 `authorization`/`cause_seq` 只读兼容，不得据此撤多份。
   - `inbox` 只读。
2. **改 `src/codist/ledger_shapes.py`**（唯一形状表）：
   - 登记并深验三个可选字段：`grant.recorded.scope`（四类 kind 闭集）、`drawing.closed.basis`（三类）、`task.blocked.block_code_table`（显式版本）。
   - 既有必填集、无扩展的历史记录、`ledger_core` 的同步校验行为保持不变；不加宽深验。
3. **新建 `tests/test_m10_grant.py`**（离线，固定时钟，不读墙钟），逐条覆盖 C-01…C-08：
   - C-01 `Grant.test_record_list_revoke`：四种 scope 往返；未知键/kind 拒；旧四键记录可读；inbox 只读。
   - C-02 `Grant.test_expiry_listed_and_allocation_invalid`：未结算分配撤销前通过、撤销后由**真实 REQ-184 读侧**拒绝；另验过期标记与筛选。不能只比 `list` 文案。
   - C-03 `Grant.test_duplicate_grant_conflict`：同对象重复、未撤销 record 的 list 报冲突并给 fix。
   - C-04 `Grant.test_capability_ref_required`：record/revoke 缺合法 `operator@…` capability_ref 即拒，账本零新增事件。
   - C-05 `Grant.test_non_supervisor_rejected_and_list_is_readonly`：非 supervisor 写入拒；`list` 前后账本字节不变。
   - C-06 `Grant.test_revoke_targets_recorded_grant_id`：用被撤 `grant.recorded` 的 seq 十进制字符串作 `grant_id`，只撤该份；拒不存在/非 recorded 的 seq。
   - C-07 整包 `tests.test_m10_grant` 退出 0。
   - C-08 `Grant.test_ledger_rejects_unknown_scope_kind`：从 `ledger_core.validate_payload` 输入未知 `scope.kind`，走实际 `ledger_shapes` 深验，拒绝码 `E_SEGMENT_TAMPERED`。
4. **开工前先确认自己在图内**：
   ```
   set PYTHONPATH=src
   python -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
   ```
   退出 0 才动代码；失败就写 `blocked.md`，不要猜。
5. **收工核对写集**（全仓已有其它未提交项，不许清理/覆盖）：
   ```
   git status --porcelain -- src/codist/grant.py src/codist/ledger_shapes.py tests/test_m10_grant.py
   ```
   只允许出现这三个路径；其它路径出现就停下来写 `blocked.md`。

## 硬规矩（违反任何一条本轮作废）

1. **只在范围内工作**：只写 `src/codist/grant.py`、`src/codist/ledger_shapes.py`、`tests/test_m10_grant.py`；不碰 `drawings/`、`ledger/`、`prd/`、`arch/`、`reviews/`、`reqdiscuss/`、`run/supervisor/`、其它 `src/` 模块；不 Git。
2. **不伪造证据**：不编造命令输出，不手改账本/REGISTRY/图纸机器块，不把没跑的测试写成已跑。
3. **两段式回执（本轮只做 run1）**：
   - run1 完成实现与测试后，**只写 `dispatch/DRW-0048/T01/draft.md`**，首行 `STATUS: draft`；**不许创建 `report.md`**。
   - 督导会在 run1 结束后另起 `gpt-6.2-astra` 只读评审；run2 由督导按 `astra-r1.md` 另派，改完才写 `report.md`（首行 `STATUS: done`）并引用 `astra-r1.md`。
   - 评审未落盘前出现 `report.md` 即流程违规。
4. **不建宿主 Goal**：严禁 `/goal` / Stop-Hook 自循环；写完 `draft.md` 立即收尾回 idle。
5. **不跑全量套件**：只跑本任务证据命令与必要的定向 ledger 用例；不要 `python -m unittest discover`（会与督导复跑抢锁）。
6. **证据落盘**：每条命令保留原始输出到 `dispatch/DRW-0048/T01/run/NN-*.out`（`2>&1`），并在 `draft.md` 给出命令、退出码、输出文件路径；不要手写 `gates.log` 的精确时刻。

## 证据命令（run1 全部要跑，退出码写进 draft.md）

在仓库根、`PYTHONPATH=src` 下：

```bat
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_record_list_revoke -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_expiry_listed_and_allocation_invalid -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_duplicate_grant_conflict -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_capability_ref_required -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_non_supervisor_rejected_and_list_is_readonly -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_revoke_targets_recorded_grant_id -v
python -X utf8 -m unittest tests.test_m10_grant -v
python -X utf8 -m unittest tests.test_m10_grant.Grant.test_ledger_rejects_unknown_scope_kind -v
```

另跑一次定向回归（只读，不改）：

```bat
python -X utf8 -m unittest tests.test_ledger_shapes -v
```

（若该模块名不存在，在 `draft.md` 里注明实际模块名并跑最接近的 ledger_shapes 用例；不要新建无关测试。）

## draft.md 格式（run1 唯一回执）

```
STATUS: draft

## 改动
- 文件:行 → 做了什么

## 证据
| Case | 命令 | 退出码 | 输出文件 |
|---|---|---|---|
| C-01 | ... | 0 | dispatch/DRW-0048/T01/run/01-....out |
...

## 写集
- `git status --porcelain -- <三个路径>` 的原始输出
- 明确没碰的目录与「没 Git」

## 还没做
- run2 待督导按 astra-r1 另派
```

## 禁区提醒

- 不改 `src/codist/supervisor*.py`、`src/codist/worker.py`、`src/codist/drawing.py`、`src/codist/closure.py`、`src/codist/doctor.py`、`src/codist/flow_model.py`、`src/codist/supervisor_judge.py`（那是 T02/T03/T04 的写权）。
- 不放宽 `grant.recorded` 的允许角色；不增事件类型；不改历史必填键。
- 不验收 scope 外 REQ（184 的授权联动只作为 C-02 的读侧断言，不声称 REQ-184 已实现）。
