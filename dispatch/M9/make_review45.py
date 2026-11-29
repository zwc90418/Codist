"""Build the PRD rev43 → rev45 delta materials + astra review prompt (read-only)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(".")
OUT = ROOT / "dispatch/M9/REVIEW-PRD45"
OUT.mkdir(parents=True, exist_ok=True)

md_path = ROOT / "prd/PRD-0001.md"
md = md_path.read_text(encoding="utf-8")
snap_path = ROOT / "prd/PRD-0001.rev45.json"
rev43 = json.loads((ROOT / "prd/PRD-0001.rev43.json").read_text(encoding="utf-8"))
rev44 = json.loads((ROOT / "prd/PRD-0001.rev44.json").read_text(encoding="utf-8"))
rev45 = json.loads(snap_path.read_text(encoding="utf-8"))


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def blocks(snapshot: dict) -> dict[str, dict]:
    out = {}
    machine = snapshot["machine"]
    for req in machine["requirements"]:
        out[req["req_id"]] = {"req": req}
    for ac in machine["acceptance"]:
        out[ac["ac_id"]] = {"ac": ac}
    return out


def dump(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)


b43, b44, b45 = blocks(rev43), blocks(rev44), blocks(rev45)
new_req = [k for k in b45 if k not in b43 and k.startswith("REQ-")]
new_ac = [k for k in b45 if k not in b43 and k.startswith("AC-")]
changed = [
    k for k in b43
    if k in b45 and dump(b43[k]) != dump(b45[k])
]
delta_44_45 = [k for k in b44 if k in b45 and dump(b44[k]) != dump(b45[k])]

lines: list[str] = []
lines.append("# PRD-0001 rev43 → rev45 差异材料（供独立只读评审）\n")
lines.append(f"- 正文：`prd/PRD-0001.md`，sha256 `{sha(md_path.read_bytes())}`，{md_path.stat().st_size} 字节")
lines.append(f"- 快照：`prd/PRD-0001.rev45.json`，sha256 `{sha(snap_path.read_bytes())}`")
lines.append(f"- 新增 REQ（相对 rev43）：{new_req}")
lines.append(f"- 新增 AC（相对 rev43）：{new_ac}")
lines.append(f"- 语义被改的既有条目（rev43 → rev45）：{changed or '无'}")
lines.append(f"- 机器块里 rev44 与 rev45 之间变化的条目：{delta_44_45}（应只有 revision 相关的顶层字段，条目集合不变）")
lines.append("")
lines.append("> 说明：rev44 首次注册时漏写了版本记录行，rev45 只补版本记录、机器块除 `revision`/`confirmation.at`/`confirmation.digest` 外与 rev44 逐字相同；")
lines.append("> 因此本次评审把 rev43 → rev45 的整体差异当作「本轮改动」来评，并把「补版本记录是否合规」当作一个独立检查点。\n")

for key in new_req:
    lines.append(f"## 新增 {key}\n")
    lines.append("```json")
    lines.append(dump(b45[key]["req"]))
    lines.append("```\n")
for key in new_ac:
    lines.append(f"## 新增 {key}\n")
    lines.append("```json")
    lines.append(dump(b45[key]["ac"]))
    lines.append("```\n")

lines.append("## 版本记录的新增两行\n")
for line in md.splitlines():
    if line.startswith("> 版本记录：**rev45**") or line.startswith("> 版本记录：**rev44**"):
        lines.append(f"- {line}")
lines.append("")

cov = json.loads((ROOT / "reqdiscuss/codist/coverage.json").read_text(encoding="utf-8"))["anchors"]
claims = json.loads((ROOT / "reqdiscuss/codist/claims.json").read_text(encoding="utf-8"))["claims"]
doc = "2026-11-29-review-execution-bridge.md"
lines.append("## 新讨论文档的判定（coverage.json / claims.json）\n")
lines.append("```json")
lines.append(dump({k: v for k, v in cov.items() if doc in k}))
lines.append("```\n")
lines.append("```json")
lines.append(dump({k: v for k, v in claims.items() if doc in k}))
lines.append("```\n")

base = json.loads((ROOT / "docs/prd-contract-baseline.json").read_text(encoding="utf-8"))
lines.append("## 契约基线（本轮重冻）\n")
lines.append("```json")
lines.append(dump({k: v for k, v in base.items() if k in {"prd", "frozen_at", "note", "scope", "items_count"}}))
lines.append("```\n")

print("baseline prd:", base.get("prd"))
(OUT / "delta.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("delta.md", (OUT / "delta.md").stat().st_size)

prompt = f"""角色：独立只读评审者。评审对象是 codist 仓库的需求文档 PRD-0001 **rev45**，重点是比较 rev43 → rev45 的差异。你不运行任何测试、不改任何文件、不写代码。

背景（读这些文件）：
- 仓库根：当前目录。
- 正文：`prd/PRD-0001.md`（rev45，182 REQ / 208 AC，约 305 KB）。
- 快照：`prd/PRD-0001.rev45.json`、`prd/PRD-0001.rev44.json`、`prd/PRD-0001.rev43.json`。
- 差异材料：`dispatch/M9/REVIEW-PRD45/delta.md`（新增 REQ-182 / AC-208 的完整机器块、新版本记录两行、判定、基线）。
- 新讨论文档：`reqdiscuss/codist/2026-11-29-review-execution-bridge.md` 与同目录 `coverage.json`、`claims.json`。
- 上一版记录：`reviews/PRD-0001.rev43.review.json`；`reviews/PRD-0001.rev44.placeholder.json`、`reviews/PRD-0001.rev45.placeholder.json`。
- 项目规则：`AGENTS.md`（四硬规矩、M1、R1、R2/R14/R15、"门禁不得为通过而放宽"）。
- 相关既有实现（只读核对，不要执行）：`src/codist/review_channel.py`、`src/codist/worker.py`、`src/codist/worker_prompt.py`、`src/codist/review.py`、`agents.json`、`docs/prd-contract-baseline.json`。

本轮改动的实质只有两条：新增 `REQ-182`（评审执行位置：worker 只触发、宿主执行）与 `AC-208`（四个 case：c1 绑定校验 / c2 选组不旁路 / c3 超时收尾 / c4 fake 通道离线可跑）；其余是版本记录行与 `docs/prd-contract-baseline.json` 的重新冻结 pin。既有 181 REQ / 207 AC 语义**不得改动**。rev44 因漏写版本记录行而未直接使用，rev45 只补这两行。

必须逐条回答（答"是/否 + 依据"，不许含糊）：
1. `REQ-182` 是否写成可执行约束（谁触发、谁执行、请求落哪、结果落哪、超时时限、禁止旁路），而不是愿望或流程口号？
2. `AC-208` 四个 case 是否各自可证伪、且各指向**唯一** unittest 目标？c1（绑定校验）与 c4（离线可跑）是否冲突？
3. 既有 181 REQ / 207 AC 是否有任何一条语义被改？若声称"零判定改动"，证据是否成立？（看 delta 里的 `changed` 与 `delta_44_45`）
4. 新讨论文档 `#01/#02/#03` 三个锚点是否都已判定（`prd` / `out_of_scope` 且有理由），`target` 指向的 REQ-182 是否真实存在且语义匹配？
5. `docs/prd-contract-baseline.json` 重新冻结是否只是把 pin 移到 rev45（条目未变）？这是"冻结存量债"还是"放宽门禁"？给出判断。
6. 版本记录两行（rev44/rev45）与 `confirmation`（`by=agent`）、授权串是否自洽？"rev45 只补版本记录"这个说法与机器块证据是否一致？
7. 运营商明确拒绝的"忽略 codist 规则的跳过态"是否被正确记为 `out_of_scope` 并写清理由？还是被偷偷实现成了别的东西？
8. 如果一张施工图要 pin rev45，这份 PRD 还有什么会让评审者认为"钉版不成立"的硬伤？特别核对：`AC-208` 的四个用例路径 `tests.test_review_bridge.HostReview.test_*` 在当前仓库是否存在；不存在时 PRD 里是否已如实标注为待交付（而不是假装已存在）。

输出格式（严格）：
- 先给 `VERDICT: pass|pass-with-notes|fail`
- 再给 `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- 然后 `FINDINGS:`，每条一行，格式 `- [P1] <位置> | <问题> | <依据>`；没有就写 `-（无）`
- 最后 `COVERAGE: <实际核对范围>`，写明"全量 182 REQ / 208 AC 已核"或"只核差异 + 抽样"，如实写。

只读、不执行测试、不修改文件。
"""
(OUT / "prompt.md").write_text(prompt, encoding="utf-8", newline="\n")
print("prompt.md", (OUT / "prompt.md").stat().st_size)
print("changed existing:", changed)
print("delta44-45:", delta_44_45)
