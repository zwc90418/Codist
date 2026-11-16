"""Apply the self-review findings to the rev2 dry-run sections."""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path.cwd()


def replace(path: str, old: str, new: str) -> None:
    file = ROOT / path
    text = file.read_text(encoding="utf-8")
    assert old in text, f"not found in {path}: {old[:60]!r}"
    file.write_text(text.replace(old, new, 1), encoding="utf-8", newline="")


LEDGER_OLD = """  最新仍是 `seq=248`（`milestones.confirmed`），没有 `{name}` rev2 的 `drawing.validated`。"""
LEDGER_NEW = """  末条是 `seq=249`（`operator.override`，2026-11-16T17:01:27Z）；最后一次 `milestones.confirmed`
  是 `seq=248`；没有 `{name}` rev2 的 `drawing.validated`。"""

GAP_INTRO_0020 = """rev1 的 12 条缺口与处置仍成立（本段复核未推翻）：三个模块仍不存在、五组夹具与
`docs/WORKER.md` 仍不存在、`DispatchSpec` / 事件闭集 / 码表债等事实未变；本轮新增只有一条，
因为共享契约测试文件的**事实变了**（rev1 记“不存在”，本轮记“存在但缺类”）："""
GAP_INTRO_NEW_0020 = """rev1 的 1–12 条缺口与处置**保留**；其中缺口 2 的「`tests/test_worker_contract.py`
不存在」已被下面的缺口 13 更新（文件已存在但缺类），其余事实与处置仍成立：三个模块仍不存在、
五组夹具与 `docs/WORKER.md` 仍不存在、`DispatchSpec` / 事件闭集 / 码表债等事实未变；本轮新增只有
一条，因为共享契约测试文件的**事实变了**（rev1 记“不存在”，本轮记“存在但缺类”）："""

GAP_INTRO_0021 = """rev1 的 12 条缺口与处置仍成立（本段复核未推翻）：五个新模块仍不存在、`dispatch#main`
仍不存在、`drawing.activated` 仍未进闭集、`tests/fixtures/m7/events-bad/` 仍未建、`doctor --skills`
仍无模块清单、两个既有夹具仍绿；本轮新增只有一条，因为共享契约测试文件的**事实变了**
（rev1 记“不存在”，本轮记“存在但缺类”）："""
GAP_INTRO_NEW_0021 = """rev1 的 1–12 条缺口与处置**保留**；其中缺口 2 的「`tests/test_worker_contract.py`
不存在」已被下面的缺口 13 更新（文件已存在但缺类），其余事实与处置仍成立：五个新模块仍不存在、
`dispatch#main` 仍不存在、`drawing.activated` 仍未进闭集、`tests/fixtures/m7/events-bad/` 仍未建、
`doctor --skills` 仍无模块清单、两个既有夹具仍绿；本轮新增只有一条，因为共享契约测试文件的
**事实变了**（rev1 记“不存在”，本轮记“存在但缺类”）："""

CONC_0020_OLD = """- 五条 red 探针（0020 五条 / 0021 五条）都退 1，但失败形态是 `ModuleNotFoundError`，不是
  `expect` 写的 `AssertionError`：红得“对”，却不是施工轮要的断言红；实现与探针都还没落地。
- 指向 `tests/test_worker_contract.<Class>` 的 green 步全部退 1，失败形态是 `AttributeError`
  （文件存在、类不存在），同样不是 `AssertionError`。
- 0021 的 `T05/3`、`T06/7`（M6 收口夹具）、`T06/8`（`doctor --skills`）、`T06/9`（既有账本 schema）
  今天退 0；`T06/8` 的判据 token 仍无落点，按“退出码对上、输出无模块清单”记为不可判，见缺口 7（rev1）。
- 本段**不**执行 `codist.drawing check`（会写 `drawing.validated`），也不提交、不进提交门、
  不跑 codex；`review=not_applicable`。"""
CONC_0020_NEW = """- 五条 red 探针都退 1，但失败形态是 `ModuleNotFoundError`，不是 `expect` 写的
  `AssertionError`：红得“对”，却不是施工轮要的断言红；实现与探针都还没落地。
- 指向 `tests/test_worker_contract.<Class>` 的 17 条 green 步全部退 1，失败形态是 `AttributeError`
  （文件存在、类不存在），同样不是 `AssertionError`。
- 本段**不**执行 `codist.drawing check`（会写 `drawing.validated`），也不提交、不进提交门、
  不跑 codex；`review=not_applicable`。"""

CONC_0021_OLD = """- 五条 red 探针（0020 五条 / 0021 五条）都退 1，但失败形态是 `ModuleNotFoundError`，不是
  `expect` 写的 `AssertionError`：红得“对”，却不是施工轮要的断言红；实现与探针都还没落地。
- 指向 `tests/test_worker_contract.<Class>` 的 green 步全部退 1，失败形态是 `AttributeError`
  （文件存在、类不存在），同样不是 `AssertionError`。
- 0021 的 `T05/3`、`T06/7`（M6 收口夹具）、`T06/8`（`doctor --skills`）、`T06/9`（既有账本 schema）
  今天退 0；`T06/8` 的判据 token 仍无落点，按“退出码对上、输出无模块清单”记为不可判，见缺口 7（rev1）。
- 本段**不**执行 `codist.drawing check`（会写 `drawing.validated`），也不提交、不进提交门、
  不跑 codex；`review=not_applicable`。"""
CONC_0021_NEW = """- 六条 red 探针都退 1，但失败形态是 `AttributeError`（`tests/test_worker_contract.py` 存在、
  类不存在），不是 `expect` 写的 `AssertionError`；实现与探针都还没落地。
- 指向 `tests/test_worker_contract.<Class>` 的 19 条步骤（6 条 red + 13 条 green）全部退 1，
  失败形态同上，不是 `AssertionError`。
- `T05/3`、`T06/7`（M6 收口夹具）、`T06/8`（`doctor --skills`）、`T06/9`（既有账本 schema）
  今天退 0；`T06/8` 的判据 token 仍无落点，按“退出码对上、输出无模块清单”记为不可判，见缺口 7（rev1）。
- 本段**不**执行 `codist.drawing check`（会写 `drawing.validated`），也不提交、不进提交门、
  不跑 codex；`review=not_applicable`。"""

for name in ("DRW-0020", "DRW-0021"):
    replace(
        f"dispatch/{name}/dry-run.md",
        LEDGER_OLD.format(name=name),
        LEDGER_NEW.format(name=name),
    )

replace("dispatch/DRW-0020/dry-run.md", GAP_INTRO_0020, GAP_INTRO_NEW_0020)
replace("dispatch/DRW-0021/dry-run.md", GAP_INTRO_0021, GAP_INTRO_NEW_0021)
replace("dispatch/DRW-0020/dry-run.md", CONC_0020_OLD, CONC_0020_NEW)
replace("dispatch/DRW-0021/dry-run.md", CONC_0021_OLD, CONC_0021_NEW)
print("fixed")
