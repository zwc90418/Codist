"""Append the `## rev2 干跑` section to both dry-run.md files from captured results."""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path.cwd()
DATA = json.loads(
    (ROOT / "dispatch/DRW-0020-REV2/run/dryrun-results.json").read_text(encoding="utf-8")
)
TEMP_ROOT = DATA["temp_root"]
AT = DATA["at"]
LEDGER_BEFORE = DATA["ledger"]["before"]["real_ledger"]
LEDGER_AFTER = DATA["ledger"]["after"]["real_ledger"]

META = {
    "DRW-0020": {
        "hash": "b0fbcd5f0cdf004b33d9ade6aa5a711ea6144b8add95e288040b87271a3daf82",
        "prefix": "b0fbcd5f",
        "steps": 22,
        "extra": """rev1 的 12 条缺口与处置仍成立（本段复核未推翻）：三个模块仍不存在、五组夹具与
`docs/WORKER.md` 仍不存在、`DispatchSpec` / 事件闭集 / 码表债等事实未变；本轮新增只有一条，
因为共享契约测试文件的**事实变了**（rev1 记“不存在”，本轮记“存在但缺类”）：

13. 缺口 13：`tests/test_worker_contract.py` 已经存在（17786 字节，2026-11-16 20:50），但里面只有
    `ReviewEntry` / `CodeTypeBoundary` 两个类；本图需要的九个类 `Types / PromptDocs / Stage / Budget /
    Events / Receipt / Authority / SelfReview / Docs` 一个都没有。22 条步骤里 17 条指向该文件的类，
    实测全部退 1，失败原文是 `AttributeError: module 'tests.test_worker_contract' has no attribute
    '<Class>'`（T06/8 是 8 个 `AttributeError`），**不是**各步 `expect` 写的 `AssertionError`。
    （处置：顺延到 T01 —— DRW-0020 首建 M7 九类区段；只在该既有文件追加，不整文件重写，T02–T06
    共用同一区段。证据：命令表 #2/#3/#5/#7/#8/#10/#12/#13、#14–#22 的 `AttributeError` 原文；
    `ast` 读出的类名只有 `ReviewEntry` / `CodeTypeBoundary`。）
""",
        "disposition": "| 13 | 顺延到 T01：在既有契约测试文件追加 M7 九类区段，不整文件重写 | 17 条命令的 `AttributeError` 原文；`tests/test_worker_contract.py` = True（17786 字节）；`ast` 类名 `ReviewEntry`/`CodeTypeBoundary` |",
    },
    "DRW-0021": {
        "hash": "d253d48a141104210125149e847d5387ed54c9ce445becc4968cbe40b2417a4a",
        "prefix": "d253d48a",
        "steps": 23,
        "extra": """rev1 的 12 条缺口与处置仍成立（本段复核未推翻）：五个新模块仍不存在、`dispatch#main`
仍不存在、`drawing.activated` 仍未进闭集、`tests/fixtures/m7/events-bad/` 仍未建、`doctor --skills`
仍无模块清单、两个既有夹具仍绿；本轮新增只有一条，因为共享契约测试文件的**事实变了**
（rev1 记“不存在”，本轮记“存在但缺类”）：

13. 缺口 13：`tests/test_worker_contract.py` 已经存在（17786 字节，2026-11-16 20:50），但里面只有
    `ReviewEntry` / `CodeTypeBoundary` 两个类；本图需要的 `Channels / Lifecycle / Submit / Activation /
    DryRun / Teaching / Regression` 七个类一个都没有。23 条步骤里 19 条指向该文件的类，实测退 1，
    失败原文是 `AttributeError: module 'tests.test_worker_contract' has no attribute '<Class>'`，
    **不是**各步 `expect` 写的 `AssertionError`。（处置：顺延到 T01 —— 本图只在 DRW-0020 首建的
    文件里追加七个类区段，不整文件重写；与 §3 的测试文件归属一致。证据：命令表 #1–#12、#14–#19、
    #23 的 `AttributeError` 原文；`ast` 读出的类名只有 `ReviewEntry` / `CodeTypeBoundary`。）
""",
        "disposition": "| 13 | 顺延到 T01：在 DRW-0020 首建的契约测试文件追加七个类区段，不整文件重写 | 19 条命令的 `AttributeError` 原文；`tests/test_worker_contract.py` = True（17786 字节）；`ast` 类名 `ReviewEntry`/`CodeTypeBoundary` |",
    },
}


def where(row: dict, name: str) -> str:
    task, n = row["task"], row["n"]
    if row["exit"] == 0:
        if (name, task, n) in {("DRW-0021", "T05", 3), ("DRW-0021", "T06", 7)}:
            return "退 0：`M6 判据：L0 1 REQ / 1 AC；L1 1 任务证据 / 1 AC 证据`，`缺口 0`，夹具已绿"
        if (name, task, n) == ("DRW-0021", "T06", 8):
            return "退 0：只输出 5 片 skill 行数 + 路由 + `32 条 {python} -m codist.* 引用全部被工具支持`，**没有模块清单段**（判据 token 无落点）"
        if (name, task, n) == ("DRW-0021", "T06", 9):
            return "退 0：`封套 11 字段 / 39 类 / 2 事件`，既有账本 schema 仍通过"
        return "退 0（绿）"
    text = row["output"]
    line = ""
    for candidate in text.splitlines():
        if "ModuleNotFoundError" in candidate or "AttributeError" in candidate:
            line = candidate.strip()
            break
    if row.get("intent") == "red":
        shape = "ModuleNotFoundError" if "ModuleNotFoundError" in text else "AttributeError"
        return f"red 步：exit 1；失败形态是 `{shape}`，不是 `AssertionError`；{line}"
    return f"green 步：exit 1；{line}"


def table(name: str) -> str:
    rows = DATA["rows"][name]
    lines = ["| # | 任务/步 | 命令 | exit | 这一步现在能跑到哪 |", "|---|---|---|---|---|"]
    for index, row in enumerate(rows, 1):
        cmd = str(row["cmd"]).replace("|", "\\|")
        detail = where(row, name).replace("|", "\\|")
        lines.append(
            f"| {index} | {row['task']}/{row['n']}（{row['intent']}，expect {row['expect']}） | "
            f"`{cmd}` | {row['exit']} | {detail} |"
        )
    return "\n".join(lines)


def section(name: str) -> str:
    meta = META[name]
    return f"""
## rev2 干跑

- 图纸：`drawings/{name}.md` **rev2**，机器块 `drawing_hash` 前 8 位 `{meta['prefix']}`
  （全值 `{meta['hash']}`）。
- 本段 `at`：`{AT}`（`Asia/Shanghai`）。执行顺序可核：rev2 评审记录
  `reviews/{name}.rev2.review.json` 先落盘；本段在它之后、**督导注册之前**执行。干跑开始时账本
  最新仍是 `seq=248`（`milestones.confirmed`），没有 `{name}` rev2 的 `drawing.validated`。
- 隔离副本：`{TEMP_ROOT}`（`%TEMP%` 下；复制 `src / tests / prd / arch / ledger / drawings /
  reviews / docs / skills / reqdiscuss` 与两图 dispatch 目录；排除 `.git`、`run`、`__pycache__`、
  日志）。三轴：`artifact_kind=drawing` / `stage=已出图未开工` / `runner=只读`。
- 不写真账本：真实 `ledger/current.jsonl` 的 sha256 在干跑前后同为 `{LEDGER_BEFORE}`；
  副本内的账本另行计算，不回流。
- 解释器：`{{python}}` = `py`（Python 3.12.9）；全部 `py -B`，`PYTHONPATH=src`。

### 步骤命令与真实退出码（{meta['steps']} 步，逐任务）

{table(name)}

### 结论口径

- 五条 red 探针（0020 五条 / 0021 五条）都退 1，但失败形态是 `ModuleNotFoundError`，不是
  `expect` 写的 `AssertionError`：红得“对”，却不是施工轮要的断言红；实现与探针都还没落地。
- 指向 `tests/test_worker_contract.<Class>` 的 green 步全部退 1，失败形态是 `AttributeError`
  （文件存在、类不存在），同样不是 `AssertionError`。
- 0021 的 `T05/3`、`T06/7`（M6 收口夹具）、`T06/8`（`doctor --skills`）、`T06/9`（既有账本 schema）
  今天退 0；`T06/8` 的判据 token 仍无落点，按“退出码对上、输出无模块清单”记为不可判，见缺口 7（rev1）。
- 本段**不**执行 `codist.drawing check`（会写 `drawing.validated`），也不提交、不进提交门、
  不跑 codex；`review=not_applicable`。

### rev2 缺口

{meta['extra']}

### rev2 缺口处置表

| # | 处置 | 证据/去向 |
|---|---|---|
{meta['disposition']}
"""


def main() -> int:
    for name in ("DRW-0020", "DRW-0021"):
        path = ROOT / "dispatch" / name / "dry-run.md"
        text = path.read_text(encoding="utf-8")
        assert "## rev2 干跑" not in text, f"{path} already has a rev2 section"
        newline = "\r\n" if "\r\n" in text else "\n"
        addition = section(name).replace("\n", newline)
        if not text.endswith(newline):
            text += newline
        path.write_bytes((text + newline + addition.lstrip(newline)).encode("utf-8"))
        print("appended", path, path.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
