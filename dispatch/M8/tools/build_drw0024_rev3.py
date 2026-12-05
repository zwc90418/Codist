"""生成 DRW-0024 **rev3** 候选：把 rev2 的"重钉 rev30"换成"重钉 rev31"，正文补一节 rev3 说明。

为什么还有 rev3：rev2 是我误跑 `drawing check --stage full` 注册进去的（它写 `drawing.validated` +
`drawings/DRW-0024.rev2.json`，不是纯自检）。rev2 的内容本身是我验证过要签的那一版，只是那时 ARCH
头还是 rev30；rev31 落地后必须再钉一次。账本是 append-only，所以**不擦** rev2，而是升 rev3。

用法：py -X utf8 dispatch/M8/tools/build_drw0024_rev3.py    # 默认取账本里最新的 arch.registered
"""

from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import declarations  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

DOC = ROOT / "drawings/DRW-0024.md"
OUT = ROOT / "dispatch/M8/M8B/DRW-0024.rev3.md"
BLOCK_OUT = ROOT / "dispatch/M8/M8B/DRW-0024.rev3.block.json"
CAP = "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签#DRW-0024-rev3-repin-rev31"
AT = "2026-11-24T14:05:00+08:00"

OLD_ARCH_ROW = "| ARCH | ARCH-0001 rev31（rev30 转正 10 个模块、rev31 转正最后 3 个并把棘轮基线按实测重冻；本图 rev2 重钉到 rev31） |"
NEW_ARCH_ROW = "| ARCH | ARCH-0001 rev31（rev30 转正 10 个模块、rev31 转正最后 3 个并把棘轮基线按实测重冻；本图 rev3 钉 rev31） |"

SECTION = """## 7. rev3 变更说明（2026-11-24：重钉 ARCH rev31）

> rev2 注册时 ARCH 头还是 **rev30**（rev31 的整份基线重冻排在五件工具修补之后）。rev31 落账后，
> 本图若还钉 rev30 就会在收口批被判 `E_ARCH_STALE`（rev31 不是"注册早于最新 ARCH"的豁免对象）。
> 本版做两件事：`architecture.arch` **rev30 → rev31**；外加**一处声明勘误**——`T02.declarations` 里的 `tests/review_fakes.py` 从 `modified` 移到 `created`
> （干跑实测：该文件在 `c8e5558` 的父树里不存在，是新建；rev2 错分，督导授权在本版改正）。
> 范围、任务、AC、消费边一字不动。
>
> 附带说明两件已经发生的事，避免审计时误读：
> ⓪ 顺序澄清：**rev2 钉的是 rev30**（不是 rev31）；ARCH rev31 在 rev2 之后才落账，本版 rev3 才把钉子推到 rev31。
> ① rev2 是我误跑 `drawing check --stage full` 注册进去的——那个开关会落 `drawing.validated` 并写
>    `drawings/DRW-0024.rev2.json`，不是纯自检。rev2 的内容就是"重钉 rev30 + 28 条声明回登 +
>    消费边改挂 + 契约补登"，内容基本成立，但**有一处声明错分**（见上）与一处 ARCH 版本误述（本版一并改正）。
>    账本 append-only，所以不擦 rev2，用 rev3 把钉子推到 rev31。
> ② rev3 之后本图的正文与注册头一致，`drawing check --stage full` 是幂等重放（不再新增事件）。
> ③ 两处**审计单列**（干跑点出，不混进普通施工声明）：`reviews/RV-0007.json` 是 T04 按 `dispatch/DRW-0024/T04/ruling-1.md`
>    的特批重建的 AC-23 正例夹具（任务合同禁止写 `reviews/**`，这一处是督导特批）；同一提交里的
>    `ledger/current.jsonl` 变动是督导事件 seq 395–400，不是任务的写集。
> ④ AC-23 的可复验性：正例依赖的束/样例/diff/当轮快照与透镜作答已随 `dispatch/DRW-9997/T01/**` 入库，
>    干净检出即可复跑 `review check reviews/RV-0007 --blast`（rev3 之前只在本机存在，干跑 P1-2 指出）。

"""


def target_pin() -> dict:
    last: dict = {}
    for event in Ledger(ROOT).verified_events():
        if event.get("type") == "arch.registered":
            payload = event.get("payload") or {}
            last = {"arch_id": payload.get("arch_id", "ARCH-0001"),
                    "revision": payload.get("revision"), "hash": payload.get("arch_hash")}
    return last


def main() -> int:
    text = DOC.read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    if match is None:
        raise SystemExit("找不到 codist-drawing 块")
    block = json.loads(match.group(1))
    if block.get("revision") != 2:
        raise SystemExit(f"图纸 revision 是 {block.get('revision')}，本脚本只处理 rev2→rev3")
    pin = target_pin()
    if pin.get("revision") != 31:
        raise SystemExit(f"ARCH 头还不是 rev31（读到 {pin}）；先注册 rev31")
    new = copy.deepcopy(block)
    # 干跑 P1-1：tests/review_fakes.py 在 c8e5558 的父树里不存在，是**新建**不是修改。
    t02 = next(task for task in new["tasks"] if task["task_id"] == "T02")
    decl = t02["declarations"]
    moved = [item for item in decl.get("modified") or [] if item.get("path") == "tests/review_fakes.py"]
    decl["modified"] = [item for item in decl.get("modified") or []
                        if item.get("path") != "tests/review_fakes.py"]
    for _item in moved:
        decl.setdefault("created", []).append({
            "path": "tests/review_fakes.py",
            "reason": "T02 新建假通道与基准作答夹具（父树里不存在；rev2 误登记为 modified，rev3 改正）",
        })
    new["revision"] = 3
    new["architecture"]["arch"] = pin
    new.pop("confirmation", None)
    digest = declarations.drawing_hash(new)
    new["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}
    body = json.dumps(new, ensure_ascii=False, indent=2)
    start = text.index("```codist-drawing\n") + len("```codist-drawing\n")
    end = text.index("\n```", start)
    prose = text[:start] + body + text[end:]
    if OLD_ARCH_ROW in prose:
        prose = prose.replace(OLD_ARCH_ROW, NEW_ARCH_ROW)
    elif NEW_ARCH_ROW not in prose:
        raise SystemExit("§1 的 ARCH 行既不是 rev2 文本也不含 rev3 文本，拒绝盲改")
    if "## 7. rev3 变更说明" not in prose:
        anchor = "\n## 4. 机器块"
        if anchor not in prose:
            raise SystemExit("找不到 §4 机器块这个锚，拒绝盲插")
        prose = prose.replace(anchor, "\n" + SECTION + anchor.lstrip("\n"), 1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(prose, encoding="utf-8", newline="\n")
    BLOCK_OUT.write_text(body + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"candidate": OUT.relative_to(ROOT).as_posix(), "pin": pin,
                      "drawing_hash": digest}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
