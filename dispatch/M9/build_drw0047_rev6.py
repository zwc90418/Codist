"""DRW-0047 rev5 → rev6：校正 T05 的修法口径 + 修掉 W-08 的红负例。

rev5 的 T05 只写「缺 read_only 按 False」，实测不足：
  * 预算套件的桩 `SimpleNamespace(prompt=…, log_dir=…)` 同时缺 `request_id`（2 条 error）；
  * duty-breaker 用例全局 patch `channel_adapter.execute`，把评审请求也劫走，
    `review.main` 抛 StopIteration，被桥记成 E_INTERNAL（1 条 failure）。
三处修法都只在测试夹具内（wake 文件），不动断言、不改门禁。
另外 rev5 的 W-08 把「预算套件红」写成负例（expect_exit 1），T05 修好后它必然翻绿，
按 red-control 规则会新长一条缺口 —— rev6 把它改成与 W-01/W-03/W-04 同一口径的共享负例（expect_exit 0）。

（在 F:\\codist_probe 的影子树里先验证过：三处改完 15/15 与 30/30 全绿。）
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
CAP = "operator@2026-11-29:closeout-repair#DRW47R6"
REV, OF = 6, 5
REQS = ["REQ-174", "REQ-175", "REQ-178", "REQ-180", "REQ-181"]

src = root / "drawings/DRW-0047.md"
text = src.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", text, re.S)
block = json.loads(match.group(1))
assert block["revision"] == OF, block["revision"]

t05 = next(task for task in block["tasks"] if task["task_id"] == "T05")

# 冻结面（dispatched 任务）：expected / traces / done_when.evidence 逐字不动，只改口径与执行面。
t05["title"] = "唤醒边回归：预算套件的评审桩缺身份、评审请求被外层 patch 劫持"
t05["order_reason"] = (
    "M9 收口重放时发现 T04 的唤醒边回归没修净：`tests.test_supervisor_budget` 的桩是 "
    "`SimpleNamespace`，缺 `request.read_only` 与 `request.request_id`（1 fail + 2 error）；"
    "既有的 duty-breaker 用例全局 patch `channel_adapter.execute`，连评审请求也被它截走，"
    "`review.main` 抛 StopIteration 被桥记成 E_INTERNAL。三处修法都只在激活共享夹具内："
    "缺 `read_only` 按 False、缺 `request_id` 按 run_dir 名派生、评审 runner 自备只读分流；"
    "不动任何断言、不改门禁，所以另开本任务承接。"
)
t05["must_not"] = [
    "不得删除或弱化既有断言，也不得改测试的允许输入白名单或 `tests/test_supervisor_budget.py` 的用例内容",
    "不得改门禁判据、码表或任何 closure 相关规则",
    "不得改账本、图纸、评审记录、计划或队列状态",
    "不得改 `src/codist/supervisor.py` 与 `src/codist/supervisor_wake.py`",
    "不得执行任何 Git 写操作",
]
t05["deliverables"][0]["shape"] = (
    "`publish_fake_review` 对缺 `read_only` 的请求按 False、对缺 `request_id` 的请求按 "
    "`log_dir.name` 派生；`enable_host_review` 装的评审 runner 在跑 `review.main` 期间把 "
    "`channel_adapter.execute` 指向夹具的假评审适配器，使外层 `execute` patch 劫持不到评审请求；"
    "既有用例与断言一条不删"
)
t05["deliverables"][0]["infrastructure"]["reason"] = (
    "既有回归套件；只补夹具对被读对象缺省的容忍与评审分流，不改断言"
)
t05["deliverables"][1]["shape"] = "既有回归套件；T05 只跑它取证，用例内容不动（若确需改动，先停手 raise propose）"
t05["steps"][0]["do"] = (
    "改 `tests/test_supervisor_wake.py` 三处：`publish_fake_review` 读只读位时缺省按 False；"
    "`request_host_review` 的 run id 缺省时按 `request.log_dir.name` 派生；"
    "`enable_host_review` 的 in-process runner 在跑 `review.main` 期间把 "
    "`channel_adapter.execute` 指向 `self._review_adapter.execute`。不动任何断言，"
    "然后跑预算套件确认 1 failure 与 2 error 消失。"
)
t05["steps"][0]["expect"] = (
    "C-01 退出 0：`tests.test_supervisor_budget` 15 条用例全绿；"
    "`test_daemon_duty_breaker_pause_and_continue` 不再出现 E_INTERNAL `StopIteration:`；"
    "两条 `publish_fake_review` 的 error 不再出现；AC-206/c1、AC-206/c2、AC-206/c3、"
    "AC-206/c4 的既有用例仍全绿。"
)
t05["declarations"]["modified"] = [
    {"path": "tests/test_supervisor_wake.py",
     "reason": "T05：唤醒夹具容忍缺读位/缺请求身份，并让评审 runner 自备只读分流"},
]

assert len(block["tasks"]) == 5

for wiring in block["architecture"]["wiring"]:
    if wiring.get("id") == "W-08":
        wiring["negative_case"] = (
            "同一条命令 shared-by-design：唤醒收据与包投递同属 EP-02 的唤醒边（与 W-03 共用 "
            "tests.test_supervisor_wake）。若预算套件在桩缺 `read_only`/`request_id` 时仍抛 AttributeError，"
            "或外层 `execute` patch 再次劫持评审请求，预算套件必须变红。"
        )
        wiring["negative"] = {"cmd": "{python} -m unittest tests.test_supervisor_budget",
                              "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}

block["revision"] = REV
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)

body = json.dumps(block, ensure_ascii=False, indent=2)
draft = root / "dispatch/M9/DRAW-0047-rev6/DRW-0047.rev6.draft.md"
draft.parent.mkdir(parents=True, exist_ok=True)
draft.write_text(text[: match.start(1)] + body + text[match.end(1):], encoding="utf-8", newline="\n")
print("draft", draft, "revision", block["revision"], "hash", block["confirmation"]["drawing_hash"])

placeholder = root / "reviews/DRW-0047.rev6.placeholder.json"
placeholder.write_text(
    json.dumps(
        make_placeholder(
            "drawing", "DRW-0047", REV, block["confirmation"]["drawing_hash"],
            reason="rev6：校正 T05 修法口径（请求身份 + 评审只读分流），W-08 红负例改成共享负例",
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
