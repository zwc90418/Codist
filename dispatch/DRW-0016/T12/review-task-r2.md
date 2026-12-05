# DRW-0016/T12 只读评审 r2（复核 r1 的 7 P1 + 4 P2）

你是评审者。**只读**，不要运行测试套件，不要改文件。工作区 `F:\codist`。

r1 的结论在 `dispatch/DRW-0016/T12/codex-r1.md`（7 个 P1 + 4 个 P2，结论不可收口）。
本轮已按 r1 逐条修改；请**逐条复核是否真的关闭**，并重新回答
`dispatch/DRW-0016/T12/review-task-r1.md` 的七问。仍然只报 P0/P1/P2 真问题，没有就 0/0/0。

## r1 的 P1 与本轮改动（请核对实现与测试）

1. `prd_registration.write_confirmation` 缺报告绕过 → `review-aware` 根（存在
   `reviews/`）没有评审记录即 `RegistrationRefused`；纯 T05 直签夹具根（没有
   `reviews/`）仍走旧路径，但共享表有未清 P0/P1/形状问题也拒绝。
   测试：`ReviewGatesConsumers.test_c2b_missing_review_in_review_aware_root_is_refused`。
2. `review.py` `__main__` 早于新函数 → 已把 `if __name__ == "__main__"` 移到文件末尾；
   `py -m codist.review status --root .` 实测可跑。
3. 注册门不核实际绑定 → `review_checks._check_claimed_binding`：报告 `input.artifact`
   的 sha256/bytes_len 钉到盘上字节、材料哈希逐条复核、上游 pin、rubric、独立
   `artifact.scope` 与报告 coverage 逐项核；`write_confirmation` 传真实字节、
   `sha256`、`bytes_len` 与 PRD 的 REQ/AC scope。
   测试：`ReviewGates.test_c10_claimed_binding_is_checked`、
   `ReviewGatesConsumers.test_c2`。
4. argued 裁决前可直接核销 → `review_debt.close_p2` / `set_status` 在
   `status=argued` 且账本没有 `finding.adjudicated` 时抛 `E_DECISION_MISSING`。
   测试：`ReviewArgue.test_c2` 先断言核销被拒，再由测试替 M7 落一条
   `finding.adjudicated` 后才核销。
5. 重复登记降级 → `add_rows` 用既有 `escalate` 取高，已 closed/waived 不回退，
   argued 保持 argued。测试：`ReviewGates.test_c9_repeat_registration_cannot_lower_severity`。
6. 无摘要计划绑定不核 pin/计数 → 抽出 `_plan_pin_count_problem`，
   `_milestone_content_hash` 与 `plan_binding` 共用（有/没有摘要都核）。
   测试：`ReviewGates.test_c5`/`test_c6`/`test_c7`。
7. 最新评审抹掉旧拆分建议 → `split_decision_problems` 累计**所有**历史
   `*.review.json` 的 split 候选（按 `(prd_id, req_id)` 去重），裁决也按
   `(prd_id, req_id)` 隔离（`_split_decisions`）。
   测试：`ReviewHistory.test_c3`（rev2 只重报 REQ-02，REQ-01 仍被要求裁决）。

## r1 的 P2 与本轮改动

1. 摘要降级未进真实门结果 → `gates` 现在对 `artifact` 调 `binding_report`，结果在
   `gates(...)["binding"]`，计划债行进入 `registration["debt"]`；测试直接用
   `gates(..., artifact=...)` 断言，不再手工拼。见 `ReviewGates.test_c6`。
2. 豁免到期没有执行语义 → `review_debt.cleared(item, now=...)`：
   `waived` 只在 `now < expires_at` 时解除阻塞；`now` 缺失按未清（fail-closed）。
   `closure.check/confirm` 把 CLI 的 `now` 传进 `_review_debt_gate`/`gates`。
   测试：`ReviewGates.test_c8`（未过期放行、过期/缺 now 拒）。
3. waived 三道门解释不一致 → `review_checks._open` 改为统一调用
   `review_debt.cleared`；转债时保留 waiver，没有 waiver 的 waived 降回 open。
   测试同上（有效豁免 P1 不挡派工）。
4. 不同 PRD 拆分裁决串用 → `_split_decisions` 键改为 `(prd_id, req_id)` 并绑定
   文件名里的 PRD。

## 额外核对

- `plan_digest` 的生产侧：`milestones.py` confirm payload 追加
  `sha256(canonical_bytes(plan))`；`ledger_shapes` + `ledger_core` 的 optional 同源。
  `ReviewGates.test_c7` 真跑 `milestones.main confirm` 后核对事件摘要 == 写盘计划。
- `reviews/P2-DEBT.json` 仍是 `items: []`；没有把任何 P2 停进债表给自己过门。
- 全量测试与证据在 `dispatch/DRW-0016/T12/run/`；本轮会重跑并更新 `gates.log`。

## 输出

```
P0: ...
P1: ...
P2: ...
结论: 可以收口 / 不可收口
```

只报真问题。
