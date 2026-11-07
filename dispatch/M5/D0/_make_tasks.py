"""Generate codex task files for architecture (r2/r3) and atomicity (r4)."""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
reqs = json.loads((OUT / "_reqs.json").read_text(encoding="utf-8"))
cands = json.loads((OUT / "_candidates.json").read_text(encoding="utf-8"))

by_id = {row["req_id"]: row for row in reqs}
cand_ids = {row["req_id"] for row in cands}
missing = [row["req_id"] for row in reqs if row["req_id"] not in cand_ids]
print("non-candidates:", missing)


def req_block(rows: list[dict]) -> str:
    lines = []
    for row in rows:
        lines.append(f"- {row['req_id']}｜{row['statement']}")
    return "\n".join(lines)


def arch_task(rows: list[dict], lo: str, hi: str) -> str:
    return f"""# 任务：PRD-0001 rev22 架构契合判定（{lo}…{hi}，只读）

**只读：不改任何文件、不写账本、不 git。**

第一步：读 `AGENTS.md` 的「架构纪律（M1 + R1–R22）」一节，记住 R1–R22 的编号与含义。
第二步：逐条判定下面列出的 REQ（statement 已逐字给出；如需上下文可读 `prd/PRD-0001.md`）。

对每条 REQ 输出：

- `rules`：至少一个规则编号（`R1`…`R22` 的字符串），选真正约束该条需求的规则；
- `conclusion`：`fit` 或 `rejected`；
- `reason`：一句话，说明这些规则为什么适用（或为什么冲突）。
- 若 `conclusion` 是 `rejected`，必须再给 `changed: true` **或** `debt: {{"owner": "...", "due": "..."}}`；否则不要写 rejected。

只判定下列 REQ，不多不少：

{req_block(rows)}

## 输出

只输出一个 JSON 对象，不要围栏、不要解释：

```json
{{"verdicts": [{{"req_id": "REQ-01", "rules": ["R3", "R4"], "conclusion": "fit", "reason": "…"}}]}}
```
"""


def atomicity_task(rows: list[dict]) -> str:
    body = []
    for row in rows:
        body.append(f"- {row['req_id']}｜signals={','.join(row['signals'])}｜overlaps={','.join(row['overlaps']) or '-'}")
    return f"""# 任务：PRD-0001 rev22 原子性结论（REQ-78，只读）

**只读：不改任何文件、不写账本、不 git。**

下面是 `checklist`/`prd_duplicates.atomicity_candidates` 从 PRD 机器块机械生成的 {len(rows)} 条候选。
候选只是信号，不是结论。请读 `prd/PRD-0001.md` 中对应 REQ 的 statement 与 acceptance，逐条给出：

- `req_id`：候选编号（逐字）；
- `conclusion`：`split`（应拆成多条 REQ）/ `merge`（应与另一条 REQ 合并）/ `keep`（保持一条）；
- `reason`：一句话，说明为什么；
- `split` 或 `merge` **必须**再给 `owner` 与 `due`（可复核的欠账：owner 写角色/人名，due 写里程碑 id 或日期）。

判定口径：

- `split`：一条 REQ 里含两个及以上可分别验收、可分别失败的义务，且拆开后各自能挂 AC；
- `merge`：与另一条 REQ 表达同一义务，保留会形成双权威；
- `keep`：多条义务共用一个不可分的验收面，拆开反而制造伪独立 AC。
- 不要因为「句子长」或「有并列连词」就机械 split；以能否分别验收为准。

候选清单：

{chr(10).join(body)}

## 输出

只输出一个 JSON 对象，不要围栏、不要解释：

```json
{{"candidates": [{{"req_id": "REQ-01", "conclusion": "split", "reason": "…", "owner": "supervisor", "due": "M6"}}]}}
```
"""


def number(req_id: str) -> int:
    return int(req_id.rsplit("-", 1)[-1])


reqs = sorted(reqs, key=lambda row: number(row["req_id"]))
arch_rows = [row for row in reqs if number(row["req_id"]) <= 54]
arch_rows2 = [row for row in reqs if number(row["req_id"]) > 54]
(OUT / "codex-r2-task.md").write_text(arch_task(arch_rows, "REQ-01", "REQ-54"), encoding="utf-8")
(OUT / "codex-r3-task.md").write_text(arch_task(arch_rows2, "REQ-55", "REQ-107"), encoding="utf-8")
(OUT / "codex-r4-task.md").write_text(atomicity_task(cands), encoding="utf-8")
print("r2 rows", len(arch_rows), "r3 rows", len(arch_rows2), "r4 rows", len(cands))
