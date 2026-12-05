STATUS: done

# DRW-0016 / T07-fix 报告：C-01 的 red 探针改为「红色收据」形态

## 1. 结论

`tests/review/main/probe.py` 已从“实现后转绿”的回归测试改成仓库既定的**红色收据**：
先对 `codist.review.main` 做三条真实调用（custom 被拒、四个合法 type 进入、写制品被拒），
再无条件 `self.fail(...)` 收口。C-01 现在按图纸 `expect_exit=1` 保持红，
失败文案与图纸逐字一致；实现后的回归仍由 `tests/test_m6_review.py::ReviewEntry` 承担，
本轮未改它。

自评审一轮即 0 P0 / 0 P1 / 0 P2（`codex-r1.md`）。

## 2. 证据（最终代码）

| # | 命令 | 退出 | 文件 | 口径 |
|---|---|---|---|---|
| 01b | `py -m unittest tests.review.main.probe` | **1** | `run/01b-red.out` | 失败在 `probe.py:93` 的 `self.fail(RECEIPT)`，stderr 含 `AssertionError: test_c1 期待 custom 被拒，review#main 尚未实现，AC-152/c1` |
| 02 | `py -m unittest tests.test_m6_review.ReviewEntry` | **0** | `run/02-entry.out` | `Ran 4 tests` / `OK`，四条真断言仍绿 |
| 03 | `py -m codist.review check --type drawing --root tests/fixtures/review/drawing` | **0** | `run/03-check.out` | `records=ok` |
| 04 | `py -m unittest discover -s tests -t .` | **0** | `run/04-unittest-all.out` | `Ran 2749 tests in 337.067s` / 末行 `OK` |

`run/01-red.out` 是编辑中途的同一命令收据（exit 1），最终代码以 `01b` 为准；两条 `.out`
与日志行都保留不改写，`gates.log` 有一条 `ANNOTATION` 说明两者的关系。
`gates.log` 的 5 条非 `ANNOTATION` 行均带 64 位 sha256，已逐条复算与对应 `.out` 一致。

## 3. `probe.py` 改动摘要（file:line）

| 位置 | 改动 |
|---|---|
| `tests/review/main/probe.py:1-14` | docstring 写清：本探针**永远 exit 1**，是实现前的缺口收据、不是回归断言；实现后的回归在 `tests/test_m6_review.py::ReviewEntry`；保留 `tests.review.main.probe` ↔ `review#main` 镜像说明 |
| `tests/review/main/probe.py:25-29` | `ROOT`/`FIXTURES` 从 `__file__` 定位；`RECEIPT` 只定义一次，逐字取图纸 `expect` 原文 |
| `tests/review/main/probe.py:32-44` | `_review()`：`codist.review` 缺失（`find_spec` 为 `None`，或父包缺失抛 `ModuleNotFoundError`）统一折成可读的 `AssertionError(RECEIPT)`，不是裸 `ImportError`/Traceback |
| `tests/review/main/probe.py:47-51` | `_call()`：真实调用 `_review().main(argv)`，捕获 stdout/stderr 与退出码 |
| `tests/review/main/probe.py:54-89` | 单个 `Probe.test_c1_custom_is_rejected`：真实调用 1（`:60-66`）custom 被拒且首行 `E_FIELD_OUT_OF_RANGE`、含“不支持”；真实调用 2（`:69-76`）四个合法 type 都进入检查；真实调用 3（`:81-89`）写制品被拒（`E_CAPABILITY`）且制品字节不变 |
| `tests/review/main/probe.py:91-93` | red 步骤本身：`self.fail(RECEIPT)` 无条件收口 |

删除的是旧探针里 `test_c2_four_types_enter_the_check` / `test_c3_writing_the_artifact_is_refused`
两个“转绿”用例；它们的真实调用已折进 `test_c1` 的前置断言。`tests/test_m6_review.py` 未改。

## 4. 评审计数

| 轮 | P0 | P1 | P2 | 结果 |
|---|---|---|---|---|
| r1 | 0 | 0 | 0 | 通过 |

评审原文：`codex-r1.md`；提示词：`review-task-r1.md`。评审者只读、未跑测试套件。
r1 另记两条**证据边界**（非 P 级）：派工基线没有文件快照，Git 里还有上一轮 T07 的未提交
改动，无法仅凭 Git 证明“本轮只改了两处路径”；`gates.log` 也不能独立证明命令来源与只追加
历史。这两点不冒充已证明，见 §6。

## 5. 范围与没碰的东西

- 本轮只写 `tests/review/main/probe.py` 与 `dispatch/DRW-0016/T07-fix/`。
- 未碰 `src/`、`tests/test_m6_review.py`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`skills/`。
- 未 Git；未对真实仓库根跑 `codist.closure check`。

## 6. 已知边界

- **01 与 01b**：`01-red.out` 捕获于最终两处 robustness 编辑之前；最终代码的收据是
  `01b-red.out`。两者都是 exit 1、同一失败文案，日志有 `ANNOTATION` 说明。
- 评审者按 `docs/DISPATCH-TEMPLATE.md` 的 F1–F4 指出：文件存在/sha256/mtime 不能证明
  报告只写一次、写在评审之后、`.out` 来自该次调用或 `gates.log` 只追加。本报告不声称
  这些已核验；只记录文件级事实。
- `probe.py` 的 `--artifact` 按 DRW-0019 §4.1 用仓库相对 POSIX 路径，因此探针应从仓库根
  运行（本报告的证据命令即如此）。换 cwd 时该分支的解析对象会变，但这不影响“探针永远
  exit 1”的收据性质。
- 全量套件默认 pattern 是 `test*.py`，不会发现 `probe.py`，所以 C-01 的 red 不拖红 04；
  `04-unittest-all.out` 的 `Ran 2749` / `OK` 已核对。
