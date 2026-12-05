"""只读：为 B 组 6 张历史图纸生成评审题目（不改图纸）。"""

from __future__ import annotations

import json
from pathlib import Path

RUN = Path("dispatch/DEBT-REVIEW-B/run")
OUT = Path("dispatch/DEBT-REVIEW-B/prompts")
OUT.mkdir(parents=True, exist_ok=True)

dump = json.loads((RUN / "dump.json").read_text(encoding="utf-8-sig"))

PRD_MACHINE = json.loads(
    Path("prd/PRD-0001.rev32.json").read_text(encoding="utf-8-sig")
)["machine"]
REQ_INDEX = {row["req_id"]: row for row in PRD_MACHINE["requirements"]}
for _did, _info in dump.items():
    _anchors: list[str] = []
    for _rid in _info["trace_req_union"]:
        for _anchor in REQ_INDEX[_rid].get("source_refs") or []:
            if _anchor not in _anchors:
                _anchors.append(_anchor)
    _info["anchors"] = sorted(_anchors)

PRD_REV = 32
PRD_HASH = "ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a"
ARCH_REV = 17
ARCH_HASH = "aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c"

EXTRA = {
    "DRW-0016": (
        "本图额外要求（必答）：它声明的**评审与收口链路**是否与 PRD rev32 的 REQ-142 / REQ-143 一致。\n"
        "具体比对：REQ-142 的 worker 阶段序列（提交 → 督导签署 → 注册；制品类提交 = 草稿 + 评审报告 + "
        "findings 清单 + 收据；讨论阶段收据 not_applicable；提交进 reviewing、通过进 accepted）；"
        "REQ-143 的提交门（只关制品类 worker；需评审阶段没有 `codist/review@2` 或与内容哈希不符不得提交；"
        "P0/P1 归零、P2 完整申请并由督导接收、argue 未裁决视为未达成、waive 只有督导能发；"
        "评审 type 与 worker_type 匹配）。本图钉的是 PRD rev31，rev32 新加了 REQ-140…REQ-152；"
        "只有「按当前契约会被判错」才算冲突，历史口径（如按 rev31 写的字段/顺序）不算。"
    ),
    "DRW-0019": (
        "本图额外要求（必答）：它声明的**评审与收口链路**（P0–P3 债务、收口门、reviewer 通道探针、"
        "规则注入与进度报告）是否与 PRD rev32 的 REQ-142 / REQ-143 一致。\n"
        "具体比对：REQ-142 的阶段序列与提交内容（制品类 = 草稿 + 评审报告 + findings 清单 + 收据，"
        "签署只改 confirmation、不参与内容绑定）；REQ-143 的提交门（只关制品类、P0/P1 归零、P2 由督导"
        "接收落账、argue 未裁决视为未达成、waive 只有督导能发、评审 type 与 worker_type 匹配）。"
        "本图钉 PRD rev31；rev32 新增 REQ-140…REQ-152 与 AC-165…AC-178。"
        "只有「按当前契约会被判错」才算冲突，历史口径不算。"
    ),
}

TEMPLATE = """# 只读独立评审：{did} rev{rev}（B 组历史图纸补审）

你是独立评审者（模型 gpt-6-astra，reasoning effort high）。本轮**只读**：

- 不要修改、创建或删除任何文件（图纸、实现、账本、评审记录都不许写）；
- 不要注册、不要写 Git、不要 `codex apply`；
- **不要跑测试套件**（`tests/` 下任何 `unittest`/`pytest` 都不要跑）。本审计是静态评审：只读文件 + 比对上位契约；
  允许的只有阅读与必要的最小 `git log`/`Get-Content` 级只读查看。

## 一、被评对象

- 文件：`{path}`（当前字节 sha256=`{sha}`，`{blen}` 字节，共 {lines} 行）
- 机器块：第 {b0}–{b1} 行的 ` ```codist-drawing ` 围栏（`schema: {schema}`，`revision: {rev}`，`milestone: {milestone}`）
- 已注册快照：`drawings/{did}.rev{rev}.json`（可与正文交叉比对）
- 标题：{title}
- 声明范围 `scope`：`req_refs` = {reqs}；`ac_refs` = {acs}
- 任务：{task_ids} 共 {ntask} 条
- `architecture.modules[]` 共 {nmodule} 个：{modules}
- 入口 `entrypoints` 共 {nep} 条、接线 `wiring` 共 {nwiring} 条
- 图纸自己钉的上游（注册时的事实）：PRD-0001 rev{pprd}（`{phash}`）、ARCH-0001 rev{parch}（`{ahash}`）
- **评审发生时的当前上游**：PRD-0001 **rev32**（内容哈希 `{PRD_HASH}`，152 条 REQ / 178 条 AC，见 `prd/PRD-0001.md` 与 `prd/PRD-0001.rev32.json`）；ARCH-0001 **rev17**（内容哈希 `{ARCH_HASH}`，`arch/ARCH-0001.md`；**rev18 尚未注册**，因此没有 rev18 可对，冲突比对一律按 ARCH rev17 的现状）
- 相关需求讨论锚点（该图 traces 覆盖的 REQ 的 source_refs）：
{anchors}

图纸是**已注册的只读历史制品**：本轮目标是补一次评审并把发现如实登记成债，**不修图**（改正文就要换 rev，等于重开图纸，本轮明确不做）。所以：发现问题只登记，不要给"改图纸"的施工方案；`reviews/REVIEW-DEBT.json` 里它登记为未评审，这是已知事实，不计 finding。

## 二、你必须回答的五个问题

1. **机器块与正文是否一致**：任务、判据（steps / done_when.evidence）、产出物（deliverables）、依赖（depends_on / prerequisite）、入口与接线、`traces` 是否在机器块与正文里对得上；有没有正文承诺了而机器块没写（或反过来）的地方。
2. **每条任务的判据是否可执行**：命令能不能真跑（`{{python}}` 之类占位是否可替换、路径/测试点是否存在或会被本图创建）、断言能不能真红真绿（`expect_exit`、`done_when.fail`、`expected` 里的 machine 断言）、有没有"人工看一眼"冒充机器判据（`manual` 只能用于 AC 本来就声明 manual 的场合）、负例是否真能把错实现判红。
3. **追溯是否成立**：`traces.req_refs` / `traces.ac_refs`（以及 `scope`）是否覆盖该图声明范围的每条 REQ/AC；有没有把不属于本图范围的需求/验收挂上来；每条 AC 是否能落到具体任务的判据。
4. **与 `arch/ARCH-0001.md` 的模块/层声明是否一致**：`architecture.modules[].id` 引用的模块是否都已在 ARCH-0001 登记、层归属是否与 ARCH 一致、`path_prefix` 与 ARCH 的路径对得上；本图新增的模块是否在 ARCH 里有登记（没有登记 = 按当前 `drawing_arch_pin` 规则会被判 `E_ARCH_MODULE_UNKNOWN`）。
5. **与本轮 PRD rev32 / ARCH rev17 的冲突**：正文里是否有**按当前契约会被判错**的表述（字段名、事件名、命令、状态闭集、判据口径、门的位置）。**历史口径不算冲突**（图纸钉的是旧版 PRD/ARCH，按当时契约写的东西只要不与当前契约直接矛盾就不算）。只报"照它做会被当前校验器/门判错"的条目。

{extra}

## 三、定级（严格按此，不许降级或合并）

- **P0**：图不可实现，或判据不可执行且无替代路径（照图施工必然做不出来 / 永远判不了）。
- **P1**：追溯缺失（REQ/AC 没覆盖、挂错需求），或判据会**假绿/假红**（命令能跑但断言证明不了要证明的事、负例不红、正例恒绿）。
- **P2**：文档口径漂移、表述不清、模块/路径声明不精确，但仍然可执行。
- **P3**：措辞、排版、编号笔误。

判定要克制：只有能指到具体行、并能说明"为什么它判不了/会判错"的才升级；纯风格问题不要写成 P1。

## 四、输出格式（必须严格遵守）

逐条发现写成：

```
### F<n> [P0|P1|P2|P3] <file>:<line> — <一句话标题>
- 证据：<引用该行/该段的原文关键片段，说明它为什么不可执行/不可追溯/会假绿/与当前契约冲突>
- 理由：<为什么这个级别，不升级/不降级的依据>
- 影响：<哪条任务/哪条 REQ/AC 因此判不了或判错>
```

要求：

- 每条都要给 `file:line`（`drawings/{did}.md:<行号>`，必要时 `arch/ARCH-0001.md:<行号>`、`prd/PRD-0001.md:<行号>`、`tests/...:<行号>`）；行号必须是你实际读到的行。
- 没有发现的级别不要硬凑；一条都不写就写「无」。
- 不改图纸、不写修复补丁；`理由` 里可以指出"应该由哪条 REQ/哪个校验器兜住"。

报告最后**必须原样**给出这一段（不要加粗、不要加表、不要改字）：

```
## 计数与结论
p0: <整数>
p1: <整数>
p2: <整数>
p3: <整数>
conclusion: <pass | pass-with-notes | fail>
```

结论口径：`p0==0 且 p1==0` 才能是 `pass` 或 `pass-with-notes`（有 P2/P3 就是 `pass-with-notes`）；`p0>0 或 p1>0` 必须是 `fail`。不许把 fail 写成 pass-with-notes。
"""


for did, info in dump.items():
    reqs = "、".join(info["scope"]["req_refs"])
    acs = "、".join(info["scope"]["ac_refs"])
    per_task = info["per_task"]
    task_lines = "\n".join(
        f"  - `{t['task_id']}` {t['title']}（depends_on={t['depends_on']}，"
        f"evidence={t['evidence']}，traces req={t['req_refs']} ac={t['ac_refs']}）"
        for t in per_task
    )
    anchors = "\n".join(f"  - `reqdiscuss/{a}`" for a in info.get("anchors", []))
    prompt = TEMPLATE.format(
        did=did,
        rev=info["revision"],
        path=info["path"],
        sha=info["sha256"],
        blen=info["bytes_len"],
        lines=info["total_lines"],
        b0=info["block_lines"][0],
        b1=info["block_lines"][1],
        schema=info["schema"],
        milestone=info["milestone"],
        title=info["title"],
        reqs=reqs,
        acs=acs,
        task_ids="、".join(info["task_ids"]),
        ntask=info["task_count"],
        nmodule=info["module_count"],
        modules="、".join(f"`{m['id']}`({m['layer']})" for m in info["modules"]),
        nep=info["entrypoint_count"],
        nwiring=info["wiring_count"],
        pprd=info["prd_pin"]["rev"],
        phash=info["prd_pin"]["hash"],
        parch=info["arch_pin"]["revision"],
        ahash=info["arch_pin"]["hash"],
        PRD_HASH=PRD_HASH,
        ARCH_HASH=ARCH_HASH,
        anchors=anchors,
        extra=EXTRA.get(did, ""),
    )
    prompt = prompt.replace("{did}", did)
    tail = "\n\n## 五、本图任务清单（供逐条核对判据，正文里也有）\n\n" + task_lines + "\n"
    (OUT / f"{did}.r1.md").write_text(prompt + tail, encoding="utf-8", newline="\n")
    print("wrote", OUT / f"{did}.r1.md", len(prompt + tail))
