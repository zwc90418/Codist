"""把 drawing-block.json 包成 drawings/DRW-0023.md（散文 + codist-drawing 机器块）。"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"F:\codist")
SRC = ROOT / "dispatch" / "M8" / "M8A" / "drawing-block.json"
DOC = ROOT / "drawings" / "DRW-0023.md"

PROSE = """# DRW-0023 M8a：worker 工具化

> 本图只覆盖 M8 的 **worker 工具化**一半：配置与通道、worker 标准入口、执行期可见性、
> 完工通知接缝、账本 L1/L2 投影与延迟恢复提示。
> **M8b（评审报告与三透镜、code-bundle、骨架与教学卡）等本图完工后另出**，本图不登记那部分模块。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M8 |
| 需求 | `REQ-160`/`161`/`162`/`163`/`164`/`165`/`167`/`168`（8 条） |
| 验收 | `AC-186`/`187`/`188`/`189`/`190`/`191`/`193`/`194`（8 条，与需求一一对应） |
| PRD | PRD-0001 rev37 |
| ARCH | ARCH-0001 rev29（8 个模块在 rev29 里是 `planned`，本图落地后转 `existing` 由 rev30 一次做） |

## 2. 模块与任务

| 任务 | 模块 | 层 | 需求 / AC |
|---|---|---|---|
| T01 | `agents_config` + `config` | io / cli | REQ-167 / AC-193 |
| T02 | `channel_adapter` | io | REQ-168 / AC-194 |
| T03 | `worker_status` | io | REQ-162 / AC-188 |
| T04 | `worker_notifier` | io | REQ-163 / AC-189 |
| T05 | `ledger_view` + `ledger view` | service / cli | REQ-164 / AC-190 |
| T06 | `deferred_resume` + `dispatch.skipped` | domain / io | REQ-165 / AC-191 |
| T07 | `worker` + `codes.BLOCK_ROUTE_MISMATCH` | cli / domain | REQ-160 / AC-186、REQ-161 / AC-187 |

顺序理由：配置面先成立（T01），通道才能读同一份 `agents.json`（T02）；`status`/`notifier` 是执行期的两个
输出面（T03/T04），`worker` 入口在它们之上编排（T05）；只读投影与恢复提示不依赖执行面，放最后（T06/T07）。

## 3. 三条硬边界

1. **不设允许写集**：`worker` 只对**禁止写集**取快照并在收尾逐项核查；新增模块、拆业务代码、
   补测试夹具都不受路径白名单限制（AC-187）。
2. **通知只是接缝**：终态信封落 `run/inbox/<run_id>.done.json` 并经 `SupervisorNotifier` 交付；
   **不自动唤醒督导 tick、不触发下一棒派工**（那是 M9 的 `REQ-169` 与督导 tick）。
3. **L1/L2 只读**：`ledger_view` 不写任何事件；L2 无活跃事项时**完全缺席**（0 Token），
   `L3`/`L4` 不在本图（M9）。

## 5. 已知风险（独立干跑 r3 的 7 条 P1，注册时带着走）

> 处置口径：**注册不掩盖**。这 7 条按「施工中由该任务自己解决并回执」处理，每条都写进了对应任务的 prompt 与
> `must_not`；谁先撞上谁先报 `propose(repair|fix-only)`，不许自行改判据。owner=supervisor，due=M8 收口前。

| # | 代号 | 落在哪个任务 | 风险 |
|---|---|---|---|
| 1 | SKIP_EVENT | T06 | `dispatch.skipped` 的 `resume_after` 落点是 `flow_model` 的事件形状，尚未与 `ledger_shapes` 的既有闭集核对 |
| 2 | CASE_ASSERT | 全部 | 部分 AC 的 case 断言只写了首句，施工时须补齐整句判据（本图 `assert` 有 300 字硬顶） |
| 3 | EARLY_ACCEPT | T03/T05 | T03 的 `done_when` 含 CLI 级证据，而 CLI 在 T07 才成立，验收须等 T07 |
| 4 | FALSE_CONSUMER | T07 | `worker` 生产侧 `consumes` 七个符号，实现必须真的按 `T07_CHAIN` 调用链装配 |
| 5 | WIRING_NEG | 全部 | wiring 负例取「该 AC 最后一条 case」，施工时须确认它确实是业务拒绝而非退出码巧合 |
| 6 | CLI_PROOF | T05 | `ledger view` 属新增子命令，须给 `--help` 与真实 tier 两层证据，不能只证明函数 |
| 7 | DENYLIST_DIFF | T07 | 禁止写集核查须覆盖新增/删除/内容变化三类，且不误拦草稿 |

## 4. 机器块"""


def main() -> int:
    block_text = SRC.read_text(encoding="utf-8").strip()
    doc = PROSE + "\n```codist-drawing\n" + block_text + "\n```\n"
    DOC.write_text(doc, encoding="utf-8", newline="\n")
    print(f"wrote {DOC} ({len(doc)} chars)")
    proc = subprocess.run([sys.executable, "-m", "codist.drawing", "check", str(DOC), "--stage", "full"],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env={"PYTHONPATH": str(ROOT / "src"),
                                                "PYTHONIOENCODING": "utf-8",
                                                "SYSTEMROOT": "C:\\Windows"})
    out = (proc.stdout or "") + (proc.stderr or "")
    (ROOT / "dispatch" / "M8" / "M8A" / "drawing-check.out").write_text(out, encoding="utf-8")
    lines = out.splitlines()
    print(f"check exit={proc.returncode} lines={len(lines)}")
    for line in lines[:25]:
        print(" ", line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
