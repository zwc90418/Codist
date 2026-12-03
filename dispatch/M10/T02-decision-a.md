# T02 根治路线裁定：采纳方案 A，并按三处「便宜化」改造

> 依据：`dispatch/M10/T02-ROOT-CAUSE-AND-PLAN.md`（独立调查）、`dispatch/DRW-0056/T02/astra-r31.md`、`dispatch/M10/T02-SAGA.md`。
> 性质：督导裁定。不含四禁区动作；不新增需求、不改 ADR / 层 / 层边、不缩小范围、不免 P2。

## 0. 裁定

1. **采纳方案 A**：保留 S4 判据不换代；给 `doc-review-exec@1` 补 `upstream_materials` 受信绑定；把单读会话与 S4 证明拆成 `doc_snapshot.py` / `doc_delta.py`；`DRW-0056` 走 `repair` 升 rev2。
2. **不采纳 S0（取消继承 / 一律重审）**，也不采纳「原地补丁」。理由见 §2。
3. **伪历史口径选 ①**：移除 `93d35d70` 双轨兼容分支。该提交标题即「WIP（未受理）：三条施工线停机快照」，且全仓 `reviews/` 470 份 JSON 中含 `doc_receipt` / `doc-review-exec` 的为 **0** 份，不存在需兼容的生产收据。

## 1. 督导独立复核（不只采信报告）

| 报告论断 | 我的复核结果 | 结论 |
|---|---|---|
| 仓内无 `@1` 生产收据 | 470 份 JSON，命中 0 | 成立 |
| `93d35d70` 是未受理快照 | `git log` 标题一致 | 成立 |
| 1933 / 495 / 1202 行越顶 | 实测 `review_checks=1933`（顶 1817）、`doc_review=495`（顶 400）、`review_model=616`（顶 616） | 成立 |
| `pair_shard` 可缺省 | `doc_review.py:414` `("pair_shard" not in plan or ...)` | 成立 |
| 入口兜底码不在闭集 | `doc_review.py:425` 默认 `E_RUBRIC_FACTS_UNREADABLE`；`review_schema.CODES` 无此码，`finding()` 直接 `raise ValueError` | 成立 |
| `read_once` 吞 `OSError` 且错误文案无人读 | `review_checks.py:1433-1437`，全仓无 `files[rel][1]` 消费点 | 成立 |
| `role="doc"` 吞 stale | `:1482` 吞 `StoreError`；`:1485` 用 `_` 丢弃 prd 的 stale findings | 成立 |
| 先读 `.raw` 才做身份对账 | `:1767-1775`，缺 `.raw` 走 `except (OSError, KeyError): return None, []` | 成立 |

结论：报告的 9 项 R31 与 2 项潜伏缺陷**条条有源码底**，可据以施工。

## 2. 为什么只剩 A

- **B（原地补）物理不可行**：`review_checks.py` 已 1933 行、硬顶 1817；`doc_review.py` 495、硬顶 400。不拆文件，验收时必因 `done_when.fail` 的红线被拒，与修不修得好无关。
- **C（S0）违规**：`REQ-208` 与 `reqdiscuss/codist/2026-12-01-m10b-doc-review.md#03` 明文禁止把未改项当「本轮重审」或「缺口」；`AC-234/c3`、`DRW-0056` 的 `C-03`/`X-03` 要求「等价换钉不得仅因换版拒绝」。走 S0 触四禁区①③，且会打断 PRD rev53 的注册路径。

## 3. 三处便宜化（不降低根治标准）

1. **前置不做 ARCH 升版**：用本图 rev1 已写明的先例（`arch.module.provisional`，rev67 曾据此挂 `review_transport`）把 `doc_snapshot`、`doc_delta` 先挂到 `service`，收口时再登记 ARCH rev71。省掉一轮 amend + `plan.milestones.json` 重钉 + `next --preflight` 阻塞。
2. **一轮两段提交**：commit-1 纯搬迁（测试一行不改，全绿即证明行为等价）；commit-2 才改语义与加测试。把「搬家」与「改判据」分开，R32 若再失败能立刻定位是搬迁错还是判断错。
3. **口径① 删伪历史双轨**：只删「仅覆盖已删 legacy 路径」的测试，并在 `report.md` 列清单；覆盖 S4 正反例的断言一条不许删。

## 4. 报告未强调、但必须同轮处理的两件

1. **`review_store.py` 不在 rev1 写集**，而 R29/R30 已改（现 1202 行）。rev2 必须补登记 `review_store.py`、`doc_snapshot.py`、`doc_delta.py` 到 `created`/`writes` 与上限表，否则图纸与账本对不上。
2. **`doc_review.py` 的 400 硬顶**要先靠迁出既有分片/窗口代码腾位（`plan_content_shards` 随分片校验迁走；`shard_char_windows` / `replay_shard_plan` / `build_window_span` 确认无消费者后删除），再改 `_plan_matches` 与错误码闭集。

## 5. 施工纪律（写进 R32 提示词）

- 新模块 `≤400` 行，正常排版；禁止分号压行、禁止多层三元表达式堆行。
- 不允许新增跨层依赖；`doc_review` 不得反向导入 `review_checks`（防环）。
- 单读测试必须同时拦截 `Path.read_bytes`、`Path.read_text`、`Path.open`，覆盖 `prd`（baseline/delta）、`arch`、`drawing`、`milestones` 四类。
- `exec` 身份对账必须在读 `.raw` 之前完成；`PermissionError` 一律阻断，不降级为缺件。
- `review_store.py` 字节接口：`sha256` 只对原始字节；仅 ARCH 解析视图做 `\r\n`/`\r` → `\n` 归一。

## 6. 验收门（缺一不受理）

1. `C-01..C-04` 与 `tests.test_doc_review_run` 全绿；6 组关联回归全绿。
2. 行数：`doc_snapshot ≤400`、`doc_delta ≤400`、`doc_review ≤400`、`review_checks ≤1817`、`review_store ≤1293`、`review_model ≤616`。
3. `python -m codist.arch check arch/ARCH-0001.md --root .` 退出码 0（临时模块靠 provisional 事件覆盖）。
4. 独立只读 `gpt-6.2-astra`（high）复审 `P0=0, P1=0`。
