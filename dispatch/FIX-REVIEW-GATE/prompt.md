# 修第二个门禁缺陷：`prd register` 不认 `codist/review@2` 报告

## 现象（2026-11-16 复现）

PRD rev32 已生成真实 `codist/review@2` 报告 `reviews/PRD-0001.rev32.review.json`（`conclusion=pass`、`input.artifact.sha256` 与 `prd/PRD-0001.md` 字节一致、`coverage` 覆盖 152 REQ / 178 AC）。

- `py -m codist.prd confirm prd/PRD-0001.md --by agent` → **通过**（走 `prd_registration.write_confirmation` 里的 `review_checks.gates`）。
- `py -m codist.prd register prd/PRD-0001.md` → **exit 2**：
  - `E_REVIEW_RECORD_INCOMPLETE /artifact`：`artifact 必须恰好是 ['hash','id','kind','rev']`（它把 @2 报告的 `input.artifact` 当 legacy 记录在读）
  - `E_REVIEW_RECORD_INCOMPLETE /`：`评审记录缺 ['scope']`

根因：`prd.py::_review_gate`（REQ-100）只认 legacy 评审记录/占位（`review_placeholder.require_record`），不认 `@2` 报告；而同一件事在 `prd_registration.write_confirmation` 里已经由 `review_checks.gates` 判过一次。两处判定分叉，`@2` 报告在注册这一步直接判不了。

## 要做的改动（一处判定，不许两套）

1. `prd.py::_review_gate`：当 `reviews/<prd_id>.rev<rev>.review.json`（或等价的 @2 报告路径）是 `codist/review@2` 时，**交给 `review_checks.gates`** 判：用注册对象的独立 artifact（`kind/id/rev/label/path/sha256/bytes_len/scope{anchors:[],req_refs,ac_refs,tasks}`）调用 `gates(root, report=..., artifact=...)`，取 `registration.verdict`：
   - `pass` / `pass-with-notes` → 放行；
   - 其它（`fail` / 缺项 / P0/P1 未清 / stale）→ 原样返回该 gate 的 findings（block）。
2. 非 `@2` 的记录（legacy 评审记录、占位 `.placeholder.json`）保持现在的 `review_placeholder.require_record` 路径不变——历史注册不许因此判红。
3. 判据只认 `review_checks.gates` 这一处：不要在 `prd.py` 里再写一张 P0–P3 表或第二种 stale 判定。
4. 不许改 PRD/基线/账本；不许放宽任何既有判定。

## 测试（必须真跑；放 `tests/test_prd_register_review_gate.py`）

- t1 `@2` pass → `register` 成功，账本恰好多一条 `prd.registered`。
- t2 `@2` 带 P1 finding（未闭环）→ `register` 拒绝，且拒绝信息来自 `gates`（`E_MILESTONE_NOT_READY` 或 gate 的拒绝码）。
- t3 `@2` 绑定的 `sha256` 与文件字节不符（stale）→ `register` 拒绝。
- t4 只有 `.placeholder.json`（无 @2 报告）→ 仍按 legacy 路放行（既有行为不变）。
- t5 legacy `prd-review@1` 记录 → 行为与 t4 一致（既有兼容不回归）。

用临时根与假账本，不碰真实仓库的 `ledger/`、`prd/REGISTRY.json`、`reviews/`。

## 验收命令

```
{py} -m unittest tests.test_prd_register_review_gate
{py} -m unittest tests.test_prd_register tests.test_prd_register_baseline tests.test_prd_registration tests.test_review_gate tests.test_m6_review
{py} -m codist.doctor --skills
```

真仓库的 `prd register` 由督导跑，worker 不要跑。

## 现场说明

仓库处于 **PRD rev32 未注册**的中间态：PRD 文件与基线已是 rev32，registry/账本仍 rev31（正是被这个缺陷挡住）。全量套件里凡以 plan/registry 对比 PRD 版本的用例可能因中间态失败——请分开归因，不得为绿放宽断言。

## 硬规矩

- 只改 `src/codist/prd.py` 与新增测试。
- 自评审 `codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o self-review.md -`，P0/P1/P2 修到 0。
- `report.md` 写清：改了哪几行、t1–t5 结果、全量套件失败逐条归因。
