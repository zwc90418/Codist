# DRW-0016 / T12-fix：M6 收口预检反馈的两处门/自指修复

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

我在仓库副本上跑了 `codist.closure check --milestone M6`：184 类缺口已降到 **2** 条，其余全绿
（`Ran 2847 tests / OK`）。这两条都是 T12 接线后的真回归，本轮只修这两条。

## 一、缺口 1：`DRW-0016/T02/C-04` 实际退 2，期望 0

命令（图纸 step 4，逐字）：

```bat
py -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md
```

现状：

```
E_INPUT: E_FIELD_MISSING /review: review-aware 根里没有本次对象的评审记录：缺项只能登记为债，不得注册（AC-156/c4）
```

原因：T12 把注册门接进 `prd_registration.write_confirmation`（第 319 行起），而 `--resign`
走的是同一条路径。但 **resign 不注册新版本**：它只重算摘要、写新签名，把旧签名写进
`prd.resigned` 历史（`codist.prd confirm --help` 原文："升版后重签：重算摘要、写新签名，
旧签名（digest/at）进账本历史"）。用"注册门"挡 resign 属于用错了门。

**要做的**：让 `write_confirmation` 只在**新注册**路径过注册门；`resign=True` 时**跳过**
`review_checks#gates`，但仍保留原有的身份/授权/越权校验（不得顺手放宽）。
- 跳过必须是**显式的**：代码里写清"resign 不注册新版本，注册门不适用（AC-156 的对象是注册）"；
- 补一条测试：`resign=True` 且根里没有评审记录 → 通过；同一根 `resign=False` 且没有评审记录 → 仍拒
  （证明没有把门放宽掉）；
- 不要改 `prd/PRD-0001.md`、不要改图纸、不要伪造评审记录。

## 二、缺口 2：`DRW-0019/T01/C-07` 被判"自指命令、未执行"

命令（逐字）：

```bat
py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed
```

现状：`closure._is_closure_run(argv)` 只看命令是不是 closure，就跳过不跑，报
"自指跳过（未执行，不算已验证）"。但它跑的是**夹具根**，不是在证明自己的收口——跳过它等于
AC-73 的 CLI 面永远没有证据。

**要做的**：把"自指"判准收窄成"**同根**自指"：只有缺 `--root`、或 `--root` 解析后就是本次收口
的根（自身仓库根）时，才算自指跳过；`--root` 落到 `tests/fixtures/**` 的 closure 命令**必须照常执行**。
仓库里已有同类判据可复用（`closure._drawing_root_is_fixture`、`_under_fixtures`），不要另造一套。
- 若该夹具实际跑不通（例如夹具没有 M6 的计划），**不要**改夹具去凑绿，也不要放宽判据；
  写 `propose.md` 说明"该 step 的夹具不足以证明 EP-02"，并给出最小可选方案（例如换夹具根）。
- 补一条测试：同根 closure 命令仍被跳过；`--root tests/fixtures/...` 的命令真跑且按退出码判定。

## 三、硬规矩

1. 只写：`src/codist/prd_registration.py`、`src/codist/closure.py`、`tests/`（新用例与夹具）、
   `dispatch/DRW-0016/T12-fix/`。
2. **不碰** `prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、`reviews/`、`skills/`。
3. **不许**对真实仓库根跑 `codist.closure check` / `codist.prd confirm` / `arch register` /
   `milestones confirm`；要跑命令只许 `--root` 指到 `%TEMP%` 副本或 `tests/fixtures/**`。
4. 不 Git（不 add/commit/reset/checkout/clean）。
5. 不伪造证据；`gates.log` 只许命令/工具追加（`out=` + sha256、`ANNOTATION` 不写精确时刻）。
6. 不许 skipTest / 空断言；**不许改既有测试**。
7. 报告只能在评审产物落盘后写；`report.md` 首行 `STATUS: done`。

## 四、证据（`dispatch/DRW-0016/T12-fix/run/`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8

:: 缺口 1：先在 %TEMP% 副本里跑，禁止在仓库根跑（它会写账本）
:: 把仓库复制到 %TEMP%\t12fix-copy，在副本根执行：
py -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md   > run/01-resign.out 2>&1   :: 期望 0

:: 缺口 2：夹具根上的 closure 命令
py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed > run/02-fixture-closure.out 2>&1   :: 期望 0

py -m unittest discover -s tests -t .                > run/90-unittest-all.out 2>&1
py -m codist.plan --check                            > run/91-plan.out 2>&1
py -m codist.claims check                            > run/92-claims.out 2>&1
py -m codist.drawing registry rebuild --check        > run/93-registry.out 2>&1
py -m codist.prd check prd/PRD-0001.md               > run/94-prd.out 2>&1
py -m codist.review_debt check                       > run/95-review-debt.out 2>&1
py -m codist.doctor --skills                         > run/96-doctor.out 2>&1
```

口径：01/02 期望 0；90 全量基线 **2847**（写实际数字）；91–96 全 0。
`run/01-resign.out` 必须注明"取自 `%TEMP%\t12fix-copy` 副本"，并贴副本里账本新增的那一条事件。

## 五、自评审

`review-task-r1.md`：让评审者只读审查——①resign 跳过注册门是否**只**跳注册门（身份/授权校验还在）；
②自指判准是否真的收窄（同根仍跳过、夹具根真跑）；③有没有为了让 01/02 变绿而改夹具/夹具账本/既有测试；
④副本里跑 01 有没有污染真实仓库。**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/DRW-0016/T12-fix/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/T12-fix/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0。

## 六、回执

`dispatch/DRW-0016/T12-fix/report.md`（首行 `STATUS: done`）：结论、两条缺口的根因与改法、
证据表、副本账本新增事件、评审计数、已知边界。写完发：

```bat
py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0016/T12-fix done: dispatch/DRW-0016/T12-fix/report.md"
```
