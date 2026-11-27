"""Withdraw the bogus rev41 receipt, and mint rev43 whose version record states the corrections.

Astra r2 P1-3: reviews/PRD-0001.rev41.review.json was assembled from a stub while I examined the
record shape; it says pass while the real r1 output says fail and binds an empty digest. It is not
registered anywhere, so it is withdrawn; the honest trail is the Astra r1 file plus rev43's record.
"""
import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
bogus = (ROOT / "reviews/PRD-0001.rev41.review.json").resolve()
assert bogus.parent == (ROOT / "reviews").resolve() and bogus.name == "PRD-0001.rev41.review.json", bogus
if bogus.exists():
    bogus.unlink()
    print("withdrawn:", bogus.relative_to(ROOT))

placeholder = ROOT / "reviews/PRD-0001.rev41.placeholder.json"
doc = json.loads(placeholder.read_text(encoding="utf-8"))
doc["reason"] = ("rev41 已被 rev42/rev43 取代（同一处改动的收尾修订）。rev41 的独立评审是 r1，判 fail（3 条 P1 + 1 条 P2），"
                 "原报在 dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md；此前由督导误建的同名 pass 收据已撤回，不作任何依据。")
placeholder.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("placeholder reason updated:", placeholder.relative_to(ROOT))

PRD = ROOT / "prd/PRD-0001.md"
text = PRD.read_text(encoding="utf-8")
match = re.search(r"```codist-prd\r?\n(.*?)\r?\n```", text, re.S)
block = json.loads(match.group(1))
assert block["revision"] == 42, block["revision"]
block["revision"] = 43
text = text.replace(match.group(1), json.dumps(block, ensure_ascii=False, indent=2), 1)

record = (
    "> 版本记录：**rev43**（2026-11-27）按独立只读评审 r2（`dispatch/M9/REVIEW-PRD41/astra-r2-rev42.md`，"
    "`gpt-6.2-astra`，fail：3 条 P1、0 条 P2，另确认 r1 的 P1-a/P1-b 已在契约层关闭）只做三处纠错，"
    "需求正文与验收条目**逐字不变**："
    "① r2 P1-1「取代关系指错对象」——`reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md#19` 改为"
    "**只取代 `#03#c07`** 里「前报限于本次派发」的那条限制（该条款判在 `REQ-12` 名下），"
    "并写明 `#05` 的轮内自审规则（首轮 baseline、可配置 N 轮上限、超限封存）一字不动；"
    "② r2 P1-2「五条条款判定缺严格绑定」——`#19` 的 c01–c05 已按切分器补齐 `kind`/`text`/`full_digest`/`section_digest`"
    "并保留原判定，`codist.claims check --strict` 通过；"
    "③ r2 P1-3「rev41 的正式收据与原报相反」——该收据由督导误建（内容取自占位、结论写成 `pass`、绑定空文件摘要），"
    "已**撤回**；rev41 的独立评审结论以其原报 r1 的 `fail` 为准，`reviews/PRD-0001.rev41.placeholder.json` 的说明同步更正。"
    "机器块的唯一变化是 `revision` 与 `confirmation`；REQ-142 仍 298/300 字，181 REQ / 207 AC 不变，"
    "`goal`/`out_of_scope`/`undecided` 零改动。复审（r3）通过后另落记录，本版在此之前不作钉版依据。"
)
lines = text.split("\n")
assert lines[2].startswith("> 版本记录：**rev42**"), lines[2][:40]
lines.insert(2, record)
PRD.write_text("\n".join(lines), encoding="utf-8")
print("rev43 written:", PRD.stat().st_size, "B")
