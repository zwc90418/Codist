from pathlib import Path

p = Path("run/m10/build_drw0048.py")
t = p.read_text(encoding="utf-8")

# 1) 每个任务只认领自己的 REQ/AC（否则每个任务都要证明全部 16 个 case）
t = t.replace('"traces": traces,\n        "touches"', '"traces": traces,\n        "touches"')
t = t.replace(
    "             traces, declaration([\"src/codist/grant.py\", \"tests/test_m10_grant.py\"], [], [])",
    "             {**traces, \"req_refs\": [\"REQ-201\"], \"ac_refs\": [\"AC-227\"]}, declaration([\"src/codist/grant.py\", \"tests/test_m10_grant.py\"], [], [\"grant#GrantCli\"])",
)
t = t.replace(
    "             traces, declaration([\"tests/test_m10_close_basis.py\"], [{\"path\": \"src/codist/drawing.py\", \"reason\": \"T02：`close_drawing` 增 `basis` 谓词与可选字段\"}], [\"drawing#close_drawing\"])",
    "             {**traces, \"req_refs\": [\"REQ-186\"], \"ac_refs\": [\"AC-212\"]}, declaration([\"tests/test_m10_close_basis.py\"], [{\"path\": \"src/codist/drawing.py\", \"reason\": \"T02：`close_drawing` 增 `basis` 谓词与可选字段\"}], [\"drawing#close_drawing\"])",
)
t = t.replace(
    "             traces, declaration([\"tests/test_m10_redispatch.py\"], [\n                 {\"path\": \"src/codist/worker.py\", \"reason\": \"T03：增 `--dispatch-target` 显式路由\"},\n                 {\"path\": \"src/codist/flow_model.py\", \"reason\": \"T03：`BLOCKED_CODES` 增 `BLOCK_NO_ROUTE`\"},\n             ], [\"worker#run\"])",
    "             {**traces, \"req_refs\": [\"REQ-190\"], \"ac_refs\": [\"AC-216\"]}, declaration([\"tests/test_m10_redispatch.py\"], [\n                 {\"path\": \"src/codist/worker.py\", \"reason\": \"T03：增 `--dispatch-target` 显式路由\"},\n                 {\"path\": \"src/codist/flow_model.py\", \"reason\": \"T03：`BLOCKED_CODES` 增 `BLOCK_NO_ROUTE`\"},\n             ], [\"worker#main\"])",
)
t = t.replace(
    "             traces, declaration([\"tests/test_m10_preflight.py\"], [{\"path\": \"src/codist/doctor.py\", \"reason\": \"T04：增 `--preflight` 与八项检查\"}], [\"doctor#main\"])",
    "             {**traces, \"req_refs\": [\"REQ-192\"], \"ac_refs\": [\"AC-218\"]}, declaration([\"tests/test_m10_preflight.py\"], [{\"path\": \"src/codist/doctor.py\", \"reason\": \"T04：增 `--preflight` 与八项检查\"}], [\"doctor#main\"])",
)

# 2) wiring 端点用可解析符号
t = t.replace('"to": "grant#main"', '"to": "grant#GrantCli"')
t = t.replace('"to": "worker#run"', '"to": "worker#main"')

# 3) flow_model 也要有一条可达边
t = t.replace(
    '        {"id": "W-04", "from": "entrypoint:EP-04", "to": "doctor#main",',
    '        {"id": "W-05", "from": "entrypoint:EP-03", "to": "flow_model#BLOCKED_CODES",\n         "negative_case": "若 `BLOCK_NO_ROUTE` 没进阻塞码闭集，`task.blocked` 会拒收它，EP-03 的 c3 必须仍红。",\n         "e2e": {"cmd": "{python} -m unittest tests.test_m10_redispatch", "expect_exit": 0},\n         "negative": {"cmd": "{python} -m unittest tests.test_m10_redispatch.Redispatch.test_block_no_route", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}},\n        {"id": "W-04", "from": "entrypoint:EP-04", "to": "doctor#main",',
)

# 4) 复用模块要写移交条目
t = t.replace(
    '        "forbidden": [',
    '        "handover": [\n            {"module": "drawing", "to_drawing": "DRW-0048", "to_task": "T02", "capability_ref": "operator@2026-11-29:m10-scope-v2#DRW48-handover"},\n            {"module": "worker", "to_drawing": "DRW-0048", "to_task": "T03", "capability_ref": "operator@2026-11-29:m10-scope-v2#DRW48-handover"},\n            {"module": "flow_model", "to_drawing": "DRW-0048", "to_task": "T03", "capability_ref": "operator@2026-11-29:m10-scope-v2#DRW48-handover"},\n            {"module": "doctor", "to_drawing": "DRW-0048", "to_task": "T04", "capability_ref": "operator@2026-11-29:m10-scope-v2#DRW48-handover"},\n        ],\n        "forbidden": [',
)

p.write_text(t, encoding="utf-8", newline="\n")
print("patched")
