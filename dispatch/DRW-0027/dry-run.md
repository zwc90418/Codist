drawing_hash: eb48e239b6fb329a85d32589f22373fd23dbc04e9433c5cc3f315d04dedd6966
at: 2026-11-26T03:12:00+08:00
# 干跑结论：有缺口
## 缺口清单

1. [P1] **`REQ-171` / `AC-197/c2` 有真实实现缺口**：`src/codist/drawing_relations.py` 的 `_check_dry_run` 只校验 64 位 `drawing_hash:` 行与带时区 `at:` 格式，**没有比较 `at:` 与注册时刻**；`dry_run.py` 的 `E_DRY_RUN_LATE` 只在落账后再调 `dry_run.run()` 时生效。PRD 的判据是「`at` 晚于注册时刻即 block」，当前不成立。
2. [P2] **`AC-196/c3` 的命令绑定与实际断言位置不一致**：65534 字节守卫的断言落在 `c2` 用例（`test_agy_false_green_denial_stream_json_and_prompt_guard`）内，而 PRD 把 `c3` 绑到 `test_unsafe_placeholder_and_budget_free_backoff`。这是 PRD 侧的绑定口径问题，**不因它改 PRD、也不改既有测试**。
3. [P2] **交付物无人消费（warn，接受）**：T03 的 `not_consumed`，消费方是 M9 收口批的干跑闸复核。
4. [P2] **评审占位缺失（注册动作本身）**：`E_PLACEHOLDER_MISSING`，注册后落 `reviews/DRW-0027.rev1.placeholder.json`。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环（**改为施工**）：本图 T03 就是补这个缺口的 `build` 任务——先新建 `tests/test_dry_run_timestamp_gate.py` 写出红探针，再让 `_check_dry_run` 在首次注册时比较 `at:` 与注册时刻，晚于即当场拒绝；夹具 `tests/change_support.py::write_dry_run` 的硬写时点同步对齐（不改任何既有断言）。T01/T02 保持 `align` 零改码，只逐字复跑既有 AC 命令。 |
| 2 | 接受为记录，不动 PRD 与既有测试：`c2`/`c3` 的实际断言覆盖了 65534 字节守卫与 auto-denied 两种失败形态，判据本身已被证；**PRD 的 case→命令绑定若与实测不符，属收口批要单独裁的口径问题**，在报告与 REVIEW-DEBT 的理由里留痕。 |
| 3 | 接受为 warn：T03 的集成交付物由收口批消费；本图注册不因它阻断。 |
| 4 | 已闭环：注册流水线同批写占位并登记 `REVIEW-DEBT` 一条（`owner=supervisor`、`due=2026-12-31`）。 |

## 我确认没问题的点

- 这张图**不是施工图**：T01/T02 是 `align`（零改码，只复跑既有 AC 命令），只有 T03 是 `build`，符合「REQ-170/171 早在 M8C 落地」的事实。
- `scope.req_refs=[REQ-170, REQ-171]`、`traces.ac_refs` 覆盖 `AC-196`、`AC-197`；8 条既有 AC 命令逐字保留（`Ran 8 tests OK` 已实测）。
- `architecture.arch` 钉 `ARCH-0001` rev42（`5c93037d…`），与 `arch/REGISTRY.json` 最新一条一致。
- 禁写集含 `prd/ arch/ drawings/ ledger/ reviews/ reqdiscuss/` 与三份治理文件；未自创 ARCH 未登记模块 id（8 个模块全部是 `existing`）。
- `--stage list` 实测：除 `E_PLACEHOLDER_MISSING`（处置 4）与 `W_ARTIFACT_UNUSED_EXEMPT`（处置 3）外，其余检查码全 0。
