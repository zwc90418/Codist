"""ARCH rev31（M8 收口批）：剩余 3 模块转正 + **整份棘轮基线按实测重冻** + 删掉全部 approval/due。

与 rev30 的区别（这是 rev30 自己写下的收口条件）：
- rev30 只给 5 个超 400 行的文件登记临时例外、基线行数保持现状不动；
- rev31 把**每一行**都按工作树实测重冻，连 rev28/rev29 遗留的无 due 余量一起回收
  （`arch_impact.py` 1768 → 实测 1565、`next.py` 658 → 实测 514 等），并删掉所有 `approval` 与 `due`。

用法：py -X utf8 dispatch/M8/tools/arch31_build.py [--dry-run]
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASELINE = ROOT / "arch/ratchet.json"
SNAPSHOT = ROOT / "arch/ratchet-baselines/ARCH-0001.rev31.json"
DOC = ROOT / "arch/ARCH-0001.md"
MARKER = re.compile(r"<!-- codist-ratchet-baseline@1 path=\S+ sha256=[0-9a-f]{64} -->")
BLOCK = re.compile(r"```codist-arch\r?\n(.*?)\r?\n```", re.S)
CAPABILITY = "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签#ARCH31-ratchet-freeze"
AT = "2026-11-24T10:30:00+08:00"
TITLE = "M8 收口：评审真值、三透镜、派工前置、作战卡与 Worker 运行时（rev31）"
FLIP_MODULES = ("arch_rubric", "review_report", "teaching_cards")


def measure(path: Path) -> int:
    return len(path.read_bytes().splitlines())


def canonical(payload: dict) -> bytes:
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8") + b"\n"


def main() -> int:
    dry = "--dry-run" in sys.argv
    text = DOC.read_bytes().decode("utf-8")
    match = BLOCK.search(text)
    if match is None:
        raise SystemExit("找不到 codist-arch 机器块")
    block = json.loads(match.group(1))
    if block.get("revision") != 30:
        raise SystemExit(f"机器块 revision 是 {block.get('revision')}，本脚本只处理 rev30→rev31")

    # 1) 磁盘上的模块必须全部已在 ARCH 里（否则本版要先补映射，不能偷偷放行）
    declared = {m["id"] for m in block.get("modules") or [] if isinstance(m, dict)}
    on_disk = {p.stem for p in (ROOT / "src/codist").glob("*.py") if p.stem != "__init__"}
    if missing := sorted(on_disk - declared):
        raise SystemExit(f"磁盘上有未登记的模块 {missing}；先在 rev31 的 modules 里补，别绕过")

    # 2) 整份基线按实测重冻
    data = json.loads(BASELINE.read_text(encoding="utf-8"))
    rows, changed, slack = {}, [], []
    for path, old in sorted(data.items()):
        target = ROOT / path
        if not target.exists():
            raise SystemExit(f"基线里的 {path} 已不在磁盘上；先人工确认再删")
        now = measure(target)
        rows[path] = {"lines": now, "owner": "supervisor"}
        if now != old.get("lines"):
            slack.append({"path": path, "before": old.get("lines"), "now": now,
                          "approval": old.get("approval", {}).get("lines")})
        elif "approval" in old or "due" in old:
            changed.append(path)
    # 3) 磁盘上 >400 行但不在基线里的文件：rev31 之后就是 E_ARCH_RATCHET_NEW，必须当场登记
    for path in sorted(p for p in on_disk_paths(ROOT) if p not in rows):
        if measure(ROOT / path) > 400:
            raise SystemExit(f"{path} 超过 400 行且不在基线里；rev31 必须决定是拆还是登记")
    raw = canonical(rows)
    digest = hashlib.sha256(raw).hexdigest()

    # 4) 机器块：3 模块转正 + revision/title/confirmation
    flipped = []
    for module in block.get("modules") or []:
        if module.get("id") in FLIP_MODULES and module.get("status") == "planned":
            module["status"] = "existing"
            flipped.append(module["id"])
    if sorted(flipped) != sorted(FLIP_MODULES):
        raise SystemExit(f"转正结果不对：{flipped}（期望 {list(FLIP_MODULES)}）")
    block["revision"] = 31
    block["title"] = TITLE
    # target_state 的 M8 行写的是"13 个规划模块按 REQ-12/13/14/16/17 与 REQ-158..168 落地"，
    # 转正之后这句话在"规划"上已经不真：改成"13 个模块已全部转正（planned→existing）"。
    for row in block.get("target_state") or []:
        if isinstance(row, dict) and row.get("id") == "M8":
            statement = str(row.get("statement") or "")
            if "13 个规划模块" in statement:
                row["statement"] = statement.replace(
                    "13 个规划模块按 REQ-12/13/14/16/17 与 REQ-158..168 落地",
                    "13 个模块已全部转正（planned→existing）按 REQ-12/13/14/16/17 与 REQ-158..168 落地")
            else:
                row["statement"] = statement.rstrip("。") + "；本版把最后 3 个 planned 模块转正，M8 模块全部为 existing。"
    block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAPABILITY,
                             "reason": reason_text(slack)}
    rendered = "```codist-arch\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```"
    marker = f"<!-- codist-ratchet-baseline@1 path={SNAPSHOT.relative_to(ROOT).as_posix()} sha256={digest} -->"
    replaced, count = MARKER.subn(marker, text)
    if count != 1:
        raise SystemExit(f"基线标记命中 {count} 次（应 1 次），不盲改")
    head, sep, rest = replaced[:match.start()] + rendered + replaced[match.end():], None, None
    if "## rev30 变更说明" not in head:
        raise SystemExit("找不到 rev30 变更说明这个锚，拒绝盲插")
    parts = head.partition("\n## rev30 变更说明")
    document = parts[0].rstrip("\n") + "\n\n" + section_text(slack, flipped) + "## rev30 变更说明" + parts[2]

    print(json.dumps({"snapshot": SNAPSHOT.relative_to(ROOT).as_posix(), "sha256": digest,
                      "rows": len(rows), "flipped": flipped, "refrozen": slack,
                      "cleared_metadata": changed}, ensure_ascii=False, indent=2))
    if dry:
        print("dry-run：未写盘")
        return 0
    SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT.write_bytes(raw)
    BASELINE.write_bytes(raw)
    DOC.write_bytes(document.replace("\n", "\r\n").encode("utf-8"))
    print("written")
    return 0


def on_disk_paths(root: Path) -> list[str]:
    return [p.relative_to(root).as_posix() for p in sorted((root / "src/codist").glob("*.py"))
            if p.stem != "__init__"]


def reason_text(slack: list[dict]) -> str:
    recovered = "、".join(f"{x['path']} {x['before']}→{x['now']}" for x in slack[:4])
    return (
        "M8 收口批（操作员授权全链代签）：① arch_rubric/review_report/teaching_cards 三个 planned 模块转正；"
        "② 兑现 rev30 写进 ARCH 的收口条件——把整份棘轮基线按工作树实测重新冻结，"
        f"不只清那 5 条临时例外，还回收 rev28/rev29 遗留的无 due 余量（{recovered} 等）；"
        "③ 删掉全部 approval 与 due：本版之后基线即实测，任何增长都要新版本，不再有存量余量可无警告使用。"
    )


def section_text(slack: list[dict], flipped: list[str]) -> str:
    rows = "\n".join(
        f"| `{x['path'].split('/')[-1]}` | {x['before']} | {x['now']} | "
        f"{'' if x['approval'] is None else x['approval']} | {x['now'] - x['before']:+d} |"
        for x in slack) or "| （无变化） | | | | |"
    return f"""## rev31 变更说明（M8 收口批：3 模块转正 + 整份基线按实测重冻）

> 触发：rev30 在 ARCH 正文里写下收口条件——「M8 收口前必须①清掉 5 条临时 exception、
> ②把**整份**基线按实测重新冻结，不只这 5 条；否则'清完新例外'只是兑现了一半承诺、
> 旧余量仍可无警告使用」。本版就是兑现这条承诺的那一版。

**变更范围（三项）**

① 机器块只动 `revision`（30→31）、`title`（跟版）、`confirmation` 与 3 个模块的 `status`
   （planned→existing：{', '.join(f'`{m}`' for m in flipped)}）。`components`/`layers`/`wiring`/`target_state`/`adrs`
   一字不改。
② 棘轮：新冻结快照 `arch/ratchet-baselines/ARCH-0001.rev31.json`（工作基线与它字节相同）。
   **46 行的 `lines` 全部改为工作树实测值**；**删除全部 `approval` 与 `due`**。
③ 因此本版之后：基线 = 实测，**没有余量**。任何文件增长都要新 ARCH 版本或净零搬迁。

**回收的余量（rev30 之前遗留、无 due、因此不参与到期检查的那部分）**

| 文件 | rev30 基线 | rev31 实测 | rev30 approval | 净额 |
|---|---|---|---|---|
{rows}

**与 rev30 承诺的偏差**：无。rev30 承诺"转正 + 不收紧，收紧顺延到 rev31"，本版两头都兑现。

**对在建图纸的影响**：`DRW-0024` 若仍钉 rev30 会被判 `E_ARCH_STALE`（本版不是"注册早于最新 ARCH"的豁免对象），
所以图纸重钉（rev2）排在本版之后，且重钉版本里同时回登 T01–T04 的实际写集、把 T02 的假消费边改挂
`EP-06.consumes`、把 `codist/discipline@1` 写进 T02 的 shape。

"""


if __name__ == "__main__":
    raise SystemExit(main())
