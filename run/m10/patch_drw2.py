from pathlib import Path

p = Path("run/m10/build_drw0048.py")
t = p.read_text(encoding="utf-8")

t = t.replace(
    'def steps_for(ac_id: str, block: dict, intents: list[str]) -> list[dict]:',
    'def steps_for(ac_id: str, block: dict, intents: list[str], suite: str) -> list[dict]:',
)
t = t.replace(
    "            \"run\": {\"id\": f\"C-{position:02d}\", \"cmd\": case[\"cmd\"], \"expect_exit\": 0},\n        })\n    return steps",
    "            \"run\": {\"id\": f\"C-{position:02d}\", \"cmd\": case[\"cmd\"], \"expect_exit\": 0},\n        })\n"
    "    position = len(cases_for(ac_id, block))\n"
    "    steps.append({\n"
    "        \"n\": position + 1,\n"
    "        \"intent\": \"green\",\n"
    "        \"do\": f\"跑整套 `{{python}} -m unittest {suite}`：逐条 case 之外再确认同一测试模块可整批执行（入口 EP 的 invoke 就是这条命令）。\",\n"
    "        \"expect\": f\"C-{position + 1:02d} 退出 0：`{suite}` 整批全绿，且前面每条 {ac_id}/cN 的用例都在其中。\",\n"
    "        \"run\": {\"id\": f\"C-{position + 1:02d}\", \"cmd\": f\"{{python}} -m unittest {suite}\", \"expect_exit\": 0},\n"
    "    })\n"
    "    return steps",
)

for ac, suite in (
    ('"AC-227"', "tests.test_m10_grant"),
    ('"AC-212"', "tests.test_m10_close_basis"),
    ('"AC-216"', "tests.test_m10_redispatch"),
    ('"AC-218"', "tests.test_m10_preflight"),
):
    t = t.replace(
        f"steps_for({ac}, prd_block, [", f"steps_for({ac}, prd_block, [", 1
    )
t = t.replace('    ])\n    t02_steps', '    ], suite="tests.test_m10_grant")\n    t02_steps')
t = t.replace('    ])\n    t03_steps', '    ], suite="tests.test_m10_close_basis")\n    t03_steps')
t = t.replace('    ])\n    t04_steps', '    ], suite="tests.test_m10_redispatch")\n    t04_steps')
t = t.replace('    ])\n\n    tasks = [', '    ], suite="tests.test_m10_preflight")\n\n    tasks = [')
t = t.replace('"to": "flow_model#BLOCKED_CODES"', '"to": "flow_model#handle_failure"')

p.write_text(t, encoding="utf-8", newline="\n")
print("patched")
