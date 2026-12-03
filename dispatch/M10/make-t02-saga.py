# -*- coding: utf-8 -*-
"""生成 DRW-0056/T02 全过程档案（只读现有评审/调查文件，输出一份 Markdown）。"""
import glob, os, re, json
from datetime import datetime, timezone, timedelta

ROOT = "F:/codist"
OUT = os.path.join(ROOT, "dispatch/M10/T02-SAGA.md")
TZ = timezone(timedelta(hours=8))

def first_para(text):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    out = []
    for l in lines[1:]:
        if l.startswith(("#", "|", "-", "`", "**P")):
            break
        out.append(l)
        if sum(len(x) for x in out) > 220:
            break
    s = " ".join(out)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    return s[:300]

def rounds():
    rows = []
    for p in glob.glob(os.path.join(ROOT, "dispatch/DRW-0056/T02/astra-r*.md")):
        n = int(re.search(r"astra-r(\d+)\.md$", p).group(1))
        t = open(p, encoding="utf-8").read()
        m = re.search(r"verdict:\s*(\w+)", t)
        mt = datetime.fromtimestamp(os.path.getmtime(p), TZ).strftime("%m-%d %H:%M")
        rows.append((n, mt, m.group(1) if m else "?", first_para(t)))
    return sorted(rows)

def investigations():
    rows = []
    for p in sorted(glob.glob(os.path.join(ROOT, "dispatch/M10/investigation-0056*result.md"))):
        t = open(p, encoding="utf-8").read()
        m = re.search(r"verdict:\s*([\w-]+)", t)
        rows.append((os.path.basename(p), m.group(1) if m else "?", first_para(t)))
    return rows

def line_counts():
    out = {}
    for rel in ("src/codist/review_checks.py", "src/codist/doc_review.py",
                "src/codist/review_store.py", "tests/test_doc_review_run.py"):
        out[rel] = sum(1 for _ in open(os.path.join(ROOT, rel), encoding="utf-8"))
    return out

L = []
L.append("# DRW-0056/T02「文档 delta 继承」全过程档案\n")
L.append("> 用途：交给独立调查 worker 做一次彻底排查。所有结论都以仓库文件为准；本档案只做索引与归纳，不改任何代码/账本/图纸。\n")
L.append(f"> 生成时间：{datetime.now(TZ).strftime('%Y-%m-%d %H:%M %z')}（+08:00）\n")

L.append("\n## 0. 一句话现状\n")
L.append("T02 要实现「上一版评审覆盖过的项，在项与相关输入未变时可继承；否则重审」。从 R1 到 R31 共 23 轮独立评审（全部 fail，R3 之外无 pass），换了三种判据（子串+标签 → 可见窗口 → S4 同对象原文），做了 4 次独立调查，至今 R31 仍报 4 P1 + 1 P2，未受理。\n")

L.append("\n## 1. 任务合同（不可越过的边界）\n")
L.append("- 图：`drawings/DRW-0056.md`（rev1），T02「执行文档评审并生成可重放的逐项证据」，覆盖 REQ-208 / AC-234。\n")
L.append("- 写集（登记值）：`doc_review.py`、`review_model.py`、`milestones.py`、`review_checks.py`、`tests/test_doc_review_run.py`；本轮督导另批 `review_store.py`（净增 ≤0）与放宽行数（`review_checks` ≤1937、`doc_review` ≤500，依据 `dispatch/M10/approval-s4.md` 与操作员 50% 棘轮授权）。\n")
L.append("- 验收硬线：P0/P1 必须为 0；不得删断言、不得放宽判据、不得把失败降级为警告；`tests.test_doc_review_run` + 159 项关联回归全绿。\n")
L.append("- 相关规则：AGENTS.md 的 M1（实现+检查+可复核收据）、R3/R4（单一权威、不复制规则）、R22（确定性/可注入时钟）。\n")

L.append("\n## 2. 为什么难：判据要回答的三个问题\n")
L.append("1. **来源可信**：上一版的「covered/clear」是否真由独立评审产生，评审当时实际看到了哪段材料、引用了哪段原文？\n")
L.append("2. **对象同一**：这一版承载该证据的业务对象（REQ/AC/术语、里程碑字段、图纸任务）是否还是同一个，相关输入原文是否逐字节未变？\n")
L.append("3. **分流正确**：全链相同 → `inherited`；当前版相对直接前驱可证变化 → `delta_current` 并实际派题；中间已证变化 → `prior_chain_changed_intermediate`；缺原文/歧义/只有投影 → `delta_missing`；身份或摘要矛盾 → `stale`。**不能用 rev1 与 rev3 的差异覆盖不可核的 rev2。**\n")
L.append("难点在于：历史包（`reviews/*.review.json` + `review_report`/`exec`）最初不是为「跨版本证明」设计的——它绑定的是当时的题面、材料路径与摘录，**没有绑定上游整件原文的 SHA**；而现在的重放要在一份可能被替换、被截断、被换行归一化的材料上重新证明「同一段原文」。\n")

L.append("\n## 3. 三种判据的演进（失败模式的代际）\n")
L.append("### 代 A：子串 + 字段标签（R9–R17）\n")
L.append("- 做法：在原始 JSON 文本里找 `quote`，记录命中的字段标签（`(mid, field)`、`(mid, after, i)`），逐跳要求同标签里还能找到该子串。\n")
L.append("- 典型失败：跨字段替代（`title` 的 `\\u0041` 换到 `from_state`）、多行引文含空白行丢失标签后退回行上下文、宽引文两处各过一半、索引失败（U+2028/重复 id）即全空表退回上下文、字段值变了但只要还含子串就跳过上下文。\n")
L.append("- 结论：**子串存在 ≠ 证据仍在**。\n")
L.append("### 代 B：可见窗口（R19–R24）\n")
L.append("- 做法：每一跳按该跳实际可见范围（摘录前 160 字符、分片 `start_byte/end_byte`、围栏内外）重建同一次命中，目标端不得在完整对象里重搜。\n")
L.append("- 典型失败：散文引文移入索引失败的机器块、上游引文移到第 160 字符之后、历史正文 `read_text` 折叠 CRLF、分片切在词元内部/同片同词多处被去重、半 CRLF 对齐、缺窗口被 `cur_changed` 覆盖、重复 id 局部证明越界。\n")
L.append("- 结论：**窗口组合爆炸**（摘录×分片×换行×围栏×词元×重叠），每修一处冒一处；两版 prompt 可逐字节相同而原始切口不同。\n")
L.append("### 代 C：S4 保守判据（R25–R31，操作员已批准）\n")
L.append("- 做法（`dispatch/M10/approval-s4.md`）：来源版证明一次对象归属；每跳只证明「同一业务对象 + 该项消费的相关输入原文逐字节未变」；不再要求目标版展示同一次命中。\n")
L.append("- 已批准改判：`prefixABC → prefix\\u0041BC`、`😀 ↔ \\ud83d\\ude00`、`prior_chain` 数组重数变化、宽引文跨字段、`alpha\"},` 跨对象逗号（不可核）。\n")
L.append("- 保留继承：U+2028 外部位移、对象内连续宽引文、合法等价换钉。\n")
L.append("- 典型失败（R26/R28/R31）：上游 REQ 的关联 AC 少展开一层；任务 pin `2.0` 与 `2` 字典相等；机器块与原文取自两份文件；无 `schema` 旧投影当原文；缺直接前驱误派；历史 `inherited` 边无条件按 S4；机器事实（PRD impact/最新图纸）二次读盘；历史上游整件未绑定 exec；缺 `.raw` 掩盖 exec 身份冲突；同版前驱矛盾绑定被缓存跳过；不完整冻结计划仍派题。\n")
L.append("- 结论：S4 判据本身被两次调查判为可封闭，但**实现反复在入口/历史包/缓存旁路失败**。\n")

L.append("\n## 4. 四次独立调查（可直接读原文）\n")
for name, verdict, para in investigations():
    L.append(f"- **{name}** — `verdict: {verdict}`\n  - {para}\n")

L.append("\n## 5. 逐轮评审时间线（自动从 `astra-rN.md` 提取）\n")
L.append("| 轮 | 时间(+08) | 结论 | 首段摘要 |\n|---|---|---|---|\n")
for n, mt, v, para in rounds():
    para = para.replace("|", "/").replace("\n", " ")
    L.append(f"| R{n} | {mt} | {v} | {para} |\n")
L.append("\n> 说明：R5/R16/R17/R26/R28/R31 等文件的首段不含编号条目，P 级数量以原文为准；本表只做定位。\n")

L.append("\n## 6. 修复轮与派工书索引\n")
L.append("`dispatch/DRW-0056/T02/` 下：\n")
L.append("- 早期：`prompt.md`、`prompt-repair.md`、`prompt-resume.md`、`prompt-repair-r9.md`\n")
L.append("- 代 B：`prompt-repair-r17.md`、`prompt-repair-r19.md`、`prompt-repair-r21.md`、`prompt-resume-r21.md`、`prompt-repair-r23.md`\n")
L.append("- 代 C：`prompt-repair-r25.md`、`prompt-repair-r27.md`、`prompt-repair-r29.md`、`prompt-repair-r30.md`\n")
L.append("- 收据：`report-r17/r19/r21/r23/r25/r27/r30.md`、`blocked-r19/r21/r29.md`、各轮 `astra-rN.md`。\n")

L.append("\n## 7. 当前代码与测试状态（R31 时点）\n")
for k, v in line_counts().items():
    L.append(f"- `{k}`：{v} 行\n")
L.append("- 测试：`tests.test_doc_review_run` 23/23、6 组关联回归 159/159、`git diff --check` 0（督导复跑）。\n")
L.append("- 工作树：全部改动未 commit；`ledger` 有 T03 激活等未提交事件；`src`/`tests` 与 0058/T03 的改动混在工作树，**读代码时注意按文件归属区分**（0058 写集：`cross_dispatch_prior.py`、`dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`）。\n")

L.append("\n## 8. R31 未关项（调查起点）\n")
L.append("1. 机器事实绕过快照：PRD baseline 一次 `read_bytes` + 一次 `read_text`，计划读两次；第二次 PRD 缺 REQ-01 仍 `ok=True` 并把 REQ-01 列入 `omissions`；`_latest_drawings` 接受与账本 `json_hash` 不符的投影。\n")
L.append("2. 历史上游整件原文未绑定受信 exec：改等价转义 + 更新前报自报 SHA，exec SHA 不变即可让本应重审的 T01 继承。\n")
L.append("3. 缺 `.raw` 掩盖可判定的 exec 身份冲突：绑定 rev2 exec 的 rev1 前报，移除 `.raw` 后 `ok=True`、`missing_snapshot=True`，T02 仍被派题；`PermissionError` 被降级为缺件。\n")
L.append("4. 同版前驱冲突绑定被节点缓存跳过：`prior_report` 与 `prior_chain[1]` 的 `trusted_exec_sha256` 不同仍复用节点。\n")
L.append("5. P2：不完整冻结计划（缺 `pair_shard`）仍派题；有继承集合时整轮通过。\n")

L.append("\n## 9. 给调查 worker 的开放问题\n")
L.append("1. 在「历史收据没有绑定上游整件字节」的前提下，AC-234/c2–c3 的继承是否**可证**？如果不重新设计 `exec` 绑定（把上游 `kind/id/rev/path/raw_sha256` 清单纳入宿主受信 exec），是否只能取消继承（S0）？\n")
L.append("2. S0（一律重审）是否违反 REQ-208？原文是「delta 只有在项与相关输入未变且有可复核前版独立收据时才继承」——「只有…才」是否允许「从不继承」？若允许，代价（PRD 类最多约 32 倍答题量、单轮多 5–36 分钟）是否可接受？\n")
L.append("3. 现有测试是否在**过度规定**不可实现的组合（例如要求目标版展示同一次命中、要求历史包抗篡改而历史包本身不含该绑定）？哪些断言应改判？\n")
L.append("4. 校验逻辑分散在 `document_receipt_inputs` / `run_document_review` / `verify_document_receipt` / 历史重放 / `_hops_preserve_item` 五处，是否应立**单一信任边界**（一次读、一次验、一份索引、全派生）？若是，给出最小结构与行数。\n")
L.append("5. 若继续 S4，下一轮要关的 5 项能否一次收口？如果不能，是否应拆「判据」与「入口管线」两个任务？\n")
L.append("6. `review_store.py` 的注册校验是否可安全地改成「接收已读字节」接口而不复制四类规则（R30 已做一版，净减 91 行，需复核等价性）。\n")

L.append("\n## 10. 关键文件清单\n")
L.append("- 判据实现：`src/codist/review_checks.py`（快照/索引/跳校验/分流）、`src/codist/doc_review.py`（执行器/入口门/分片）、`src/codist/review_store.py`（注册校验）。\n")
L.append("- 数据形状：`src/codist/review_report.py`、`review_schema.py`、`review_lenses.py`、`slice_digest.py`。\n")
L.append("- 图纸与需求：`drawings/DRW-0056.md`（T02）、`prd/PRD-0001.md`（REQ-208 / AC-234）、`reqdiscuss/codist/2026-12-01-m10b-doc-review.md`。\n")
L.append("- 决策：`dispatch/M10/approval-s4.md`、`dispatch/M10/investigation-0056-*.md`（4 份）、`dispatch/M10/operator-authorizations.md`。\n")
L.append("- 证据：`dispatch/DRW-0056/T02/astra-r*.md`（23 份）、`report-r*.md`、`blocked-r*.md`。\n")

L.append("\n## 11. 一句话结论给调查者\n")
L.append("这不是「再修一个 bug」的问题：T02 要求在**未为跨版本证明设计的历史收据**上，证明「评审确实看过、且证据原文与相关输入未变」。三次判据都把复杂度推到了无法收敛的边缘；请优先判断是**补信任绑定（上游字节纳入 exec）**、**取消继承（S0）**、还是**改验收判据**，再谈实现。\n")

open(OUT, "w", encoding="utf-8", newline="\n").write("".join(L))
print("wrote", OUT, len(L), "blocks")
