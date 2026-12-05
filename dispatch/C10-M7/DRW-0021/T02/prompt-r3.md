# C10-M7 · DRW-0021/T02 r3：reviewing 事件改用 review.requested

r2 只剩 `Lifecycle.c7` 阻塞：`begin_code_review` 试图让 supervisor 写 `note.recorded`，能力表只允许 worker，正确拒绝。不要改能力表，改用已允许 supervisor 的 `review.requested`。

## 改动

1. `src/codist/submit.py`：
   - `begin_code_review(root, submission, *, actor)`：supervisor 把 completed 代码提交推进到 reviewing 时，追加 `review.requested`：
     - `object = {"kind":"review","id":f"code:{dispatch_id}"}`
     - `payload = {"review_id": f"code:{dispatch_id}", "dispatch_id": dispatch_id, "package": {"artifact": submission["artifact"]}, "channels": [], "rubric": "codist/review-rubric@1", "checklist": {}}`
     - 同 `(review_id, dispatch_id)` 已有事件时返回既有事件，不重复追加；仍是 supervisor 角色，worker → `E_CAPABILITY`。
   - `accept_code` 不再看 `submission["status"]` 作为唯一凭据：必须存在同 `dispatch_id`、`actor.role=="supervisor"` 的 `review.requested` 事件（object `review`，payload `review_id` 匹配）才允许 accepted；没有 → `E_STAGE_SKIP`。
   - `begin_code_review` 的 `submission` 仍须是 completed 且无 report；返回 `{"status":"reviewing","review_id":...}` 或既有事件摘要（测试只断言状态与事件）。
2. `tests/test_worker_contract.py` 的 `Lifecycle.test_c7`：
   - completed → `begin_code_review` 后账本必须出现一条 `review.requested`（supervisor）；
   - 没有该事件时 `accept_code` 拒；
   - 有事件 + `type=code` 报告 + 内容哈希绑定 → accepted；
   - 重复 `begin_code_review` 不追加第二条。

## 验证

```
py -m unittest tests.test_worker_contract.Lifecycle
py -m unittest tests.test_worker_contract.Submit
py -m unittest tests.test_worker_contract.Lifecycle.test_c1   # … c7
py -m unittest tests.test_worker_contract.Submit.test_c1      # … c11
```

指定回归同 r1（Types/PromptDocs/Stage/Events/Budget/Receipt/Authority/SelfReview/Docs/tests.test_dispatch_events/tests.test_skills_inventory/tests.test_m6_review）。不跑全量、不跑 `arch check`、不写 Git。

## 收据

在 `dispatch/DRW-0021/T02/receipt.md` 追加「r3 reviewing 事件」一节：说明 r2 阻塞原因、`review.requested` 的事件形状、`accept_code` 的新凭据、两次 begin 的幂等证据；把 `STATUS: blocked` 改为 `STATUS: done`（保留 r2 的阻塞记录作为历史）。日志追加到 `run/`。

最后一行 `STATUS: done` 或 `STATUS: blocked`。
