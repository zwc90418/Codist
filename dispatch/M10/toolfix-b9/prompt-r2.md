# toolfix-b9 · r2：把「锁内单一时点」变成注册路径的唯一入口

外审（`dispatch/M10/toolfix-b9/carbon-r1.md`）判 **fail**：L2（PRD/图纸不再依赖 `arch@3`）已过，
其余三条都指向**同一件事**——「取一次时点、判一次门、用同一时点入账」还没有做成唯一的入口，
于是每个调用点都能自己挑时点。

## 要修的四条（外审原文，逐条）

### P0 · `_commit_registration` 把“传了 `at`”当成“已核收据”
`arch_register.py:393` / `:410` / `:470`：`at is None` 时才判生效点并核收据。持锁调用方显式传生效后的 `at`，
**没有收据也能写快照 + append `arch.registered`**。这函数被两处生产代码复用（`supervisor.py:151`）。
**要**：两处调用共用一个**锁内注册入口**——该入口自己取时、按夹具开关判门、再用同一时点 append；
**删掉“`at` 是否为 None”对“是否核收据”的控制**。

### P1-1 · 图纸注册与升版可跨生效点放行
`drawing.py:383`（register 把调用方 `--now` 传进锁内校验，append `drawing.validated` 时省略 `at` → 账本另取当前时间）、
`:492`、`:826`、`:839`、`:880`（amend 同病），以及 `supervisor.py:166` 的代签复用。
**要**：每条写路径拿锁后取**一次** `moment`，同时用于最终校验与 `_commit`/`_amend_commit`；
幂等重放沿用原事件 `at`。受影响面：图纸注册、两种升版路径、督导代签。
**反例（必须有用例）**：无 `arch@3`、其余注册条件满足，`--now` 取生效前、入账时点生效后 → **必须拒**（三条路径各一条）。

### P1-2 · 督导代签 ARCH 会误拒有效收据
`supervisor.py:150` 锁内 `load_text(..., review_snapshot=raw)` 漏了 `review_at`，于是要求收据却取不到绑定 → 误拒。
**要**：与 P0 合并成「代签草稿与签后机器块在同一锁内时点只过一次收据门」。
**正例（必须有用例）**：生效后、收据有效、宿主绑定齐备 → 代签成功。

### P2 · 新测试文件没进交付清单
`tests/test_document_registration_cutover.py`（当前未跟踪，8 个用例）没写在报告的改动清单里。
**要**：把它纳入报告改动清单；它会被一并提交，无需你改内容（如有新增用例，追加到本文件）。

## 预算（硬）

| 文件 | 当前 | 上限 |
|---|---|---|
| `src/codist/drawing.py` | 1676 | **1676（净增 ≤0）** |
| `src/codist/arch_register.py` | 488 | 489 |
| `src/codist/prd.py` | 804 | 816 |
| `src/codist/supervisor.py` | 400 | **400（净增 ≤0）** |
| `src/codist/review_record_gate.py` | 396 | 400 |

要腾行数就把判据搬进已有余量的模块（`review_record_gate` 还有 4 行、`review_inputs` 382/400）；
**不许压成一行多语句、不许删注释/文档串凑额度**；不够就 `propose` 并给行数测算。

## 禁令

不碰 `ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/PRD-*`、`reviews/**`、`OWNERS.json`、
`.codist/agents.json`；不 commit/stash/checkout；真实账本零写入（注册场景一律 `tempfile` 临时根 + 临时账本）。

## 验收（证据落 `run/toolfix-b9-r2/`）

| # | 判据 |
|---|---|
| C-1 | P0 反例：持锁传生效后 `at` + 无收据 → 拒且不写 `arch.registered`、不写快照 |
| C-2 | P1-1 反例 ×3（register / amend repair / amend scope）：`--now` 生效前、入账生效后 → 拒 |
| C-3 | P1-2 正例：生效后 + 有效收据 + 绑定齐备 → 代签成功（并保留“无收据则拒”的反例） |
| C-4 | `-m unittest tests.test_document_registration_cutover tests.test_arch_register tests.test_prd_register_review_gate tests.test_drawing_arch_pin tests.test_drawing_amend tests.test_drawing_lifecycle tests.test_prd_registration` | 全绿 |
| C-5 | `-m unittest tests.test_doc_review_run tests.test_m6_review tests.test_review_channel tests.test_review_model` | 全绿（T03 遗产不得回退） |
| C-6 | `-m codist.arch check arch/ARCH-0001.md --root .` / `-m codist.drawing check drawings/DRW-0056.md --stage full --root .` | 0 / pass |
| C-7 | `-m codist.doctor --preflight supervisor`（`TEMP` 设仓库外） | exit 0 |
| C-8 | `git diff --check -- src/codist tests` | 0 |
| C-9 | 行数表满足 §预算 |
| C-10 | 每条关键反例附“临时放宽则变红”的变异（改生产代码），至少 3 条 `expected_red=True` |

报告 `dispatch/M10/toolfix-b9/report-r2.md`（首行 `STATUS: done`）：四个入口怎么收成一个（file:line 前后）、
三条反例与一条正例怎么造、变异证据、行数表、C-1…C-10、未做项。
