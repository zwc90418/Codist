# PRE-M6 · codex 复核 round 2（只读）

第 1 轮结论：`P0=0 P1=2 P2=3`。本轮已按下面处理，请逐条用**文件:行 / 命令 / 结果**复核，
不要只信声明。仍然只读，不改文件、不写 Git、不跑 closure/discover。

## 已修（请重点核）

### P1-1 通道②绕过记录完整性

- `arch_impact._channel_table`：`revert_ok` 现在要求 `not problems and not missing`
  （`state["problems"]` 来自 `level_state` 的形状+证据+回滚核验）。记录被降为 major 时，
  ② 不得替它放行。
- 新测试：`tests/test_milestone_hold.py::ChannelTwoTest::test_channel_two_requires_a_fully_valid_record`
  —— 回滚内容正确、但 `evidence.diff_sha256` 被改 / `decided_by` 为空，两个子例都断言
  `level=major`、`②` 不可用、四个阻塞点全部 `E_IMPACT_HOLD`。
- 请核：`check_hold` 在任何点位都不会用 `verify_revert()` 单点成功覆盖 `problems`。

### P1-2 通道③参照固定在自举对

- 新增 `arch_impact.pair_history()` 与 `arch_impact.held_pair()`：参照对 = 账本历史里
  当前对之前、**绑定了影响记录**的最近一对；没有更早记录才退回 `BOOTSTRAP_PAIR`。
- `evaluate_state` 在 `held is None` 时用 `held_pair(root, events, value, ...)`；
  `check_hold`、`channel_states`、`status` 都走 `evaluate_state`，因此同一参照。
- 请用第 1 轮的内存探针复核：当前 `(22,8)` 单边升 ARCH 到 9，并且 `(22,8)` 有影响记录时，
  `③` 应可用、`check_hold(milestone_close)` 应放行；若没有 `(22,8)` 记录，退回自举对，
  结果必须与 `channel_states` 一致（不能一个说可用、一个挡住）。
- 新测试：`tests/test_milestone_hold.py::ChannelThreeTest::test_channel_three_uses_the_previous_registered_pair`
  —— `(20,5)` 有记录、PRD 单边升到 21（ARCH 仍 5），`③` 可用且 close M1 放行；
  ① 不可用。

### P2-3 W1 主场景未走 closure CLI

- `tests/test_milestone_hold.py` 主场景现在调用
  `closure.main(["confirm", "--milestone", "M1", "--root", str(root)])`，断言退 2、
  stderr 首行 `E_IMPACT_HOLD`。不再直接调 `closure.confirm()`。

### P2-4 W4 先 strip 再校验

- `claims._operator_confirm` 直接对**原始字符串**做 `OPERATOR_CONFIRM.fullmatch`，
  不再 `strip()`；回显的也是原值。
- 反例新增：前导空白、`:` 后带空格、尾随换行；均在 `test_claims_init_reset_gate.py`。

### P2-5 W2 过期出口首行

- `portability.main` 现在**先打印计数行**（`清理 N 处，冻结 M 处`），再打印 finding；
  过期豁免仍然可见且退 2。EP-04 成功出口首行契约未变。

## 请复核的其余面（与第 1 轮相同）

- W2：过期条目不生效、真命中照常报；坏表（JSON/schema/path/reason/due 格式/重复）仍退 3；
  码表 `E_PORT_EXEMPTION_EXPIRED` 与 fix、测试已补；真实 `portability check --all` 退 0。
- W3：8 项在基线、`frozen_at=2026-11-07`、`load_baseline` 只读、332 项棘轮 0、
  三个注入能力逐条 `E_DELIVERABLE_NO_REQ`、`_subcommand_present` 保留。
- W4：无确认/坏格式退 2、stderr 首行 `E_CONFIRM_REQUIRED:`、字节不变、有效确认回显。
- 范围：只改允许路径；`claims.json` sha256 仍
  `875a35f4569fa0e6b762758e4111e0c92cbe62457e6e6a873f71cba22214b457`；
  `git diff --exit-code -- prd arch drawings ledger reviews reqdiscuss` 退 0；账本 189 行。
- 测试改动：是否只属于 (a) 语义变化 (b) 冻结摘要更新 (c) M5 收口导致真实根漂移的夹具；
  `tests/test_next_stage.py` / `tests/test_contract_e2e.py` 的调整是否只钉当前事实、没有放松判据。

## 收据

- `dispatch/PRE-M6/receipts/commands.log`（10 条 W1–W4 验收，全部 exit 0）
- `dispatch/PRE-M6/gates.log`（12 条整轮门禁，全部 exit 0）
- `dispatch/PRE-M6/full-suite.log`（`Ran 2285 tests ... OK`，exit 0）

## 输出格式

```text
P0=n P1=n P2=n
[P0/P1/P2] 判据N：<一句话>
  依据：<文件:行 / 命令 / 结果>
  处置：<需要改什么；P2 可写“不阻塞”>
...
结论：<可交付 / 需修>
```
