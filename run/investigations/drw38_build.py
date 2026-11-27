"""生成 DRW-0038（M9 修复：通道自检提示词与回执契约一致）候选稿与干跑记录。

用法：py -X utf8 run/investigations/drw38_build.py <at ISO-8601 带时区>
输出：run/investigations/staging/DRAW-0038/DRW-0038.draft.md 与 dry-run.md
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import drawing_schema  # noqa: E402

AT = sys.argv[1] if len(sys.argv) > 1 else "2026-11-28T02:40:00+08:00"
CAP = "operator@2026-11-27:unattended-M9#DRW-0038-probe-contract"
PRD = {"id": "PRD-0001", "rev": 43, "hash": "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"}
ARCH = {"arch_id": "ARCH-0001", "revision": 47, "hash": "68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34"}
TPL = json.loads(Path("run/investigations/drw36_block.json").read_text(encoding="utf-8"))
TEST_MOD = "{python} -m unittest tests.test_channel_adapter"
NEW = "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_probe_prompt_matches_receipt_contract"

STEPS = [
    {
        "n": 1, "intent": "red",
        "do": "在既有 `tests/test_channel_adapter.py` 追加一个自检契约用例 `test_probe_prompt_matches_receipt_contract`："
              "① 断言下发给模型的自检提示词只要求一份 JSON 回执，不得再要「只回 OK」这类裸文本；"
              "② 用假 runner 模拟两种输出文件——干净回执判通过、裸文本后跟回执（`OK` 换行再一段 JSON）判失败；"
              "此时 `_PROBE_PROMPT` 仍是旧的，用例必须失败（断言失败，不是导入错误）。",
        "expect": "新用例 `test_probe_prompt_matches_receipt_contract` 已加入 tests/test_channel_adapter.py 并驱动真实 ChannelAdapter"
                  "（入口 `entrypoint:EP-01`、调用边 `W-01`），因自检提示词仍要求裸文本 OK 而失败（AssertionError，不是导入错误）。",
        "run": {"id": "C-01", "cmd": TEST_MOD, "expect_exit": 1},
    },
    {
        "n": 2, "intent": "green",
        "do": "把 `src/codist/channel_adapter.py` 的自检提示词改成只要求一份 JSON 回执（与派发时追加的回执契约一致），"
              "回执解析与终态判定一行不放宽：输出文件里除回执外还有别的文字时仍判 `receipt_unverifiable`。",
        "expect": "C-01 退出 0，AC-196 的契约前提成立：自检提示词与回执契约一致，探针不再被自身提示词拖死。",
        "run": {"id": "C-02", "cmd": TEST_MOD, "expect_exit": 0},
    },
    {
        "n": 3, "intent": "green",
        "do": "原样执行该验收命令（AC-196/c1：两种极性的 argv 与终端态判定）。",
        "expect": "AC-196/c1 退出 0：只读与写两种极性的 argv 各自含正确 flag，提示词经单个 --print= 传入。",
        "run": {"id": "C-03", "cmd": "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_recorded_native_channel_argv_workspace_root_and_terminal_state", "expect_exit": 0},
    },
    {
        "n": 4, "intent": "green",
        "do": "原样执行该验收命令（AC-196/c2：退出 0 但权限被拒判失败，两种 result 形状都认）。",
        "expect": "AC-196/c2 退出 0：假绿与权限拒绝仍判失败终态，未被本次改动放宽。",
        "run": {"id": "C-04", "cmd": "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_agy_false_green_denial_stream_json_and_prompt_guard", "expect_exit": 0},
    },
    {
        "n": 5, "intent": "green",
        "do": "原样执行该验收命令（AC-196/c3：命令行超限启动前拒绝）。",
        "expect": "AC-196/c3 退出 0：超过 65534 字节仍启动前拒绝并给修复提示，不截断提示词硬跑。",
        "run": {"id": "C-05", "cmd": "{python} -m unittest tests.test_channel_adapter.ChannelAdapter.test_unsafe_placeholder_and_budget_free_backoff", "expect_exit": 0},
    },
    {
        "n": 6, "intent": "green",
        "do": "原样执行相邻模块的既有用例，确认探针记录与评审通道选组没被放宽。",
        "expect": "相邻模块全绿：`tests.test_channel_probe` 与 `tests.test_review_channel` 的既有断言零改动通过。",
        "run": {"id": "C-06", "cmd": "{python} -m unittest tests.test_channel_probe tests.test_review_channel", "expect_exit": 0},
    },
]

TASK = {
    "task_id": "T01",
    "title": "通道自检提示词与回执契约一致：探针只许要一份 JSON 回执",
    "kind": "fix-only",
    "depends_on": [],
    "order_reason": "评审通道现在整条不可用：2026-11-28 01:17–01:27（+08）连续 15 次 codex 自检全部 failed，"
                    "实测输出文件是「裸文本 OK 换行再一段回执」，严格 JSON 解析必然失败判 `receipt_unverifiable`。"
                    "根因是自检提示词要「只回 OK」，而同一次调用又会追加「以一段 JSON 回执收尾」，两个要求互斥。"
                    "只改这一句提示词让两者一致，解析与判定一行不放宽；因此单任务、单文件、净新增 ≤ 1 行。",
    "prerequisite": ["prd_registered(PRD-0001,43)", "milestone_confirmed(M9)"],
    "expected": [
        {"id": "X-01", "kind": "machine", "run": "C-02",
         "assert": "自检提示词只要求一份 JSON 回执，探针不再被自身提示词判死；回执解析与终态判定强度不变。"},
        {"id": "X-02", "kind": "machine", "run": "C-03",
         "assert": "AC-196/c1：两种极性的 argv 与终端态判定原样通过。"},
        {"id": "X-03", "kind": "machine", "run": "C-04",
         "assert": "AC-196/c2：退出 0 但权限被拒仍判失败，两种 result 形状都认，未放宽。"},
        {"id": "X-04", "kind": "machine", "run": "C-05",
         "assert": "AC-196/c3：命令行超限仍启动前拒绝，不截断提示词硬跑。"},
        {"id": "X-05", "kind": "machine", "run": "C-06",
         "assert": "相邻模块零改动通过：探针记录与评审通道选组未被放宽。"},
    ],
    "must_not": [
        "不得放宽回执判定：输出文件里除回执外还有别的文字仍须判 `receipt_unverifiable`，不得改成容错截取",
        "不得改 src/codist/channel_probe.py、src/codist/review_channel.py、.codist/agents.json",
        "不得改既有用例断言（只许新增用例）",
        "不得绕过 30000 字符与 65534 字节的上限，也不得在超限时截断提示词硬跑",
        "不得改 prd/arch/drawings/ledger/reviews/run 下任何文件，不得做 Git 写操作",
    ],
    "deliverables": [
        {"id": "D-01", "kind": "artifact", "name": "src/codist/channel_adapter.py",
         "shape": "自检提示词改为只要求一份 JSON 回执；回执解析与终态判定保持原样",
         "infrastructure": {"owner": "channel_adapter",
                            "reason": "既有 io 模块（ARCH rev47 component=agent-channels、layer=io、status=existing）；只改一句提示词，不新建模块"},
         "req_refs": ["REQ-170"]},
        {"id": "D-02", "kind": "artifact", "name": "tests/test_channel_adapter.py",
         "shape": "追加自检契约用例：提示词不得要裸文本 OK，干净回执通过、裸文本加回执判失败",
         "infrastructure": {"owner": "T01",
                            "reason": "既有通道用例文件；只追加用例，不改既有断言"},
         "req_refs": ["REQ-170"]},
        {"id": "D-03", "kind": "artifact", "name": "tests/",
         "shape": "只读复用既有离线用例集：相邻模块原样执行，不改内容",
         "infrastructure": {"owner": "T01", "reason": "回归证据复用既有测试目录（不改内容），本图只执行"},
         "req_refs": ["REQ-170"]},
    ],
    "done_when": {
        "evidence": [s["run"]["id"] for s in STEPS],
        "fail": [
            "自检提示词仍要求裸文本 OK，或改用容错解析把「裸文本 + 回执」当合法",
            "回执缺失或夹带额外文字时不再判失败（判定被放宽）",
            "改了本图之外的模块或既有用例断言",
            "命令行超限被截断硬跑，或绕过 30000/65534 两个上限",
        ],
    },
    "traces": {"prd": PRD, "req_refs": ["REQ-170"], "ac_refs": ["AC-196"]},
    "touches": [],
    "declarations": {
        "authority_of": ["channel_adapter#ChannelAdapter"],
        "owners": [],
        "writes": [],
        "created": [],
        "modified": [
            {"path": "src/codist/channel_adapter.py",
             "reason": "T01 让自检提示词只要求一份 JSON 回执，与派发时追加的回执契约一致"},
            {"path": "tests/test_channel_adapter.py",
             "reason": "T01 追加自检契约用例（提示词不得要裸文本、两种回执形态的判定）"},
        ],
    },
    "steps": STEPS,
}

BLOCK = {
    "schema": "codist/drawing@7",
    "drawing_id": "DRW-0038",
    "revision": 1,
    "milestone": "M9",
    "title": "M9 修复：通道自检提示词与回执契约一致（REQ-170 / AC-196）",
    "prd": PRD,
    "architecture": {
        "arch": ARCH,
        "layers": TPL["architecture"]["layers"],
        "modules": [{
            "id": "channel_adapter",
            "layer": "io",
            "path_prefix": "src/codist/channel_adapter.py",
            "responsibility": "通道执行适配器（io）：按组执行 agy/codex/dsh/custom-cli 一次调用，解析终端回执与退出态，"
                              "给督导与 worker 提供统一的自检（探针）与执行结果",
            "change_reason": "REQ-170 / AC-196：自检提示词与同一调用追加的回执契约互斥，模型把裸文本与回执一起写进输出文件，"
                             "严格解析必然判 receipt_unverifiable，自检 15/15 失败使评审通道整条不可用；本图只让提示词与回执契约一致，判定强度不变",
        }],
        "forbidden_edges": TPL["architecture"]["forbidden_edges"],
        "ceilings": TPL["architecture"]["ceilings"],
        "entrypoints": [{
            "id": "EP-01", "kind": "test", "created_by": "T01", "invoke": TEST_MOD, "auth": "none",
            "limits": {"timeout_s": 600}, "e2e": {"cmd": TEST_MOD, "expect_exit": 0},
        }],
        "wiring": [{
            "id": "W-01", "from": "entrypoint:EP-01", "to": "channel_adapter#ChannelAdapter",
            "negative_case": "自检提示词再要求裸文本、或解析改成容错截取时，把「裸文本 + 回执」判通过的负例必须同时失败："
                             "探针的价值就是宁可判死也不许假绿。",
            "e2e": {"cmd": TEST_MOD, "expect_exit": 0},
            "negative": {"cmd": NEW, "expect_exit": 0, "error_code": "E_AC_UNVERIFIABLE"},
        }],
    },
    "handover": [{"module": "channel_adapter", "to_drawing": "DRW-0038", "to_task": "T01", "capability_ref": CAP}],
    "entry": "T01",
    "scope": {"req_refs": ["REQ-170"], "ac_refs": ["AC-196"]},
    "forbidden": [
        ".git/**", "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**", "run/supervisor/**",
        "dispatch/**/dry-run.md", "src/codist/review.py", "src/codist/review_schema.py",
        "src/codist/review_report.py", "src/codist/review_debt.py", "src/codist/review_channel.py",
        "src/codist/channel_probe.py", "src/codist/supervisor_wake.py", ".codist/agents.json",
        "tests/test_channel_probe.py",
    ],
    "tasks": [TASK],
}

HEADER = f"""# DRW-0038 M9 修复：通道自检提示词与回执契约一致（REQ-170 / AC-196）

> rev1（2026-11-28）：独立 repair 图，压栈在最前。它只解一件事——**评审通道整条不可用**。
>
> 现象：`DRW-0028/T02` 第 3 轮把代码与 47 个用例都做绿了（`supervisor_preview.py` 392 行、`arch check` 零发现），
> 却在跑 baseline 评审时连续 15 次自检失败（`run/channel-probes.jsonl`，2026-11-28 01:17–01:27 +08），
> 评审报告因此发不出来；`propose(repair)` 已交到督导手里。
>
> 根因（已实测复现，不是猜）：自检提示词写「只回 OK」，而同一次调用又会追加「以一段 JSON 回执收尾」。
> codex 两个都照做，把 `OK` 换行再跟回执写进输出文件；适配器整份严格 `json.loads` 必然失败，
> 判 `receipt_unverifiable`（`terminal=succeeded`、`exit=0`、回执哈希为空）。这是一条**自检永远判自己失败**的死路。
>
> 不做的事：不放宽回执判定（夹带额外文字仍判失败）；不动 `review*.py`、`channel_probe.py`、`.codist/agents.json`；
> 不改任何既有用例断言；不碰 30000 字符与 65534 字节两个上限。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M9（独立 repair 图；closed 后自动弹回主图继续） |
| 需求 | `REQ-170`（生产 Worker 通道适配器按极性精确隔离） |
| 验收 | `AC-196` |
| PRD | `PRD-0001` rev43（`{PRD['hash']}`） |
| ARCH | `ARCH-0001` rev47（`{ARCH['hash']}`） |
| 任务 | `T01`（`kind=fix-only`，单任务） |
| 写集 | `src/codist/channel_adapter.py`、`tests/test_channel_adapter.py` |

## 2. 判据（要达成的性质）

1. **提示词与回执契约一致**：自检下发的提示词只许要一份 JSON 回执，不得再要裸文本 `OK`——否则模型必然两者都写。
2. **判定不放宽**：输出文件里除回执外还有别的文字时仍判失败；回执缺字段、哈希不符仍判失败。
3. **上限不动**：30000 字符与 65534 字节两个闸门保持原样，超限启动前拒绝，不截断硬跑。

## 3. 为什么只改一句提示词就够

回执解析（`_unwrap_codex_receipt` / `_native_terminal`）与终态判定本身是对的：它抓到的正是「回执不可验证」。
错的是让模型同时收到两个互斥要求。把自检提示词收敛成「只回一份 JSON 回执」，判定路径一行不动，
既修掉死路，又不给假绿留口子。
"""

DRY = f"""# DRW-0038 首注册干跑记录

- 图纸：`DRW-0038` rev1（独立 repair 图，M9）
- 候选稿 drawing_hash：`__HASH__`
- 干跑命令：`{{python}} -m codist.drawing check drawings/DRW-0038.md --stage full --at {AT}`
- 期望：`E_PLACEHOLDER_MISSING` 之外的发现为空（placeholder 由注册时写入 `reviews/DRW-0038.rev1.placeholder.json`）
- 写集：`src/codist/channel_adapter.py`、`tests/test_channel_adapter.py`
- 范围：`REQ-170` / `AC-196`（c1–c3 三条 case 在 C-03/C-04/C-05 逐条点名）
- 授权：`{CAP}`
"""


def main() -> int:
    digest = drawing_schema.drawing_hash(BLOCK)
    BLOCK["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}
    body = HEADER.partition("```codist-drawing\n")[0] + "```codist-drawing\n" + json.dumps(
        BLOCK, ensure_ascii=False, indent=2) + "\n```\n"
    out = Path("run/investigations/staging/DRAW-0038")
    out.mkdir(parents=True, exist_ok=True)
    (out / "DRW-0038.draft.md").write_text(body, encoding="utf-8", newline="\n")
    (out / "dry-run.md").write_text(DRY.replace("__HASH__", digest), encoding="utf-8", newline="\n")
    print("drawing_hash", digest)
    print("recomputed", drawing_schema.drawing_hash({k: v for k, v in BLOCK.items() if k != "confirmation"}))
    print("bytes", len(body.encode("utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
