"""生成 DRW-0048 rev3 候选稿：只改 T01 的 REQ-184 接缝语义与 W-10 登记码。

依据：`dispatch/DRW-0048/T01/investigation-r1.md` Q5 决定清单 1。

用法（仓库根）：
    py -X utf8 dispatch/DRW-0048/rev3/make_rev3.py

不写账本、不注册；只产出 dispatch/DRW-0048/rev3/DRAW-0048.md + reviews/DRW-0048.rev3.placeholder.json。
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import drawing_schema, review_placeholder  # noqa: E402

SOURCE = ROOT / "drawings" / "DRW-0048.md"
OUT = ROOT / "dispatch" / "DRW-0048" / "rev3" / "DRAW-0048.md"
PLACEHOLDER = ROOT / "reviews" / "DRW-0048.rev3.placeholder.json"
AT = datetime.now().astimezone().isoformat(timespec="seconds")
CAP = "operator@2026-11-30:m10a-alloc-seam#DRW48-rev3"

text = SOURCE.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
if not match:
    raise SystemExit("machine block not found")
block = json.loads(match.group(1))
if block["revision"] != 2:
    raise SystemExit(f"expected revision 2, got {block['revision']}")

block["revision"] = 3

W10_NEG_CASE = (
    "撤销或过期后 allocation_valid 仍返回 true，或同夹具的既有注册门不再拒绝时，C-02 必须仍红。"
)

w10 = next(item for item in block["architecture"]["wiring"] if item.get("id") == "W-10")
w10["negative_case"] = W10_NEG_CASE
w10["negative"]["error_code"] = "E_ARCH_RATCHET_GROWTH"

t01 = next(item for item in block["tasks"] if item["task_id"] == "T01")

d04 = next(item for item in t01["deliverables"] if item.get("id") == "D-04")
d04["shape"] = (
    "REQ-184 最窄接缝：`allocation_valid(events, allocation, now)` 只判绑定授权此刻能否用于该分配——"
    "对象须 `arch/ARCH-0001` 且封套 rev 为整数版本，scope 须 `ratchet_headroom@1`，未过期未撤销。"
    "旧撤销按十进制定自身→旧精确引用→cause_seq→旧串唯一命中解析，候选按 seq 与 at 双界固定，now 只控可见性，歧义不撤。"
    "`_authorize` 保持原判据只加十进制识别。不新增事件、不改基线、不算额度。"
)

for step in t01["steps"]:
    run_id = step.get("run", {}).get("id")
    if run_id == "C-02":
        step["do"] = (
            "分别构造到期与合法撤销；注入时钟检查 now>=expires_at；list 标记并按 kind、时效和目标筛选。"
            "构造一笔绑定授权 seq 的未结算分配，先经 `arch_ratchet.allocation_valid(events, allocation, now)` 为 true，"
            "再撤销该授权并证同一分配变 false；撤销目标按「十进制定自身 → 旧精确引用 → cause_seq → 旧授权串唯一命中」解析，"
            "候选在撤销时刻按 `record.seq < revoke.seq` 且 `record.at <= revoke.at` 固定，之后重放不得改判；不能只比 list 文案。"
        )
        step["expect"] = (
            "C-02 退出 0：`AC-227/c2`；未结算分配在撤销前通过、撤销后由 REQ-184 门拒绝；"
            "另验过期标记、筛选与撤销目标不随查询时刻漂移。"
        )
    elif run_id == "C-06":
        step["do"] = (
            "构造复用同串 authorization 的两条授权；用被撤 grant.recorded 的 seq 十进制字符串作 grant_id；"
            "拒不存在或非 recorded 的 seq。旧 authorization/cause_seq 只读兼容，候选按 `record.seq < revoke.seq` 且 "
            "`record.at <= revoke.at` 固定；查询 `now` 只控制可见性、不重选目标，跨过未来授权生效点重放仍只撤它当时命中的那一笔。"
        )
        step["expect"] = (
            "C-06 退出 0：`AC-227/c6`；撤销只影响指定 seq，其它同 authorization 仍有效，且目标解释不随查询时刻改变。"
        )

# 注：`tasks[*].expected` 是冻结的验收断言，`drawing amend` 以
# `E_REVISION_DROPS_ACCEPTED` 拒改（已派发任务逐字不可改）。语义收在 D-04 shape 与
# steps[*].do/expect 里，expected 一字不动。

block["confirmation"] = {
    "by": "supervisor",
    "at": AT,
    "capability_ref": CAP,
    "drawing_hash": "0" * 64,
}
block["confirmation"]["drawing_hash"] = drawing_schema.drawing_hash(block)
digest = block["confirmation"]["drawing_hash"]

placeholder = review_placeholder.make_placeholder(
    "drawing", "DRW-0048", 3, digest,
    reason="DRW-0048 rev3：定死 REQ-184 只读接缝的撤销目标与可见性语义；W-10 登记码对齐 E_ARCH_RATCHET_GROWTH",
    target_milestone="M10A",
    created_by="supervisor",
    at=AT,
)
PLACEHOLDER.parent.mkdir(parents=True, exist_ok=True)
PLACEHOLDER.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

OUT.parent.mkdir(parents=True, exist_ok=True)
body = json.dumps(block, ensure_ascii=False, indent=2)
OUT.write_text(text[:match.start()] + "```codist-drawing\n" + body + "\n```" + text[match.end():], encoding="utf-8")
print(json.dumps({"candidate": str(OUT), "revision": block["revision"],
                  "drawing_hash": digest, "placeholder": str(PLACEHOLDER),
                  "capability_ref": CAP, "at": AT}, ensure_ascii=False, indent=2))
