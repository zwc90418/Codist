STATUS: blocked

`DRW-0048/T02` · dispatch `D-223f3e4076994c908780acd577cb2d55` · run `973113436ccb48359e6f39ae979877da`

**propose(repair)**：候选实现及 21 图清单已落盘，不能受理。请督导处理增长额度或修订实现边界；之后由操作员授权真实销账，并由获授权督导执行。worker 不授予能力、不改真账本、不改当前任务。

1. **AC-212/c7、C-07/C-08**：账本核验到 seq 1333，清单为 21 个互异且已注册的图，所列里程碑关闭事件可回查，三面扫描无 task/dispatch，本批真实授权为 0、真实历史关图为 0。C-07 失败（0 ≠ 21），C-08 仅此一例失败。夹具不替代实落收据。
2. **R1 / ARCH-0001 rev52**：`check_repository` 对 `drawing.py`（1519→1650，+131）和 `closure.py`（1438→1476，+38）实报 `E_ARCH_RATCHET_GROWTH`。请操作员批准并由督导走既有棘轮登记，或修订图纸以允许保持行限的拆分；worker 未改基线、审批或登记。

授权输入：清单 `dispatch/M9/historical-close/manifest.json` 的实际字节 SHA-256 是 `05004e42c968ae5d1ac97c3dce34bc912a4f343b4de025aac5fda2419f428b09`。由操作员确认后，督导以 `codist.grant record` 绑定这一份清单：`scope.kind=historical_close@1`、`scope.drawing_ids` 取清单全量、`reason` 为含 `manifest_path` 和 `manifest_sha256` 的 JSON 对象。用同一真实 `--capability-ref` 对清单逐项执行 `codist.drawing close --basis historical_pre_ledger`；用 `codist.closure drawing-summary --root .` 和 C-07/C-08 复核，不补任务或派工事件。

候选与证据：`src/codist/drawing.py:1150`、`src/codist/closure.py:150`、`tests/test_m10_close_basis.py:46`；C-01–C-06 均退出 0，相关 99 项回归通过；账本 `verify --full` 退出 0。原始输出、门禁 JSON、预核对及棘轮拒绝均在 `run/workers/973113436ccb48359e6f39ae979877da/`。真实替代链也只读核出 DRW-0044（skip seq 1283、accepted seq 1187），未执行关图。

真实门禁未绿，未请求自评审，未创建 `report.md`，未提交 Git、未声明受理。
