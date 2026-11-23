"""ARCH rev29 评审包：算 brief（sha256/bytes/材料哈希）并生成评审提示词。"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
OUT = ROOT / "dispatch" / "M8" / "ARCH29"

MATERIALS = [
    "arch/ARCH-0001.md",
    "arch/ARCH-0001.rev28.md",
    "prd/PRD-0001.md",
    "prd/REGISTRY.json",
    "arch/ratchet.json",
    "arch/layers-allowlist.json",
    "arch/clock-allowlist.json",
    "src/codist/arch_model.py",
    "src/codist/arch_schema.py",
    "src/codist/arch_evidence.py",
    "src/codist/arch_layers.py",
    "src/codist/arch_ratchet.py",
    "docs/MILESTONES.draft.md",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prd_pin() -> dict:
    reg = json.loads((ROOT / "prd" / "REGISTRY.json").read_text(encoding="utf-8"))
    for entry in reg["entries"]:
        if entry.get("prd_id") == "PRD-0001" and entry.get("revision") == 37:
            return {"kind": "prd", "id": "PRD-0001", "rev": 37, "hash": entry["prd_hash"]}
    raise SystemExit("no rev37 in registry")


PROMPT = """# 任务：独立评审 ARCH-0001 rev29（只读，不跑测试套件）

你是独立评审者。被审对象是 `arch/ARCH-0001.md` 的 **rev29**（M8 规划的 ARCH 变更）。
你没有参与它的撰写；你的判定会直接决定它能否 `arch register` 入账。

## 硬约束

- **只读**：不许改任何文件，不许跑 `python -m unittest discover` 或全量套件（会挂死）。
  允许运行只读命令：`python -m codist.arch check arch/ARCH-0001.md`（需要 `PYTHONPATH=src`）。
- 不要凭印象：每条判定都要能指到具体的字段路径或散文行。
- 不接收「假设性风险」：说不清触发条件的不要报。

## 必读

1. `arch/ARCH-0001.md`：开头是 **rev29 变更说明**（散文），其下是 §rev28…历史说明，
   中间一个 ```codist-arch 机器块（rev29 的 JSON），文件末尾是机器块收尾。
2. `arch/ARCH-0001.rev28.md`：上一版全文，用来确认「rev28→rev29 到底改了什么」。
3. `prd/PRD-0001.md` 的机器块：`REQ-12/13/14/16/17` 与 `REQ-158..169` 的 statement 与 AC。
4. `docs/MILESTONES.draft.md`：M8 的范围声明（哪些 REQ 属 M8、哪些属 M9）。
5. 约束实现：`src/codist/arch_model.py`（模块映射与 target_state 关系）、`arch_layers.py`
   （归层与越层导入）、`arch_evidence.py`（PRD pin 核验）、`arch_ratchet.py`（规模棘轮）。
6. `arch/layers-allowlist.json`、`arch/clock-allowlist.json`、`arch/ratchet.json`。

## 要判的七件事（逐条给结论）

1. **PRD pin**：`prd` 是否恰好 `{id:"PRD-0001", rev:37, hash:<registry 里 rev37 的 prd_hash>}`，
   且 `prd/REGISTRY.json` 里 rev37 已登记。
2. **模块登记是否与 REQ 对得上**：13 个 planned 模块
   （`review_lenses`/`arch_rubric`/`review_report`/`code_bundle`/`worker`/`worker_status`/
   `worker_notifier`/`ledger_view`/`deferred_resume`/`teaching_cards`/`agents_config`/`config`/
   `channel_adapter`）是否覆盖 `REQ-12/13/14/16/17` 与 `REQ-158..168` 的**全部可机检条款**，
   有没有哪条 REQ 的硬条款没有模块承接，或者某模块其实无处安放（职责重复）。
3. **归层是否正确**：每个模块的 `layer` 是否与它实际要干的活一致；按 `arch_layers` 的
   依赖方向（domain ← service ← io/cli，adapter → io/domain），**预判**这些模块落地后会不会
   被迫写出越层导入。特别是：`worker`（cli）要驱动 `worker_status`（io）与 `worker_notifier`（io）、
   `ledger_view`（service）要读写缓存、`agents_config`（io）与 `config`（cli）的切分、
   `review_report`（service）要重生成派生视图、`channel_adapter`（adapter）要 import `channel_probe`（io）。
4. **组件归属**：13 个模块落到 `review`/`worker-runtime`/`ledger`/`plan`/`tooling`/`agent-channels`
   六个组件是否合理；组件的 `req_refs` 认领是否与 `target_state` 的 `M8` 行一致。
5. **ADR-019**：它是否是一条真正的架构决策（有 gap/options/decision/revisit），
   还是把实现细节包装成 ADR；`revisit` 的推翻条件是否可判。
6. **散文与机器块一致**：rev29 说明里的每一条声称（13 个模块、层/组件、REQ 认领范围、
   M9 不登记 `REQ-169` 模块、棘轮基线留到 rev30）是否与机器块、与 `docs/MILESTONES.draft.md` 一致；
   有没有「说明了但没做」或「做了但没说」。
7. **M8 收口风险**：以 rev28→rev29 这一步的边界看，是否引入了必须回退 PRD 或重设计分层的风险。

## 特别提醒（别误报）

- `REQ-169`（L3/L4 投影）**故意**不登记模块，它归 M9；`target_state` 的 `M8` 行只认领到 `REQ-168`。
- 13 个模块**故意**保持 `status: "planned"`：源码尚未落地，此时写 `existing` 才是错的。
- 棘轮基线**故意**不在此版收紧，rev28 说明里承诺的「due=M8」由同属 M8 的 rev30 兑现。
- `arch check` 现在会打印 `W_ARCH_RATCHET_APPROVED` 与 `W_ARCH_BUDGET_UNCALIBRATED`，
  它们是既有告警，不是本版引入。

## 输出（只输出这一段 JSON，不要别的话）

```json
{
  "conclusion": "pass 或 fail",
  "brief": "120 字以内：这一版改了什么、你判它成立的理由",
  "findings": [
    {
      "code": "短码，如 ARCH-MODULE-GAP / ARCH-LAYER / ARCH-PIN / ARCH-PROSE-DRIFT / ARCH-ADR",
      "path": "字段路径或行号，如 /modules/122/layer 或 第 9 行",
      "severity": "P0|P1|P2|P3",
      "message": "问题是什么，为什么这样就不成立",
      "fix": "可执行修法"
    }
  ]
}
```

判定口径：有任何 P0/P1 就是 `fail`；只有 P2/P3 可给 `pass` 但必须在 `findings` 里列全。
没问题就给 `conclusion: "pass"` 与空 `findings`。
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    doc = ROOT / "arch" / "ARCH-0001.md"
    materials = {}
    for rel in MATERIALS:
        path = ROOT / rel
        if not path.is_file():
            raise SystemExit(f"missing material: {rel}")
        materials[rel] = sha256(path)
    text = doc.read_text(encoding="utf-8")
    block = json.loads(re.search(r"```codist-arch\n(.*?)\n```", text, re.S).group(1))
    brief = {
        "artifact": {
            "kind": "arch",
            "id": block["arch_id"],
            "rev": block["revision"],
            "label": "ARCH-0001 rev29（M8 十三模块 planned + 钉 PRD rev37 + ADR-019）",
            "path": "arch/ARCH-0001.md",
            "sha256": sha256(doc),
            "bytes_len": doc.stat().st_size,
        },
        "pins": [prd_pin()],
        "rubric": "codist/review-rubric@1",
        "materials": materials,
    }
    (OUT / "review-brief.json").write_text(
        json.dumps(brief, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    import sys

    rnd = 1
    if "--round" in sys.argv:
        rnd = int(sys.argv[sys.argv.index("--round") + 1])
    if rnd >= 2:
        prior = json.loads((OUT / f"review-r{rnd - 1}.json").read_text(encoding="utf-8"))
        rows = [f"\n\n## 上一轮（r{rnd - 1}）的 finding 与督导处置（**逐条核，别只看结论**）\n"]
        rows.append("r%d 结论：`%s`，共 %d 条。督导**全部判为成立**，处置如下：\n"
                    % (rnd - 1, prior["conclusion"], len(prior["findings"])))
        for item in prior["findings"]:
            rows.append(f"- `{item['code']}`（{item['severity']}，`{item['path']}`）：{item['message'][:200]}")
            rows.append(f"  - 修法：{item.get('fix', '')[:240]}")
        rows.append(
            f"\n**本轮要做的事**：① 逐条确认上面每条是否**真的**被修好（去文档里找证据，别信这段自述）；"
            "② 找修法引入的新问题（尤其是 §3 的分层描述与机器块 `/layers` 是否一致、"
            "ADR-019 限定 type=code 后是否与其他类型的现有报告规则打架、"
            "以及各条「已被 rev29 取代」的说明彼此是否矛盾）；"
            "③ 仍然只输出约定 JSON。\n"
            "如果确实已经没有 P0/P1/P2，就判 `pass` 并只列 P3 或空 findings。\n"
        )
        target = OUT / f"review-prompt-r{rnd}.md"
        target.write_text(PROMPT + "\n".join(rows), encoding="utf-8", newline="\n")
        print(f"r{rnd} prompt written: {target} (prior findings {len(prior['findings'])})")
    print(f"brief sha256={brief['artifact']['sha256'][:16]}… bytes={brief['artifact']['bytes_len']} "
          f"materials={len(materials)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
