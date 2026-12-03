已完成 `src/codist/cross_dispatch_prior.py`（只读扫描同任务已验证派发历史与已落盘正式报告、确定性裁定最近报告、双反例硬拒与同轮冲突检测），接下来在 `dispatch.py` 与 `submit.py` 接入薄入口。
已完成 `dispatch.py`（799/≤799）与 `submit.py`（725/≤726）薄接线，且既有回归 63 条全绿；接下来编写离线测试 `tests/test_m10_cross_dispatch.py`。
已完成 `tests/test_m10_cross_dispatch.py`（覆盖 C-06/C-07/C-08 与无前报、跨任务/图纸、未验证/损坏账本、同轮冲突及中间无报告派发边界），接下来跑全套验证命令并记录收据。
已完成全部测试与静态检查（新测试 8/8、既有回归 53/53 与 10/10 均退出 0，`git diff --check` 退出 0），正在写入回执 `dispatch/DRW-0058/T03/report-r1.md`。
**结论**：DRW-0058/T03（REQ-202 / AC-228 跨派发 delta 前报选择与连续性校验）已完成，收据已落盘至 [report-r1.md](file:///F:/codist/dispatch/DRW-0058/T03/report-r1.md)（`STATUS: done`）。

### 交付与行数

| 文件 | 实测 / 上限 | 变更摘要 |
| --- | --- | --- |
| [cross_dispatch_prior.py](file:///F:/codist/src/codist/cross_dispatch_prior.py) | 388 / ≤400 | 新建 service 层单一权威（`select_prior`、`verify_prior_continuity`）：只读扫描同任务已验证派发历史与 `reviews/*.json` 正式报告，按 `(dispatch_seq, round)` 裁定最近报告，硬拒显式更早报告（`E_FIELD_OUT_OF_RANGE`）、跳过中间轮次（`E_REVIEW_RECORD_STALE`）与同轮冲突。 |
| [dispatch.py](file:///F:/codist/src/codist/dispatch.py#L754-L756) | 796 / ≤799（+5） | 暴露薄入口 `select_cross_dispatch_prior`，委托新模块；不改派发事件形状与 `request()`/`once()`。 |
| [submit.py](file:///F:/codist/src/codist/submit.py#L698-L721) | 725 / ≤726（+6） | 暴露薄入口 `verify_cross_dispatch_prior` 并在 `accept_code` 薄调用；不改 code 三栏与 `exits[]` 语义。 |
| [test_m10_cross_dispatch.py](file:///F:/codist/tests/test_m10_cross_dispatch.py) | 407 行 | 新建 `CrossDispatch` 离线套件：覆盖 C-06/C-07/C-08 及无前报、跨任务/图纸隔离、未验证/半截/损坏账本、同轮冲突、中间无报告派发与字节/sha256 不变断言。 |

### 验证结果

- `python -X utf8 -m unittest -v tests.test_m10_cross_dispatch` → 退出 `0`（8/8 OK，含 C-06/C-07/C-08 精确用例名）。
- `python -X utf8 -m unittest tests.test_dispatch_events tests.test_submit_review_report` → 退出 `0`（53/53 OK）。
- `python -X utf8 -m unittest tests.test_code_bundle tests.test_m10_gate_consistency` → 退出 `0`（10/10 OK）。
- `git diff --check -- src/codist/cross_dispatch_prior.py src/codist/dispatch.py src/codist/submit.py tests/test_m10_cross_dispatch.py` → 退出 `0`。
- `python -X utf8 -m codist.arch check arch/ARCH-0001.md` → 退出 `1`（既有红项：`closure_red_receipt` / `gate_pairing_core` 未归层；另见 `E_ARCH_RATCHET_GROWTH` on `src/codist/dispatch.py` 791→796，因账本暂仅预分配了 `submit.py`→726、未补 `dispatch.py` 额度；`cross_dispatch_prior.py` 无越层/循环依赖错，仅施工期 `W_ARCH_PLANNED_MATERIALIZED` 告警）。未 commit、未触碰任何禁区路径。
