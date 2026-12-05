# C10-M7 · DRW-0020/T04：worker 收据契约（REQ-148 / AC-173）

## 定位

只做 `DRW-0020` T04：`codist/worker-receipt@1` 字段闭集、与 `dispatch.requested` 的 `config_digest` 一致、逐字节可复现、缺收据的提交请求被 `require_receipt_for_submit` 拒、时间只抄事件 `at`。

先读 `drawings/DRW-0020.md` §3 T04、§4、§5.3；PRD REQ-148 / AC-173；T03 收据与 `dispatch.requested` 形状。

## 允许改

- `src/codist/worker_receipt.py`（新建：`check_receipt` / `serialize` / `require_receipt_for_submit`）
- `tests/test_worker_contract.py`（只追加 `Receipt` 类；不改已有类）
- `tests/worker_receipt/check_receipt/probe.py`（红探针）
- `tests/fixtures/worker/receipt/`（合法三态、缺字段、config_digest 不一致、对应 requested 夹具）
- `dispatch/C10-M7/T04/`（prompt/receipt/run/blocked）

禁止：改 `drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、`docs/`、`dispatch.py`/`ledger_*`；写 Git；注册；全量；`arch check`。

## 顺序

1. C-01 红探针 `python -m unittest tests.worker_receipt.check_receipt.probe` → 1。
2. 实现 `worker_receipt`。
3. `python -m unittest tests.test_worker_contract.Receipt` → 0。
4. AC-173/c1..c5 逐条 → 0。
5. 回归 `Types` / `PromptDocs` / `Stage` / `Events` / `Budget` / `tests.test_dispatch_events` / `test_skills_inventory` / `test_m6_review` → 0。
6. 不跑全量/`arch check`。

## 口径

- 字段闭集 `schema/worker_type/artifact/stage/review/gates/propose/config/budget/at/by`；缺字段逐键列出，未知键拒。
- `config` 段必须与同一 `dispatch.requested` 的 `config_digest` 一致；不一致拒。
- `review` 三态：完整 / `not_applicable` / `pending`；`pending` 只对代码首次提交。
- `serialize` 键排序、无墙钟、同输入逐字节相同；`at` 与事件封套 `at` 逐字相同。
- `require_receipt_for_submit(submission, requested)`：无收据/坏收据拒，合法放行；`check_receipt` 只是前置形状。
- 时间不读 `datetime.now`。

## 收据

`dispatch/C10-M7/T04/receipt.md`：命令/退出码；合法收据全文；缺字段键清单；两次序列化 sha256；`worker_receipt.py` 新建 sha256；未证明项（提交入口由 DRW-0021 消费）。

不写 Git/注册/碰图纸账本；blocked 写清。末尾 `STATUS: done|blocked`。
