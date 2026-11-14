# M6-CONTRACT（督导修复轮，非图纸任务）：给 PRD 契约债加棘轮基线，恢复「注册 PRD 自洽」

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。
本轮是**督导授权的修复轮**（不是某张图的 Txx 任务）：AC-141 的判据接进 `prd check` 后，
已注册的 PRD rev31 出现 **117 条 block**。按仓库自己的棘轮纪律（AGENTS.md R1、
`REQ-88`/`REQ-63` 的既有实现），本轮把它做成**可枚举的债 + 新增即阻断**，
而不是给存量开豁免、也不是重写已收口里程碑的验收形态。

## 一、现在的事实（我实测，可复跑）

| 项 | 实测 |
|---|---|
| `py -m codist.prd check prd/PRD-0001.md` | **exit 2**；117 block + 73 warn（`E_AC_UNREACHABLE`） |
| 117 block 构成 | 90 条 = **30 条 manual AC 缺 `why`/`judge`/`due`**；12 条 = 一条 command 两判据；15 条 = command 只读边界 |
| 受影响 AC | 56 条；按里程碑：M1 17 / M3 11 / M2 8 / **M6 7** / M8 5 / M5 3 / M7 3 / M4 2 |
| M6 的 7 条 | AC-26、AC-40、AC-41、AC-42、AC-43、AC-46、AC-47 |
| 全量套件 | `Ran 2592 tests OK`（T01 后，exit 0） |
| 其他门禁 | `drawing check` pass、`plan --check`、`claims`、`registry 108`、`review_debt 22` 全 exit 0 |

三份清单（按 `prd check` 的原始输出整理，逐条核过）：

- manual 缺三字段（30）：AC-02,05,07,11,14,15,17,19,25,33,34,37,40,43,44,45,46,47,50,51,52,53,54,55,56,57,58,59,60,61
- command 两判据（12）：AC-64,74,81,84,88,89,90,97,100,109,111,120
- command 只读边界（15）：AC-06,13,18,21,23,26,31,41,42,64,65,66,127,129,130

判定口径：**已收口的 M1–M5 的 AC 一律不重写**（它们的收口 evidence digest 是历史事实，
重写验收形态会打乱它，违反 R1「冻结现状基线」）。本轮只做两件事：
①把真实只读的 command 补进能力表（AC-26/41/42/65 这类，逐条给 file:line 理由）；
②其余全部进基线，带 owner + due + reason，新增/恶化即阻断。

## 二、要做的事（按顺序）

1. **新增 `docs/prd-contract-baseline.json`**（形状照 `docs/capability-baseline.json`）：

   ```json
   {"schema": "codist/prd-contract-baseline@1",
    "frozen_at": "2026-11-14",
    "prd": {"id": "PRD-0001", "revision": 31, "hash": "f90f4a5efb589ede30259b73a1ad150a4f7af4aca9a497dffe167d11129f450d"},
    "items": [{"ac_id": "AC-02", "rule": "manual_fields", "owner": "supervisor",
               "due": "2026-12-31", "reason": "…"}]}
   ```

   - `rule` 闭集：`manual_fields` / `two_criteria` / `readonly_command`；
     `owner` 必填；`due` 必填且是 ISO 日期；`reason` 必填（一句话说清为什么不本轮修）。
   - M6 的 4 条 manual（AC-40/43/46/47）`due` 写 `2026-11-30`（M6 收口前要清），其余 `2026-12-31`。
   - 条目必须与真实 findings **一一对应**：多一条（已修好还留着）就是 stale，少一条就是新增。
2. **棘轮语义**（新模块 `src/codist/prd_contract_baseline.py`，纯判定 + 读盘分离）：

   - 基线按 `(prd.id, prd.revision, prd.hash)` **钉版本**；被检查的 PRD 不是这个版本 →
     报 `E_PRD_BASELINE_PIN`（block），提示"重新冻结基线"——这样 PRD 一升版就强制重估债；
   - findings 命中基线条目 → 降级为 **warn** `E_PRD_CONTRACT_DEBT`，message 带 `owner`/`due`；
   - findings **不在**基线 → 保持 block `E_AC_UNVERIFIABLE`（新增即阻断）；
   - 基线条目**没有对应 finding** → block `E_PRD_BASELINE_STALE`（修好了必须删条目）；
   - 基线条目缺 `owner`/`due`/`reason`、`rule` 不在闭集、`due` 不是 ISO 日期 → block
     `E_PRD_BASELINE_SHAPE`；
   - `due` 早于"今天" → block `E_PRD_BASELINE_OVERDUE`。**今天必须可注入**：纯函数收 `today`
     参数，`prd check` 传系统日期；测试传固定日期（不许在测试里读墙钟）。
3. **补只读能力表**（`src/codist/closure_model.py` 的 `_READONLY_CLI`）：只加**能逐条用
   `file:line` 证明不写盘/不写账本**的入口。至少逐个判断：
   `codist.plan check`（AC-42/65）、`codist.findings`（AC-26）、`codist.rules check`（AC-41）、
   `codist.review check|status`（AC-18/21/23，`render --check`）、`codist.supervisor dry-run`（AC-13）、
   `codist.drawing check`（AC-31，注意**不带 `--stage list` 是否写产物**，不许想当然）。
   **真写盘的（rotate / recover / init / prd confirm / claims init --write）不许放行**，
   它们进基线。每条放行都要在 `report.md` 里给"为什么只读"的 `file:line` 与反证思路。
4. **把 T01 留下的 10 处「已知红」适配改回来**（真实 PRD 现在应该 exit 0）：
   `tests/test_m5_gates.py`、`tests/test_plan_segments.py`、`tests/test_prd_fail_on.py`、
   `tests/test_cli_exit.py`、`tests/test_contract_e2e.py`、`tests/test_ledger_busy_real.py`、
   `tests/test_artifact_closure.py`、`tests/test_prd_checks.py`、`tests/test_prd_sample.py` 等——
   恢复"真实 PRD exit 0"的断言，并保留对 warn 码（`E_PRD_CONTRACT_DEBT` / `E_AC_UNREACHABLE`）的形状断言。
   改回后**测试名也改回**（如 `test_real_prd_default_exit_zero`）。
5. **新增 `tests/test_prd_contract_baseline.py`**，覆盖 6 个方向：
   ①基线内 → warn + 整体 exit 0；②基线外新增 → block；③已修好但条目还在 → stale block；
   ④条目缺 owner/due/reason → shape block；⑤PRD 版本与 baseline pin 不符 → pin block；
   ⑥`due` 已过期（注入 today）→ overdue block。断言码与点名，不吞其他 finding。
6. **不许动**：`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`tests/test_m5b_checks.py` 的
   `ManualPolicy` 五条断言（AC-141 已验收，不许改弱）、其它已通过的门禁。

## 三、硬规矩（违反任一条本轮作废）

1. 只写：`src/codist/`、`tests/`、`docs/prd-contract-baseline.json`、`dispatch/M6-CONTRACT/`。
2. 不 Git（不 add/commit/reset/checkout/clean）。
3. 不伪造证据；不手改账本/REGISTRY；不把没跑的写成已跑。
4. 报告只能在评审产物落盘后写：`codex-r*.md` 存在前只写 `blocked.md`；`report.md` 首行
   `STATUS: done`，逐份引用评审文件、计数与落盘一致。
5. `gates.log` 只许命令/工具追加（`out=` + 64 位 sha256；人工补记带 `ANNOTATION`、不写精确时刻）。
6. 验收不可删：不许为了变绿删断言/删 case/把 block 改成 warn（**除了本协议明确要求的基线降级**）。
7. 卡住写在 `dispatch/M6-CONTRACT/blocked.md` + `propose.md`（含 `propose(repair|fix-only|continue)`）。

## 四、证据（每条 `> run/NN-*.out 2>&1`，按硬规矩 5 写 `gates.log`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.prd check prd/PRD-0001.md                    > run/01-prd-check.out 2>&1
py -m codist.prd check prd/PRD-0001.md --strict            > run/02-prd-strict.out 2>&1
py -m unittest tests.test_prd_contract_baseline -v         > run/03-baseline-tests.out 2>&1
py -m unittest tests.test_m5b_checks.ManualPolicy -v       > run/04-manual-policy.out 2>&1
py -m unittest discover -s tests -t .                      > run/05-unittest-all.out 2>&1
py -m codist.drawing check drawings/DRW-0016.md --stage list > run/06-drawing.out 2>&1
py -m codist.plan --check                                  > run/07-plan.out 2>&1
py -m codist.claims check                                  > run/08-claims.out 2>&1
py -m codist.drawing registry rebuild --check              > run/09-registry.out 2>&1
py -m codist.review_debt check                             > run/10-review-debt.out 2>&1
```

判定口径：01 必须 **exit 0**（warnings 允许，block 为 0）；02 `--strict` 预期 exit 2（有 warn 就该 2，
**这是设计**，写进 report）；03/04/05/06/07/08/09/10 全 exit 0。

## 五、自评审（必须；评审未落盘不得写 done）

`review-task-r1.md`：让评审者只读审查——①基线条目与真实 findings 是否一一对应（多/少都算错）；
②有没有把 block 偷偷改成 warn 而不进基线；③只读能力表每一条是否有 `file:line` 反证；
④`due`/`owner`/`reason` 是否真写、过期判定是否可注入；⑤10 处测试改回是否真改回（不是放宽）。
**评审者不跑测试套件。**

```bat
Get-Content dispatch/M6-CONTRACT/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M6-CONTRACT/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0（P3 记录）。

## 六、回执

- `dispatch/M6-CONTRACT/receipt.md`：改动 → `file:line` → 依据（R1 / REQ-115 / AC-141 / 清单条目）；
  基线条目数（按 rule 分组）与对应 findings 数；只读放行清单及各自的只读证据；测试改回清单。
- `dispatch/M6-CONTRACT/report.md`（首行 `STATUS: done`）：结论、`prd check` 最终输出摘要
  （exit 0 / warning 数 / 是否 block=0）、全量 `Ran/OK`、评审计数、剩下未做的（PRD rev32 补 M6 4 条
  manual 字段由督导安排）、没碰的目录、没 Git。
- 写完 report 后给督导发：`py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "M6-CONTRACT done: dispatch/M6-CONTRACT/report.md"`。
