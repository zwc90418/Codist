# DRW-0056/T03 · r3 修复轮（按外审 carbon-r1 的 5 P1 + 2 P2）

只改判据与用例，**不扩范围**。上一轮外审 `fail`：P0=1、P1=7、P2=2。
其中 **P0 与 P1-1、P1-2 经我核实属于既有注册端缺陷**（`arch_register.py` 的 `--no-placeholder` 旁路自 `19925913`／2026-11-18 就在，
`prd.py`/`drawing_arch_pin.py` 的生效点条件自 2026-11-06/11-16 就在），**不在本轮**，已单列 `toolfix-b9`。
你只修下面 **5 条 P1 + 2 条 P2**。

工作区当前就是你上一轮的 11 个文件改动（未提交）。**不要 commit、不要回退**，就在其上继续改。

## 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```
`{python}` = `E:\python\python.exe -X utf8`。

## 要修的 7 条（逐条给判据与反例）

### P1-3 重建失败被吞（G3）
`review_inputs.document_replay_options` 没有检查 `build_inputs()["ok"]`。反例（外审纯内存复现）：传入带
`E_REVIEW_RECORD_STALE` 的失败结果，得到 `expected_inherited={}`、`expected_missing={}`、`expected_facts=None`，
随后重放仍能从收据取回事实，权威重建失败不进注册 findings。
**要**：重建失败原样传播，在 `verify_document_receipt` 与签发读取凭据**之前**返回 stale。
**反例必须变成用例**：同一输入 → 必须 `verdict!="pass"` 且 findings 指向重建失败。

### P1-4 delta 前版漏 `require_native`（G3）
当前版传 `require_native`，前版 `_verify_prior_node` 构造 `HostBinding` 却用默认 `False`。
**要**：按前版对象解析出的策略随 `prior_claim` 传到 `_load_binding` 之前，落实同一判据。
**反例**：生效后前版、有匹配宿主摘要、但缺 `receipt_hash` 的成功行 / `custom-cli`+`declared` 的证明 → 不得取得读取凭据、不得被继承。

### P1-5 版本化 scope 类型不严（G6 的会话内部分）
`doc_review_host` 的 `rev` 只做 Python 值比较，`rev: true` 会匹配候选 `rev: 1`。
**要**：消费 `doc_review_effective@1` / `doc_review_host@1` 前各自校验形状，候选版本必须是**严格正整数**（`type is int`）。
**反例**：`rev: true`、`rev: "1"`、缺 `kind/id/rev/sha256` 之一 → 绑定不生效。

### P1-6 回退成功后候选复读异常丢首败（G2）
第一组失败、第二组成功后候选已不可读 → `read_bytes()` 抛错，CLI 非零但**首败报告没落盘**。
**要**：复读异常转成候选 stale finding，带着已有尝试走统一失败发布路径（先发布失败报告，再返回非零）。
**反例**：造“首组失败 + 次组成功 + 候选随后不可读” → 断言失败报告目录里仍有首组那份、且正式报告未被写。

### P1-7 五条迁移的退出码证明不了预期拒因（G4，**最重要**）
第 3、4、5、6 的 drawing 段、8 把**仓库候选**传给临时 `--root`，先命中 `/artifact` 的 `E_CAPABILITY`。
探针选组断言仍有效，但**即使执行面错误接受 fake/空答卷，这五条仍然绿**。
**要**：把合法候选放进各自临时根、传有效 `--at`，断言**预期拒因**（`E_FIELD_MISSING`/`E_REVIEW_RECORD_STALE` 等按用例语义）
与对应失败记录；保留现有探针、账本事件、code 段断言。
**自检**：对每条临时放宽一次（比如临时让入口接受 fake）确认该用例会红——把这次“会红”的证据写进报告。

### P2-1 多分片把成功尝试也记成 fail（G2）
分片 1 成功、分片 2 失败时输出 `(2, ok=False, fail)`、`(1, ok=True, fail)`。
**要**：失败原因绑定到对应尝试；整次评审失败另行记录。

### P2-2 删了一条解释性注释（G5）
`tests/test_review_model.py:230` 原注释说明“为什么要核对最终 `input.artifact.rev`”被删。
**要**：在新 `candidate_axes` 断言旁写回一句，说明已注册且字节未变的 rev1 为什么必须保持 baseline。

## 预算（硬）

| 文件 | 现在 | 上限 |
|---|---|---|
| `src/codist/review.py` | 2089 | **2105** |
| `src/codist/review_checks.py` | 1817 | **1817（净增 ≤0）** |
| `src/codist/review_inputs.py` | 252 | 400 |
| `src/codist/review_record_gate.py` | 274 | 400 |
| `tests/*` | — | 无 |

`review_checks.py` 已顶到硬锚：要么净 0，要么把可搬的逻辑搬到 `review_inputs.py`/`review_record_gate.py`（有余量），
**不许**压成一行多语句、不许删注释凑额度。

## 禁令

不碰 `ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/**`、`reviews/**`、`OWNERS.json`、
`.codist/agents.json`；不 commit/stash/checkout；不跑 `arch register`、`drawing amend`、`drawing register`。
临时账本一律 `tempfile` 造，真实账本零写入。

## 验收（证据落 `run/t03-r3/`）

| # | 命令 | 判据 |
|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | 全绿（≥ 上轮 69 + 本轮新增） |
| C-2 | `-m unittest tests.test_m6_review tests.test_m8_review_formal_guard` | 全绿 |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 全绿 |
| C-4 | 上面 P1-3/4/5/6、P2-1 各自的**新反例用例** | 逐条绿，且报告里给出“临时放宽则变红”的实证 |
| C-5 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0 |
| C-6 | `-m codist.drawing check drawings/DRW-0056.md --stage full --root .` | pass |
| C-7 | `git diff --check -- src/codist tests` | exit 0 |
| C-8 | 行数表 | 满足上面的预算 |

## 报告（`dispatch/DRW-0056/T03/report-r3.md`，首行 `STATUS: done`）

逐条：判据改成什么（file:line）、反例怎么造、**临时放宽后是否变红**的证据、行数表、C-1…C-8 结果、未做项。
