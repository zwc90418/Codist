STATUS: done

# DRW-0056/T02 修复收据（R21：关闭 R20 4 P1 + 3 P2 及夹具修复）

## 1. 结论

已完成 `dispatch/DRW-0056/T02/astra-r20.md` 全部 **4 条 P1 + 3 条 P2** 实现与端到端正反双向回归，并修复本轮续跑卡点 `_sh_ans` 夹具错误：

- **夹具根因确认（非 P2-1 实现缺陷）**：`tests/test_doc_review_run.py` 原 `sh_max_prompt = sh_min_hdr + TRANSPORT_WRAPPER_RESERVE + 380` 构造中，`sh_min_hdr` 以 `["REQ-01", "REQ-02"]` 计算，而 `doc_review._execute_shards` 的 `min_hdr` 以 `()` 计算；首轮 `body_budget=398` 超出 8 字节后按 `max(over, (body_budget + 3) // 4)` 一次性折减至 `298`，导致 `shard 2`（字节 `27..320`）只落入 `"REQ-01"`（字节 311）而在 M1 `"QMARK"`（字节 329）前截断，`_sh_ans` 在分片 `lines` 中执行 `next(...)` 触发 `StopIteration`。
- **修复**：调整 `sh_max_prompt` 增量至 `+ 480`（收敛后 `body_budget=373`，`shard 2` 为字节 `27..395` 恰好含 M1 + `REQ-01` + 单个 `QMARK`、不含 M2，另一 `QMARK` 落在后续分片）；将 `_sh_ans` 改为显式 `self.assertTrue(q_lns, ...)` 断言而非 `StopIteration`，`_parse_prompt_meta` 与 `doc_review._score_shard_items` 对齐按同行号拼接，并补齐分片内改 M1 `QMARK` 进 `delta_current` 反例及 P1-1 混合命中真实入口正反双向断言。
- **写集与约束**：仅修改 `src/codist/review_checks.py`（1999 行 ≤ 2000）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/report-r21.md`；未 commit，未触碰 0058 文件（`dispatch.py`/`submit.py`/`cross_dispatch_prior.py`）、ARCH/账本/图纸/PRD/reviews，未自发评审。

## 2. R20 4 P1 + 3 P2 实现位置与回归断言明细

所有端到端用例位于 `tests/test_doc_review_run.py` 的 `DocReviewRun.test_delta_confirmed_milestone_round_trip`（及其调用的 `DocReviewRun._assert_r21_evidence_regressions`，同时被 `DocReviewRun.test_delta_coverage_needs_prior_evidence` 复用）。

| 编号 | 问题摘要 | 实现位置（`src/codist/review_checks.py`） | 真实入口回归断言（`tests/test_doc_review_run.py`） | 方向与结果 |
|---|---|---|---|---|
| **P1-1** | 散文引文移入索引失败机器块（含混合命中 prose 绑定） | `_hit_binding`（`L1709-L1720`）、`_check_binding`（`L1729-L1740`）、`_norm_evidence`（`L1778-L1779`）、`_evidence_preserved`（`L1809-L1812`）：逐跳校验散文命中仍在围栏外，进入 `ok=False` 机器块返 `unverifiable`，进入 `ok=True` 机器块返 `chg`；混合命中 `prose` 绑定走同判据。 | `_assert_r21_evidence_regressions`（`L3193-L3252`）：`pr_res1` → `pr_in2_dup`（移入重复 id 失败块 → `delta_missing[prior_evidence_unverifiable]`）、`pr_in2_ok`（移入合法块 → `delta_current`）、`pr_in2_keep`（留在围栏外 → `inherited`）；混合命中 `mix_ev`（`L3226-L3235`）+ 真实入口 `pr_res1_mix` → `pr_in2_mix_dup` / `pr_in2_mix_ok` / `pr_in2_mix_keep`（`L3236-L3252`）。 | 真实入口正 + 反（含混合命中），PASS |
| **P1-2** | 上游摘录第 160 字符截断引文错绑行末逗号 | `verify_document_receipt`（`L1417-L1419`）传递上游展示行 `ev_vis_by_pair`；`_visible_line_ranges`（`L1661-L1678`）与 `_quote_hits_ex`（`L1679-L1696`）检测 `ve < content_end` 跨截断边界并置 `crossed=True`；`_norm_evidence`（`L1777`）置 `state="index_failed"` → `unverifiable`。 | `_assert_r21_evidence_regressions`（`L3254-L3323`）：`tr_res1` → `tr_in2`（PRD 第 160 字符为 `,`、行末为 `,`，rev2 等价转义 `\u002c` → `T01` 进 `delta_missing[prior_evidence_unverifiable]`、不在 `inherited`）；`tr_ok_res1` → `tr_ok_in2`（未截断行 ≤160 字符同跨行引文随等价 PRD 升版 → `T01` 进 `inherited`）。 | 真实入口反 + 正，PASS |
| **P1-3** | 历史正文与上游读取折叠 CRLF / 裸 CR | `_registered_text`（`L1451-L1459`，`p.read_bytes().decode("utf-8")`）、`_reg_material`（`L1752-L1759`，`read_bytes().decode("utf-8", errors="replace")`），保留原始换行再交 `_text_info`。 | `_assert_r21_evidence_regressions`（`L3325-L3378`）：对 `crlf`（`\r\n`）与 `cr`（`\r`）各做三代图纸双行 `obj_slice` 真实入口：`in_d3_neg`（`LF→CRLF/CR→LF` → `delta_missing[prior_chain_changed_intermediate]`）、`in_p3_pos`（三代全 CRLF / 全 CR → `T01` 进 `inherited`）；另核上游 `_reg_material` 保留 `\r\n`（`L3372-L3378`）。 | 真实入口反 + 正（CRLF & CR），PASS |
| **P1-4** | 重复 `id` 变体双出口（可证伪进 `delta_current` / 不可定位保 `delta_missing`）及 `doc_review` 实派 | `_local_ms_tags` / `_local_ms_info`（`L1607-L1633`）、`_binding_within_local_ms` / `_binding_mids`（`L1721-L1728`）、`_norm_evidence`（`L1780-L1786`）、`_evidence_preserved`（`L1797-L1822`）：全局索引失败时仅对自身无重复键且 `id` 全局唯一对象生成局部绑定且**只用于证伪**，绝不放行。 | `test_delta_confirmed_milestone_round_trip` `5b)`（`L2773-L2843`）：`did_in2_swap`（M1 互换 → `REQ-01` 进 `delta_current`，歧义 M2 的 `REQ-02` 保 `delta_missing[prior_evidence_unverifiable]`）；`doc_review.run_document_review` 实测 `did_dispatched_swap` 派 `REQ-01` 不派 `REQ-02`、`did_dispatched_keep` 不派 `REQ-01`；`did_in2_keep` / `did_in2_col` / `ml_in2_dup_tgt` / `ml_in2_dup_tgt_sw` 锁双出口。 | 真实入口双出口 + 实派验证，PASS |
| **P2-1** | 同行跨分片仅枚举分片可见区间候选；同片多命中全保留 | `verify_document_receipt`（`L1357-L1367`, `L1414-L1416`）由已验证 `content_shards` 的 `start_byte/end_byte` 派生 `shard_char_bounds` 与 `ev_vis_by_pair`；`_visible_line_ranges`（`L1666-L1669`）按 `[start_char, end_char)` 裁剪每行候选区间。 | `_assert_r21_evidence_regressions`（`L3380-L3444`）：`sh_res1` 跨分片（确认 `REQ-01` 片内仅含 M1 `QMARK`、另一 `QMARK` 在别片）→ 仅改 M2 时 `sh_in2_split` 合法 `inherited`，改 M1 时 `sh_in2_split_neg` 进 `delta_current`；同分片 `sh_res1_full` 改 M2 时 `sh_in2_full` 进 `delta_current`。 | 真实入口正 + 反（跨片 + 同片），PASS |
| **P2-2** | `_slice_spans` 校验参与索引数组元素形状，非法置 `bad` | `_slice_spans`（`L1555-L1606`）：PRD `acceptance`/`glossary`/`requirements`、图纸 `tasks`/`traces`、ARCH `layers`/`components`/`modules`/`adrs`、里程碑条目均在构造前校形状，错误统一返 `({}, {}, False)`，合法无标签对象保 `ok=True`。 | `_assert_r21_evidence_regressions`（`L3446-L3455`）：6 组非法 `null`/形状用例全返 `({}, {}, False)`，3 组合法无标签/基本对象均返 `ok=True`。 | 反 + 正，PASS |
| **P2-3** | 短引文多命中按快照缓存词元 `_str_units` | `_token_units`（`L1640-L1643`）在 `tinfo[8]["units"]` 按 `(ts, te)` 缓存 `_str_units`，`_hit_binding`（`L1718`）与 `_check_binding`（`L1744, L1748`）复用。 | `_assert_r21_evidence_regressions`（`L3457-L3470`）：256 个 `Z` 引文 `Z`（256 绑定），`spy_units.call_count` 源端 `1`、逐跳后 `2`。 | 性能/缓存计数断言，PASS |

### 保留项核对

- **R18 四例**：`5a)` U+2028（`L2745-L2772`）、`5b)` 重复 `id`（`L2773-L2843`）、`5c)` 宽引文拆分（`L2844-L2910`）、`5d)` 跨项残留短词（`L2911-L2934`）、`5e)` 无关里程碑加 U+2028（`L2935-L2966`）全部保留通过。
- **转义 / 换行 / 非 BMP / 中间版双路径**：`prefixABC ↔ prefix\u0041BC` 双向、`U+2029`、非 BMP 代理对双向（`L3472-L3486`）、`\u0041BCprefix → ABCprefix` 与 `tinfo is None`（`L2967-L2978`）、`PLAN_SCHEMA` 中间版双路径（`test_delta_confirmed_milestone_round_trip`）全部保留通过。

## 3. 验证收据

| 检查项 | 命令 | 退出码 | 结果 |
|---|---|---:|---|
| 文档评审端到端套件（16 项） | `PYTHONPATH=src E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run -v` | `0` | `Ran 16 tests in 12.437s — OK` |
| 6 个关联回归套件（159 项） | `PYTHONPATH=src E:\python\python.exe -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review` | `0` | `Ran 159 tests in 4.019s — OK` |
| 写集空白/格式检查 | `git diff --check -- src/codist/review_checks.py tests/test_doc_review_run.py` | `0` | 无输出（0 问题） |

## 4. 文件行数核对

| 文件 | 当前行数 | 上限 | 判定 |
|---|---:|---:|---|
| `src/codist/review_checks.py` | 1999 | ≤ 2000 | 通过 |
| `src/codist/doc_review.py` | 398 | 未改动 | 通过 |
| `src/codist/review_model.py` | 616 | 未改动 | 通过 |
| `src/codist/milestones.py` | 934 | 未改动 | 通过 |
| `tests/test_doc_review_run.py` | 4460 | 测试文件 | 通过 |

## 5. 口径说明

- 四类文档（PRD / ARCH / 图纸 / 里程碑）均已覆盖「原散文移入失败机器块」「上游 160 字符截断边界」「历史正文原始换行保留」与「索引失败防线」；PRD / ARCH / 图纸有效 `obj_slice` 整对象内重搜与里程碑 `req_refs` 字段级绑定仍按 R19 §6 留待后续独立模块拆分时升级。
