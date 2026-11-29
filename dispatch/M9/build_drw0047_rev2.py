"""DRW-0047 rev1 -> rev2：新增 T03 承接收窄后的退出确认口径，T01 由账本 superseded 让位。

只改图纸机器块：revision=2、entry=T03、任务序 [T03, T01, T02]、T01.depends_on=["T03"]、
EP-01/EP-03 的 created_by 改为 T03、authority_of 各分一个。
T01 的 traces / expected / done_when.evidence 逐字不动（冻结字段）。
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

NOW = datetime.now(tz=timezone(timedelta(hours=8))).replace(microsecond=0)
AT = NOW.isoformat()
CAP = "operator@2026-11-29:f01-spec-narrow#DRW47"
REV, OF = 2, 1

src = root / "drawings/DRW-0047.md"
text = src.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", text, re.S)
assert match, "drawing block not found"
block = json.loads(match.group(1))
assert block["revision"] == OF, block["revision"]

tasks = {task["task_id"]: task for task in block["tasks"]}
t01, t02 = tasks["T01"], tasks["T02"]

t03 = {
    "task_id": "T03",
    "title": "评审桥收尾（spec 修订承接）：退出确认口径按真实运行边界表述，并收清 F-04/F-06 两条 P2",
    "kind": "fix-only",
    "depends_on": [],
    "order_reason": (
        "T01 已按旧 X-03 派发，但旧措辞与 DRW-0045 起就冻结的既有用例 F-02_inproc_hard_timeout_and_close"
        "（桥套件里那条不看取消信号、阻塞在 release_to.wait 上的双参 runner 子例）在 CPython 下互斥："
        "那条用例要求宿主在 3 秒内返回 timed_out，而旧 X-03 要求超时后「无残留 runner 线程」；"
        "被阻塞在同步调用里的线程无法从外部强杀，两者不可兼得。T01 的 expected 在派发后冻结"
        "（原地改会撞 E_REVISION_DROPS_ACCEPTED），既有断言又被本图 must_not 禁写，所以新增本任务："
        "接收 T01 已落地的五条桥修复，把退出确认口径改成与真实运行边界一致的表述，并收清本轮评审留下的"
        "两条可修 P2。T01 由账本 task.skipped(superseded, superseded_by=DRW-0047/T03) 让位，它已落地的"
        "改动留在工作树，作为本任务的起点与复核对象。F-05（三处报告夹具迁移）是督导已记录在案的图纸例外，"
        "不在本任务改动范围，worker 不回退生产校验、也不改回两字段夹具。"
    ),
    "prerequisite": ["prd_registered(PRD-0001,47)", "milestone_confirmed(M9)"],
    "expected": [
        {
            "id": "X-01",
            "kind": "machine",
            "run": "C-02",
            "assert": (
                "已处理轮次的同字节重投得到显式拒绝回执（带请求 sha256 与轮次），签名变化的重投与缓存丢失后"
                "重新发现可区分，不再静默返回成功。"
            ),
        },
        {
            "id": "X-02",
            "kind": "machine",
            "run": "C-02",
            "assert": (
                "completed 之前用 review_schema 校验报告结构；缺必填 rubric 或结构不符一律按拒绝回执收尾，"
                "不产生 completed 终态。"
            ),
        },
        {
            "id": "X-03",
            "kind": "machine",
            "run": "C-03",
            "assert": (
                "硬超时/关闭先向 in-process runner 传取消信号：可杀路径（生产子进程树）与响应取消的 runner "
                "必须在确认退出后才返回终态；对已声明取消但不响应的非协作 runner，宿主在有界宽限后返回，"
                "回执必须如实带 runner_exited=false 并写明原因，取消围栏必须阻断它事后发布报告，"
                "任何情况下不得把这个结果洗成成功，也不得当作下一轮的既有结论。"
            ),
        },
        {
            "id": "X-04",
            "kind": "machine",
            "run": "C-02",
            "assert": (
                "32 MiB 限额边收字节边计数，越限立即终止 git archive 生产者；不再等整个临时文件写完才生效。"
            ),
        },
        {
            "id": "X-05",
            "kind": "machine",
            "run": "C-02",
            "assert": (
                "冷恢复回执直接建议 propose 或给出真正可执行的恢复路径，不再建议必被 prior_unconfirmed 拒的"
                "下轮重投。"
            ),
        },
        {
            "id": "X-06",
            "kind": "machine",
            "run": "C-05",
            "assert": (
                "codist.arch check 的 findings 为空（无 E_ARCH_RATCHET*）；review_channel.py ≤1415 行，且本任务"
                "净增 ≤0（先腾后增，腾掉的行只能来自被判定为缺陷的分支，不得为凑行删断言）；既有断言一条未删。"
            ),
        },
        {
            "id": "X-07",
            "kind": "machine",
            "run": "C-02",
            "assert": (
                "快照限额策略不再按 unittest.mock 的内部属性（_mock_wraps 一类）切换分支：无论 subprocess.run "
                "是否被替换，越限都在写满临时目录之前被拒绝，且仍走既有 OSError 拒绝类（对应评审 F-04）。"
            ),
        },
        {
            "id": "X-08",
            "kind": "machine",
            "run": "C-03",
            "assert": (
                "请求锁内的最终证据核验（轮内束、各 changed 源码快照、前轮报告）设累计读取预算或等价时限，"
                "超限按既有拒绝类收尾，不再在锁内无界读取（对应评审 F-06）。"
            ),
        },
    ],
    "must_not": list(t01["must_not"]),
    "deliverables": json.loads(json.dumps(t01["deliverables"])),
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03", "C-04", "C-05"],
        "fail": [
            "同字节重投仍被静默返回，或签名变化与缓存丢失不能区分",
            "缺 rubric 的注入报告仍拿 completed，或冷恢复回执仍建议必被拒的下轮重投",
            "非协作 runner 的收据没有如实带 runner_exited=false，或它的事后报告没被取消围栏拦住",
            "限额仍按 unittest.mock 内部属性切换分支，或锁内证据核验仍无界读取",
            "改了写集外文件、删了既有断言，或越过 1415 行 / 净增 >0",
        ],
    },
    "traces": json.loads(json.dumps(t01["traces"])),
    "touches": [],
    "declarations": {
        "authority_of": ["review_channel#HostReview"],
        "owners": [],
        "writes": [],
        "created": [],
        "modified": [
            {
                "path": "src/codist/review_channel.py",
                "reason": "T03：取消/退出确认按 X-03 如实披露，快照限额去 mock 内省，证据核验加读取预算",
            },
            {
                "path": "tests/test_review_bridge.py",
                "reason": "T03 追加 F-04/F-06 的复现与回归用例",
            },
            {"path": "tests/test_review_channel.py", "reason": "T03 只当回归跑道跑一遍，一行不改"},
            {"path": "tests/test_m6_review.py", "reason": "T03 只当回归跑道跑一遍，一行不改"},
        ],
        "contracts": [{"name": "codist/drawing@7", "version": "7", "breaking": False}],
        "time": json.loads(json.dumps(t01["declarations"]["time"])),
        "determinism": json.loads(json.dumps(t01["declarations"]["determinism"])),
        "error_taxonomy": list(t01["declarations"]["error_taxonomy"]),
    },
    "steps": [
        {
            "n": 1,
            "intent": "red",
            "do": (
                "只新增两条复现用例（不 mock 被测判据）：一条用转发型替身（side_effect 转发到真实 subprocess.run）"
                "证明当前快照限额在替身下不生效；一条证明请求锁内的最终证据核验对轮内材料没有累计读取预算。"
                "红证落 `dispatch/DRW-0047/T03/run/C-01.out`；报告里那一行首列只写门禁编号 C-01，"
                "同行恰好一个 `run/*.out`、一个退出码、一个 sha256。"
            ),
            "expect": (
                "C-01 退出 1：经 EP-01 这条入口跑桥套件，新增的两条用例失败，失败信息点名它们的 assert；"
                "红证落在本任务目录的 run/ 下。"
            ),
            "run": {"id": "C-01", "cmd": "{python} -m unittest tests.test_review_bridge", "expect_exit": 1},
        },
        {
            "n": 2,
            "intent": "green",
            "do": (
                "改桥模块的快照生产路径：去掉按 mock 内部属性切换分支的写法，统一走同一条有界流式读取；"
                "若某条既有用例把替身打在会被新路径绕过的点上，只改替身落点、断言逐字不动，并在回执里逐条列出。"
                "先腾后增。"
            ),
            "expect": (
                "C-02 退出 0：桥回归套件全绿，限额用例在越限时立刻失败且不再依赖 mock 内省；"
                "AC-208/c1、AC-208/c2、AC-208/c4 的既有与新增用例全绿。"
            ),
            "run": {"id": "C-02", "cmd": "{python} -m unittest tests.test_review_bridge", "expect_exit": 0},
        },
        {
            "n": 3,
            "intent": "green",
            "do": (
                "改桥模块的收尾面：给请求锁内的最终证据核验加累计读取预算（或等价时限），超限走既有 "
                "system_fault 拒绝类；同时复核 X-03 的收据面（runner_exited 披露、取消围栏、message 里的原因"
                "说明），不改口径。净增必须 ≤0。"
            ),
            "expect": (
                "C-03 退出 0：锁内证据核验在上限处拒绝而不是读完；非协作 runner 的收据如实带 runner_exited=false "
                "且事后再发布被围栏拦住（AC-208/c3 的既有用例零改动全绿）。"
            ),
            "run": {"id": "C-03", "cmd": "{python} -m unittest tests.test_review_bridge", "expect_exit": 0},
        },
        {
            "n": 4,
            "intent": "green",
            "do": "跑两条只读回归跑道，一行不改。",
            "expect": "C-04 退出 0：两条跑道零改动全绿。",
            "run": {
                "id": "C-04",
                "cmd": "{python} -m unittest tests.test_review_channel tests.test_m6_review",
                "expect_exit": 0,
            },
        },
        {
            "n": 5,
            "intent": "green",
            "do": (
                "跑 ARCH 门与行数预算：finder 必须为空（warning 不算阻断）；核对桥模块 ≤1415 行且相对本轮起点"
                "净增 ≤0，超限就先腾后增再复跑。"
            ),
            "expect": "C-05 退出 0：arch findings 为空，桥模块行数不超 1415 且净增 ≤0。",
            "run": {
                "id": "C-05",
                "cmd": "{python} -m codist.arch check arch/ARCH-0001.md --root . --json",
                "expect_exit": 0,
            },
        },
    ],
}

# 冻结字段逐字不动；只补 reachability 与 authority 让位。
t01_new = json.loads(json.dumps(t01))
t01_new["depends_on"] = ["T03"]
t01_new["declarations"]["authority_of"] = ["review_channel#read_bridge_receipt"]

block["revision"] = REV
block["entry"] = "T03"
block["tasks"] = [t03, t01_new, json.loads(json.dumps(t02))]
for entrypoint in block["architecture"]["entrypoints"]:
    if entrypoint.get("created_by") == "T01":
        entrypoint["created_by"] = "T03"
    if entrypoint.get("id") == "EP-01":
        entrypoint["resolution_by"] = ["T01"]
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)

body = json.dumps(block, ensure_ascii=False, indent=2)
draft = root / "dispatch/M9/DRAW-0047-rev2/DRW-0047.rev2.draft.md"
draft.parent.mkdir(parents=True, exist_ok=True)
draft.write_text(text[: match.start(1)] + body + text[match.end(1):], encoding="utf-8", newline="\n")
print("revision", block["revision"], "hash", block["confirmation"]["drawing_hash"])
print("entry", block["entry"], "tasks", [t["task_id"] for t in block["tasks"]])
print("created_by", [(e["id"], e["created_by"]) for e in block["architecture"]["entrypoints"]])
print("draft", draft, draft.stat().st_size, "B")
print("AT", AT)

# 占位评审记录：rev2 注册前必须有一条（E_PLACEHOLDER_MISSING）。
from codist.review_placeholder import make_placeholder  # noqa: E402

placeholder = root / "reviews/DRW-0047.rev2.placeholder.json"
placeholder.write_text(
    json.dumps(
        make_placeholder(
            "drawing", "DRW-0047", REV, block["confirmation"]["drawing_hash"],
            reason=(
                "rev2：新增 T03 承接收窄后的 X-03（退出确认按真实运行边界表述），T01 由 superseded 让位；"
                "T01 的 traces/expected/done_when.evidence 逐字未动"
            ),
            target_milestone="M9", created_by="supervisor", at=AT,
        ),
        ensure_ascii=False, indent=2,
    ),
    encoding="utf-8", newline="\n",
)
print("placeholder:", placeholder.relative_to(root), placeholder.stat().st_size, "B")

# 干跑记录同步到 rev2（hash/at 两行），正文与 13 条处置不变。
dry = root / "dispatch/DRW-0047/dry-run.md"
lines = dry.read_text(encoding="utf-8").split("\n")
assert lines[0].startswith("drawing_hash:") and lines[1].startswith("at:"), lines[:2]
lines[0] = f"drawing_hash: {block['confirmation']['drawing_hash']}"
lines[1] = f"at: {AT}"
dry.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print("dry-run synced:", dry, dry.stat().st_size, "B")
