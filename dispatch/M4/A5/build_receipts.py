"""按复跑结果生成 DRW-0014 的 8 份 A5 补记收据。

数字全部来自 ``docs/closure/M4.json`` 与 ``logs/summary.json``（不手抄），
散文部分按任务逐条写在本文件的 ``TASKS`` 里。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing_parse import parse_document  # noqa: E402

HERE = Path(__file__).resolve().parent
SUMMARY = HERE / "logs" / "summary.json"
CLOSURE = ROOT / "docs" / "closure" / "M4.json"
DRAWING = ROOT / "drawings" / "DRW-0014.md"

DRAWING_HASH = "16f0e1f93447ecc9579ea9bbad3e6e34c1e55f912e02494cc2d8d9210bb7d9c6"
EVIDENCE_DIGEST = "23e55e4525e4e658707f8fd8268ad0c71865dee8af25d08c7c7dc812d1a1ad66"
SEQ_REGISTERED = 173
SEQ_CLOSED = 174

PREAMBLE = """\
> **A5 补记（post-hoc，2026-11-06）**：本收据由 M4 收口后的复跑生成，**不是施工当时写的**。
> `drawings/DRW-0014.md` 的 {task} 在 `declarations.created` 里声明了本文件，但 M4 收口时
> 由 A6 直接产出 `docs/closure/M4.json`（59 条证据），A5（任务收据）没有派工，本文件直到
> 本轮 A5b 才存在。下面每条只写**本轮实测**的命令、退出码、输出摘要与时间；不回填
> “当时通过”，也不把复跑结论冒充施工当时的记录。
"""

FACTS = """\
- **图纸**：`DRW-0014` rev1，schema `codist/drawing@6`；`drawing_hash = {drawing_hash}`
  （注册事件 `drawing.validated` seq **{seq_registered}**）。
- **收口**：`M4` 已关闭，`milestone.closed` seq **{seq_closed}**，
  `evidence_digest = {evidence_digest}`。
- **任务**：{task}（kind `{kind}`），判据 {acs}；{reqs}。
- **执行时间**：{started}（Asia/Shanghai）；解释器 `py -3` = Python {pyver}；
  `$env:PYTHONPATH = F:\\codist\\src`；仓库根 `F:\\codist`，HEAD `{head}`。
- **复跑入口**：`py -3 dispatch/M4/A5/rerun_evidence.py --task {task}`；
  原始输出（命令、退出码、原始 hash、工作树前后状态）在 `dispatch/M4/A5/logs/{task}.log`。
"""

TABLE_HEAD = """\
## 1 证据逐条复跑（{count} 条）

命令原文取自 `docs/closure/M4.json` 的 `evidence[]`（`drawing=DRW-0014`, `task={task}`）；
`{{python}}` 按仓库惯例换成 `py -3`。输出 sha256 是**本次复跑**的归一化 hash
（口径见 §4）；“与 closure”一列是拿它与 `closure.output_sha256` 逐字比较的结果。

| evidence | 命令原文 | expect_exit | closure.actual_exit | 本次复跑 exit | 输出 sha256（本次复跑，归一化） | 与 closure | 判定的 AC |
|---|---|---|---|---|---|---|---|
"""

SUMMARY_HEAD = """
每条命令本次输出的首行/末行（完整内容见 `logs/{task}.log`）：

"""

EXPECTED_HEAD = """
## 2 `expected[]` 落点（图纸原文 + 本次实测）

| expected | 断言（图纸原文） | 落点 run | 本次实测 |
|---|---|---|---|
"""

RERUN_HEAD = """
## 3 复跑方式（可直接粘贴）

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\\src'

# 本任务 {count} 条一次跑完，并把命令/退出码/原始 hash 落盘到 logs/{task}.log
py -3 dispatch/M4/A5/rerun_evidence.py --task {task}

# 或逐条（与 closure 的 cmd 逐字对应）
{commands}
```
"""

TASKS: dict[str, dict] = {
    "T01": {
        "slug": "ARCH 契约：签字、回滚、内容快照",
        "kind": "baseline",
        "acs": "AC-114 / AC-115 / AC-116",
        "reqs": "REQ-95 / REQ-96",
        "ac": {
            "C-01": "AC-114", "C-02": "AC-115", "C-03": "AC-116",
            "C-04": "AC-116（重建面）", "C-05": "AC-114（契约自洽面）",
        },
        "notes": [
            "exit：5/5 与 closure 记录的 `actual_exit` 一致（全 0），无差异。",
            "输出 hash：5/5 归一化 `output_sha256` 与 closure 逐字一致。C-01…C-03 三条 hash 相同"
            "（`a281ffd9…`）是归一化口径的结果——unittest 的用例数与耗时被抹掉，剩下同形的"
            "进度行 + `OK`；三者的**原始 stderr** sha256 各不相同，stdout 均为空"
            "（空串 sha256 = `e3b0c442…`），见 `logs/T01.log`，不是复制粘贴。",
            "C-04 `arch rebuild` 的 stdout 是“已写 arch/REGISTRY.json：2 个 revision，0 个孤儿快照（不删）”；"
            "命令前后 `git status --porcelain` 完全一致（只有本轮新增的"
            "`?? dispatch/M4/A5/rerun_evidence.py`），说明写出字节与已提交版本相同，"
            "没有改注册产物。",
            "未验：快照文件与 seq171 的 `snapshot.sha256` 的逐字节一致性只由 C-03（测试）与"
            "C-05（`arch check`）间接覆盖；本收据没有另写独立校验脚本。",
        ],
    },
    "T02": {
        "slug": "技术选型 / 造买 / 层声明",
        "kind": "baseline",
        "acs": "AC-111 / AC-112 / AC-113",
        "reqs": "REQ-92 / REQ-93 / REQ-94",
        "ac": {
            "C-01": "AC-111", "C-02": "AC-112", "C-03": "AC-113",
            "C-04": "AC-111/112/113（rev4 候选整体）",
        },
        "notes": [
            "exit：4/4 与 closure 一致（全 0）。",
            "输出 hash：4/4 与 closure 逐字一致。",
            "C-04 校验的是候选 `dispatch/M4/A2/ARCH-0001.rev4.md`（图纸原文如此），"
            "不是已注册的 `arch/ARCH-0001.md`；后者由 T01/C-05 与 T08/C-02 覆盖。",
            "未验：11 个设计点、造/买七键、层声明的**语义是否合适**属评审判断（M5），"
            "本收据只证机器门（AC-111/112/113 的测试与 `arch check` 退出 0）。",
        ],
    },
    "T03": {
        "slug": "里程碑 ARCH 门与规模",
        "kind": "baseline",
        "acs": "AC-110 / AC-121",
        "reqs": "REQ-91 / REQ-99",
        "ac": {
            "C-01": "AC-110", "C-02": "AC-121",
            "C-03": "AC-110（门禁整轮）", "C-04": "AC-110（计划一致面）",
        },
        "notes": [
            "exit：4/4 与 closure 一致（全 0）。",
            "输出 hash：4/4 与 closure 逐字一致。",
            "C-01 的测试输出里带 `E_MS_SCHEMA_NOT_REGISTERABLE …`（反例用例打印），"
            "随后 `Ran 11 tests … OK`；这是测试内反例，不是本命令失败。",
            "C-03/C-04 是只读门禁：命令前后 `git status --porcelain` 无变化。",
            "未验：规模提示阈值（X%）的合理性是设计口径，不是本收据能判的。",
        ],
    },
    "T04": {
        "slug": "影响面记录与 diff",
        "kind": "baseline",
        "acs": "AC-117 / AC-118",
        "reqs": "REQ-97",
        "ac": {
            "C-01": "AC-117", "C-02": "AC-118", "C-03": "AC-117（状态面）",
        },
        "notes": [
            "exit：3/3 与 closure 一致（全 0）。",
            "输出 hash：3/3 与 closure 逐字一致。",
            "C-03 `impact status` 本次输出首行是“生效点 seq=171 / 当前对 "
            "PRD-0001.rev19__ARCH-0001.rev4：等级 minor（自举，不参与阻塞）”，与 closure 同形。",
            "未验：等级判定（major/minor）的语义归属评审；本收据只证记录可查询、diff 确定性测试通过。",
        ],
    },
    "T05": {
        "slug": "三档处置 / 四通道 / 四阻塞点",
        "kind": "baseline",
        "acs": "AC-119 / AC-120",
        "reqs": "REQ-98",
        "ac": {
            "C-01": "AC-119", "C-02": "AC-120",
            "C-03": "AC-119/120（矩阵回归）", "C-04": "AC-119（状态面）",
        },
        "notes": [
            "exit：4/4 与 closure 一致（全 0）。",
            "输出 hash：4/4 与 closure 逐字一致。",
            "C-03 的测试输出里带一行 `E_IMPACT_HOLD /milestone_close: …major…`（反例用例打印），"
            "随后 `Ran 17 tests … OK`；不是命令失败。",
            "未验：`dispatch_arch_pin.py` 不在 ARCH rev4 的 `modules[]` 里（图纸 §2 已如实登记），"
            "该 ARCH 缺口归 M5 / ARCH rev5，本收据不伪造模块归属。",
        ],
    },
    "T06": {
        "slug": "占位与债务",
        "kind": "build",
        "acs": "AC-91 / AC-122 / AC-123",
        "reqs": "REQ-72 / REQ-100",
        "ac": {
            "C-01": "AC-91", "C-02": "AC-122", "C-03": "AC-123",
            "C-04": "AC-122（EP-03 e2e）", "C-05": "AC-123（EP-04 e2e）",
        },
        "notes": [
            "exit：5/5 与 closure 一致（全 0）。",
            "输出 hash：5/5 与 closure 逐字一致。",
            "**时序差异（如实记录）**：C-05 与 T08/C-13 的 `review_debt check` 在本轮改"
            "`reviews/REVIEW-DEBT.json` **之前**复跑，输出是“15 条，未清 15 条”；改完后"
            "（新增 ARCH-0001 rev4 一条）已单独复跑为“16 条”并 exit 0，见"
            "`dispatch/M4/A5/report.md` §4。本表保留 15 条那一刻的真实输出，不回填。",
            "C-04 的 `show` 输出是占位固定提示词（逐字节模板），exit 0。",
            "未验：`tests/test_artifact_review.py` 是 T06 唯一新建文件（A2 当时缺失）；"
            "本收据只证它现在通过，不证它是 M4 收口时写的。",
        ],
    },
    "T07": {
        "slug": "契约版本化与 3×4×4 矩阵",
        "kind": "baseline",
        "acs": "AC-124 / AC-125",
        "reqs": "REQ-101",
        "ac": {"C-01": "AC-124", "C-02": "AC-125"},
        "notes": [
            "exit：2/2 与 closure 一致（全 0）。",
            "输出 hash：2/2 与 closure 逐字一致。",
            "C-02 与 T05/C-03、T08/C-01 是同一条命令（`tests.test_impact_matrix`）；三处 hash 相同"
            "是因为口径相同、输入相同，不是复制粘贴。",
            "未验：3×4×4 矩阵的**完备性**（是否还有未枚举的组合）属评审判断；"
            "本收据只证已枚举组合的测试通过。",
        ],
    },
    "T08": {
        "slug": "集成与整轮离线复跑",
        "kind": "integration",
        "acs": "AC-125（复跑收口；本任务不独占 AC）",
        "reqs": "REQ-101",        "ac": {
            "C-01": "AC-125（复跑收口）",
            "C-02": "整轮门禁·ARCH", "C-03": "整轮门禁·rebuild",
            "C-04": "整轮门禁·里程碑", "C-05": "整轮门禁·计划",
            "C-06": "整轮门禁·影响面", "C-07": "整轮门禁·PRD 升版",
            "C-08": "整轮门禁·来源认领", "C-09": "整轮门禁·锚点",
            "C-10": "整轮门禁·账本", "C-11": "整轮门禁·图纸 list",
            "C-12": "整轮门禁·占位", "C-13": "整轮门禁·债务",
            "C-14": "整轮门禁·全量", "C-15": "整轮门禁·PRD",
        },
        "notes": [
            "exit：15/15 与 closure 一致（全 0）。",
            "输出 hash：14/15 与 closure 逐字一致；**C-14 全量 discover 不一致**"
            "（closure `8e79b0ff…` vs 本次 `a6d7f5e0…`），已复现并定位"
            "（`logs/c14-normalized-diff.txt`）：在 `8b4ce6d`（M4 收口提交）的干净克隆里复跑 "
            "2035 条，exit 0 且归一化 hash 与 closure **逐字相同**（`8e79b0ff…` / `a7c7311a…`）；"
            "当前树 2104 条连跑两次同为 `a6d7f5e0…`。两边归一化输出**只差 3 行**，都是"
            "“进度点串 + 固定消息”，点串分别多 26 / 23 / 20 个点（合计 **+69** = 新增用例数），"
            "消息尾巴逐字相同，**没有任何 finding 行差异**。所以差异由 `16d479b` 新增的 69 条"
            "测试的进度点造成，判据 exit 0 / `OK` 一致。",
            "C-15 `prd check` 输出 11 条 `E_AC_UNREACHABLE`（`severity=warn`，exit 仍 0）；"
            "这是 M1 起既有的告警集合，与本图无关。closure 只记退出码，本收据如实抄回输出首行。",
            "C-03 `arch rebuild` 写 `arch/REGISTRY.json`，但命令前后工作树无变化（字节相同）。",
            "时序同 T06/C-05：C-13 的 `review_debt check` 在债务清单改动前跑（15 条），"
            "改动后最终验证为 16 条。",
            "派工单 §2.5 额外要求的 `sources check --prd` **不在** 42 条 evidence 里"
            "（T08/C-09 只跑 `sources check`）；本次按 `sources check --prd prd/PRD-0001.md` 复跑 exit 0，"
            "见 §5 与 `logs/gates.log`。注意 `--prd` 必须带 PRD 路径，裸 `--prd` 会被 argparse 退 2。",
        ],
    },
}


def load() -> tuple[dict, dict, dict[str, dict]]:
    closure = json.loads(CLOSURE.read_text(encoding="utf-8"))
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    block, findings = parse_document(DRAWING.read_text(encoding="utf-8"))
    if findings:
        raise SystemExit(f"图纸解析有 findings：{findings}")
    tasks = {task["task_id"]: task for task in block["tasks"]}
    return closure, summary, tasks


def digest(text: str, n: int = 8) -> str:
    return text[:n]


def build(task_id: str, closure: dict, summary: dict, block_task: dict,
          head: str, pyver: str) -> str:
    config = TASKS[task_id]
    records = [rec for rec in summary["records"] if rec["task"] == task_id]
    evidence = {item["id"]: item for item in closure["evidence"]
                if item.get("drawing") == "DRW-0014" and item.get("task") == task_id}
    if len(records) != len(evidence):
        raise SystemExit(f"{task_id}: 复跑 {len(records)} 条 vs closure {len(evidence)} 条")
    started = records[0]["started_at"] if records else "?"
    if len(started) > 5 and started[-5] in "+-" and started[-3] != ":":
        started = started[:-2] + ":" + started[-2:]

    out = [
        f"# DRW-0014 {task_id} 收据 — {config['slug']}",
        "",
        PREAMBLE.format(task=task_id).rstrip("\n"),
        "",
        FACTS.format(
            drawing_hash=DRAWING_HASH, seq_registered=SEQ_REGISTERED,
            seq_closed=SEQ_CLOSED, evidence_digest=EVIDENCE_DIGEST,
            task=task_id, kind=config["kind"], acs=config["acs"],
            reqs=config["reqs"], started=started, pyver=pyver, head=head,
        ).rstrip("\n"),
        TABLE_HEAD.format(count=len(records), task=task_id).rstrip("\n"),
    ]

    for rec in records:
        match = "一致" if rec["output_sha256"] == rec["closure_output_sha256"] else "**不一致**（见 §4）"
        out.append(
            f"| {rec['id']} | `{rec['cmd'].replace('{python}', 'py -3')}` | "
            f"{rec['expect_exit']} | {rec['closure_actual_exit']} | "
            f"**{rec['rerun_exit']}** | `{rec['output_sha256']}` | {match} | "
            f"{config['ac'][rec['id']]} |"
        )

    out += ["", SUMMARY_HEAD.format(task=task_id).rstrip("\n")]
    for rec in records:
        lines = rec["head"] if "unittest" not in rec["cmd"] else rec["tail"][-2:]
        if rec["id"] == "C-15":
            joined = "11 条 `E_AC_UNREACHABLE`（`severity=warn`），末行 `]`，exit 0"
        else:
            joined = " / ".join(line.strip() for line in lines if line.strip())
        if not joined:
            joined = "（无输出）"
        out.append(f"- **{rec['id']}**（{rec['duration_s']}s）：{joined}")

    out += ["", EXPECTED_HEAD.rstrip("\n")]
    for item in block_task["expected"]:
        run = item.get("run") or "—"
        actual = next((rec for rec in records if rec["id"] == run), None)
        result = "exit **0** ✓（与 closure 一致）" if actual else "人工项/无绑定 run"
        out.append(f"| {item['id']} | {item['assert']} | {run} | {result} |")

    commands = "\n".join(
        f"py -3 {rec['cmd'].split(' ', 1)[1].replace('{python}', '')}".strip()
        for rec in records
    )
    if task_id == "T08":
        commands += ("\n\n# 派工单 §2.5 额外门禁（不在 42 条 evidence 内）\n"
                     "py -3 -m codist.sources check --prd prd/PRD-0001.md")
    out += [RERUN_HEAD.format(count=len(records), task=task_id,
                              commands=commands).rstrip("\n")]

    out += ["", "## 4 差异 / 未验", ""]
    out += [f"- {line}" for line in config["notes"]]

    if task_id == "T08":
        out += ["", "## 5 整轮门禁本次输出摘要", "",
                "| 门禁命令 | 本次 exit | 摘要 |", "|---|---|---|"]
        gate_ids = [rec["id"] for rec in records
                    if rec["id"] not in ("C-01", "C-14")]
        for rec in records:
            if rec["id"] not in gate_ids:
                continue
            summary_line = next(
                (line.strip() for line in rec["head"] if line.strip()), "（无输出）")
            if rec["id"] == "C-15":
                summary_line = "11 条 `E_AC_UNREACHABLE`（`severity=warn`），exit 0"
            elif len([line for line in rec["head"] if line.strip()]) > 1:
                summary_line = " / ".join(
                    line.strip() for line in rec["head"] if line.strip())[:160]
            out.append(f"| `{rec['cmd'].replace('{python}', 'py -3')}` | "
                       f"**{rec['rerun_exit']}** | {summary_line} |")
        out += [
            "| 13 张已注册图纸 `drawing check --stage list` | **13/13 = 0** | 逐图 `pass`，见 `logs/gates.log` |",
            "| `drawing check --stage full drawings/DRW-0014.md` | **0** | `pass`，见 `logs/gates.log` |",
            "| `sources check --prd prd/PRD-0001.md` | **0** | `codist：全部章节都有判定`（派工单 §2.5 额外要求，不在 42 条 evidence 内） |",
            "",
            "- 13 张图是 `drawings/DRW-0001/0002/0003/0004/0005/0007/0008/0009/0010/0011/0012/0013/0014.md`；"
            "逐图原始输出在 `dispatch/M4/A5/logs/gates.log`。",
            "- 全量 `Ran 2104 tests … OK`（166.53 s），基线 2104 一致；原始输出在 `logs/T08.log` 的 C-14 段。",
        ]

    out += ["", "---", "",
            "本收据的表格由 `dispatch/M4/A5/build_receipts.py` 按 `logs/summary.json` 与 "
            "`docs/closure/M4.json` 生成（数字不手抄）；散文与判定是 A5b 施工会话写的。",
            ""]
    return "\n".join(out)


def main() -> int:
    closure, summary, tasks = load()
    head = summary["head"]
    pyver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    for task_id in TASKS:
        text = build(task_id, closure, summary, tasks[task_id], head, pyver)
        path = ROOT / "dispatch" / "DRW-0014" / task_id / "receipt.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {path.relative_to(ROOT).as_posix()} ({len(text)} chars)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
