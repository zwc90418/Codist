"""DRW-0047 rev4 → rev5：新增 T05（唤醒边回归：预算套件 stub 漂移）。

收口重放发现：T04 把 `publish_fake_review` 改成读 `request.read_only`，而 `tests/test_supervisor_budget`
传的 stub 是 `SimpleNamespace`、没有该字段，整套 1 fail + 2 error；T04 的证据命令没包含这个套件。
T05 只放宽被读对象的取值方式（缺省按 False），不动断言、不改门禁。

（债表只读面那处红项落在 DRW-0044 的模块面里，另开任务，不在本图。）
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(r"F:\codist")
sys.path.insert(0, str(root / "src"))
from codist.declarations import drawing_hash  # noqa: E402
from codist.review_placeholder import make_placeholder  # noqa: E402

NOW = datetime.now(tz=timezone(timedelta(hours=8))).replace(microsecond=0)
AT = NOW.isoformat()
CAP = "operator@2026-11-29:closeout-repair#DRW47"
REV, OF = 5, 4
PRD = {"id": "PRD-0001", "rev": 47, "hash": "71a06c7ec40ebb6caaf55e0275a4fb045fd86f8bb7c95502084fe720d1739ae9"}
REQS = ["REQ-174", "REQ-175", "REQ-178", "REQ-180", "REQ-181"]

src = root / "drawings/DRW-0047.md"
text = src.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", text, re.S)
block = json.loads(match.group(1))
assert block["revision"] == OF, block["revision"]
block["tasks"] = [task for task in block["tasks"] if task["task_id"] != "T05"]
block["architecture"]["wiring"] = [w for w in block["architecture"]["wiring"] if w["id"] != "W-08"]

W08 = {
    "id": "W-08",
    "from": "entrypoint:EP-02",
    "to": "supervisor#_wake_receipt",
    "negative_case": (
        "同一条命令 shared-by-design：唤醒收据与包投递同属 EP-02 的唤醒边（与 W-03 共用 "
        "tests.test_supervisor_wake）。若预算套件对 `request.read_only` 缺省的请求仍抛 AttributeError，"
        "本边负例必须仍红。"
    ),
    "e2e": {"cmd": "{python} -m unittest tests.test_supervisor_wake", "expect_exit": 0},
    "negative": {"cmd": "{python} -m unittest tests.test_supervisor_budget", "expect_exit": 1,
                 "error_code": "E_FIELD_OUT_OF_RANGE"},
}

T05 = {
    "task_id": "T05",
    "title": "唤醒边回归：预算套件的评审请求桩缺只读位",
    "kind": "fix-only",
    "depends_on": ["T04"],
    "order_reason": (
        "M9 收口重放证据时发现：T04 把 `publish_fake_review` 改成读 `request.read_only`，"
        "而 `tests/test_supervisor_budget` 传的 stub 是 `SimpleNamespace`、没有该字段，整套 1 fail + 2 error；"
        "T04 的证据命令没包含这个套件，所以放过去了。修法只放宽被读对象的取值方式（缺省按 False），"
        "不动任何断言、不改门禁，所以另开本任务承接。"
    ),
    "prerequisite": ["prd_registered(PRD-0001,47)", "milestone_confirmed(M9)"],
    "expected": [
        {
            "id": "X-01",
            "kind": "machine",
            "run": "C-01",
            "assert": (
                "`tests.test_supervisor_budget` 15 条用例全绿：原先 1 条 failure 与 2 条 error 消失；"
                "`read_only` 的语义仍是「评审请求是否只读」，取不到时按 False 处理而不是抛 AttributeError。"
            ),
        },
        {
            "id": "X-02",
            "kind": "machine",
            "run": "C-02",
            "assert": "`tests.test_supervisor_wake` 30 条用例全绿，T04 新增的替换包用例仍在且仍绿。",
        },
        {
            "id": "X-03",
            "kind": "machine",
            "run": "C-03",
            "assert": "`codist.arch check` 的 findings 为空；两个被测套件的既有断言一条不删。",
        },
    ],
    "must_not": [
        "不得删除或弱化既有断言，也不得改测试的允许输入白名单",
        "不得改门禁判据、码表或任何 closure 相关规则",
        "不得改账本、图纸、评审记录、计划或队列状态",
        "不得改 `src/codist/supervisor.py` 与 `src/codist/supervisor_wake.py`",
        "不得执行任何 Git 写操作",
    ],
    "deliverables": [
        {
            "id": "D-01",
            "kind": "artifact",
            "name": "tests/test_supervisor_wake.py",
            "shape": "`publish_fake_review` 读请求只读位时允许缺省（按 False），既有用例与断言一条不删",
            "infrastructure": {"owner": "T05", "reason": "既有回归套件；只放宽被读对象的取值方式，不改断言"},
            "req_refs": REQS,
        },
        {
            "id": "D-02",
            "kind": "artifact",
            "name": "tests/test_supervisor_budget.py",
            "shape": "既有回归套件；T05 只跑它取证，文件内容不动",
            "infrastructure": {"owner": "T05", "reason": "既有回归套件，仅作证据复用"},
            "req_refs": REQS,
        },
    ],
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03"],
        "fail": [
            "预算套件仍 1 fail 或 2 error",
            "为过测试删了断言、改了白名单，或放宽了门禁",
            "唤醒套件出现连带回归，或 arch findings 非空",
        ],
    },
    "traces": {"prd": PRD, "req_refs": REQS, "ac_refs": ["AC-206"]},
    "touches": [],
    "declarations": {
        "authority_of": ["supervisor#_wake_receipt"],
        "owners": [],
        "writes": [],
        "created": [],
        "modified": [
            {"path": "tests/test_supervisor_wake.py", "reason": "T05：publish_fake_review 读请求只读位时允许缺省"},
        ],
        "contracts": [{"name": "codist/drawing@7", "version": "7", "breaking": False}],
        "time": {"clock": "用例注入固定时钟，不读系统墙钟", "tz": "Asia/Shanghai",
                 "snapshot": "同一事件流下重放结果、拒绝码与唤醒收据确定性重放"},
        "determinism": {"sort_keys": True, "clock": "注入时钟",
                        "input_hash": "唤醒收据按 canonical 键序比较"},
        "error_taxonomy": ["business_reject", "input_error", "system_fault"],
    },
    "steps": [
        {
            "n": 1,
            "intent": "green",
            "do": (
                "改 `tests/test_supervisor_wake.py` 的 `publish_fake_review`：读请求只读位时允许缺省（缺省按 "
                "False），不动任何断言；跑预算套件确认 1 failure 与 2 error 消失。"
            ),
            "expect": (
                "C-01 退出 0：`tests.test_supervisor_budget` 15 条用例全绿，"
                "`test_daemon_duty_breaker_pause_and_continue` 与两条 `publish_fake_review` error 均不再出现；"
                "AC-206/c1、AC-206/c2、AC-206/c3、AC-206/c4 的既有用例仍全绿。"
            ),
            "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_supervisor_budget", "expect_exit": 0},
        },
        {
            "n": 2,
            "intent": "green",
            "do": "跑唤醒套件确认没有连带回归：`{python} -m unittest tests.test_supervisor_wake`。",
            "expect": (
                "C-02 退出 0：唤醒套件 30 条用例全绿，T04 新增的替换包用例仍在且仍绿。"
            ),
            "run": {"id": "C-02", "cmd": "{python} -m unittest tests.test_supervisor_wake", "expect_exit": 0},
        },
        {
            "n": 3,
            "intent": "green",
            "do": "跑 ARCH 门：`{python} -m codist.arch check arch/ARCH-0001.md --root . --json` 的 findings 必须为空。",
            "expect": "C-03 退出 0：arch findings 为空（无 E_ARCH_RATCHET*），四个 supervisor 模块行数预算不变。",
            "run": {"id": "C-03", "cmd": "{python} -m codist.arch check arch/ARCH-0001.md --root . --json",
                    "expect_exit": 0},
        },
    ],
}

block["architecture"]["wiring"].append(W08)
for entrypoint in block["architecture"]["entrypoints"]:
    if entrypoint.get("id") == "EP-02":
        entrypoint["resolution_by"] = ["T04", "T05"]
block["tasks"].append(T05)
block["revision"] = REV
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)

body = json.dumps(block, ensure_ascii=False, indent=2)
draft = root / "dispatch/M9/DRAW-0047-rev5/DRW-0047.rev5.draft.md"
draft.parent.mkdir(parents=True, exist_ok=True)
draft.write_text(text[: match.start(1)] + body + text[match.end(1):], encoding="utf-8", newline="\n")
print("draft", draft, "revision", block["revision"], "hash", block["confirmation"]["drawing_hash"])

placeholder = root / "reviews/DRW-0047.rev5.placeholder.json"
placeholder.write_text(
    json.dumps(
        make_placeholder(
            "drawing", "DRW-0047", REV, block["confirmation"]["drawing_hash"],
            reason="rev5：新增 T05 修唤醒边回归（预算套件评审请求桩缺只读位）",
            target_milestone="M9", created_by="supervisor", at=AT,
        ),
        ensure_ascii=False, indent=2,
    ),
    encoding="utf-8", newline="\n",
)
dry = root / "dispatch/DRW-0047/dry-run.md"
lines = dry.read_text(encoding="utf-8").split("\n")
lines[0] = f"drawing_hash: {block['confirmation']['drawing_hash']}"
lines[1] = f"at: {AT}"
dry.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print("placeholder + dry-run synced; AT", AT)
