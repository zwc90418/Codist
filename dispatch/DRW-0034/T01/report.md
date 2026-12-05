# DRW-0034/T01 施工报告（Dispatch `D-805a956366b344e79a982a04eba782a0` / Run `af81aecd83c84ccfa1cb88c959d2f8fb`）

## 1. 结论摘要与终态

- **终态**：**`READY_TO_ACCEPT`**（全部 7 条注册门禁按预期通过、架构检查零发现、第 2 轮 delta 评审 `pass-with-notes` 且所有发现 `P0=0 / P1=0 / open P2=0 / P3=0` 全部核销，本报告落盘即收尾）。
- **核心修正**：
  - 复跑 `C-03`–`C-07` 时捕获到上一轮 `worker._round_report` 的两处兼容/边界缺陷（同 `at` 下未比较 `rubric.lenses.round` 导致 `test_p2_debt_gate` 失败；同轮带时点派发报告与无时点自动报告共存时误判不可比较导致 `test_supervisor_wake` 22 项失败），以及第 1 轮 baseline 评审指出的 `F-01`（`task.diff` 误混入未提交的 DRW-0028 `_prepare` hunk）、`F-02`（淘汰旧轮无时点报告后未重评剩余候选 `at`）与 `F-03`（同轮特例未校验派发目标名与自动报告名身份）。
  - 以上问题均已在写集内修复并经全量门禁与第 2 轮 delta 评审闭环核销；`worker._round_report` 在本派发多轮记录中已直接选中 `reviews/D-805a956366b344e79a982a04eba782a0-r2.json`。

---

## 2. 交付文件与实测行数

| 文件 | 改动前 | 实测行数 | 约束 | 状态 |
|---|---:|---:|---|---|
| `src/codist/worker.py` | `386` | **`400`** | `<= 400` | 达标 |
| `tests/test_worker_report_order.py` | `0`（新建） | **`244`** | `<= 400` | 达标 |

- `src/codist/worker.py`：`_round_report` 收集同派发同任务全部合格 `@2` 报告（合格条件原样保留），依次按带时区 ISO-8601 `at`、`rubric.lenses.round`、淘汰旧轮后重评 `at`、以及 `<dispatch_id>`/`<dispatch_id>-rN` 轮次后缀排序；同轮下仅当规范派发目标 `worker_notifier.report_destination(dispatch_id)`（带时区 `at`）与 `reviews/RV-code-[0-9a-f]{12}.json`（无时点）共存时返回规范派发目标；其余无法比较情形一律抛 `WorkerError(BLOCK_WORKER_CONTEXT)`，`_release_evidence` 失败关闭。
- `tests/test_worker_report_order.py`：三条主用例覆盖多轮取最新（含跨时区）、单份照旧（含不合格忽略）、同时点按轮次与后缀（含 `-r10 > -r2`、`rubric.lenses.round`、淘汰无时点旧轮后重评 `at`、同轮规范派发名 vs 自动名），以及多类不可比较场景（含 `manual-r7.json`/`notes.json` 非规范名反例与 `_release_evidence` 失败关闭）。

---

## 3. 七条注册门、`codist.arch check` 与补充回归证据

已写入 `run/workers/af81aecd83c84ccfa1cb88c959d2f8fb/gate-results.json` 并通过 `worker_receipt.gate_receipts` 校验（7/7）；历史红证 `dispatch/DRW-0034/T01/run/01-C-01.out` 原样保留未改写（修改时间早于 `src/codist/worker.py`）。

| 门禁 | 证据文件 | 退出码 | 预期 | SHA-256 | 说明 |
|---|---|---:|---:|---|---|
| `C-01` | `run/01-C-01.out` | `1` | `1` | `106fb46748a9bf1c5e5eb8902cac4da3853d468ee15272891f25978b2731ee71` | 历史红证（原样保留，早于 `worker.py` 修改时间）：修前 `test_latest_round_wins` 抛 `AssertionError` |
| `C-02` | `run/02-C-02.out` | `0` | `0` | `aba35799f81b973666b4f104f5c4689dcc7c1903e71a1c0c3d032e520480ba46` | `tests.test_worker_report_order` 3/3 OK |
| `C-03` | `run/03-C-03.out` | `0` | `0` | `3c1719a5b3d78c5a254f623c1e97d09bbdf239c95a7bdce1be76780e428cb779` | AC-200/c1 1/1 OK |
| `C-04` | `run/04-C-04.out` | `0` | `0` | `5ac373647dd4d5083113e174609f6808ac5f3d4e967f87d34bfbe3101614791a` | AC-200/c2 1/1 OK |
| `C-05` | `run/05-C-05.out` | `0` | `0` | `8ebab65ab83dad6495cae36bc66a9c13a231db1198a75101a37330c0e5fe7888` | AC-200/c3 1/1 OK |
| `C-06` | `run/06-C-06.out` | `0` | `0` | `bb383e638c24ca42314230a2b9a10ec9acf096cf0362270a5b474c3525802b4e` | AC-200/c4 1/1 OK |
| `C-07` | `run/07-C-07.out` | `0` | `0` | `2ab1dedf277d2032dee704d98bfd3378f29206706513a9c1ca92f41d6c48a02c` | 专项离线回归 130/130 OK |
| `arch check` | `run/08-arch-check.out` | `0` | `0` | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` | `findings: []`（仅既有 `W_ARCH_BUDGET_UNCALIBRATED` warn） |
| `worker extra` | `run/09-worker-extra.out` | `0` | `0` | `fd67991e155ebfdc5305b9b27f375b85247b820c150d2e0dc32b809d6eb59f57` | `test_worker_entry` + `test_worker_contract` 209 OK（skipped=1） |

---

## 4. 代码评审记录

| 轮次 | 记录路径 | `mode` | 时点 | 开放计数（P0/P1/P2/P3） | 结论 | SHA-256 |
|---|---|---|---|---|---|---|
| R1 | `reviews/D-805a956366b344e79a982a04eba782a0.json` | `baseline` | `2026-11-27T18:46:28+08:00` | `0 / 2 / 1 / 0` | `fail` | `dc684beed71192c49af509c6d8fb5f280d6f5e282b6583626093b152abbd007e` |
| **R2（放行）** | **`reviews/D-805a956366b344e79a982a04eba782a0-r2.json`** | **`delta`** | **`2026-11-27T18:53:47+08:00`** | **`0 / 0 / 0 / 0`** | **`pass-with-notes`** | **`412faeaf6911056a907ebaf838e0d20384dc3d44c02af5992a454b7f8c890aac`** |

- 通道与复核：`codist.review run`（`custom/gpt-6.2-astra`，`read_only=declared`，`independence_declared=true`），已过 `codist.review check`（`records: ok`）。
- R1 三条发现（`F-01` P1、`F-02` P1、`F-03` P2）在 R2 均已核销为 `resolved`，当前开放 P0/P1/P2/P3 均为 `0`。
- `worker._round_report` 对本派发自动选中最新记录 `reviews/D-805a956366b344e79a982a04eba782a0-r2.json`。

---

## 5. 禁区与边界核对

- 仅改动声明写集 `src/codist/worker.py` 与 `tests/test_worker_report_order.py`；未改动 `tests/support.py`、既有评审记录、账本、图纸、注册表、需求与 ARCH 正文及任何禁改文件。
- 未放宽任何报告合格条件或门禁判据；未启用宿主 Goal / 自循环；未执行任何 Git 写操作。
