STATUS: blocked

# DRW-0047/T02 施工阻断申请（`propose(repair)` / `propose_pending`）

- **Dispatch ID**: `D-97e23cf40ac94ac0ab701f76ae893b65`
- **Run ID**: `d4b07c8b870d40f79468182127fe67df`
- **Terminal State**: `propose_pending`（已落盘 `run/workers/d4b07c8b870d40f79468182127fe67df/terminal.json`）
- **申请动作**: `propose(repair)` —— 在改动任何一行 T02 代码之前，未改动的现状基线已存在两处**越出 T02 写集/落于只读回归跑道**的既有回归，导致 T02 必过门禁 **C-07、C-08、C-10、C-11** 无法以退出码 0 通过。本轮保持工作树零改动（未改任何源码、测试或禁写路径），交督导裁决修复顺序。

## 一、两处阻断项与精确定位

### 阻断 1：`src/codist/review_channel.py`（T02 写集外）破坏 `tests/test_supervisor_wake.py`（27 项）与只读跑道 `tests/test_p2_debt_gate.py`（5/5 项）

- **卡点对象与规则**：`DRW-0047/T02` 门禁 **C-07、C-08、C-10**（要求 `tests.test_supervisor_wake` 退出 0 且 `D-12` 禁止改动 AC-200 既有四个 case 的断言与结构）与 **C-11**（要求只读回归跑道 `D-14` `tests.test_p2_debt_gate` 零改动退出 0）；源码缺陷在 `src/codist/review_channel.py`（不在 T02 写集内）。
- **根因（由前置 DRW-0047 T01/T03 引入）**：
  1. `src/codist/review_channel.py:373-379`（`probe()`）在 `legacy_config_present(root)` 为真时（存在 `reviewers.json`）优先读取旧版 `reviewers.json`，产物报告中的 `rubric.run_channel.probe.actual_group.kind` 为 `"fixture"`（`("fixture", "offline", "fake-1")`）。
  2. `src/codist/review_channel.py:1063`（`HostReview.__init__`）按 `resolved.review if legacy_config_present(self.root) else resolved_noleg.review` 构造 `self._allowed_groups`。但 `src/codist/agents_config.py:255` 在 `.codist/agents.json` 同时包含 `"review"` 节时**优先返回 `agents.json` 的组**（`review = _legacy_review(root) if include_legacy and not review_groups else dict.fromkeys(REVIEW_TYPES, review_groups)`），而 `tests/review_fakes.py:25` 将 `kind="fixture"` 映射成了 `channel="fake"`。
  3. 当仓库同时存在 `reviewers.json` 与 `.codist/agents.json`（`tests/test_supervisor_wake.py:196-201`、`tests/test_p2_debt_gate.py` 均如此配置）时，`self._allowed_groups["code"]` 为 `{("fake", "offline", "fake-1"), ("fake", "offline", "fake-2")}`，而实际报告的 `actual_group` 为 `("fixture", "offline", "fake-1")`。
  4. `src/codist/review_channel.py:951` 判定 `("fixture", "offline", "fake-1") not in allowed_groups`，返回 `(False, "")`，导致 `HostReview` 把所有合法代码评审一律拒为 `status="failed", reason="malformed_report"`。
- **影响面（零改动基线实测）**：
  - `tests.test_supervisor_wake`：**25 FAIL + 2 ERROR**（共 28 项仅 1 组隔离/纯静态测试通过；含 AC-200/c1 `test_one_action_per_tick_reviewing_chain_zero_new_review_and_supervisor` 等全部 `DirectDispatch` 用例）。其中 2 条 `FileNotFoundError: ... .done.json` 同样源于后台 worker 线程在 `request_host_review` 处因 `malformed_report` 抛 `AssertionError` 而未落盘信封。
  - `tests.test_p2_debt_gate`（只读跑道 `D-14`）：**5/5 FAIL**，全部在 `tests/test_supervisor_wake.py:124` 收到相同的 `reason="malformed_report"`。

### 阻断 2：只读跑道 `tests/test_supervisor_preview.py:407` 与 `src/codist/worker_prompt.py:387`（DRW-0045 改动）失配

- **卡点对象与规则**：`DRW-0047/T02` 门禁 **C-11** 要求只读跑道 `D-13`（`tests/test_supervisor_preview.py`）「一行不改」且退出 0；`must_not` 亦禁止删除或弱化既有断言；`src/codist/worker_prompt.py` 不在 T02 写集且 `src/codist/supervisor_preview.py` 在 `forbidden`。
- **根因**：
  - `src/codist/worker_prompt.py:387`（DRW-0045 宿主评审桥改动）已将 worker 提示词的自评审指引改为 `"Self-review is host-executed (never run review in sandbox or set group/model/rubric/report): 1) write ..."`。
  - `tests/test_supervisor_preview.py:407`（`Preview.test_first_attempt_not_blocked`，AC-201/c2）仍断言旧版字符串：`self.assertIn("Use review run with --dispatch-id <dispatch_id> --self-review-round 1.", preview_after.tasks[0].prompt)`。
- **影响面（零改动基线实测）**：`tests.test_supervisor_preview` 失败 1 项，导致 **C-11** 必以退出码 1 结束。

## 二、零改动基线实测证据（未改任何代码或测试）

| 基线检查 | 命令 | 退出码 | 结果摘要 | 证据文件（本轮 run 目录） | SHA-256 |
|---|---|---:|---|---|---|
| wake 套件 | `py -X utf8 -m unittest tests.test_supervisor_wake` | 1 | `Ran 28 tests`: `FAILED (failures=25, errors=2)`（全因阻断 1） | `run/workers/d4b07c8b870d40f79468182127fe67df/baseline-wake.out` | `27f7918cb8b6785883811f36309bff91757b4895a0930f51ea62b71754f06028` |
| C-11 四只读跑道 | `py -X utf8 -m unittest tests.test_supervisor_preview tests.test_p2_debt_gate tests.test_supervisor_converge tests.test_supervisor_handover` | 1 | `Ran 78 tests`: `FAILED (failures=6)`（preview 1 项阻断 2 + p2_debt_gate 5 项阻断 1；converge 14/14、handover 6/6 全绿） | `run/workers/d4b07c8b870d40f79468182127fe67df/baseline-c11-readonly.out` | `6c81ac0185fafe3324235ae3ebae34b6d589b2249c3789d9cf6811974dfe5f6c` |
| 其余三套目标套件 | `py -X utf8 -m unittest tests.test_supervisor_authority tests.test_supervisor_adhoc tests.test_next` | 0 | `Ran 18 tests`: `OK` | `run/workers/d4b07c8b870d40f79468182127fe67df/baseline-other3.out` | `1f0cdbafd5d782bc54770e8d201ce13806386e66a9b38e3e457cd78e020924e8` |
| C-12 ARCH 检查 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root . --json` | 0 | `findings: []`（仅 `W_ARCH_BUDGET_UNCALIBRATED`） | `run/workers/d4b07c8b870d40f79468182127fe67df/baseline-c12-arch.out` | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |

## 三、建议下一步（供督导裁决）

1. **先开独立 repair / fix-only 任务清掉两处基线回归**（均不在 T02 写集内）：
   - **修阻断 1（`src/codist/review_channel.py:1063`）**：当 `legacy_config_present(self.root)` 为真时，与 `probe()`（`review_channel.py:373-379`）保持同一优先级，按 `agents_config._legacy_review(self.root)`（即 `reviewers.json` 的实际 `kind/provider/model`）构造 `self._allowed_groups`，而不是取被 `.codist/agents.json` 覆盖后的 `resolved.review`。
   - **修阻断 2（`tests/test_supervisor_preview.py:407`）**：将该处断言同步为 DRW-0045 后的宿主评审指引文案（如 `"Self-review is host-executed"` / `"review-request-<round>.json"`），保持其余断言不动。
2. **基线转绿后重派 `DRW-0047/T02`**：本轮未修改任何源码或测试文件，工作树保持整洁，重派后可直接按 T02 原定先红后绿流程（`C-06` → `C-12`）一次收口全部 8 条督导面债。

## 四、纪律核对

- 未修改任何源码文件、测试文件、`forbidden` 路径、账本、图纸、注册确认、评审记录或队列状态。
- 未执行任何 Git 写操作；未发起宿主评审；未创建 `report.md`；未启用宿主 Goal / 自循环。
- 已发布 `run/workers/d4b07c8b870d40f79468182127fe67df/terminal.json`（`terminal_state="propose_pending"`）。
