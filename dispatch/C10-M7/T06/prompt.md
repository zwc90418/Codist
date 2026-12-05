# C10-M7 · DRW-0020/T06：集成收口与 WORKER 教学

## 定位

只做 `DRW-0020` T06（integration）：

- 七个入口逐条复跑 Types/PromptDocs/Stage/Budget/Receipt/Authority/SelfReview；
- 八个业务类同一轮显式列出复跑（C-08）；
- 写 `docs/WORKER.md`（七节，每节一条可复跑命令）与 `dispatch/DRW-0020/T06/cross-drawing.md`（§5.2 五项跨图改动）；
- 新增 `tests.test_worker_contract.Docs`（只查结构/命令在场，不冒充教学内容评审）；
- 收据。

先读 `drawings/DRW-0020.md` §3 T06、§5.2、§4；T01–T05 收据。

## 允许改

- `docs/WORKER.md`（新建；七节）
- `dispatch/DRW-0020/T06/cross-drawing.md`（新建）
- `tests/test_worker_contract.py`（只追加 `Docs` 类；不改已有断言）
- `dispatch/C10-M7/T06/`（prompt/receipt/run/blocked）

禁止：改 `drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、其他源码；写 Git；注册；全量；`arch check`。

## 顺序

1. 逐条 C-01..C-07（七个类）→ 0。
2. C-08 八个业务类同轮 → 0。
3. 写 `docs/WORKER.md` 七节 + `cross-drawing.md` 五行（T01/T02/T03 交付物、验收命令、退出码、前后 sha256；第 5 行 doctor 接线不能漏）。
4. 新增 `Docs` 类：七节标题、每节一条 `{python}` 命令；cross-drawing 五行各有属主/任务/验收命令。
5. C-09 `python -m unittest tests.test_worker_contract.Docs` → 0。
6. 不跑全量/`arch check`。

## 收据

`dispatch/C10-M7/T06/receipt.md`：七入口复跑顺序/退出码；八类汇总；Docs 核对结果；cross-drawing 五项。末尾 `STATUS: done|blocked`。
