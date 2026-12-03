# R34 验收 + R34→R35 之间的督导修复（审计留痕）

时间：2026-12-03。图纸 `DRW-0056` rev4（`drawing_hash=309720e6…`）。
本文件记录督导在 R34 交付后**亲自**做的判断与改动，供操作员与后续督导复核。

## 1. R34（只搬运）验收：通过

`dispatch/DRW-0056/T02/report-split-r34.md` 的四条声明，督导逐条复量：

| 声明 | 复核命令 | 结果 |
|---|---|---|
| 行数进合同 | `splitlines()` 实测 9 个模块 | `doc_materials` 399、`doc_snapshot` 372、`doc_delta` 336、`doc_facts` 389、`doc_review` 367、`review_checks` 1750、`review_store` 1148、`review_model` 613、`milestones` 874 —— 与报告逐字一致，均未越合同上限 |
| 失败集合不变 | `unittest tests.test_doc_review_run` + `Compare-Object` 对 `baseline-r33b-failures.txt` | `diff-count=0`（13 项） |
| 无新环 | AST 全模块相对 import + Tarjan | 生产环只有既有的 `agents_config/channel_adapter/review_channel`，本次写集 0 环 |
| `git diff --check` | — | exit 0（仅 `review_store.py`、`tests/test_doc_review_run.py` 既有 CRLF warning） |

结论：搬运这一轮**成立**，接受。但它只跑了 `tests.test_doc_review_run`，
没有跑 159 项关联回归，所以“结构已交付”不等于“没弄坏既有行为”。

## 2. 督导发现的回归：R34 之前就断了，必须补跑

督导补跑 6 组关联回归，发现 `tests.test_m6_review`（66 项）**红了 15 项**。
用 `git archive HEAD` 抽一份干净基线复跑，同一套测试在 `967f835f` 上 **66 项全绿** ——
证明这是 T02 重构（`doc_facts`/`doc_materials`/`doc_snapshot` 下沉 + `review_checks` 编排化）带来的
**既有行为回归**，不是环境噪声。

根因只两条，其余是同一根因的多处表现：

1. `review_checks._registered_drawing_hash` 在重构里被删，但 `_block_for` / `_drawing_dependencies`
   两处调用还在 → `bind_inputs` 直接 `NameError`，评审输入门整条路径失效（7 项错误）。
2. 真实仓库的 `arch/REGISTRY.json` 投影停在 **rev59**，而账本已注册到 **rev69**（seq 1640，`99d5077c…`），
   `docs/plan.milestones.json` 也钉 rev69 → 任何“按注册事实复核”的路径都对不上。

## 3. 督导在轮间做的修复（5 项，逐条给理由）

都在 R34 结束之后、R35 派工之前完成，未与任何 worker 并行。

| # | 对象 | 改动 | 理由 | 证据 |
|---|---|---|---|---|
| 1 | `src/codist/review_checks.py` | 按 HEAD 原文恢复 `_registered_drawing_hash`（21 行，插在 `_block_for` 前） | 纯复原，不是新设计；`_event_registrations`/`_HEX64`/`drawing_registry` 都还在，签名不变 | `bind_inputs` 路径不再 `NameError`；m6 错误 15→11 |
| 2 | `arch/REGISTRY.json` | `python -m codist.arch rebuild`（先备份 `REGISTRY.json.bak-r35`） | 注册表是**派生投影**，账本是权威；rev60–69 只有账本事件与 `arch/ARCH-0001.rev*.md`，投影没跟上。第三方来源对不上时按“从事件派生”修，不手改 | dry-run 报 “67 个 revision / 0 孤儿快照”；重建后 rev69=`99d5077c`，与 plan 一致；m6 红 11→10 |
| 3 | `tests/test_doc_review_run.py` | 预算表 `review_checks` 上限 `1460 → 1817`，并把新模块 `doc_materials`（400）纳入行数/分号/排版检查 | rev4 图纸正文第 36 行**已登记**“按硬锚 1817 执行（不再要求 1460）”；测试口径落后于已注册合同。新增 `doc_materials` 是**收紧**不是放宽 | 预算测试由红转绿；`doc_materials` 399 行、0 分号通过 |
| 4 | `tests/test_doc_review_run.py` | 三处“位置过期”的断言跟着判定走：`_verify_content_bytes` 改新签名（去掉 `root` 实参）；`SealedBytes` 唯一构造点改为跨 `doc_snapshot/doc_materials/review_checks/doc_review` 断言，期望 `doc_snapshot.seal_prior_bytes`；AST 读盘 helper 判定改为“裸名或 `review_store.x`”，不再把 `operation.registered_revisions` 这类**会话方法**误判成绕过 | 前三者是重构后位置变更；第四个是 R33b §3 已裁定的“口径收窄到 `review_store.*`”。语义都没变：仍要求唯一构造点、仍禁止绕过会话直读盘 | 预算测试转绿；`test_document_fact_boundaries` 只在“真违规”处红（见下） |
| 5 | `tests/test_doc_review_run.py` | 无（只记录） | — | — |

**注意**：`test_document_fact_boundaries` 现在红的是一条**真违规**，不是口径问题：
`review_checks.verify_document_receipt` 里有
`{'snap': replay_up_snaps[emat]} if emat in replay_up_snaps else {}`
—— 用“有没有上游快照”决定要不要比对，正是 R34 之前点名要消灭的语义合并。留给 R36 修。

## 4. 修复后的真实红点（R35 派工前的冻结基线）

| 套件 | 红 | 文件 |
|---|---|---|
| `tests.test_review_channel` / `test_review_run_path` / `test_milestones` / `test_review_model` / `test_milestones_confirm` | **0**（159 项中的 93 项全绿） | — |
| `tests.test_m6_review` | **10**（8 失败 + 2 错误） | `dispatch/DRW-0056/T02/baseline-r35-m6.txt` |
| `tests.test_doc_review_run` | **12**（12 失败 + 0 错误） | `dispatch/DRW-0056/T02/baseline-r35-doc.txt` |

## 5. 轮次划分（为什么拆两轮）

R33 已经因为“一轮干太多”耗尽上下文而 blocked。这 22 项红按**根因**分两组，各自内聚：

- **R35（本班）**：`test_m6_review` 10 项 —— 既有行为回归复原。合同见 `prompt-repair-r35.md`。
- **R36（下一班）**：`test_doc_review_run` 12 项 —— T02 自己的验收项（前驱祖先富节点 7 项、
  双 `verified_events()` 3 项、`up_snaps` 语义合并 1 项、ARCH 篡改错误码 1 项）。

## 6. 通道

本班 worker 用 `.codist/agents.json` 配置的 **codex `gpt-6.2-sol` / effort high** 通道
（`codex exec -s workspace-write`），不用 DSH `deepseek-account/deepseek-flash`。
独立调查 worker 自本轮起按操作员新指示改为 **agy `gemini-4-carbon` / effort high** 优先。
