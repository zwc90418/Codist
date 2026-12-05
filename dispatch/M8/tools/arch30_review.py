"""ARCH rev30 评审包：算 brief 并生成评审提示词（单轮，只审"棘轮重铺"这一件事）。"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "dispatch" / "M8" / "ARCH30"

MATERIALS = [
    "arch/ARCH-0001.md",
    "arch/ratchet.json",
    "arch/ratchet-baselines/ARCH-0001.rev30.json",
    "arch/ratchet-baselines/ARCH-0001.rev25.json",
    "src/codist/arch_ratchet.py",
    "src/codist/arch_review.py",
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


PROMPT = """# 任务：独立评审 ARCH-0001 **rev30**（只读，不跑测试套件）

你是独立评审者。被审对象是 `arch/ARCH-0001.md` 的 **rev30**：一次**只改棘轮基线、不动机器块**的修订。
你没有参与它；你的判定决定它能否 `arch register` 入账。

## 硬约束

- **只读**：不许改文件，不许跑全量套件。允许 `PYTHONPATH=src python -m codist.arch check arch/ARCH-0001.md`。
- 每条判定指到具体字段路径或行号；说不清触发条件的"假设性风险"不要报。

## 必读

1. `arch/ARCH-0001.md`：开头是 **rev30 变更说明**，其下是 rev29…历史说明，中间是 ```codist-arch 机器块。
2. `arch/ratchet.json`（工作基线）与 `arch/ratchet-baselines/ARCH-0001.rev30.json`（本版冻结快照）：
   **两者字节必须相同**。
3. `arch/ratchet-baselines/ARCH-0001.rev25.json`（父基线）：用来算"到底调了哪些文件的额度"。
4. `src/codist/arch_ratchet.py`：`_valid_row` / `_valid_approval` / `check_ratchet` 的实际判据。
5. `docs/MILESTONES.draft.md`：M8/M9 边界。

## 这一版做了什么（自陈，你要核它是否成立）

rev29 的基线把 `review.py`（2038/2052）、`drawing.py`（1473/1473）等文件卡在**当前行数**，
施工期改一行即 `E_ARCH_RATCHET_GROWTH`；`drawing_relations.py`（397）、`impact_points.py`（400）、
`worker.py`（400）又压在 400 行上限，任何真实修复触发 `E_ARCH_RATCHET_NEW`。
rev30 因此：① 新冻结快照；② 三个 ≥400 行文件保持现状行数为基线、另给 `approval`（owner=supervisor，
到期=M8 收口批）；③ 三个 ≤400 行文件以 **401** 为现状上限、`approval` 给真正上限；
④ 机器块一字不改（`arch_hash` 不变，已注册图纸不需要重钉）；⑤ 标记行改指 rev30 快照并附 `grant.recorded`。

## 你要回答的问题（逐条，别合并）

1. 这次 rebaseline 是否违反 **R1**（冻结现状基线 / 新增或恶化阻断 / 例外必须有 owner 与到期日）
   与 **R14**（门禁基础设施必须持续运行）？特别核：**例外真的带 owner 与到期日了吗？到期日可核吗？**
2. 对三个 ≤400 行文件用"401 + approval"的写法，是否只是绕开 `E_ARCH_RATCHET_NEW` 的字面，
   而丢掉了它"新文件不得超过 400 行"的意图？如果是，给出不绕开的替代写法。
3. `approval.lines` 给出的上限是否有依据（不是拍脑袋）？超额使用时会不会至少留下
   `W_ARCH_RATCHET_APPROVED` 痕迹？
4. 机器块一字不改 → `arch_hash` 与消费切片不变 → 已注册图纸（`DRW-0023`/`DRW-0024`）**不需要重钉**。
   这个推论成立吗？请按 `drawing_arch_pin` 的判定链（pin hash / `E_ARCH_STALE` / 消费切片等价）核一遍。
5. 本版是否引入了"基线已放宽、但没有任何后续收紧机制"的悬空风险？如果会，指出到期后必须做什么。

## 输出（JSON，除它以外不要写别的）

```json
{
  "conclusion": "pass 或 fail",
  "brief": "120 字以内：这版改了什么、你判它成立的理由",
  "findings": [
    {"code": "短码", "path": "字段路径或行号", "severity": "P0|P1|P2|P3",
     "message": "问题是什么、为什么这样不成立", "fix": "可执行修法"}
  ]
}
```

口径：任何 P0/P1 → `fail`；只有 P2/P3 可 `pass` 但必须列全。没问题就给 `pass` 与空 `findings`。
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
        "artifact": {"kind": "arch", "id": block["arch_id"], "rev": block["revision"],
                     "label": "ARCH-0001 rev30（棘轮基线按批准额度重铺，机器块不动）",
                     "path": "arch/ARCH-0001.md", "sha256": sha256(doc),
                     "bytes_len": doc.stat().st_size},
        "pins": [prd_pin()],
        "rubric": "codist/review-rubric@1",
        "materials": materials,
    }
    (OUT / "review-brief.json").write_text(json.dumps(brief, ensure_ascii=False, indent=2) + "\n",
                                           encoding="utf-8", newline="\n")
    (OUT / "review-prompt-r1.md").write_text(PROMPT, encoding="utf-8", newline="\n")
    print(json.dumps({"rev": block["revision"], "sha256": brief["artifact"]["sha256"],
                      "prompt": (OUT / "review-prompt-r1.md").as_posix()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
