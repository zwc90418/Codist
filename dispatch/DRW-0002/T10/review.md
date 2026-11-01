# T10 复核：收口（督导，2026-11-01）

> 对象：`dispatch/DRW-0002/T10`。施工者：DSH 子代理 `49a49201`。
> 结论：**能收**。C-01…C-17 全 0；全量 **845 tests OK / 0 skip**；两轮 codex 只读评审（第二轮原话「能收」）。
> 评审配置：`稳定` / `gpt-6-astra` / `high` / `--sandbox read-only`；日志 `F:\codist-review\t10-review{,2}.log`。

## 1. 两轮

| 轮 | 结论 | 发现 | 处置 |
|---|---|---|---|
| 一评（`af7725a..67e829c`） | 不能收 | **P1**：C-12 只有正例，缺合同 X-01/X-02 要求的“失效图 / 未就绪里程碑 → 对应入口退 2”两个负例；唯一退 2 的是 EP-07 越界 | 修轮 R1（`52994c9`） |
| 二评（`67e829c..52994c9`） | **能收** | 未发现阻断；两条负例都是真子进程，断言退出 2 与首行码 | 收口 |

## 2. 督导自验

| 检查 | 结果 |
|---|---|
| C-12 `tests.test_contract_e2e` | 0，14 tests（12 + 2 负例） |
| C-16 `tests.test_install_clean_env` | 0，2 tests，**无 skip**（真 venv、真 pip、清空 `PYTHONPATH`、仓库外 import、`plan --write` → `--check`） |
| C-17 全量 | **845 OK / 0 skip** |
| C-01/02 | 0；`PROGRESS.md` 字节未变 |
| 其余 C | 全 0（两图 check、`--require-checks`、scan、doctor、portability 清理 0 / 冻结 69、sources、prd 16 warning、ledger schema/full、scope_drift 正例） |

## 3. 关键事实

- e2e 的“前后 SHA-256 不变”是真断言，不是摆设；八入口走真子进程、各跑两次比对退出码与输出。
- 两个负例从副本里的 `drawings/DRW-0002.md` 派生，坏图另存 `negatives/`，不回写真仓库；派生时钉副本当前已注册的 PRD 版本与 `revision = max+1`，所以 M1 收口后会顺延到下一个未就绪里程碑，而不是写死 M2。
- 干净环境段的 venv 用 `--system-site-packages`（DEC-06 口径），构建后端 setuptools 来自宿主；宿主缺 setuptools 时按 `skipTest` 标“未证明”，本轮未触发。
- T10 不声称 `task_accepted`，账本仍 63 事件；`docs/PROGRESS.md` 不是进度声明。

## 4. 债务

- **G-52**（沿用 T09）：`dispatch/**` 收据没有属主声明，`scope_drift` 对“新增后修改”的收据报 `E_OWNER_UNKNOWN`；本任务收据是新增，未触发。
- 收据 §6 已记：负例从副本现状派生，plan 里所有里程碑都收口后才显式失败（不跳过）。

## 5. 收口判定

D-01…D-03 全部落地，C 表全绿，P1 在 T10 内修完并复评通过。**T10 可收**，DRW-0002 的十个任务全部完成。
