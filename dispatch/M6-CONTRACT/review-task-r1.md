# M6-CONTRACT 只读自评审（r1）

你是独立评审者。**只读审查，不要运行测试套件**（会挂死）。仓库 `F:\codist`。

本轮目标：给 PRD 的 AC-141 契约债加 R1 棘轮基线，让已注册 PRD rev31 的
`prd check` 从 117 block 恢复到 exit 0，同时做到「存量可枚举、新增即阻断」。

## 一、要审的文件

- `docs/prd-contract-baseline.json`（基线：57 条）
- `src/codist/prd_contract_baseline.py`（纯判定 + 读盘分离）
- `src/codist/prd.py:110-163`（`check_file` 接线、`_baseline_applies`、`_today`；CLI 在 `prd.py:691` 传系统日期）
- `src/codist/closure_model.py:37-39`（rule 闭集常量）、`:416-425`（`_policy_finding` 带 `rule`）、`:453-...`（只读能力表）
- `tests/test_prd_contract_baseline.py`（新增，12 个测试）
- 改回的既有测试：`tests/test_m5_gates.py`、`tests/test_prd_fail_on.py`、`tests/test_cli_exit.py`、`tests/test_contract_e2e.py`、`tests/test_ledger_busy_real.py`

不可动清单（本轮声称没碰）：`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`；
`tests/test_m5b_checks.py` 的 `ManualPolicy` 五个测试。

## 二、审查项（逐项给结论）

### ① 基线条目与真实 findings 是否一一对应

独立核对：从 `prd/PRD-0001.md` 重新算 AC-141 的 policy findings，与
`docs/prd-contract-baseline.json` 的 `(ac_id, rule)` 集合比较。
本轮声称：**117 findings / 57 条目**，按 rule 分组：

- `manual_fields`：30 条 AC × 3 字段 = 90 findings / 30 条目；
- `two_criteria`：12 findings / 12 条目；
- `readonly_command`：15 findings / 15 条目（AC-64 同时命中两条 rule）。

多一条（已修好还留着）是 stale，少一条是新增；两者都算错。请自己跑
`py -c` 只读脚本核对（不要跑 unittest 套件）。

### ② 有没有把 block 偷偷改成 warn 而不进基线

看 `prd_contract_baseline.evaluate`：只有 `(ac_id, rule)` 命中基线条目才换成
`E_PRD_CONTRACT_DEBT`（warn）；未命中保持 `E_AC_UNVERIFIABLE`（block）。
检查是否存在按 AC 前缀/里程碑/`severity` 整体放行的旁路，或把 `rule` 判定
写成“猜 message 文本”。

### ③ 只读能力表每一条是否有 `file:line` 反证

本轮**新增放行 0 条**，判定如下，请逐条核对是否成立（尤其 `codist.plan --check`）：

- `codist.plan --check`：仍拒绝。理由：`plan.py:57` 取 `Ledger(root).locked()`，
  `ledger_store.py:435` 用 `os.open(..., O_CREAT)` 会创建 `ledger/.lock`，无法证明
  “不写盘”；且 `tests/test_m5b_checks.py:1921` 的 AC-141/c4 已验收断言把它列为
  必须拒绝的入口。**注意派工 §2.3 举例希望放行它，但 §2.6 又禁止改弱
  `ManualPolicy` 五条断言**；两者冲突时按硬规矩 6（验收不可删）处理，未放行。
  请判断这个取舍是否成立；若认为必须放行，请说明怎么处理 `ManualPolicy`。
- `codist.findings`（AC-26）、`codist.rules`（AC-41）、`codist.review`（AC-18/21/23）、
  `codist.supervisor`（AC-13）：`src/codist/` 下没有对应模块，无法用 `file:line`
  证明只读，进基线。
- `codist.drawing check`（AC-31，不带 `--stage list`）：`drawing.py:990-999` 的
  full 分支经 `_commit` 写事件/产物/registry（`:1443-1460`），不是只读，进基线。
- `rotate` / `recover` / `init` / `prd confirm` / `claims init --write`：真写盘，进基线。

### ④ due / owner / reason 是否真写、过期判定是否可注入

- 每条都要有非空 `owner`、ISO `due`、一句 `reason`；M6 的 4 条 manual
  （AC-40/43/46/47）due 必须是 `2026-11-30`，其余 `2026-12-31`。
- 纯函数 `evaluate(..., *, today)` 必须收注入日期；`prd check` 传 `date.today()`；
  测试只能传固定日期，不许读墙钟。请检查测试里是否真的注入固定日期。

### ⑤ 改回的测试是否“真改回”，不是放宽

本轮改回 5 个文件、每个都断言“真实 PRD 默认 exit 0 + warn 码形状”：
`test_m5_gates.py`、`test_prd_fail_on.py`、`test_cli_exit.py`、
`test_contract_e2e.py`、`test_ledger_busy_real.py`。

`tests/test_plan_segments.py` **保留** T01 的“单条 policy block”断言：它的夹具
命令是 `codist.plan --check`，与上面 §③ 的判定一致（未放行）。派工 §4 把它列进
“改回”清单，但改回会与 `ManualPolicy` 已验收断言直接冲突；请判断这个例外是否
可接受，还是必须另找解法。

另外检查：`tests/test_m5b_checks.py` 的 `ManualPolicy` 五个测试一个字都没改
（可用文件内容与 `dispatch` 基线对比，或看这五个方法是否仍断言原样）。

## 三、其它请顺带确认

- 新码 `E_PRD_CONTRACT_DEBT` / `E_PRD_BASELINE_PIN|STALE|SHAPE|OVERDUE` 定义在
  `prd_contract_baseline.BASELINE_CODES`，**没有**进 `codist.codes.CODES`。理由：
  硬规矩 1 只允许写 `src/codist/`、`tests/`、`docs/prd-contract-baseline.json`、
  `dispatch/M6-CONTRACT/`，而 `tests/test_codes_have_fix.py` 要求 `CODES` 里每个码
  都出现在 `docs/PRD.draft.md`；改不了契约文档就只能先放本地闭集。这是 R4 的
  可接受过渡还是必须当 P 级问题？请明确。
- `prd.py:139-153` 的 `_baseline_applies`：只有被校验文件位于 `<root>/prd/` 时
  才套基线，避免拿项目基线去 PIN 外部夹具。这会不会削弱“升版即 PIN”？
- 五个码的 `fix` 是否可执行、`severity` 是否正确（只有 DEBT 是 warn）。

## 四、输出格式

按严重度列出问题，每条给 `file:line`、现象、为什么错、最小修法：

```
P0: ...（会让本轮作废/给出假账）
P1: ...（判据错、覆盖缺、口径不一致）
P2: ...（可维护性/可读性，但应修）
P3: ...（记录，不阻塞）
结论：P0/P1/P2 = a/b/c
```

没有问题的项也请写“通过 + 你核对的依据”。不要复述本轮自述，独立核对。
