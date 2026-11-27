# C10-M7 · DRW-0021/T02 r2：修 astra P1/P2

只改 `src/codist/submit.py`、`tests/test_worker_contract.py` 的 `Lifecycle`/`Submit` 与本任务夹具；必要时补 `src/codist/worker_receipt.py` 的最小接缝（先说明）。不改图纸/ARCH/根账本，不写 Git。

先读 `dispatch/C10-M7/DRW-0021/T02/codex-review-r1.md` 的 6 条 P1 与 2 条 P2，再读 `src/codist/submit.py` 全文。

## 必须完成的修复

### P1-1 外部 findings 的 `closed/resolved` 不能洗掉 P2

- `_findings` 分两类：报告内 findings 是评审者的可信记录；`submission["findings"]` 是 worker 自述，**不得**用其 `status` 证明已清。
- worker 自述 finding 的 `closed/fixed/resolved/waived` 一律按未清处理（`status="open"`），除非账本有对应的 `finding.resolved` / `finding.adjudicated`（按 `fid` 或 `id` 关联）。
- 必交 P2 集合从报告 + 外部 findings **全部 P2** 取，不论其 status；督导 waiver 只移除指定 id。
- 补测试：外部 finding 自带 `status=closed` 时仍要求 P2 申请与接收，否则拒。

### P1-2 P2 申请与接收要逐条绑定 finding 内容与报告

- 每个 P2 finding 计算 `finding_sha256 = content_hash(规范化 finding)`；移交键至少含 `report_sha256` + 每条 `{id, artifact, summary, finding_sha256}`。
- `p2_requests` 每条可带 `finding_sha256`；缺省时由匹配到的 finding 计算。请求与 finding 必须 id、severity、artifact、summary 一致，否则拒。
- 债表行只需 id/artifact/summary 与 finding 一致；`finding_sha256` 写进 `note` 的移交键，不写进 `P2-DEBT.json`（该表 schema 不允许额外键）。
- 同一 id、不同内容或不同报告摘要 → 旧接收不得复用；补测试。

### P1-3 owner/due 的最终决定权归督导

- worker 的 `p2_requests` 仍须带非空 owner/due（完整申请）。
- `accept_p2` 写表时使用**督导传入的 rows**，允许 owner/due 与申请不同（但必须过 `review_debt.validate_p2`）。
- `_require_p2` 只要求表中存在同 id、同 artifact、同 summary、status 未清的条目；不再要求 owner/due 与 worker 申请逐字相等。
- 补测试：督导改派 owner/due 后仍放行；worker 申请缺 owner/due 仍拒。

### P1-4 身份边界

- 保留 `accept_p2` 的 supervisor 角色检查；补两条测试：
  - 以 `{"role":"worker"}` 调 `accept_p2` → `E_CAPABILITY`；
  - 直接以 worker 角色 append `note.closed` → 账本拒绝（现有能力表）。
- 不要伪造 actor；测试要断言拒绝后债表与账本均无新增。

### P1-5 阶段前序不能由提交对象自报

- `submit_gate` 不再信任 `submission["completed"]`，改为从账本 `dispatch.ended` 事件推导 `completed`：同 `worker_type` 且 `stage` 的历史阶段集合；`stage_chain` 用这个集合判 PRD 前序。
- 测试 c3 必须先在临时账本写一条 `requirements`/`reqdiscuss`/`discussion` 的 `dispatch.requested→started→ended`，再提交 PRD；没有这条历史时拒。
- 代码 worker：`begin_code_review` 写一条 `note.recorded`（object `{"kind":"note","id":f"code-review:{dispatch_id}"}`，payload `{"note_id":..., "kind":"submit.code_review", "affects_current":false, "text":"reviewing"}`），`accept_code` 必须验证该 note 存在且由 supervisor 写，不能只看 `submission["status"]`。
- 补测试：没有 reviewing note 时 `accept_code` 拒；有 note 才 accepted。

### P1-6 报告要从磁盘读，不能随提交替换

- `submission["report_path"]` 必填：仓库相对路径，必须在 `reviews/` 下；`submit_gate` 读该文件字节、解析 JSON、过 `review_schema` 校验，`report_sha256 = sha256(raw bytes)`。
- 收据里的 `review.report_sha256` 必须等于该值；报告 `input.artifact.sha256` 必须等于当前制品字节。
- 测试把报告写到临时 `reviews/` 下；同一提交换一份报告文件（同 id、不同字节）应因收据摘要不符被拒。
- 不再接受内联 `report` dict 作为放行依据；可以保留 `report` 仅用于断言，但 `submit_gate` 只读 `report_path`。

### P1-7 签署绑定已提交制品与报告

- `sign` 给 `confirmation` 增加 `submission_sha256 = content_hash({artifact:{path,sha256}, report_sha256})`（讨论阶段无报告时只绑 artifact）。
- `register_submission` 重算并核对 `confirmation.submission_sha256`；不一致 → `E_CAPABILITY` 或 `E_REVIEW_RECORD_STALE`。
- 签署仍只改 `confirmation`，不得重读或改写制品字节；c6 仍绿。

### P2-1 收据判定必须证明复用

- 删掉 `_receipt` 里自行判 `config_digest` 的分支；缺收据、配置摘要不一致都交给 `worker_receipt.require_receipt_for_submit`。
- 补一条测试：monkeypatch `worker_receipt.require_receipt_for_submit` 抛 `ReceiptError`，断言 `submit_gate` 转为对应 `SubmitError`（证明不是另一套判定）。

### P2-2 阶段/类型矩阵覆盖

- 补 arch 单阶段成功提交；
- 补 management 的 `milestones` 与 `drawing` 两条并列提交门成功路径；
- 补 requirements 的 `discussion` 成功路径（已有 c1/c3 可复用）。

## 验证

```
py -m unittest tests.test_worker_contract.Lifecycle
py -m unittest tests.test_worker_contract.Submit
py -m unittest tests.test_worker_contract.Lifecycle.test_c1   # … c7
py -m unittest tests.test_worker_contract.Submit.test_c1      # … c11
```

指定回归同 r1（Types/PromptDocs/Stage/Events/Budget/Receipt/Authority/SelfReview/Docs/tests.test_dispatch_events/tests.test_skills_inventory/tests.test_m6_review）。不跑全量、不跑 `arch check`、不写 Git。

## 收据

更新 `dispatch/DRW-0021/T02/receipt.md`，加「r2 修复」一节：逐条 P1/P2 的修复点、新增测试、re-red 证据、以及 P2 移交键与债表行的前后值。日志追加到 `run/`，不要覆盖 r1 证据。

最后一行 `STATUS: done` 或 `STATUS: blocked`。
