# -*- coding: utf-8 -*-
"""Generate the six independent-review prompts for DEBT-REVIEW-A.

Read-only with respect to drawings/: only reads them and writes under
dispatch/DEBT-REVIEW-A/prompts/.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "dispatch" / "DEBT-REVIEW-A" / "prompts"

ITEMS = [
    ("DRW-0001", 28),
    ("DRW-0002", 25),
    ("DRW-0003", 16),
    ("DRW-0004", 5),
    ("DRW-0011", 1),
    ("DRW-0012", 1),
]

TEMPLATE = """# 独立评审题目：{did} rev{rev}（A 组历史图纸补审）

你是独立评审者，与出图/施工不是同一侧。仓库根 `F:\\codist`，只读审查。

**边界（必须遵守）**：不要修改任何文件；不要 `git` 写操作；不要注册；不要跑测试套件；不要执行会写盘的命令。可以读 `drawings/`、`prd/`、`arch/`、`src/`、`tests/`、`reviews/`、`dispatch/` 下的文件来核对事实。

## 被评对象与已核对事实（仍请你复核）

- 图纸正文：`{path}`（{lines} 行），其中 fenced `codist-drawing` 机器块的 `revision` = **{rev}**。
- 图标题：{title}
- 图声明范围：`scope.req_refs` = {reqs}；`scope.ac_refs` = {acs}
- 任务（机器块 `tasks[]`）：{tasks}
- 机器块 `architecture.modules[]`：{modules}
- 注册快照（只读事实，里面钉的是历史版本）：`drawings/{did}.rev{rev}.json` → `prd` = PRD-0001 rev{pin_prd}（`{pin_prd_hash}`），`architecture.arch` = ARCH-0001 rev{pin_arch}（`{pin_arch_hash}`）。
- 当前上游（评审基准）：PRD-0001 **rev32**（`prd/PRD-0001.md`，prd_hash `ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a`）；ARCH-0001 **rev{arch_rev}**（`arch/ARCH-0001.md` 当前机器块，arch_hash `{arch_hash}`；若注册投影尚为旧版，以当前正文机器块为准，rev18 相对 rev17 只增不删）。

## 背景（不要据此预设结论）

- 本图是 M1–M3 的已收口历史制品，只读；本轮任务是补评审记录，不是改图。
- PRD rev32 新增 REQ-140…REQ-152、AC-165…AC-178（worker 类型/三轴/提交门/干跑与激活/通道/预算/类型 md/收据/权限/自评审/教学门）。历史图不要求覆盖这些新需求；**只有本图正文或判据按 PRD rev32 / ARCH 当前契约会被判错**，才算“直接冲突”。仅仅沿用旧口径、引用旧版本叙述，不算冲突。
- 图内 `依据` 段写的旧 PRD rev（如 rev11/rev17）是历史叙述；判冲突时以当前已注册的 rev32 为准。
- ARCH rev17 只登记已声明的模块/层。图纸引用的模块如果不在当前 ARCH 机器块里，或者声明的 layer 与 ARCH 不一致，按第 4 问如实报。

## 必答五问（逐问回答，每条给 `file:line` 或机器块路径）

1. **机器块与正文是否一致**：任务、判据（`expected`/`steps`/`done_when`）、产出物（`deliverables`）、依赖（`depends_on`/`prerequisite`）在机器块与正文叙述之间有没有对不上的地方？有没有正文说了、机器块没写，或机器块写了、正文否认的？
2. **每条任务的判据是否可执行**：命令能否在仓库里跑；断言是否既能红又能绿；有没有“人工看一眼”冒充机器判据；有没有退出码假绿、只断言非空字符串、只断言退出码而不看拒绝码/首行、测试目标不存在等。可以读 `src/codist/` 与 `tests/` 来核对，但不要执行测试套件。
3. **追溯是否成立**：`traces.req_refs` / `traces.ac_refs`（含顶层 `scope` 与逐任务 `traces`）是否覆盖该图声明范围的每条 REQ/AC；是否把不属于本图范围的需求挂上来；每个 task 的 `traces` 与 `deliverables[].req_refs` 是否自洽。请对照 `prd/PRD-0001.md` 的 REQ/AC 语句核对语义，不只对编号。
4. **与当前 ARCH 是否一致**：`architecture.modules[]` 引用的每个模块是否都在 `arch/ARCH-0001.md` 的机器块里登记（`id` 与 `layer`）；声明的层依赖是否与 ARCH 的层规则冲突；有没有把目标态模块当成已实现（本图是历史图，重点看声明本身是否指向已登记模块）。
5. **与 PRD rev32 / ARCH 当前口径的直接冲突**：本图正文里是否有“按今天已注册的契约会被判错”的表述（不是历史叙述）。重点但不要限于：REQ-06 的代码 worker 状态链、REQ-131 的 P0–P3 与 P2 债归属、REQ-141 的四类 worker 与 stage 由工具给、REQ-143 的提交门只关制品类、REQ-144 的干跑、REQ-150 的 `drawing.activated`、REQ-145/146 的通道与预算。若只是旧版本口径、按当时契约自洽，判为历史口径，不报冲突；若按当前契约会判错，给 `file:line`。

## 分级（严格按定义，不要凑数、不要升级）

- **P0**：图不可实现，或判据不可执行且无替代。
- **P1**：追溯缺失，或判据会假绿/假红。
- **P2**：文档口径漂移、表述不清，但仍可执行。
- **P3**：措辞。

结论规则：存在 P0 或 P1 → `fail`；只有 P2/P3 → `pass-with-notes`；一条都没有 → `pass`。

## 输出格式

先给一段简短总结，再按下面结构输出。每条 finding 必须能落到具体文件行（正文 `file:line`，机器块用 `drawings/…md#codist-drawing.tasks[i]` 这类路径），并写清理由。

```
## 逐问回答
### 1. 机器块与正文一致性
...
### 2. 判据可执行性
...
### 3. 追溯
...
### 4. 与 ARCH 一致
...
### 5. 与 PRD rev32 / ARCH 当前口径的直接冲突
...

## Findings
| id | severity | path | summary |
|---|---|---|---|
| F-01 | p2 | drawings/{did}.md:123 | ... |

## 计数与结论
- 结论：pass-with-notes
- 计数：p0=0 p1=0 p2=1 p3=0
```

最后**必须**再输出一个 fenced 机器块，内容为合法 JSON，字段名与取值严格如下（`counts` 必须与 Findings 表逐条一致；没有 findings 时写空数组）：

```codist-review-result
{{
  "conclusion": "pass-with-notes",
  "counts": {{"p0": 0, "p1": 0, "p2": 1, "p3": 0}},
  "findings": [
    {{"id": "F-01", "severity": "p2", "path": "drawings/{did}.md:123", "summary": "一句话"}}
  ]
}}
```

`conclusion` 只许取 `pass` / `pass-with-notes` / `fail`。不要输出除上述结构之外的其他结论块。
"""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for did, rev in ITEMS:
        path = f"drawings/{did}.md"
        text = (ROOT / path).read_text(encoding="utf-8")
        match = re.search(r"```codist-drawing\s*\n(.*?)\n```", text, re.S)
        if match is None:
            raise SystemExit(f"{did}: no codist-drawing block")
        block = json.loads(match.group(1))
        if block.get("revision") != rev:
            raise SystemExit(f"{did}: revision {block.get('revision')} != {rev}")
        tasks = [
            {
                "task_id": item.get("task_id"),
                "title": item.get("title"),
                "depends_on": item.get("depends_on"),
            }
            for item in block.get("tasks", [])
        ]
        modules = [
            {
                "id": item.get("id"),
                "layer": item.get("layer"),
            }
            for item in block.get("architecture", {}).get("modules", [])
        ]
        snapshot = json.loads(
            (ROOT / f"drawings/{did}.rev{rev}.json").read_text(encoding="utf-8")
        )
        prd_pin = snapshot.get("prd") or {}
        arch_pin = (snapshot.get("architecture") or {}).get("arch") or {}
        arch_text = (ROOT / "arch/ARCH-0001.md").read_text(encoding="utf-8")
        arch_match = re.search(r"```codist-arch\s*\n(.*?)\n```", arch_text, re.S)
        if arch_match is None:
            raise SystemExit("ARCH-0001.md: no codist-arch block")
        arch_block = json.loads(arch_match.group(1))
        from codist.drawing_arch_pin import arch_hash  # noqa: E402  (local import)

        prompt = TEMPLATE.format(
            did=did,
            rev=rev,
            path=path,
            lines=len(text.splitlines()),
            title=block.get("title"),
            reqs=json.dumps(block["scope"]["req_refs"], ensure_ascii=False),
            acs=json.dumps(block["scope"]["ac_refs"], ensure_ascii=False),
            tasks=json.dumps(tasks, ensure_ascii=False),
            modules=json.dumps(modules, ensure_ascii=False),
            pin_prd=prd_pin.get("rev"),
            pin_prd_hash=prd_pin.get("hash"),
            pin_arch=arch_pin.get("revision"),
            pin_arch_hash=arch_pin.get("hash"),
            arch_rev=arch_block.get("revision"),
            arch_hash=arch_hash(arch_block),
        )
        target = OUT / f"{did}.r1.md"
        target.write_text(prompt, encoding="utf-8", newline="\n")
        print(f"wrote {target} ({len(prompt.encode('utf-8'))} bytes)")


if __name__ == "__main__":
    main()
