# PRD-0001 rev47（r3 复审）

- `prd/PRD-0001.md` sha256 `9bc07ba0502de8856f6fae1642cdc030383fe2c49b32fd92c52cd801a5cec236`
- `prd/PRD-0001.rev47.json` sha256 `5cbd2083135daaba6af8f74334e391580060a0fab4c6b0fffa2b1a1e014b5703`
- 与 rev46 相比只改 REQ-182 与 AC-208 两条的措辞；rev43 的 181 REQ / 207 AC 仍逐字不变。

## REQ-182（改后）

```json
{
  "acceptance": [
    "AC-208"
  ],
  "origin": "user",
  "req_id": "REQ-182",
  "source_refs": [
    "codist/2026-11-29-review-execution-bridge#02"
  ],
  "statement": "评审执行：worker 触发、宿主执行。worker 写 dispatch/<TASK>/review-request-<N>.json（字段见 AC-208），宿主窗口内代跑既有 codist.review run，回执写同目录 review-result-<N>.json；报告仍落 reviews/<dispatch>.json（第 N 轮 -rN），只读并绑制品哈希；组/模型由 agents.json 定，rubric 沿用 review 的固定 rubric；worker 不得指定组/模型/rubric/报告路径或 waive；缺项或绑定不符一律拒且不起进程，超时即收尾并杀残留。"
}
```

## AC-208（改后）

```json
{
  "ac_id": "AC-208",
  "criterion": "c1 绑定校验：请求缺少 task/dispatch_id/run_id/round，或 run_id 与当前执行不符、轮次超过 max_self_review_rounds、同一轮重复投递 → 拒（E_FIELD_OUT_OF_RANGE），不启动评审进程、不产报告；type 可省略（省略即按 code 处理，缺省发生在宿主读取时，因此不算缺项）。c2 选组不旁路：宿主执行的就是既有 codist.review run——通道组与模型由 agents.json 决定、rubric 由 review_schema.RUBRIC 固定（不是 agents.json 字段，worker 也无权指定），报告落 reviews/<dispatch>.json（第 N 轮 -rN）；worker 若携带组/模型/rubric/报告路径字段，宿主忽略该字段、照常按配置启动评审并在回执里记 ignored_fields（不因这些字段拒绝整次请求，也不采用它们的值）。c3 收尾：单次执行硬超时（默认 900 秒）以可区分回执收尾，会话退出后无残留评审进程。c4 新路径在 fake 通道下离线可跑，不访问网络。四个用例由 DRW-0045/T01 交付，交付前 tests/test_review_bridge.py 尚不存在，本条的用例目标只作待交付登记（注册门对不可达目标只报警告）。",
  "verify": {
    "cases": [
      {
        "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_bad_binding_rejected",
        "expect_exit": 0,
        "id": "c1"
      },
      {
        "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_group_choice_ignored",
        "expect_exit": 0,
        "id": "c2"
      },
      {
        "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_timeout_and_no_orphan",
        "expect_exit": 0,
        "id": "c3"
      },
      {
        "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_offline_fake_channel",
        "expect_exit": 0,
        "id": "c4"
      }
    ],
    "kind": "cases"
  }
}
```

## 20 条条款判定的绑定字段（抽样 3 条 + 字段齐全统计）

```json
{
  "codist/2026-11-29-review-execution-bridge#01#c01": {
    "anchor": "codist/2026-11-29-review-execution-bridge#01",
    "digest": "cb88ef44c656e633",
    "full_digest": "67c0eaeebc28c038",
    "kind": "bullet",
    "reason": "背景叙述：记录实测证据与调查结论，不是可执行需求",
    "section_digest": "4ad19e70a1acabc6",
    "text": "worker 的 codex argv 固定带 `--sandbox workspace-write`，该沙箱约束所有子进程；嵌套 codex 连不出网，实测停在",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#01#c02": {
    "anchor": "codist/2026-11-29-review-execution-bridge#01",
    "digest": "7067f749e21687c5",
    "full_digest": "e75b8490c3061cc4",
    "kind": "bullet",
    "reason": "背景叙述：记录实测证据与调查结论，不是可执行需求",
    "section_digest": "4ad19e70a1acabc6",
    "text": "打开 `sandbox_workspace_write.network_access=true` 后 Windows 沙箱确实从 offline 切到 online，但同一公开",
    "verdict": "out_of_scope"
  },
  "codist/2026-11-29-review-execution-bridge#01#c03": {
    "anchor": "codist/2026-11-29-review-execution-bridge#01",
    "digest": "1d50e24c946057e1",
    "full_digest": "833a6f645c06cfba",
    "kind": "bullet",
    "reason": "背景叙述：记录实测证据与调查结论，不是可执行需求",
    "section_digest": "4ad19e70a1acabc6",
    "text": "把嵌套进程的 `CODEX_HOME` 放进工作区只解决目录写权限；把认证文件放进 worker 可写目录等于向 worker 暴露凭据。",
    "verdict": "out_of_scope"
  }
}
```

缺绑定字段的条款数：0

