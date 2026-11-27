"""Fix #19's supersession claim: the actual same-dispatch clause lives in #03#c07, and #05's
in-round self-review rules must stay intact (Astra r2 P1-1)."""
from pathlib import Path

ROOT = Path(r"F:\codist")
DOC = ROOT / "reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md"
text = DOC.read_text(encoding="utf-8")
OLD = ("- 取代关系：本节**取代** `#05` 里「前报限于本次派发」的旧口径。旧口径只保留为同派发内的默认形态"
       "（同一派发内连轮评审仍绑紧邻上一轮），不再是唯一形态。")
NEW = ("- 取代关系：本节**只取代** `#03#c07` 里「前报限于本次派发」的那条限制（该条款判在 `REQ-12` 名下，"
       "不是 `#05`）；`#05` 的轮内自审规则（首轮 baseline、可配置 N 轮上限、超限封存交督导）一字不动，"
       "本节不改它。同派发内连轮评审仍绑紧邻上一轮，作为默认形态保留。")
assert OLD in text, "expected clause not found"
DOC.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
print("patched #19 c03; bytes", DOC.stat().st_size)
