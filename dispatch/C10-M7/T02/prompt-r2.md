# C10-M7 · DRW-0020/T02 r2：处理旧 CLI 验收冲突

## 0. 现状

T02 的 `Stage` 9 条、AC-166 四条、T01 回归 144 条已绿；但 `tests.test_dispatch_events.DispatchCliTest` 有三条旧用例仍期望无身份 CLI `codist.flow dispatch --once` 成功。REQ-141 现在要求 operator 直接发起被拒并写 `capability.denied`，所以旧断言必须改为新契约，不能把新权限门放宽回去。

## 1. 必改

只改 `tests/test_dispatch_events.py` 的 `DispatchCliTest`（可新增/改名）：

1. `test_dispatch_once_writes_one_pair_and_is_repeatable`：
   - 改为断言 CLI 被拒：退出 2，stderr 首行/包含 `E_CAPABILITY`，账本没有 `dispatch.requested/ended`；
   - 成功成对 + 幂等重复的覆盖已在 `DispatchOnceTest` 的 `once` 直调用例里，不要删那些；
   - 如需补一条“可信 `dispatch.once` 仍能 recorded/duplicate”，直接调 API，不走 CLI。
2. `test_relative_root_matches_drawing_e2e`：改为同一拒绝断言（相对 root 仍要能走到权限门，而不是路径先坏）。
3. `test_dispatch_failure_has_its_own_exit_code`：改为直接调 `dispatch.once` + fixture spec（可信 API），保留 tier=4 / `BLOCK_AUTH_REQUIRED` 的断言。
4. 可新增一条：CLI 拒绝后账本里有 `capability.denied`（`actor.role=operator`、`attempted_type=dispatch.requested`），且没有 started/ended。
5. 不改 `src/codist/flow.py` 去恢复无身份 CLI；不改 T02 的权限门。

## 2. 验证

- `python -m unittest tests.test_dispatch_events` → 0
- `python -m unittest tests.test_worker_contract.Stage tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs tests.test_skills_inventory tests.test_m6_review` → 0
- 8 条 AC-166 逐条 → 0
- 不跑全量；不跑 `arch check`

证据落 `run/08-r2-*.out`，更新 `receipt.md` r2 段。

## 3. 边界

只改 `tests/test_dispatch_events.py`、T02 receipt；不写 Git/注册/碰图纸账本。末尾 `STATUS: done|blocked`。
