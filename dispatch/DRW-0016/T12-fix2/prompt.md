# DRW-0016 / T12-fix2：把「写账本的证据命令」纳入 closure 隔离（收口前最后一处洞）

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

第三次 M6 收口预检在副本上已经**缺口 0**（`30 REQ / 35 AC / 71 任务证据 / 35 AC 证据`）。
但我在真跑前发现一处**会把真实账本写脏**的洞，必须先补：补完才允许对真实仓库根跑
`codist.closure check`。

## 一、洞是什么

`src/codist/closure.py` 的 `_needs_isolation`（约第 302 行）现在只隔离：
`ledger rotate`（无 `--root`）、`init`、任何带 `--write` 的命令、`closure confirm`（`--root` 在
`tests/fixtures/` 下）、`drawing amend|close|reopen`（`--root` 在 `tests/fixtures/` 下）。

**没覆盖**：`codist.prd confirm`（含 `--resign`）、`codist.prd register`、
`codist.arch register`、`codist.milestones confirm`、`codist.drawing register`（若存在）。

后果：M6 的 `DRW-0016/T02/C-04` 就是
`{python} -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md`。
它今天能过，是因为**没有** `--root`，于是被判「不需要隔离」；一旦对真实仓库根跑
`closure check`，它会往**真实账本**追加一条 `prd.resigned`（对象 `PRD-0001 rev1`），
并改写 `tests/fixtures/audit/resign/PRD-0001.md`。本月已经因为同类原因手工恢复过一次账本，
不能再踩。

## 二、要做的

把 `_needs_isolation` 改成**按"这条命令会不会写账本/写工作树"判定**，不再依赖根是不是夹具：

1. 列一张**写命令白名单**（模块 + 子命令），至少包含：
   - `codist.prd`：`confirm`、`register`（只要出现这两个子命令就隔离，不论有没有 `--root`）
   - `codist.arch`：`register`
   - `codist.milestones`：`confirm`
   - `codist.drawing`：`amend`、`close`、`reopen`、`register`（原有夹具判定保留，但不再必要）
   - `codist.closure`：`confirm`
   - `codist.claims`：`init`
   - `codist.ledger`：`rotate`（保留原判据）
   - `codist`/`codist.__main__`：`init`
   - 以及任何带 `--write` 的命令（保留）
2. **只读命令不得被隔离**：`prd check`、`drawing check`、`milestones check`、`closure check`、
   `impact status`、`plan --check`、`review_debt check`、`doctor`、`unittest …` 必须仍然**不**隔离
   （隔离会换根，只读命令换根会得到不同结论，反而失真）。
3. 白名单**只在一处**定义（一个映射或 frozenset），`_needs_isolation` 只查它 + 保留原有
   `--write` / `ledger rotate` 两条特例；注释写清"为什么写命令一律隔离"。
4. 补测试（放 `tests/test_review_closure.py` 或新文件，均只读、不写真实账本）：
   - 上面每条写命令 → `_needs_isolation(...) == True`（含**带** `--root` 与**不带** `--root` 两种）；
   - 上面每条只读命令 → `False`；
   - 一条端到端：在 `%TEMP%` 副本里跑 `codist.closure check --milestone M6 --root <副本>`，
     跑完断言**副本**账本比跑前只多 0 条 `prd.resigned`（证明 C-04 被隔离执行，写的是隔离副本的账本）。
     注意：这条端到端只在副本里跑，**禁止**对真实仓库根跑。

## 三、硬规矩

1. 只写：`src/codist/closure.py`、`tests/`（新用例/夹具）、`dispatch/DRW-0016/T12-fix2/`。
2. **不碰** `prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、`reviews/`、`skills/`、`src/` 里其它模块。
3. **不许**对真实仓库根跑 `codist.closure check|confirm`、`prd confirm|register`、`arch register`、
   `milestones confirm`；一律 `--root` 指 `%TEMP%` 副本。
4. 不 Git；不伪造证据；`gates.log` 只许命令/工具追加（`out=` + sha256、`ANNOTATION` 不写精确时刻）。
5. 不许 skipTest / 空断言；**不许改既有测试**（尤其 `test_review_closure.py` 原有的"先判门后跑证据"接缝用例）。

## 四、证据（`dispatch/DRW-0016/T12-fix2/run/`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8

py -m unittest tests.test_review_closure -v                 > run/01-review-closure.out 2>&1
py -m unittest tests.test_t12fix_resign_gate -v             > run/02-resign-gate.out 2>&1
py -m unittest discover -s tests -t .                       > run/90-unittest-all.out 2>&1
py -m codist.plan --check                                   > run/91-plan.out 2>&1
py -m codist.claims check                                   > run/92-claims.out 2>&1
py -m codist.drawing registry rebuild --check               > run/93-registry.out 2>&1
py -m codist.prd check prd/PRD-0001.md                      > run/94-prd.out 2>&1
py -m codist.review_debt check                              > run/95-review-debt.out 2>&1
py -m codist.doctor --skills                                > run/96-doctor.out 2>&1
```

口径：全部 exit 0；全量基线 **2859**（写实际数字）。端到端那条放在测试里（见 §2.4），
不另跑真实收口。

## 五、自评审

`review-task-r1.md`：让评审者只读审查——①白名单是否真覆盖全部写命令、有没有把只读命令也圈进去；
②带 `--root` 与不带 `--root` 两种形态都判了吗；③端到端用例是否真在副本里跑、断言的是"副本账本
没多 prd.resigned"而不是"命令退 0"；④有没有改既有测试。**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/DRW-0016/T12-fix2/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/T12-fix2/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0。

## 六、回执

`dispatch/DRW-0016/T12-fix2/report.md`（首行 `STATUS: done`）：结论、白名单表（写 / 只读两栏）、
端到端断言的实际数字、证据表、评审计数、已知边界。写完发：

```bat
py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0016/T12-fix2 done: dispatch/DRW-0016/T12-fix2/report.md"
```
