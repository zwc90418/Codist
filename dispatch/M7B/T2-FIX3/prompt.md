# M7B T2-FIX3：按 T2-FIX r1 关闭 4 P1 / 2 P2

仓库 `F:\codist`。只读评审原文：`dispatch/M7B/T2-FIX/review/codex-r1.md`。先读完它，再改代码。

## 写集（只许这些）

- `src/codist/slice_digest.py`
- `src/codist/prd_revision.py`
- `src/codist/review_checks.py`
- `src/codist/arch_evidence.py`
- `src/codist/drawing_arch_pin.py`
- `tests/test_slice_digest.py`
- `tests/test_slice_digest_backfill.py`
- `tests/fixtures/slice-digest/**`
- `dispatch/M7B/T2-FIX3/**`

**禁区**：T0/T1/T3 的源码（尤其 `ownership.py`、`drawing_codes.py`、`impact_*`、`arch_impact.py`）、`ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、Git。不要提交。

## 必须关掉的 P1

1. `drawing_arch_pin.py`：同版 `pinned_revision >= newest` 仍直接返回 clean；同版/订阅不可核也必须走 `slice_digest.verify_upstream_pin`，不可核要显式返回不可核，不得判 clean。
2. `slice_digest.py`：删整个关联 AC/组件已能拒，但真 PRD rev34 删除订阅 REQ 的 `statement` 与关联 AC 的 `criterion` 仍判 `slice_equal`；真 ARCH rev25 显式订阅不存在的 ADR 也 `slice_equal`。按对应 schema 检查两侧订阅行必填字段，并确认显式 ADR 存在；历史可选字段不强制。
3. `review_checks.py`：显式必需 pin 仅按 `(kind,id)` 去重；真实 `DRW-0002.rev23` 的 `ref` 钉 `DRW-0001.rev25`，显式清单与报告都给 rev30 时 pin-only 绑定仍为 True。对图上派生的 pin 必须核完整 `(kind,id,rev,hash)`；冲突/读不到生效范围内的消费图即拒。另 `review_checks.py:407` 消费图不可读不得当成“没有跨图依赖”。
4. `slice_digest.py`：事件只核 `object.id`/`rev`，把 PLAN rev24 事件的 `object.kind` 从 `milestone` 改 `drawing` 仍严格等价；必须同时核 `object.kind == "milestone"`。

## P2

- `slice_digest.py` 技术名：`portalocker rather than flock` 只应订阅 `flock`，不能把否定项/说明文字拆成候选名；补负例。
- 更新 `dispatch/M7B/T2-FIX3/report.md` 时如实记录本轮测试与未决问题，不要照抄旧 `02/03` 收据。

## 验收

至少跑：

```text
python -m unittest tests.test_slice_digest
python -m unittest tests.test_slice_digest_backfill
python -m unittest tests.test_m6_review
```

定向失败若是 T2 语义导致，修；不是 T2 导致的，写进报告并给证据。不要跑全量套件（会挂死）。

## 回执

写 `dispatch/M7B/T2-FIX3/report.md`：改动文件、每条 P1/P2 的修法、测试命令与退出码、剩余问题。`STATUS: fixed` 或 `partial`，不得写 done。
