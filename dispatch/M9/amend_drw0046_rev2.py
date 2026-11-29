"""DRW-0046 rev1 -> rev2（--reason scope）：把 D-11 从「一行不改」改为「夹具适配」，
并在 step 1 前置「先修夹具、证明套件全绿」。

起因：DRW-0046/T01 开工即报 propose(repair)——`DRW-0045` 引入的 HostReview 强制门让既有离线夹具
（tests/test_supervisor_wake.py 21 failures + 1 error、tests/test_p2_debt_gate.py 5 failures）在
零改动基线上就红。修复必须落在测试夹具上，而 D-11 原写「一行不改」，故升版把这项写进写集。
"""

import json
import pathlib
import re
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

root = pathlib.Path(".").resolve()
sys.path.insert(0, str(root / "src"))
from codist.declarations import drawing_hash  # noqa: E402
from codist.review_placeholder import make_placeholder  # noqa: E402

tz = ZoneInfo("Asia/Shanghai")
AT = datetime.now(tz).replace(microsecond=0).isoformat()
CAP = "operator@2026-11-29:unattended-closeout#ARCH48"
REV, OF = 2, 1

src = root / "drawings/DRW-0046.md"
text = src.read_text(encoding="utf-8")
fence = "```" + "codist-drawing"
start = text.index(fence) + len(fence)
end = text.index("```", start)
block = json.loads(text[start:end])
assert block["drawing_id"] == "DRW-0046" and block["revision"] == OF, (block["drawing_id"], block["revision"])
block["revision"] = REV
task = block["tasks"][0]

fixture_shape = (
    "夹具适配（本版唯一新增授权）：把 `DirectDispatch` 的假 worker 从「在假 execute 里直调 review.main 落 @2 报告」"
    "改为经宿主桥的请求/回执（review-request-<N>.json → review-result-<N>.json）产出 @2 报告；`AC-200` 四个 case 的"
    "断言与用例结构不改；`tests/test_p2_debt_gate.py` 的 `P2Debt` 夹具同步适配；不得为让套件变绿删断言或放宽判据"
)
renamed = 0
for deliverable in task["deliverables"]:
    if deliverable.get("name") == "tests/test_supervisor_wake.py":
        deliverable["shape"] = fixture_shape
        deliverable["infrastructure"]["reason"] = "既有回归套件；本版授权只改夹具（假 worker 走宿主桥），断言不改"
        renamed += 1
assert renamed == 1, renamed

first = task["steps"][0]
first["do"] = (
    "开工先做夹具适配：把 tests/test_supervisor_wake.py 的 `DirectDispatch` 与 tests/test_p2_debt_gate.py 的 `P2Debt` "
    "假 worker 改为经宿主桥产出 @2 报告，跑 `py -m unittest tests.test_supervisor_wake tests.test_p2_debt_gate` "
    "求全绿（这一步是前置条件，不是本任务的验收）。然后写 8 条 P2 的复现用例（只调用既有公共入口，"
    "不 mock 被测逻辑）：在 tests/test_review_debt_dispute_atomic.py 追加 CLI 与 API 持锁路径一致、投影后复检重试、"
    "终态取高、E_LEDGER_BUSY 传播四类；在 tests/test_p2_debt_single_read.py 追加稳定路径单读（统计真实读取次数）；"
    "在 tests/test_p2_debt_gate.py 参数化大小写别名；在 tests/test_review_lenses.py 追加缺 rule 与 rule:null 的双向用例。"
)
if True:
    pass

block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)
body = json.dumps(block, ensure_ascii=False, indent=2)

note = (
    "\n> rev2（" + AT + "）：T01 开工即停 propose(repair)——DRW-0045 的 HostReview 强制门让既有离线夹具在零改动基线上红"
    "（supervisor_wake 21 failures + 1 error、p2_debt_gate 5 failures）。本版把 D-11 从「一行不改」改为「夹具适配」，"
    "并在第 1 步前置「先修夹具、证明三套全绿」；不改任何产品判据。\n"
)
draft_dir = root / "dispatch/M9/DRAW-0046-rev2"
draft_dir.mkdir(parents=True, exist_ok=True)
draft = draft_dir / "DRW-0046.rev2.draft.md"
before_fence = text[: text.index(fence)]
draft.write_text(before_fence + note + text[text.index(fence):start] + "\n" + body + "\n" + text[end:],
                 encoding="utf-8", newline="\n")
digest = block["confirmation"]["drawing_hash"]
print("rev", REV, "hash", digest)

placeholder = root / f"reviews/DRW-0046.rev{REV}.placeholder.json"
placeholder.write_text(json.dumps(make_placeholder(
    "drawing", "DRW-0046", REV, digest,
    reason="rev2：D-11 从只读改为夹具适配（HostReview 桥的离线夹具），第 1 步前置「先修夹具」",
    target_milestone="M9", created_by="supervisor", at=AT), ensure_ascii=False, indent=2),
    encoding="utf-8", newline="\n")
print("placeholder:", placeholder.stat().st_size, "B")

env = dict(PYTHONPATH=str(root / "src"), SYSTEMROOT="C:\\WINDOWS")
proc = subprocess.run(
    [sys.executable, "-X", "utf8", "-m", "codist.drawing", "amend", "--reason", "repair",
     "--ack-drop-accepted", "--of", str(OF), "--now", AT, "--json", str(draft.relative_to(root))],
    cwd=str(root), capture_output=True, text=True, encoding="utf-8", env=env,
)
print("exit", proc.returncode)
print((proc.stdout or "")[-3000:])
print((proc.stderr or "")[-1200:], file=sys.stderr)
