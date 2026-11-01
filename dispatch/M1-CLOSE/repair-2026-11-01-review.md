# 修复轮复核（督导，2026-11-01）

> 对象：`dispatch/M1-CLOSE/repair-2026-11-01.md` 的 P1-2 / P1-4。施工：DSH 子代理 `d6871848`。
> 结论：**能收**。R-01…R-04 全 0；全量 **847 tests OK / 0 skip**；codex 只读复评（`稳定` / `gpt-6-astra` / high）「未发现阻断（限本轮五项）」。
> 评审日志：`F:\codist-review\repair-review.log`（仓库外）。

## 1. 两件修成了什么

| 项 | 改法 | 证据 |
|---|---|---|
| P1-2 干净 clone | `tests/test_declaration_at2.py` 增 `ABSENT_DIGEST="<absent>"` + `file_digest()`（只捕 `FileNotFoundError`）；`digest_files` 逐文件走它，**不存在也进快照** | 新测试在临时目录铺真实文件集、唯独缺 `ledger/HEAD.json`：6 键齐全、缺项 `<absent>`、两次调用相同、补内容后摘要变；`git clone` 副本全量 847 OK（负对照：起点 `2e074a2` 的同一副本 `test_declaration_at2` = 1 error） |
| P1-4 manual 到期 | 12 条 `due` → `2026-12-31`（只改 due）；`test_contract_checklist.py` 加到期即拒反例（临时 manual，`2026-12-31` 0 条、`2027-01-01` 12 条 `E_FIELD_OUT_OF_RANGE`、`manual_status(AC-02)`→`unverified`） | R-02 37 tests OK；全量 847 OK |

## 2. 督导自验

| 检查 | 结果 |
|---|---|
| R-01 `tests.test_declaration_at2` | 0，5 tests |
| R-03/R-04 全量（工作树 / 干净 clone） | 0 / 0，**847 OK / 0 skip** |
| 改动范围 | 恰好 4 个文件（test_declaration_at2、manual.jsonl、test_contract_checklist、收据） |
| 禁改路径 | `src/**`、`.gitignore`、`ledger/**`、`prd/**`、`drawings/**`、`reqdiscuss/**` 均无改动 |

## 3. 仍未解决（不是本轮能解的）

- P1-4 的**消费方**：`check_manual` / `manual_status` / `pending_manual` 在 `src/**` 仍无生产调用方（只有 `checklist.py` 定义与内部互调）；接线归 DRW-0003/M2。续期只是把日期推后，不是把规则接进收口。
- 12 条 manual 里 10 条仍是 supervisor 代签。
- `plan.milestones.json` 仍钉 PRD rev11（digest 与 rev12 相同；映射一致）。
- 账本仍无 `task.*` 事件。
- P1-1 旧机凭据、P1-3 `docs/closure` 属主、P1-5 `milestone.closed` 未动。
