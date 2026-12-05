"""ARCH rev31（M8 收口批）：剩余 3 模块转正 + **整份棘轮基线按实测重冻** + 删掉全部 approval/due。

与 rev30 的区别（这是 rev30 自己写下的收口条件）：
- rev30 只给 5 个超 400 行的文件登记临时例外、基线行数保持现状不动；
- rev31 把**每一行**都按工作树实测重冻，连 rev28/rev29 遗留的无 due 余量一起回收，删掉所有 approval 与 5 个 M8 临时 due（只留 ownership 的 M9 双锚）；
- 同时按 r1 评审判定处置 gaps：关掉 4 条已实现的层扫描/层边记录、把 ownership 规模债据实顺延到 M9、
  新增一条 service→io 文件系统访问的 gap。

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
AT = "2026-11-24T13:30:00+08:00"
TITLE = "M8 收口：评审真值、三透镜、派工前置、作战卡与 Worker 运行时（rev31）"
FLIP_MODULES = ("arch_rubric", "review_report", "teaching_cards")

#: 已被实现取代的 gap：直接关掉（r1 评审逐条给了复核位置）
CLOSED_GAPS = ("G-ARCH-LAYER-SCAN", "G-LAYER-EDGE-1", "G-LAYER-EDGE-2", "G-LAYER-EDGE-3")

#: 本次要改写的 gap（据实顺延，不假装已经清偿）
RENEGOTIATED = {
    "G-DEBT-OWNERSHIP-SIZE": {
        "from": "ownership.py 在 M8 收口批实测 1206 行，超 400 上限的存量债（rev19 记为 898，M2 已逾期，M8 未清偿）。",
        "to": "M9 前拆分到 400 行以内；在那之前只许降不许增（rev31 冻结上限 1206）。本版**不**把这条债标成完成。",
        "owner": "supervisor",
        "retire_at": "M9",
    },
}

#: 新增 gap：r1 评审指出 review_report（service）直接做文件系统操作，绕过 io 层
NEW_GAP = {
    "id": "G-LAYER-IO-REVIEW-REPORT",
    "from": "review_report（service）直接建临时目录、写文件、建硬链接（src/codist/review_report.py:53 起）；teaching_cards（service）直接打开卡片文件并枚举 worker 目录（src/codist/teaching_cards.py:141/160）；两处都未走 io 层边界。",
    "to": "把发布/落盘的字节操作与目录枚举下沉到 io 层模块，service 只保留判定与装配。",
    "owner": "supervisor",
    "retire_at": "M9",
}


def measure(path: Path) -> int:
    return len(path.read_bytes().splitlines())


def canonical(payload: dict) -> bytes:
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8") + b"\n"


def main() -> int:
    dry = "--dry-run" in sys.argv
    text = DOC.read_bytes().decode("utf-8").replace("\r\n", "\n")
    match = BLOCK.search(text)
    if match is None:
        raise SystemExit("找不到 codist-arch 机器块")
    block = json.loads(match.group(1))
    if block.get("revision") != 30:
        raise SystemExit(f"机器块 revision 是 {block.get('revision')}，本脚本只处理 rev30→rev31")

    declared = {m["id"] for m in block.get("modules") or [] if isinstance(m, dict)}
    on_disk = {p.stem for p in (ROOT / "src/codist").glob("*.py") if p.stem != "__init__"}
    if missing := sorted(on_disk - declared):
        raise SystemExit(f"磁盘上有未登记的模块 {missing}；先在 rev31 的 modules 里补，别绕过")

    data = json.loads(BASELINE.read_text(encoding="utf-8"))
    rows, changes, equal_folded = {}, [], []
    for path, old in sorted(data.items()):
        target = ROOT / path
        if not target.exists():
            raise SystemExit(f"基线里的 {path} 已不在磁盘上；先人工确认再删")
        now = measure(target)
        rows[path] = {"lines": now, "owner": "supervisor"}
        before = max(old.get("lines", 0), (old.get("approval") or {}).get("lines", 0))
        if now > before:
            raise SystemExit(f"{path} 实测 {now} 超过 rev30 额度 {before}；本版只许收紧")
        if now != before:
            changes.append({"path": path, "from": before, "to": now})
        elif "approval" in old or "due" in old:
            equal_folded.append(path)
    # 不在基线、但已超 400 行的文件：本版必须显式登记或拆掉
    for path, row in sorted(rows.items()):
        if row["lines"] > 400 and "lines" not in data.get(path, {}):
            raise SystemExit(f"{path} 超 400 行且不在旧基线里")
    for path in sorted(p for p in on_disk_paths(ROOT) if p not in rows):
        if measure(ROOT / path) > 400:
            raise SystemExit(f"{path} 超过 400 行且不在基线里；rev31 必须决定是拆还是登记")
    # 到期门只对带 due 的行生效（closure.py:878），所以真正需要到期约束的债必须留着 due；
    # 本版只删 approval，不删这一条：ownership.py 的规模债顺延到 M9，届时收口门会真的拦。
    rows["src/codist/ownership.py"]["due"] = "M9@2027-03-31"
    raw = canonical(rows)
    digest = hashlib.sha256(raw).hexdigest()

    flipped = []
    for module in block.get("modules") or []:
        if module.get("id") in FLIP_MODULES and module.get("status") == "planned":
            module["status"] = "existing"
            flipped.append(module["id"])
    if sorted(flipped) != sorted(FLIP_MODULES):
        raise SystemExit(f"转正结果不对：{flipped}（期望 {list(FLIP_MODULES)}）")
    block["revision"] = 31
    block["title"] = TITLE
    for row in block.get("target_state") or []:
        if isinstance(row, dict) and row.get("id") == "M8":
            statement = str(row.get("statement") or "")
            if "13 个规划模块" in statement:
                row["statement"] = statement.replace(
                    "13 个规划模块按 REQ-12/13/14/16/17 与 REQ-158..168 落地",
                    "13 个模块已全部转正（planned→existing）按 REQ-12/13/14/16/17 与 REQ-158..168 落地")
            else:
                row["statement"] = statement.rstrip("。") + "；本版把最后 3 个 planned 模块转正，M8 模块全部为 existing。"
    # gaps：关掉 4 条已被实现取代的、据实顺延 1 条、新增 1 条
    gaps = []
    for gap in block.get("gaps") or []:
        if not isinstance(gap, dict):
            continue
        if gap.get("id") in CLOSED_GAPS:
            continue
        if gap.get("id") in RENEGOTIATED:
            gap = {**gap, **RENEGOTIATED[gap["id"]]}
        gaps.append(gap)
    if not any(g.get("id") == NEW_GAP["id"] for g in gaps):
        gaps.append(dict(NEW_GAP))
    block["gaps"] = gaps
    block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAPABILITY,
                             "reason": reason_text(changes, equal_folded)}
    rendered = "```codist-arch\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```"
    marker = f"<!-- codist-ratchet-baseline@1 path={SNAPSHOT.relative_to(ROOT).as_posix()} sha256={digest} -->"
    replaced, count = MARKER.subn(marker, text)
    if count != 1:
        raise SystemExit(f"基线标记命中 {count} 次（应 1 次），不盲改")
    rebuilt = replaced[:match.start()] + rendered + replaced[match.end():]
    if "## rev30 变更说明" not in rebuilt:
        raise SystemExit("找不到 rev30 变更说明这个锚，拒绝盲插")
    head, _, tail = rebuilt.partition("\n## rev30 变更说明")
    document = head.rstrip("\n") + "\n\n" + section_text(changes, equal_folded, flipped) + "## rev30 变更说明" + tail
    if "\r" in document:
        raise SystemExit("候选里还有裸 CR，拒绝写盘")

    print(json.dumps({"snapshot": SNAPSHOT.relative_to(ROOT).as_posix(), "sha256": digest,
                      "rows": len(rows), "flipped": flipped, "tightened": len(changes),
                      "equal_folded": equal_folded, "gaps": len(gaps),
                      "closed_gaps": list(CLOSED_GAPS)}, ensure_ascii=False, indent=2))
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


def reason_text(changes: list[dict], equal_folded: list[str]) -> str:
    sample = "、".join(f"{x['path']} {x['from']}→{x['to']}" for x in changes[:4])
    return (
        "M8 收口批（操作员授权全链代签）：① arch_rubric/review_report/teaching_cards 三个 planned 模块转正；"
        "② 兑现 rev30 写进 ARCH 的收口条件——把整份棘轮基线按工作树实测重新冻结："
        f"22 处有效额度全部收紧、零放宽（{sample} 等）；"
        f"另有 4 处有效额度不变（{'、'.join(equal_folded)}）：其中两处把审批额度折进裸 lines、两处只删冗余审批；"
        "③ 删掉全部 approval，并移除原 5 个 M8 临时 due；只保留一个到期锚 ownership.py → M9@2027-03-31"
        "（规模债据实顺延，M9 收口时收口门会真的拦）。注意：46 个已登记路径当前无余量；"
        "未登记路径仍适用 400 行硬限，超过 400 才触发规模棘轮；"
        "④ 按两轮评审处置 gaps：关掉 4 条已被实现取代的层扫描/层边记录、ownership 规模债顺延 M9、"
        "新增 service→io 文件系统访问的 gap（review_report 与 teaching_cards）。"
    )


def section_text(changes: list[dict], equal_folded: list[str], flipped: list[str]) -> str:
    rows = "\n".join(
        f"| `{x['path'].split('/')[-1]}` | {x['from']} | {x['to']} | {x['to'] - x['from']:+d} |"
        for x in changes)
    equal = "、".join(f"`{path.split('/')[-1]}`" for path in equal_folded) or "（无）"
    equal_count = len(equal_folded)
    return f"""## rev31 变更说明（M8 收口批：3 模块转正 + 整份基线按实测重冻 + gaps 据实处置）

> 触发：rev30 在 ARCH 正文里写下收口条件——「M8 收口前必须①清掉 5 条临时 exception、
> ②把**整份**基线按实测重新冻结，不只这 5 条；否则'清完新例外'只是兑现了一半承诺、
> 旧余量仍可无警告使用」。本版兑现这条承诺，并按 r1 独立评审的判定处置 gaps。

**变更范围（逐项列全，eval 时按这份核对）**

1. 机器块 `revision` 30→31、`title`（跟版）、`confirmation`。
2. 3 个模块 `status`：planned→existing（{', '.join(f'`{m}`' for m in flipped)}）。
   `components`/`layers`/`wiring`/`adrs` 一字不动。
3. `target_state` 第 4 行（M8）的 **`statement` 文本**：原文"13 个规划模块…落地"→"13 个模块已全部转正
   （planned→existing）…落地"。**只改陈述，`modules` 与 `req_refs` 不动**（r1 的 P3 TARGET-DIFF：
   上一稿说"一字不改"与父子差分不符，已改正）。
4. 棘轮：新冻结快照 `arch/ratchet-baselines/ARCH-0001.rev31.json`（工作基线与它字节相同）。
   46 行的 `lines` 全部改为工作树实测值；**删除全部 `approval`**。`due` 不删光：
   移除原 5 个 M8 临时到期锚（`drawing`/`review`/`review_channel`/`review_model`/`review_schema`），
   只保留 **`src/codist/ownership.py` → `M9@2027-03-31`** 这一条；其余 40 行本来就没有 `due`。
5. gaps：
   - **关闭 4 条已被实现取代的记录**：`G-ARCH-LAYER-SCAN`（`arch_register.py` 已调
     `arch_layers.check_imports` 做真实导入比对）、`G-LAYER-EDGE-1/2`（`drawing_checks`/`review_channel`
     已改走 `codes.is_known`）、`G-LAYER-EDGE-3`（`arch_clock` 已不再导入 `drawing.CHECK_MODULES`）。
   - **据实顺延 1 条**：`G-DEBT-OWNERSHIP-SIZE`——`ownership.py` 仍 1206 行，M8 **没有**清偿；
     `retire_at` 改 M9，正文写清"只许降不许增，冻结上限 1206"，不假装完成。
   - **新增 1 条**：`G-LAYER-IO-REVIEW-REPORT`——`review_report`（service）直接做文件系统操作，
     应下沉到 io 层；`retire_at=M9`。

**收紧的 22 处有效额度（`_allowance = max(lines, approval.lines)`，全部为负）**

| 文件 | rev30 额度 | rev31 额度 | 净额 |
|---|---|---|---|
{rows}

另有 **{equal_count} 处**只是把等额 `approval` 折进 `lines`（`review.py`/`review_channel.py` 抬高裸 lines）或删掉冗余审批（`arch_schema.py`/`milestones.py` 的 lines 未动）——**额度不变**，单列不计入上面的净额。

**`due` 的处理（r1/r2 的 P1）**：本版**删掉全部 `approval`**，但**不删掉全部 `due`**——
`closure.py:878` 对没有 `due` 的行直接 `continue`，所以"到期"这件事只对带 `due` 的行成立。
因此只给真正欠债的那一行留双锚：`src/codist/ownership.py` → `due = "M9@2027-03-31"`（上限仍是实测 1206，
只许降不许增）。M9 收口时若它仍 >400 行，收口门会真的拦（`anchors_milestone` / `is_overdue`）。
另外 5 行（`drawing`/`review`/`review_channel`/`review_model`/`review_schema`）的 M8 临时到期锚被移除、
40 行本来就没有 `due`。**撤销到期锚本身不是收紧额度**：额度收紧来自那 22 行**有效额度**（`max(lines, approval.lines)`）降到实测值；
在这 22 行里 `lines` 字段是 **13 降、5 升、4 平**——5 升的正是原来带 `approval` 的行（审批额折进基线，例如 `drawing.py` 1473→1519），它们的**有效额度**仍然是从 1533 降到 1519。
这两件事要分开看，不能混成"删掉 due 就等于收紧"。**但要说准**：46 个**已登记**路径当前无余量；**未登记**路径仍适用 400 行硬限
（例如 `teaching_cards.py` 168 行不在基线，涨到 169 行不触发规模棘轮，涨过 400 才报 `E_ARCH_RATCHET_NEW`）。

**对在建图纸的影响（按 `drawing_arch_pin` 实际判定，不猜）**：`DRW-0024` rev2 注册于 #406，
早于本版注册，命中 `_stale_applies` 的"注册早于最新 ARCH"豁免，**不会**因本版报 `E_ARCH_STALE`。
也就是说"必须再升一版重钉"**不成立**。rev2 也已经把 `code_bundle#CodeBundle` 从 T02 的
domain 交付物改挂到 **`EP-02.consumes`**（F04 上线前是假边）。rev3 仍然会做，理由是**卫生**：
收口批不留一张靠时序豁免活在旧头上的图（豁免只对"本版注册之前的那一次注册"成立，下一次升版即恢复判定）。

**字节库（独立提交，不在本版机器块内）**：`.gitattributes` 的 `* text=auto eol=lf` 会把
`arch/ARCH-0001.revNN.md` 这类**已注册正文快照**在干净签出时变成 LF，而账本记的是 CRLF 字节的 sha256，
于是干净签出复核父锚会报 `E_ARCH_SNAPSHOT_HASH`（r1 的 P1 PARENT-SNAPSHOT-BYTES）。修法是给这些快照
加 `-text` 属性并把原始字节入库；本版注册前已先落那个提交。

"""


if __name__ == "__main__":
    raise SystemExit(main())
