# M7B 收口轮（T6C）独立评审 — 第 1 轮

你是**只读**评审者。仓库 `F:\codist`，待评审提交 **`a8957ae`**（加上紧随其后的 `6b68782`，后者只是回执归档）。

## 事实（已由督导核验，可直接采信）

- `032eabc` 是收口轮开始前的 HEAD；本轮改动 = `git diff 032eabc..a8957ae`，37 个文件。
- 收口结果：`closure confirm --milestone M7B` 已落账 `milestone.closed` **seq=310**，`evidence_digest=b736082c40da789aa1e57fb07022196d5f1388638099fca334a389d12840ad1c`；收口后 `closure check` 输出 `gaps=0, closed=true, event_digest_matches=true`（`dispatch/M7B/T6C/gates/09-closure.json`）。
- 12 道终验门禁全部 exit 0；全量套件 `Ran 3455 tests in 1202.525s → OK (skipped=3)`（`dispatch/M7B/T6C/gates/01-full-suite.out`）。
- `DRW-0022` rev1→rev2 由官方 `drawing amend --reason repair --of 1` 注册，账本 seq=309；独立评审记录 `reviews/DRW-0022.rev2.review.json`（`codist/review@2`，pass-with-notes，P0/P1/P2=0）。
- 债：`M7B-CLOSE-B`（`EVIDENCE_TIMEOUT` 30→120）、`M7B-CLOSE-C`（`SUITE_TIMEOUT` 600→1800）、`M7B-CLOSE-D`（`DRW-0022` T06/C-19 自指证据换 `tests.test_gate_decoupling.DebtDue.test_c3`）、B-07 评审债均已处置。

## 要做的事

对 `git diff 032eabc..a8957ae` 做一次独立技术评审，重点看这 8 处，每条都要落到 `file:line`：

1. **`src/codist/closure.py`**：`EVIDENCE_TIMEOUT=120` / `SUITE_TIMEOUT=1800` 与 `_evidence_timeout()` 的**注释所引实测数字是否与当前真实观测一致**（当前实测：`GateLiveness` ≈68.7s；全量 **3455** tests **1202.5s**；注释写的是 3454 tests、970–1132s）。判断这是「可接受的历史测量口径」还是「必须更新的失真证据」，并给出结论。
2. **`drawings/DRW-0022.md` rev1→rev2 是否最小改动**：用 `git diff 032eabc..a8957ae -- drawings/DRW-0022.md` 核对，机器块改动应只有 `revision`、`architecture.arch` 钉版、`tasks.*.evidence` 里 C-19 一条、`confirmation`。**任何额外改动（任务拆分、scope、forbidden、wiring、handover、其他 C-xx 证据）都是 P1**，逐条列出。
3. **`tests/test_next_stage.py`**：`test_real_root_enters_m7b_dispatch_after_m7_closed` → `test_real_root_enters_m8_drawing_after_m7b_closed` 的改写是「按真实根事实更新」还是「放宽断言以让测试变绿」？判据：新断言是否仍逐项锁定了可观测事实，`blocked_by` 文案是否来自被测代码而非迎合实现。
4. **`tests/test_closure_idempotent.py`** 新增的 `test_gate_liveness_and_suite_timeouts_cover_measured_runtime`：断言 `>= int(68.7*1.5)` 与 `>= int(1132*1.5)` 是否**真的能拦住回退**（把常量改回 30/600 必须变红），有没有写出「断言恒真」的写法。
5. **评审债账本**：`reviews/REVIEW-DEBT.json` 只应改动 `DRW-0022` 一条（`reviewed`），另外 25 条不得重排/改写；`tests/test_review_debt.py`、`tests/test_review_debt_retro.py`、`tests/fixtures/slice-digest/history-golden.json`（51→52 份）与之自洽。
6. **账本与生成物**：`ledger/current.jsonl` 新增的 3 条（seq 308 `review.requested` / 309 `drawing.validated` / 310 `milestone.closed`）是否只由官方工具写、字段是否完整；`drawings/REGISTRY.json`、`docs/closure/M7B.json`、`docs/PROGRESS.md` 是否与账本一致（`docs/PROGRESS.md` 应只由 `codist.plan --write` 生成）。
7. **禁改面**：确认本轮**没有**触碰 `prd/**`、`arch/**`（`ARCH-0001` 内容）、`drawings/DRW-0016.md`、`dispatch/M7B/OPS-LOG.md`、以及 `docs/TODO.md` 的 M7B 段之外。越界即 P1。
8. **双路径与棘轮**：`drawings/archive/DRW-0022.rev1.md` 是为 `impact_cone_inputs` 钉死输入而新增的快照——这构成一条「新旧两条路径」，判断它是否有退役口径（R9），还是属于必需的历史证据快照、需在文档里写明「只读、不再更新」。

## 硬规矩

- **只读**：不要修改任何文件；不要 `git add` / `git commit` / `git checkout`。
- **不要跑全量套件**（`python -m unittest discover`，会挂 20 分钟并可能被外部超时杀掉）。允许跑小单测，例如 `python -m unittest tests.test_closure_idempotent`、`tests.test_gate_decoupling`。
- 环境：`$env:PYTHONPATH='src'`，解释器 `C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`。
- 每条结论必须给 `file:line` 或命令输出；给不出证据的怀疑写进「未能核验」，不要当 finding。
- **反过度工程**：不要提「更健壮的抽象」「引入配置/开关」「补充更多防御性测试」这类建议，除非你能指出**本仓内的反例**（某处已因缺它出过事）。没有反例的建议一律不写。
- 严重度定义：P0=会导致错误收口或账本失真；P1=违反已定契约/规则，必须本轮修；P2=可维护性或证据失真，应修但可排；P3=观感。

## 输出格式

```
VERDICT: PASS | CHANGES-REQUESTED
P0: <n>  P1: <n>  P2: <n>  P3: <n>

## P0/P1（必须修）
- [P1] <file:line> — <问题是什么> — <为什么违反哪条规则/契约> — <最小修法>

## P2/P3
- ...

## 未能核验
- ...
```
