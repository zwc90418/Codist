"""Build PRD rev43 → rev46 delta + r2 review prompt (含 r1 四条 P1 的逐条回应)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(".")
OUT = ROOT / "dispatch/M9/REVIEW-PRD46"
OUT.mkdir(parents=True, exist_ok=True)
DOC = "codist/2026-11-29-review-execution-bridge"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)


def blocks(snapshot: dict) -> dict[str, dict]:
    machine = snapshot["machine"]
    out = {}
    for req in machine["requirements"]:
        out[req["req_id"]] = {"req": req}
    for ac in machine["acceptance"]:
        out[ac["ac_id"]] = {"ac": ac}
    return out


md_path = ROOT / "prd/PRD-0001.md"
snap_path = ROOT / "prd/PRD-0001.rev46.json"
rev43 = json.loads((ROOT / "prd/PRD-0001.rev43.json").read_text(encoding="utf-8"))
rev45 = json.loads((ROOT / "prd/PRD-0001.rev45.json").read_text(encoding="utf-8"))
rev46 = json.loads(snap_path.read_text(encoding="utf-8"))
b43, b45, b46 = blocks(rev43), blocks(rev45), blocks(rev46)

new_req = [key for key in b46 if key not in b43 and key.startswith("REQ-")]
new_ac = [key for key in b46 if key not in b43 and key.startswith("AC-")]
changed = [key for key in b43 if key in b46 and dump(b43[key]) != dump(b46[key])]
delta_45_46 = [key for key in b45 if key in b46 and dump(b45[key]) != dump(b46[key])]

lines = ["# PRD-0001 rev43 → rev46 差异材料（r2 复审）\n"]
lines.append(f"- 正文：`prd/PRD-0001.md`，sha256 `{sha(md_path)}`，{md_path.stat().st_size} 字节")
lines.append(f"- 快照：`prd/PRD-0001.rev46.json`，sha256 `{sha(snap_path)}`")
lines.append(f"- 新增 REQ（相对 rev43）：{new_req}；新增 AC：{new_ac}")
lines.append(f"- 既有条目被改（rev43 → rev46）：{changed or '无'}")
lines.append(f"- rev45 → rev46 变化的条目：{delta_45_46}（应只有 REQ-182 与 AC-208）\n")

lines.append("## r1 的四条 P1 与本次修订（逐条）\n")
lines.append(
    "1. **P1-1 交接契约未写全** → `REQ-182` 现在写明：请求落 `dispatch/<TASK>/review-request-<N>.json`"
    "（字段 task/dispatch_id/run_id/round/type，type 缺省 code），回执落 `review-result-<N>.json`，"
    "执行体是既有 `codist.review run`，报告仍落 `reviews/<dispatch>.json`（第 N 轮 `-rN`）。"
)
lines.append(
    "2. **P1-2 c1 与 type 缺省冲突、c2 语义不明** → `AC-208/c1` 的必拒项只剩缺 task/dispatch_id/run_id/round"
    "（`type` 可省略，省略即 code，缺省发生在宿主读取时）；`c2` 写明：worker 携带的组/模型/rubric/报告路径字段"
    "被忽略、在回执里记 `ignored_fields`，**不拒绝整次请求**，也不采用其值。"
)
lines.append(
    "3. **P1-3 判定缺绑定字段** → 删掉手写骨架，按 `codist.claims init --write` 重建（20 条，带 kind/basis/"
    "full_digest/section_digest），再逐条判定；`codist.claims check` 现在零 finding。"
)
lines.append(
    "4. **P1-4 拒绝的跳过态未落记录** → 新增 `#04 拒绝的选项：新增「忽略 codist 规则的跳过态」`"
    "（`out_of_scope`，写明全局放宽门禁 / 自证利益冲突 / 必须自带 REQ+用例+图纸三条理由，并写明替代路径）。\n"
)
lines.append("## 新增/改动的机器块\n")
for key in new_req + new_ac:
    lines.append(f"### {key}\n")
    lines.append("```json")
    lines.append(dump(b46[key]))
    lines.append("```\n")

lines.append("## 版本记录（rev44/rev45/rev46 三行）\n")
for line in md_path.read_text(encoding="utf-8").splitlines():
    if line.startswith(("> 版本记录：**rev46**", "> 版本记录：**rev45**", "> 版本记录：**rev44**")):
        lines.append(f"- {line}")
lines.append("")

cov = json.loads((ROOT / "reqdiscuss/codist/coverage.json").read_text(encoding="utf-8"))["anchors"]
claims = json.loads((ROOT / "reqdiscuss/codist/claims.json").read_text(encoding="utf-8"))["claims"]
lines.append("## 讨论文档的锚点判定\n")
lines.append("```json")
lines.append(dump({k: v for k, v in cov.items() if DOC in k}))
lines.append("```\n")
lines.append("## 讨论文档的条款判定（20 条，带绑定字段）\n")
lines.append("```json")
lines.append(dump({k: v for k, v in claims.items() if DOC in k}))
lines.append("```\n")

base = json.loads((ROOT / "docs/prd-contract-baseline.json").read_text(encoding="utf-8"))
lines.append("## 契约基线（pin 已移到 rev46）\n")
lines.append("```json")
lines.append(dump({k: v for k, v in base.items() if k in {"prd", "frozen_at"}}))
counts = {}
for item in base.get("items", []):
    key = item.get("kind") if isinstance(item, dict) else None
    counts[key] = counts.get(key, 0) + 1
lines.append(f"基线条目数：{len(base.get('items', []))}，按 kind：{counts}")
lines.append("```\n")

(OUT / "delta.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
print("delta.md", (OUT / "delta.md").stat().st_size)

prompt = f"""角色：独立只读评审者（第二轮，复核你上一轮的四条 P1）。对象是 codist 仓库 PRD-0001 **rev46**，比较 rev43 → rev46。不运行测试、不改文件、不写代码。

读这些：
- 正文 `prd/PRD-0001.md`（rev46）；快照 `prd/PRD-0001.rev46.json`、`PRD-0001.rev45.json`、`PRD-0001.rev43.json`。
- 差异材料 `dispatch/M9/REVIEW-PRD46/delta.md`（新增/改动机器块、三行版本记录、锚点与 20 条判定、基线 pin）。
- 你上一轮的结论：`dispatch/M9/REVIEW-PRD45/astra-r1-rev45.md`（fail：4 P1 + 3 P2 + 1 P3）。
- 讨论文档 `reqdiscuss/codist/2026-11-29-review-execution-bridge.md`（含新增 `#04`）；`coverage.json`、`claims.json`。
- 规则 `AGENTS.md`；实现 `src/codist/review_channel.py`、`worker.py`、`worker_prompt.py`、`review.py`、`agents.json`。

上一轮的 4 条 P1 与本次修订：
1. P1-1 请求/回执路径未写全 → REQ-182 已写明 request/回执/报告三处路径与 type 缺省口径。
2. P1-2 c1 与 type 缺省冲突、c2 忽略语义不明 → c1 必拒项已剔除 type；c2 写明「忽略字段并记 ignored_fields、不拒整次请求」。
3. P1-3 12 条判定缺绑定字段 → 已按 `codist.claims init` 重建 20 条（带 kind/basis/full_digest/section_digest），`codist.claims check` 零 finding。
4. P1-4 拒绝的跳过态未落记录 → 新增 `#04`（out_of_scope + 三条理由 + 替代路径）。
P2：版本记录两处不实表述已改（"逐字相同"补上 confirmation.at/digest；"27 条"改为 53 条并按 kind 分列）；AC-208 已写明四个用例由 DRW-0045/T01 交付、交付前只作待交付登记。

必须逐条回答（是/否 + 依据）：
1. 上一轮的 4 条 P1 是否**逐条关闭**？若有未关闭，指出还差什么，并给出它现在的行号/路径。
2. REQ-182 现在是否把「触发/执行/请求路径/回执路径/报告路径/超时/禁用项（组/模型/rubric/报告路径/waive）」写全，且与 `agents.json` + `codist.review run` 的既有语义一致（没有新造第二套通道）？
3. AC-208 四个 case 是否各自可证伪且唯一目标；c1（type 可省）与 c4（fake 通道离线）是否自洽；c2 的 `ignored_fields` 是否可判（回执里能读到）？
4. 既有 181 REQ / 207 AC 是否仍逐字未改（用 delta 的 changed/delta_45_46 核对）？
5. 讨论文档 4 个锚点是否都有判定；20 条条款是否带绑定字段且判定与锚点一致（`#02 → REQ-182`，其余 out_of_scope 有理由）？
6. 版本记录三行是否与机器块事实一致（含 rev46 的六项修订）？"rev46 不再改既有条目"是否成立？
7. `#04` 是否**如实**记录了操作员拒绝的跳过态与其理由，且没有把它偷偷实现成别的机制（检查 REQ-182/AC-208 与实现侧是否存在任何"跳过/豁免"分支）？
8. 如果一张施工图现在 pin rev46，还有什么会让钉版不成立？特别核对 AC-208 四个用例的交付责任是否已写清（`DRW-0045/T01` 新建 `tests/test_review_bridge.py`）。

输出格式（严格）：
- `VERDICT: pass|pass-with-notes|fail`
- `COUNTS: P0=<n> P1=<n> P2=<n> P3=<n>`
- `FINDINGS:` 每条一行 `- [P1] <位置> | <问题> | <依据>`；没有写 `-（无）`
- `COVERAGE: <实际核对范围>`

只读、不执行测试、不修改文件。
"""
(OUT / "prompt.md").write_text(prompt, encoding="utf-8", newline="\n")
print("prompt.md", (OUT / "prompt.md").stat().st_size)
print("changed existing:", changed, "delta45-46:", delta_45_46, "baseline items:", len(base.get("items", [])))
