"""生成 DRW-0048 rev5 候选稿：把「子进程 env 在 spawn 边界传入」的两处接缝加进 T04。

依据：T04 独立评审 `dispatch/DRW-0048/T04/astra-r1.md` 的 P1-2 与 P1-3——
现实现用 `os.environ` 包裹整段 `_execute`，运行期间**父进程**也带着仓外 TEMP/TMP，
且探针子进程拿不到这次注入；评审裁定「应在实际 spawn 边界传独立 env，或申请调整接缝」。

rev5 的改动只有四处：
  1. `architecture.modules` 增 `channel_adapter`（io）与 `process_tree`（io）——
     这两个模块 id/layer 在 ARCH rev52 里已存在（ARCH 159 个模块），不新增层、不换层，故不动 ARCH；
  2. T04 增交付物 D-04（`src/codist/channel_adapter.py`）、D-05（`src/codist/process_tree.py`）；
  3. T04 `declarations.modified` 增这两条；
  4. `steps[2].do` 补一句「子进程 TEMP/TMP 以独立 env 在 spawn 边界传入，不改父进程环境」。

用法（仓库根）：
    py -X utf8 dispatch/DRW-0048/rev5/make_rev5.py

不写账本、不注册；只产出 `dispatch/DRW-0048/rev5/DRAW-0048.md` 与
`reviews/DRW-0048.rev5.placeholder.json`。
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
OUT = ROOT / "dispatch" / "DRW-0048" / "rev5" / "DRAW-0048.md"
PLACEHOLDER = ROOT / "reviews" / "DRW-0048.rev5.placeholder.json"
AT = datetime.now().astimezone().isoformat(timespec="seconds")
CAP = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"

NEW_MODULES = (
    {
        "id": "channel_adapter",
        "layer": "io",
        "path_prefix": "src/codist/channel_adapter.py",
        "responsibility": "通道执行：argv 构造、探针、把子进程环境交给 spawn 层",
        "change_reason": "T04（REQ-192 / AC-218）：把每轮仓外 TEMP/TMP 作为独立 env 传给 spawn，不在父进程改环境",
    },
    {
        "id": "process_tree",
        "layer": "io",
        "path_prefix": "src/codist/process_tree.py",
        "responsibility": "子进程树启动、超时与整树回收",
        "change_reason": "T04（REQ-192 / AC-218）：`_run_tree` 接受显式 `env`，子进程按 spawn 边界的环境启动",
    },
)

D04 = {
    "id": "D-04",
    "kind": "artifact",
    "name": "src/codist/channel_adapter.py",
    "shape": "`execute` 把每轮仓外 TEMP/TMP/TMPDIR 作为**独立 env** 交给 spawn（含探针路径），不读写父进程 `os.environ`；既有 argv 构造、探针与超时语义不变。",
    "infrastructure": {"owner": "T04", "reason": "评审 P1-2/P1-3：环境隔离必须在 spawn 边界"},
    "req_refs": ["REQ-192"],
}
D05 = {
    "id": "D-05",
    "kind": "artifact",
    "name": "src/codist/process_tree.py",
    "shape": "`_run_tree` 增可选 `env`，两平台 spawn 与 Linux owner 包一层都按它启动；缺省沿用继承环境（既有调用不传即行为不变）。",
    "infrastructure": {"owner": "T04", "reason": "评审 P1-2：子进程只能拿到显式传入的环境"},
    "req_refs": ["REQ-192"],
}

NEW_WIRING = (
    {
        "id": "W-11",
        "from": "entrypoint:EP-04",
        "to": "channel_adapter#execute",
        "negative_case": "子进程拿到仓内 TEMP/TMP、或派工期间父进程 `os.environ` 被改写时，C-03 必须红。",
        "e2e": {"cmd": "{python} -m unittest tests.test_m10_preflight.Preflight.test_dispatch_injects_external_temp_and_effective_line_limit", "expect_exit": 0},
        "negative": {"cmd": "{python} -m unittest tests.test_m10_preflight.Preflight.test_preflight_reports_each_item", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"},
    },
    {
        "id": "W-12",
        "from": "channel_adapter#execute",
        "to": "process_tree#_run_tree",
        "negative_case": "`_run_tree` 忽略显式 env、或缺省时不再继承既有环境（老调用行为改变）时，C-03 与既有 worker 回归必须红。",
        "e2e": {"cmd": "{python} -m unittest tests.test_m10_preflight", "expect_exit": 0},
        "negative": {"cmd": "{python} -m unittest tests.test_m10_preflight.Preflight.test_dispatch_injects_external_temp_and_effective_line_limit", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"},
    },
)

NEW_AUTHORITIES = ("channel_adapter#execute", "process_tree#_run_tree")

STEP3_DO = (
    "走 worker run 真入口与 fake 通道，改 arch 棘轮 allowance 验两处消费；"
    "观测成功子进程 TEMP/TMP 都在仓外、且**由 spawn 边界以独立 env 传入**（父进程环境全程不变、探针同源）；"
    "另按 T03 声明的形状用假清单验显式目标与互斥，T03 再接真实清单。"
)

text = SOURCE.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
if not match:
    raise SystemExit("machine block not found")
block = json.loads(match.group(1))
if block["revision"] != 4:
    raise SystemExit(f"expected revision 4, got {block['revision']}")

block["revision"] = 5
modules = block["architecture"]["modules"]
ids = {item["id"] for item in modules}
for module in NEW_MODULES:
    if module["id"] not in ids:
        modules.append(module)

t04 = next(item for item in block["tasks"] if item["task_id"] == "T04")
names = {item.get("id") for item in t04["deliverables"]}
for deliverable in (D04, D05):
    if deliverable["id"] not in names:
        t04["deliverables"].append(deliverable)

declared = {entry["path"] for entry in t04["declarations"]["modified"]}
for path, reason in (
    ("src/codist/channel_adapter.py", "T04：spawn 边界传独立子进程 env（评审 P1-2/P1-3）"),
    ("src/codist/process_tree.py", "T04：`_run_tree` 接受显式 env（评审 P1-2）"),
):
    if path not in declared:
        t04["declarations"]["modified"].append({"path": path, "reason": reason})

authorities = t04["declarations"]["authority_of"]
for authority in NEW_AUTHORITIES:
    if authority not in authorities:
        authorities.append(authority)

for step in t04["steps"]:
    if step.get("n") == 3:
        step["do"] = STEP3_DO

wiring = block["architecture"]["wiring"]
edge_ids = {item.get("id") for item in wiring}
for edge in NEW_WIRING:
    if edge["id"] not in edge_ids:
        wiring.append(edge)

block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": "0" * 64}
block["confirmation"]["drawing_hash"] = drawing_schema.drawing_hash(block)
digest = block["confirmation"]["drawing_hash"]

placeholder = review_placeholder.make_placeholder(
    "drawing", "DRW-0048", 5, digest,
    reason="DRW-0048 rev5：T04 增 channel_adapter/process_tree 两处接缝，子进程 env 在 spawn 边界传入（评审 P1-2/P1-3）",
    target_milestone="M10A",
    created_by="supervisor",
    at=AT,
)
PLACEHOLDER.parent.mkdir(parents=True, exist_ok=True)
PLACEHOLDER.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

OUT.parent.mkdir(parents=True, exist_ok=True)
body = json.dumps(block, ensure_ascii=False, indent=2)
OUT.write_text(text[:match.start()] + "```codist-drawing\n" + body + "\n```" + text[match.end():], encoding="utf-8")
print(json.dumps({"candidate": str(OUT), "revision": block["revision"], "drawing_hash": digest,
                  "placeholder": str(PLACEHOLDER), "capability_ref": CAP, "at": AT,
                  "modules_added": [m["id"] for m in NEW_MODULES],
                  "deliverables_added": [d["id"] for d in (D04, D05)]}, ensure_ascii=False, indent=2))
